# Backtest run log

Every run counts as a trial (for the Deflated Sharpe test). Never delete rows.

| # | Date | Code | Data | Change | Result |
|---|---|---|---|---|---|
| 1 (trials 1-10) | 2026-12-14 | backtest.py from the handoff doc + engine fix (cash-asset start date) | Yahoo, 72/72 symbols, to 2026-12-14 | none; published parameters | No strategy passes. See backtest/RESULTS.md |
| 2 (trials 11-17) | 2026-12-14 | candidates.py; engine gains optional rebalance schedule | Yahoo + leveraged funds simulated from SPY/QQQ/TLT and ^IRX | 7 pre-registered candidates (docs/preregistration-run2.md) | No candidate passes. 3x Nasdaq 200-day beat SPY 2018-2026 but fails deflated Sharpe and the 1985-2003 check (-89% drawdown). See backtest/RESULTS_run2.md |
| 2v | 2026-12-14 | validate_1985.py | ^NDX, ^GSPC, ^IRX 1985-2003 | validation of candidates 12-13 on unseen data; not a new trial | Nasdaq rule fails (-89% drawdown) |

Note on run 1: an earlier attempt the same day gave all-NaN results for 5 strategies because
of the engine bug described in RESULTS.md. It produced no usable numbers and is not counted
as a trial.
