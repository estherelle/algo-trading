# Run 38 results (trial #61): dividend month premium, S&P 500

Rules: docs/EDGES.md (run 38 pre-registration). Output: backtest/results_run38.txt. Code:
edges/run38.py. Ex-dividend days come from run 4's prices (30,112 found from 2012 on, 694 tickers).
Each month end from 2012-12, S&P 500 members with an ex-dividend date in the same month a year
earlier are held equal weight for the next month (median 145 stocks), 0.07% per side.

**Killed.** Test Sharpe 0.40 vs SPY 0.85 (p 0.92, bar 0.05/62 = 0.0008), and the test drawdown was
not smaller than SPY's at the same volatility. Train passed (0.50 vs 0.39) and both neighbors
agreed. Trials after this run: 61 (62 registered).

| | 2013-2019 Sharpe | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|
| SPY | 1.07 | 0.39 | 17.9% | 0.85 | -18.8% |
| #61 ex-date 12 months earlier | 0.91 | 0.50 | 9.4% | 0.40 | -17.8% (SPY at same vol -16.4%) |
| neighbor ex-date 3 months earlier | 0.95 | 0.42 | 10.8% | 0.49 | -17.7% |
| neighbor ex-date 3 and 12 months earlier | 0.91 | 0.46 | 10.7% | 0.49 | -17.8% |

- The stocks due to pay a dividend trailed SPY in 2013-2019 as well as after 2023. Any premium
  from the research is far smaller than the gap between equal-weight dividend payers and a
  cap-weighted index led by low-yield growth stocks.
- Taxes on dividends were not modeled; they would make it worse in a taxable account.
