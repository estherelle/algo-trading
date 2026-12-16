"""Run 34 (trial #56): 80% SPY + 20% market-neutral sleeve (RMW + Mom) (docs/EDGES.md, run 34).
  python edges/run34.py > backtest/results_run34.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from french_daily import table                      # noqa: E402
from run9 import stats, vol_matched, sharpe_diff_p  # noqa: E402
from run24 import yahoo                             # noqa: E402

SLEEVE_COST, TRADE = 0.02, 0.0007
TRAIN, TEST, HIST = ("2020-01-01", "2022-12-31"), "2023-01-01", ("1963-07-01", "2019-12-31")


def mix(core, sleeve, w, lever=False):
    """Core (1-w, or 1 with lever) + sleeve w, reset to target at each month end, drifting between."""
    out, idx = pd.Series(np.nan, core.index), core.index
    me = set(pd.Series(idx, index=idx).groupby([idx.year, idx.month]).max())
    a, s = (1.0 if lever else 1 - w), w
    va, vs = a, s
    for d in idx:
        if np.isnan(core[d]) or np.isnan(sleeve[d]):
            continue
        tot0 = va + vs
        va *= 1 + core[d]; vs *= 1 + sleeve[d]
        tot1 = va + vs
        r = tot1 / tot0 - 1
        if d in me:                                   # rebalance to target at the close
            ta, ts = tot1 * a / (a + s), tot1 * s / (a + s)
            r -= TRADE * (abs(ta - va) + abs(ts - vs)) / tot1
            va, vs = ta, ts
        out[d] = r
    return out


def main():
    f5 = table("F-F_Research_Data_5_Factors_2x3_daily.csv")
    mom = table("F-F_Momentum_Factor_daily.csv")["Mom"]
    idx = f5.index
    rf, mkt = f5["RF"], f5["Mkt-RF"] + f5["RF"]
    sleeve = rf + 0.5 * f5["RMW"] + 0.5 * mom.reindex(idx) - SLEEVE_COST / 252
    spy = yahoo("SPY").pct_change().reindex(idx)
    print(f"French daily factors {idx[0].date()} to {idx[-1].date()}")
    v = {}
    pd.set_option("display.width", 250)
    for wname, (a, z) in {"history 1963-2019 (gate: market + sleeve vs market)": HIST, "train 2020-2022": TRAIN,
                          "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        core = (mkt if wname.startswith("history") else spy)[a:z]
        bname = "French market" if wname.startswith("history") else "SPY"
        rows = {bname: stats(core.dropna(), rf), "   sleeve alone": stats(sleeve[a:z].dropna(), rf)}
        for w, lab in ((0.2, "#56 80/20 with sleeve"), (0.1, "   neighbor 10% sleeve"), (0.3, "   neighbor 30% sleeve")):
            r = mix(core, sleeve[a:z], w)
            st = stats(r.dropna(), rf)
            b_ = core.dropna()
            st["bench same vol MaxDD %"] = stats(vol_matched(b_, rf, st["Vol %"] / 100), rf)["MaxDD %"]
            st["Sharpe - bench"] = st["Sharpe"] - rows[bname]["Sharpe"]
            st["p (Sharpe > bench)"] = sharpe_diff_p((r - rf).reindex(b_.index).dropna(), (b_ - rf.reindex(b_.index)).dropna())
            rows[lab] = st
            v.setdefault(lab, {})[wname] = st
        rows["   context: 100% + 20% sleeve (120% gross)"] = stats(mix(core, sleeve[a:z], 0.2, lever=True).dropna(), rf)
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    T, H, m = "test 2023 on", "history 1963-2019 (gate: market + sleeve vs market)", v["#56 80/20 with sleeve"]
    checks = [("test Sharpe above SPY", m[T]["Sharpe - bench"] > 0),
              ("test MaxDD smaller than SPY at same vol", m[T]["MaxDD %"] > m[T]["bench same vol MaxDD %"]),
              ("train Sharpe not below SPY", m["train 2020-2022"]["Sharpe - bench"] >= 0),
              ("1963-2019 Sharpe not below market", m[H]["Sharpe - bench"] >= 0)]
    checks += [(f"{k.strip()} same sign", np.sign(v[k][T]["Sharpe - bench"]) == np.sign(m[T]["Sharpe - bench"]))
               for k in ("   neighbor 10% sleeve", "   neighbor 30% sleeve")]
    print(f"\n56 SPY + market-neutral sleeve: {'PASS (not tradable in a cash account)' if all(ok for _, ok in checks) else 'KILL'}; "
          f"test p {m[T]['p (Sharpe > bench)']:.4f} (multiple-testing bar {0.05 / 56:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
