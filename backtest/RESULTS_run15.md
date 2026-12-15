# Run 15 results (trial #31): small/mid-cap earnings-reaction drift

Rules: docs/EDGES.md (run 15). Output: backtest/results_run15.txt. Universe: market-value
ranks 1,001-3,000 of Nasdaq/NYSE companies (a free stand-in for the Russell 2000), 1,271-2,000
names a year. 55,989 earnings-release 8-Ks in the universe from mid-2018; 3,740 signals.
Costs 0.25% per side.

**Killed clearly.** Trials after this run: 31.

| | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss | SPY worst loss at same vol |
|---|---|---|---|---|---|
| SPY | 0.39 | 17.5% | 0.83 | -18.8% | |
| IWM | 0.23 | 11.6% | 0.42 | -27.5% | |
| #31 hold 60 | 0.52 | 14.2% | 0.47 | -33.8% | -30.7% |
| hold 30 | 0.35 | -3.7% | -0.19 | -33.8% | -30.2% |
| hold 90 | 0.39 | 11.5% | 0.36 | -33.3% | -35.2% |

The 60-day hold beat SPY in 2020-2022 (Sharpe 0.52 vs 0.39) but lost to it after 2023 on every
hold, at both 0.25% and 0.07% per side. It beat IWM in the test window, so some small-cap
drift may remain, but not enough to make up for small-cap risk compared with SPY.

The backtest flatters the strategy. 47% of companies that filed quarterly EPS in 2020 have no
current listing with free prices, so failed small caps are missing from the data. It still
failed.
