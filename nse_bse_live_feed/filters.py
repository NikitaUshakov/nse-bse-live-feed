from __future__ import annotations

from typing import Callable

from .adapters import Tick

Condition = Callable[[Tick], bool]


def price_above(threshold: float) -> Condition:
    return lambda tick: tick.price > threshold


def price_below(threshold: float) -> Condition:
    return lambda tick: tick.price < threshold


def volume_above(threshold: int) -> Condition:
    return lambda tick: tick.volume > threshold


def all_of(*conditions: Condition) -> Condition:
    return lambda tick: all(c(tick) for c in conditions)


def any_of(*conditions: Condition) -> Condition:
    return lambda tick: any(c(tick) for c in conditions)
