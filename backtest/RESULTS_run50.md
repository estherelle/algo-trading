# Run 50 results (trial #73): post-split drift

Rules: docs/EDGES.md (run 50 pre-registration). Output: backtest/results_run50.txt. Code:
edges/splits_fetch.py (split ex-dates for 4,236 tickers from Yahoo; 1,964 had at least one split),
edges/run49.py --splits. 374 forward splits of at least 5-for-4: 279 in S&P 500 members (from
2002), 95 in run 15's small/mid universe (from 2018). Each is bought the day after the ex-date and
held 12 months, equal weight (median 14 stocks), 0.25% per side.

**Killed.** Test Sharpe 0.51 vs SPY 0.85 (p 0.85, bar 0.05/74 = 0.0007), train 0.25 vs 0.39. The test
drawdown passed and both neighbors agreed. Trials after this run: 74.

| | 2003-2019 Sharpe | Train 2020-2022 | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|
| SPY | 0.56 | 0.39 | 17.8% | 0.85 | -18.8% |
| #73 hold 12 months | 0.50 | 0.25 | 13.3% | 0.51 | -21.2% (SPY at same vol -23.6%) |
| neighbor 6 months | 0.39 | 0.45 | 15.2% | 0.54 | -23.2% |
| neighbor 24 months | 0.65 | 0.43 | 15.9% | 0.64 | -20.2% |

- Splitting stocks matched or trailed SPY from 2003 on. The research's drift (1975-1990) has faded,
  consistent with later studies (Boehme and Danielsen 2007).
