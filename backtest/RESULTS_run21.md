# Run 21 results: #35's procedure on unseen years, 2013-2019

Rules: docs/EDGES.md (run 21). Output: backtest/results_run21.txt. Nothing changed from #35.
10,769 earnings events 2011-2019, 99% dated by the 8-K earnings release. Price coverage of
members was 86% (2012) to 94% (2019).

**Confirms #35, weakly.**

| 2013-2019 | Return a year | Volatility | Sharpe | Worst loss | SPY worst loss at same vol |
|---|---|---|---|---|---|
| SPY | 14.6% | 12.8% | 1.07 | -19.3% | |
| #35 procedure | 9.7% | 7.9% | 1.12 | -9.1% | -12.0% |

Both conditions hold: the Sharpe is above SPY's and the drawdown is smaller than SPY's at the same
volatility. The Sharpe margin is small (+0.05, p 0.44), and 7 of the 9 fixed settings also
beat SPY's Sharpe. Missing delisted names flatter these years.

Across 2013-2026 the release-day earnings-drift rule shows the same pattern in all three
windows: a slightly higher Sharpe than SPY, about 60% of its volatility, roughly half its
worst loss, and lower returns. It is a lower-risk way to hold large-cap stocks, not a way to
earn more than SPY. Trading it needs EPS on release day (the press release).
