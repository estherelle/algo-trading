# Run 33 results (trial #55): quality with a 12% volatility-target overlay

Rules: docs/EDGES.md (run 33). Output: backtest/results_run33.txt. French BIG HiOP daily returns
(July 1963 to October 2026, so the test window ends 2026-10-30), less 0.3% a year; overlay weight =
min(1, 12% / 20-day volatility), signal at close t, traded at close t+1; T-bills for the rest.

**Killed.** Trials after this run: 55.

| | 1963-2019 Sharpe (market 0.42) | Worst loss 1963-2019 | Train 2020-2022 Sharpe (SPY 0.39) | Test 2023 on: return a year (SPY 21.0%) | Sharpe (SPY 1.04) | Worst loss (SPY -18.8%) |
|---|---|---|---|---|---|---|
| #55 quality + vol target | 0.50 | -33.1% | 0.52 | 15.3% | 0.86 | -13.9% |
| quality alone (#53, daily) | 0.46 | -50.1% | 0.46 | 21.0% | 1.04 | -19.1% |

- **The overlay** cut the worst loss from -50% to -33% over 56 years and beat SPY in 2020-2022.
  After 2023 it sat partly in T-bills while the market rose (87% average weight), so its
  Sharpe fell to 0.86 against SPY's 1.04. Killed on that check alone.
- **Quality alone on daily data** matched SPY almost exactly after 2023 (Sharpe 1.037 vs 1.043,
  return 21.0% vs 21.0%), slightly beat it in 2020-2022 and beat the market over 1963-2019.
