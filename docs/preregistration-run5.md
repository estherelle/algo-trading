# Run 5 pre-registration: big-company rules from well-replicated research (before any data)

Date: 2026-12-15. Written while the run 4 price download was still running; no run 4 or run 5
result had been seen. Same data as run 4: point-in-time S&P 500 members, Yahoo + Tiingo prices.
Trials after run 5: 21.

## Why these three

Jensen, Kelly and Pedersen ("Is There a Replication Crisis in Finance?", Journal of Finance 2023)
find most published factor themes replicate in mega and large caps (77-80%). Among their themes,
these need only prices and fit a long-only account: low risk, seasonality, momentum (a different,
published momentum signal from run 4's).

| # | Name | Rule | Source | Claim | Neighbor check |
|---|---|---|---|---|---|
| 19 | Low volatility 100 | Each quarter-end (Mar, Jun, Sep, Dec), the 100 S&P 500 members with the lowest 252-day volatility of daily returns, weighted by inverse volatility | S&P 500 Low Volatility Index method (2011); Baker, Bradley and Wurgler (2011); Frazzini and Pedersen (2014) | Risk: higher Sharpe and smaller drawdown than SPY | 50 and 150 stocks |
| 20 | 52-week-high momentum | Each month-end, the 50 members with the highest close / 252-day high close, equal weight; six overlapping monthly cohorts (each 1/6 of the money, held 6 months) | George and Hwang (2004) | Return | 25 and 100 stocks |
| 21 | Same-month seasonality | Each month-end, for the coming calendar month, rank members by their average return in that same calendar month over the previous 20 years (at least 5); hold the top 50, equal weight, for one month | Heston and Sadka (2008); Keloharju, Linnainmaa and Nyberg (2016) | Return | top 25 and 100 |

All: signal at the close, fill next trading day's close, 10 bp per side, no SPY filter, idle
money in SHY. Same delisting rule and 95% coverage requirement as run 4.

## Tests

Run 2's tests 1-5 and 7 unchanged. Test 6 (luck) depends on the claim, fixed here in advance:

- Return claims (#20, #21): deflated Sharpe of daily returns in excess of SPY >= 0.95,
  counting 21 trials (as in runs 2 and 4).
- Risk claim (#19): the Sharpe ratio is higher than SPY's with a one-sided p-value below
  0.05 / 21 (Bonferroni for 21 trials), using the Jobson-Korkie test with Memmel's
  correction on daily returns over 2018 on. The excess-return deflated Sharpe is also reported.

Reason for the split: the original goal counts a risk-adjusted win (higher Sharpe, smaller
drawdown) as valid, and a test on excess return over SPY cannot detect that kind of win.
It is fixed before data so it cannot be chosen to fit a result.
