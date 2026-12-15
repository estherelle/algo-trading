# Run 6 results: big-company momentum and low variance (Ken French data, 1927-2026)

Pre-registration: docs/preregistration-run6.md. Full output: backtest/results_run6.txt.
Monthly, value weighted, survivor-bias-free (CRSP), after the pre-registered costs.
Out of sample = after each idea was published. Market = all US stocks (tracks SPY).

**Neither candidate passes.** Trials after this run: 19.

| | Out-of-sample | CAGR | Sharpe | Max drawdown | Result |
|---|---|---|---|---|---|
| #18 Big-company momentum | Jul 1993 - Oct 2026 (33 years) | 11.6% | 0.61 | -48.3% | fails the luck test (6 of 7 pass) |
| Market, same period | | 10.9% | 0.60 | -50.3% | |
| #19 Big-company low variance | Mar 2006 - Oct 2026 (21 years) | 9.5% | 0.68 | -33.3% | fails the in-sample test and the luck test |
| Market, same period | | 11.1% | 0.65 | -50.3% | |

What it means:

- Momentum in big stocks earned about 0.7% a year over the market for 33 years after it was
  published, before costs. It breaks even at 28 bp per side, so after realistic trading the
  edge is close to zero. Sharpe 0.61 against 0.60 is not distinguishable from luck (p = 0.41).
  Since 2018 it trailed the market (Sharpe 0.63 against 0.71).
- Low variance in big stocks gave nearly the same Sharpe as the market with a much smaller
  worst loss (-33% against -50%, mostly 2008) but about 1.6% a year less return. Over
  1963-2006 its Sharpe was no better than the market's. Since 2018 it trailed clearly (Sharpe
  0.53 against 0.71; 2023-2025 were 9-24 points behind each year). The Sharpe difference is
  not distinguishable from luck (p = 0.43; bar 0.0026).
- Live ETFs (reported, not tested): SPMO beat SPY since late 2015 (16.1% against 13.3% a year,
  Sharpe 0.81 against 0.76) but MTUM did not since 2013; SPLV and USMV had lower returns and
  slightly lower Sharpe than SPY, with smaller drawdowns. One ETF beating SPY over 11 years,
  when its sibling did not, is the kind of result the luck test exists to discount.

Matches the expectations written beforehand (docs/run5-expectations.md): the low-risk idea
reduces losses but does not clear the luck bar; momentum is close to the market.
