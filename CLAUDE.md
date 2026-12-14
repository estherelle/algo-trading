# Rules for Claude sessions in this repo

- Backtesting and signal code only. Never place, change or cancel a Robinhood order.
  The owner reviews and places every live order in the Robinhood app with trade approvals on.
- Do not tune strategy parameters to backtest results. Parameters come from the published
  research cited in docs/. A changed rule is a new trial: log it in docs/run-log.md.
- Judge strategies out of sample (2018 on) and at double costs, using backtest/evaluate.py.
- Never commit account data, API keys or Robinhood MCP output.
