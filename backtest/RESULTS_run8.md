# Run 8 results: small-company value (Ken French data)

Pre-registration: docs/preregistration-run8.md. Output: backtest/results_run8.txt.

**Fails 3 of 7 tests (Sharpe vs market, drawdown, luck).** Trials after this run: 21.

Out of sample July 1992 - Oct 2026 (34 years), after 0.40% a year assumed costs: 12.4% a year
against the market's 11.1%, but with much more risk: Sharpe 0.57 against 0.61, worst loss -61%
against -50%. Excess return 2.1% a year, excess Sharpe 0.18; deflated Sharpe 0.000. Since 2018
it trailed badly (9.5% against 13.9% a year, Sharpe 0.39 against 0.71).

Tradable funds (reported, not tested): IJS (since 2000) 9.3% against SPY's 8.1% a year with a
lower Sharpe; VBR (since 2004) 9.2% against 10.2%.
