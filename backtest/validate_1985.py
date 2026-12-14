"""Validate the 200-day leveraged rules on 1985-2003 index data (see the addendum in
docs/preregistration-run2.md). Price indexes, no dividends. Vectorised: signal at day t's
close, filled at t+1's close, so it earns from t+2. 10 bp per side on each switch."""
import numpy as np, pandas as pd
import candidates as c

d = pd.read_csv("data/index_1985_2003.csv", index_col=0, parse_dates=True).ffill()
d = d.loc["1985-10-01":"2003-07-31"]
rf = (d["^IRX"] / 100).shift(1)
cash_r = rf / 252


def stats(r):
    eq = (1 + r.fillna(0)).cumprod()
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    ex = r - cash_r
    return {"CAGR %": 100 * (eq.iloc[-1] ** (1 / yrs) - 1), "Vol %": 100 * r.std() * np.sqrt(252),
            "Sharpe": ex.mean() / ex.std() * np.sqrt(252), "MaxDD %": 100 * (eq / eq.cummax() - 1).min(),
            "End $": 1000 * eq.iloc[-1]}


rows = {}
for idx, L in [("^NDX", 3), ("^GSPC", 3), ("^GSPC", 2)]:
    p = d[idx]
    r = p.pct_change()
    rl = L * r - (L - 1) * (rf + c.SPREAD) / 252 - c.EXPENSE / 252
    on = (p > p.rolling(200).mean()).astype(float).where(p.rolling(200).mean().notna())
    pos = on.shift(2)
    switch = on.diff().abs().shift(1).fillna(0)
    strat = pos * rl + (1 - pos) * cash_r - switch * 2 * 0.0010
    ok = pos.notna()
    rows[f"{idx} buy and hold"] = stats(r[ok])
    rows[f"{idx} {L}x always"] = stats(rl[ok])
    rows[f"{idx} {L}x 200-day"] = stats(strat[ok])
    yr = (1 + strat[ok]).groupby(strat[ok].index.year).prod() - 1
    print(f"{idx} {L}x 200-day yearly %:", (100 * yr).round(1).to_dict())

pd.set_option("display.width", 200)
print(f"\n== 1985-2003 validation, {d.index[0].date()} to {d.index[-1].date()} (price indexes) ==")
print(pd.DataFrame(rows).T.round(2).to_string())
