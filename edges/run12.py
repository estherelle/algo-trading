"""Run 12: post-earnings drift in S&P 500 stocks (docs/EDGES.md, run 12 pre-registration).

  python edges/run12.py --events   # event counts only, no returns
  python edges/run12.py > backtest/results_run12.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "bigcap"))
sys.path.insert(0, os.path.join(ROOT, "smallcap"))
from run9 import b, stats, vol_matched, sharpe_diff_p, FEE, SLIP_CLOSE   # noqa: E402
import run4 as r4                                                       # noqa: E402
import strategy as sc                                                   # noqa: E402
from sec_8k import cik_map                                              # noqa: E402

N_TRIALS = 28
COST = FEE + SLIP_CLOSE
TRAIN, TEST = ("2020-01-01", "2022-12-31"), "2023-01-01"
CACHE = os.path.join(ROOT, "data", "sec", "eps_quarterly.csv")


def quarterly_eps(ciks):
    if os.path.exists(CACHE):
        return pd.read_csv(CACHE, parse_dates=["start", "end", "filed"])
    parts = []
    for ch in pd.read_csv(os.path.join(ROOT, "data", "sec", "facts.csv"), chunksize=2_000_000,
                          usecols=["cik", "concept", "unit", "start", "end", "val", "filed", "form"]):
        ch = ch[(ch.concept == "EarningsPerShareBasic") & (ch.unit == "USD/shares") & ch.cik.isin(ciks)
                & ch.form.isin(["10-Q", "10-K", "10-Q/A", "10-K/A"])]
        parts.append(ch)
    e = pd.concat(parts)
    for c in ("start", "end", "filed"):
        e[c] = pd.to_datetime(e[c], errors="coerce")
    e = e[((e.end - e.start).dt.days.between(75, 100))].dropna(subset=["end", "filed", "val"])
    e = e.sort_values("filed").drop_duplicates(["cik", "end"], keep="first")   # first value filed
    e.to_csv(CACHE, index=False)
    return e


def sue(e):
    """Seasonal random walk surprise per company, with +-10 days tolerance for 52/53-week years."""
    out = []
    for cik, g in e.sort_values("end").groupby("cik"):
        g = g.reset_index(drop=True)
        diffs = []
        for i, r in g.iterrows():
            prior = g[(g.end - (r.end - pd.DateOffset(years=1))).abs() <= pd.Timedelta(days=10)]
            d = r.val - prior.val.iloc[0] if len(prior) else np.nan
            past = [x for x in diffs[-8:] if np.isfinite(x)]
            if np.isfinite(d) and len(past) >= 6 and np.std(past, ddof=1) > 0:
                out.append((cik, r.end, r.filed, d / np.std(past, ddof=1)))
            diffs.append(d)
    return pd.DataFrame(out, columns=["cik", "end", "filed", "sue"])


def announce_dates(ev):
    f = pd.read_csv(os.path.join(ROOT, "data", "sec", "filings_sp500.csv"), parse_dates=["filingDate"])
    k8 = f[(f.form == "8-K") & f["items"].fillna("").str.contains("2.02")]
    k8 = {c: g.filingDate.sort_values().values for c, g in k8.groupby("cik")}
    dates, src = [], []
    for r in ev.itertuples():
        a = k8.get(r.cik, np.array([], dtype="datetime64[ns]"))
        hit = a[(a > np.datetime64(r.end)) & (a <= np.datetime64(r.end + pd.Timedelta(days=90)))]
        if len(hit):
            dates.append(pd.Timestamp(hit[0])); src.append("8-K 2.02")
        else:
            dates.append(r.filed); src.append("10-Q/10-K filed")
    return ev.assign(date=dates, src=src)


def events():
    m = cik_map()
    e = quarterly_eps(set(m.values()))
    ev = announce_dates(sue(e))
    mem = pd.read_csv(f"{r4.D}/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
    by_cik = {}
    for t, c in m.items():
        by_cik.setdefault(c, []).append(t)
    tick = []
    for r in ev.itertuples():
        ms = r4.members_at(mem, r.date)
        cands = sorted(t for t in by_cik.get(r.cik, []) if t in ms)
        tick.append(cands[0] if cands else None)
    return ev.assign(ticker=tick).dropna(subset=["ticker"]).sort_values("date")


def entries(ev, P, hold):
    rows, hist = [], []
    for r in ev.itertuples():
        d = sc._decision_day(P, r.date)
        if d is None or r.ticker not in P["close"].columns or pd.isna(P["close"].at[d, r.ticker]):
            hist.append((r.date, r.sue))
            continue
        window = [s for k, s in hist if r.date - pd.Timedelta(days=365) <= k < r.date]
        if len(window) >= 50 and r.sue > np.quantile(window, 0.9):
            rows.append((d, r.ticker, hold))
        hist.append((r.date, r.sue))
    return rows


def main():
    ev = events()
    global N_TRIALS
    if "--at-10q" in sys.argv:   # run 13: act when the EPS value is first filed in XBRL
        N_TRIALS = 29
        ev = ev.assign(date=ev["filed"], src="10-Q/10-K filed").sort_values("date")
    ev = ev[ev.date >= "2018-01-01"]
    print(f"{len(ev)} S&P 500 earnings events from 2018 ({ev.src.value_counts().to_dict()}); "
          f"per year: {ev.groupby(ev.date.dt.year).size().to_dict()}")
    if "--events" in sys.argv:
        return
    A, R, _ = r4.load_prices()
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SHY"]})
    idx = etf.index[etf.index >= "2019-01-01"]
    A, R = A.reindex(idx), R.reindex(idx)
    A = r4.apply_delisting(A, R, idx[-1])
    P = {"close": A, "raw": R.ffill()}
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy = etf["SPY"].reindex(idx).pct_change()
    res = {}
    for hold in (60, 30, 90):
        ent = entries(ev[ev.date >= "2019-01-01"], P, hold)
        eq, n = sc.simulate(P, etf["SHY"].reindex(idx), sc.pead_orders(ent, slots=20), cost=COST, cash_cost=0.0)
        res[hold] = (eq.pct_change(), len(ent), n)
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"train 2020-2022": TRAIN, "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        rows = {"SPY buy and hold": stats(spy[a:z], cash)}
        for hold, (r, ns, n) in res.items():
            st = stats(r[a:z], cash)
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a:z].dropna(), cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (spy[a:z] - cash[a:z]).dropna())
            name = f"28 Earnings drift, hold {hold}" + ("" if hold == 60 else " (neighbor)")
            rows[name] = st
            v.setdefault(hold, {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    print("\nSignals / positions entered (2019 on):", {h: (ns, n) for h, (_, ns, n) in res.items()})
    t, tr = v[60]["test 2023 on"], v[60]["train 2020-2022"]
    checks = [("test Sharpe above SPY", t["Sharpe - SPY"] > 0),
              ("test MaxDD smaller than SPY at same vol", t["MaxDD %"] > t["SPY same vol MaxDD %"]),
              ("train Sharpe not below SPY", tr["Sharpe - SPY"] >= 0),
              ("neighbors same sign in test", all(np.sign(v[h]["test 2023 on"]["Sharpe - SPY"]) == np.sign(t["Sharpe - SPY"])
                                                   for h in (30, 90)))]
    print(f"\n28 Earnings drift (hold 60): {'PASS (owner rule)' if all(c for _, c in checks) else 'KILL'}; "
          f"test p {t['p (Sharpe > SPY)']:.4f} (multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
