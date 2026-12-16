# Run 42 results (trial #65): industry return seasonality with sector ETFs

Rules: docs/EDGES.md (run 42 pre-registration). Output: backtest/results_run42.txt. Code:
edges/run42.py. Each month end, the 3 sector ETFs whose average return in the coming calendar month
over up to 20 previous years (at least 10) was highest are held equal weight for the month,
0.07% per side. Long history: the same rule on Ken French's 12 industries with 20 past years.

**Killed.** Test Sharpe 0.33 vs SPY 0.86 (p 0.97, bar 0.05/65 = 0.0008), train 0.34 vs 0.39, and
the test drawdown was deeper than SPY's at the same volatility. Trials after this run: 65.

| | Long history 1946-2019 Sharpe (market 0.51) | ETFs 2009-2019 (SPY 0.89) | Train 2020-2022 | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|---|
| SPY | | 0.89 | 0.39 | 17.9% | 0.86 | -18.8% |
| #65 top 3 | 0.63 | 0.68 | 0.34 | 8.6% | 0.33 | -19.1% (SPY at same vol -18.3%) |
| neighbor top 2 | 0.64 | 0.61 | 0.48 | 4.9% | 0.11 | -22.2% |
| neighbor top 4 | 0.61 | 0.70 | 0.33 | 10.8% | 0.48 | -19.9% |

- The research holds over the long history (1946-2019, p 0.007 against the market). With the
  sector ETFs it trailed SPY in every window from 2009 on: 9-11 broad sectors are too coarse,
  and a month's seasonal edge is small next to how much sectors differ in any given year.
