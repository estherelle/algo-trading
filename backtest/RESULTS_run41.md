# Run 41 results (trial #64): 13F "best ideas", S&P 500

Rules: docs/EDGES.md (run 41 pre-registration and amendment 1). Output: backtest/results_run41.txt.
Code: edges/f13_fetch.py (data), edges/run41.py (backtest). Data: SEC Form 13F data sets, 55 files
(filings from mid-2013 to November 2026), 31.7 million holdings rows of S&P 500 names from original
13F-HR reports filed within 46 days. Holdings matched to 352 tickers in mid-2013, rising to 500
of 503 members in 2026. Managers with at least 20 matched S&P 500 holdings: 1,809 in 2013, 5,522
in 2026. Distinct best ideas each quarter: 263-351. 54 quarterly formations, 2013-08-15 to
2026-11-16.

**Killed.** Two checks failed:
- The test drawdown (-20.8%) was deeper than SPY's at the same volatility (-19.6%).
- The equal-weight neighbor trailed SPY.

Test Sharpe 0.91 vs SPY 0.86 (p 0.31, bar 0.05/64 = 0.0008) and train 0.42 vs 0.39 both passed.
It also fails Rule B (the drawdown check). Trials after this run: 64.

| | Mid-2013 to 2019 Sharpe | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|
| SPY | 0.96 | 0.39 | 17.9% | 0.86 | -18.8% |
| #64 best idea, weighted by managers | 0.97 | 0.42 | 19.6% | 0.91 | -20.8% (SPY at same vol -19.6%) |
| neighbor best idea, equal weight | 0.93 | 0.41 | 13.2% | 0.64 | -16.9% |
| neighbor top 3 per manager | 0.99 | 0.41 | 18.2% | 0.88 | -19.3% |

- The manager-weighted portfolio is dominated by mega-caps: in mid-2026 Apple was 16%, then
  Nvidia, Berkshire, Alphabet. Many small advisers' "best idea" is a giant stock they overweight.
  So the portfolio is close to a more concentrated cap-weighted index, and its small edge over
  SPY comes from that concentration. It is not a broad stock-picking skill, as the equal-weight
  neighbor shows.
- The research's large premium (1991-2005, mutual funds only) does not show here. All 13F filers
  are included, many of them wealth advisers, and only S&P 500 stocks are covered.
- Matching: issuer names were matched to S&P 500 company names (amendment 1 fixed the matching
  before any returns were computed). The ticker-to-CIK map covers fewer departed companies in
  early years (352 of 497 members matched in 2013), which flatters the early history.
