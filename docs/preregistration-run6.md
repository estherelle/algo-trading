# Run 6 pre-registration: big-company momentum and low variance on Ken French's data (before any data)

Date: 2026-12-15. Written after runs 4 and 5 were stopped by their coverage rule (no returns
seen) and before any file from Ken French's data library was downloaded. Trials after run 6: 19.

## Why this data

Free stock-by-stock prices cannot rebuild the S&P 500 before about 2019 (run 4 log). Kenneth
French's data library publishes, free, monthly returns of portfolios built from the full CRSP
database, which includes dead companies, back to 1926. Its "big" portfolios hold stocks above
the NYSE median size and are value weighted, so they are long-only, large-company and
survivor-bias-free. Using them lets each idea be judged on decades of data published after
the idea, instead of 9 years.

## Candidates

| # | Name | Portfolio (French library, monthly, value weighted) | Source | Claim | Published | Out-of-sample from | Neighbors |
|---|---|---|---|---|---|---|---|
| 18 | Big-company momentum | "6 Portfolios Formed on Size and Momentum (2 x 3)": BIG HiPRIOR (big stocks, top 30% of 12-2 month past return) | Jegadeesh and Titman (1993); Fama and French (2012) | Return | March 1993 | July 1993 | "25 Portfolios Formed on Size and Momentum (5 x 5)": BIG PRIOR5 (ME5 PRIOR5) and ME4 PRIOR5 |
| 19 | Big-company low variance | "25 Portfolios Formed on Size and Variance (5 x 5)": ME5 VAR1 (largest fifth, lowest-variance fifth) | Ang, Hodrick, Xing and Zhang (2006); Baker, Bradley and Wurgler (2011) | Risk | February 2006 | March 2006 | ME5 VAR2 and ME4 VAR1 |

If a named file or column does not exist as described, the closest file with the same
construction is used and the change is written in this document before any return is printed.

Benchmark: the market (French "Mkt-RF" + "RF", all CRSP stocks value weighted), which tracks
SPY closely. Cash and the risk-free rate: "RF". A second check over 2018 on uses the same
series (the period the earlier runs judged).

## Costs (fixed now; the library returns are before costs)

Cost per year = 2 x assumed one-way turnover x 10 bp per side, taken off monthly; doubled for
the 2x-cost test.

- #18 momentum: assumed one-way turnover 200% a year (big-stock momentum portfolios replace
  roughly a sixth of holdings a month), so 0.40% a year, 0.80% at double cost.
- #19 low variance: assumed 100% a year, so 0.20% a year, 0.40% at double cost.
- The cost at which each candidate's excess return over the market falls to zero is reported.

## Tests (run 2's seven, adapted to monthly data)

All on the out-of-sample period (from publication) unless stated:

1. Sharpe >= 0.5 and >= the market's.
2. Maximum drawdown (monthly) smaller than the market's.
3. Sharpe at double cost >= 0.3.
4. In-sample (from the portfolio's first month to publication) Sharpe > 0 and > the market's.
5. At least 60% of calendar years positive.
6. Luck test, by claim:
   - #18 (return): deflated Sharpe of monthly returns in excess of the market >= 0.95,
     counting 19 trials (the 17 earlier daily trials' excess Sharpe ratios, scaled to
     monthly by sqrt(21), plus run 6's).
   - #19 (risk): Sharpe higher than the market's with a one-sided Jobson-Korkie/Memmel
     p-value below 0.05 / 19.
7. Both neighbors keep at least 70% of the candidate's out-of-sample Sharpe.

Pass = all seven. Also reported, not tested: the same statistics over 2018 on, and the live
ETFs a $1,000 account could buy for each idea (SPMO, MTUM; SPLV, USMV) against SPY since
each ETF began, to show the gap between the paper portfolio and something tradable.

## What this can and cannot show

A pass shows the idea held up for decades after it was published, in big stocks, after
assumed costs. It does not test a specific ETF's rules; that gap is what the ETF comparison
and the forward test are for.

## Note on column names (after download, before any return was printed)

The files label the corner portfolios differently from the table above: in the 25 size-momentum
file ME5 PRIOR5 is "BIG HiPRIOR" (ME4 PRIOR5 is "ME4 PRIOR5"); in the 25 size-variance file
ME5 VAR1 is "BIG LoVAR". Value-weighted monthly sections are used. Files are from the 202610
CRSP database (data to October 2026). The variance file says its portfolios are re-formed
every month-end; the turnover assumption above is kept as written, and the break-even cost is
reported so a higher real turnover can be judged.
