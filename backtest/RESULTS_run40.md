# Run 40 results (trial #63): high-volume return premium, S&P 500

Rules: docs/EDGES.md (run 40 pre-registration). Output: backtest/results_run40.txt. Code:
edges/run40.py. Volume for 887 of 899 tickers (601 from Yahoo, downloaded for this run; 297 from the
cached Tiingo files). Each Friday, S&P 500 members whose weekly share volume was the highest of the
past 11 weeks are flagged (median 33 a week). The portfolio holds every stock flagged in the last
4 weeks equal weight (median 138), 0.07% per side on turnover.

**Killed.** Test Sharpe 0.37 vs SPY 0.85 (p 0.95, bar 0.05/63 = 0.0008), and train 0.35 vs 0.39.
The test drawdown passed and both neighbors agreed. Trials after this run: 63.

| | 2013-2019 Sharpe | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|
| SPY | 1.07 | 0.39 | 17.9% | 0.85 | -18.8% |
| #63 hold 4 weeks | 0.92 | 0.35 | 9.2% | 0.37 | -17.5% (SPY at same vol -17.6%) |
| neighbor hold 2 weeks | 0.60 | 0.07 | 3.1% | -0.02 | -24.9% |
| neighbor hold 10 weeks | 1.02 | 0.46 | 11.0% | 0.49 | -17.6% |

- No premium in large stocks: the shorter the hold, the worse the result, so the weeks right after
  a volume spike were the weakest. This fits the research's own caveat that the effect lives mainly
  in small, less visible stocks.
- Caveat: Tiingo volume is in raw shares, so a stock split in a Tiingo name can look like a volume
  spike. These are 297 mostly older or departed names; it cannot rescue a result this far behind.
