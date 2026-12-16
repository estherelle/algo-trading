"""Runs 54-55 (trials #77-#78): VIX term-structure timing; aggregate insider buying timing
(docs/EDGES.md, runs 54-55).
  python edges/insider_agg_fetch.py && python edges/run54.py > backtest/results_run54.txt
"""
import os, sys, glob
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run12 import b        # noqa: E402
from run44 import judge    # noqa: E402
from insider_fetch import D as INS   # noqa: E402
import run44               # noqa: E402

run44.N_TRIALS = 78
COST = 0.0007


def timed(spy_r, cash, pos):
    """pos[t] = 1 to hold SPY on day t (decided at t-1's close)."""
    pos = pos.reindex(spy_r.index).fillna(0)
    sw = pos.diff().abs().fillna(0)
    return pos * spy_r + (1 - pos) * cash - sw * COST


def vix_term(spy_r, cash):
    print("#" * 30 + " run 54: VIX term structure (#77) " + "#" * 30)
    v = b._yahoo_chart("^VIX")["Close"]
    v3 = b._yahoo_chart("^VIX3M")["Close"]
    ratio = (v / v3).dropna()
    print(f"VIX/VIX3M from {ratio.index[0].date()}; share of days above 1: {(ratio > 1).mean():.1%}")
    start = ratio.index[0] + pd.Timedelta(days=1)
    rets = {}
    for k, th in {"#77 VIX/VIX3M below 1": 1.0, "neighbor below 0.95": 0.95, "neighbor below 1.05": 1.05}.items():
        pos = (ratio < th).astype(float).shift(1)
        rets[k] = timed(spy_r, cash, pos)[start:]
    judge("77 VIX term structure", rets, "#77 VIX/VIX3M below 1", spy_r[start:], cash, ("2007-01-01", "2019-12-31"))


def insider(spy_r, cash):
    print("\n" + "#" * 30 + " run 55: aggregate insider buying (#78) " + "#" * 30)
    fs = sorted(glob.glob(f"{INS}/agg_*.csv"))
    df = pd.concat(pd.read_csv(f) for f in fs)
    df["filed"] = pd.to_datetime(df.filed, format="%d-%b-%Y", errors="coerce")
    df = df.dropna(subset=["filed"])
    print(f"Form 4 issuer-days: {len(df)}, {df.filed.min().date()} to {df.filed.max().date()}; "
          f"buy filings {df.buy.sum()}, sell filings {df.sell.sum()}")
    idx = spy_r.index
    me = pd.DatetimeIndex([d for d in pd.Series(idx, index=idx).groupby([idx.year, idx.month]).max().values
                           if d >= pd.Timestamp("2012-06-01") and d < idx[-1]])
    rets = {}
    for k, months in {"#78 6-month window": 6, "neighbor 3-month window": 3, "neighbor 12-month window": 12}.items():
        npr = {}
        for d in me:
            w = df[(df.filed <= d) & (df.filed > d - pd.DateOffset(months=months))]
            g = w.groupby("cik")[["buy", "sell"]].sum()
            g = g[(g.buy + g.sell) > 0]
            npr[d] = ((g.buy - g.sell) / (g.buy + g.sell)).mean() if len(g) else np.nan
        npr = pd.Series(npr).dropna()
        med = npr.expanding().median().shift(1)
        nobs = npr.expanding().count().shift(1)
        sig = (npr > med) & (nobs >= 36)
        sig = sig[nobs >= 36]
        pos = pd.Series(np.nan, idx)
        for d, s in sig.items():
            pos.loc[pos.index > d] = float(s)
        rets[k] = timed(spy_r, cash, pos.ffill())[sig.index[0] + pd.Timedelta(days=1):]
        if k.startswith("#78"):
            print(f"first signal {sig.index[0].date()}; months in SPY {sig.mean():.0%}; NPR range {npr.min():.2f} to {npr.max():.2f}")
    a = rets["#78 6-month window"].index[0]
    judge("78 aggregate insider buying", rets, "#78 6-month window", spy_r[a:], cash, ("2016-01-01", "2019-12-31"))


def main():
    pd.set_option("display.width", 250)
    px = b._yahoo_chart("SPY")["Close"]
    irx = b._yahoo_chart("^IRX")["Close"].reindex(px.index).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy_r = px.pct_change()
    vix_term(spy_r, cash)
    insider(spy_r, cash)


if __name__ == "__main__":
    main()
