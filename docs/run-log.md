# Backtest run log

Every run counts as a trial (for the Deflated Sharpe test). Never delete rows.

| # | Date | Code | Data | Change | Result |
|---|---|---|---|---|---|
| 1 | 2026-12-14 | backtest.py from the handoff doc + engine fix (cash-asset start date) | Yahoo, 72/72 symbols, to 2026-12-14 | none; published parameters | No strategy passes. See backtest/RESULTS.md |

Note on run 1: an earlier attempt the same day gave all-NaN results for 5 strategies because
of the engine bug described in RESULTS.md. It produced no usable numbers and is not counted
as a trial.
