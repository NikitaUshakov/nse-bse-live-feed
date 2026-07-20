from __future__ import annotations

import asyncio
import random
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import AsyncIterator, Callable, Iterable, Sequence


@dataclass(frozen=True)
class Tick:
    exchange: str
    symbol: str
    price: float
    volume: int
    timestamp: float


class ExchangeAdapter(ABC):
    """Common interface every data source implements.

    ``FeedEngine`` only depends on this contract, so a simulated adapter
    used for tests and the demo can be swapped for a real one without
    touching engine, filter, or writer code.
    """

    exchange: str

    @abstractmethod
    def ticks(self) -> AsyncIterator[Tick]:
        raise NotImplementedError
        yield  # pragma: no cover - makes this an async generator signature


class ApiKeyRotator:
    """Cycles through API keys, skipping ahead whenever the caller reports a failure.

    Exchange/vendor APIs commonly rate-limit or expire keys mid-session;
    rotating on failure instead of dying keeps a long-running feed alive.
    """

    def __init__(self, keys: Sequence[str]):
        if not keys:
            raise ValueError("ApiKeyRotator needs at least one key")
        self._keys = list(keys)
        self._index = 0

    @property
    def current(self) -> str:
        return self._keys[self._index]

    def rotate(self) -> str:
        self._index = (self._index + 1) % len(self._keys)
        return self.current


class RestPollingAdapter(ExchangeAdapter):
    """Generic polling adapter for a JSON REST endpoint.

    This is the piece meant to be pointed at a real, exchange-approved
    data vendor (e.g. an NSE/BSE market-data reseller or a broker API such
    as Kite Connect / Upstox). Supply ``fetch`` to do the actual HTTP call
    (kept injectable so this module has no hard network dependency and
    stays unit-testable) and ``parse`` to turn one response into ticks.
    """

    def __init__(
        self,
        exchange: str,
        symbols: Sequence[str],
        fetch: Callable[[str, Sequence[str], str], "asyncio.Future | object"],
        parse: Callable[[object, str], Iterable[Tick]],
        api_keys: Sequence[str],
        poll_interval_s: float = 1.0,
        max_retries_per_cycle: int = 3,
    ):
        self.exchange = exchange
        self._symbols = list(symbols)
        self._fetch = fetch
        self._parse = parse
        self._keys = ApiKeyRotator(api_keys)
        self._poll_interval_s = poll_interval_s
        self._max_retries = max_retries_per_cycle

    async def ticks(self) -> AsyncIterator[Tick]:
        while True:
            for attempt in range(self._max_retries):
                try:
                    raw = await self._fetch(self.exchange, self._symbols, self._keys.current)
                    for tick in self._parse(raw, self.exchange):
                        yield tick
                    break
                except Exception:
                    self._keys.rotate()
                    if attempt == self._max_retries - 1:
                        # Cycle exhausted its retry budget; back off to the
                        # regular poll interval rather than hammering the API.
                        break
                    await asyncio.sleep(0)
            await asyncio.sleep(self._poll_interval_s)


class SimulatedAdapter(ExchangeAdapter):
    """Synthetic tick generator used by the demo and the test suite.

    Produces plausible-looking price/volume movement without any network
    access, so ``FeedEngine`` behaviour can be exercised deterministically.
    """

    def __init__(
        self,
        exchange: str,
        symbols: Sequence[str],
        base_prices: dict[str, float] | None = None,
        interval_s: float = 0.05,
        seed: int | None = None,
    ):
        self.exchange = exchange
        self._symbols = list(symbols)
        self._interval_s = interval_s
        self._rng = random.Random(seed)
        self._prices = dict(base_prices or {s: 100.0 for s in self._symbols})

    async def ticks(self) -> AsyncIterator[Tick]:
        while True:
            symbol = self._rng.choice(self._symbols)
            drift = self._rng.uniform(-0.5, 0.5)
            self._prices[symbol] = max(0.01, self._prices[symbol] + drift)
            yield Tick(
                exchange=self.exchange,
                symbol=symbol,
                price=round(self._prices[symbol], 2),
                volume=self._rng.randint(1, 5000),
                timestamp=time.time(),
            )
            await asyncio.sleep(self._interval_s)


def NSEAdapter(symbols: Sequence[str], **kwargs) -> ExchangeAdapter:
    """Preset for the National Stock Exchange. Simulated until a real
    ``fetch``/``parse`` pair and API keys are wired in via ``RestPollingAdapter``."""

    return SimulatedAdapter(exchange="NSE", symbols=symbols, **kwargs)


def BSEAdapter(symbols: Sequence[str], **kwargs) -> ExchangeAdapter:
    """Preset for the Bombay Stock Exchange. Simulated until a real
    ``fetch``/``parse`` pair and API keys are wired in via ``RestPollingAdapter``."""

    return SimulatedAdapter(exchange="BSE", symbols=symbols, **kwargs)
