# Run 22 results: #35 with EPS read from the press release (tradable data)

Rules: docs/EDGES.md (run 22). Output: backtest/results_run22.txt. 12,546 earnings releases
of S&P 500 members from 2018. Basic EPS was read from 8,356 (67%); the rest give no trade.
The release-day surprise makes the same top-decile call as the XBRL one in 98.3% of
releases read.

**#35 with tradable data: fails the owner's rule (train window); passes rule B, barely.**

| | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss | SPY worst loss at same vol |
|---|---|---|---|---|---|
| SPY | 0.39 | 17.9% | 0.86 | -18.8% | |
| #35 walk-forward, release-day EPS | 0.05 | 16.8% | 0.88 | -13.2% | -16.6% |
| (#35 with later XBRL EPS, run 19) | 0.55 | 14.5% | 0.99 | -8.7% | -11.9% |
| run 12's fixed rule (hold 60, top 10%), release-day EPS | 0.21 | 22.9% | 1.42 | -11.5% | -14.6% |

- **#35's edge shrinks with data a trader would have had:** the test-window Sharpe goes from
  0.99 to 0.88 (vs SPY 0.86), and 2020-2022 goes from beating SPY to far below it. Part of
  the change is the smaller event set (a third of releases cannot be read).
- **Run 12's original rule** (trial #28's pre-registered settings, not picked from the nine)
  is the strongest test result of all 36 trials on tradable data: Sharpe 1.42 vs 0.86,
  return 22.9% vs 17.9% a year, p 0.065. Its neighbors agree in the test window (hold 30:
  0.87; hold 90: 0.94, both above 0.86). It fails the 2020-2022 check (0.21 vs 0.39), so it is
  killed under the owner's rule and passes rule B. 0.065 is far from the multiple-testing bar
  (0.0014).

Paper trading on release-day data now logs two variants: #35's walk-forward choice for 2026
(hold 60, top 20%) and run 12's fixed rule (hold 60, top 10%).
