# Run 43 results (trial #66): 13F best ideas in small and mid caps

Rules: docs/EDGES.md (run 43 pre-registration). Output: backtest/results_run43.txt. Code:
edges/f13_fetch.py --smallmid (data), edges/run43.py (backtest). 34 SEC 13F files (filings from
mid-2018), 40.0 million holdings rows matched by name to run 15's listed companies. Holdings
matched 1,209 of 1,271 universe stocks in 2018 and 1,991 of 2,000 in 2026. Managers with at
least 20 universe holdings: 615-1,232 a quarter. Distinct best ideas: 298-550. 33 quarterly
formations, 2018-11-15 to 2026-11-16. Costs 0.25% per side.

**Killed.** Test Sharpe 0.47 vs SPY 0.85 (p 0.88, bar 0.05/66 = 0.0008), and the test drawdown
(-29.4%) was deeper than SPY's at the same volatility (-25.2%). Train passed (0.71 vs 0.39) and
both neighbors agreed. Trials after this run: 66.

| | Aug 2018-2019 Sharpe | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|
| SPY | 1.09 | 0.39 | 17.9% | 0.85 | -18.8% |
| #66 best idea, weighted by managers | 0.98 | 0.71 | 13.0% | 0.47 | -29.4% (SPY at same vol -25.2%) |
| neighbor best idea, equal weight | 0.61 | 0.41 | 13.8% | 0.50 | -27.3% |
| neighbor top 3 per manager | 0.96 | 0.64 | 11.8% | 0.43 | -26.1% |

- Managers' small-cap best ideas beat SPY strongly in 2020-2022 (19.8% a year vs 7.6%), then
  trailed it from 2023 on, like every small-cap trial in this project.
- Companies that died are missing (survivors only, as in run 15), which flatters these numbers.
  The universe also includes a few listed trusts and funds.
