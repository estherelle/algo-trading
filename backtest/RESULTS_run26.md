# Run 26 results (trial #42): insider cluster buying, S&P 500

Rules: docs/EDGES.md (run 26). Output: backtest/results_run26.txt. SEC insider data 2012 Q1 to
2026 Q1: 130,508 open-market purchases of at least $10,000 by directors or officers; 17,907
clusters (2+ insiders within 30 days) across all companies, of which 726 were in S&P 500
members (about 50 a year).

**Killed.** Trials after this run: 42.

| | 2013-2019 Sharpe | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|
| SPY | 1.07 | 0.39 | 17.7% | 0.84 | -18.8% |
| #42 hold 60 | 0.76 | 0.22 | 8.6% | 0.36 | -16.1% |
| hold 30 | 0.43 | 0.01 | 5.7% | 0.17 | -14.7% |
| hold 90 | 0.85 | 0.17 | 9.0% | 0.37 | -17.7% |

S&P 500 insider clusters are rare, and the stocks bought trailed SPY in every window. That is
consistent with research finding the effect concentrated in small firms.
