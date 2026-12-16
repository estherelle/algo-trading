"""Run 32 (trials #53-#54): large-cap profitability and conservative investment, French portfolios (docs/EDGES.md, run 32).
  python edges/run31.py > backtest/results_run32.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "bigcap"))
from run6 import section, factors          # noqa: E402
from run9 import sharpe_diff_p             # noqa: E402
from run24 import yahoo                    # noqa: E402

TITLE = "Average Value Weighted Returns -- Monthly"
TRAIN, TEST, HIST = ("2020-01-01", "2022-12-31"), "2023-01-01", ("1963-07-01", "2019-12-31")
TRIALS = {
    "#53 big high profitability": ("6_Portfolios_ME_OP_2x3.csv", "BIG HiOP", "25_Portfolios_ME_OP_5x5.csv", "BIG HiOP", 0.003),
    "#54 big conservative investment": ("6_Portfolios_ME_INV_2x3.csv", "BIG LoINV", "25_Portfolios_ME_INV_5x5.csv", "BIG LoINV", 0.003),
}


def mstats(r, rf):
    r = r.dropna(); ex = r - rf.reindex(r.index)
    eq = (1 + r).cumprod()
    return {"CAGR %": (eq.iloc[-1] ** (12 / len(r)) - 1) * 100, "Vol %": r.std() * np.sqrt(12) * 100,
            "Sharpe": ex.mean() / ex.std() * np.sqrt(12), "MaxDD %": (eq / eq.cummax() - 1).min() * 100, "Months": len(r)}


def main():
    mkt, rf = factors()
    spy = yahoo("SPY").resample("ME").last().pct_change().dropna()
    end = min(mkt.index[-1], spy.index[-1])
    print(f"French data through {mkt.index[-1].date()}; SPY monthly from {spy.index[0].date()}")
    series = {}
    for name, (f6, c6, f25, c25, cost) in TRIALS.items():
        main_ = section(f6, TITLE)[c6] - cost / 12
        nb = section(f25, TITLE)[c25] - cost / 12
        series[name] = main_
        series[f"   {name.split()[0]} neighbor 5x5 corner"] = nb
        series[f"   {name.split()[0]} before costs"] = main_ + cost / 12
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"history 1963-2019 (gate: vs French market)": HIST, "train 2020-2022": TRAIN,
                          "test 2023 on": (TEST, str(end.date()))}.items():
        bench = mkt if wname.startswith("history") else spy
        bname = "French market" if wname.startswith("history") else "SPY"
        rows = {bname: mstats(bench[a:z], rf)}
        for lab, r in series.items():
            st = mstats(r[a:z], rf)
            b_ = bench[a:z].dropna()
            k = (st["Vol %"] / 100) / (b_.std() * np.sqrt(12))
            st["bench same vol MaxDD %"] = mstats(k * b_ + (1 - k) * rf.reindex(b_.index), rf)["MaxDD %"]
            st["Sharpe - bench"] = st["Sharpe"] - rows[bname]["Sharpe"]
            st["p (Sharpe > bench)"] = sharpe_diff_p((r[a:z] - rf[a:z]).dropna(), (b_ - rf.reindex(b_.index)).dropna())
            rows[lab] = st
            v.setdefault(lab, {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    T, H = "test 2023 on", "history 1963-2019 (gate: vs French market)"
    for n, name in enumerate(TRIALS):
        m = v[name]
        nb = f"   {name.split()[0]} neighbor 5x5 corner"
        checks = [("test Sharpe above SPY", m[T]["Sharpe - bench"] > 0),
                  ("test MaxDD smaller than SPY at same vol", m[T]["MaxDD %"] > m[T]["bench same vol MaxDD %"]),
                  ("train Sharpe not below SPY", m["train 2020-2022"]["Sharpe - bench"] >= 0),
                  ("neighbor same sign", np.sign(v[nb][T]["Sharpe - bench"]) == np.sign(m[T]["Sharpe - bench"])),
                  ("1963-2019 Sharpe not below market", m[H]["Sharpe - bench"] >= 0)]
        print(f"\n{name}: {'PASS' if all(ok for _, ok in checks) else 'KILL'}; test p {m[T]['p (Sharpe > bench)']:.4f} "
              f"(multiple-testing bar {0.05 / (53 + n):.4f})")
        for k, ok in checks:
            print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
