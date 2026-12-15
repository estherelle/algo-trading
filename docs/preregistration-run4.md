# Run 4 pre-registration: big-company momentum, free data (written before any run 4 price was fetched)

Date: 2026-12-15. The owner wants to trade large companies only and to start lean.
Run 3 (small companies) is shelved: nothing was run, so it adds no trials.

## Why this one strategy

Run 1 tested stock momentum on a list of large companies that survived to today, so its numbers
were biased and could not be trusted. Run 4 repeats that exact rule on the real S&P 500 membership
at each date, including companies later removed, acquired or bankrupt. It counts as a new trial
(#18) because the data changed. No other strategies are added.

## Rule (identical to run 1's "Stock momentum top 10 + filter")

- Universe each month-end: stocks in the S&P 500 on that date (membership file
  `data/sp500/sp500_ticker_start_end.csv`, from the public fja05680/sp500 repository).
- Rank by 12-month return skipping the latest month; hold the top 10 at equal weight.
- If SPY closes the month below its 10-month average, hold SHY instead.
- Signal at month-end close, fill next trading day's close; 10 bp per side.
- Neighbor check (robustness only): top 5 and top 20.

## Data

- Prices: Yahoo where its history starts within 30 days of the stock's index entry (or before
  1998); otherwise Tiingo's adjusted close under the same (final) ticker.
- A stock held when its prices end is sold at its last close, 30% lower if that close was
  under $5 (as in run 3).
- Coverage requirement: at least 95% of index member-months from 2003 on must have a price.
  Otherwise the run stops and nothing is reported except the coverage.
- Known limits: the membership file ends at its last update (2026-08-18); membership after that
  date is assumed unchanged.

## Tests

Run 2's seven tests (out-of-sample Sharpe, drawdown, double costs, in-sample, 60% positive
years, deflated Sharpe over 18 trials, neighbors). Out of sample is 2018 on, looked at once.
A pass goes to the forward test, not to real money.

## Amendment 1 (2026-12-15, during the price download; no returns seen, full coverage not yet known)

What was seen: of the first 89 Tiingo tickers, 29 came back empty. Tiingo's metadata lists
them (e.g. "DELISTED - BEAR STEARNS COMPANIES INC") but holds no prices, mostly for companies
that left before about 2013. Renamed companies (e.g. ABC, now COR) also come back empty,
because Tiingo files their history under the new ticker. Partial coverage looked likely to
fall under 95% from 2003. Two data rules are added, for runs 4 and 5 alike:

1. Renames. A ticker X with no prices in either source, which leaves the index within 3 days
   of exactly one ticker Y joining, is treated as renamed to Y when Tiingo's company name for
   X matches Y's current or former company name in the SEC records (case and punctuation
   ignored, and the endings Inc, Corp, Corporation, Co, Company, Companies, Ltd, Plc, The
   dropped). X then gets Y's whole price history (a rename is not a sale).
2. Window. If member-month coverage from 2003 is still under 95%, the test window starts on
   January 1 of the earliest year Y for which every calendar year from Y on has coverage of at
   least 95%. Y must be 2012 or earlier (at least 6 in-sample years); otherwise stop with no
   results. The out-of-sample period (2018 on), the tests and the trial count do not change.

The window rule uses coverage only (which prices exist), never returns. Known remaining bias:
the missing ~5% are mostly companies that were bought or failed, so results may still lean
slightly toward survivors. This will be stated with the results.

Data check (same day, no returns seen): 36 tickers were in the index twice. For one, TT, the
2002-2008 spell was American Standard (later Trane Inc.), but Yahoo's TT history belongs to
Ingersoll Rand (today's Trane Technologies). That spell gets the wrong company's prices. It is
one stock; it is left as is and will be listed with the results rather than patched by hand.
