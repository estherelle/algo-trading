# Runs 61-62 results (trials #84-#85): near-miss combinations with the VIX term-structure filter

Rules: docs/EDGES.md (runs 61-62 pre-registration, which discloses that both were chosen after
seeing the parts' results). Output: backtest/results_run61.txt. Code: edges/run61.py, plus run 41's
daily returns cached with RUN41_SAVE. While caching, a file-pattern fix in run41.py kept the small/mid
13F files out. Run 41's output was reproduced exactly; only SPY's latest price changed. Trials after
these runs: 85.

**#84 13F best ideas + VIX filter: killed on the full rule (neighbors), passes Rule B.** It passed
three of the four checks:
- test Sharpe 0.915 vs SPY 0.851;
- test drawdown -13.9%, against -15.8% for SPY at the same volatility;
- train Sharpe 0.46 vs 0.39.

Both neighbor thresholds had the opposite sign (0.74 and 0.78 vs 0.85), so the result depends on
the exact threshold. p 0.43 (bar 0.05/85 = 0.0006). Under the owner's Rule B (only the two test
conditions, for candidates) it passes, like #35 did.

| | 2013-2019 Sharpe (SPY 0.96) | Train 2020-2022 (SPY 0.39) | Test 2023 on: return a year (SPY 17.8%) | Sharpe (SPY 0.85) | Worst loss (SPY -18.8%) |
|---|---|---|---|---|---|
| #84 VIX/VIX3M below 1 | 0.75 | 0.46 | 16.7% | 0.92 | -13.9% (SPY at same vol -15.8%) |
| neighbor below 0.95 | 0.61 | 0.36 | 13.3% | 0.74 | -15.0% |
| neighbor below 1.05 | 0.91 | 0.65 | 15.6% | 0.78 | -17.6% |
| #64 unfiltered (for reference) | 0.97 | 0.42 | 19.6% | 0.91 | -20.8% |

**#85 SPHQ + VIX filter: killed.** Test Sharpe 0.76 vs 0.85, train 0.36 vs 0.39, and a deeper test
drawdown at the same volatility. The filter hurt SPHQ: unfiltered SPHQ had Sharpe 0.88 from 2023 on,
with a -16.6% worst loss (reported only; #53's ledger tracks it).

| | 2006-2019 Sharpe (SPY 0.52) | Train 2020-2022 | Test 2023 on: return a year | Sharpe | Worst loss |
|---|---|---|---|---|---|
| #85 VIX/VIX3M below 1 | 0.53 | 0.36 | 14.2% | 0.76 | -15.8% (SPY at same vol -15.5%) |
| neighbor below 0.95 | 0.58 | 0.28 | 10.4% | 0.53 | -17.6% |
| neighbor below 1.05 | 0.57 | 0.51 | 15.1% | 0.78 | -14.8% |

- Reading: #84's pass on three checks comes from the exact threshold of 1.0. Its own history
  (2013-2019) trails SPY, and its unfiltered base already had most of the test edge. It is the
  strongest candidate in this project under Rule B, but it is a selection on seen results with a
  fragile neighbor profile. It would need a forward record before any live use.
