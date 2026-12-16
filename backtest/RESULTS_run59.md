# Runs 59-60 results (trials #82-#83): trend with an inverse ETF; short volatility via SVXY

Rules: docs/EDGES.md (runs 59-60 pre-registration). Output: backtest/results_run59.txt. Code:
edges/run59.py. Both killed. Trials after these runs: 83.

| | History Sharpe (SPY) | Train 2020-2022 (SPY 0.39) | Test 2023 on: return a year (SPY 17.8%) | Sharpe (SPY 0.85) | Worst loss (SPY -18.8%) |
|---|---|---|---|---|---|
| #82 SPY or SH by 12-month trend | 0.35 (0.49), 2007-2019 | 0.07 | 9.7% | 0.39 | -18.8% |
| #83 SVXY when VIX/VIX3M below 1 | 0.87 (1.09), 2012-2019 | 0.43 | 14.2% | 0.45 | -28.1% (SPY at same vol -33.7%) |

- **#82:** going short through SH after a down year hurt more than it helped. The trend turned
  negative near bottoms (2009, 2020, 2022-23), and the rebounds came while short. It was in SH 17%
  of days.
- **#83:** the volatility premium is real (37.7% a year in 2012-2019, after SVXY's -83% day in
  February 2018), but it comes at about 30-50% volatility, so the Sharpe trails SPY's in every
  window except 2020-2022. Not a fit for a low-risk goal.
