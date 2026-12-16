# Runs 54-55 results (trials #77-#78): VIX term-structure timing; aggregate insider buying

Rules: docs/EDGES.md (runs 54-55 pre-registration). Output: backtest/results_run54.txt. Code:
edges/run54.py, edges/insider_agg_fetch.py. Both killed. Trials after these runs: 78.

**#77 VIX term structure: killed, near-miss.** It holds SPY when VIX is below VIX3M at the previous
close (89% of days since 2006), T-bills otherwise. It failed only the test Sharpe, by 0.03. The test
drawdown, train and both neighbors passed. p 0.53 (bar 0.05/78 = 0.0006).

| | 2007-2019 Sharpe (SPY 0.49) | Train 2020-2022 (SPY 0.39) | Test 2023 on: return a year (SPY 17.8%) | Sharpe (SPY 0.85) | Worst loss (SPY -18.8%) |
|---|---|---|---|---|---|
| #77 VIX/VIX3M below 1 | 0.44 | 0.41 | 14.9% | 0.83 | -13.9% (SPY at same vol -15.2%) |
| neighbor below 0.95 | 0.35 | 0.32 | 11.6% | 0.63 | -14.5% |
| neighbor below 1.05 | 0.52 | 0.65 | 14.5% | 0.75 | -16.4% |

- Like #47 (volatility target), it cuts the worst losses but gives up some return, and it did not
  beat SPY's Sharpe over 2007-2019 either. It is a risk reducer, not an edge.

**#78 aggregate insider buying: killed.** Insiders' net purchase ratio across all issuers (6-month
window) above its past median meant SPY for the next month, otherwise T-bills (in SPY 44% of
months). Test Sharpe 0.79 vs 0.85, train 0.23 vs 0.39, and the 3-month neighbor had the opposite
sign. The SEC data sets end in March 2026, so the last months' signal used shrinking windows. That
cannot change a result that fails train and neighbors.

| | 2016-2019 (SPY 1.00) | Train 2020-2022 | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|
| #78 6-month window | 0.72 | 0.23 | 9.1% | 0.79 | -10.0% (SPY at same vol -6.8%) |
| neighbor 3-month | 0.87 | 0.32 | 13.4% | 1.69 | -4.7% |
| neighbor 12-month | 0.76 | 0.33 | 8.4% | 0.66 | -7.5% |
