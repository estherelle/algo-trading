# Run 19 results: rule B, and trial #35 (walk-forward optimized earnings drift)

Rules: docs/EDGES.md (run 19). Output: backtest/results_run19.txt.

## Trial #35: PASS (provisional). First pass in 35 trials.

Each January the walk-forward picked, from nine settings of run 12's rule, the one with the best
Sharpe on earlier data: hold 60 in 2020-2022, then hold 30 with the 80th-percentile threshold
from 2023 on.

| | Train 2020-2022 Sharpe | Worst loss | Test 2023 on: return a year | Sharpe | Worst loss | SPY worst loss at same vol |
|---|---|---|---|---|---|---|
| SPY | 0.39 | -33.7% | 17.9% | 0.86 | -18.8% | |
| #35 walk-forward | 0.55 | -38.4% | 14.5% | 0.99 | -8.7% | -11.9% |

It passes the owner's rule (train Sharpe not below SPY; test Sharpe above SPY; test drawdown
smaller than SPY's at the same volatility) and rule B. Caveats, all serious:

1. **Not tradable as tested.** It uses run 12's timing: buying on the earnings-release day
   with EPS that free structured data only shows at the later 10-Q. Trading it needs the EPS
   read from the press release (blocked: SEC's archive needs a contact email) or the 10-Q
   timing, which is trial #36.
2. **Could be luck.** p = 0.37 against a multiple-testing bar of 0.0014 for 35 trials. The
   Sharpe edge (+0.14) is far too small to separate from noise in four years.
3. **Lower return than SPY** (14.5% vs 17.9% a year in the test window). It wins on
   risk-adjusted terms: about two-thirds of SPY's volatility, under half its worst loss.
4. **2020-2022 drawdown was larger than SPY's** (-38% vs -34%). The rule did not gate on it.

Verdict: a candidate for paper trading, not yet a winner.

## Rule B applied to earlier trials (after the fact; candidates only)

Of the trials with a 2023-on test window (#22-#34), only #28 (run 12: Sharpe 1.10 vs 0.85,
worst loss -9.1% vs -14.3% at the same volatility) and #29 (run 13: 0.97 vs 0.85; -11.4% vs
-14.7%) pass rule B. Both are earnings drift.
