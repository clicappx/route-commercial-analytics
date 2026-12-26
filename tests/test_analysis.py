import pandas as pd
import pytest

from src import analysis as an, generate_data


@pytest.fixture(scope="module")
def data():
    return generate_data.generate()


def test_capacity_is_not_multiplied_by_channel(data):
    cap, sales = data
    k = an.route_kpis(an.load_database(cap, sales))
    assert k.ask.sum() == pytest.approx((cap.seats * cap.distance_km).sum())
    assert k.revenue.sum() == pytest.approx(sales.revenue.sum())
    assert k.load_factor.between(0, 1).all()


def test_bridge_adds_up():
    a = pd.DataFrame({"s": ["x", "y"], "rpk": [100, 50], "revenue": [10.0, 20.0]})
    b = pd.DataFrame({"s": ["x", "y"], "rpk": [90, 80], "revenue": [9.9, 30.0]})
    assert sum(an.revenue_bridge(a, b, ["s"]).values()) == pytest.approx(39.9 - 30)


def test_bridge_rejects_missing_segments():
    a = pd.DataFrame({"s": ["x", "y"], "rpk": [1, 1], "revenue": [1.0, 1.0]})
    with pytest.raises(ValueError):
        an.revenue_bridge(a, a.iloc[:1], ["s"])


def test_backtest_uses_only_past_data():
    seen = []
    an.backtest(range(1, 37), lambda y, h: seen.append(len(y)) or [1] * h)
    assert seen == [24, 27, 30, 33]


def test_incentive_break_even():
    uplift, _ = an.incentive_break_even(100, .02, .30)
    # Contribution after the incentive equals contribution before it.
    assert 100 * (1 + uplift) * (.30 - .02) == pytest.approx(100 * .30)
