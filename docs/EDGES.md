# Edges first: 10 structural reasons a retail algo could have an edge

Date: 2026-12-15. Written at the owner's request ("define the edge, not the strategy"),
before any of the tests below were run. Account limits that decide what is usable:
$1,000, Robinhood cash account, long only, no margin, no shorting, fractional shares.

An edge needs three things: someone who loses to it, a reason big funds can't simply trade
it away, and data that could prove it false.

| # | Inefficiency | Who is on the other side, losing | Why big funds don't arbitrage it away | Data that would prove or disprove it | Testable free here? | Usable with $1k long-only? |
|---|---|---|---|---|---|---|
| 1 | **Turn-of-month flows**: returns bunch up from the last trading day of a month to the 3rd of the next (Ariel 1987; Lakonishok and Smidt 1988; McConnell and Xu 2008; Etula et al. 2020 "Dash for Cash") | Price-insensitive flows: payroll and 401(k) money arriving at month start, funds selling for cash at month end. They pay for liquidity at predictable times | It is a payment for carrying market risk on those days, so it is not free money; also each episode is small and there are only 12 per year | Daily index returns by trading day of month, 1950-2026; disproved if turn-of-month days earn no more than other days after 2017 | Yes (daily closes) | Yes: hold SPY about 4 days a month, T-bills the rest |
| 2 | **Overnight vs intraday**: most of the US market's gain has come between the close and the next open (Cliff, Cooper and Gulen 2008; Lou, Polk and Skouras 2019) | Intraday traders and institutions who trade during the day and pay the intraday discount | Two trades a day: spreads and impact eat it for large funds; it may be a payment for holding overnight risk | Open and close prices, 1993-2026; disproved if close-to-open returns after costs are not above zero | Yes (daily open and close) | Yes, but 500 trades a year; costs decide it |
| 3 | **Pre-FOMC drift**: the S&P 500 rose about 0.5% in the 24 hours before scheduled Fed announcements (Lucca and Moench 2015) | No clear loser: likely a payment for bearing the risk of the decision | Only 8 days a year; later studies find it weaker after publication | FOMC dates plus daily returns | Needs a list of FOMC dates (federalreserve.gov is not on this environment's allowed hosts) | Yes |
| 4 | **Pre-holiday effect**: the trading day before US market holidays has earned several times a normal day (Ariel 1990) | Weak story: short covering and mood before holidays; no clear structural loser | Only about 9 days a year | Exchange holiday calendar plus daily returns since 1950 | Yes | Yes |
| 5 | **Post-earnings drift**: prices keep moving in the direction of an earnings surprise for weeks (Bernard and Thomas 1989) | Investors who underreact to earnings news | Strongest in small and mid caps, where trading costs and position-size limits stop big funds | Earnings surprises (SEC EPS) plus prices of every mid cap that existed, dead ones included | No: free prices miss most delisted mid caps (runs 3-5) | Partly (fractional shares) |
| 6 | **Opening-auction overreaction**: after a big overnight drop, the index tends to recover during the day | Market-on-open sellers reacting to overnight news, forced de-risking at the open | Small, a few days a year, and intraday | Open and close prices; disproved if gap-down days don't close above their open after costs | Yes (daily open and close) | Yes |
| 7 | **Volatility risk premium**: options cost more than the moves they insure against; selling puts has earned it (Carr and Wu 2009; CBOE PutWrite index) | Hedgers buying portfolio insurance | It is a payment for crash risk, and the capital needed is large | CBOE PUT index vs S&P 500 | Yes, roughly (index level) | **No**: a cash-secured SPY put needs about $60,000 of cash |
| 8 | **0DTE dealer gamma hedging**: dealers hedging same-day options may push prices in a predictable direction during the day (Baltussen et al. 2021) | Dealers, or the traders they hedge against | Needs live options positioning data, intraday execution and speed | Intraday option open interest and greeks | **No**: no free history of options positioning | No (options approval, speed) |
| 9 | **Intraday momentum**: the first half hour predicts the last half hour (Gao, Han, Li and Zhou 2018), partly from leveraged-ETF rebalancing at the close | Leveraged-ETF rebalancing and late traders who must trade near the close | Capacity limited to the closing period; intraday only | 30-minute bars over many years | **No**: Yahoo keeps only 60 days of 30-minute bars | Maybe, with a broker that trades intraday |
| 10 | **Index additions**: stocks added to the S&P 500 used to jump as index funds bought them | Index funds buying at the close of the effective day | It has been largely arbitraged away: Greenwood and Sammon (2022), "The Disappearing Index Effect" | Addition dates (have them) plus prices | Yes | Yes, but the research says the effect is mostly gone |

Not on the list on purpose: pairs between SPY, QQQ and IWM. A long-only account can only switch
between them, and there's no strong published evidence of a structural reason for those ratios
to mean-revert (QQQ/SPY trended for a decade). Macro-release sector rotation (CPI, FOMC) has
no free history of release-day sector reactions beyond what #3 covers.

## Run 9 pre-registration: the four edges testable now (#1, #2, #4, #6)

Four new trials (#22-#25; 25 trials in all). Parameters come from the papers, not from data.

### Falsifiable hypotheses

All trade SPY (adjusted for dividends); when out of SPY the money earns the 13-week T-bill
rate (^IRX). Signals use only the calendar or prices known at the time of the order.

- **#22 Turn of month.** Buy SPY at the close of the second-to-last trading day of each month;
  sell at the close of the 3rd trading day of the next month, so the returns of days -1, +1,
  +2 and +3 are held (Lakonishok and Smidt 1988; McConnell and Xu 2008). (Corrected before any
  run: the first draft said "buy at the close of the last trading day", which would have held
  only days +1 to +3 and contradicted the papers' window.) Kill if, in the test window, its Sharpe isn't above SPY's
  or its max drawdown isn't smaller than SPY's at the same volatility.
- **#23 Overnight.** Buy SPY at every close, sell at the next open. Kill on the same terms.
- **#24 Pre-holiday.** Buy SPY at the close two trading days before an NYSE full-day holiday
  (or before a weekday closure); sell at the close of the last trading day before it, so
  that one day's return is held. Kill on the same terms.
- **#25 Gap-down reversion.** When SPY opens at least 1% below the previous close, buy at the
  open and sell at that day's close. Kill on the same terms.

### Windows and costs (the owner's specification)

- Train 2018-2022, test 2023 to the latest data. No parameter is fitted in the train window;
  it is a second out-of-sample check. Also reported: 1993-2017 (SPY's history; for #22 and
  #24 also 1950-2017 on the S&P 500 price index, closes only).
- Costs: 0.05% per side plus slippage of 0.02% per side at the close and 0.05% at the open.
- Position size: fixed 100% of the account when in a trade; the benchmark is SPY scaled to the
  same volatility (SPY plus T-bills) as well as plain SPY. Volatility targeting is not used:
  with one asset and 4 days a month it would add a tuned parameter without changing Sharpe.

### Pass rule (fixed now)

PASS = in the test window (2023 on): Sharpe above SPY's, and max drawdown smaller than that
of SPY scaled to the candidate's volatility; and in the train window (2018-2022) Sharpe not
below SPY's. Reported with every result: Sortino, win rate, number of trades, and a
multiple-testing check (Sharpe-difference p-value with Bonferroni for 25 trials). Earlier
runs used a stricter luck bar; this run uses the owner's rule as the gate and reports the
stricter one alongside. A pass then needs paper trading for at least 60 trades before money
goes in (the forward test).

### Attacking each idea before it runs (how the backtest could fool us, and the fix)

1. **Look-ahead.** #24 needs to know a holiday is coming: the NYSE publishes its holiday
   calendar a year ahead, so this is known in advance. #25 uses the open price to decide and
   fills at that same open: a market-on-open order can't see the open first. Fix: #25 buys
   at the open plus 0.05% slippage, and the result is also reported filling at the first
   price after the open is known, approximated by doubling slippage to 0.10%.
2. **Overfitting.** The windows (days -1 to +3, 1% gap, the day before a holiday) are the
   papers' own, not tuned here. Fix: report neighbors (turn of month days -2 to +3 and -1 to +2;
   gap 0.5% and 1.5%; two days before holidays) and require each neighbor's test-window Sharpe minus SPY's to have the same sign as the
   candidate's.
3. **Survivorship bias.** SPY and the S&P 500 index exist throughout; no stock selection, so
   this bias does not apply. The index's own membership changes are inside its returns.
4. **Costs too low for opens.** SPY's opening spread is wider than its closing spread. Fix:
   0.05% slippage at opens, and break-even cost reported for each candidate.
5. **Few trades, so luck.** #22 gives about 48 trades in the 4-year test window, #24 about 36.
   Fix: report the per-trade t-statistic and the long-history results; and a pass still needs
   60 paper trades before real money.
6. **Data errors.** Yahoo's early SPY opens (1993-1998) are less reliable. Fix: the gate uses
   only 2018 on.

## Run 10 pre-registration: pre-FOMC drift (#3), before the FOMC dates were downloaded

One new trial (#26; 26 in all). Same costs, windows and pass rule as run 9.

- **#26 Pre-FOMC.** Buy SPY at the close of the trading day before each scheduled FOMC
  announcement; sell at the close of the announcement day (Lucca and Moench 2015 measure
  2 p.m. to 2 p.m.; with daily data the nearest version is close to close, which also holds
  the announcement reaction). Only scheduled meetings with a statement; unscheduled
  meetings are excluded because they can't be known in advance.
- Neighbor: also hold the day before (two days).
- Dates: the Federal Reserve's FOMC calendar pages (federalreserve.gov), the announcement
  day being the last day of each scheduled meeting. The history window starts in 1994, when
  the Fed began announcing decisions the same day.
- Who loses: no clear loser; the papers read it as pay for bearing the risk of the decision.
  Why it might survive: 8 days a year is too little for large funds to bother. Why it might
  not: later studies (e.g. Kurov, Wolfe and Gilbert 2021) find it much weaker after 2015.
  With about 31 trades in the test window, a pass would still need 60 paper trades (about
  7 years) before real money.

## Run 11 pre-registration: intraday momentum (#9), before the intraday data was downloaded

One new trial (#27; 27 in all). Checked first, with counts only: Massive's (formerly Polygon)
free plan serves SPY minute bars from about 2024-12-16, so the data covers about two years.

- **#27 Intraday momentum** (Gao, Han, Li and Zhou 2018, "Market intraday momentum", Journal
  of Financial Economics; Baltussen, Da, Lammers and Martens 2021 link it to option dealers'
  hedging). Signal: SPY's return from the previous day's 4 p.m. close to 10 a.m. (dividends
  added back on ex-dividend days). If positive, buy SPY at 3:30 p.m. and sell at 4 p.m.;
  otherwise stay in cash that day. Long only, so the paper's short side is dropped.
- Who loses: traders who must trade near the close regardless of price (leveraged-ETF
  rebalancing, dealers hedging gamma, late-informed traders). Why big funds don't arbitrage
  it: the last half hour has limited capacity, and the effect is small per day.
- Prices: closes of 30-minute bars (regular hours): 10:00 = close of the 9:30-10:00 bar,
  3:30 = close of the 3:00-3:30 bar, 4:00 = close of the 3:30-4:00 bar.
- Windows: there are only two years, so the first year (to 2025-12-15) is the train window
  and the second year is the test window. Nothing is fitted in either.
- Costs: 0.05% per side plus 0.02% slippage (0.14% per round trip). Also reported, not used
  for the verdict: results before costs and the break-even cost per side, since Robinhood
  charges no commission and SPY's spread is about 0.002%.
- Neighbors: signal from the 9:30 open to 10:00 instead; and signal from 3:00 to 3:30
  (the paper's second predictor).
- Pass rule as run 9: test Sharpe above SPY's, test max drawdown smaller than SPY's at the
  same volatility, train Sharpe not below SPY's, neighbors same sign. A pass needs 60 paper
  trades (about 3 months) before money.
- Attack in advance: (1) 30-minute bar closes are the last trade in the bar, not an
  executable 3:30 price; fix: slippage, and a pass would be confirmed in paper trading at real
  fills. (2) Two years is short; fix: report the per-trade t-statistic and treat a pass as a
  candidate for paper trading only. (3) Dividend days distort the overnight part of the
  signal; fixed as above.

## Run 12 pre-registration: post-earnings drift in S&P 500 stocks (#5), before the earnings dates were downloaded

One new trial (#28; 28 in all). Free prices cover at least 95% of S&P 500 members from 2020
(run 4's coverage check, which printed no returns), so the large-cap version can be tested
for 2020 on. The mid-cap version (the stronger one in the research) still can't.

Research prior, stated before running: Chordia et al. (2009) find the drift concentrated in
illiquid stocks; Martineau (2022, "Rest in Peace Post-Earnings Announcement Drift") finds it
has disappeared in large caps. Expect a kill.

- **#28 Large-cap earnings drift.** Universe: S&P 500 members on the announcement date
  (point-in-time list), prices from run 4's loader (Yahoo + Tiingo, renames, delisting rule).
- Earnings date: the first 8-K with item 2.02 ("Results of Operations") filed from the
  quarter's end to 90 days after it (SEC submissions data); if none, the 10-Q filing date.
- Surprise (SUE): quarterly basic EPS from SEC XBRL (3-month periods, first value filed, not
  restatements) minus the same quarter a year earlier, divided by the standard deviation of
  the previous 8 such changes (at least 6). Quarters with no 3-month EPS in XBRL (usually
  Q4, which is reported only for the full year) are skipped.
- Entry: SUE above the 90th percentile of S&P 500 SUEs in the previous 365 days (at least
  50 of them). Signal on the last trading day on or before the 8-K date; buy at the next
  trading day's close (so a release after the close is acted on a day later). Hold 60
  trading days. 20 slots of 5% each; a signal is skipped when all are full; idle money in SHY.
  (Run 3's pre-registered rule, moved to large caps.)
- Costs: 0.05% per side plus 0.02% slippage. Windows: train 2020-2022, test 2023 on.
- Neighbors: hold 30 and 90 trading days.
- Pass rule as run 9. Companies whose SEC record has no ticker (mostly ones bought out
  before today) can't be linked to EPS and are left out: a small bias toward survivors.

Run 12 note (after linking, before any return): S&P 500 members are linked to SEC company
numbers through the SEC records, the current Wikipedia list (CIK column, via fja05680/sp500)
and run 4's renames. 93.8% of member-months from 2020 are linked; the rest are former members
(mostly bought out). They are left out. If #28 passes, the result is re-run with those
companies linked by name (Tiingo company names matched to SEC names) before any
recommendation; if it fails, the 6% cannot turn a clear failure into a pass and is only noted.

## Run 13 pre-registration: the tradable-for-free version of #28 (before running)

Found after run 12, while planning its paper tracking: run 12 acted on the 8-K release date
using EPS from the 10-Q's XBRL data, which a free automated pipeline only gets when the 10-Q
is filed (usually 2-5 weeks later). The number was public in the press release, so run 12 is
fair as a test of the market, but a free system can't trade it on that day.

- **#29 Earnings drift, entered at the 10-Q filing.** Identical to #28 except the event date
  is the date the EPS value was first filed in XBRL (the 10-Q or 10-K). Research prior: the
  drift is strongest in the first days after the release, so a later entry should be weaker.
- One new trial (29 in all). Same universe, costs, windows, neighbors (hold 30 and 90) and
  pass rule as run 12.

## Run 14 pre-registration: drift after the earnings-day price reaction (before running)

One new trial (#30; 30 in all). The version of earnings drift that free data can trade on
release day: no EPS needed, only the 8-K item 2.02 filing date (on data.sec.gov the same
day) and prices.

Source: Brandt, Kishore, Santa-Clara and Venkatachalam (2008, "Earnings announcements are
full of surprises"): drift after large earnings-announcement returns is at least as strong as
drift after EPS surprises; Chan, Jegadeesh and Lakonishok (1996). Who loses: investors who
underreact to the news; why it isn't arbitraged away in large caps: unclear, and the research
on large caps after 2010 (Martineau 2022) suggests it may be gone. Expect a kill.

- **#30 Earnings-reaction drift.** Events: every 8-K with item 2.02 of an S&P 500 member
  (point-in-time), 2019 on. Day d = the filing date. Reaction = the stock's return minus SPY's
  from the close of the last trading day before d to the close of the first trading day after
  d (covers releases before the open and after the close). Signal at that close if the
  reaction is above the 90th percentile of S&P 500 reactions in the previous 365 days (at
  least 50); buy at the next close; hold 60 trading days; 20 slots of 5%; idle money in SHY.
- Same costs, windows (train 2020-2022, test 2023 on), neighbors (hold 30 and 90) and pass
  rule as runs 12-13.

## Run 15 pre-registration: small/mid-cap earnings-reaction drift (trial #31), before any data was downloaded

Owner's instruction (2026-12-15): the long-only S&P 500 universe is closed after 30 trials.
Three new universes, one at a time, same kill rules; this is the first. Free data only: daily
prices and volume, SEC filing dates, earnings-release dates. No EPS.

Idea: run 14's earnings-reaction drift, in smaller companies, where analyst coverage is thin
and the research finds drift lasts longer (Chordia et al. 2009; Brandt et al. 2008).

- **Universe (a free stand-in for the Russell 2000).** Companies in the SEC records with a
  Nasdaq or NYSE listing. On the last trading day of each May, market value = latest SEC
  shares outstanding (dei:EntityCommonStockSharesOutstanding, filed on or before that day)
  x that day's unadjusted close; ranks 1,001 to 3,000 form the universe from July 1 to the
  next June 30 (Russell's own rank-day and reconstitution timing). At each event the stock
  must also close at $3 or more with 20-day average dollar volume of $1 million or more.
- **Events:** every 8-K with item 2.02 (earnings release) of a universe company, from
  mid-2018 (SEC submissions data).
- **Reaction:** the stock's return minus IWM's from the close of the last trading day before
  the filing date to the close of the first trading day after it.
- **Entry:** reaction above the 90th percentile of universe reactions in the previous 365
  days (at least 50); buy at the next close; 20 slots of 5%; idle money in SHY. Thresholds use
  only past data (walk-forward).
- **Holds:** 60 trading days (main), 30 and 90.
- **Costs:** 0.05% per side plus 0.20% slippage for small caps (0.25% per side). Also reported:
  the owner's base 0.07% per side.
- **Pass rule:** train 2020-2022 and test 2023 on. Test Sharpe above SPY's for all three holds
  (30, 60, 90); the 60-day hold's test max drawdown smaller than SPY's at the same volatility;
  the 60-day hold's train Sharpe not below SPY's. IWM is reported alongside.
- **Survivorship bias (known before running).** Free daily prices exist only for companies
  still listed; small caps that failed or were bought out since 2020 are missing, so the
  backtest never holds a stock that later delisted, which flatters it. The size of the gap is
  measured and reported (share of companies with an earnings 8-K in 2020 that have no price
  data). A pass is provisional: it must be re-run with delisted names (Tiingo, next month's
  free quota of 500 symbols) before any paper trading.

## Run 16 pre-registration: SPY after volatility spikes (trial #32), before any VIX data was downloaded

Owner's instruction (2026-12-15): universe #2 of 3, after run 15 (#31) was killed. No stock
picking: trade SPY only, on VIX or SPY volatility spikes. Free data: Yahoo daily ^VIX, SPY
(dividend-adjusted) and ^IRX.

Edge (who loses, and why it can last): after a sharp rise in fear, investors who must cut risk
(volatility-targeting funds, risk-parity funds, margin calls, nervous retail holders) sell SPY
whatever its price, and option sellers demand a large premium for crash insurance. Buyers who
can hold through the stress are paid for providing liquidity. Big funds cannot fully arbitrage
it because their own risk limits bind at the same moment. Research: Whaley (2000, 2009) on VIX
as a fear gauge that mean-reverts; Connors and Alvarez (2009), "VIX stretches"; Nagel (2012),
returns to supplying liquidity rise with the VIX.

- **#32 signal:** the VIX closes at least 5% above its own 10-day simple moving average on 2
  consecutive trading days (Connors and Alvarez's 5% stretch; the owner's 2 days). The VIX
  closes after SPY, so SPY is bought at the **next** day's close. The position is held for a
  fixed number of trading days and sold at the close; a signal during an open position is
  ignored (it does not extend the hold). Out of SPY, the money earns the 13-week T-bill rate.
- **Holds:** 60 trading days (main), 30 and 90.
- **Neighbor (gate):** the original 3-day stretch (Connors and Alvarez), hold 60: its test
  Sharpe minus SPY's must have the same sign as #32's.
- **Costs:** 0.05% per side plus 0.02% slippage at the close. Also reported at double costs.
- **Windows:** train 2020-2022, test 2023 to the latest data. No parameter is fitted (the 5%,
  10 days and 2 days are fixed now), so walk-forward needs no refitting: every signal uses only
  closes known before the order. Also reported, not gated: 1998-2019 (the full free history).
- **Pass rule (same as run 15):** test Sharpe above SPY's for all three holds; the 60-day
  hold's test max drawdown smaller than SPY's at the same volatility; the 60-day hold's train
  Sharpe not below SPY's; the neighbor has the same sign. Reported alongside: number of trades,
  win rate, per-trade t, and the Sharpe-difference p-value against a Bonferroni bar of 0.05/32.

Attacking it before it runs:
1. **Few trades.** With a 60-day hold there are at most about 4 trades a year, so maybe 10-15 in
   the test window. A pass on so few trades would be weak evidence; the 1998-2019 history is
   reported so the reader can see whether it held for two decades, and a pass still needs 60
   paper trades.
2. **It may just be "own SPY most of the time".** A long hold after frequent signals can leave
   the money in SPY most days, which cannot beat SPY on Sharpe by much. Time in the market is
   reported.
3. **Catching a falling knife.** In 2008 and 2020 the VIX stayed stretched for weeks while SPY
   kept falling. The drawdown test catches this; there is no stop-loss (that would be a new,
   untested rule).
4. **Look-ahead.** Avoided by buying at the next close after the VIX close that completes the
   signal.

## Run 17 pre-registration: buying SPY's overnight gap-downs (trial #33), before running

Owner's instruction (2026-12-15): universe #3 of 3, after run 16 (#32) was killed. Trade only
SPY's overnight gap, price data only (Yahoo daily SPY open and close, ^IRX).

Long only and no shorting, so a "fade" can only mean buying gaps down; fading gaps up would
need a short sale. **Overlap disclosed:** the same-day version (buy the open after a gap of 1%
or more down, sell that close) is trial #25 in run 9, killed on 2018-2022 and 2023 on. Its
test-window result was therefore already seen. It is reported again here for context and is
not the trial. What is new is the owner's 30/60/90-day holds and the new windows.

Edge (who loses): sellers at the open (overnight futures liquidations, market-on-open orders,
holders reacting to overnight news) sell SPY below fair value and pay buyers who take the
other side; a big gap down also marks short-term oversold conditions. Research: Branch and Ma
(2012) and Berkman et al. (2012) on overnight-versus-intraday reversal; Lou, Polk and Skouras
(2019) on overnight and intraday clienteles.

- **#33 signal:** SPY opens at least 1% below the previous close (run 9's threshold).
  Buy at that open (0.05% fee plus 0.05% slippage at the open). Hold 60 trading days, counting
  the gap day as day 1, and sell at the close (0.05% plus 0.02%). A gap during an open position
  is ignored. Out of SPY, the money earns the 13-week T-bill rate.
- **Holds:** 60 (main), 30 and 90. Same-day (hold 1, trial #25) reported for context.
- **Neighbors (gate):** gaps of 0.5% and 1.5%, hold 60: each one's test Sharpe minus SPY's
  must have the same sign as #33's.
- **Windows and pass rule:** the same as run 16. Train 2020-2022, test 2023 on. Test Sharpe above
  SPY's for all three holds; the 60-day hold's test max drawdown smaller than SPY's at the
  same volatility; its train Sharpe not below SPY's; neighbors agree. Double costs, trades,
  win rate, time in SPY and the p-value against a bar of 0.05/33 are reported. 1998-2019 is
  reported, not gated.

Attacking it before it runs: the same weaknesses as #32 (few trades with long holds, mostly
owning SPY anyway, falling knives in 2008 and 2020). Yahoo's adjusted opens before about 2000
are less reliable, which matters only for the ungated history.

## Run 18 pre-registration: selling S&P 500 options (trial #34), before any return was looked at

Owner's decision (2026-12-16): option selling is allowed (cash-secured puts or covered calls;
still no margin, no naked calls). Only the start and end dates of the data below were looked at.

Edge (who loses, and why it lasts): the volatility risk premium. Option buyers (pension and
fund hedgers under mandates, retail buyers of lottery-like calls) pay more for options than
the volatility that follows, on average. Sellers are paid for bearing crash risk, which
capital-limited dealers and funds will only take on at a premium. Research: Whaley (2002) on
BXM; Bollen and Whaley (2004); Carr and Wu (2009) on the variance risk premium; Garleanu,
Pedersen and Poteshman (2009); Ungar and Moran (2009) on the PUT index; Israelov and Nielsen
(2015) on covered calls.

- **#34 (research test): Cboe S&P 500 PutWrite index (^PUT, Yahoo, daily from 1998).** It sells
  one-month at-the-money SPX puts at each monthly expiration, fully secured by T-bills (no
  leverage); the index includes the T-bill interest. Costs, not in the index: 0.10% of the
  secured amount per monthly roll (about 1.2% a year); 2x reported.
- **Tradable version (also gated): XYLD**, the Global X S&P 500 Covered Call ETF (Yahoo
  adjusted close, from 2013). It sells one-month at-the-money calls on the S&P 500 every month,
  close to the PUT index by put-call parity, and its 0.60% fee and real fills are already in
  its price. Buying it costs 0.07% per side like any ETF trade.
- **Account size, known before running:** one SPY or XSP option covers 100 x about $680, so a
  cash-secured put needs about $68,000. A $1,000 account can only reach this edge through an
  ETF such as XYLD (fractional shares).
- **Pass rule:** for both ^PUT (net of costs) and XYLD: test (2023 on) Sharpe above SPY's; test
  max drawdown smaller than SPY's at the same volatility; train (2020-2022) Sharpe not below
  SPY's. The 30/60/90-day hold check does not apply to a fixed monthly roll; in its place,
  ^PUT's 1998-2019 Sharpe must not be below SPY's (a 22-year robustness check). The p-value
  against 0.05/34 is reported.
- **Prior stated now:** the research finds put-writing matches the S&P 500's return with about
  two-thirds of its volatility over long periods, but trails in strong rising markets, because
  the upside is capped at the premium. 2023 on has been one, so a test-window fail is likely.

## Run 19 pre-registration (2026-12-16): looser pass rule, walk-forward optimization, paper trading of run 12

Owner's decision (2026-12-16): "do both, keep going and optimizing". That means paper-trade
run 12 (the near-miss), loosen the pass rule, and optimize. CLAUDE.md's rule against tuning
parameters to results still holds in this form: any optimization is walk-forward, choosing
settings only from data before the period traded, and the whole procedure is one trial.

### Rule B (looser), fixed now

PASS-B = in the test window (2023 on): Sharpe above SPY's, **and** max drawdown smaller than
SPY's at the same volatility. These are the owner's two original kill conditions ("If it
can't beat SPY on Sharpe with lower drawdown, kill it"). The train-window and neighbor checks
are dropped. Rule B is applied (a) to every earlier trial with a 2023-on test window, after
the fact, and (b) to trial #35.

What this costs: applying a looser rule to results already seen is a selection after the
fact. A rule-B pass on an earlier trial makes it a **candidate for paper trading only**, not a
winner. A winner still needs at least 60 paper trades that keep beating SPY. The p-value
against the Bonferroni bar is reported unchanged.

### Trial #35: walk-forward optimized earnings drift

- **Base:** run 12's rules (S&P 500 members, seasonal-random-walk EPS surprise, 8-K item 2.02
  dates, 20 slots, 0.07% per side).
- **Settings searched:** hold 30, 60 or 90 trading days x entry threshold above the 80th, 90th
  or 95th percentile of the past year's surprises (9 combinations).
- **Walk-forward:** each combination is simulated from 2019. On each January 1 from 2020, the
  combination with the highest Sharpe on all daily returns before that date is used for the
  coming year. 2020 uses 2019 only. On a switch, a full round trip (2 x 0.07%) is charged.
- **Judged:** the stitched series, with the owner's rule (train 2020-2022 not below SPY; test
  2023 on Sharpe above SPY with a smaller drawdown than SPY at the same volatility) and with
  Rule B. There are no neighbors: the search covers them.

### Paper trading run 12

Run 12 used EPS that appears in structured (XBRL) data only at the 10-Q filing. The same EPS
figure is in the earnings press release (8-K exhibit 99.1) on release day. Before any paper
trade, a parser reads basic EPS from the press release. It is validated on past releases
against the XBRL value; it must match on at least 90% of the releases it parses, or paper
trading uses run 13's 10-Q-date rule instead. Paper trades are logged in
forward/pead_ledger.csv at the next close after the release, with no orders placed.

## Run 20 pre-registration: trial #36, walk-forward optimized earnings drift at the 10-Q date (before running)

The tradable-with-free-data version of #35. The procedure is identical (the same nine settings,
yearly choice by past Sharpe, a round trip charged on a switch, the owner's rule and rule B),
except that each event is dated when its EPS first appears in SEC XBRL data (the 10-Q or
10-K filing), as in run 13. If it passes, paper trading switches to the settings the
walk-forward chooses for 2026 (and re-chooses each January).

## Run 21 pre-registration: #35 on unseen years, 2013-2019 (a check of #35, not a new trial)

#35 passed on 2020-2026 but could be luck (p 0.37). If its edge is real, the identical
procedure should also work in years it never saw. Nothing is changed: the same nine settings,
yearly choice by past Sharpe, a round trip charged on a switch, run 12's release-day timing and
costs. Simulations start 2012-01-01; the first yearly choice is January 2013, from 2012 data
only, mirroring #35's one-year seed. Earnings-release dates for 2010-2017 come from the same
SEC submissions data.

- **Confirms #35:** over 2013-2019, Sharpe above SPY's and max drawdown smaller than SPY's at
  the same volatility (rule B form).
- **Undermines #35:** either one fails. #35 is then treated as likely luck, and the
  release-day route is not pursued further.
- **Known bias:** free prices cover 86% of member-months in 2012 rising to 94% in 2018. The
  missing names are mostly companies later acquired or delisted, which flatters results.

## Run 22 pre-registration: #35 with EPS read from the press release (a check of #35's tradability)

Owner's decision (2026-12-16): SEC archive requests may carry a contact email (kept in an untracked
local file, not in the repo).

**Reader validation (run 19's 90% bar).**
- First sample (300 releases, seed 7): basic EPS was read from 64% of releases, and 94.3% of
  those equal the later XBRL value, so the bar was passed.
- To read more releases, two fallbacks were added: reported (GAAP, never "adjusted") diluted EPS
  when no basic row is shown, and the filing's other exhibits after 99.1.
- These were re-validated on a fresh sample (300 releases, seed 11), and must again match on 90%
  of what is read (basic: equal to XBRL; diluted fallback: within 2 cents).

**The check.** #35 is re-run unchanged (nine settings, yearly walk-forward choice, costs,
windows), except that each event's surprise uses the EPS read from its press release on release
day instead of the later XBRL value. A release that cannot be read gives no trade. Past
quarters' EPS (the surprise's history) are XBRL values already filed by then.

- **Confirms #35's tradability:** it passes the same rules as #35 (owner's rule and rule B).
- **Fails:** #35's edge depended on data a trader would not have had on the day.

**Validation result (fresh sample, seed 11, 300 releases).** Basic EPS was read from 205 releases
(68%); 93.2% equal the later XBRL value (sign agrees 99.5%): passes. The diluted fallback was read
from 39 releases, but only 38.5% fall within 2 cents of the XBRL basic value (many were adjusted
figures): fails, so it is switched off. Run 22 and the paper trading of #35 use basic EPS only.
Releases without a readable basic EPS (about a third) give no trade.

## Run 23 pre-registration: small/mid-cap earnings-surprise drift (trial #37), before running

Research: post-earnings drift is larger and lasts longer in small, thinly covered stocks
(Bernard and Thomas 1989; Chordia et al. 2009). Run 15 tested small/mid caps on the price
reaction alone (killed); this uses the EPS surprise.

- **Universe, costs, slots, delisting, windows, pass rule:** exactly run 15's. Ranks 1,001-3,000
  by market value each June, price of at least $3 and 20-day dollar volume of at least $1M, 20
  slots, 0.25% per side, train 2020-2022, test 2023 on. Test Sharpe above SPY for holds 30, 60
  and 90; the 60-day hold's test drawdown smaller than SPY's at the same volatility; the 60-day
  hold's train Sharpe not below SPY's.
- **Signal:** run 12's surprise (seasonal random walk on quarterly basic EPS, at least 6 of the
  past 8 changes), dated at the 8-K item 2.02 filing; enter at the next close when it is above
  the 90th percentile of the universe's surprises in the previous 365 days (at least 50).
- **Two stages.**
  - Stage 1 (screen) uses XBRL EPS, which appears only at the 10-Q, a few weeks after the
    release, so it is an upper bound. If stage 1 fails, #37 is killed.
  - If it passes, stage 2 re-runs it with EPS read from the press releases (run 22's
    validated reader). Only stage 2 can pass #37.
- **Survivorship (known):** 47% of companies with 2020 quarterly EPS have no current listing
  with free prices (run 15). Any pass is provisional on that.

## Run 24 pre-registration: S&P 500 option spreads (trials #38-#40), before any return was looked at

Owner's request (2026-12-16): test strategies that trade spreads. Robinhood's agentic tools
support 2-4 leg orders (verticals, iron condors, butterflies, calendars), but only on options
Level 3 with a margin or limited-margin account; a cash account cannot open spreads. Unlike a
cash-secured put (about $68,000 per SPY contract), a defined-risk spread can fit a $1,000
account: a SPY spread with $5 between strikes risks at most $500.

Data: Cboe's free strategy benchmark indexes (cdn.cboe.com), daily since 1986. Each sells a
monthly SPX option structure at expiration and holds T-bills as collateral. Only the files'
dates were looked at before this was written.

- **#38 CNDR, iron condor:** sells a one-month out-of-the-money put spread and call spread.
- **#39 BFLY, iron butterfly:** sells the at-the-money put and call, and buys wings further out.
- **#40 CLLZ, put-spread collar:** holds the S&P 500, buys a put spread and sells a call to pay
  for it.
- **Costs, not in the indexes:** #38 and #39 trade four legs a month on a small collateral
  base, so 0.25% of index value per monthly roll (3% a year). #40's options are small next to
  its stock position: 0.05% per roll. 2x reported, and before-cost results shown.
- **Pass rule (as #34):** test (2023 on) Sharpe above SPY's; test max drawdown smaller than
  SPY's at the same volatility; train (2020-2022) Sharpe not below SPY's; 1990-2019 Sharpe not
  below SPY's (long-history robustness in place of hold lengths, which a fixed monthly roll
  does not have). Each is its own trial; the p-value is judged against 0.05/40.
- **Prior stated now:** selling spreads earns the volatility premium (as #34) but caps gains;
  iron condors lose big in sharp moves either way. Run 18 found the put-write premium did not
  beat SPY's Sharpe after 2020.

## Run 25 pre-registration: earnings announcement premium (trial #41), before running

Edge (who loses): before a scheduled earnings release, attention-driven buyers bid up stocks
about to announce, and investors demand a premium for the risk concentrated in that day.
Big funds don't arbitrage it away because it is small per event and needs constant turnover.
Research: Frazzini and Lamont (2007); Barber, De George, Lehavy and Trueman (2013); Savor
and Wilson (2016). Needs no EPS: only past release dates, known a year ahead.

- **Expected date:** each 8-K item 2.02 release (the first in any 45-day window per company)
  predicts the next year's: release date + 364 days (same weekday). No use of the actual date.
- **Trade:** buy at the close 5 trading days before the expected date (T-5); sell at the close
  of the trading day after it (T+1). Point-in-time S&P 500 members only (member at T-5). 20
  slots of 5%, filled in date order (ties by ticker), skipped when full; idle money in SHY.
  0.07% per side.
- **Neighbors (gate):** windows T-10 to T+1 and T-2 to T+1; each one's test Sharpe minus SPY's
  must have the same sign as #41's.
- **Windows:** train 2020-2022, test 2023 on; also reported, not gated: 2013-2019 (release
  dates from 2010-2017 filings, prices cover 86-94% of members, flattering).
- **Pass rule (owner's):** test Sharpe above SPY's; test drawdown smaller than SPY's at the
  same volatility; train Sharpe not below SPY's; neighbors agree. p against 0.05/41.
- **Attacking it:** the premium is a few tenths of a percent per event, and at about six
  trading days per trade, costs (0.14% per round trip, about 5% a year if fully invested) may
  eat it. Slots fill in date order, so in busy weeks the stocks chosen depend on ticker order,
  which is arbitrary but not tuned.

## Run 26 pre-registration: insider cluster buying (trial #42), before any insider data was downloaded

Edge (who loses): officers and directors know their company better than anyone. When several
of them buy shares with their own money in the open market, sellers on the other side are
trading against better information. Big funds cannot copy it at scale: buys are small,
scattered and in thinly traded names, and the public filing (Form 4, within 2 business days)
is the only signal. Research: Lakonishok and Lee (2001); Jeng, Metrick and Zeckhauser (2003);
Cohen, Malloy and Pomorski (2012); Alldredge and Blank (2019) on cluster buying.

- **Data:** SEC's free Insider Transactions Data Sets (Forms 3/4/5, quarterly, 2012 Q1 to the
  latest published quarter, 2026 Q1).
- **Purchase:** Form 4, non-derivative transaction code P (open-market purchase), acquired, by
  a reporting owner who is a director or an officer, worth at least $10,000 (shares x price).
- **Signal:** a cluster, meaning purchases by at least 2 distinct such insiders of the same
  company within 30 calendar days. The signal date is the filing date of the Form 4 that
  completes the cluster; a company can signal again only after 90 calendar days.
- **Trade:** point-in-time S&P 500 members (member on the signal date); buy at the next close;
  20 slots of 5%, skipped when full; idle money in SHY; 0.07% per side.
- **Holds:** 60 trading days (main), 30 and 90.
- **Windows and pass rule (as run 15):** train 2020-2022, test 2023 on (no signals after the
  last published quarter). Test Sharpe above SPY's for all three holds; the 60-day hold's test
  drawdown smaller than SPY's at the same volatility; its train Sharpe not below SPY's.
  2013-2019 reported, not gated. p against 0.05/42.
- **Attacking it:** the research finds the effect strongest in small firms; S&P 500 clusters are
  rarer and better watched, so the edge may be small here. Insiders often buy after price falls
  (contrarian), which can mean holding falling stocks.

## Run 27 pre-registration: insider cluster buying in small/mid caps (trial #43), before running

#42's rule, unchanged (clusters of 2+ director/officer open-market purchases of at least $10,000
within 30 days, signal at the completing Form 4's filing date, 90-day cooldown), applied to
run 15's universe instead of the S&P 500: ranks 1,001-3,000 by market value each June, price
of at least $3, 20-day dollar volume of at least $1M, 0.25% per side, 20 slots. Holds 60
(main), 30 and 90. Pass rule and windows as run 15. The research finds insider-purchase
returns concentrated in small firms (Lakonishok and Lee 2001).

Known bias: free prices miss companies delisted since (47% of 2020 small-cap EPS filers have no
current listing). Insider buying before a failure would be missing, which flatters the result;
a pass is provisional on that.

## Run 28 pre-registration: net share buybacks (trial #44), before running

Edge (who loses): managers buy back shares when they think the stock is cheap and issue shares
when it is dear; investors under-react to both. Unlike most anomalies, it holds in large caps.
Research: Ikenberry, Lakonishok and Vermaelen (1995); Pontiff and Woodgate (2008); Fama and
French (2008).

- **Shares:** dei:EntityCommonStockSharesOutstanding from SEC filings (all share classes on the
  same filing summed), point in time by filing date. **Split adjustment:** shares x (raw
  price / adjusted price), counting only one-day jumps of more than 15% in that ratio (splits),
  so dividends do not count as buybacks.
- **Signal:** at each month end from 2013, the 12-month change in split-adjusted shares
  (latest filing vs the latest filing at least 365 days earlier and no more than 455). Changes
  beyond +-50% (mergers, spin-offs) are excluded.
- **Portfolio:** point-in-time S&P 500 members with prices; the decile with the biggest share
  reductions, equal weight, bought at the month-end close and held for the month (no
  rebalancing within it). 0.07% per side on the names that change each month.
- **Neighbors (gate):** the quintile and the 5% tail; each one's test Sharpe minus SPY's must
  have the same sign as #44's.
- **Pass rule (owner's):** test (2023 on) Sharpe above SPY's; test drawdown smaller than SPY's
  at the same volatility; train (2020-2022) Sharpe not below SPY's; neighbors agree. 2013-2019
  reported, not gated (prices cover 86-94% of members). p against 0.05/44.

## Plan from the owner (2026-12-16), sent from another session

Phase 1: risk-managed SPY core (trials #45-#48). Phase 2: data not yet used, one family at a time,
only with published evidence: (a) FINRA short interest, (b) options signals (put/call, IV skew)
if free history exists, (c) cross-asset time-series momentum on liquid ETFs, (d) smaller stocks
only with long, clean history. Phase 3: anything that passes the full rule gets its own paper
ledger with a fixed gate of closed trades; a backtest pass alone is not a winner.

## Run 29 pre-registration: risk-managed SPY core (trials #45-#48), before running

Edge claimed by the research: trend and volatility filters do not raise long-run returns much,
but they sidestep part of the deepest drawdowns, because crashes cluster in high-volatility,
below-trend periods (Faber 2007; Moreira and Muir 2017; Antonacci 2014; Hurst, Ooi and Pedersen
2017). No leverage (cash account): weights stay between 0 and 1, and the rest is in T-bills
(13-week rate, ^IRX). Signals use closes up to day t; trades fill at the close of day t+1. Costs:
0.07% per side on the traded fraction.

**Overlap disclosed.** Run 2 tested leveraged versions (2x volatility target, 2x/3x 200-day
rules) and classic dual momentum (GEM, with bonds), on 2018 on. Those results were seen, so
this family's 2018-on behaviour is partly known; these are new trials because the rules
(no leverage, TLT, the owner's full rule with neighbors) differ.

- **#45 200-day trend:** SPY when its close is above its 200-day simple average, else T-bills.
  Neighbors: 150 and 250 days.
- **#46 10-month trend:** at each month end, SPY for the next month if its close is above the
  average of the last 10 month-end closes, else T-bills. Neighbors: 8 and 12 months.
- **#47 volatility target:** weight in SPY = min(1, 12% / annualized 20-day realized
  volatility), recomputed daily. Neighbors: 10% and 15% targets.
- **#48 dual momentum:** at each month end, rank SPY, EFA and TLT by 12-month total return.
  Hold the top one if its return beats T-bills over the same 12 months, else T-bills.
  Neighbors: 6- and 9-month lookbacks.
- **Pass rule (owner's full rule, as runs 9-14):** test (2023 on) Sharpe above SPY's; test max
  drawdown smaller than SPY's at the same volatility; train (2020-2022) Sharpe not below
  SPY's; both neighbors' test Sharpe minus SPY's has the same sign. Reported: Sharpe and max
  drawdown against plain buy-and-hold SPY, 2x costs, time in SPY, and 2003-2019 (not gated).
  Each is its own trial; p against 0.05/48.

**Phase 1 status (2026-12-16):** complete. #45-#48 were all killed (backtest/RESULTS_run29.md).
Nothing honest is left to test in this family without tuning on seen results.

## Run 30 pre-registration: FINRA short interest (trials #49-#50; owner's plan, phase 2a), before any short-interest data was downloaded

Edge (who loses): short sellers are mostly informed (Asquith, Pathak and Ritter 2005; Boehmer,
Jones and Zhang 2008). When they cover, or barely bother to short a stock, the other side of
their past trades and the market's slow reading of the data lose. Long only, so the trades are
stocks short sellers are leaving or avoiding. Research for the long side: Boehmer, Huszar and
Jordan (2010), "The good news in short interest" (lightly shorted stocks earn positive abnormal
returns).

- **Data:** FINRA consolidated short interest (free API, from 2018), the mid-month settlement
  date each month. It counts as known 8 business days after settlement (FINRA publishes about
  7 business days later); the portfolio is formed at that day's close and held until the next
  month's formation day.
- **Universe:** point-in-time S&P 500 members with prices. Equal weight; 0.07% per side on
  the names that change.
- **#49 short interest falling:** the decile with the biggest one-month percentage drop in shares
  short (this month's mid-month figure vs last month's). Names with a split flag in either
  month are excluded.
- **#50 lightly shorted:** the decile with the lowest days to cover (shares short / average daily
  volume, as FINRA reports it).
- **Neighbors (gate, each trial):** the quintile and the 5% tail.
- **Pass rule (owner's full rule):** test (2023 on) Sharpe above SPY's; test drawdown smaller than
  SPY's at the same volatility; train (2020-2022) Sharpe not below SPY's; neighbors agree.
  2018-2019 reported, not gated. p against 0.05/49 and 0.05/50.

**Phase 2a status:** complete. #49-#50 were killed (backtest/RESULTS_run30.md).

**Phase 2b status (options signals):** nothing honest to test.
- Cboe's free put/call ratio history (equity, index, total) ends 2019-10-04, so it cannot
  cover the 2020-2022 or 2023-on windows.
- Stock-level implied-volatility skew (Xing, Zhang and Zhao 2010) needs per-stock option
  history that is not free; the free Massive tier covers only about 2 years.
- The aggregate SKEW index has weak or no published evidence of predicting S&P 500 returns,
  so per the owner's plan it is dropped.

**Phase 2c status (cross-asset time-series momentum):** already tested.
- Run 1 tested 12-month TSMOM and 10-month-SMA trend across SPY, EFA, IEF, GLD, DBC and VNQ
  (inverse-volatility weights, no leverage); both failed.
- Re-judged on the owner's full-rule windows as a check (no new trial):
  - TSMOM: train Sharpe 0.00 and test 0.54, vs SPY 0.39 and 0.84.
  - SMA: 0.33 and 0.34.
- The levered, volatility-scaled version in the research (Moskowitz, Ooi and Pedersen 2012)
  needs leverage, which the cash account rules out. Nothing honest is left.

## Run 31 pre-registration: smaller stocks with long, clean history (trials #51-#52; phase 2d), before running

Data: Ken French's data library, monthly value-weighted portfolios of all NYSE/AMEX/Nasdaq stocks,
survivorship-free since 1963. "Small" = below the NYSE median market value.

- **#51 small, high profitability:** 6 portfolios on size x operating profitability, the SMALL
  HiOP portfolio (research: Novy-Marx 2013; Fama and French 2015; Asness, Frazzini, Israel,
  Moskowitz and Pedersen 2018). Rebalanced each June: costs of 0.5% a year.
- **#52 small, high momentum:** 6 portfolios on size x prior 12-2 month return, the SMALL HiPRIOR
  portfolio (research: Jegadeesh and Titman 1993; momentum is strongest in small stocks).
  Rebalanced monthly: costs of 2% a year.
- **Neighbors (gate):** the corner portfolio of the 25 portfolios (smallest-size quintile x
  highest profitability or momentum quintile): same sign of test Sharpe minus SPY's.
- **Pass rule:** owner's full rule on monthly returns against SPY (test 2023 to the latest
  month; train 2020-2022), plus a long-history check: 1963-2019 Sharpe not below the French
  market portfolio's. p against 0.05/51 and 0.05/52.
- **Tradability note:** a $1,000 account would hold such a portfolio through an ETF.
  Fund-specific results are not part of this test.

**Phase 2d status:** complete. #51-#52 were killed on the test window (backtest/RESULTS_run31.md).

**Phase 2 status:** complete. 2a killed (#49-#50); 2b had no free history to test honestly; 2c
was already tested in run 1 and fails the full rule on re-check; 2d killed (#51-#52).

**Phase 3 status:** nothing has passed the owner's full rule, so no new paper ledger has been
opened. The existing paper ledgers (run 12 rule, #35 walk-forward, run 13 rule; release-day and
10-Q earnings drift) keep running daily with a 60-closed-trade gate.

## Run 32 pre-registration: large-cap profitability and conservative investment (trials #53-#54), before running

Not yet tested in large caps (runs 6-7 covered momentum, low variance and value). Research: profitable
firms and firms that invest conservatively earn more, in big stocks as well as small (Novy-Marx 2013;
Fama and French 2015; Hou, Xue and Zhang 2015). Data: Ken French's survivorship-free value-weighted
portfolios, monthly, since 1963. "Big" = above the NYSE median market value.

- **#53 big, high profitability:** 6 portfolios on size x operating profitability, BIG HiOP. Annual
  rebalance; 0.3% a year in costs.
- **#54 big, conservative investment:** 6 portfolios on size x investment (asset growth), BIG LoINV.
  Annual rebalance; 0.3% a year in costs.
- **Neighbors, pass rule and history check:** as run 31. The neighbor is the 5x5 corner (biggest
  quintile x highest profitability or lowest investment). The owner's full rule on monthly returns
  vs SPY (train 2020-2022, test 2023 on), plus 1963-2019 Sharpe not below the French market's.
  p against 0.05/53 and 0.05/54.

## Search status (2026-12-16, after trial #54)

Every free-data, long-only family with published evidence that this project could test honestly has
been tested:
- calendar effects, pre-FOMC drift, intraday and overnight
- momentum, value, low variance, small value, profitability and investment, in big and small stocks
- earnings drift (large and small, release day and 10-Q)
- the earnings announcement premium
- insider buying (large and small)
- buybacks, short interest
- trend and volatility timing, dual momentum
- VIX and gap timing
- option selling and spreads

No trial passes the owner's full rule. The closest are run 12's release-day earnings rule (test
Sharpe 1.42 vs 0.86, but it fails 2020-2022) and large-cap profitability (#53, which fails only the
2023-on Sharpe, 1.18 vs 1.24).

Further variants of these families would be tuning on seen results. New trials need a new data
source or idea from the owner. The forward paper ledgers of the earnings-drift rules run daily
with a 60-closed-trade gate.

## Run 33 pre-registration: quality with a volatility-target overlay (trial #55), before the daily data was downloaded

Owner's plan (2026-12-16, second): combine the two best near-misses with fixed settings and no
tuning.
- **Base:** #53's portfolio, French BIG HiOP (big, high operating profitability, value-weighted),
  daily returns, less 0.3% a year in costs.
- **Overlay:** #47's rule applied to the base itself. Weight = min(1, 12% / annualized 20-day
  realized volatility of the base), decided at each close and traded at the next; the rest
  earns the T-bill rate (French RF). 0.07% per side on weight changes.
- **Neighbors (gate):** 10% and 15% targets; same sign of test Sharpe minus SPY's.
- **Pass rule:** the owner's full rule on daily returns vs SPY: test (2023 to the latest French
  date) Sharpe above SPY's; test drawdown smaller than SPY's at the same volatility; train
  (2020-2022) Sharpe not below SPY's; neighbors agree. Plus 1963-2019 Sharpe not below the
  French market's. p against 0.05/55.
- **Known before running:** each part alone failed only the 2023-on Sharpe test (#53 monthly 1.18
  vs 1.24; #47 daily 0.74 vs 0.84), so this was chosen with that in view. Combining two
  near-misses is a selection on seen results, and a pass would need the paper ledger to
  confirm it.

## Run 34 pre-registration: SPY plus a 20% market-neutral factor sleeve (trial #56), before running

Owner's plan (2026-12-16, second), one fixed spec with no tuning.
- **Sleeve:** a 50/50 mix of French's long-short profitability factor (RMW, robust minus weak) and
  momentum factor (Mom), daily. Collateral earns the T-bill rate (sleeve = RF + 0.5 RMW + 0.5 Mom),
  less 2% a year in costs: long-short factor portfolios trade far more than an index, and the
  research puts momentum's costs at several percent a year (Novy-Marx and Velikov 2016).
- **Portfolio:** 80% SPY and 20% sleeve, rebalanced to 80/20 at each month end (drifting in between),
  0.07% per side on the rebalancing trades. No leverage, so "added at a fixed 20% weight" is
  read as 20% of the account. A 100% SPY + 20% sleeve version (120% gross) is reported for
  context only.
- **Neighbors (gate):** 10% and 30% sleeve weights; same sign of test Sharpe minus SPY's.
- **Pass rule:** the owner's full rule on daily returns vs SPY (train 2020-2022; test 2023 to the
  latest French date); plus 1963-2019 Sharpe not below the French market's (the same mix with the
  market in place of SPY). p against 0.05/56.
- **Not tradable in this account:** the sleeve needs short selling, which a cash account cannot do.
  Even a pass would only show whether such a sleeve would have helped, not a strategy the owner
  can run on Robinhood as set up.

## Owner's third plan (2026-12-16): microcap earnings drift, then phase 4

Free data only, nothing bought. Order: microcap earnings drift first, then phase 4: (a) SPY calendar
effects, (b) SPY macro risk filters from FRED, (c) Lazy Prices, (d) overnight vs intraday.

**Phase 4a and 4d were already tested; no new trials.**
- 4a: turn-of-month (#22) and pre-FOMC drift (#26, using the Fed's FOMC calendar) were run with the
  owner's rule in runs 9-10 and killed. Turn-of-month: test Sharpe 0.28 vs SPY 0.85. Pre-FOMC: -0.73.
  The research's own long histories show both shrank after publication (turn-of-month t 5.65
  before 1988, 0.63 since 2018; pre-FOMC t 3.31 in 1994-2017, then gone).
- 4d: SPY close-to-open (#23) was killed in run 9 (test Sharpe -3.61): the overnight return is
  real before costs, but two trades a day cost a retail account far more.
  - The same arithmetic applies to any large cap traded daily: 2 x 0.07% x 252 days is about 35%
    a year in costs.
  - The cross-sectional version (Lou, Polk and Skouras 2019) holds the overnight leg long and
    short daily, which a cash account cannot do.
  - Re-running identical rules would be a repeat, not a test.

## Run 35 pre-registration: microcap earnings drift (trial #57), before running

Research: post-earnings drift now survives mainly in the smallest stocks (Martineau 2022;
Subrahmanyam 2025, reported in the UCLA Anderson Review). Run 23 (#37) tested ranks 1,001-3,000;
this tests the smallest stocks.

- **Universe:** each June, companies whose market value (SEC shares outstanding x close) is below
  the NYSE 20th-percentile breakpoint (Ken French's ME breakpoints file), from run 15's listing
  data. At each event: close of at least $2 and 20-day average dollar volume of at least $250,000,
  so a 5% position of a $1,000 account is a tiny fraction of a day's trading. Only companies with
  at least 2 years of price history before the event ("long history").
- **Signal:** run 12's surprise (seasonal random walk on quarterly basic EPS, at least 6 of the past
  8 changes), dated at the 8-K item 2.02 release; buy at the next close when it is above the 90th
  percentile of the universe's surprises over the previous 365 days (at least 50). Two stages as
  run 23: stage 1 uses XBRL EPS (an upper bound, since it appears only at the 10-Q); only if stage
  1 passes is it re-run with EPS read from the press releases.
- **Trade:** 20 slots of 5%; hold 60 trading days (main), 30 and 90; idle money in SHY.
- **Costs:** 0.75% per side (spread plus impact for microcaps); 1.5% per side also reported.
- **Pass rule (as run 15):** test Sharpe above SPY's for all three holds; the 60-day hold's test
  drawdown smaller than SPY's at the same volatility; its train Sharpe not below SPY's. Train
  2020-2022, test 2023 on. p against 0.05/57.
- **Survivorship, stated plainly:** free daily prices exist only for companies still listed. SEC
  EDGAR has the filings of companies that died since but not their prices, so they cannot be
  added; this bias is largest in microcaps and flatters the result. The share of 2020 earnings
  filers in the microcap range with no current price data is measured and reported.

## Run 36 pre-registration: SPY macro risk filters from FRED (trials #58-#59), before any FRED data was downloaded

Research: credit spreads lead stock market stress (Gilchrist and Zakrajsek 2012). An inverted
yield curve predicts recessions (Estrella and Mishkin 1998), though its timing for stocks is weak.
- **#58 credit spread:** SPY when Moody's BAA corporate yield minus the 10-year Treasury (FRED
  BAA10Y, daily) is at or below its own 252-trading-day average, else T-bills. Neighbors: 126- and
  504-day averages.
- **#59 yield curve:** SPY when the 10-year minus 3-month Treasury spread (FRED T10Y3M, daily) is
  above zero, else T-bills. Neighbors: 10-year minus 2-year (T10Y2Y) above zero; T10Y3M's 20-day
  average above zero.
- **Timing:** each day uses the FRED value of the previous day (published with a lag); trades at
  the close, then held. 0.07% per side on switches. T-bills earn ^IRX.
- **Pass rule:** the owner's full rule (test 2023 on Sharpe above SPY's, drawdown smaller than SPY's
  at the same volatility, train 2020-2022 Sharpe not below SPY's, neighbors agree). 1994-2019
  reported, not gated. p against 0.05/58 and 0.05/59.

## Run 37 pre-registration: Lazy Prices (trial #60), before any filing text was downloaded

Research: Cohen, Malloy and Nguyen (2020), "Lazy Prices". Firms whose annual report changes little
from last year's ("non-changers") outperform firms that change it a lot, and investors are slow to
read the changes. Long only, so the trade is the non-changers.
- **Text:** each point-in-time S&P 500 member's 10-K (primary document from EDGAR), 2011 on, as plain
  lower-case words. Similarity = cosine similarity of word-count vectors between a 10-K and the same
  company's previous 10-K.
- **Portfolio:** at each month end from 2013, members whose latest 10-K was filed in the past 12
  months are ranked by that similarity. The top quintile (most similar) is held equal weight for
  the month; 0.07% per side on names that change.
- **Neighbors (gate):** the top tercile and the top decile.
- **Pass rule:** the owner's full rule (train 2020-2022, test 2023 on); 2013-2019 reported, not
  gated. p against 0.05/60.
- **Known before running:** in the paper much of the long-short return comes from the changers'
  underperformance (the short side), so the long-only side may be weak.

**Result (run 37): killed.** Test Sharpe 0.57 vs SPY 0.85 (p 0.81); train 0.48 vs 0.39; neighbors
0.58 and 0.64, same sign. The long side lagged SPY by 5-6 points a year from 2023 at every cutoff,
as warned above. Owner's third plan is complete: 4a and 4d already tested, 4b (#58-#59) and 4c (#60)
killed. See backtest/RESULTS_run37.md.

## Run 38 pre-registration: dividend month premium (trial #61), before running

Research: Hartzmark and Solomon (2013, "The dividend month premium", JFE): stocks earn about 0.4-0.5%
a month more than others in months when they are predicted to pay a dividend, 1927-2011. The
effect holds in large stocks. Who loses: investors who buy before the dividend because they want
the dividend itself, which pushes prices up into the ex-date. Why it might last: the price pressure
comes from investors who do not care about total return. Not tested before in this project.

- **Ex-dividend dates:** from run 4's prices (no new data). Yahoo's adjusted close divided by its
  raw close steps up on each ex-dividend day. A step of 0.02% to 15% counts as a dividend. Larger
  steps are splits in Tiingo's unadjusted closes and are ignored.
- **Portfolio:** at each month end from 2013, S&P 500 members (point in time) with an ex-dividend
  date in the same calendar month a year earlier (month m-12) are held equal weight for the next
  month. 0.07% per side on names that change.
- **Neighbors (gate):** ex-date in month m-3; ex-date in both m-3 and m-12.
- **Pass rule:** the owner's full rule (train 2020-2022, test 2023 on); 2013-2019 reported, not
  gated. p against 0.05/62.
- **Known before running:** dividend payers in equal weight lean towards value. The test window
  was led by a few large growth stocks, several of which pay small or no dividends. Taxes on
  dividends in a taxable account are not modeled.

## Run 39 pre-registration: industry momentum with sector ETFs (trial #62), before running

Research: Moskowitz and Grinblatt (1999, "Do industries explain momentum?"): industries with the
highest past 6-month returns beat those with the lowest over the next months. Much of stock
momentum is industry momentum. Who loses: investors who are slow to react to industry-wide news
(Hong, Torous and Valkanov 2007). Not tested before: earlier momentum trials were stock-level (#18),
cross-asset trend or dual momentum (#45-#48), never ranking sectors.

- **Universe:** the Select Sector SPDR ETFs: XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY, plus XLRE
  and XLC once each has 6 months of prices. Yahoo adjusted closes.
- **Portfolio:** at each month end, rank by total return over the past 6 months. Hold the top 3
  equal weight for the next month. Traded at the month-end close, as in runs 28 and 37. 0.07% per
  side on turnover.
- **Neighbors (gate):** 3-month and 12-month lookback.
- **Long history (reported, not gated):** the same rule on Ken French's 12 value-weighted industry
  portfolios, top 3 of 12, 1927-2019, against the French market.
- **Pass rule:** the owner's full rule (train 2020-2022, test 2023 on). p against 0.05/62.
- **Known before running:** I know which sectors led in 2020-2026 (technology in 2023-2024,
  energy in 2022). The rule's settings come from the paper and are fixed here, but that knowledge
  is why this trial needs the long history and the forward ledger before anyone trusts a pass.

## Run 40 pre-registration: high-volume return premium (trial #63), before any volume was downloaded

Research: Gervais, Kaniel and Mingelgrin (2001, "The high-volume return premium", JF): stocks with
unusually high trading volume over a day or week, relative to the previous 10 weeks, beat those
with unusually low volume over the following month. Kaniel, Ozoguz and Starks (2012) find it in
most countries. Who loses: no forced loser. The story is visibility: a volume shock attracts
attention and new buyers (Miller 1977; Merton 1987), so it is a payment for being noticed, which
may be weak in large stocks that are always visible. Not tested before in this project.

- **Data:** daily volume. Yahoo's chart API for run 4's Yahoo tickers (new download, cached in
  data/sp500/yahoo_vol/); the cached Tiingo files already hold volume (raw shares).
- **Signal:** each Friday close (last trading day of the week), an S&P 500 member (point in time)
  is flagged if its total share volume that week is the highest of the 11 weeks ending that week
  (the formation week against the previous 10, as in the paper).
- **Portfolio:** equal weight in every stock flagged in the last 4 weeks (a 20-trading-day hold),
  rebalanced at each Friday close, 0.07% per side on turnover. T-bills when nothing is flagged.
- **Neighbors (gate):** 2-week and 10-week holds (10 and 50 days, both in the paper).
- **Pass rule:** the owner's full rule (train 2020-2022, test 2023 on); 2013-2019 reported, not
  gated. p against 0.05/63.
- **Known before running:** the paper's effect is largest in small stocks. Volume shocks often
  come with earnings news, so this overlaps with run 14's earnings-reaction drift (#30, killed).
  Shares outstanding change over time but slowly, so share volume is used without scaling.

## Search status (2026-12-16, after trial #63)

The owner's third plan is complete, and three more free-data families with published evidence
were tested: the dividend month premium (#61), industry momentum with sector ETFs (#62) and the
high-volume return premium (#63). All were killed. The pattern is the same as before: most beat
or matched SPY in 2020-2022 and trailed it from 2023 on.

Free ideas not yet tested, and why:
- 13F "best ideas" (Cohen, Polk and Silli 2010): SEC Form 13F data sets are free from 2013, but
  holdings come by CUSIP with no ticker. The CUSIP-to-ticker mapping would be built by name
  matching, which is error-prone. It is a large build.
- Industry return seasonality (Heston and Sadka 2008; Keloharju, Linnainmaa and Nyberg 2016): needs
  10-20 years of same-calendar-month history per sector. The sector ETFs start in 1998-2018, so the
  signal would come from French industries that do not map cleanly onto the ETFs.

## Run 41 pre-registration: 13F "best ideas" (trial #64), before the 13F data was processed

Research: Cohen, Polk and Silli (2010, "Best ideas"): each fund manager's highest-conviction stock,
the one with the largest weight above its market weight, beat the market by about 1-2.5% a month in
1991-2005; the rest of their portfolios did not. Who loses: investors in diversified funds, where
managers dilute their best ideas for asset-gathering and risk reasons. Why it might last: holdings
are public with a 45-day lag, but few investors aggregate them this way. Free data: SEC Form 13F
data sets (www.sec.gov), filings from 2013 Q2 on. One file was downloaded to read the column layout;
no holdings were processed.

- **Filings:** original 13F-HR reports (no amendments, no options rows, share positions only) for
  each quarter, filed within 46 days after the quarter ends.
- **Mapping to tickers:** a holding's issuer name (normalized: upper case, no punctuation or
  suffixes such as INC, CORP, CO, LTD, PLC, THE) is matched to the SEC company names and former
  names (data/sec/companies.csv) of point-in-time S&P 500 members, via the run 12 ticker-to-CIK
  map. The match is accepted only if the CUSIP's reported price (value / shares) is within 3% of
  the stock's close on the quarter's last day times a split ratio of 1, 2, 3, 4, 5, 10, 20, 1/2,
  1/3, 3/2 or 2/3 (Yahoo's closes are adjusted for later splits).
- **Best idea:** for each filing manager with at least 20 mapped S&P 500 holdings, weight = value /
  the manager's mapped S&P 500 value; market weight = the stock's value summed over all filers /
  the total. The best idea is the stock with the largest weight minus market weight.
- **Portfolio:** each stock weighted by the number of managers whose best idea it is. Formed at the
  close of the first trading day at least 46 days after the quarter ends, held until the next
  formation (about 3 months), 0.07% per side on weight changes.
- **Neighbors (gate):** equal weight in each distinct best idea; each manager's top 3 by tilt.
- **Pass rule:** the owner's full rule (train 2020-2022, test 2023 on); mid-2013 to 2019 reported,
  not gated. p against 0.05/64.
- **Known before running:** later studies find the best-ideas premium smaller after 2005 and
  concentrated in smaller, less liquid stocks. This run sees only S&P 500 stocks, and the ticker
  map links about 615 of the 848 tickers in the index since 2010.

**Run 41 amendment 1 (mapping fix, before any returns were computed).** A mapping check on the
2022 Q4 holdings matched 91% of holdings value. Danaher, Comcast, GE, 3M, Booking and Visa were
rejected for two reasons:
- Yahoo's closes are adjusted for later spin-offs and for splits outside the list (Booking's
  25-for-1), so the price check failed correct matches.
- Some current members are missing from data/sec/companies.csv.

The fix:
- Names from Wikipedia's current S&P 500 list (data/sp500/sp500_current.csv) are added.
- A holding whose full normalized name matches a member's name exactly is accepted without the
  price check. If the company has more than one listed class, the class whose price is closest
  is chosen.
- The price check still applies to prefix (first-two-word) matches.
- Rows whose class title marks preferred stock, warrants, rights, notes or units are dropped.
- (Also amendment 1, before any returns.) State tags in SEC names ("/NY/", "/DE/") are stripped.
- A holding counts as an exact match if any of the issuer names filers used for that CUSIP matches
  exactly, not only the most common spelling.
- The 13F files are filtered again with the added names (Visa, Corning, Tyson and Constellation
  Brands had been dropped at the download step).

## Run 42 pre-registration: industry return seasonality with sector ETFs (trial #65), before running

Research: Heston and Sadka (2008, "Seasonality in the cross-section of stock returns"): a stock's
return in the same calendar month of past years predicts its return this month, for up to 20
years. Keloharju, Linnainmaa and Nyberg (2016, "Return seasonalities", JF) find the same in
industries, countries and factors. They read it as seasonal risk premia, not mispricing, so it may
persist. Who loses: no clear loser (a risk premium story). Not tested before in this project.

- **Universe:** the 9 original Select Sector SPDR ETFs (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV,
  XLY). XLRE and XLC join once they have 10 years of history (XLRE from October 2025; XLC not yet).
- **Signal:** at each month end, each ETF's average return in the coming calendar month over all
  previous years available, up to 20 (at least 10). Hold the top 3 equal weight for the month.
  0.07% per side on turnover. Traded at the month-end close.
- **Neighbors (gate):** top 2 and top 4.
- **Long history (reported, not gated):** the same rule on Ken French's 12 value-weighted
  industries, using exactly 20 past years, 1947-2019, against the French market.
- **Pass rule:** the owner's full rule (train 2020-2022, test 2023 on). The ETFs have 10 years of
  history from 2009, so 2009-2019 is reported, not gated. p against 0.05/65.
- **Known before running:** the published long-short spread is about 1% a month in industries
  before costs. Long-only, the top 3 of 9 sectors capture only part of it, and the full monthly
  turnover costs about 1.7% a year.

## Search status (2026-12-16, after trial #65)

Both free ideas left after trial #63 have now been tested: 13F best ideas (#64, killed, a near-miss
on the drawdown and equal-weight neighbor checks) and industry seasonality (#65, killed). No
free-data, long-only family with published evidence remains untested in this project. Variants of
tested families would be tuning on seen results. New trials need either a new data source (see
docs/CANDIDATES.md for paid options) or a new idea from the owner. The forward paper ledgers keep
running daily.

## Run 43 pre-registration: 13F best ideas in small and mid caps (trial #66), before running

Research: Cohen, Polk and Silli (2010) find the best-ideas premium is largest in smaller, less
liquid stocks, where managers' information matters most. Trial #64 tested S&P 500 stocks only.
This is a new universe, chosen for the reason the paper gives, after #64's result was seen, which
is disclosed here. The owner's goal allows smaller stocks with history and data.

- **Universe:** run 15's ranks 1,001-3,000 by market value, set each July from 2018 (currently
  listed companies only, data/smallmid/listed.csv; companies that died are missing, which flatters
  results, as in run 15).
- **Filings and mapping:** as run 41 with amendment 1. Names come from data/sec/companies.csv for
  the listed CIKs. An exact name match is accepted without the price check only if the name points
  to one company. Names shared by several companies, and prefix matches, need the price check.
- **Best idea:** for each filing manager with at least 20 matched holdings in the universe at the
  quarter end, weight = value / that manager's matched universe value. Market weight = the stock's
  value over all filers / the total. The best idea is the stock with the largest weight minus
  market weight.
- **Portfolio:** each stock weighted by the number of managers whose best idea it is. Formed as in
  run 41 (first trading day at least 46 days after the quarter end), held to the next formation.
  0.25% per side (run 15's small/mid cost).
- **Neighbors (gate):** equal weight in each distinct best idea; each manager's top 3.
- **Pass rule:** the owner's full rule against SPY (train 2020-2022, test 2023 on). p against
  0.05/66. The first formation is in August 2018, so there is little history before the train
  window.

**Update after trial #66:** the small/mid-cap version of best ideas (#66) was also killed. It beat
SPY in 2020-2022 and trailed it from 2023 on, like every other small-cap trial.

## Runs 44-46 pre-registration (trials #67-#69), before running

Three free-data families with published evidence that this project had not tested. One French
accruals file was downloaded to read its column layout; no returns were computed.

**Run 44, Halloween effect (#67).** Bouman and Jacobsen (2002, "The Halloween indicator"); Andrade,
Chhaochharia and Fuerst (2013, "Sell in May and go away just won't go away"); Jacobsen and Zhang
(2018, 300 years of UK data): stock returns from November to April far exceed those from May to
October. Who loses: no clear loser (summer vacations and seasonal risk aversion are the proposed
stories). Rule: hold SPY from the last close of October to the last close of April; T-bills (^IRX)
otherwise. 0.07% per side on each switch. Neighbors (gate): November to May, and October to April.
Long history (reported, not gated): the same rule on ^GSPC price returns plus T-bills, 1960-2019.
Pass rule: the owner's full rule; p against 0.05/69.

**Run 45, low accruals (#68).** Sloan (1996): firms whose earnings are mostly accruals rather than
cash flow do worse later. Green, Hand and Soliman (2011) find it much weaker after 2000. Rule: Ken
French's value-weighted lowest-accrual quintile (Lo 20 of portfolios formed on accruals), monthly,
less 0.3% a year in costs, as in #53. Neighbors (gate): the lowest decile (Lo 10), and a 50/50 mix
of the lowest two quintiles. Long history (reported, not gated): 1963-2019 against the French
market. Pass rule: the owner's full rule on monthly returns against SPY. No ETF tracks it, so a
pass would be a paper result needing a stock-level build.

**Run 46, unlevered risk parity (#69).** Asness, Frazzini and Pedersen (2012, "Leverage aversion
and risk parity"): weighting assets by inverse risk beats a stock-heavy mix on Sharpe. Who loses:
investors who cannot use leverage and overweight stocks to get return. A cash account cannot use
leverage either, so this tests the unlevered version. Rule: SPY, TLT and GLD weighted by the inverse
of each one's 60-day daily volatility, rebalanced at each month end, 0.07% per side. Starts once GLD
has 60 days of prices (2005). Neighbors (gate): 20-day and 120-day volatility. Pass rule: the
owner's full rule; 2005-2019 reported, not gated. p against 0.05/69.

Known before running: 2022 was the worst year for long bonds in decades (risk parity's weak
spot, in the train window), and gold rose strongly in 2024-2025 (the test window).

**Update after trial #69:** the Halloween effect (#67), low accruals (#68) and unlevered risk parity
(#69) were killed (backtest/RESULTS_run44.md).

## Runs 47-48 pre-registration (trials #70-#71), before running

**Run 47, S&P 500 deletions (#70).** Research: Chen, Noronha and Singal (2004) find stocks deleted
from the S&P 500 recover their deletion losses. Research Affiliates (Arnott, Brightman, Kalesnik
and Wu 2022, "Buy the losers, sell the winners: index deletions") find deleted stocks beat added
stocks by about 20 points over the next 12 months, 1990-2021. Who loses: index funds that must sell
deleted stocks on the effective date regardless of price. Why it can last: index funds' rules are
public and fixed. Not tested before in this project.
- **Events:** each removal in data/sp500/sp500_ticker_start_end.csv from 2002 (end_date), except
  ticker renames (run 4's rename map). A stock acquired and delisted at removal has no price the
  next day and drops out without look-ahead.
- **Entry:** close of the first trading day after the removal date, if the stock has a price that
  day. **Hold** 12 months (252 trading days). Equal weight across all open positions, rebalanced
  only by entries and exits; T-bills when none are open. Departed stocks use run 4's delisting
  rule (cash at the last price). Costs 0.25% per side (run 15's small/mid cost).
- **Neighbors (gate):** 6-month and 24-month holds.
- **Pass rule:** the owner's full rule (train 2020-2022, test 2023 on); 2003-2019 reported, not
  gated. p against 0.05/71.
- **Known before running:** only about 10-15 demotions a year (most removals are acquisitions), so
  the portfolio is concentrated in few stocks.

**Run 48, spin-off ETF (#71).** Research: Cusatis, Miles and Woolridge (1993) and McConnell and
Ovtchinnikov (2004): spun-off firms beat the market in their first 1-3 years. Who loses: parent
shareholders and index funds that sell the unfamiliar, often small spun-off shares. Rule: hold
Invesco's S&P spin-off ETF (CSD) from its start (December 2006), Yahoo adjusted closes; its
expense ratio is already in the price. A single fund has no settings, so there is no neighbor gate;
the 2007-2019 history must not have a lower Sharpe than SPY's (gate in place of neighbors). Pass
rule: the owner's full rule otherwise. p against 0.05/71.

**Run 47 amendment 1 (after a first run showed impossible test numbers: 319% a year at 419%
volatility).** Two errors, neither a change to the rule:
- **Code:** the first version rebalanced to equal weight every day. The pre-registration says
  rebalancing happens only at entries and exits. Fixed: holdings drift with prices between events.
- **Data:** price files can continue after a company is gone. Failed banks (SVB, Signature) traded
  over the counter at fractions of a cent, and some tickers were reused by other companies (STI).
  Fixed: a price series is cut at any gap of more than 20 trading days, and run 4's delisting rule
  then applies. A price of zero or less is a total loss.

The first run's numbers are kept in backtest/results_run47_v1.txt, for the record only.

**Update after trial #71:** S&P 500 deletions (#70) and the spin-off ETF (#71) were killed
(backtest/RESULTS_run47.md).

## Runs 49-51 pre-registration (trials #72-#74), before running or downloading split dates

**Run 49, dividend initiations (#72).** Michaely, Thaler and Womack (1995, "Price reactions to dividend
initiations and omissions"): firms that start paying dividends beat the market by about 7% over the
next year. Who loses: investors who underreact to the signal management gives. Not tested before.
- **Events:** an ex-dividend day (adjusted/raw close step of 0.02% to 15%, as in run 38) with none
  in the previous 730 calendar days and at least 730 days of prices before it. Universe: S&P 500
  members (run 4 prices, from 2002) and run 15's small/mid universe (prices from 2018, so events
  only from 2020) on the event day.
- **Entry:** close of the first trading day after the ex-date. **Hold** 12 months. Equal weight over
  open positions, rebalanced only at entries and exits, T-bills when none are open. Run 47's data
  rules apply: series cut at gaps over 20 trading days, run 4's delisting rule, and a price of
  zero or less is a total loss. Costs 0.25% per side.
- **Neighbors (gate):** 6-month and 24-month holds. **Pass rule:** the owner's full rule; p against
  0.05/74.

**Run 50, post-split drift (#73).** Ikenberry, Rankine and Stice (1996) and Desai and Jain (1997):
stocks that split beat the market by about 7% in the following year. Not tested before.
- **Events:** forward splits of at least 5-for-4 (ratio ≥ 1.25), ex-dates from Yahoo's chart API
  split events (new download for run 4's Yahoo tickers and run 15's tickers; cached in
  data/splits/), plus Tiingo's splitFactor for cached Tiingo names. Same universes as run 49.
- **Entry, hold, weights, data rules, costs, neighbors and pass rule:** as run 49.

**Run 51, option-expiration week (#74).** Stivers and Sun (2013): optionable stocks earn higher returns
during the week options expire (the week ending on the third Friday), from hedge rebalancing by
option market makers. Rule: hold SPY from the close of the Friday before expiration week to the
close of expiration Friday (or Thursday when Friday is a holiday); T-bills otherwise. 0.07% per side.
Neighbors (gate): Monday to Thursday of expiration week; expiration week plus the following week.
Long history (reported, not gated): ^GSPC with T-bills, 1990-2019. Pass rule: the owner's full rule;
p against 0.05/74.

**Update after trial #74:** dividend initiations (#72), post-split drift (#73) and option-expiration
week (#74) were killed (backtest/RESULTS_run49.md, RESULTS_run50.md, RESULTS_run51.md).

## Runs 52-53 pre-registration (trials #75-#76), before running

**Run 52, weekly reversal in S&P 500 stocks (#75).** Jegadeesh (1990) and Lehmann (1990): last week's
losers beat last week's winners next week. Nagel (2012, "Evaporating liquidity"): the reversal is
pay for providing liquidity, largest when markets are stressed. Who loses: traders who demand
immediacy. Not tested before (runs 9 and 17 tested gap reversals in SPY itself, not across stocks).
Rule: at each Friday close, buy the 50 point-in-time S&P 500 members with the lowest return over
the past 5 trading days; hold one week, equal weight. 0.07% per side on turnover. Run 47's data
rules apply (gap cut, delisting rule). Neighbors (gate): 25 and 100 stocks. Pass rule: the owner's
full rule; 2003-2019 reported, not gated. p against 0.05/76. Known before running: weekly turnover
near 100% costs about 7% a year at 0.07% per side.

**Run 53, country momentum (#76).** Asness, Moskowitz and Pedersen (2013, "Value and momentum
everywhere"): country equity indexes with high past 12-month returns (skipping the last month) beat
those with low returns. Who loses: investors who underreact to country-level news. Not tested
before: #45-#48 used a two-asset dual momentum (SPY vs EFA), not a cross-section of countries.
- **Universe:** SPY plus iShares country ETFs, each once it has 13 months of prices: EWA, EWC, EWD,
  EWG, EWH, EWI, EWJ, EWK, EWL, EWM, EWN, EWO, EWP, EWQ, EWS, EWU, EWW (1996), EWY, EWZ, EWT (2000),
  EZA (2003). Yahoo adjusted closes.
- **Rule:** at each month end, rank by total return from 12 months to 1 month ago; hold the top 3 equal
  weight for the next month. 0.07% per side on turnover. Traded at the month-end close.
- **Neighbors (gate):** 6-month-minus-1 lookback; top 5. **Pass rule:** the owner's full rule; 1998-2019
  reported, not gated. p against 0.05/76.

**Update after trial #76:** weekly reversal (#75) and country momentum (#76) were killed
(backtest/RESULTS_run52.md).

## Runs 54-55 pre-registration (trials #77-#78), before running or downloading

**Run 54, VIX term-structure timing (#77).** Simon and Campasano (2014) and later work: when one-month
implied volatility (VIX) rises above three-month (VIX3M), markets are under stress and near-term
returns are poor and volatile. Who loses: investors forced to cut risk in stress (the same
mechanism as #47's volatility target, but read from options prices). Not tested before: run 16 (#32)
bought after VIX spikes, and no trial used the term structure. Rule: hold SPY on the next day when
VIX / VIX3M at today's close is below 1; T-bills otherwise (Yahoo ^VIX, ^VIX3M, ^IRX). 0.07% per side
per switch. Neighbors (gate): thresholds 0.95 and 1.05. Pass rule: the owner's full rule; 2007-2019
reported, not gated. p against 0.05/78.

**Run 55, aggregate insider buying (#78).** Seyhun (1988, "The information content of aggregate insider
trading") and Lakonishok and Lee (2001): when insiders across many firms buy more than they sell,
the market does better over the following months. Who loses: outside investors who sell to
informed insiders. Not tested before: #42-#43 used insider buying to pick stocks, not to time the
market.
- **Data:** SEC Insider Transactions Data Sets, 2012 on (downloaded again to count open-market sales,
  code S, as well as purchases, code P; data/insider/agg_*.csv).
- **Signal:** at each month end, for each issuer with Form 4 open-market activity in the past 6
  months (by filing date), the net purchase ratio = (purchase filings − sale filings) / (purchase
  filings + sale filings). The market ratio is the average over issuers.
- **Rule:** hold SPY for the next month when the market ratio is above its own median over all
  previous month ends (at least 36 of them); T-bills otherwise. 0.07% per side per switch.
- **Neighbors (gate):** 3-month and 12-month windows. **Pass rule:** the owner's full rule; 2016-2019
  reported, not gated. p against 0.05/78.

**Update after trial #78:** VIX term-structure timing (#77, failed only the test Sharpe, 0.83 vs 0.85)
and aggregate insider buying (#78) were killed (backtest/RESULTS_run54.md).

## Runs 56-57 pre-registration (trials #79-#80), before running

**Run 56, FOMC cycle (#79).** Cieslak, Morse and Vissing-Jorgensen (2019, "Stock returns over the FOMC
cycle", JF): since 1994 the US equity premium has been earned almost entirely in even weeks of the
FOMC cycle (weeks 0, 2, 4 and 6 after each scheduled meeting). They tie this to systematic informal
Fed communication. Who loses: no clear loser (a risk or information story). Not tested before: run
10 (#26) tested only the day before announcements.
- **Cycle:** day 0 is each scheduled announcement day (run 10's dates). Even weeks are trading days
  -1 to 3, 9 to 13, 19 to 23 and 29 to 33 counted from the latest meeting (day -1 is the day before
  the next meeting).
- **Rule:** hold SPY on even-week days, T-bills on others. 0.07% per side per switch.
- **Neighbors (gate):** the same windows shifted one trading day earlier, and one day later.
- **Pass rule:** the owner's full rule; 1994-2019 reported, not gated. p against 0.05/80.
- **Known before running:** about half the days are held, with some 30 switches a year (about 4% a
  year in costs).

**Run 57, aggregate short interest (#80).** Rapach, Ringgenberg and Zhou (2016, "Short interest and
aggregate stock returns", JFE): high aggregate short interest predicts low market returns, the
strongest predictor in their study. Who loses: investors trading against informed short sellers.
Not tested before: run 30 (#49-#50) used short interest to pick stocks.
- **Index:** at each FINRA settlement date (twice a month, from 2018), the equal-weighted mean of
  log(short interest / shares outstanding) across point-in-time S&P 500 members (shares from SEC
  filings, data/sec/shares.csv, latest filed within 400 days).
- **Rule:** hold SPY until the next settlement date when the index is at or below its mean over the
  previous 12 months; T-bills otherwise. The signal is used from the first close after the
  settlement date plus 8 trading days (FINRA publishes about 7 business days later). 0.07% per side
  per switch.
- **Neighbors (gate):** 6-month and 24-month means. **Pass rule:** the owner's full rule; p against
  0.05/80.

**Update after trial #80:** the FOMC cycle (#79) and aggregate short interest (#80) were killed
(backtest/RESULTS_run56.md).

## Run 58 pre-registration: Russell 1000-to-2000 movers (trial #81), before running

Research: Chang, Hong and Liskovich (2015, "Regression discontinuity and the price effects of stock
market indexing", RFS): stocks just below the Russell 1000/2000 cutoff, which become the largest
Russell 2000 names, beat those just above it, because Russell 2000 funds hold far more of them.
Who loses: index funds that must buy at reconstitution. Not tested before.
- **Ranks:** run 15's method (SEC shares outstanding x close at the end of May, listed companies
  only) as a proxy for Russell's ranks, 2018-2026.
- **Cohort:** stocks ranked 1,001-1,250 this May that ranked 1-1,000 the May before (movers down
  into the small-cap index).
- **Rule:** buy at the last close of June, equal weight, and hold to the last close of December;
  T-bills otherwise. 0.25% per side.
- **Neighbors (gate):** hold 3 months (to the end of September); hold 12 months (to the next June).
- **Pass rule:** the owner's full rule; p against 0.05/81.
- **Known before running:** only 2018-2026 (9 cohorts), survivors only (dead companies are
  missing), and a proxy rank, not Russell's own list. Russell adopted banding in 2007, which
  weakens the cutoff effect.

**Update after trial #81:** Russell 1000-to-2000 movers (#81) were killed (backtest/RESULTS_run58.md).

## Runs 59-60 pre-registration (trials #82-#83), before running

Inverse and short-volatility ETFs give a cash account short exposure by buying a fund, with no
borrowing or short selling.

**Run 59, time-series momentum with an inverse ETF (#82).** Moskowitz, Ooi and Pedersen (2012,
"Time series momentum"): an asset's own past 12-month excess return predicts its next month,
long and short. Who loses: investors slow to react to trends; hedgers. Not tested before: #45-#46
used trend for SPY versus T-bills only. Rule: at each month end, if SPY's 12-month total return
exceeds the T-bill return over the same 12 months, hold SPY next month; otherwise hold SH
(ProShares Short S&P 500, -1x daily). 0.07% per side per switch. Neighbors (gate): 6-month and
9-month lookbacks. Pass rule: the owner's full rule; 2007-2019 reported, not gated. p against 0.05/83.

**Run 60, short volatility with a term-structure filter (#83).** Carr and Wu (2009, "Variance risk
premiums") and Simon and Campasano (2014, "The VIX futures basis"): implied volatility is priced above
realized volatility on average, and short VIX futures positions earn this premium when the curve is
in contango. Who loses: buyers of volatility insurance. Not tested before: run 18 (#34) sold S&P 500
options through ^PUT and XYLD, not VIX futures. Rule: hold SVXY (ProShares Short VIX Short-Term
Futures, -1x until February 2018, then -0.5x) on the next day when VIX / VIX3M at today's close is
below 1; T-bills otherwise. 0.07% per side per switch. Neighbors (gate): thresholds 0.95 and 0.90.
Pass rule: the owner's full rule; 2012-2019 reported, not gated (it includes SVXY's -80% day,
February 5, 2018). p against 0.05/83.

**Update after trial #83:** trend with an inverse ETF (#82) and short volatility via SVXY (#83) were
killed (backtest/RESULTS_run59.md).

## Runs 61-62 pre-registration (trials #84-#85): near-miss combinations, before running

As in trial #55 (the owner's second plan), two near-misses are combined with fixed settings.
**Disclosed:** both combinations were chosen after seeing the parts' results. #64 failed only the
drawdown and equal-weight-neighbor checks. #77 failed only the test Sharpe, and it cuts drawdowns.
That makes these selections on seen results, so even a pass is provisional and needs a forward
paper ledger with a closed-trade or time gate before any live use.

- **Run 61 (#84): 13F best ideas with the VIX term-structure filter.** Hold run 41's portfolio
  (#64, best idea weighted by managers, unchanged) on days after VIX / VIX3M closed below 1;
  T-bills otherwise. 0.07% per side per switch, on top of run 41's costs.
- **Run 62 (#85): quality ETF with the VIX term-structure filter.** Hold SPHQ (Invesco S&P 500
  Quality, the tradable form of #53 used in the near-miss ledger) on days after VIX / VIX3M closed
  below 1; T-bills otherwise. 0.07% per side per switch.
- **Neighbors (gate), both:** thresholds 0.95 and 1.05.
- **Pass rule, both:** the owner's full rule (train 2020-2022, test 2023 on); history reported, not
  gated. p against 0.05/85.

**Update after trial #85:** 13F best ideas with the VIX filter (#84) passed the test Sharpe, test
drawdown and train checks but failed the neighbor check (it passes Rule B). SPHQ with the VIX filter
(#85) was killed (backtest/RESULTS_run61.md).

**Forward ledger for #84 (2026-12-16).** As with #35's Rule B pass, #84 gets a paper ledger:
forward/bestideas_paper.py, run by the daily scheduled task through forward/pead_paper.py.
- Holdings are rebuilt from each new quarterly 13F data set for current S&P 500 members. SEC
  publishes the data sets 2-6 weeks after the backtest's day-46 formation, a disclosed lag.
- The basket is held on days after VIX / VIX3M closed below 1, BIL otherwise.
- Gate: 252 trading days. Then Sharpe above SPY's and a smaller worst loss than SPY's at the same
  volatility. Nothing is traded before that, and only by the owner.

## Forward paper trading (owner's direction, 2026-12-16): no new backtests; trials #86-#88 are forward-only

The owner chose forward paper trading of the best strategies with realistic parameters, allowing
restricted trading windows and technical analysis. No new backtest trials will be run. All live
ledgers move to one engine (forward/paper_engine.py, run by forward/run_all.sh) under
forward/PAPER_RULES.md, written before the first fill:
- $1,000 each, cash account, fractional shares;
- signals at the close, fills at 9:45 ET the next full session (no fills in the first 15 minutes,
  none on half days);
- 5 bps slippage for ETFs, 15 bps for single stocks;
- SEC and FINRA TAF fees on sells;
- dividends on the ex-date;
- cash in BIL.

The superseded close-fill files are in forward/archive_v1/.

**Pre-registered technical overlays (forward-only trials, no backtest), each a separate ledger on
the run 12 signals, fixed before the first forward fill:**
- **#86** enter only if the signal close is above the 50-day simple moving average.
- **#87** skip the entry if 14-day Wilder RSI at the signal close is above 75.
- **#88** enter only if the signal day's volume is above the previous 20 days' average.

Each is judged after 60 closed trades against e12_run12 (the same signals without the overlay)
and SPY. Counting them brings the trial total to 88; the multiple-testing bar is now 0.05/88.
