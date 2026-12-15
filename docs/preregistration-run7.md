# Run 7 pre-registration: big-company value + momentum (before the value data was downloaded)

Date: 2026-12-15, after run 6 (momentum alone and low variance failed). Trials after run 7: 20.
The size-and-book-to-market files had not been downloaded; run 6's momentum results had been
seen, which is stated here because the combination includes that momentum portfolio.

## Rule

#20 Big-company value + momentum: each month, 50% in Ken French's BIG HiBM portfolio ("6
Portfolios Formed on Size and Book-to-Market (2 x 3)", value weighted: big stocks, top 30%
book-to-market) and 50% in BIG HiPRIOR (run 6's momentum portfolio), rebalanced to 50/50
monthly.

Source: Asness (1997, "The Interaction of Value and Momentum Strategies", Financial Analysts
Journal); Asness, Moskowitz and Pedersen (2013, "Value and Momentum Everywhere", Journal of
Finance): value and momentum are negatively correlated, so the mix beats the market more
steadily than either alone. Claim: return.

Out of sample: from January 1998 (after Asness 1997). In sample: July 1927 to December 1997.

Neighbors: the same mix built from the 25-portfolio corners (ME5 BM5 + ME5 PRIOR5), and from
the next size group (ME4 BM5 + ME4 PRIOR5).

Costs: assumed one-way turnover 150% a year (momentum 200%, value 50% with June
re-formation, plus monthly rebalancing between halves), 10 bp per side: 0.30% a year, 0.60%
at double cost. Break-even cost reported.

## Tests

Run 6's seven tests unchanged, with the return-claim luck test: deflated Sharpe of monthly
returns in excess of the market >= 0.95 counting 20 trials (the 18 earlier trials' excess
Sharpe ratios, run 6's two included, plus this one). Pass = all seven. Also reported: 2018 on.
