# Run 28 results (trial #44): net share buybacks, S&P 500

Rules: docs/EDGES.md (run 28). Output: backtest/results_run28.txt. Each month end from 2013:
the 10% of S&P 500 members with the biggest 12-month drop in split-adjusted shares
outstanding (SEC filings), equal weight, held for the month, 0.07% per side on turnover. About
360 stocks ranked per month.

**Killed.** Trials after this run: 44.

| | 2013-2019 Sharpe | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|
| SPY | 1.07 | 0.39 | 17.6% | 0.84 | -18.8% |
| #44 biggest 10% reductions | 0.83 | 0.36 | 16.3% | 0.75 | -18.1% |
| neighbor 20% | 0.93 | 0.39 | 15.2% | 0.70 | -20.1% |
| neighbor 5% | 0.71 | 0.38 | 19.5% | 0.86 | -17.1% |

Heavy buyback companies tracked SPY closely but never beat its Sharpe over a full window (the
5% tail edged it after 2023 but trailed in the other two). The buyback anomaly, if still
present, is too small to see against a cap-weighted index led by a few large growth stocks.
