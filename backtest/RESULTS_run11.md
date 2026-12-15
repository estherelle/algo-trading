# Run 11 results: intraday momentum in SPY

Rules: docs/EDGES.md (run 11). Output: backtest/results_run11.txt. Data: Massive (formerly
Polygon) free plan, SPY 30-minute bars, 495 full trading days (Dec 2024 - Dec 2026).

**Killed, and the signal isn't there even before costs.** Trials after this run: 27.

| Window | Trades | Win rate (after costs) | Avg trade before costs | Correlation of 10 a.m. signal with last half hour |
|---|---|---|---|---|
| Train (to Dec 15, 2025) | 138 | 22% | -0.004% | -0.06 (t -0.95) |
| Test (from Dec 16, 2025) | 138 | 13% | -0.010% | -0.11 (t -1.71) |

The paper found that the first half hour predicts the last half hour in 1993-2013. In
2025-2026 the relation is slightly negative, so the rule loses before costs. After
0.14% per round trip it loses about 15% a year. Both neighbors (9:30-10:00 signal, 3:00-3:30
signal) agree.
