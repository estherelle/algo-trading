"""Run 15 (trial #31): small/mid-cap earnings-reaction drift (docs/EDGES.md, run 15).

  python edges/run15.py --universe   # universe and event counts only, no returns
  python edges/run15.py > backtest/results_run15.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
from run12 import r4, sc, b, stats, vol_matched, sharpe_diff_p   # noqa: E402

N_TRIALS = 31
COST, COST_BASE = 0.0025, 0.0007
TRAIN, TEST = ("2020-01-01", "2022-12-31"), "2023-01-01"
SM = os.path.join(ROOT, "data", "smallmid")


def prices():
    L = pd.read_csv(f"{SM}/listed.csv")
    adj, raw, vol, tick = {}, {}, {}, {}
    for r in L.itertuples():
        p = f"{SM}/yahoo/{r.ticker.replace('.', '-')}.csv"
        if os.path.exists(p):
            df = pd.read_csv(p, index_col=0, parse_dates=True)
            if len(df) > 20:
                adj[r.ticker], raw[r.ticker], vol[r.ticker] = df["adj"], df["raw"], df["volume"]
                tick[r.cik] = r.ticker
    A = pd.DataFrame(adj).sort_index()
    return A, pd.DataFrame(raw).reindex_like(A), pd.DataFrame(vol).reindex_like(A), tick


def universe(R, tick):
    """{year: set of tickers} for July 1 of year to June 30 next year: ranks 1,001-3,000."""
    sh = pd.read_csv(os.path.join(ROOT, "data", "sec", "shares.csv"), parse_dates=["filed"]).dropna(subset=["val"])
    sh = sh[sh.cik.isin(tick)].sort_values("filed")
    out = {}
    for y in range(2018, 2027):
        days = R.index[(R.index.year == y) & (R.index.month == 5)]
        if not len(days):
            continue
        d = days[-1]
        s = sh[(sh.filed <= d) & (sh.filed > d - pd.Timedelta(days=400))].groupby("cik").val.last()
        px = R.loc[:d].iloc[-5:].ffill().iloc[-1]
        cap = pd.Series({tick[c]: v * px.get(tick[c], np.nan) for c, v in s.items()}).dropna()
        cap = cap[cap > 0].sort_values(ascending=False)
        out[y] = set(cap.index[1000:3000])
        print(f"rank day {d.date()}: {len(cap)} companies with market value; universe {len(out[y])}; "
              f"cap range ${cap.iloc[2999 if len(cap) > 2999 else -1] / 1e6:,.0f}M-${cap.iloc[1000] / 1e6:,.0f}M")
    return out


def in_universe(U, ticker, d):
    y = d.year if d.month >= 7 else d.year - 1
    return ticker in U.get(y, set())


def events(tick):
    f = pd.read_csv(os.path.join(ROOT, "data", "sec", "filings_smallmid.csv"), parse_dates=["filingDate"])
    k8 = f[(f.form == "8-K") & f["items"].fillna("").str.contains("2.02") & (f.filingDate >= "2018-06-01")]
    k8 = k8[k8.cik.isin(tick)].drop_duplicates(["cik", "filingDate"])
    return pd.DataFrame({"date": k8.filingDate.values, "ticker": k8.cik.map(tick).values}).sort_values("date")


def entries(ev, A, R, V, iwm, U, hold):
    idx = A.index
    dvol = (R * V).rolling(20, min_periods=15).mean()
    col = {t: i for i, t in enumerate(A.columns)}
    Av, Rv, Dv, Iv = A.values, R.values, dvol.values, iwm.values
    cand = []  # (day, ticker, reaction) in date order
    for r in ev.itertuples():
        i = idx.searchsorted(r.date)
        lo, hi = i - 1, i + 1 if (i < len(idx) and idx[i] == r.date) else i
        if lo < 0 or hi >= len(idx) or r.ticker not in col:
            continue
        d, j = idx[hi], col[r.ticker]
        if not in_universe(U, r.ticker, d):
            continue
        p0, p1 = Av[lo, j], Av[hi, j]
        if not (np.isfinite(p0) and np.isfinite(p1)) or not (Rv[hi, j] >= 3 and Dv[hi, j] >= 1e6):
            continue
        cand.append((d, r.ticker, p1 / p0 - Iv[hi] / Iv[lo]))
    # same rule as before (window = earlier reactions with d - 365 days <= day < d), via sorted lookup
    ds = np.array([c[0] for c in cand], dtype="datetime64[ns]")
    rs = np.array([c[2] for c in cand])
    assert (np.diff(ds.astype("int64")) >= 0).all()
    year = np.timedelta64(365, "D")
    out = []
    for n, (d, t, react) in enumerate(cand):
        dn = ds[n]
        a, z = np.searchsorted(ds[:n], dn - year, "left"), np.searchsorted(ds[:n], dn, "left")
        if z - a >= 50 and react > np.quantile(rs[a:z], 0.9):
            out.append((d, t, hold))
    return out


def main():
    A, R, V, tick = prices()
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SHY", "IWM"]})
    idx = etf.index[etf.index >= "2018-01-01"]
    A, R, V = A.reindex(idx), R.reindex(idx), V.reindex(idx)
    U = universe(R, tick)
    ev = events(tick)
    print(f"{len(ev)} earnings 8-Ks of listed companies from mid-2018; in universe at the time: "
          f"{sum(in_universe(U, t, d) for d, t in zip(ev.date, ev.ticker))}")
    facts_2020 = pd.read_csv(os.path.join(ROOT, "data", "sec", "eps_ciks_2020.csv")) if os.path.exists(
        os.path.join(ROOT, "data", "sec", "eps_ciks_2020.csv")) else None
    if facts_2020 is not None:
        n, have = len(facts_2020), facts_2020.cik.isin(tick).sum()
        print(f"Survivorship gap (upper bound): of {n} companies that filed quarterly EPS in 2020, "
              f"{n - have} ({(n - have) / n:.0%}) have no current Nasdaq/NYSE listing with Yahoo prices")
    if "--universe" in sys.argv:
        return
    A = r4.apply_delisting(A, R, idx[-1])
    P = {"close": A, "raw": R.ffill()}
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy, iwm_r = etf["SPY"].reindex(idx).pct_change(), etf["IWM"].reindex(idx).pct_change()
    sim_idx = idx[idx >= "2019-01-01"]
    Ps = {"close": A.loc[sim_idx], "raw": P["raw"].loc[sim_idx]}
    res = {}
    for hold in (60, 30, 90):
        ent = [e for e in entries(ev, A, R, V, etf["IWM"].reindex(idx), U, hold) if e[0] >= sim_idx[0]]
        for tag, cost in (("", COST), (" [0.07%/side]", COST_BASE)):
            eq, n = sc.simulate(Ps, etf["SHY"].reindex(sim_idx), sc.pead_orders(ent, slots=20), cost=cost, cash_cost=0.0)
            res[(hold, tag)] = (eq.pct_change(), len(ent), n)
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"train 2020-2022": TRAIN, "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        rows = {"SPY buy and hold": stats(spy[a:z], cash), "IWM buy and hold": stats(iwm_r[a:z], cash)}
        for (hold, tag), (r, ns, n) in res.items():
            st = stats(r[a:z], cash)
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a:z].dropna(), cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (spy[a:z] - cash[a:z]).dropna())
            rows[f"31 Small/mid reaction drift, hold {hold}{tag}"] = st
            v.setdefault((hold, tag), {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    print("\nSignals / positions entered:", {f"{h}{t}": (ns, n) for (h, t), (_, ns, n) in res.items()})
    t, tr = v[(60, "")]["test 2023 on"], v[(60, "")]["train 2020-2022"]
    checks = [("test Sharpe above SPY, hold 30", v[(30, "")]["test 2023 on"]["Sharpe - SPY"] > 0),
              ("test Sharpe above SPY, hold 60", t["Sharpe - SPY"] > 0),
              ("test Sharpe above SPY, hold 90", v[(90, "")]["test 2023 on"]["Sharpe - SPY"] > 0),
              ("test MaxDD (hold 60) smaller than SPY at same vol", t["MaxDD %"] > t["SPY same vol MaxDD %"]),
              ("train Sharpe (hold 60) not below SPY", tr["Sharpe - SPY"] >= 0)]
    print(f"\n31 Small/mid earnings-reaction drift: {'PASS (provisional: survivorship)' if all(c for _, c in checks) else 'KILL'}; "
          f"test p {t['p (Sharpe > SPY)']:.4f} (multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
