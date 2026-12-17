# Forward paper trading, data through 2026-12-16

Paper only: no broker, no orders. Rules: forward/PAPER_RULES.md (fills at 9:45 ET the next full
session, 5/15 bps slippage, SEC and FINRA fees on sells, cash in BIL). $1,000 per ledger from the close
of 2026-12-16.

| Ledger | Value | Return | vs SPY | Vol | Sharpe | Worst loss | Gate |
|---|---|---|---|---|---|---|---|
| SPY buy and hold (benchmark) (spy_benchmark) | $1,000.00 | +0.00% |  | n/a | n/a | 0.00% |  |
| Run 12 release-day earnings drift (e12_run12) | $1,000.00 | +0.00% | +0.00% | n/a | n/a | 0.00% | 0 of 60 closed; 0 open |
| #86 run 12 + close above 50-day SMA (e12_sma50) | $1,000.00 | +0.00% | +0.00% | n/a | n/a | 0.00% | 0 of 60 closed; 0 open |
| #87 run 12, skip if RSI(14) > 75 (e12_rsi75) | $1,000.00 | +0.00% | +0.00% | n/a | n/a | 0.00% | 0 of 60 closed; 0 open |
| #88 run 12 + volume above 20-day average (e12_volume) | $1,000.00 | +0.00% | +0.00% | n/a | n/a | 0.00% | 0 of 60 closed; 0 open |
| #35 walk-forward earnings drift (e35_wf) | $1,000.00 | +0.00% | +0.00% | n/a | n/a | 0.00% | 0 of 60 closed; 0 open |
| Run 13 earnings drift (EPS in XBRL) (e13_run13) | $1,000.00 | +0.00% | +0.00% | n/a | n/a | 0.00% | 0 of 60 closed; 0 open |
| #53 quality: 100% SPHQ (q53_sphq) | $1,000.00 | +0.00% | +0.00% | n/a | n/a | 0.00% | 0 of 252 days |
| #47 SPY 12% volatility target (v47_voltarget) | $1,000.00 | +0.00% | +0.00% | n/a | n/a | 0.00% | 0 of 252 days |
| #84 13F best ideas + VIX filter (b84_bestideas_vix) | $1,000.00 | +0.00% | +0.00% | n/a | n/a | 0.00% | 0 of 252 days |

Sharpe and volatility need 20 trading days. Event ledgers list each signal in state_<ledger>.json
(trades) and every fill in <ledger>_fills.csv, both in forward/paper/.
