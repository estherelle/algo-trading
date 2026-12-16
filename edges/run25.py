"""Run 25 (trial #41): earnings announcement premium (docs/EDGES.md, run 25).
  python edges/run25.py > backtest/results_run25.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run12 import r4, sc, b, stats, vol_matched, sharpe_diff_p, COST, ROOT   # noqa: E402
from sec_8k import cik_map                                                   # noqa: E402

N_TRIALS = 41
TRAIN, TEST, HIST = ("2020-01-01", "2022-12-31"), "2023-01-01", ("2013-01-01", "2019-12-31")
WINDOWS = {"#41 T-5 to T+1": 5, "neighbor T-10 to T+1": 10, "neighbor T-2 to T+1": 2}


def releases():
    F = os.path.join(ROOT, "data", "sec")
    f = pd.concat([pd.read_csv(f"{F}/filings_sp500_2010.csv"), pd.read_csv(f"{F}/filings_sp500.csv")])
    f["filingDate"] = pd.to_datetime(f["filingDate"], errors="coerce")
    k = f[(f.form == "8-K") & f["items"].fillna("").astype(str).str.contains("2.02")].dropna(subset=["filingDate"])
    out = []
    for cik, g in k.groupby("cik"):
        last = None
        for d in sorted(g.filingDate.unique()):
            if last is None or (d - last).days > 45:
                out.append((cik, pd.Timestamp(d)))
                last = d
    return pd.DataFrame(out, columns=["cik", "date"])


def main():
    rel = releases()
    rel["expected"] = rel.date + pd.Timedelta(days=364)
    m = cik_map()
    by_cik = {}
    for t, c in m.items():
        by_cik.setdefault(c, []).append(t)
    mem = pd.read_csv(f"{r4.D}/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
    A, R, _ = r4.load_prices()
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SHY"]})
    idx = etf.index[etf.index >= "2012-01-01"]
    A, R = A.reindex(idx), R.reindex(idx)
    A = r4.apply_delisting(A, R, idx[-1])
    P = {"close": A, "raw": R.ffill()}
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy = etf["SPY"].reindex(idx).pct_change()
    exp = rel[(rel.expected >= idx[0]) & (rel.expected <= idx[-1])]
    print(f"{len(rel)} earnings releases 2010 on; {len(exp)} expected announcements in {idx[0].year}-{idx[-1].year}")
    res = {}
    for name, pre in WINDOWS.items():
        ent = []
        for r in exp.itertuples():
            t0 = idx.searchsorted(r.expected)            # expected day (next trading day if closed)
            s = t0 - pre - 1                              # signal day: fill at the next close = T-pre
            if s < 0 or t0 + 1 >= len(idx):
                continue
            d = idx[s]
            ms = r4.members_at(mem, d)
            cands = sorted(t for t in by_cik.get(r.cik, []) if t in ms and t in A.columns)
            if cands and pd.notna(A.at[d, cands[0]]):
                ent.append((d, cands[0], pre + 1))        # held from T-pre close to T+1 close
        eq, n = sc.simulate(P, etf["SHY"].reindex(idx), sc.pead_orders(ent, slots=20), cost=COST, cash_cost=0.0)
        res[name] = (eq.pct_change(), len(ent), n)
        print(f"{name}: {len(ent)} signals, {n} positions", flush=True)
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"history 2013-2019 (not gated)": HIST, "train 2020-2022": TRAIN,
                          "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        rows = {"SPY buy and hold": stats(spy[a:z], cash)}
        for name, (r, ns, n) in res.items():
            st = stats(r[a:z], cash)
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a:z].dropna(), cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (spy[a:z] - cash[a:z]).dropna())
            rows[name] = st
            v.setdefault(name, {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    T, main_ = "test 2023 on", v["#41 T-5 to T+1"]
    checks = [("test Sharpe above SPY", main_[T]["Sharpe - SPY"] > 0),
              ("test MaxDD smaller than SPY at same vol", main_[T]["MaxDD %"] > main_[T]["SPY same vol MaxDD %"]),
              ("train Sharpe not below SPY", main_["train 2020-2022"]["Sharpe - SPY"] >= 0)]
    checks += [(f"{k} same sign", np.sign(v[k][T]["Sharpe - SPY"]) == np.sign(main_[T]["Sharpe - SPY"]))
               for k in WINDOWS if k.startswith("neighbor")]
    print(f"\n41 Earnings announcement premium: {'PASS' if all(ok for _, ok in checks) else 'KILL'}; "
          f"test p {main_[T]['p (Sharpe > SPY)']:.4f} (multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
