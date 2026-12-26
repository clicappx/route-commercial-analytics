"""Create synthetic route sales for a fictional hub airline. No real airline data is used."""
import numpy as np
import pandas as pd

from .common import DATA

ROUTES = {  # distance km, daily seats one way, demand growth, yield drift, southern-hemisphere season
    "HUB-LON": (5500, 1500, .03, .01, 0), "HUB-PAR": (5250, 900, .02, .00, 0), "HUB-FRA": (4850, 850, -.03, -.01, 0),
    "HUB-MAD": (5650, 500, .05, .01, 0), "HUB-SAO": (12200, 380, .07, .02, 1), "HUB-RIO": (11900, 250, .04, -.04, 1),
    "HUB-NYC": (11000, 800, .01, -.02, 0), "HUB-SYD": (12050, 900, .03, .01, 1), "HUB-BKK": (4900, 950, .06, -.05, 0),
    "HUB-SIN": (5850, 750, .01, .02, 0), "HUB-BOM": (1950, 1000, .04, .00, 0), "HUB-NBO": (3550, 450, .05, -.02, 0)}
CABINS = {"Economy": (.84, .066), "Business": (.16, .225)}         # seat share, base yield USD per km
CHANNELS = {"Direct": (.42, 1.02), "Agent": (.38, .96), "Corporate": (.20, 1.05)}


def generate(seed=17):
    r = np.random.default_rng(seed)
    cap, sales = [], []
    for route, (km, seats, growth, drift, south) in ROUTES.items():
        level = r.uniform(.70, .84)
        for t, month in enumerate(pd.period_range("2023-12", "2026-11", freq="M")):
            season = 1 + .09 * np.cos(2 * np.pi * (month.month - (1 if south else 7)) / 12) + .04 * (month.month == 12)
            shock = r.normal(1, .025)
            for cabin, (share, y0) in CABINS.items():
                s = round(seats * share * month.days_in_month * 2 * (1 + .02 * (t // 12)))
                lf = np.clip(level * (1 if cabin == "Economy" else .88) * season * (1 + growth) ** (t / 12) * shock, .3, .97)
                cap.append((str(month), route, cabin, km, s))
                mix = r.dirichlet([400 * v[0] for v in CHANNELS.values()])
                for (ch, (_, f)), m in zip(CHANNELS.items(), mix):
                    pax = round(s * lf * m)
                    y = y0 * (6000 / km) ** .35 * f * (1 + drift) ** (t / 12) * (.75 + .25 * season) * r.normal(1, .015)
                    sales.append((str(month), route, cabin, ch, pax, round(pax * km * y)))
    return (pd.DataFrame(cap, columns=["month", "route", "cabin", "distance_km", "seats"]),
            pd.DataFrame(sales, columns=["month", "route", "cabin", "channel", "passengers", "revenue"]))


def main():
    for n, d in zip(("capacity", "sales"), generate()):
        d.to_csv(DATA / f"{n}.csv", index=False)


if __name__ == "__main__":
    main()
