# Forward paper-trading rules (fixed 2026-12-16, before the first fill)

Paper only. Nothing here connects to Robinhood or any broker, and no order is ever placed, changed
or cancelled. The owner places any real order himself in the Robinhood app. The engine is
forward/paper_engine.py, run once per weekday after the close by forward/run_all.sh. No new
backtest trials: the trial counter stays at 85, plus the three technical overlays below (#86-#88).

## Accounts
- Each ledger starts with $1,000 cash at the close of 2026-12-16. The first fills are on 2026-12-17.
- Cash account: fractional shares, no margin, no shorting. Orders under $1 are not placed.
- Idle cash is held in BIL (SPDR 1-3 Month T-Bill ETF). Buying and selling BIL pays the same
  slippage and fees as any ETF. Leftover cash under $1 stays as cash, earning nothing.

## Signals and fills
- Signals use only data available at a session's close (daily closes, volume, filings by then).
- Orders fill in the next regular session, never on the signal's own bar, at the open of the first
  5-minute bar at or after 9:45 ET (Yahoo 5-minute data). No fills in the first 15 minutes after
  the open. No fills on half days (a session whose last 5-minute bar starts before 13:05 ET):
  those orders wait for the next full session.
- If a ticker has no 9:45-10:00 bar that day, the fill is not guessed:
  - an entry or buy is skipped and logged;
  - an exit or sell waits for the next session.
- Sells fill before buys. Buys are funded by selling BIL, and leftover cash then buys BIL. A ledger
  with no orders still moves idle cash into BIL at the next full session.
- Target-weight ledgers (#47, #84): a newer close's orders replace older ones not yet filled (for
  example after a half day), so the trades are netted.

## Costs
- Slippage against the fill price: 5 bps for SPY, BIL and SPHQ; 15 bps for single stocks.
- Commission $0. On every sell:
  - SEC fee: $27.80 per $1 million of proceeds;
  - FINRA TAF: $0.000195 per share, at most $9.79 a trade;
  - each fee is rounded up to the next cent, as Robinhood passes them through.
  These rates are on the high side of recent levels, chosen to be conservative.
- Dividends are credited in cash for shares held at the previous close of each ex-dividend date.
  Free data gives ex-dates, not pay dates, so cash arrives on the ex-date. This is a few weeks
  early. On $1,000 at about 4-5% yields the timing difference is a few cents.

## Ledgers
| Ledger | Rule | Gate |
|---|---|---|
| spy_benchmark | 100% SPY, bought at the first fill, held | (benchmark) |
| e12_run12 | Run 12 release-day earnings drift (forward/pead35_paper.py --variant run12): buy on a signal from the 8-K release filed by the signal close; hold 60 trading days; 20 slots of 1/20 of equity at the signal close | 60 closed trades |
| e35_wf | #35 walk-forward settings (--variant wf; 2026: hold 60, top 20%) | 60 closed trades |
| e13_run13 | Run 13 rule (forward/pead_paper.py): signal when the quarter's EPS first appears in SEC XBRL data; hold 60; 20 slots | 60 closed trades |
| q53_sphq | 100% SPHQ, bought at the first fill, held (#53 near-miss) | 252 trading days* |
| v47_voltarget | SPY weight = min(1, 12% / annualized 20-day volatility of SPY's total-return closes) at each close, rest in BIL (#47 near-miss) | 252 trading days* |
| b84_bestideas_vix | #84: 13F best-ideas basket (forward/bestideas_paper.py builds it each quarter) held on days after VIX/VIX3M closed below 1, else all BIL | 252 trading days |

\* #53 and #47 had no forward gate before. They get #84's: after 252 trading days, Sharpe above
SPY's, and a worst loss smaller than SPY's scaled to the same volatility.

Earnings ledgers never enter on the report day's own bar: the 8-K is seen at that day's close, and
the order fills the next session at 9:45. A signal already held in the same ledger is skipped.
Exit orders are placed at the close of the 59th trading day after the entry fill and fill at 9:45
on day 60.

#84 at $1,000: names whose target is under the $1 order minimum stay in BIL. At the first
formation, 110 of 321 names cleared it, holding $915.61; the rest stays in BIL. #84 between quarterly rebuilds: holdings drift with prices. A re-entry after a VIX exit uses the
latest quarter's weights, drifted by price since that quarter's basket was built.

## Technical overlays (pre-registered; trials #86-#88)
Each runs as its own ledger next to e12_run12, on the same signals, with one extra entry condition
computed from closes and volume up to the signal close. They are not replacements and were fixed
before any forward fill.
- **#86 e12_sma50:** enter only if the signal close is above the 50-day simple moving average of closes.
- **#87 e12_rsi75:** skip the entry if 14-day RSI (Wilder) at the signal close is above 75.
- **#88 e12_volume:** enter only if the signal day's volume is above the average of the previous 20 days.
Each needs 60 closed trades, and is judged against e12_run12 and SPY.

## Records
- forward/paper/: each ledger's state (state_<ledger>.json), daily equity (<ledger>_equity.csv) and
  fills (<ledger>_fills.csv).
- forward/PAPER_STATUS.md: all ledgers against the SPY benchmark, after every run.
- forward/WEEKLY.md: a short summary added each Friday.
