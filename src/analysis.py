"""Revenue bridge, forecasting and incentive break-even."""
import sqlite3
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from .common import DATA, ROOT


def load_database(capacity=None, sales=None):
    con = sqlite3.connect(":memory:")
    (pd.read_csv(DATA / "capacity.csv") if capacity is None else capacity).to_sql("capacity", con, index=False)
    (pd.read_csv(DATA / "sales.csv") if sales is None else sales).to_sql("sales", con, index=False)
    return con


def route_kpis(con):
    return pd.read_sql((ROOT / "sql" / "route_kpis.sql").read_text(), con)


def revenue_bridge(prev, curr, keys):
    """Split revenue change into volume, mix and yield effects. The three add up exactly.

    prev and curr need columns: keys, rpk, revenue. Segments must exist in both periods.
    """
    m = prev.merge(curr, on=keys, suffixes=("0", "1"), validate="one_to_one")
    if len(m) != len(prev) or len(m) != len(curr):
        raise ValueError("Segments differ between the two periods")
    y0, y1 = m.revenue0 / m.rpk0, m.revenue1 / m.rpk1
    avg0 = m.revenue0.sum() / m.rpk0.sum()
    volume = (m.rpk1.sum() - m.rpk0.sum()) * avg0
    yield_effect = ((y1 - y0) * m.rpk1).sum()
    mix = (m.rpk1 * y0).sum() - m.rpk1.sum() * avg0
    return {"volume": volume, "mix": mix, "yield": yield_effect}


def seasonal_naive(y, h):
    return np.resize(np.asarray(y)[-12:], h)


def holt_winters(y, h):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fit = ExponentialSmoothing(np.asarray(y, float), trend="add", damped_trend=True, seasonal="mul",
                                   seasonal_periods=12, initialization_method="estimated").fit()
    return fit.forecast(h)


def backtest(y, method, h=3, first=24):
    """Rolling-origin test: forecast h months using only earlier data, then move on."""
    y, err = np.asarray(y, float), []
    for cut in range(first, len(y) - h + 1, h):
        err += list(np.abs(y[cut:cut + h] - method(y[:cut], h)) / y[cut:cut + h])
    return float(np.mean(err))


def incentive_break_even(base_revenue, incentive_rate, contribution_margin):
    """Extra revenue share needed when an incentive is paid on all sales, not only new ones."""
    if incentive_rate >= contribution_margin:
        raise ValueError("The incentive costs more than the contribution earned")
    uplift = incentive_rate / (contribution_margin - incentive_rate)
    return uplift, base_revenue * uplift


def suggest_action(row, median_lf):
    if row.load_factor < median_lf:
        return "Fill seats: review sales effort and capacity"
    if row.yield_change < 0:
        return "Protect yield: review discounts and fare mix"
    return "Grow: test higher fares or added capacity"
