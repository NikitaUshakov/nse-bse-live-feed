from nse_bse_live_feed.adapters import Tick
from nse_bse_live_feed.filters import all_of, any_of, price_above, price_below, volume_above


def make_tick(price=100.0, volume=100):
    return Tick(exchange="NSE", symbol="X", price=price, volume=volume, timestamp=0.0)


def test_price_above():
    cond = price_above(50)
    assert cond(make_tick(price=51))
    assert not cond(make_tick(price=50))


def test_price_below():
    cond = price_below(50)
    assert cond(make_tick(price=49))
    assert not cond(make_tick(price=50))


def test_volume_above():
    cond = volume_above(1000)
    assert cond(make_tick(volume=1001))
    assert not cond(make_tick(volume=1000))


def test_all_of_requires_every_condition():
    cond = all_of(price_above(50), volume_above(10))
    assert cond(make_tick(price=51, volume=11))
    assert not cond(make_tick(price=51, volume=5))


def test_any_of_requires_one_condition():
    cond = any_of(price_above(1000), volume_above(10))
    assert cond(make_tick(price=1, volume=11))
    assert not cond(make_tick(price=1, volume=1))
