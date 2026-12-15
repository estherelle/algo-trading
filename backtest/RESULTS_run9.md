# Run 9 results: calendar and auction edges in SPY

Rules: docs/EDGES.md (run 9 pre-registration). Output: backtest/results_run9.txt.
Costs 0.05% per side plus 0.02% slippage at the close and 0.05% at the open.

**All four killed by the owner's rule.** Trials after this run: 25.

Test window 2023 - Dec 2026 (SPY: Sharpe 0.85, worst loss -19%):

| Edge | Sharpe | Worst loss | SPY at same volatility, worst loss | Trades | Win rate | Verdict |
|---|---|---|---|---|---|---|
| #22 Turn of month | 0.28 | -9.4% | -7.9% | 49 | 55% | kill |
| #23 Overnight | -3.61 | -71% | -12% | 992 | 40% | kill (costs eat it many times over) |
| #24 Pre-holiday | 0.01 | -1.0% | -1.6% | 39 | 49% | kill |
| #25 Gap-down reversion | 0.16 | -5.3% | -4.3% | 41 | 51% | kill |

Each also lost to SPY on Sharpe in 2018-2022 and in 1993-2017. Neighbors agree.

The long S&P 500 history shows why (closes only, no costs, mean daily return):

| Period | Turn-of-month days | Other days | t-statistic of the difference |
|---|---|---|---|
| 1953-1987 (before the papers) | 0.126% | 0.000% | 5.65 |
| 1988-2017 | 0.088% | 0.024% | 1.99 |
| 2018 on | 0.078% | 0.038% | 0.63 |

The turn-of-month edge was large and clear before it was published (1988), halved after, and
since 2018 is too small to tell from noise and smaller than trading costs. The pre-holiday
effect went from 0.28% a day before 1988 to 0.08% after. The overnight gap is real before
costs but is far smaller than two trades a day cost a retail account.
