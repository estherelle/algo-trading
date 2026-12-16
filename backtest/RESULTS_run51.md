# Run 51 results (trial #74): SPY in option-expiration week

Rules: docs/EDGES.md (run 51 pre-registration). Output: backtest/results_run51.txt. Code:
edges/run51.py. SPY is held during the week ending on each month's third Friday (23% of days),
T-bills otherwise, 0.07% per side.

**Killed.** Test Sharpe -0.25 vs SPY 0.85 (p 0.98), train -1.05 vs 0.39, and the test drawdown was
deeper than SPY's at the same volatility. Trials after this run: 74 (with #73 run separately).

| | 1990-2019 ^GSPC (price) Sharpe | Train 2020-2022 | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|
| SPY / ^GSPC | 0.28 | 0.39 | 17.9% | 0.85 | -18.8% |
| #74 expiration week | 0.13 | -1.05 | 2.6% | -0.25 | -15.2% |
| neighbor Monday-Thursday | 0.18 | -0.90 | 4.7% | 0.06 | -10.6% |
| neighbor plus following week | 0.07 | -0.23 | 8.0% | 0.39 | -15.0% |

- The effect existed in 1990-2019: ^GSPC averaged 4.8 basis points a day above T-bills in
  expiration weeks vs 1.3 on other days. But holding only those weeks gives up most of the market's
  return, and in 2020-2022 expiration weeks lost money.
