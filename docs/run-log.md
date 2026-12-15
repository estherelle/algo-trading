# Backtest run log

Every run counts as a trial (for the Deflated Sharpe test). Never delete rows.

| # | Date | Code | Data | Change | Result |
|---|---|---|---|---|---|
| 1 (trials 1-10) | 2026-12-14 | backtest.py from the handoff doc + engine fix (cash-asset start date) | Yahoo, 72/72 symbols, to 2026-12-14 | none; published parameters | No strategy passes. See backtest/RESULTS.md |
| 2 (trials 11-17) | 2026-12-14 | candidates.py; engine gains optional rebalance schedule | Yahoo + leveraged funds simulated from SPY/QQQ/TLT and ^IRX | 7 pre-registered candidates (docs/preregistration-run2.md) | No candidate passes. 3x Nasdaq 200-day beat SPY 2018-2026 but fails deflated Sharpe and the 1985-2003 check (-89% drawdown). See backtest/RESULTS_run2.md |
| 2v | 2026-12-14 | validate_1985.py | ^NDX, ^GSPC, ^IRX 1985-2003 | validation of candidates 12-13 on unseen data; not a new trial | Nasdaq rule fails (-89% drawdown) |
| 3 (shelved, 0 trials) | 2026-12-14 | smallcap/ (PEAD, F-score) | needs paid Sharadar or dead-company prices free sources lack | pre-registered (docs/preregistration-run3.md) | Never run: no free survivorship-free small-cap prices. Adds no trials |
| 4 (not run) | 2026-12-15 | bigcap/run4.py | point-in-time S&P 500 members; Yahoo + Tiingo prices incl. dead names | run 1's stock momentum on a survivorship-free universe (docs/preregistration-run4.md) | Stopped by its coverage rule, no returns computed: free prices cover only 63% of member-months in 2003, 86% in 2012, 94% in 2018 (Tiingo's free data lacks most companies delisted before about 2013 and gives today's company for reused tickers). Not counted as a trial |
| 5 (not run) | 2026-12-15 | bigcap/run5.py | same as run 4 | low volatility, 52-week high, same-month seasonality (docs/preregistration-run5.md) | Not run: same data, same coverage stop. Not counted as trials |
| 6 (trials 18-19) | 2026-12-15 | bigcap/run6.py | Ken French library (CRSP, 1927-2026 monthly), Yahoo for ETFs | big-company momentum and low variance, judged after publication (docs/preregistration-run6.md) | Neither passes: momentum matches the market (Sharpe 0.61 vs 0.60, p = 0.41); low variance same Sharpe, smaller drawdown, lower return, fails in-sample and luck tests. See backtest/RESULTS_run6.md |
| 7 (trial 20) | 2026-12-15 | bigcap/run7.py | Ken French library | big-company value + momentum 50/50, judged from 1998 (docs/preregistration-run7.md) | Fails drawdown and luck tests: +0.9% a year over the market, excess Sharpe 0.16. See backtest/RESULTS_run7.md |
| 8 (trial 21) | 2026-12-15 | bigcap/run8.py | Ken French library | small-company value, judged from July 1992 (docs/preregistration-run8.md); one assertion fix before any output | Fails Sharpe, drawdown and luck tests: +2.1% a year over the market with more risk; trailed badly since 2018. See backtest/RESULTS_run8.md |
| 9 (trials 22-25) | 2026-12-15 | edges/run9.py | Yahoo SPY open/close 1993-2026, ^GSPC 1953-2026 | edges-first review (docs/EDGES.md): turn of month, overnight, pre-holiday, gap-down reversion; owner's pass rule; two fixes before any output (entry-day wording, trade labels) | All four killed: none beats SPY's Sharpe in 2018-2022 or 2023 on. Turn-of-month decayed from t = 5.7 before publication to 0.6 since 2018. See backtest/RESULTS_run9.md |
| 10 (trial 26) | 2026-12-15 | edges/run10.py | Yahoo SPY; FOMC dates from federalreserve.gov | pre-FOMC drift (docs/EDGES.md run 10); date-parser fixes (cross-month meetings, 2003 duplicate) before any return | Killed: FOMC-day edge t = 3.3 in 1994-2017, gone since 2018 (t = 0.6, then -1.0). See backtest/RESULTS_run10.md |
| 11 (trial 27) | 2026-12-15 | edges/run11.py, edges/massive_fetch.py | Massive (Polygon) free SPY 30-minute bars, Dec 2024 - Dec 2026 | intraday momentum (docs/EDGES.md run 11) | Killed: signal slightly negative even before costs in both years. See backtest/RESULTS_run11.md |
| 12 (trial 28) | 2026-12-15 | edges/run12.py, edges/sec_8k.py | SEC XBRL EPS + 8-K item 2.02 dates; run 4 prices; S&P 500 members 2020 on (93.8% linked) | large-cap earnings drift (docs/EDGES.md run 12) | Killed by the neighbor check (hold 30 trails SPY); main rule beat SPY in the test window (Sharpe 1.10 vs 0.85, worst loss -9% vs -19%) but p = 0.25. See backtest/RESULTS_run12.md |
| 13 (trial 29) | 2026-12-15 | edges/run12.py --at-10q | as run 12 | earnings drift entered when the 10-Q is filed (the version free data can trade) | Killed: trails SPY in 2020-2022, neighbor trails in 2023 on. See backtest/RESULTS_run13.md |
| 14 (trial 30) | 2026-12-15 | edges/run14.py | SEC 8-K item 2.02 dates, run 4 prices | drift after the earnings-day price reaction (docs/EDGES.md run 14) | Killed: trails SPY in both windows. See backtest/RESULTS_run14.md |

Note on run 1: an earlier attempt the same day gave all-NaN results for 5 strategies because
of the engine bug described in RESULTS.md. It produced no usable numbers and is not counted
as a trial.
