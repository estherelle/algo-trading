# Run 20 results (trial #36): walk-forward optimized earnings drift at the 10-Q date

Rules: docs/EDGES.md (run 20). Output: backtest/results_run20.txt. Same procedure as #35, with
each event dated when its EPS first appears in SEC XBRL data (tradable with free data).

**Killed.** Trials after this run: 36.

| | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss | SPY worst loss at same vol |
|---|---|---|---|---|---|
| SPY | 0.39 | 17.9% | 0.86 | -18.8% | |
| #36 walk-forward | 0.13 | 10.6% | 0.55 | -13.2% | -14.0% |

With the 10-Q delay, the best setting on past data changed almost every year (hold 30, 60 and
90 were each chosen), and the yearly re-choice lost to SPY in both windows. The earnings-drift
edge in large caps, if real, needs entry on the release day (#35), not weeks later at the 10-Q.
Paper trading of run 13's fixed rule (hold 60, 90th percentile, which passed rule B) continues
as a forward record. Trading #35 needs EPS read from the press release.
