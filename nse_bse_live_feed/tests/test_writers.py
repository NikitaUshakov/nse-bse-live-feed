import csv
import json

from nse_bse_live_feed.adapters import Tick
from nse_bse_live_feed.writers import CSVWriter, JSONWriter

TICK = Tick(exchange="NSE", symbol="TCS", price=101.5, volume=250, timestamp=1700000000.0)


def test_json_writer_appends_json_lines(tmp_path):
    path = tmp_path / "out.jsonl"
    with JSONWriter(path) as writer:
        writer.write(TICK)
        writer.write(TICK)

    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0])["symbol"] == "TCS"


def test_csv_writer_writes_header_once(tmp_path):
    path = tmp_path / "out.csv"
    with CSVWriter(path) as writer:
        writer.write(TICK)
    with CSVWriter(path) as writer:
        writer.write(TICK)

    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))

    assert rows[0] == ["exchange", "symbol", "price", "volume", "timestamp"]
    assert len(rows) == 3
