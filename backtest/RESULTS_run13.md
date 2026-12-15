# Run 13 results: earnings drift entered at the 10-Q filing (tradable with free data)

Rules: docs/EDGES.md (run 13). Output: backtest/results_run13.txt (labels read "28" because
the same script was used with --at-10q; this is trial #29).

**Killed: fails the train-window check and the neighbor check.** Trials after this run: 29.

| | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|
| SPY | 0.39 | 17.7% | 0.85 | -18.8% |
| #29 hold 60, entered at 10-Q | 0.31 | 16.7% | 0.97 | -11.4% |
| neighbor hold 30 | -0.10 | 10.6% | 0.69 | -10.7% |
| neighbor hold 90 | 0.18 | 15.3% | 0.93 | -12.1% |

Waiting for the 10-Q weakens the result, as the research predicted: lower return than SPY in
both windows, a train-window Sharpe below SPY's, and p = 0.36. The release-date version (run
12) needs EPS on release day, which free structured data doesn't provide.
