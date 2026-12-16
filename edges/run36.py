"""Run 36 (trials #58-#59): SPY macro risk filters from FRED (docs/EDGES.md, run 36).
  python edges/run36.py > backtest/results_run36.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run9 import stats, vol_matched, sharpe_diff_p   # noqa: E402
from run24 import yahoo                              # noqa: E402

COST = 0.0007
TRAIN, TEST, HIST = ("2020-01-01", "2022-12-31"), "2023-01-01", ("1994-01-01", "2019-12-31")
FRED = os.path.join(HERE, "..", "data", "fred")


def fred(s, idx):
    d = pd.read_csv(f"{FRED}/{s}.csv", parse_dates=["observation_date"], index_col=0)[s]
    d = pd.to_numeric(d, errors="coerce").dropna()
    return d.reindex(idx.union(d.index)).ffill().reindex(idx)


def strat(on, spy_r, cash):
    """on: True = hold SPY, decided from data through yesterday (already lagged by caller); held today."""
    w = on.astype(float)
    turn = w.diff().abs().fillna(0)
    return w * spy_r + (1 - w) * cash - COST * turn, w


def main():
    spy_px = yahoo("SPY")
    idx = spy_px.index
    spy = spy_px.pct_change().fillna(0)
    cash = (yahoo("^IRX").reindex(idx).ffill() / 100 / 252).fillna(0)
    baa, c3m, c2y = fred("BAA10Y", idx), fred("T10Y3M", idx), fred("T10Y2Y", idx)
    lag = lambda s: s.shift(1)                       # value of the previous day (published with a lag)
    fam = {
        "#58 credit spread <= 252-day average": [
            ("main", lag(baa <= baa.rolling(252).mean())),
            ("126-day average", lag(baa <= baa.rolling(126).mean())),
            ("504-day average", lag(baa <= baa.rolling(504).mean()))],
        "#59 10y-3m curve > 0": [
            ("main", lag(c3m > 0)),
            ("10y-2y > 0", lag(c2y > 0)),
            ("10y-3m 20-day average > 0", lag(c3m.rolling(20).mean() > 0))],
    }
    series = {}
    for name, variants in fam.items():
        for tag, on in variants:
            lab = name if tag == "main" else f"   {name.split()[0]} neighbor {tag}"
            series[lab] = strat(on.fillna(False).astype(bool), spy, cash)
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"history 1994-2019 (not gated)": HIST, "train 2020-2022": TRAIN,
                          "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        rows = {"SPY buy and hold": stats(spy[a:z], cash)}
        for lab, (r, w) in series.items():
            st = stats(r[a:z], cash)
            st["In SPY %"] = w[a:z].mean() * 100
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a:z], cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (spy[a:z] - cash[a:z]).dropna())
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
              f"(multiple-testing bar {0.05 / (58 + n):.4f})")
        for k, ok in checks:
            print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
