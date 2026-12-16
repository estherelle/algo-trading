# Run 37 results (trial #60): Lazy Prices, 10-K text similarity, S&P 500

Rules: docs/EDGES.md (run 37 pre-registration). Output: backtest/results_run37.txt. Code:
edges/lazy_fetch.py (data), edges/run37.py (backtest). Each month end from 2013: S&P 500
members whose latest 10-K came out in the past 12 months, ranked by the cosine similarity of
its word counts with the same company's previous 10-K. The top quintile (most similar) is held
equal weight for the month, with 0.07% per side on names that change. Data: 8,849 10-K primary
documents parsed (612 companies, filed 2011-01 to 2026-12, no download errors), 8,237
similarity values, median 417 stocks ranked per month (min 321).

**Killed.** Test Sharpe below SPY's, and test MaxDD not smaller than SPY's at the same
volatility. Train passed and both neighbors had the same sign. Test p = 0.81 (bar 0.05/60 =
0.0008). Trials after this run: 60.

| | 2013-2019 Sharpe | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|
| SPY | 1.07 | 0.39 | 17.9% | 0.85 | -18.8% |
| #60 top quintile (most similar) | 1.02 | 0.48 | 12.3% | 0.57 | -17.9% |
| neighbor top tercile | 0.98 | 0.47 | 12.4% | 0.58 | -17.1% |
| neighbor top decile | 1.07 | 0.40 | 13.6% | 0.64 | -17.0% |

- Companies that barely changed their 10-K ("non-changers") beat SPY a little in 2020-2022,
  but they trailed it by about 5-6 points a year from 2023 on. All three cutoffs got about the
  same result, so this is not a cutoff effect: the long side simply has no edge here.
- This matches the warning written before the run: in the paper most of the return comes from
  shorting the companies that change their reports a lot. The long-only side is close to an
  equal-weight S&P 500 portfolio, and it lagged a cap-weighted index led by a few big
  growth stocks.
- Caveats: similarity uses raw word counts, so common words dominate it (median 0.999), but
  it still ranks the stocks. As in run 28, the ticker-to-CIK map links 615 of the 848 tickers
  that have been in the index since 2010 (many of the missing ones are companies that left the
  index or changed ticker).
