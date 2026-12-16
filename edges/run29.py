"""Run 29 (trials #45-#48): risk-managed SPY core (docs/EDGES.md, run 29).
  python edges/run29.py > backtest/results_run29.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run9 import stats, vol_matched, sharpe_diff_p   # noqa: E402
from run24 import yahoo                              # noqa: E402

COST = 0.0007
TRAIN, TEST, HIST = ("2020-01-01", "2022-12-31"), "2023-01-01", ("2003-01-01", "2019-12-31")


def month_end_mask(idx):
    s = pd.Series(idx, index=idx)
    me = set(s.groupby([idx.year, idx.month]).max())
    return pd.Series([d in me for d in idx], index=idx)


def run(w_sig, rets, cash, k=1.0):
    """w_sig: target weights decided at close t (DataFrame, columns = assets); traded at close t+1."""
    w = w_sig.shift(1).fillna(0)                     # held from close t+1 to close t+2 -> earns returns of t+2
    held = w.shift(1).fillna(0)
    port = (held * rets[w.columns]).sum(axis=1) + (1 - held.sum(axis=1)) * cash
    turn = w.diff().abs().sum(axis=1).fillna(0).shift(1).fillna(0)
    return port - k * COST * turn, held.sum(axis=1)


def main():
    px = pd.DataFrame({t: yahoo(t) for t in ["SPY", "EFA", "TLT"]}).sort_index()
    idx = px.index[px.index >= "2002-08-01"]
    px = px.reindex(idx).ffill()
    rets = px.pct_change().fillna(0)
    cash = (yahoo("^IRX").reindex(idx).ffill() / 100 / 252).fillna(0)
    spy = px["SPY"]
    me = month_end_mask(idx)

    def trend(n):
        return pd.DataFrame({"SPY": (spy > spy.rolling(n).mean()).astype(float)})

    def trend_m(n):
        m = spy[me]
        sig = (m > m.rolling(n).mean()).astype(float).reindex(idx).ffill().fillna(0)
        return pd.DataFrame({"SPY": sig})

    def voltarget(tgt):
        vol = rets["SPY"].rolling(20).std() * np.sqrt(252)
        return pd.DataFrame({"SPY": (tgt / vol).clip(upper=1).fillna(0)})

    def dualmom(months):
        lb = int(round(months * 21))
        r12 = px.pct_change(lb)
        cash12 = (1 + cash).rolling(lb).apply(np.prod, raw=True) - 1
        w = pd.DataFrame(0.0, idx, px.columns)
        for d in idx[me.values]:
            if pd.isna(r12.loc[d]).any():
                continue
            top = r12.loc[d].idxmax()
            if r12.at[d, top] > cash12.at[d]:
                w.loc[d, top] = 1.0
        w[~me.values] = np.nan
        return w.ffill().fillna(0)

    fam = {
        "#45 200-day trend": [("main", trend(200)), ("150 days", trend(150)), ("250 days", trend(250))],
        "#46 10-month trend": [("main", trend_m(10)), ("8 months", trend_m(8)), ("12 months", trend_m(12))],
        "#47 vol target 12%": [("main", voltarget(0.12)), ("10%", voltarget(0.10)), ("15%", voltarget(0.15))],
        "#48 dual momentum SPY/EFA/TLT": [("main", dualmom(12)), ("6 months", dualmom(6)), ("9 months", dualmom(9))],
    }
    series, inspy = {}, {}
    for name, variants in fam.items():
        for tag, w in variants:
            lab = name if tag == "main" else f"   {name.split()[0]} neighbor {tag}"
            r, h = run(w, rets, cash)
            series[lab], inspy[lab] = r, h
            if tag == "main":
                series[f"   {name.split()[0]} 2x costs"], inspy[f"   {name.split()[0]} 2x costs"] = run(w, rets, cash, 2.0)
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"history 2003-2019 (not gated)": HIST, "train 2020-2022": TRAIN,
                          "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        rows = {"SPY buy and hold": stats(rets["SPY"][a:z], cash)}
        for lab, r in series.items():
            st = stats(r[a:z], cash)
            st["In market %"] = inspy[lab][a:z].mean() * 100
            st["SPY same vol MaxDD %"] = stats(vol_matched(rets["SPY"][a:z], cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (rets["SPY"][a:z] - cash[a:z]).dropna())
            rows[lab] = st
            v.setdefault(lab, {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    T = "test 2023 on"
    for n, (name, variants) in enumerate(fam.items()):
        m = v[name]
        nb = [f"   {name.split()[0]} neighbor {tag}" for tag, _ in variants[1:]]
        checks = [("test Sharpe above SPY", m[T]["Sharpe - SPY"] > 0),
                  ("test MaxDD smaller than SPY at same vol", m[T]["MaxDD %"] > m[T]["SPY same vol MaxDD %"]),
                  ("train Sharpe not below SPY", m["train 2020-2022"]["Sharpe - SPY"] >= 0)]
        checks += [(f"{x.strip()} same sign", np.sign(v[x][T]["Sharpe - SPY"]) == np.sign(m[T]["Sharpe - SPY"])) for x in nb]
        print(f"\n{name}: {'PASS' if all(ok for _, ok in checks) else 'KILL'}; test p {m[T]['p (Sharpe > SPY)']:.4f} "
              f"(multiple-testing bar {0.05 / (45 + n):.4f})")
        for k, ok in checks:
            print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
