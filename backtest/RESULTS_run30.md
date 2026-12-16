# Run 30 results (trials #49-#50): FINRA short interest (owner's plan, phase 2a)

Rules: docs/EDGES.md (run 30). Output: backtest/results_run30.txt. FINRA consolidated short
interest, 107 mid-month settlement dates (Jan 2018 to Nov 2026), about 487 S&P 500 members
matched a month; portfolio formed 8 business days after settlement, held a month, 0.07% per side.

**Both killed.** Trials after this run: 50.

| | Train 2020-2022 Sharpe | Test 2023 on: return a year | Sharpe | Worst loss | SPY worst loss at same vol |
|---|---|---|---|---|---|
| SPY | 0.39 | 17.7% | 0.84 | -18.8% | |
| #49 short interest falling (decile) | 0.34 | 6.4% | 0.19 | -18.5% | -18.3% |
| #50 lightly shorted (decile) | 0.57 | 19.1% | 0.77 | -20.5% | -23.2% |

- **#49:** stocks short sellers were covering trailed SPY badly after 2023. Covering tends to
  follow a rally that then fades.
- **#50:** came close. It beat SPY's return in both windows and its Sharpe in 2020-2022, with
  neighbors agreeing, but its test Sharpe was 0.77 vs 0.84. The lowest days-to-cover names
  are mostly the most heavily traded mega-caps, so this is close to a liquidity or mega-cap tilt.

Phase 2a is complete: nothing passes.
