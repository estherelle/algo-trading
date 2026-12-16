"""Run 23 (trial #37): small/mid-cap earnings-surprise drift (docs/EDGES.md, run 23).

  python edges/run23.py > backtest/results_run23.txt            # stage 1: XBRL EPS (upper bound)
  python edges/run23.py --release > backtest/results_run23b.txt # stage 2: EPS read from press releases
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run15 as r15                                                           # noqa: E402
from run12 import r4, sc, b, stats, vol_matched, sharpe_diff_p, sue           # noqa: E402

N_TRIALS = 37
COST, TRAIN, TEST = r15.COST, r15.TRAIN, r15.TEST
SEC = os.path.join(r15.ROOT, "data", "sec")
CACHE = os.path.join(SEC, "eps_quarterly_smallmid.csv")


def quarterly_eps(ciks):
    if os.path.exists(CACHE):
        return pd.read_csv(CACHE, parse_dates=["start", "end", "filed"])
    parts = []
    for ch in pd.read_csv(os.path.join(SEC, "facts.csv"), chunksize=2_000_000,
                          usecols=["cik", "concept", "unit", "start", "end", "val", "filed", "form"]):
        parts.append(ch[(ch.concept == "EarningsPerShareBasic") & (ch.unit == "USD/shares") & ch.cik.isin(ciks)
                        & ch.form.isin(["10-Q", "10-K", "10-Q/A", "10-K/A"])])
    e = pd.concat(parts)
    for c in ("start", "end", "filed"):
        e[c] = pd.to_datetime(e[c], errors="coerce")
    e = e[(e.end - e.start).dt.days.between(75, 100)].dropna(subset=["end", "filed", "val"])
    e = e.sort_values("filed").drop_duplicates(["cik", "end"], keep="first")
    e.to_csv(CACHE, index=False)
    return e


def events(tick):
    s = sue(quarterly_eps(set(tick)))
    f = pd.read_csv(os.path.join(SEC, "filings_smallmid.csv"), parse_dates=["filingDate"])
    k8 = f[(f.form == "8-K") & f["items"].fillna("").astype(str).str.contains("2.02")]
    k8 = {c: np.sort(g.filingDate.unique()) for c, g in k8.groupby("cik")}
    dates, src = [], []
    for r in s.itertuples():
        a = k8.get(r.cik, np.array([], dtype="datetime64[ns]"))
        hit = a[(a > np.datetime64(r.end)) & (a <= np.datetime64(r.end + pd.Timedelta(days=90)))]
        dates.append(pd.Timestamp(hit[0]) if len(hit) else r.filed)
        src.append("8-K 2.02" if len(hit) else "10-Q/10-K filed")
    return s.assign(date=dates, src=src, ticker=s.cik.map(tick)).dropna(subset=["ticker"]).sort_values("date")


def entries(ev, A, R, V, U, hold, q=0.90):
    idx = A.index
    dvol = (R * V).rolling(20, min_periods=15).mean()
    col = {t: i for i, t in enumerate(A.columns)}
    Rv, Dv = R.values, dvol.values
    cand = []
    for r in ev.itertuples():
        k = idx.searchsorted(r.date, side="right") - 1        # decision day (last trading day on or before)
        if k < 0 or r.ticker not in col:
            continue
        d, j = idx[k], col[r.ticker]
        if not r15.in_universe(U, r.ticker, d) or not (Rv[k, j] >= 3 and Dv[k, j] >= 1e6):
            continue
        cand.append((d, r.ticker, r.sue))
    ds = np.array([c[0] for c in cand], dtype="datetime64[ns]")
    ss = np.array([c[2] for c in cand])
    year, out = np.timedelta64(365, "D"), []
    for n, (d, t, x) in enumerate(cand):
        a, z = np.searchsorted(ds[:n], ds[n] - year, "left"), np.searchsorted(ds[:n], ds[n], "left")
        if z - a >= 50 and x > np.quantile(ss[a:z], q):
            out.append((d, t, hold))
    return out


def main():
    A, R, V, tick = r15.prices()
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SHY", "IWM"]})
    idx = etf.index[etf.index >= "2018-01-01"]
    A, R, V = A.reindex(idx), R.reindex(idx), V.reindex(idx)
    U = r15.universe(R, tick)
    ev = events(tick)
    ev = ev[ev.date >= "2018-06-01"]
    stage = "stage 2: EPS read from press releases" if "--release" in sys.argv else "stage 1: XBRL EPS (upper bound)"
    if "--release" in sys.argv:
        rel = pd.read_csv(os.path.join(SEC, "release_eps_smallmid.csv"), parse_dates=["end"]).dropna(subset=["eps"])
        sys.path.insert(0, HERE)
        from run22 import release_sue
        rs = release_sue(quarterly_eps(set(tick)), rel)
        ev = ev.merge(rs, on=["cik", "end"]).assign(sue=lambda d: d.sue_release)
    print(f"{stage}: {len(ev)} surprises from mid-2018 ({ev.src.value_counts().to_dict()})")
    A = r4.apply_delisting(A, R, idx[-1])
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy, iwm_r = etf["SPY"].reindex(idx).pct_change(), etf["IWM"].reindex(idx).pct_change()
    sim_idx = idx[idx >= "2019-01-01"]
    Ps = {"close": A.loc[sim_idx], "raw": R.ffill().loc[sim_idx]}
    res = {}
    for hold in (60, 30, 90):
        ent = [e for e in entries(ev, A, R, V, U, hold) if e[0] >= sim_idx[0]]
        for tag, cost in (("", COST), (" [0.07%/side]", r15.COST_BASE)):
            eq, n = sc.simulate(Ps, etf["SHY"].reindex(sim_idx), sc.pead_orders(ent, slots=20), cost=cost, cash_cost=0.0)
            res[(hold, tag)] = (eq.pct_change(), len(ent), n)
        print(f"hold {hold}: {len(ent)} signals", flush=True)
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"train 2020-2022": TRAIN, "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        rows = {"SPY buy and hold": stats(spy[a:z], cash), "IWM buy and hold": stats(iwm_r[a:z], cash)}
        for (hold, tag), (r, ns, n) in res.items():
            st = stats(r[a:z], cash)
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a:z].dropna(), cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (spy[a:z] - cash[a:z]).dropna())
            rows[f"37 Small/mid surprise drift, hold {hold}{tag}"] = st
            v.setdefault((hold, tag), {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    t, tr = v[(60, "")]["test 2023 on"], v[(60, "")]["train 2020-2022"]
    checks = [(f"test Sharpe above SPY, hold {h}", v[(h, "")]["test 2023 on"]["Sharpe - SPY"] > 0) for h in (30, 60, 90)]
    checks += [("test MaxDD (hold 60) smaller than SPY at same vol", t["MaxDD %"] > t["SPY same vol MaxDD %"]),
               ("train Sharpe (hold 60) not below SPY", tr["Sharpe - SPY"] >= 0)]
    print(f"\n37 Small/mid surprise drift, {stage}: {'PASS' if all(c for _, c in checks) else 'KILL'}; "
          f"test p {t['p (Sharpe > SPY)']:.4f} (multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
