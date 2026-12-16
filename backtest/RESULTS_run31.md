# Run 31 results (trials #51-#52): small caps with long, clean history (owner's plan, phase 2d)

Rules: docs/EDGES.md (run 31). Output: backtest/results_run31.txt. Ken French's survivorship-free
value-weighted portfolios (monthly, July 1963 to October 2026); costs 0.5% a year (#51) and 2%
a year (#52).

**Both killed.** Trials after this run: 52.

| | 1963-2019 Sharpe (French market 0.43) | Train 2020-2022 Sharpe (SPY 0.42) | Test 2023 on: return a year (SPY 20.9%) | Sharpe (SPY 1.24) | Worst loss (SPY -8.3%) |
|---|---|---|---|---|---|
| #51 small, high profitability | 0.50 | 0.45 | 12.6% | 0.47 | -23.2% |
| #52 small, high momentum | 0.56 | 0.53 | 14.4% | 0.55 | -20.6% |

(Monthly returns, so Sharpe figures are not comparable with the daily ones in other runs.)

- **The long record is real:** both beat the market's Sharpe over 56 years, net of costs.
  Small-cap momentum's edge there is clear (p 0.03 after costs, 0.001 before).
- **They beat SPY in 2020-2022 too.**
- **Since 2023 both lag SPY by 6-8 points a year,** with drawdowns nearly three times SPY's. The
  2023-2026 market has been led by a few mega-caps; any small-cap tilt, however good its
  history, has lost to the S&P 500 in it.
- They fail the owner's rule on the test window only. Whether that is a temporary regime or a
  lasting change cannot be told from four years.

Phase 2d is complete: nothing passes. Phase 2 as a whole is complete.
