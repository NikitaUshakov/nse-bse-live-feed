from __future__ import annotations

import csv
import json
from abc import ABC, abstractmethod
from pathlib import Path

from .adapters import Tick


class Writer(ABC):
    @abstractmethod
    def write(self, tick: Tick) -> None:
        raise NotImplementedError

    def close(self) -> None:
        pass

    def __enter__(self) -> "Writer":
        return self

    def __exit__(self, *exc) -> None:
        self.close()


class JSONWriter(Writer):
    """Appends one JSON object per line (JSON Lines), safe to tail while running."""

    def __init__(self, path: str | Path):
        self._file = open(path, "a", encoding="utf-8")

    def write(self, tick: Tick) -> None:
        self._file.write(json.dumps(tick.__dict__) + "\n")
        self._file.flush()

    def close(self) -> None:
        self._file.close()


class CSVWriter(Writer):
    def __init__(self, path: str | Path):
        is_new = not Path(path).exists()
        self._file = open(path, "a", newline="", encoding="utf-8")
        self._writer = csv.DictWriter(
            self._file, fieldnames=["exchange", "symbol", "price", "volume", "timestamp"]
        )
        if is_new:
            self._writer.writeheader()

    def write(self, tick: Tick) -> None:
        self._writer.writerow(tick.__dict__)
        self._file.flush()

    def close(self) -> None:
        self._file.close()
