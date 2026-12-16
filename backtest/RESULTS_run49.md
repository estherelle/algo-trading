# Run 49 results (trial #72): dividend initiations

Rules: docs/EDGES.md (run 49 pre-registration). Output: backtest/results_run49.txt. Code:
edges/run49.py --initiations. 324 initiations: 154 in S&P 500 members (from 2002), 170 in run 15's
small/mid universe (from 2020, the first year its prices allow). Each is bought the day after the
ex-date and held 12 months, equal weight (median 8 stocks), 0.25% per side.

**Killed.** Test Sharpe 0.28 vs SPY 0.85 (p 0.93, bar 0.05/74 = 0.0007), test drawdown deeper than
SPY's at the same volatility. Train passed (0.52 vs 0.39); both neighbors agreed. Trials after this
run: 72 (74 registered).

| | 2003-2019 Sharpe | Train 2020-2022 | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|
| SPY | 0.56 | 0.39 | 17.9% | 0.85 | -18.8% |
| #72 hold 12 months | 0.45 | 0.52 | 8.5% | 0.28 | -29.4% (SPY at same vol -24.0%) |
| neighbor 6 months | 0.52 | 0.25 | 0.8% | -0.02 | -44.0% |
| neighbor 24 months | 0.38 | 0.58 | 7.0% | 0.22 | -26.5% |

- The research's 1964-1988 drift does not show from 2003: initiators trailed SPY in 2003-2019 and
  from 2023 on. Small/mid companies have no events before 2020, and dead small/mid companies are
  missing, which flatters the recent years.
