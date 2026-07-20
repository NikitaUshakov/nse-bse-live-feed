from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Callable, Sequence

from .adapters import ExchangeAdapter, Tick
from .filters import Condition
from .writers import Writer


@dataclass(frozen=True)
class Match:
    tick: Tick
    latency_s: float


class FeedEngine:
    """Runs every adapter concurrently, filters each tick, and fans matches
    out to the configured writers plus an optional callback (used by the
    demo to print to the console).

    ``latency_s`` is measured from the tick's own timestamp to the moment
    the engine finishes handling it, which is the number a client asking
    about "response time from tick to console/output" cares about.
    """

    def __init__(
        self,
        adapters: Sequence[ExchangeAdapter],
        condition: Condition,
        writers: Sequence[Writer] = (),
        on_match: Callable[[Match], None] | None = None,
    ):
        self._adapters = list(adapters)
        self._condition = condition
        self._writers = list(writers)
        self._on_match = on_match

    async def run(self, duration_s: float | None = None) -> int:
        """Runs until cancelled or, if given, for ``duration_s`` seconds.
        Returns the number of matches handled."""

        matches = 0

        async def consume(adapter: ExchangeAdapter) -> None:
            nonlocal matches
            async for tick in adapter.ticks():
                if not self._condition(tick):
                    continue
                for writer in self._writers:
                    writer.write(tick)
                match = Match(tick=tick, latency_s=time.time() - tick.timestamp)
                if self._on_match:
                    self._on_match(match)
                matches += 1

        tasks = [asyncio.create_task(consume(a)) for a in self._adapters]
        try:
            if duration_s is not None:
                await asyncio.wait(tasks, timeout=duration_s)
            else:
                await asyncio.gather(*tasks)
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            for writer in self._writers:
                writer.close()

        return matches
