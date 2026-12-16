# Run 34 results (trial #56): 80% SPY + 20% market-neutral factor sleeve

Rules: docs/EDGES.md (run 34). Output: backtest/results_run34.txt. Sleeve = T-bills + 0.5 x RMW
(profitability) + 0.5 x Mom (momentum), French daily long-short factors, less 2% a year; mixed
80/20 with SPY, rebalanced monthly. Data to 2026-10-30.

**Killed, by the narrowest margin yet.** Trials after this run: 56.

| | 1963-2019 Sharpe (market 0.42) | Train 2020-2022 Sharpe (SPY 0.39) | Test 2023 on: return a year (SPY 21.0%) | Sharpe (SPY 1.04) | Worst loss (SPY -18.8%; at same vol) |
|---|---|---|---|---|---|
| #56 80/20 | 0.49 | 0.42 | 17.4% | 1.025 | -14.5% (-14.9%) |
| sleeve alone | 0.51 | 0.23 | 2.6% | -0.21 | -11.0% |

- **Passes every check except the test-window Sharpe** (1.025 vs 1.043): the 56-year history (a
  clear edge over the market, p < 0.001, since the mix moves almost in step with it), 2020-2022,
  the drawdown check and both neighbors.
- **Why it misses after 2023:** the profitability-plus-momentum sleeve itself lost money in
  2023-2026 (Sharpe -0.21), so diluting SPY with it cost return. The same small-shortfall
  pattern as #53 and #55.
- **Not tradable in this account** (needs short selling), so even a pass would only have been
  informative.
