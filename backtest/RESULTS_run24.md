# Run 24 results (trials #38-#40): S&P 500 option spreads

Rules: docs/EDGES.md (run 24). Output: backtest/results_run24.txt. Cboe strategy indexes (monthly
SPX structures, T-bill collateral), less 0.25% per roll (#38, #39) or 0.05% (#40).

**All three killed.** Trials after this run: 40.

| | 1993-2019 Sharpe | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|
| SPY | 0.47 | 0.39 | 17.5% | 0.83 | -18.8% |
| #38 iron condor | -0.05 | -0.71 | 1.5% | -0.37 | -10.7% |
| #38 before costs | 0.35 | -0.33 | 4.7% | 0.05 | -10.2% |
| #39 iron butterfly | -0.20 | -0.16 | -3.8% | -0.67 | -28.6% |
| #39 before costs | 0.08 | 0.07 | -0.8% | -0.41 | -26.1% |
| #40 put-spread collar | 0.32 | 0.21 | 14.2% | 0.82 | -14.6% |
| #40 before costs | 0.37 | 0.24 | 14.9% | 0.87 | -14.6% |

- **Iron condors and iron butterflies lose to SPY in every window even before costs.** After
  realistic four-leg costs they are close to zero or negative. The premium collected does not
  pay for the large losses when the market moves sharply.
- **The put-spread collar is closest:** about SPY's Sharpe with three-quarters of its
  volatility, but never better on Sharpe after costs, and its drawdowns are not smaller than
  SPY's at the same volatility.
- **Trading note:** Robinhood's agentic tools support 2-4 leg spreads only on options Level 3
  with a margin or limited-margin account, not the cash account this project assumes.
