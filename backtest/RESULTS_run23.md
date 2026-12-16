# Run 23 results (trial #37): small/mid-cap earnings-surprise drift

Rules: docs/EDGES.md (run 23). Output: backtest/results_run23.txt. Run 15's universe (ranks
1,001-3,000), 68,281 earnings surprises from mid-2018 (93% dated by the 8-K release), 2,446
signals, 0.25% per side.

**Killed at stage 1** (with XBRL EPS, an upper bound: the EPS only appears weeks after the
release). Stage 2 was not needed. Trials after this run: 37.

| | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|
| SPY | 0.39 | 17.9% | 0.86 | -18.8% |
| IWM | 0.23 | 12.1% | 0.44 | -27.5% |
| #37 hold 60 | 0.24 | 11.3% | 0.39 | -25.3% |
| hold 30 | 0.34 | 6.0% | 0.17 | -20.6% |
| hold 90 | 0.47 | 3.4% | 0.09 | -41.2% |

Buying small/mid caps with the biggest earnings surprises roughly matched IWM but trailed SPY
badly after 2023, even with look-ahead in its favor and even at 0.07% per side. Small-cap
earnings drift, the classic version of the anomaly, does not beat the S&P 500 in this period.
