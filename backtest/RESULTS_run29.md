# Run 29 results (trials #45-#48): risk-managed SPY core (owner's plan, phase 1)

Rules: docs/EDGES.md (run 29). Output: backtest/results_run29.txt. No leverage; T-bills when out;
0.07% per side on the traded fraction.

**All four killed.** Trials after this run: 48.

| | 2003-2019 Sharpe | Worst loss 2003-2019 | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|---|
| SPY | 0.56 | -55.2% | 0.39 | 17.7% | 0.84 | -18.8% |
| #45 200-day trend | 0.54 | -23.2% | 0.56 | 10.6% | 0.52 | -13.7% |
| #46 10-month trend | 0.58 | -21.0% | 0.47 | 9.2% | 0.40 | -11.6% |
| #47 vol target 12% | 0.69 | -28.5% | 0.48 | 13.4% | 0.74 | -13.6% |
| #48 dual momentum | 0.32 | -42.4% | 0.48 | 10.4% | 0.44 | -18.8% |

What they do, consistently: cut the worst loss by half or more (2008: -21% to -28% vs SPY's
-55%) and beat SPY in 2020-2022. What they don't do: beat SPY's Sharpe after 2023. Each one
fails that check, and in a steady bull market they give up 4-8 points a year by stepping
aside after dips that recover fast. The volatility target came closest (0.74 vs 0.84, beating
SPY's Sharpe in 2003-2019 and 2020-2022). It is the best "same return, less pain" option
found, but it fails the owner's rule.

Phase 1 is complete: nothing in it passes.
