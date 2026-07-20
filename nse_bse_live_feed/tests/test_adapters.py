import pytest

from nse_bse_live_feed.adapters import ApiKeyRotator, RestPollingAdapter, Tick


def test_api_key_rotator_cycles():
    rotator = ApiKeyRotator(["a", "b", "c"])
    assert rotator.current == "a"
    assert rotator.rotate() == "b"
    assert rotator.rotate() == "c"
    assert rotator.rotate() == "a"


def test_api_key_rotator_requires_at_least_one_key():
    with pytest.raises(ValueError):
        ApiKeyRotator([])


@pytest.mark.asyncio
async def test_rest_polling_adapter_rotates_key_on_failure_then_succeeds():
    calls = []

    async def fetch(exchange, symbols, key):
        calls.append(key)
        if key == "bad-key":
            raise RuntimeError("401 Unauthorized")
        return {"symbol": symbols[0], "price": 100.0, "volume": 10}

    def parse(raw, exchange):
        yield Tick(exchange=exchange, symbol=raw["symbol"], price=raw["price"], volume=raw["volume"], timestamp=0.0)

    adapter = RestPollingAdapter(
        exchange="NSE",
        symbols=["TCS"],
        fetch=fetch,
        parse=parse,
        api_keys=["bad-key", "good-key"],
        poll_interval_s=0,
    )

    gen = adapter.ticks()
    tick = await gen.__anext__()

    assert tick.symbol == "TCS"
    assert calls == ["bad-key", "good-key"]
    await gen.aclose()
