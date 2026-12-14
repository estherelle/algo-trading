# Forward test (paper only), started 2026-12-14

New data is the only evidence that is not hindsight. From the first month-end after the
start, the job below records each strategy's monthly signal and tracks a paper $1,000 using
the real ETFs' closing prices and the same cost model as the backtests. Nothing is ordered.

## What is tracked (fixed now; no swaps after seeing results)

| Strategy | Why | Rule |
|---|---|---|
| Vol-target SPY, 2x cap (#17) | Closest to the goal in run 2: near-SPY return, smaller drawdown | Month-end exposure = long-run SPY vol / last-21-day vol, capped at 2x, held as SSO (real 2x fund) + SHY |
| Trend, 10-month SMA (run 1) | Smallest drawdown of anything tested (about 11%) | Run 1 rule, unchanged |
| SPY buy and hold | Benchmark | |

Any strategy that later passes run 3 is added on the first month-end after it passes, with
its own start date. The forward record of an existing strategy is never reset.

## Rules

- Signal: last trading day's close of each month (NYSE calendar). Paper fill: next trading
  day's close. Costs as in the backtests (5 bp SPY/SHY, 10 bp SSO and the trend ETFs).
- Signals are recomputed on every run from the full price history. If a logged signal no
  longer matches (data revised), the log is kept and a warning is written in the status file.
- Review after 12 months, then every 6. The bar to go from paper to the pilot in the plan:
  the forward record agrees with the backtest's typical behaviour (no rule breaks, tracking as
  expected), not "it beat SPY over 12 months", which proves nothing on its own.

## How it runs

`python forward/shadow.py` is idempotent. It runs each weekday after the close in GitHub
Actions (`.github/workflows/forward-test.yml`) and commits `forward/signals.csv`,
`forward/paper_nav.csv` and `forward/STATUS.md`. It needs the repository on GitHub.
