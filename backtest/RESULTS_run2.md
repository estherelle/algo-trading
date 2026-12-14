# Run 2 results (2026-12-14): the "beat SPY" candidates

Candidates and tests were fixed in `docs/preregistration-run2.md` and committed before any
run 2 number was seen. Raw output: `results_run2.txt`, `validation_1985.txt`.

## Answer

**No candidate passes. None beat SPY out of sample in a way we can tell apart from luck.**

- 3x Nasdaq-100 with a 200-day filter (TQQQ rule) beat SPY on return and Sharpe since 2018
  ($1,000 to $8,257 vs $2,963; Sharpe 0.68 vs 0.63), but fell 62% at its worst. On unseen
  1985-2003 data it fell 89% (-67% in 2000), worse than holding the Nasdaq-100 itself.
  Its recent win came from the tech bull market, not the rule.
- Volatility-targeted SPY with up to 2x leverage came closest to the goal: return near SPY's
  (12.1% vs 12.9% a year), smaller worst drop (-30% vs -34%), but lower Sharpe (0.53 vs 0.63).
  Over 2004-2026 it beat SPY (13.1% vs 10.5% a year, max drop -43% vs -55%). Academic tests of
  this idea out of sample are mixed (Cederburg et al. 2020 found most versions fail).
- Dual momentum (GEM) and VAA, the best-known retail rotation strategies, did well before
  publication and badly after it (Sharpe 0.17), as other trackers have also found.

## Out of sample, 2018-01-01 to 2026-12-14, 1x costs

| # | Strategy | CAGR % | Vol % | Sharpe | Max DD % | $1,000 became | Deflated Sharpe | Failed tests |
|---|---|---:|---:|---:|---:|---:|---:|---|
| | SPY buy and hold | 12.91 | 19.09 | 0.63 | -33.72 | 2,963 | | benchmark |
| 11 | LRS 2x (200-day) | 10.19 | 25.46 | 0.43 | -45.58 | 2,383 | 0.01 | Sharpe, drawdown, luck |
| 12 | LRS 3x (200-day) | 12.17 | 38.16 | 0.44 | -59.64 | 2,793 | 0.05 | Sharpe, drawdown, luck |
| 13 | 3x Nasdaq-100, 200-day | 26.61 | 54.08 | 0.68 | -61.81 | 8,256 | 0.32 | drawdown, luck; fails 1985-2003 |
| 14 | HFEA 55/45 | 9.91 | 34.94 | 0.39 | -70.71 | 2,329 | 0.03 | Sharpe, drawdown, luck |
| 15 | GEM dual momentum | 3.37 | 17.70 | 0.17 | -39.81 | 1,345 | 0.00 | Sharpe, drawdown, costs, luck |
| 16 | VAA-G4 | 3.34 | 11.72 | 0.17 | -21.40 | 1,342 | 0.00 | Sharpe, costs, luck |
| 17 | Vol-target SPY, 2x cap | 12.13 | 22.89 | 0.53 | -30.00 | 2,785 | 0.02 | Sharpe, luck |

"Luck" = deflated Sharpe below 0.95, counting all 17 trials from runs 1 and 2.

## 1985-2003 validation (price indexes, no dividends)

| Rule | CAGR % | Sharpe | Max DD % |
|---|---:|---:|---:|
| Nasdaq-100 buy and hold | 13.46 | 0.41 | -82.90 |
| 3x Nasdaq-100, 200-day | 13.63 | 0.45 | **-88.65** |
| S&P 500 buy and hold | 8.78 | 0.29 | -49.15 |
| 2x S&P 500, 200-day (LRS 2x) | 10.33 | 0.33 | -47.06 |
| 3x S&P 500, 200-day (LRS 3x) | 11.50 | 0.35 | -64.63 |

## Why "keep testing until something wins" cannot work here

With 9 years of out-of-sample data:

- A **single** strategy chosen in advance needs an excess Sharpe over SPY of about 0.55 a
  year to be 95% sure it is not luck. At 10% tracking error that means beating SPY by
  about 5.5% a year, every year on average, for 9 years.
- After 17 trials, the bar rises to about 1.27 (beating SPY by ~12.7% a year at 10%
  tracking error). Every new trial raises it further.
- The best we found was 0.56 (the Nasdaq rule), which then failed on 1985-2003 data.

So individual traders who "beat SPY" over a few years are, as a group, hard to tell from
luck: many try, the winners are visible, the losers are not. Large-scale data agrees: about
90% of active large-cap funds trailed the S&P 500 over 15 years (S&P SPIVA), and 97% of
persistent day traders in Brazil lost money (Chague, De-Losso, Giovannetti 2019).

## Checks done on this run

- Simulated leveraged funds vs real ones (SSO, UPRO, QLD, TQQQ, TMF): 0.09-0.25% a year
  more optimistic than the real funds, daily correlation 0.996-0.999. Results for leveraged
  strategies are therefore slightly flattering.
- LRS whipsaw losses (2007: -21% while SPY +5%; 17 switches that year) were confirmed with an
  independent vectorised calculation; the engine and the check differ only by costs.
- Engine: added an optional rebalance schedule, so fixed-weight mixes (HFEA) rebalance;
  without it they drift (the run 1 60/40 problem). Default behaviour is unchanged.
- Turnover is measured against starting capital, so it overstates turnover for strategies
  that grew a lot. It does not affect returns.

## Sources

- Gayed and Bilello, Leverage for the Long Run: [CXO summary](https://www.cxoadvisory.com/volatility-effects/leveraging-the-u-s-stock-market-based-on-sma-rules/), [QuantConnect replication](https://www.quantconnect.com/research/15351/leveraged-etfs-with-systematic-risk-management/)
- [Keller VAA (Allocate Smartly)](https://allocatesmartly.com/vigilant-asset-allocation-dr-wouter-keller-jw-keuning/), [Bold Asset Allocation](https://allocatesmartly.com/bold-asset-allocation/)
- [Moreira and Muir, Volatility-Managed Portfolios (NBER)](https://www.nber.org/papers/w22208.pdf); [Cederburg et al. on out-of-sample failure](https://experts.arizona.edu/en/publications/on-the-performance-of-volatility-managed-portfolios/)
- Dual momentum after publication: [Price Action Lab](https://www.priceactionlab.com/Blog/?p=68274), [A Wealth of Common Sense](https://awealthofcommonsense.com/my-thoughts-on-gary-antonaccis-dual-momentum/)
- [SPIVA U.S. year-end 2025](https://www.spglobal.com/spdji/en/spiva/article/spiva-us-year-end-2025/); [Chague et al., Day Trading for a Living?](https://econpapers.repec.org/paper/spawpaper/2019wpecon47.htm)
