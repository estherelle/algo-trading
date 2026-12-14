# Backtest results, run 1 (2026-12-14)

The report asked for in the "Backtest handoff for Claude Code" doc, in its order.
Data: Yahoo chart API, dividend- and split-adjusted, 1998-01-02 to 2026-12-14.
All strategies are compared from the first date they share, 2003-08-01.

## 1. Answer

**No strategy passes, and none beat SPY out of sample (2018-01-01 to 2026-12-14) on raw
return or on risk-adjusted terms.** The closest is sector momentum with no filter: 12.3% a year
against SPY's 12.9%, with a smaller drawdown (-30% vs -34%), but a slightly lower Sharpe
(0.60 vs 0.63) and a weaker in-sample Sharpe than SPY. The trend strategies cut the worst
drawdown from 34% to about 11%, but gave up too much return to match SPY's Sharpe.

## 2. Out of sample, 1x costs

| Strategy | CAGR % | Vol % | Sharpe | Max DD % | $1,000 became | Result (first test failed) |
|---|---:|---:|---:|---:|---:|---|
| SPY buy and hold (benchmark) | 12.91 | 19.09 | 0.63 | -33.72 | 2,963 | benchmark |
| 60/40 SPY/IEF (benchmark) | 10.73 | 15.00 | 0.62 | -24.64 | 2,489 | fail: OOS Sharpe below SPY's (only failure) |
| Trend (12m TSMOM) | 3.86 | 6.26 | 0.32 | -10.46 | 1,404 | fail: OOS Sharpe < 0.5 |
| Trend (10m SMA) | 4.59 | 5.89 | 0.46 | -10.77 | 1,494 | fail: OOS Sharpe < 0.5 (only failure) |
| Sector momentum + filter | 5.65 | 14.57 | 0.32 | -23.21 | 1,635 | fail: OOS Sharpe < 0.5 |
| Sector momentum, no filter | 12.26 | 19.30 | 0.60 | -30.23 | 2,815 | fail: OOS Sharpe below SPY's |
| Index mean reversion | 3.06 | 7.31 | 0.18 | -9.83 | 1,310 | fail: OOS Sharpe < 0.5 |
| SPY 10m SMA timing | 6.03 | 13.47 | 0.36 | -29.16 | 1,689 | fail: OOS Sharpe < 0.5 (only failure) |
| Stock momentum top 10 + filter* | 4.84 | 17.85 | 0.24 | -30.56 | 1,526 | fail: OOS Sharpe < 0.5 |
| Blend 50/35/15 | 4.58 | 7.95 | 0.36 | -12.60 | 1,493 | fail: OOS Sharpe < 0.5 |

\* Survivorship bias: the stock list holds only companies that still trade, so these
numbers are better than reality.

Full test-by-test detail is in `evaluation.txt` (from `python evaluate.py`).

## 3. Double costs (no winner, so SPY and the closest strategy)

| Strategy | CAGR % | Vol % | Sharpe | Max DD % | $1,000 became |
|---|---:|---:|---:|---:|---:|
| SPY buy and hold | 12.91 | 19.09 | 0.63 | -33.72 | 2,963 |
| Sector momentum, no filter | 11.72 | 19.31 | 0.57 | -30.23 | 2,695 |

## 4. results.txt

See [`results.txt`](results.txt), committed unedited.

## 5. Download summary and warnings

```
falling back to Yahoo for 72 symbols
downloaded 72 of 72 symbols; missing: []
```

No dividend warning (SPY's 2010-2019 growth looks like total return).

## 6. Things that looked wrong

1. **Bug fixed before these numbers (engine only, no strategy change).** The first run gave
   all-NaN rows for 5 strategies. Prices start in 1998, but the cash ETF SHY only starts on
   2002-07-30. A strategy that moved to cash before then bought nothing, equity went to $0,
   and it never recovered. The synthetic-data check missed this because all its series
   started on the same day. Fix in `run()`: a simulation starts once SHY has a price and
   every asset it holds has a price; it now stops with an error if equity ever reaches 0.
   The comparison window (from 2003-08-01) did not change.
2. **60/40 never rebalances.** Its target is always 60/40, so the engine sees "no change"
   and never trades after the first day; turnover prints as 0. It is really a 60/40 start
   left to drift toward SPY. Treat it as a buy-and-hold mix, not a monthly-rebalanced 60/40.
   Rebalancing would usually lower its return a little and its risk a little.
3. **The blend trades almost daily** (turnover 22x a year): any change in its 15%
   mean-reversion slice rebalances the whole portfolio, including the trend and sector parts.
   That overstates its costs compared with running the three parts separately.
4. **Mean reversion**: 432 entries in total (SPY 218, QQQ 214), well above the 100-trade
   floor. It turns negative at double costs (Sharpe -0.06), so costs eat its edge.
5. **Sector filter cost a lot out of sample.** The SPY 10-month filter sat in cash through
   whipsaws: in 2022 the unfiltered version made +8.3% (energy), the filtered one lost 10.8%.
6. **Large daily moves** in the stock list (MS +87% on 2008-10-13, AIG, C in 2008-09) match
   real events, not data errors.
7. 2026 is a partial year (to 2026-12-14) and counts in the "% of years positive" test.

## What this means for the plan

- Over 2018-2026, a strong, mostly uninterrupted US bull market, plain SPY was very hard
  to beat on Sharpe. That matches the plan's warning that published edges shrink.
- If the goal is "SPY-like returns with much less pain", nothing here does it. If it is
  "much less pain, accept lower returns", 10-month-SMA trend is the cleanest candidate
  (max drawdown about 11% vs 34%; in 2008 it made +5.9% while SPY lost 36.8%), but it failed
  the Sharpe bar, so under the rules it stays off.
- Per the handoff rules, no parameters were changed to make anything pass.
