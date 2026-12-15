# Run 14 results: drift after the earnings-day price reaction

Rules: docs/EDGES.md (run 14). Output: backtest/results_run14.txt. 16,175 earnings-release
8-Ks of S&P 500 members from mid-2018.

**Killed clearly.** Trials after this run: 30.

| | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|
| SPY | 0.39 | 17.7% | 0.84 | -18.8% |
| #30 hold 60 | 0.09 | 12.0% | 0.49 | -22.5% |
| neighbor hold 30 | 0.23 | 8.5% | 0.37 | -12.4% |
| neighbor hold 90 | 0.10 | 12.7% | 0.59 | -23.9% |

Buying the S&P 500 stocks with the biggest earnings-day jumps trailed SPY by 5-9 points a year
in both windows. Consistent with Martineau (2022): in large caps the market now absorbs
earnings news within the announcement window.
