# Run 25 results (trial #41): earnings announcement premium

Rules: docs/EDGES.md (run 25). Output: backtest/results_run25.txt. 31,535 expected
announcements (last year's release date + 364 days) for point-in-time S&P 500 members, 2012
on. Buy at T-5, sell at T+1, 20 slots, 0.07% per side.

**Killed.** Trials after this run: 41.

| | 2013-2019 Sharpe | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|
| SPY | 1.07 | 0.39 | 17.6% | 0.84 | -18.8% |
| #41 T-5 to T+1 | 0.60 | 0.73 | 10.8% | 0.50 | -14.4% |
| neighbor T-10 to T+1 | 0.83 | 0.46 | 14.3% | 0.66 | -18.0% |
| neighbor T-2 to T+1 | 0.81 | 0.27 | 1.3% | -0.23 | -14.7% |

It beat SPY only in 2020-2022 and trailed in both 2013-2019 and 2023 on. Holding stocks into
their scheduled earnings, with costs on six-day trades, did not beat the index.
