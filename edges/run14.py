"""Run 14: drift after the earnings-day price reaction (docs/EDGES.md, run 14).

  python edges/run14.py > backtest/results_run14.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run12 as r12                                                     # noqa: E402
from run12 import r4, sc, b, stats, vol_matched, sharpe_diff_p, COST    # noqa: E402
from sec_8k import cik_map                                              # noqa: E402

N_TRIALS = 30


def release_events():
    f = pd.read_csv(os.path.join(r12.ROOT, "data", "sec", "filings_sp500.csv"), parse_dates=["filingDate"])
    k8 = f[(f.form == "8-K") & f["items"].fillna("").str.contains("2.02") & (f.filingDate >= "2018-06-01")]
    k8 = k8.drop_duplicates(["cik", "filingDate"])
    m = cik_map()
    by_cik = {}
    for t, c in m.items():
        by_cik.setdefault(c, []).append(t)
    mem = pd.read_csv(f"{r4.D}/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
    rows = []
    for r in k8.itertuples():
        ms = r4.members_at(mem, r.filingDate)
        c = sorted(t for t in by_cik.get(r.cik, []) if t in ms)
        if c:
            rows.append((r.filingDate, c[0]))
    return pd.DataFrame(rows, columns=["date", "ticker"]).sort_values("date")


def entries(ev, A, spy, hold):
    idx = A.index
    out, hist = [], []
    for r in ev.itertuples():
        i = idx.searchsorted(r.date)            # first trading day on or after the filing date
        lo, hi = i - 1, i + 1 if (i < len(idx) and idx[i] == r.date) else i
        if lo < 0 or hi >= len(idx) or r.ticker not in A.columns:
            continue
        p0, p1 = A.iat[lo, A.columns.get_loc(r.ticker)], A.iat[hi, A.columns.get_loc(r.ticker)]
        if not (np.isfinite(p0) and np.isfinite(p1)):
            continue
        react = p1 / p0 - spy.iloc[hi] / spy.iloc[lo]
        d = idx[hi]
        window = [s for k, s in hist if d - pd.Timedelta(days=365) <= k < d]
        if len(window) >= 50 and react > np.quantile(window, 0.9):
            out.append((d, r.ticker, hold))
        hist.append((d, react))
    return out


def main():
    ev = release_events()
    print(f"{len(ev)} earnings releases of S&P 500 members from mid-2018; per year "
          f"{ev.groupby(ev.date.dt.year).size().to_dict()}")
    A, R, _ = r4.load_prices()
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SHY"]})
    idx = etf.index[etf.index >= "2018-06-01"]
    A, R = A.reindex(idx), R.reindex(idx)
    A = r4.apply_delisting(A, R, idx[-1])
    P = {"close": A, "raw": R.ffill()}
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy_px = etf["SPY"].reindex(idx)
    spy = spy_px.pct_change()
    res = {}
    for hold in (60, 30, 90):
        ent = [e for e in entries(ev, A, spy_px, hold) if e[0] >= pd.Timestamp("2019-01-01")]
        sim_idx = idx[idx >= "2019-01-01"]
        Ps = {"close": A.loc[sim_idx], "raw": P["raw"].loc[sim_idx]}
        eq, n = sc.simulate(Ps, etf["SHY"].reindex(sim_idx), sc.pead_orders(ent, slots=20), cost=COST, cash_cost=0.0)
        res[hold] = (eq.pct_change(), len(ent), n)
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"train 2020-2022": r12.TRAIN, "test 2023 on": (r12.TEST, str(idx[-1].date()))}.items():
        rows = {"SPY buy and hold": stats(spy[a:z], cash)}
        for hold, (r, ns, n) in res.items():
            st = stats(r[a:z], cash)
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a:z].dropna(), cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (spy[a:z] - cash[a:z]).dropna())
            rows[f"30 Reaction drift, hold {hold}" + ("" if hold == 60 else " (neighbor)")] = st
            v.setdefault(hold, {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    print("\nSignals / positions entered (2019 on):", {h: (ns, n) for h, (_, ns, n) in res.items()})
    t, tr = v[60]["test 2023 on"], v[60]["train 2020-2022"]
    checks = [("test Sharpe above SPY", t["Sharpe - SPY"] > 0),
              ("test MaxDD smaller than SPY at same vol", t["MaxDD %"] > t["SPY same vol MaxDD %"]),
              ("train Sharpe not below SPY", tr["Sharpe - SPY"] >= 0),
              ("neighbors same sign in test", all(np.sign(v[h]["test 2023 on"]["Sharpe - SPY"]) == np.sign(t["Sharpe - SPY"])
                                                   for h in (30, 90)))]
    print(f"\n30 Reaction drift (hold 60): {'PASS (owner rule)' if all(c for _, c in checks) else 'KILL'}; "
          f"test p {t['p (Sharpe > SPY)']:.4f} (multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
