# Runs 47-48 results (trials #70-#71): S&P 500 deletions; spin-off ETF

Rules: docs/EDGES.md (runs 47-48 pre-registration; run 47 amendment 1). Outputs:
backtest/results_run47.txt (verdict), results_run47_under1.txt (sensitivity), results_run47_v1.txt
(first run with errors, record only). Code: edges/run47.py. Trials after these runs: 71.

**#70 S&P 500 deletions: killed.** 235 deleted stocks had a price the day after removal from 2002
on (most removals are acquisitions with no later price). The verdict run (amendment 1) has test
Sharpe 0.83 vs SPY 0.86, but its 2023-on numbers (55% a year at 91% volatility) come from two
failed banks, SVB and Signature. Both traded over the counter at 1-8 cents with daily swings of
±50% after their removal in March 2023. A Robinhood account could not have traded those prints.

A sensitivity run treats a stock as delisted at its first close under $1, as exchanges do. It is
not the verdict, because it was added after seeing results. In it, deletions lost money from 2023
on.

| | 2003-2019 Sharpe | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|
| SPY | 0.56 | 0.39 | 17.9% | 0.86 | -18.8% |
| #70 hold 12 months (verdict run) | 0.69 | 0.53 | 54.7% (penny-stock noise) | 0.83 | -61.3% |
| #70 hold 12 months, under-$1 delisting (sensitivity) | | 0.51 | -8.9% | -0.37 | -57.6% |
| neighbor 6 months (sensitivity) | | 0.51 | -14.1% | -0.35 | -72.9% |
| neighbor 24 months (sensitivity) | | 0.70 | -5.0% | -0.30 | -44.3% |

- The research's deletion rebound shows up in 2003-2022 (higher Sharpe than SPY, at about twice
  SPY's volatility), then reverses after 2023: deleted stocks kept falling.

**#71 spin-off ETF (CSD): killed.** Test Sharpe 0.89 vs SPY 0.86 (25.3% a year), but the test
drawdown (-30.1%) was deeper than SPY's at the same volatility (-27.5%). It also trailed SPY in
2020-2022 (0.21 vs 0.39) and in 2007-2019 (0.38 vs 0.49, the gate used in place of neighbors).
