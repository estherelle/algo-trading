"""Runs 59-60 (trials #82-#83): trend with an inverse ETF; short volatility with a term-structure
filter (docs/EDGES.md, runs 59-60).
  python edges/run59.py > backtest/results_run59.txt
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run12 import b        # noqa: E402
from run24 import yahoo    # noqa: E402
from run44 import judge    # noqa: E402
import run44               # noqa: E402

run44.N_TRIALS = 83
COST = 0.0007


def switch(ra, rb, pos):
    """pos 1 -> asset a, 0 -> asset b (same-day returns; pos decided at the previous close)."""
    pos = pos.reindex(ra.index).ffill()
    sw = pos.diff().abs().fillna(0)
    return (pos * ra + (1 - pos) * rb - sw * 2 * COST).dropna()     # a switch sells one and buys the other


def tsmom():
    print("#" * 30 + " run 59: TSMOM SPY / SH (#82) " + "#" * 30)
    P = pd.DataFrame({t: yahoo(t) for t in ["SPY", "SH"]}).dropna()
    idx = P.index
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    R = P.pct_change()
    spy_all = yahoo("SPY")
    cash_all = (b._yahoo_chart("^IRX")["Close"].reindex(spy_all.index).ffill() / 100 / 252).fillna(0)
    me = pd.DatetimeIndex([d for d in pd.Series(spy_all.index, index=spy_all.index).groupby([spy_all.index.year, spy_all.index.month]).max().values])
    rets = {}
    for k, L in {"#82 12-month lookback": 12, "neighbor 6-month lookback": 6, "neighbor 9-month lookback": 9}.items():
        sig = {}
        for i, d in enumerate(me):
            if i < L:
                continue
            a = me[i - L]
            ex = spy_all[d] / spy_all[a] - 1 - ((1 + cash_all[a:d].iloc[1:]).prod() - 1)
            sig[d] = 1.0 if ex > 0 else 0.0
        pos = pd.Series(np.nan, idx)
        for d, s in sig.items():
            j = idx.searchsorted(d, side="right")
            if j < len(idx):
                pos.iloc[j] = s
        rets[k] = switch(R["SPY"], R["SH"], pos.ffill())
        if k.startswith("#82"):
            p = pos.ffill().dropna()
            print(f"from {p.index[0].date()}; share of days in SH {(p == 0).mean():.0%}; SH since 2020 {(p['2020':] == 0).mean():.0%}")
    a = rets["#82 12-month lookback"].index[0]
    judge("82 TSMOM with inverse ETF", rets, "#82 12-month lookback", R["SPY"][a:], cash, ("2007-01-01", "2019-12-31"))


def short_vol():
    print("\n" + "#" * 30 + " run 60: SVXY with VIX/VIX3M filter (#83) " + "#" * 30)
    sv = yahoo("SVXY")
    spy = yahoo("SPY")
    idx = sv.index
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    ratio = (b._yahoo_chart("^VIX")["Close"] / b._yahoo_chart("^VIX3M")["Close"]).reindex(idx)
    r = sv.pct_change()
    print(f"SVXY from {idx[0].date()}; worst day {r.min():.1%} on {r.idxmin().date()}")
    rets = {}
    for k, th in {"#83 VIX/VIX3M below 1": 1.0, "neighbor below 0.95": 0.95, "neighbor below 0.90": 0.90}.items():
        pos = (ratio < th).astype(float).shift(1)
        rets[k] = switch(r, cash, pos)
    a = rets["#83 VIX/VIX3M below 1"].index[0]
    judge("83 short volatility (SVXY)", rets, "#83 VIX/VIX3M below 1", spy.pct_change().reindex(idx)[a:], cash, ("2012-01-01", "2019-12-31"))


def main():
    pd.set_option("display.width", 250)
    tsmom()
    short_vol()


if __name__ == "__main__":
    main()
