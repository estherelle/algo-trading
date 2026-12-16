"""Run 27 (trial #43): insider cluster buying in small/mid caps (docs/EDGES.md, run 27).
  python edges/run27.py > backtest/results_run27.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run15 as r15                                                  # noqa: E402
from run12 import r4, sc, b, stats, vol_matched, sharpe_diff_p       # noqa: E402
from run26 import clusters                                          # noqa: E402

N_TRIALS = 43
TRAIN, TEST, HIST = r15.TRAIN, r15.TEST, ("2019-01-01", "2019-12-31")


def main():
    A, R, V, tick = r15.prices()
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SHY", "IWM"]})
    idx = etf.index[etf.index >= "2018-01-01"]
    A, R, V = A.reindex(idx), R.reindex(idx), V.reindex(idx)
    U = r15.universe(R, tick)
    sig, n = clusters()
    dvol = (R * V).rolling(20, min_periods=15).mean()
    col = {t: i for i, t in enumerate(A.columns)}
    base = []
    for r in sig[sig.date >= "2018-07-01"].itertuples():
        t = tick.get(r.cik)
        k = idx.searchsorted(r.date, side="right") - 1
        if t is None or t not in col or k < 0:
            continue
        d, j = idx[k], col[t]
        if r15.in_universe(U, t, d) and R.values[k, j] >= 3 and dvol.values[k, j] >= 1e6:
            base.append((d, t))
    print(f"{len(sig)} cluster signals, all companies; {len(base)} in the small/mid universe from mid-2018; per year "
          f"{pd.Series([d.year for d, _ in base]).value_counts().sort_index().to_dict()}")
    A = r4.apply_delisting(A, R, idx[-1])
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy, iwm_r = etf["SPY"].reindex(idx).pct_change(), etf["IWM"].reindex(idx).pct_change()
    sim_idx = idx[idx >= "2019-01-01"]
    Ps = {"close": A.loc[sim_idx], "raw": R.ffill().loc[sim_idx]}
    res = {}
    for hold in (60, 30, 90):
        ent = [(d, t, hold) for d, t in base if d >= sim_idx[0]]
        for tag, cost in (("", r15.COST), (" [0.07%/side]", r15.COST_BASE)):
            eq, npos = sc.simulate(Ps, etf["SHY"].reindex(sim_idx), sc.pead_orders(ent, slots=20), cost=cost, cash_cost=0.0)
            res[(hold, tag)] = eq.pct_change()
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"2019 (not gated)": HIST, "train 2020-2022": TRAIN, "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        rows = {"SPY buy and hold": stats(spy[a:z], cash), "IWM buy and hold": stats(iwm_r[a:z], cash)}
        for (hold, tag), r in res.items():
            st = stats(r[a:z], cash)
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a:z].dropna(), cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (spy[a:z] - cash[a:z]).dropna())
            rows[f"43 Small/mid insider clusters, hold {hold}{tag}"] = st
            v.setdefault((hold, tag), {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    T, t, tr = "test 2023 on", v[(60, "")]["test 2023 on"], v[(60, "")]["train 2020-2022"]
    checks = [(f"test Sharpe above SPY, hold {h}", v[(h, "")][T]["Sharpe - SPY"] > 0) for h in (30, 60, 90)]
    checks += [("test MaxDD (hold 60) smaller than SPY at same vol", t["MaxDD %"] > t["SPY same vol MaxDD %"]),
               ("train Sharpe (hold 60) not below SPY", tr["Sharpe - SPY"] >= 0)]
    print(f"\n43 Small/mid insider clusters: {'PASS (provisional: survivorship)' if all(ok for _, ok in checks) else 'KILL'}; "
          f"test p {t['p (Sharpe > SPY)']:.4f} (multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
