# How people algo trade on their own, and what we can reuse

Researched 2026-12-14. Goal: use standard tools everywhere, so the only custom part is the
strategy. Release dates were checked on PyPI the same day; other points come from the web
pages listed at the end, mostly third-party blogs, so treat those as unverified.

## The common self-directed stack

Most solo systematic traders build the same five layers. Only layer 3 needs to be ours.

| Layer | What people use | Our choice |
|---|---|---|
| 1. Data | yfinance / Yahoo for prototyping; Tiingo, Norgate, Polygon or EODHD before real money | Yahoo now; a paid source before go/no-go (the plan already says this) |
| 2. Backtest engine | vectorbt (fast research), bt (monthly allocation), backtesting.py, backtrader (stalled), QuantConnect LEAN, NautilusTrader | Keep our small pandas engine; cross-check monthly strategies with **bt** |
| 3. Strategy | the only edge | `backtest/backtest.py` signal functions |
| 4. Reporting | quantstats, pyfolio-reloaded, empyrical-reloaded | **quantstats** tear sheets |
| 5. Execution | broker API (Alpaca, IBKR), LEAN/Lumibot live, or now broker MCP + an AI agent | Robinhood's official MCP via Claude Code, trade approvals on |

### Library status (PyPI, 2026-12-14)

| Library | Latest | Last release | Use for us |
|---|---|---|---|
| vectorbt | 1.2.2 | 2026-11-28 | parameter sweeps and robustness checks (neighbor test) |
| bt | 1.4.1 | 2026-10-10, MIT | independent re-implementation of monthly allocation rules |
| quantstats | 0.0.86 | 2026-09-27 | tear sheets: rolling Sharpe, worst month, drawdown table |
| pyfolio-reloaded / empyrical-reloaded | 0.10.3 / 0.7.3 | Dec / Nov 2026 | alternative metrics |
| yfinance | 1.8.0 | 2026-11-03, Apache-2.0 | if Yahoo's raw chart API breaks |
| pandas_market_calendars | 5.7.2 | 2026-12-14, MIT | true last-trading-day-of-month for live signals |
| skfolio / riskfolio-lib | 1.17.1 / 7.4.1 | Dec / Nov 2026, BSD | only if we move beyond inverse-vol sizing |
| NautilusTrader | 1.231.0 | 2026-12-14, LGPL | overkill: built for intraday and order-book strategies |
| LEAN (QuantConnect) | 1.0.235 | 2026-12-04 | full platform; no Robinhood MCP execution path |
| Lumibot | 4.6.125 | 2026-12-13, GPL-3.0 | backtest-to-live bot framework; GPL |
| backtrader | 1.9.78.123 | 2023-04-19 | avoid: no release in 3.5 years |
| freqtrade | 2026.11 | 2026-11-30 | crypto only |

**Why not switch to a big framework?** Our strategies are monthly ETF rotations with a
handful of symbols. LEAN, Nautilus and Lumibot pay off for intraday trading or many brokers.
For us they add a learning curve without changing results. The plan's rule "one signal
module drives both backtest and live order list" is easiest with plain pandas.
A second, independent implementation in `bt` is the cheapest guard against engine bugs
(run 1 had one, see `backtest/RESULTS.md`).

## Robinhood agentic trading: what already exists

- **Robinhood's official MCP** (agent.robinhood.com/mcp/trading). Third-party references list
  53 to 94 tools, including `get_equity_historicals` (OHLCV bars), `review_equity_order`
  (simulates an order with the live quote and price collar, places nothing), place/cancel,
  and order history. No published rate limit; Robinhood can disconnect for excessive
  market-data use, and bursts reportedly get HTTP 429.
  **Use `review_equity_order` for every proposed order**; that is the pilot step in the plan.
- **Open-source projects built on it** (third-party, unaudited; read before using any code):
  - `yashpatel-py/robinhood-trading-agent-skills`: a SKILL.md for research, portfolio/P&L
    monitoring and pre-trade order review. Closest to our model; worth adapting as a
    Claude Code skill.
  - `gsandeep1231/robinhood_claude_agentic_trading_public`: a Claude Code workspace whose
    CLAUDE.md requires confirmation before every order. Same pattern as our CLAUDE.md.
  - `Michael-A-Costa/agentic-trading`: research and backtesting with a dry-run flag and kill
    switch.
  - `OpenTradeOSS/OpenTrade`: macOS harness for 24/7 autonomous trading through the MCP.
    **Does not fit**: it is built for unattended orders, and our plan keeps approvals on.
  - `kevin1chun/robinhood-for-agents`, `Oft3r/agentic-trading-desk-mcp`: other examples.
