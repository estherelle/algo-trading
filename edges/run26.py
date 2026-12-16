"""Run 26 (trial #42): insider cluster buying in S&P 500 stocks (docs/EDGES.md, run 26).
  python edges/insider_fetch.py
  python edges/run26.py > backtest/results_run26.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run12 import r4, sc, b, stats, vol_matched, sharpe_diff_p, COST, ROOT   # noqa: E402
from sec_8k import cik_map                                                   # noqa: E402

N_TRIALS = 42
TRAIN, TEST, HIST = ("2020-01-01", "2022-12-31"), "2023-01-01", ("2013-01-01", "2019-12-31")


def clusters():
    p = pd.read_csv(os.path.join(ROOT, "data", "insider", "purchases.csv"), dtype=str)
    p["filing_date"] = pd.to_datetime(p.filing_date, format="%d-%b-%Y", errors="coerce")
    p["value"] = pd.to_numeric(p.value, errors="coerce")
    rel = p.rptowner_relationship.fillna("").str.lower()
    p = p[(rel.str.contains("director") | rel.str.contains("officer")) & (p.value >= 10_000)].dropna(subset=["filing_date"])
    p["cik"] = pd.to_numeric(p.issuercik, errors="coerce")
    p = p.drop_duplicates(["cik", "rptownercik", "accession_number"]).sort_values("filing_date")
    sig = []
    for cik, g in p.groupby("cik"):
        last = None
        rows = list(zip(g.filing_date, g.rptownercik))
        for i, (d, o) in enumerate(rows):
            owners = {oo for dd, oo in rows[:i + 1] if d - pd.Timedelta(days=30) <= dd <= d}
            if len(owners) >= 2 and o in owners and (last is None or (d - last).days > 90):
                sig.append((int(cik), d, len(owners)))
                last = d
    return pd.DataFrame(sig, columns=["cik", "date", "insiders"]), len(p)


def main():
    sig, n_buys = clusters()
    m = cik_map()
    by_cik = {}
    for t, c in m.items():
        by_cik.setdefault(c, []).append(t)
    mem = pd.read_csv(f"{r4.D}/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
    A, R, _ = r4.load_prices()
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SHY"]})
    idx = etf.index[etf.index >= "2012-06-01"]
    A, R = A.reindex(idx), R.reindex(idx)
    A = r4.apply_delisting(A, R, idx[-1])
    P = {"close": A, "raw": R.ffill()}
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy = etf["SPY"].reindex(idx).pct_change()
    base = []
    for r in sig.itertuples():
        d = sc._decision_day(P, r.date)
        if d is None:
            continue
        ms = r4.members_at(mem, d)
        c = sorted(t for t in by_cik.get(r.cik, []) if t in ms and t in A.columns)
        if c and pd.notna(A.at[d, c[0]]):
            base.append((d, c[0]))
    print(f"{n_buys} qualifying insider purchases (director/officer, >= $10k), all companies; "
          f"{len(sig)} cluster signals; {len(base)} in S&P 500 members with prices; per year "
          f"{pd.Series([d.year for d, _ in base]).value_counts().sort_index().to_dict()}")
    res = {}
    for hold in (60, 30, 90):
        ent = [(d, t, hold) for d, t in base]
        eq, n = sc.simulate(P, etf["SHY"].reindex(idx), sc.pead_orders(ent, slots=20), cost=COST, cash_cost=0.0)
        res[hold] = (eq.pct_change(), n)
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"history 2013-2019 (not gated)": HIST, "train 2020-2022": TRAIN,
                          "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        rows = {"SPY buy and hold": stats(spy[a:z], cash)}
        for hold, (r, n) in res.items():
            st = stats(r[a:z], cash)
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a:z].dropna(), cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (spy[a:z] - cash[a:z]).dropna())
            rows[f"42 Insider clusters, hold {hold}"] = st
            v.setdefault(hold, {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    T, t, tr = "test 2023 on", v[60]["test 2023 on"], v[60]["train 2020-2022"]
    checks = [(f"test Sharpe above SPY, hold {h}", v[h][T]["Sharpe - SPY"] > 0) for h in (30, 60, 90)]
    checks += [("test MaxDD (hold 60) smaller than SPY at same vol", t["MaxDD %"] > t["SPY same vol MaxDD %"]),
               ("train Sharpe (hold 60) not below SPY", tr["Sharpe - SPY"] >= 0)]
    print(f"\n42 Insider cluster buying: {'PASS' if all(ok for _, ok in checks) else 'KILL'}; test p {t['p (Sharpe > SPY)']:.4f} "
          f"(multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
