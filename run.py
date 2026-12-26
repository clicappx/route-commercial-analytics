"""Run the whole project: data, SQL, revenue bridge, forecast test, charts and README figures."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter

from src import analysis as an, generate_data
from src.common import BAD, BLUE, DATA, GOOD, GREY, ORANGE, REPORTS, save, update_readme

generate_data.main()
con = an.load_database()
k = an.route_kpis(con)
now, before = k[k.year == 2026].set_index("route"), k[k.year == 2025].set_index("route")
now["revenue_change"] = now.revenue / before.revenue - 1
now["yield_change"] = now["yield"] / before["yield"] - 1
now["rask_change"] = now.rask / before.rask - 1
now["action"] = now.apply(an.suggest_action, axis=1, median_lf=now.load_factor.median())
now.sort_values("rask_change").round(4).to_csv(REPORTS / "route_summary.csv")

# Revenue bridge by route, cabin and channel
cap, sales = pd.read_csv(DATA / "capacity.csv"), pd.read_csv(DATA / "sales.csv")
d = sales.merge(cap[["route", "distance_km"]].drop_duplicates(), validate="many_to_one")
d["rpk"] = d.passengers * d.distance_km
p = pd.PeriodIndex(d.month, freq="M")
d["year"] = p.year + (p.month == 12)
keys = ["route", "cabin", "channel"]
seg = d.groupby(["year"] + keys, as_index=False)[["rpk", "revenue"]].sum()
r0, r1 = (seg[seg.year == y].drop(columns="year") for y in (2025, 2026))
b = an.revenue_bridge(r0, r1, keys)

# Forecast test by route
monthly = sales.groupby(["route", "month"]).revenue.sum().unstack(0).sort_index()
test = pd.DataFrame({"seasonal_naive": {c: an.backtest(monthly[c], an.seasonal_naive) for c in monthly},
                     "holt_winters": {c: an.backtest(monthly[c], an.holt_winters) for c in monthly}})
test["better"] = np.where(test.holt_winters < test.seasonal_naive, "Holt-Winters", "Seasonal naive")
test.round(4).to_csv(REPORTS / "forecast_backtest.csv", index_label="route")

# Agent incentive example
agent = d[(d.year == 2026) & (d.channel == "Agent")].revenue.sum()
uplift, extra = an.incentive_break_even(agent, .02, .30)

fig, ax = plt.subplots(figsize=(8, 4.4))
effects = {"Volume": b["volume"], "Mix": b["mix"], "Yield": b["yield"]}
effects["Total change"] = sum(effects.values())
for i, (name, v) in enumerate(effects.items()):
    v /= 1e6
    ax.bar(i, v, .6, color=BLUE if name == "Total change" else GOOD if v >= 0 else BAD)
    ax.annotate(f"{v:+,.0f}", (i, v), (0, 5 if v >= 0 else -14), textcoords="offset points", ha="center")
ax.axhline(0, color=GREY, lw=1)
ax.set_xticks(range(4), effects); ax.grid(axis="x", visible=False)
ax.set_ylabel("Revenue change (USD million)"); ax.margins(y=.15)
ax.set_title("Why revenue changed, 2025 to 2026 (synthetic data)")
save(fig, "revenue_bridge.png")

fig, ax = plt.subplots(figsize=(8, 5.2))
ax.scatter(now.load_factor, now.yield_change, s=70, c=BLUE, edgecolor="white", linewidth=1.2, zorder=3)
for x in now.itertuples():
    ax.annotate(x.Index[4:], (x.load_factor, x.yield_change), (7, -9 if x.Index == "HUB-LON" else 4), textcoords="offset points", fontsize=9)
ax.axhline(0, color=GREY, lw=1); ax.axvline(now.load_factor.median(), color=GREY, lw=1)
ax.xaxis.set_major_formatter(PercentFormatter(1, 0)); ax.yaxis.set_major_formatter(PercentFormatter(1, 0))
ax.set_xlabel("Load factor, 2026 (vertical line = median)"); ax.set_ylabel("Yield change from 2025")
ax.margins(.09); ax.set_title("Route load factor and yield change (synthetic data)")
save(fig, "route_map.png")

fig, ax = plt.subplots(figsize=(8, 5))
t = test.sort_values("seasonal_naive")
y = np.arange(len(t))
ax.hlines(y, t.holt_winters, t.seasonal_naive, color=GREY, lw=1.5)
ax.scatter(t.seasonal_naive, y, s=60, c=ORANGE, marker="s", label="Seasonal naive (same month last year)", zorder=3)
ax.scatter(t.holt_winters, y, s=60, c=BLUE, label="Holt-Winters", zorder=3)
ax.set_yticks(y, t.index); ax.xaxis.set_major_formatter(PercentFormatter(1, 0)); ax.set_xlim(0)
ax.set_xlabel("Mean absolute error, three-month forecasts"); ax.legend(loc="upper center", bbox_to_anchor=(.5, -.13), ncol=2)
ax.set_title("Forecast error by route (synthetic data)")
save(fig, "forecast_error.png")

worst = now.rask_change.idxmin()
growth = r1.revenue.sum() / r0.revenue.sum() - 1
update_readme(f"""
| Question | Result on the synthetic data |
|---|---|
| Why did revenue change by {growth:+.1%}? | Volume {b['volume']/1e6:+.0f}, mix {b['mix']/1e6:+.0f}, yield {b['yield']/1e6:+.0f} (USD million) |
| Which route needs attention first? | {worst}: revenue per seat-km {now.rask_change[worst]:+.1%}, yield {now.yield_change[worst]:+.1%}, load factor {now.load_factor[worst]:.0%} |
| How many routes sell well but at falling yield? | {now.action.str.startswith('Protect').sum()} of {len(now)} |
| Does the forecast model beat a simple rule? | Average error {test.holt_winters.mean():.1%} for Holt-Winters and {test.seasonal_naive.mean():.1%} for "same month last year"; Holt-Winters is better on {(test.better == 'Holt-Winters').sum()} of {len(test)} routes |
| When does a 2% agent incentive pay for itself? | Agent sales must grow {uplift:.1%} (${extra/1e6:.0f}M), assuming a 30% contribution margin and payment on all agent sales |
""")
print("Done")
