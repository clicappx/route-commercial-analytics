# Route commercial analytics

Why did revenue change, which routes need action, and can next quarter be forecast better than with a simple rule? This project covers 12 routes of a fictional hub airline over 36 months.

> **All data here is synthetic.** The scripts generate it, so the results show the method, not facts about any company. This is an independent portfolio project with no link to any airline or service provider.

## Results

<!-- RESULTS:START -->
| Question | Result on the synthetic data |
|---|---|
| Why did revenue change by +4.5%? | Volume +142, mix +1, yield -10 (USD million) |
| Which route needs attention first? | HUB-FRA: revenue per seat-km -3.9%, yield -1.1%, load factor 67% |
| How many routes sell well but at falling yield? | 2 of 12 |
| Does the forecast model beat a simple rule? | Average error 2.8% for Holt-Winters and 5.1% for "same month last year"; Holt-Winters is better on 11 of 12 routes |
| When does a 2% agent incentive pay for itself? | Agent sales must grow 7.1% ($81M), assuming a 30% contribution margin and payment on all agent sales |
<!-- RESULTS:END -->

![Revenue bridge](reports/revenue_bridge.png)

![Route map](reports/route_map.png)

![Forecast error](reports/forecast_error.png)

**Recommendation from this dataset:** growth came from volume, not price. Review discounting on the full routes whose yield is falling, and sales effort or capacity on the emptier ones. `reports/route_summary.csv` lists the action for each route.

## Method

1. **Route indicators.** SQL calculates load factor, yield (revenue per passenger-km) and RASK (revenue per seat-km). Years run from December to November.
2. **Revenue bridge.** Splits the change into volume, mix and yield across route, cabin and channel. The three effects add up exactly.
3. **Forecast test.** Holt-Winters against "same month last year", for three-month forecasts. Each forecast uses only earlier data.
4. **Actions.** A simple rule based on load factor and yield change.
5. **Incentive break-even.** The extra sales an agent incentive must bring to pay for itself.

## Run it

```bash
pip install -r requirements.txt
python run.py          # rebuilds data, charts, reports and the results table above
python -m pytest       # runs the checks
```

## Files

| Path | Content |
|---|---|
| `sql/route_kpis.sql` | Route indicators |
| `src/analysis.py` | Revenue bridge, forecasts and incentive calculation |
| `reports/route_summary.csv` | Indicators and suggested action by route |
| `reports/forecast_backtest.csv` | Forecast error by route |

## Limits

- The synthetic series have smooth trends and stable seasons, which suits Holt-Winters. Real demand is harder to forecast.
- City codes only make the routes easy to read; the figures do not describe real routes.
- The action rule ignores route costs, connecting traffic, cargo and competitors.
- The 30% contribution margin in the incentive example is an assumption.

## Author

Luiz Cesar Costa Raymundo, economist. [LinkedIn](https://www.linkedin.com/in/luiz-cesar-399367a7)
