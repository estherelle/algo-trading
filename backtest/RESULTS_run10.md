# Run 10 results: pre-FOMC drift in SPY

Rules: docs/EDGES.md (run 10). Output: backtest/results_run10.txt. Dates: 271 scheduled FOMC
announcements from federalreserve.gov (8 a year; 7 in 2020, when March was cancelled).

**Killed.** Trials after this run: 26.

| Window | FOMC-day mean | Other days | t | Strategy Sharpe | SPY Sharpe |
|---|---|---|---|---|---|
| 1994-2017 | +0.34% | +0.03% | 3.31 | 0.46 | 0.35 |
| 2018-2022 (train) | +0.17% | +0.04% | 0.61 | 0.05 | 0.46 |
| 2023 on (test) | -0.11% | +0.08% | -1.00 | -0.73 | 0.85 |

Same pattern as the turn-of-month effect: clear in the years the paper studied (it was
published in 2015), gone after. Win rate in the test window 34% over 32 trades.
