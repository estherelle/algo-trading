# Run 16 results (trial #32): SPY after VIX spikes

Rules: docs/EDGES.md (run 16). Output: backtest/results_run16.txt. Signal: VIX closes at least
5% above its 10-day average on 2 days in a row; buy SPY at the next close and hold.

**Killed.** Trials after this run: 32.

| | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss | Trades (test) | In SPY |
|---|---|---|---|---|---|---|
| SPY | 0.39 | 17.5% | 0.83 | -18.8% | | 100% |
| #32 hold 60 | 0.27 | 15.2% | 0.75 | -17.2% | 14 | 79% |
| hold 30 | 0.29 | 12.6% | 0.63 | -22.6% | 25 | 74% |
| hold 90 | 0.31 | 12.0% | 0.54 | -18.1% | 10 | 86% |
| neighbor 3 days, hold 60 | 0.57 | 13.3% | 0.64 | -17.8% | 13 | 73% |

Trades after a VIX spike do win more often than not (71% of 60-day trades in the test window,
average +3.9%), but SPY rose in most 60-day windows anyway. Sitting in T-bills between signals
costs more than the bounce adds. In 1998-2019 the 60-day hold edged SPY (Sharpe 0.45 vs 0.36,
p 0.14), but its neighbors did not, and it trailed in both windows that count.
