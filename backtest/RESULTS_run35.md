# Run 35 results (trial #57): microcap earnings drift (owner's third plan)

Rules: docs/EDGES.md (run 35). Output: backtest/results_run35.txt. Companies below the NYSE
20th-percentile market value (Ken French breakpoints; $484M-$1,120M by year), 756-1,740 a year in
the free data. Filters: close of at least $2, 20-day dollar volume of at least $250,000, at least 2
years of price history. 12,611 eligible earnings surprises, 1,304 signals. 0.75% per side.

**Killed at stage 1** (XBRL EPS, an upper bound). Stage 2 was not needed. Trials after this run: 60
(#58-#59 were run before this write-up; #60 is in progress).

| | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|
| SPY | 0.39 | 17.7% | 0.85 | -18.8% |
| IWM | 0.23 | 11.8% | 0.42 | -27.5% |
| #57 hold 60 | 0.47 | 10.4% | 0.35 | -28.0% |
| hold 30 | 0.45 | 8.4% | 0.29 | -18.1% |
| hold 90 | 0.51 | 8.2% | 0.27 | -30.6% |
| hold 60 at 1.5% per side | 0.29 | 4.8% | 0.12 | -29.2% |

- **2020-2022:** microcap drift beat SPY and the small-cap index (Sharpe 0.47 vs 0.39 and 0.23) at
  0.75% per side, consistent with the research that drift survives in the smallest stocks.
- **After 2023** it fell behind SPY at every hold, roughly tracking IWM, even with look-ahead EPS in
  its favor. At 1.5% per side, realistic for the least liquid names, most of the edge is gone even
  in 2020-2022.
- **Survivorship:** free prices miss companies that died (47% of 2020 earnings filers of all sizes;
  more among microcaps). SEC EDGAR has their filings but not their prices, so they cannot be added.
  This flatters the result, which still fails.