- No paper trading on Robinhood. For the shadow stage, log signals and the
  `review_equity_order` quotes; an Alpaca paper account is an optional extra if we want
  simulated fills.

## The usual workflow, mapped to the plan

1. Monthly job after the last close (GitHub Actions cron or local cron): download prices,
   compute target weights, write an order list. Places nothing.
2. Claude Code with the Robinhood MCP reads positions, diffs them against targets, runs
   `review_equity_order` on each order, applies the risk limits, and shows a summary.
3. The owner places orders in the Robinhood app.
4. Log every signal, review and fill (SQLite), and compare live to backtest monthly.

The Faber-style tactical allocation notebook from Concretum Group (data, signals, sizing,
IBKR orders in one notebook) is a public example of the same monthly loop.

## What experienced retail traders say

Recurring advice, mostly anecdotal: keep rules simple; most retail backtests are overfit;
count every trial (Deflated Sharpe); walk-forward beats one train/test split; costs and
position sizing matter more than entry tweaks. All of these are already in the plan.

## Recommended next steps

1. Add a `bt` re-implementation of trend, sector momentum and 60/40 (with a real monthly
   rebalance) and check it matches our engine within a few basis points a year.
2. Add quantstats tear sheets for SPY vs each candidate.
3. Decide, as the owner, whether the goal is "beat SPY" (nothing passed) or "SPY-like
   risk-adjusted return with much smaller drawdowns" (trend is closest), and set that before
   any new trial. Any new rule counts as a new trial in `docs/run-log.md`.
4. Only after a strategy passes: the shadow job (step 1 of the workflow above).

## Sources

- [Python paper trading frameworks compared (gist)](https://gist.github.com/rmbell09-lang/01281551ac4672bd5d1a42bb58575144)
- [Best algorithmic trading software 2026 (quantt)](https://www.quantt.co.uk/resources/best-algorithmic-trading-software)
- [Backtesting platforms compared (alltradingtools)](https://alltradingtools.com/backtesting/)
- [Backtrader vs vectorbt vs zipline-reloaded (DEV)](https://dev.to/pickuma/python-backtesting-frameworks-compared-backtrader-vectorbt-and-zipline-reloaded-41l8)
- [yfinance alternatives 2026 (DEV)](https://dev.to/tildalice/yfinance-alternatives-2026-7-free-apis-compared-o4g)
- [OpenTrade](https://github.com/OpenTradeOSS/OpenTrade)
- [robinhood-trading-agent-skills](https://github.com/yashpatel-py/robinhood-trading-agent-skills)
- [robinhood_claude_agentic_trading_public](https://github.com/gsandeep1231/robinhood_claude_agentic_trading_public)
- [Michael-A-Costa/agentic-trading](https://github.com/Michael-A-Costa/agentic-trading)
- [robinhood-for-agents](https://github.com/kevin1chun/robinhood-for-agents)
- [Robinhood: Trading with your agent](https://robinhood.com/us/en/support/articles/trading-with-your-agent/)
- [Robinhood MCP tools reference (Coil)](https://coil.trade/learn/robinhood-mcp-tools)
- [Robinhood agentic trading: setup, limits (jorgai)](https://jorgai.com/blog/robinhood-agentic-trading-mcp)
- [Global Tactical Asset Allocation automated with Python and IBKR (Concretum)](https://concretumgroup.substack.com/p/global-tactical-asset-allocation)
- [r/algotrading: algo trading journeys (Dec 2024)](https://redlib.hyperreal.coffee/r/algotrading/comments/1hpyqcb/tell_me_your_algotrading_journey_what_worked_for)
- [r/Trading: lessons from 10 years of algo trading](https://redlib.hyperreal.coffee/r/Trading/comments/1i8vrua/a_few_lessons_learned_from_10_years_of_algo)
- [Why your backtest lies (TradingView)](https://www.tradingview.com/ideas/outofsample)
