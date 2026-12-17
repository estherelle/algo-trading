# algo-trading

Backtests and, later, signal code for a small long-only Robinhood agentic (MCP) account.
The edge is meant to be the strategy; everything else uses standard tools
(see [docs/RESEARCH.md](docs/RESEARCH.md)).

**Status (2026-12-16): no backtest passes the owner's full rule in 85 trials (one provisional pass, #35, and one Rule B pass, #84). Backtesting has stopped; the best strategies are now paper traded forward with realistic fills (forward/PAPER_RULES.md, forward/PAPER_STATUS.md), plus three pre-registered technical overlays (#86-#88).** (#35, walk-forward optimized earnings drift,
[backtest/RESULTS_run19.md](backtest/RESULTS_run19.md)): not yet tradable with free data and could be luck (p 0.37), though it also held, weakly, on unseen 2013-2019
([backtest/RESULTS_run21.md](backtest/RESULTS_run21.md)); with EPS read from press releases (tradable) it fails 2020-2022
and only just beats SPY after 2023 ([backtest/RESULTS_run22.md](backtest/RESULTS_run22.md)); small/mid-cap surprise drift (#37) was killed
([backtest/RESULTS_run23.md](backtest/RESULTS_run23.md)); option spreads (#38-#40) were killed ([backtest/RESULTS_run24.md](backtest/RESULTS_run24.md)); the earnings
announcement premium (#41) was killed ([backtest/RESULTS_run25.md](backtest/RESULTS_run25.md)); S&P 500 insider cluster
buying (#42) and its small/mid-cap version (#43) were killed ([backtest/RESULTS_run26.md](backtest/RESULTS_run26.md),
[backtest/RESULTS_run27.md](backtest/RESULTS_run27.md)); net share buybacks (#44) were killed ([backtest/RESULTS_run28.md](backtest/RESULTS_run28.md)); the risk-managed
SPY core (#45-#48: trend filters, volatility target, dual momentum) was killed ([backtest/RESULTS_run29.md](backtest/RESULTS_run29.md)); FINRA short-interest signals
(#49-#50) were killed ([backtest/RESULTS_run30.md](backtest/RESULTS_run30.md)); small-cap profitability and momentum
(#51-#52, French data since 1963) were killed on 2023 on ([backtest/RESULTS_run31.md](backtest/RESULTS_run31.md)); large-cap profitability (#53) missed only
on 2023-on Sharpe, 1.18 vs 1.24 ([backtest/RESULTS_run32.md](backtest/RESULTS_run32.md)); quality with a volatility
target (#55) and SPY with a market-neutral factor sleeve (#56) were killed ([backtest/RESULTS_run33.md](backtest/RESULTS_run33.md),
[backtest/RESULTS_run34.md](backtest/RESULTS_run34.md)); microcap earnings drift (#57) and FRED credit-spread and yield-curve filters (#58-#59) were killed
([backtest/RESULTS_run35.md](backtest/RESULTS_run35.md),
[backtest/RESULTS_run36.md](backtest/RESULTS_run36.md)); Lazy Prices, long-only 10-K text similarity (#60), was killed
([backtest/RESULTS_run37.md](backtest/RESULTS_run37.md)); the dividend month premium (#61), sector-ETF momentum (#62) and the high-volume return premium (#63) were killed, 13F best ideas (#64) failed only the drawdown and neighbor checks, sector seasonality (#65) small/mid-cap 13F best ideas (#66), the Halloween effect (#67), low accruals (#68) unlevered risk parity (#69), S&P 500 deletions (#70) the spin-off ETF (#71), dividend initiations (#72), post-split drift (#73) option-expiration week (#74), weekly reversal (#75) country momentum (#76), VIX term-structure timing (#77, a near-miss) aggregate insider buying (#78), the FOMC cycle (#79) aggregate short interest (#80) Russell 1000-to-2000 movers (#81), trend with an inverse ETF (#82) short volatility via SVXY (#83) and SPHQ with a VIX filter (#85) were killed; 13F best ideas with a VIX filter (#84) passed three of four checks, failed the neighbor check and passes Rule B
([backtest/RESULTS_run38.md](backtest/RESULTS_run38.md), [backtest/RESULTS_run39.md](backtest/RESULTS_run39.md), [backtest/RESULTS_run40.md](backtest/RESULTS_run40.md), [backtest/RESULTS_run41.md](backtest/RESULTS_run41.md), [backtest/RESULTS_run42.md](backtest/RESULTS_run42.md), [backtest/RESULTS_run43.md](backtest/RESULTS_run43.md), [backtest/RESULTS_run44.md](backtest/RESULTS_run44.md), [backtest/RESULTS_run47.md](backtest/RESULTS_run47.md), [backtest/RESULTS_run49.md](backtest/RESULTS_run49.md), [backtest/RESULTS_run50.md](backtest/RESULTS_run50.md), [backtest/RESULTS_run51.md](backtest/RESULTS_run51.md), [backtest/RESULTS_run52.md](backtest/RESULTS_run52.md), [backtest/RESULTS_run54.md](backtest/RESULTS_run54.md), [backtest/RESULTS_run56.md](backtest/RESULTS_run56.md), [backtest/RESULTS_run58.md](backtest/RESULTS_run58.md), [backtest/RESULTS_run59.md](backtest/RESULTS_run59.md), [backtest/RESULTS_run61.md](backtest/RESULTS_run61.md)); its tradable 10-Q-date version (#36) was killed
([backtest/RESULTS_run20.md](backtest/RESULTS_run20.md)); paper trading
of the tradable version is running ([forward/PEAD_STATUS.md](forward/PEAD_STATUS.md)). Earlier: Run 1 (plan strategies):
[backtest/RESULTS.md](backtest/RESULTS.md). Run 2 (published "beat SPY" strategies, including
leveraged-ETF trend rules): [backtest/RESULTS_run2.md](backtest/RESULTS_run2.md). Runs 4-5
(S&P 500 stock picking) could not be run: free prices cover too few of the companies that
were in the index before 2019. Run 6 (big-company momentum and low variance on 1927-2026
survivor-bias-free data): [backtest/RESULTS_run6.md](backtest/RESULTS_run6.md); momentum
matched the market after publication, low variance cut drawdowns but returned less. Run 7
(value + momentum mix): +0.9% a year over the market, far from the luck bar
([backtest/RESULTS_run7.md](backtest/RESULTS_run7.md)). Run 8 (small-company value): more
return than the market but more risk and a lower Sharpe ([backtest/RESULTS_run8.md](backtest/RESULTS_run8.md)). Run 9 (edges-first review,
[docs/EDGES.md](docs/EDGES.md)): turn-of-month, overnight, pre-holiday and gap-down rules in SPY
all killed ([backtest/RESULTS_run9.md](backtest/RESULTS_run9.md)). Run 10: pre-FOMC drift killed
([backtest/RESULTS_run10.md](backtest/RESULTS_run10.md)). Run 11: intraday momentum killed
([backtest/RESULTS_run11.md](backtest/RESULTS_run11.md)). Run 12: large-cap earnings drift, the closest
so far, killed by its neighbor check ([backtest/RESULTS_run12.md](backtest/RESULTS_run12.md)); its free-data-tradable version (run 13)
is weaker and also killed ([backtest/RESULTS_run13.md](backtest/RESULTS_run13.md)). Run 14: drift after the earnings-day
price reaction killed ([backtest/RESULTS_run14.md](backtest/RESULTS_run14.md)). Run 15: the same idea in
small/mid caps killed ([backtest/RESULTS_run15.md](backtest/RESULTS_run15.md)). Run 16: SPY after VIX
spikes killed ([backtest/RESULTS_run16.md](backtest/RESULTS_run16.md)). Run 17: buying SPY's overnight
gap-downs killed ([backtest/RESULTS_run17.md](backtest/RESULTS_run17.md)). Run 18: selling S&P 500
options (put-writing, covered calls) killed ([backtest/RESULTS_run18.md](backtest/RESULTS_run18.md)).
With 9 years of out-of-sample data, a real edge would need to beat SPY by roughly 5% a year to
be told apart from luck; nothing tested comes close once tested on unseen data.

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

## Forward test (paper)

`python forward/shadow.py` logs each month-end signal for the vol-target 2x SPY and 10-month
trend strategies and tracks a paper $1,000 against SPY. It runs after each US close in GitHub
Actions once the repo is on GitHub. Current state: [forward/STATUS.md](forward/STATUS.md).
Rules: [docs/forward-test.md](docs/forward-test.md).

## Run 3: small-company strategies (waiting for data)

Earnings drift and Piotroski F-score on small US stocks, pre-registered in
[docs/preregistration-run3.md](docs/preregistration-run3.md). Needs Sharadar data from
Nasdaq Data Link, which includes delisted companies:

```bash
python -m smallcap.test_synthetic        # checks: no look-ahead, delisting haircut, planted effect
python -m smallcap.data download         # needs the Nasdaq Data Link key (X-Api-Token)
python -m smallcap.run3 > backtest/results_run3.txt
```

## Layout

- `backtest/backtest.py`: data download, strategy signals, daily simulation engine
- `backtest/evaluate.py`: pass/fail tests from the handoff doc
- `backtest/candidates.py`, `validate_1985.py`: run 2 candidates and the 1985-2003 check
- `backtest/RESULTS.md`, `results.txt`, `evaluation.txt`: run 1 output
- `smallcap/`: run 3 data loader, strategies, simulator and checks
- `forward/`: paper forward test
- `docs/RESEARCH.md`: how others do this, and which tools we reuse
- `docs/run-log.md`: every backtest trial

## Background

- Strategy research and go-live plan: "Robinhood algo trading plan" (Claude doc)
- Backtest spec: "Backtest handoff for Claude Code" (Claude doc)
