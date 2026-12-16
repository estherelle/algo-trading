"""Runs 61-62 (trials #84-#85): near-miss combinations with the VIX term-structure filter
(docs/EDGES.md, runs 61-62).
  RUN41_SAVE=data/f13/rets_run41.csv python edges/run41.py     # caches #64's daily returns
  python edges/run61.py > backtest/results_run61.txt
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run12 import b        # noqa: E402
from run24 import yahoo    # noqa: E402
from run44 import judge    # noqa: E402
from run59 import switch   # noqa: E402
import run44, run59        # noqa: E402

run44.N_TRIALS = 85
run59.COST = 0.0007 / 2    # switch() charges 2 x COST: here one side into or out of T-bills (0.07%)
TH = {"VIX/VIX3M below 1": 1.0, "neighbor below 0.95": 0.95, "neighbor below 1.05": 1.05}


def main():
    pd.set_option("display.width", 250)
    spy = yahoo("SPY")
    ratio = b._yahoo_chart("^VIX")["Close"] / b._yahoo_chart("^VIX3M")["Close"]
    irx = b._yahoo_chart("^IRX")["Close"]
    bi = pd.read_csv(os.path.join(HERE, "..", "data", "f13", "rets_run41.csv"), index_col=0, parse_dates=True)
    bases = {"84 13F best ideas + VIX filter": bi["#64 best idea, weighted by managers"].dropna(),
             "85 SPHQ + VIX filter": yahoo("SPHQ").pct_change().dropna()}
    for name, base in bases.items():
        print("\n" + "#" * 30 + f" #{name} " + "#" * 30)
        base = base[base.index >= ratio.dropna().index[0] + pd.Timedelta(days=2)]
        idx = base.index
        cash = (irx.reindex(idx).ffill() / 100 / 252).fillna(0)
        rets = {}
        for k, th in TH.items():
            pos = (ratio < th).astype(float).shift(1).reindex(idx).ffill()
            lab = f"#{name.split()[0]} {k}" if not k.startswith("neighbor") else k
            rets[lab] = switch(base, cash, pos)
        rets["(base, unfiltered)"] = base
        main_ = f"#{name.split()[0]} VIX/VIX3M below 1"
        a = idx[0]
        hist = (str(a.date()), "2019-12-31")
        # neighbors gate excludes the unfiltered base (reported only)
        gate = {k: v for k, v in rets.items() if not k.startswith("(")}
        judge(name, gate, main_, spy.pct_change().reindex(idx), cash, hist)
        from run9 import stats
        for w, (x, z) in {"train": ("2020-01-01", "2022-12-31"), "test": ("2023-01-01", str(idx[-1].date()))}.items():
            st = stats(base[x:z], cash)
            print(f"    unfiltered base, {w}: Sharpe {st['Sharpe']:.3f}, MaxDD {st['MaxDD %']:.1f}%")


if __name__ == "__main__":
    main()
