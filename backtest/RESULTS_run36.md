# Run 36 results (trials #58-#59): SPY macro risk filters from FRED (owner's plan, phase 4b)

Rules: docs/EDGES.md (run 36). Output: backtest/results_run36.txt. FRED daily series, each day using
the previous day's value; SPY or T-bills; 0.07% per side on switches.

**Both killed.** Trials after this run: 59.

| | 1994-2019 Sharpe (SPY 0.47) | Worst loss 1994-2019 (SPY -55%) | Train 2020-2022 Sharpe (SPY 0.39) | Test 2023 on: return a year (SPY 17.7%) | Sharpe (SPY 0.85) | In SPY (test) |
|---|---|---|---|---|---|---|
| #58 credit spread at or below its 252-day average | 0.52 | -24.4% | 0.38 | 10.7% | 0.57 | 67% |
| #59 10y-3m curve above zero | 0.44 | -55.2% | 0.56 | 6.6% | 0.25 | 41% |

- **#58:** sidestepped much of 2000-2002 and 2008 (worst loss -24% vs -55%), but stepped out during
  2020-2022 and 2023-2026 spread blips that recovered fast, so it trailed SPY in both.
- **#59:** the 10y-3m curve was inverted from late 2022 until late 2024, a recession signal that
  never came. The rule sat in T-bills for most of a strong rally. In the long history it did not
  avoid crashes either (worst loss unchanged), since inversions lead downturns by a year or more.

Phase 4b is complete: nothing passes.
