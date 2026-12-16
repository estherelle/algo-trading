# Runs 56-57 results (trials #79-#80): FOMC cycle; aggregate short interest

Rules: docs/EDGES.md (runs 56-57 pre-registration). Output: backtest/results_run56.txt. Code:
edges/run56.py (one code fix during the run: judge() skips series with no data in a window). Both
killed. Trials after these runs: 80.

| | History Sharpe (SPY) | Train 2020-2022 (SPY 0.39) | Test 2023 on: return a year (SPY 17.8%) | Sharpe (SPY 0.85) | Worst loss (SPY -18.8%) |
|---|---|---|---|---|---|
| #79 SPY in FOMC even weeks | 0.52 (0.37), 1998-2019 | -0.20 | 5.0% | 0.09 | -14.9% |
| #80 SPY when aggregate short interest is at or below its 12-month mean | 1.32 (1.78), 2019 only | 0.21 | 4.2% | -0.05 | -7.5% |

- **#79:** the even-week premium was real through 2019. SPY averaged 8.1 basis points a day above
  T-bills on even-week days and -3.2 on the others, the paper's finding. It reversed from 2020: the
  rule lost money in 2020-2022 and earned 5% a year from 2023. The history starts in 1998, where
  this project's SPY data starts, not 1994.
- **#80:** S&P 500 short interest drifted up for most of 2019-2026, so the rule sat in T-bills 67%
  of the time and missed the gains. FINRA data from 2018 gives only one year of history before the
  train window.
