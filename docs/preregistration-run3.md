# Run 3 pre-registration: small-company strategies (written before any run 3 data exists)

Date: 2026-12-14. Why small companies: a $1,000 account can trade stocks too small and
illiquid for funds, which is where documented effects have lasted longest. Both effects
below have weakened since publication (sources at the end), so the bar stays high.
Trials so far: 17. Run 3 adds 2, for 19.

## Data (required before anything runs)

Sharadar US equities via Nasdaq Data Link (tables SEP daily prices, SF1 fundamentals,
TICKERS, DAILY market cap). It includes delisted companies, so results are free of the
survivorship bias that made run 1's stock momentum unusable. Free Yahoo data must not be used
for this run. Fundamentals are used only from their filing date (`datekey`), never from the
end of the fiscal period, so nothing is known before it was published.

**Delistings:** when a held stock stops trading, it is sold at its last close, minus 30% if
that close was under $5 (likely distress; Shumway 1997), otherwise at the last close.

## Universe and costs (both candidates)

- US common stocks on NYSE, NASDAQ or NYSE American; no ADRs, funds, or OTC.
- Small: market cap between $50 million and $2 billion on the decision date.
- Tradable: price at least $3 and 20-day average dollar volume at least $250,000.
- Cost: 40 bp per side (80 bp in the double-cost run). Fill at the next day's close after
  the signal. Fractional shares, long only, equal weight, idle cash in SHY.

## Candidates (published parameters, not tuned)

| # | Name | Rule | Source |
|---|---|---|---|
| 18 | Small-cap earnings drift (PEAD) | Standardized unexpected earnings (SUE) = (quarterly EPS minus EPS four quarters earlier) / standard deviation of that difference over the previous 8 quarters (at least 6). Each day, buy small stocks whose new filing puts SUE in the top 10% of the prior year's small-cap SUEs, at the next close; hold 60 trading days. At most 20 positions; when full, skip new signals | Bernard and Thomas (1989); Foster, Olsen and Shevlin (1984) |
| 19 | Small-cap quality value (F-score) | At each June month-end: take small stocks in the top 20% by book-to-market, using the latest annual report whose fiscal year ended at least 4 months earlier and that was filed by the formation date (Piotroski's timing), keep those with Piotroski F-score 8 or 9, equal weight, hold 12 months. If fewer than 5 qualify, the rest stays in SHY | Piotroski (2000) |

F-score: 9 binary signals from the latest two annual filings: ROA > 0, operating cash flow > 0,
ROA rising, cash flow > net income, long-term debt / assets falling, current ratio rising,
no new shares issued, gross margin rising, asset turnover rising.

## Pass/fail tests

Run 2's seven tests, plus:

8. At least 100 positions entered in the out-of-sample period (2018 on).
9. Results reported as a long-only portfolio against both SPY and the Russell 2000 ETF (IWM).
   Beating IWM but not SPY counts as a fail for the owner's goal.

Deflated Sharpe counts 19 trials. Development period: 2000-2017; out of sample: 2018 on,
looked at once. A candidate that passes goes to a forward test, not to real money.

## Sources

- Martineau, "Rest in Peace Post-Earnings Announcement Drift" (2022): drift largely gone in large
  stocks since 2006 and recently in microcaps.
- Chordia et al. (2009); Philadelphia Fed working paper 21-07 (PEAD.txt).
- Piotroski (2000); Krauss, Krueger and Beerstecher (2015) find the F-score signal weakened;
  Walkshaeusl (2020) international evidence.
- Shumway (1997), "The Delisting Bias in CRSP Data".

## Clarification before data (2026-12-14)

The F-score timing line was reworded to say what was meant: fiscal year end at least 4 months
before formation, as in Piotroski, and filed by the formation date. No data had been loaded.
ROA uses year-end assets in both years so only two annual reports are needed.

## Neighbor settings (added 2026-12-14, before data)

Test 7 (neighbors keep 70% of Sharpe) uses: PEAD holding 40 and 80 trading days;
F-score threshold 7+ and 9 only. Robustness only, never used to choose.

## Amendment 1: free-data route (2026-12-15, before any run 3 data was downloaded)

The owner chose to try free data before paying for Sharadar. Changes, all made before data:

- Fundamentals: SEC EDGAR XBRL (data.sec.gov companyfacts), using each value's `filed` date
  and only the first filing of each value (no restatements). Companies are found through the
  XBRL frames for basic EPS, which include companies that later stopped filing.
- Machine-readable small-company filings start mid-2011, and 10-Q/10-K comparatives reach one
  year back. The development period is therefore about 2013-2017 instead of 2000-2017; the
  out-of-sample period (2018 on) is unchanged.
- Fourth-quarter EPS is not in a 10-Q: it is annual EPS minus the three quarters, dated by the
  10-K filing date.
- Market cap = latest cover-page shares outstanding (dei:EntityCommonStockSharesOutstanding,
  as of its filing date) x unadjusted close.
- Prices: Tiingo end-of-day (free account), if it covers delisted stocks. If the free data
  cannot be linked to at least 80% of companies that stopped filing, the free route is
  abandoned as survivorship-biased, and nothing is reported from it.
