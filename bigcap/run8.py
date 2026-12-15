"""Run 8: small-company value (docs/preregistration-run8.md).

  python bigcap/run8.py > backtest/results_run8.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run6 import section, factors, stats, prev_trial_srs, dsr, sharpe_diff_p, COST_SIDE, b  # noqa: E402

N_TRIALS = 21
TURN, COST = 0.5, 0.0040
OOS = pd.Timestamp("1992-07-01")
VW = "Average Value Weighted Returns -- Monthly"


def main():
    mkt, rf = factors()
    bm6, bm25 = section("6_Portfolios_2x3.csv", VW), section("25_Portfolios_5x5.csv", VW)
    mom6, var25 = section("6_Portfolios_ME_Prior_12_2.csv", VW), section("25_Portfolios_ME_VAR_5x5.csv", VW)
    end = min(mkt.index[-1], bm6.index[-1])
    net = lambda r, turn, cost, mult=1: r - 2 * turn * cost * mult / 12

    prev = prev_trial_srs()
    for r, turn, oos in [(mom6["BIG HiPRIOR"], 2.0, "1993-07-01"), (var25["BIG LoVAR"], 1.0, "2006-03-01"),
                         (0.5 * bm6["BIG HiBM"] + 0.5 * mom6["BIG HiPRIOR"], 1.5, "1998-01-01")]:
        x = (net(r, turn, COST_SIDE) - mkt).loc[oos:end].dropna()
        prev.append(x.mean() / x.std())
    assert len(prev) == N_TRIALS - 2  # same count convention as runs 2, 6 and 7

    r = bm6["SMALL HiBM"].loc[:end].dropna()
    start = r.index[0]
    ins, out = slice(start, OOS - pd.Timedelta(days=1)), slice(OOS, end)
    rn, rn2, m = net(r, TURN, COST), net(r, TURN, COST, 2), mkt.reindex(r.index)
    rows = {"candidate": stats(rn[out], rf), "candidate 2x cost": stats(rn2[out], rf), "market": stats(m[out], rf),
            "candidate in-sample": stats(rn[ins], rf), "market in-sample": stats(m[ins], rf),
            "candidate 2018 on": stats(rn["2018-01-01":], rf), "market 2018 on": stats(m["2018-01-01":], rf)}
    for k, col in [("ME1 BM5", "SMALL HiBM"), ("ME2 BM5", "ME2 BM5")]:
        rows[f"neighbor {k}"] = stats(net(bm25[col].loc[:end], TURN, COST)[out], rf)
    print(f"Data end {end.date()}; in-sample {start.date()} to {ins.stop.date()}; out-of-sample from {OOS.date()}")
    print(pd.DataFrame(rows).T.round(2).to_string())
    years = (1 + rn[out]).groupby(rn[out].index.year).prod() - 1
    myears = (1 + m[out]).groupby(m[out].index.year).prod() - 1
    print("Calendar-year returns % (candidate - market):",
          {y: f"{v * 100:.1f} ({(v - myears[y]) * 100:+.1f})" for y, v in years.items()})
    print(f"Break-even cost: {(r[out] - m[out]).mean() * 12 / (2 * TURN) * 1e4:.0f} bp per side")

    ex = (rn[out] - m[out]).dropna()
    srs = prev + [ex.mean() / ex.std()]
    d = dsr(ex, srs, N_TRIALS)
    p = sharpe_diff_p(rn[out] - rf.reindex(rn[out].index), m[out] - rf.reindex(m[out].index))
    o, o2, mk = rows["candidate"], rows["candidate 2x cost"], rows["market"]
    nb = {k: v["Sharpe"] for k, v in rows.items() if k.startswith("neighbor")}
    tests = [
        ("Sharpe >= 0.5 and >= market", o["Sharpe"] >= 0.5 and o["Sharpe"] >= mk["Sharpe"]),
        ("Max drawdown smaller than market", o["MaxDD %"] > mk["MaxDD %"]),
        ("2x-cost Sharpe >= 0.3", o2["Sharpe"] >= 0.3),
        ("In-sample Sharpe > 0 and > market", rows["candidate in-sample"]["Sharpe"] > 0
         and rows["candidate in-sample"]["Sharpe"] > rows["market in-sample"]["Sharpe"]),
        (">= 60% positive years", (years > 0).mean() >= 0.6),
        ("Luck test (deflated Sharpe)", d >= 0.95),
        ("Neighbors keep 70% of Sharpe", all(v >= 0.7 * o["Sharpe"] for v in nb.values())),
    ]
    print(f"\n21 Small-company value [return]: excess return {ex.mean() * 1200:.2f}% a year, "
          f"excess Sharpe {ex.mean() / ex.std() * np.sqrt(12):.2f} a year, DSR {d:.3f}, "
          f"Sharpe-difference p {p:.4f}; neighbors {nb}")
    for t, ok in tests:
        print(f"    {'pass' if ok else 'FAIL'}  {t}")
    failed = [t for t, ok in tests if not ok]
    print("   ", "PASS" if not failed else f"fails {len(failed)} of 7")

    print("\n== Reported, not tested: small-value ETFs vs SPY since each began ==")
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "IJS", "VBR"]}).resample("ME").last()
    rf_m = rf.reindex(etf.index).fillna(rf.iloc[-1])
    for t in ["IJS", "VBR"]:
        x = etf[[t, "SPY"]].dropna().pct_change().dropna()
        print(t, f"from {x.index[0].date()}:", {k: {kk: round(vv, 2) for kk, vv in stats(x[k], rf_m).items()}
                                                 for k in (t, "SPY")})


if __name__ == "__main__":
    main()
