# NSE/BSE Live Data Script

A lean, async architecture for pulling live NSE and BSE tick data, filtering
it through your own conditions, and writing only the matches to JSON, CSV,
or wherever else you plug in.

## Why it's structured this way

The spec asks for real-time price/volume feeds from two exchanges, filtered
by custom logic supplied after project start, with low latency and clean
docs. That means the data source, the filter logic, and the output format
all need to be swappable independently, without touching the others:

- **`adapters.py`** — `ExchangeAdapter` is the interface. `SimulatedAdapter`
  generates realistic ticks with no network calls, so the whole pipeline is
  runnable and testable right now, with no API keys. `RestPollingAdapter` is
  the piece meant for a real, exchange-approved data vendor or broker API
  (Kite Connect, Upstox, or similar): give it a `fetch` coroutine and a
  `parse` function and it polls on an interval, rotating through a list of
  API keys whenever a call fails (rate limits and key expiry are the norm
  with these APIs, not the exception).
- **`filters.py`** — conditions are plain callables (`price_above(500)`,
  `volume_above(10_000)`, combinable with `all_of`/`any_of`). Drop in
  whatever logic you share after kickoff without touching the engine.
- **`engine.py`** — `FeedEngine` runs every adapter concurrently with
  `asyncio`, applies the condition, and fans matches out to writers. It also
  measures latency from the tick's own timestamp to the moment it's handled,
  which is the number that matters for a "response time" requirement.
- **`writers.py`** — `JSONWriter` (JSON Lines, safe to `tail -f`) and
  `CSVWriter` ship out of the box; `Writer` is one method to implement for
  anything else (a database, a socket, a queue).

## Quick start

```bash
git clone <this-repo-url>
cd nse-bse-live-feed
pip install -e ".[dev]" || pip install -e .
pip install pytest pytest-asyncio  # if not already present

python -m nse_bse_live_feed.demo
```

That runs two simulated feeds (NSE + BSE) for a few seconds, prints every
match with its symbol, price, volume, and latency in milliseconds, and
appends the same matches to `matches.jsonl`. Sample output:

```
[NSE] TCS    price=  100.34 volume= 3821 latency=0.1ms
[BSE] SENSEX30 price=  101.02 volume= 4110 latency=0.1ms

12 matches written to matches.jsonl
```

## Wiring in real NSE/BSE data

Replace the `NSEAdapter(...)` / `BSEAdapter(...)` calls in `demo.py` (or
your own entry point) with `RestPollingAdapter`, passing:

- `fetch(exchange, symbols, api_key)` — an async function that calls your
  approved data vendor or broker API and returns the raw response.
- `parse(raw, exchange)` — turns that raw response into `Tick` objects.
- `api_keys` — one or more keys to rotate through on failure.

Everything downstream (filtering, latency measurement, JSON/CSV output)
stays the same.

## Tests

```bash
pytest
```

Covers the filter combinators, both writers, key rotation + retry behaviour
on the polling adapter, and that the engine correctly runs multiple
exchanges concurrently and only forwards ticks that pass the filter.
