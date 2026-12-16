# Run 27 results (trial #43): insider cluster buying, small/mid caps

Rules: docs/EDGES.md (run 27). Output: backtest/results_run27.txt. #42's cluster rule in run
15's small/mid universe: 2,250 signals from mid-2018 (about 300 a year), 0.25% per side.

**Killed.** Trials after this run: 43.

| | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|
| SPY | 0.39 | 17.6% | 0.84 | -18.8% |
| IWM | 0.23 | 11.7% | 0.42 | -27.5% |
| #43 hold 60 | 0.29 | 2.7% | 0.03 | -30.0% |
| hold 30 | 0.01 | 10.3% | 0.35 | -25.0% |
| hold 90 | 0.37 | 12.0% | 0.41 | -31.5% |

Small-cap stocks that insiders bought in clusters did no better than the small-cap index, and
far worse than SPY, even though missing delisted companies flatter these numbers. The
published insider-buying premium is not visible in 2019-2026 after realistic small-cap costs.
