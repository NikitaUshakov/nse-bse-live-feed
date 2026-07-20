"""Runnable demo: two simulated exchanges, one filter, JSON output.

    python -m nse_bse_live_feed.demo

Streams simulated NSE + BSE ticks for a few seconds, filters for the
symbols that move past a price/volume threshold, prints each match with
its tick-to-output latency, and appends the same matches to matches.jsonl.
"""

from __future__ import annotations

import asyncio

from .adapters import BSEAdapter, NSEAdapter
from .engine import FeedEngine, Match
from .filters import all_of, price_above, volume_above
from .writers import JSONWriter


def _print_match(match: Match) -> None:
    tick = match.tick
    print(
        f"[{tick.exchange}] {tick.symbol:<6} price={tick.price:>8.2f} "
        f"volume={tick.volume:>5} latency={match.latency_s * 1000:.1f}ms"
    )


async def main(duration_s: float = 3.0) -> int:
    nse = NSEAdapter(symbols=["RELIANCE", "TCS", "INFY"], seed=1)
    bse = BSEAdapter(symbols=["SENSEX30", "HDFCBANK"], seed=2)

    condition = all_of(price_above(95), volume_above(1000))

    with JSONWriter("matches.jsonl") as writer:
        engine = FeedEngine(
            adapters=[nse, bse],
            condition=condition,
            writers=[writer],
            on_match=_print_match,
        )
        matches = await engine.run(duration_s=duration_s)

    print(f"\n{matches} matches written to matches.jsonl")
    return matches


if __name__ == "__main__":
    asyncio.run(main())
