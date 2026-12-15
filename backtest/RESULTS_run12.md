# Run 12 results: post-earnings drift in S&P 500 stocks

Rules: docs/EDGES.md (run 12). Output: backtest/results_run12.txt. 12,651 earnings events
from 2018 (99% dated by the 8-K earnings release), point-in-time S&P 500 members, 20 slots
of 5%, hold 60 trading days, 0.07% per side.

**Killed by the pre-registered neighbor check, but the closest result of all 28 trials.**

| | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|
| SPY | 0.39 | 17.8% | 0.85 | -18.8% |
| #28 hold 60 days | 0.43 | 18.0% | 1.10 | -9.1% (SPY at same volatility: -14.3%) |
| neighbor: hold 30 days | 0.17 | 11.0% | 0.73 | -7.2% |
| neighbor: hold 90 days | 0.44 | 15.7% | 1.03 | -12.1% |

The main rule passed three of the four checks (test Sharpe above SPY, smaller drawdown than
SPY at the same volatility, train Sharpe not below SPY). It failed because the 30-day neighbor
trailed SPY in the test window, so the result depends on the holding period chosen.
The Sharpe difference is also far from statistically clear (p = 0.25; the bar for 28 trials is
0.0018). Not rescued: the rule was fixed in advance. About 6% of member-months (mostly
companies later bought out) could not be linked to SEC data and are left out.
