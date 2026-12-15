"""Run 6: big-company momentum and low variance on Ken French's portfolios
(docs/preregistration-run6.md).

  python bigcap/run6.py > backtest/results_run6.txt
"""
import io, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "backtest"))
sys.path.insert(0, HERE)
import backtest as b               # noqa: E402
from candidates import dsr         # noqa: E402
from run5 import sharpe_diff_p     # noqa: E402

F = os.path.join(HERE, "..", "data", "french")
BT = os.path.join(HERE, "..", "backtest")
N_TRIALS = 19
COST_SIDE = 0.0010


def section(fname, title):
    """Monthly table under a section title of a French CSV, as decimal returns."""
    lines = open(os.path.join(F, fname), encoding="latin-1").read().splitlines()
    i = next(k for k, l in enumerate(lines) if l.strip() == title) + 1
    j = i + 1
    while j < len(lines) and lines[j].strip()[:6].isdigit() and len(lines[j].split(",")[0].strip()) == 6:
        j += 1
    df = pd.read_csv(io.StringIO("\n".join(lines[i:j])), index_col=0)
    df.index = pd.to_datetime(df.index.astype(str).str.strip(), format="%Y%m") + pd.offsets.MonthEnd(0)
    df.columns = [c.strip() for c in df.columns]
    df = df.astype(float)
    if (df <= -99).any().any():
        df = df.mask(df <= -99)
    return df / 100


def factors():
    lines = open(os.path.join(F, "F-F_Research_Data_Factors.csv"), encoding="latin-1").read().splitlines()
    i = next(k for k, l in enumerate(lines) if l.startswith(",Mkt-RF"))
    j = i + 1
    while lines[j].strip() and len(lines[j].split(",")[0].strip()) == 6:
        j += 1
    df = pd.read_csv(io.StringIO("\n".join(lines[i:j])), index_col=0)
    df.index = pd.to_datetime(df.index.astype(str).str.strip(), format="%Y%m") + pd.offsets.MonthEnd(0)
    df = df.astype(float) / 100
    return df["Mkt-RF"] + df["RF"], df["RF"]


def stats(r, rf):
    x = r.dropna()
    ex = x - rf.reindex(x.index)
    eq = (1 + x).cumprod()
    yrs = len(x) / 12
    return {"CAGR %": (eq.iloc[-1] ** (1 / yrs) - 1) * 100,
            "Vol %": x.std() * np.sqrt(12) * 100,
            "Sharpe": ex.mean() / ex.std() * np.sqrt(12),
            "MaxDD %": (eq / eq.cummax().clip(lower=1) - 1).min() * 100,
            "Months": len(x)}


def prev_trial_srs():
    """Earlier trials' daily excess-over-SPY Sharpe ratios (2018 on), scaled to monthly."""
    out = []
    for f in ("equity_curves.csv", "equity_curves_run2.csv"):
        e = pd.read_csv(os.path.join(BT, f), index_col=0, parse_dates=True)
        e = e.loc["2018-01-01":]
        spy = e["SPY buy and hold"].pct_change() if "SPY buy and hold" in e else None
        if spy is None:
            raise SystemExit(f"{f}: no SPY column")
        for c in e:
            if c == "SPY buy and hold":
                continue
            x = (e[c].pct_change() - spy).dropna()
            out.append(x.mean() / x.std() * np.sqrt(21))
    return out


