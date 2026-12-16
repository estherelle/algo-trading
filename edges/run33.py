"""Run 33 (trial #55): quality (French BIG HiOP) with a 12% volatility-target overlay (docs/EDGES.md, run 33).
  python edges/run33.py > backtest/results_run33.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from french_daily import table                      # noqa: E402
from run9 import stats, vol_matched, sharpe_diff_p  # noqa: E402
from run24 import yahoo                             # noqa: E402

COST_Q, COST_T = 0.003, 0.0007
TRAIN, TEST, HIST = ("2020-01-01", "2022-12-31"), "2023-01-01", ("1963-07-01", "2019-12-31")


def overlay(base, rf, target):
    vol = base.rolling(20).std() * np.sqrt(252)
    w = (target / vol).clip(upper=1).shift(2).fillna(0)          # decided at close t, traded at close t+1, earns day t+2 (as run29)
    r = w * base + (1 - w) * rf - COST_T * w.diff().abs().fillna(0)
    return r, w


def main():
    q = table("6_Portfolios_ME_OP_2x3_daily.csv", "Average Value Weighted Returns -- Monthly")["BIG HiOP"]
    ff = table("F-F_Research_Data_Factors_daily.csv")
    rf, mkt = ff["RF"], ff["Mkt-RF"] + ff["RF"]
    base = (q - COST_Q / 252).dropna()
    idx = base.index
    rf = rf.reindex(idx).fillna(0)
    spy = yahoo("SPY").pct_change().reindex(idx)
    print(f"French daily BIG HiOP {idx[0].date()} to {idx[-1].date()}")
    series = {}
    for tgt, lab in ((0.12, "#55 quality + 12% vol target"), (0.10, "   neighbor 10% target"), (0.15, "   neighbor 15% target")):
        series[lab], w = overlay(base, rf, tgt)
        if tgt == 0.12:
            series["   quality alone (#53, daily)"] = base
            wt = w
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"history 1963-2019 (gate: vs French market)": HIST, "train 2020-2022": TRAIN,
                          "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        bench = mkt.reindex(idx) if wname.startswith("history") else spy
        bname = "French market" if wname.startswith("history") else "SPY"
        rows = {bname: stats(bench[a:z].dropna(), rf)}
        for lab, r in series.items():
            st = stats(r[a:z], rf)
            st["Avg weight %"] = wt[a:z].mean() * 100 if "#55" in lab else np.nan
            b_ = bench[a:z].dropna()
            st["bench same vol MaxDD %"] = stats(vol_matched(b_, rf, st["Vol %"] / 100), rf)["MaxDD %"]
            st["Sharpe - bench"] = st["Sharpe"] - rows[bname]["Sharpe"]
            st["p (Sharpe > bench)"] = sharpe_diff_p((r[a:z] - rf[a:z]).reindex(b_.index).dropna(), (b_ - rf.reindex(b_.index)).dropna())
            rows[lab] = st
            v.setdefault(lab, {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    T, H, m = "test 2023 on", "history 1963-2019 (gate: vs French market)", v["#55 quality + 12% vol target"]
    checks = [("test Sharpe above SPY", m[T]["Sharpe - bench"] > 0),
              ("test MaxDD smaller than SPY at same vol", m[T]["MaxDD %"] > m[T]["bench same vol MaxDD %"]),
              ("train Sharpe not below SPY", m["train 2020-2022"]["Sharpe - bench"] >= 0),
              ("1963-2019 Sharpe not below market", m[H]["Sharpe - bench"] >= 0)]
    checks += [(f"{k.strip()} same sign", np.sign(v[k][T]["Sharpe - bench"]) == np.sign(m[T]["Sharpe - bench"]))
               for k in ("   neighbor 10% target", "   neighbor 15% target")]
    print(f"\n55 Quality + vol target: {'PASS' if all(ok for _, ok in checks) else 'KILL'}; test p {m[T]['p (Sharpe > bench)']:.4f} "
          f"(multiple-testing bar {0.05 / 55:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
