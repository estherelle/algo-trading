# Runs 44-46 results (trials #67-#69): Halloween effect, low accruals, unlevered risk parity

Rules: docs/EDGES.md (runs 44-46 pre-registration). Output: backtest/results_run44.txt. Code:
edges/run44.py. All three were killed. Trials after these runs: 69.

| | Long history Sharpe (benchmark) | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|
| SPY | | 0.39 | 17.9% | 0.85 | -18.8% |
| #67 SPY Nov-Apr, T-bills May-Oct | 0.41 (^GSPC 0.28), 1960-2019 | 0.16 | 8.5% | 0.36 | -18.8% |
| #68 lowest-accrual quintile (French, monthly; SPY monthly 0.42 / 1.24) | 0.49 (market 0.43), 1963-2019 | 0.36 | 20.6% | 0.97 | -12.3% |
| #69 SPY/TLT/GLD inverse-volatility | 0.98 (SPY 0.50), 2005-2019 | 0.16 | 12.2% | 0.75 | -9.9% (SPY at same vol -12.4%) |

- **#67 Halloween:** the long history holds (higher Sharpe, smaller worst loss since 1960), but
  from 2020 on, summers were strong. It trailed SPY in both recent windows, and both neighbors
  agree.
- **#68 low accruals:** close to the market over 1963-2019 (p 0.10), and it trailed SPY in both
  recent windows on monthly returns.
- **#69 risk parity:** the strongest long history of any trial here, with twice SPY's Sharpe in
  2005-2019 at less than half the volatility. Then 2022's bond crash broke it (train 0.16 vs 0.39),
  and from 2023 on it earned 12.2% a year against SPY's 17.9%. That gives a lower Sharpe (0.75 vs
  0.85) despite a much smaller worst loss. It fails the owner's rule; for the owner's "as little
  risk as possible" aim it is the lowest-risk near-miss.
