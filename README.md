# algo-trading

Backtests and, later, signal code for a small long-only Robinhood agentic (MCP) account.
The edge is meant to be the strategy; everything else uses standard tools
(see [docs/RESEARCH.md](docs/RESEARCH.md)).

**Status (2026-12-14): no strategy passes.** Out of sample (2018 to now), none beat SPY
buy-and-hold on return or on Sharpe. Details: [backtest/RESULTS.md](backtest/RESULTS.md).

Backtesting only. No code here places orders; the owner places every live order in the
Robinhood app with trade approvals on. Rules for Claude sessions: [CLAUDE.md](CLAUDE.md).

## Run it

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cd backtest
python backtest.py --download --source yahoo > results.txt   # ~2 min; caches ./data
python evaluate.py | tee evaluation.txt                       # applies the pass/fail rules
```

## Layout

- `backtest/backtest.py`: data download, strategy signals, daily simulation engine
- `backtest/evaluate.py`: pass/fail tests from the handoff doc
- `backtest/RESULTS.md`, `results.txt`, `evaluation.txt`: run 1 output
- `docs/RESEARCH.md`: how others do this, and which tools we reuse
- `docs/run-log.md`: every backtest trial

## Background

- Strategy research and go-live plan: "Robinhood algo trading plan" (Claude doc)
- Backtest spec: "Backtest handoff for Claude Code" (Claude doc)
