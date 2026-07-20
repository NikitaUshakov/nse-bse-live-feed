import asyncio

import pytest

from nse_bse_live_feed.adapters import SimulatedAdapter
from nse_bse_live_feed.engine import FeedEngine
from nse_bse_live_feed.filters import volume_above
from nse_bse_live_feed.writers import Writer


class ListWriter(Writer):
    def __init__(self):
        self.ticks = []

    def write(self, tick):
        self.ticks.append(tick)


@pytest.mark.asyncio
async def test_engine_filters_and_writes_matches():
    adapter = SimulatedAdapter(exchange="NSE", symbols=["X"], interval_s=0.001, seed=42)
    writer = ListWriter()
    matched = []

    engine = FeedEngine(
        adapters=[adapter],
        condition=volume_above(0),  # every simulated tick has volume >= 1
        writers=[writer],
        on_match=matched.append,
    )

    count = await engine.run(duration_s=0.05)

    assert count > 0
    assert len(writer.ticks) == count
    assert len(matched) == count
    assert all(m.latency_s >= 0 for m in matched)


@pytest.mark.asyncio
async def test_engine_runs_multiple_adapters_concurrently():
    nse = SimulatedAdapter(exchange="NSE", symbols=["A"], interval_s=0.001, seed=1)
    bse = SimulatedAdapter(exchange="BSE", symbols=["B"], interval_s=0.001, seed=2)
    writer = ListWriter()

    engine = FeedEngine(adapters=[nse, bse], condition=volume_above(0), writers=[writer])
    await engine.run(duration_s=0.05)

    exchanges = {tick.exchange for tick in writer.ticks}
    assert exchanges == {"NSE", "BSE"}
