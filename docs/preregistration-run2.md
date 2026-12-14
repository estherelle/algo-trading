# Run 2 pre-registration (written and committed before any run 2 result was seen)

Date: 2026-12-14. The owner asked for an edge over SPY. Run 1 tested 10 strategies and none
passed. To avoid picking a lucky winner, the candidates and rules below are fixed now, from
published sources, before testing. Each counts as a trial; after run 2 the total is 17.

## Pass/fail tests (unchanged from run 1, the handoff doc)

1. Out-of-sample (2018-01-01 on) Sharpe at least 0.5 and at least SPY's
2. Out-of-sample max drawdown smaller than SPY's
3. Out-of-sample Sharpe at double costs at least 0.3
4. In-sample Sharpe above 0 and above SPY's
5. Positive in at least 60% of calendar years

Added for run 2, because more trials have now been run:

6. Deflated Sharpe ratio (Bailey and Lopez de Prado) at least 0.95, counting all 17 trials,
   computed on the out-of-sample period with the excess-over-SPY daily returns.
7. Neighbor check, robustness only, never used to choose: the same rule with its main
   parameter moved one step either way (listed per candidate) must keep at least 70% of the
   out-of-sample Sharpe.

## Candidates (published parameters, not tuned)

Leveraged funds are simulated from the daily total return of the underlying index ETF:
`L x daily return - (L - 1) x (T-bill rate + 0.5%) / 252 - expense / 252`, expense 0.95% a
year. T-bill rate: Yahoo ^IRX (13-week). The simulation is checked against the real funds
(SSO, UPRO, QLD, TQQQ, TMF) over their live histories before any result is read. Cost per side
for a leveraged ETF: 10 bp (20 bp in the double-cost run).

| # | Name | Rule | Source | Neighbor check |
|---|---|---|---|---|
| 11 | LRS 2x | Hold 2x SPY when SPY closes above its 200-day average, else SHY. Daily signal, trade next close | Gayed and Bilello, "Leverage for the Long Run" (2016) | 150 / 250-day average |
| 12 | LRS 3x | Same with 3x SPY | same paper | 150 / 250-day average |
| 13 | TQQQ 200-day | Hold 3x Nasdaq-100 when QQQ is above its 200-day average, else SHY. **Hindsight flag**: Nasdaq-100 is chosen because it is what retail traders use now | popular retail rule (r/LETFs, r/algotrading) | 150 / 250-day average |
| 14 | HFEA | 55% 3x SPY, 45% 3x long Treasuries (TLT), rebalanced quarterly | Bogleheads "Hedgefundie's Excellent Adventure" (2019) | 50/50 and 60/40 split |
| 15 | GEM dual momentum | Month-end: if SPY's 12-month return beats SHY's, hold the better of SPY and EFA by 12-month return; else IEF | Antonacci, "Dual Momentum Investing" (2014) | 9 / 15-month lookback |
| 16 | VAA-G4 | Month-end 13612W momentum. If SPY, EFA, EEM, AGG are all positive, hold the best of them; else the best of LQD, IEF, SHY | Keller and Keuning, "Breadth Momentum and Vigilant Asset Allocation" (2017) | 1/3/6 vs 1/3/6/12 weighting not tested; skip neighbor |
| 17 | Vol-target SPY, 2x cap | Month-end: exposure = (SPY's long-run daily vol, expanding window to that date) / (last 21 days' vol), capped at 2x, via the 2x fund and SHY | Moreira and Muir, "Volatility-Managed Portfolios" (2017) | 10 / 42-day window |

Run 2 results will be reported for every candidate, pass or fail. If one passes, it does not
go live: next is the paid-data re-run, the `bt` cross-check, and the shadow period in the plan.

## Addendum, written after run 2 results and before this test was run

Candidate 13 (3x Nasdaq-100 with a 200-day filter) was the only one to beat SPY on return and
Sharpe out of sample, but it carries a hindsight flag. Validation on unseen history, not a new
trial: the same rule on the Nasdaq-100 price index (^NDX) and the S&P 500 (^GSPC, for LRS 3x)
from 1985-10 to 2003-07, before our main data window, covering the 2000-2002 crash. Cash earns
the 13-week T-bill rate (^IRX). Price indexes leave out dividends, which understates buy-and-hold
by about 1-2% a year and the leveraged funds by 2-6%. Pass: Sharpe above buy-and-hold of the
same index and max drawdown no worse than buy-and-hold's. No parameter changes.
