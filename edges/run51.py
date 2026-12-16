"""Run 51 (trial #74): SPY in option-expiration week (docs/EDGES.md, run 51).
  python edges/run51.py > backtest/results_run51.txt
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run12 import b, stats   # noqa: E402
from run44 import judge      # noqa: E402
import run44                 # noqa: E402

run44.N_TRIALS = 74
COST = 0.0007


def held_days(idx, kind):
    """Boolean Series: True on days whose return (previous close to this close) is held."""
    out = pd.Series(False, idx)
    months = sorted(set(zip(idx.year, idx.month)))
    for y, m in months:
        first = pd.Timestamp(y, m, 1)
        fri3 = first + pd.offsets.Week(weekday=4) * 3 if first.weekday() != 4 else first + pd.Timedelta(days=14)
        if first.weekday() != 4:
            fri3 = first + pd.Timedelta(days=(4 - first.weekday()) % 7 + 14)
        mon = fri3 - pd.Timedelta(days=4)
        if kind == "week":
            a, z = mon, fri3
        elif kind == "monthu":
            a, z = mon, fri3 - pd.Timedelta(days=1)
        else:
            a, z = mon, fri3 + pd.Timedelta(days=7)
        out[(idx >= a) & (idx <= z)] = True
    return out


def run(px, cash, kinds):
    r = px.pct_change()
    out = {}
    for name, k in kinds.items():
        pos = held_days(px.index, k).astype(float)
        sw = pos.diff().abs().fillna(0)
        out[name] = pos * r + (1 - pos) * cash - sw * COST
    return out


def main():
    pd.set_option("display.width", 250)
    kinds = {"#74 expiration week": "week", "neighbor Monday-Thursday": "monthu", "neighbor plus following week": "two"}
    px = b._yahoo_chart("SPY")["Close"]
    irx = b._yahoo_chart("^IRX")["Close"].reindex(px.index).ffill()
    cash = (irx / 100 / 252).fillna(0)
    h = held_days(px.index, "week")
    print(f"share of days held (main): {h.mean():.1%}; sample third Fridays: "
          + ", ".join(str(d.date()) for d in px.index[h & ~h.shift(-1, fill_value=False)][-4:]))
    g = b._yahoo_chart("^GSPC")["Close"]
    gi = g.index[(g.index >= "1990-01-01") & (g.index <= "2019-12-31")]
    gc = (b._yahoo_chart("^IRX")["Close"].reindex(gi).ffill() / 100 / 252).fillna(0)
    gr = run(g.reindex(gi), gc, kinds)
    rows = {"^GSPC buy and hold (price only)": stats(g.reindex(gi).pct_change(), gc)}
    rows.update({k: stats(v, gc) for k, v in gr.items()})
    print("== long history ^GSPC price + T-bills 1990-2019 (not gated) ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    # average daily excess return on held vs other days, long history
    gx = g.reindex(gi).pct_change() - gc
    hh = held_days(gi, "week")
    print(f"^GSPC mean daily excess return 1990-2019: expiration week {gx[hh].mean() * 1e4:.2f} bp, other days {gx[~hh].mean() * 1e4:.2f} bp")
    judge("74 option-expiration week", run(px, cash, kinds), "#74 expiration week", px.pct_change(), cash, ("1994-01-01", "2019-12-31"))


if __name__ == "__main__":
    main()
