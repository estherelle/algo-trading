# Run 17 results (trial #33): buying SPY's overnight gap-downs

Rules: docs/EDGES.md (run 17). Output: backtest/results_run17.txt. Signal: SPY opens 1% or more
below the previous close; buy at that open and hold.

**Killed.** Trials after this run: 33.

| | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss | Trades (test) | In SPY |
|---|---|---|---|---|---|---|
| SPY | 0.39 | 17.5% | 0.83 | -18.8% | | 100% |
| #33 hold 60 | 0.32 | 8.3% | 0.33 | -16.3% | 9 | 55% |
| hold 30 | 0.13 | 9.7% | 0.45 | -14.3% | 14 | 42% |
| hold 90 | 0.13 | 11.2% | 0.52 | -18.8% | 7 | 64% |
| neighbor gap 0.5%, hold 60 | 0.06 | 16.3% | 0.79 | -18.8% | 15 | 89% |
| neighbor gap 1.5%, hold 60 | -0.06 | 6.2% | 0.21 | -18.8% | 4 | 20% |
| same day (trial #25, context) | -0.72 | 5.1% | 0.16 | -5.3% | 41 | 4% |

Gap-down trades win most of the time, but the rule is out of the market for long stretches
while SPY rises. The closer it gets to always owning SPY (the 0.5% neighbor), the closer it
gets to SPY, never above it. The same-day fade still loses after costs, as in run 9.
