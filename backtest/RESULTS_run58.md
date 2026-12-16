# Run 58 results (trial #81): Russell 1000-to-2000 movers (proxy ranks)

Rules: docs/EDGES.md (run 58 pre-registration). Output: backtest/results_run58.txt. Code:
edges/run58.py. Each June 2019-2026, 42-92 stocks moved from proxy rank 1-1,000 to 1,001-1,250. They
were held equal weight from the last close of June to the last close of December, 0.25% per side.

**Killed.** Test Sharpe -0.09 vs SPY 0.85 (p 0.95), train 0.35 vs 0.39, and a deeper test drawdown.
Both neighbors agreed. Trials after this run: 81.

| | Train 2020-2022 (SPY 0.39) | Test 2023 on: return a year (SPY 17.8%) | Sharpe (SPY 0.85) | Worst loss (SPY -18.8%) |
|---|---|---|---|---|
| #81 July-December | 0.35 | 1.3% | -0.09 | -30.6% |
| neighbor July-September | -0.39 | 0.3% | -0.27 | -20.6% |
| neighbor 12 months | 0.49 | -2.8% | -0.15 | -51.0% |

- No index-demand premium shows with proxy ranks. Russell's own ranks differ (banding since 2007,
  its own float-adjusted market values), dead companies are missing, and there are only 8 cohorts.
