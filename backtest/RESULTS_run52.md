# Runs 52-53 results (trials #75-#76): weekly reversal in S&P 500 stocks; country momentum

Rules: docs/EDGES.md (runs 52-53 pre-registration). Output: backtest/results_run52.txt. Code:
edges/run52.py. Both killed. Trials after these runs: 76.

| | Long history Sharpe (SPY) | Train 2020-2022 (SPY 0.39) | Test 2023 on: return a year | Sharpe (SPY 0.85) | Worst loss (SPY -18.8%) |
|---|---|---|---|---|---|
| #75 50 biggest weekly losers, S&P 500 | 0.59 (0.56), 2003-2019 | 0.40 | 12.3% | 0.43 | -25.8% |
| #76 top 3 countries by 12-1 month return | 0.29 (0.38), 1998-2019 | 0.28 | 15.4% | 0.53 | -29.7% |

- **#75:** after about 7% a year in trading costs, last week's losers roughly matched SPY's Sharpe
  in 2003-2022, at 1.5 times its volatility. From 2023 on they trailed (0.43). The test drawdown
  check passed and both neighbors agreed. It failed on the test Sharpe.
- **#76:** country momentum trailed SPY in every window from 1998 on. The neighbors agreed. US
  stocks' long lead over other markets works against any rule that often holds non-US countries.