def main():
    mkt, rf = factors()
    six = section("6_Portfolios_ME_Prior_12_2.csv", "Average Value Weighted Returns -- Monthly")
    mom25 = section("25_Portfolios_ME_Prior_12_2.csv", "Average Value Weighted Returns -- Monthly")
    var25 = section("25_Portfolios_ME_VAR_5x5.csv", "Average Value Weighted Returns -- Monthly")
    specs = {
        "18 Big-company momentum": (six["BIG HiPRIOR"], 2.0, "1993-07-01", "return",
                                   {"ME5 PRIOR5": mom25["BIG HiPRIOR"], "ME4 PRIOR5": mom25["ME4 PRIOR5"]}),
        "19 Big-company low variance": (var25["BIG LoVAR"], 1.0, "2006-03-01", "risk",
                                       {"ME5 VAR2": var25["ME5 VAR2"], "ME4 VAR1": var25["ME4 VAR1"]}),
    }
    end = min(mkt.index[-1], six.index[-1], var25.index[-1])
    print(f"Data end: {end.date()}")
    prev = prev_trial_srs()
    assert len(prev) == 16, len(prev)
    net = lambda r, turn, mult: r - 2 * turn * COST_SIDE * mult / 12
    res, ex_all = {}, {}
    for n, (r, turn, oos, claim, nbs) in specs.items():
        r = r.loc[:end].dropna()
        start = r.index[0]
        ins = slice(start, pd.Timestamp(oos) - pd.Timedelta(days=1))
        out = slice(pd.Timestamp(oos), end)
        rn, rn2 = net(r, turn, 1), net(r, turn, 2)
        m = mkt.reindex(r.index)
        rows = {"candidate": stats(rn[out], rf), "candidate 2x cost": stats(rn2[out], rf),
                "market": stats(m[out], rf), "candidate in-sample": stats(rn[ins], rf),
                "market in-sample": stats(m[ins], rf),
                "candidate 2018 on": stats(rn["2018-01-01":], rf), "market 2018 on": stats(m["2018-01-01":], rf)}
        for k, v in nbs.items():
            rows[f"neighbor {k}"] = stats(net(v.loc[:end].dropna(), turn, 1)[out], rf)
        print(f"\n== {n} [{claim}] in-sample {start.date()} to {ins.stop.date()}, "
              f"out-of-sample {out.start.date()} to {end.date()} ==")
        print(pd.DataFrame(rows).T.round(2).to_string())
        years = (1 + rn[out]).groupby(rn[out].index.year).prod() - 1
        myears = (1 + m[out]).groupby(m[out].index.year).prod() - 1
        print("Calendar-year returns % (candidate - market):",
              {y: f"{v * 100:.1f} ({(v - myears[y]) * 100:+.1f})" for y, v in years.items()})
        gross_ex = (r[out] - m[out]).mean() * 12
        print(f"Break-even cost: excess return over the market is zero at "
              f"{gross_ex / (2 * turn) * 1e4:.0f} bp per side (assumed turnover {turn:.0%} a year)")
        res[n] = (rows, years, claim, rn[out], m[out], nbs)
        ex_all[n] = (rn[out] - m[out]).dropna()

    srs = prev + [x.mean() / x.std() for x in ex_all.values()]
    assert len(srs) == N_TRIALS - 1
    print()
    for n, (rows, years, claim, rn, m, nbs) in res.items():
        o, o2, mk = rows["candidate"], rows["candidate 2x cost"], rows["market"]
        d = dsr(ex_all[n], srs, N_TRIALS)
        p = sharpe_diff_p(rn - rf.reindex(rn.index), m - rf.reindex(m.index))
        luck = d >= 0.95 if claim == "return" else p < 0.05 / N_TRIALS
        nb = {k: v["Sharpe"] for k, v in rows.items() if k.startswith("neighbor")}
        tests = [
            ("Sharpe >= 0.5 and >= market", o["Sharpe"] >= 0.5 and o["Sharpe"] >= mk["Sharpe"]),
            ("Max drawdown smaller than market", o["MaxDD %"] > mk["MaxDD %"]),
            ("2x-cost Sharpe >= 0.3", o2["Sharpe"] >= 0.3),
            ("In-sample Sharpe > 0 and > market", rows["candidate in-sample"]["Sharpe"] > 0
             and rows["candidate in-sample"]["Sharpe"] > rows["market in-sample"]["Sharpe"]),
            (">= 60% positive years", (years > 0).mean() >= 0.6),
            ("Luck test (" + ("deflated Sharpe" if claim == "return" else "Sharpe-difference p") + ")", luck),
            ("Neighbors keep 70% of Sharpe", all(v >= 0.7 * o["Sharpe"] for v in nb.values())),
        ]
        failed = [t for t, ok in tests if not ok]
        print(f"{n} [{claim}]: Sharpe {o['Sharpe']:.2f} vs market {mk['Sharpe']:.2f}; DSR {d:.3f}; "
              f"Sharpe-difference p {p:.5f} (bar {0.05 / N_TRIALS:.5f}); neighbors {nb}")
        for t, ok in tests:
            print(f"    {'pass' if ok else 'FAIL'}  {t}")
        print("   ", "PASS" if not failed else f"fails {len(failed)} of 7")

    print("\n== Reported, not tested: live ETFs vs SPY since each began (Yahoo, total return) ==")
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SPMO", "MTUM", "SPLV", "USMV"]})
    me = etf.resample("ME").last()
    rf_m = rf.reindex(me.index).fillna(rf.iloc[-1])
    for t in ["SPMO", "MTUM", "SPLV", "USMV"]:
        x = me[[t, "SPY"]].dropna().pct_change().dropna()
        print(t, f"from {x.index[0].date()}:", {k: {kk: round(vv, 2) for kk, vv in stats(x[k], rf_m).items()}
                                                 for k in (t, "SPY")})


if __name__ == "__main__":
    main()
