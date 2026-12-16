# Run 39 results (trial #62): industry momentum with Select Sector SPDR ETFs

Rules: docs/EDGES.md (run 39 pre-registration). Output: backtest/results_run39.txt. Code:
edges/run39.py. Each month end, the 3 sector ETFs (of up to 11) with the highest 6-month return
are held equal weight for the next month, 0.07% per side on turnover. Long history: the same rule
on Ken French's 12 value-weighted industries, 1927-2019.

**Killed.** Test Sharpe 0.22 vs SPY 0.85 (p 0.98, bar 0.0008), test drawdown deeper than SPY's at
the same volatility, and the 12-month neighbor had the opposite sign. Train passed (0.66 vs 0.39).
Trials after this run: 62.

| | Long history 1927-2019 Sharpe (market 0.43) | ETFs 1999-2019 | Train 2020-2022 | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|---|
| SPY | | 0.32 | 0.39 | 17.9% | 0.85 | -18.8% |
| #62 6-month lookback | 0.57 | 0.37 | 0.66 | 7.0% | 0.22 | -20.7% (SPY at same vol -19.0%) |
| neighbor 3-month | 0.55 | 0.34 | 0.61 | 12.5% | 0.58 | -16.9% |
| neighbor 12-month | 0.63 | 0.34 | 0.65 | 17.5% | 0.86 | -14.8% |

- The research holds over the long history: industry momentum beat the market's Sharpe from 1927
  to 2019 (p 0.0001 for the main rule). With the 11 sector ETFs from 1999 to 2019 the edge was small
  (0.37 vs 0.32).
- From 2023 on, the 6-month rule kept switching into sectors that had just run up and then
  stalled (it held XLK only part of the time). The 12-month neighbor matched SPY's Sharpe with a
  smaller worst loss, but it is a neighbor: switching to it after seeing this table would be
  choosing on results, which the project's rules forbid. It is noted as a near-miss only.
