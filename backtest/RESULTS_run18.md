# Run 18 results (trial #34): selling S&P 500 options

Rules: docs/EDGES.md (run 18). Output: backtest/results_run18.txt. ^PUT = Cboe S&P 500
PutWrite index (one-month at-the-money puts, fully cash-secured), less 0.10% per monthly roll.
XYLD = the covered-call ETF a $1,000 account can actually buy. One bad ^PUT close
(2020-03-13, +35% then -28% the next day) was dropped by a fixed rule (run18.py); the test
window had none.

**Killed.** Trials after this run: 34.

| | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss | SPY worst loss at same vol | 1998-2019 Sharpe |
|---|---|---|---|---|---|---|
| SPY | 0.39 | 17.5% | 0.83 | -18.8% | | 0.36 |
| #34 ^PUT, net of costs | 0.24 | 10.4% | 0.60 | -15.2% | -12.1% | 0.36 |
| ^PUT, no costs | 0.32 | 11.8% | 0.73 | -15.1% | -12.1% | 0.45 |
| XYLD (tradable) | 0.14 | 10.6% | 0.60 | -15.5% | -12.6% | |

Selling options cut volatility by about a third, as the research says, but did not improve
the Sharpe ratio once costs were taken out, and the drawdowns were not smaller than SPY's
scaled to the same volatility. Even with no costs, the put-write index trailed SPY's Sharpe
in both 2020-2022 and 2023 on: the premium collected did not make up for the capped upside in
rising markets and the full downside in the 2020, 2022 and 2025 drops.
