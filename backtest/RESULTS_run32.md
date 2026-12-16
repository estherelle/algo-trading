# Run 32 results (trials #53-#54): large-cap profitability and conservative investment

Rules: docs/EDGES.md (run 32). Output: backtest/results_run32.txt. Ken French's survivorship-free
value-weighted portfolios, monthly, July 1963 to October 2026; 0.3% a year in costs.

**Both killed; #53 by the narrowest margin of any trial.** Trials after this run: 54.

| | 1963-2019 Sharpe (market 0.43) | Train 2020-2022 Sharpe (SPY 0.42) | Test 2023 on: return a year (SPY 20.9%) | Sharpe (SPY 1.24) | Worst loss (SPY -8.3%; at same vol) |
|---|---|---|---|---|---|
| #53 big, high profitability | 0.48 (p 0.05) | 0.50 | 20.9% | 1.18 | -8.3% (-8.8%) |
| #54 big, conservative investment | 0.53 (p 0.02) | 0.70 | 20.3% | 1.14 | -12.1% (-8.9%) |

(Monthly returns, so Sharpe figures are not comparable with daily-return runs.)

- **#53 passes every check but one:**
  - It beat the market's Sharpe over 56 years.
  - It beat SPY in 2020-2022.
  - It matched SPY's return after 2023 with a slightly smaller drawdown than SPY at the same
    volatility, and its neighbor agrees.
  - It fails only the test-window Sharpe (1.18 vs 1.24), so it is killed under the owner's rule.
- **What it is:** large, highly profitable companies, the "quality" tilt. It is the most robust
  near-miss found. It behaves almost like SPY, with a long record of slightly better risk-adjusted
  returns, but it has not beaten SPY since 2023.
- **#54 (conservative investment)** beat SPY strongly in 2020-2022, but trailed after 2023 with a
  larger drawdown.
