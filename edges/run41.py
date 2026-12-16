"""Run 41 (trial #64): 13F "best ideas" in S&P 500 stocks (docs/EDGES.md, run 41).
  python edges/f13_fetch.py                       # data/f13/rows_*.csv.gz
  python edges/run41.py > backtest/results_run41.txt
"""
import os, sys, glob
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run12 import r4, b, stats, vol_matched, sharpe_diff_p   # noqa: E402
from sec_8k import cik_map                                  # noqa: E402
import f13_fetch as ff                                      # noqa: E402

N_TRIALS, COST, MIN_HOLD = 64, 0.0007, 20
TRAIN, TEST, HIST = ("2020-01-01", "2022-12-31"), "2023-01-01", ("2013-01-01", "2019-12-31")
BAD_TITLE = r"PFD|PREF|WARRANT|\bWTS?\b|RIGHT|\bRTS?\b|NOTE|\bDEB|\bUNITS?\b"
SPLITS = [1, 2, 3, 4, 5, 10, 20, 1 / 2, 1 / 3, 3 / 2, 2 / 3]
VARIANTS = {"#64 best idea, weighted by managers": (1, "managers"), "neighbor best idea, equal weight": (1, "equal"),
            "neighbor top 3 per manager": (3, "managers")}
MAIN = "#64 best idea, weighted by managers"


def load_rows():
    """One file at a time (memory): each quarter's timely filings sit in a single file."""
    for f in sorted(f for f in glob.glob(os.path.join(ff.OUT, "rows_*.csv.gz")) if "rows_sm_" not in f):
        df = pd.read_csv(f, usecols=["period", "acc", "cusip", "name", "title", "value", "shares"],
                         dtype={"cusip": str, "acc": str, "name": str, "title": str}, parse_dates=["period"])
        yield df.drop_duplicates(["acc", "cusip", "value", "shares"])


def main():
    exact, prefix = ff.sp500_names()
    m = cik_map()
    mem = pd.read_csv(f"{r4.D}/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
    A, R, _ = r4.load_prices()
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SHY"]})
    idx = etf.index[etf.index >= "2013-01-01"]
    port = {}
    diag = []
    nrows, seen = 0, set()
    for P, g in ((P, g) for rows in load_rows() for P, g in rows.groupby("period")):
        nrows += len(g)
        if P < pd.Timestamp("2013-03-01") or len(g) < 1000:
            continue
        assert P not in seen, f"period {P.date()} in two files"
        seen.add(P)
        members = set(r4.members_at(mem, P))
        cik_t = {}
        for t in members:
            if t in m:
                cik_t.setdefault(m[t], []).append(t)
        rp = R.loc[:P].iloc[-1] if len(R.loc[:P]) else None
        g = g.assign(px=g.value / g.shares)
        g = g[~g.title.fillna("").str.upper().str.contains(BAD_TITLE)]             # amendment 1
        cu = g.groupby("cusip").agg(names=("name", lambda s: list(s.value_counts().index)), px=("px", "median"), value=("value", "sum"))
        cmap = {}
        for c, r in cu.iterrows():
            ks = [ff.keys(nm) for nm in r["names"]]
            ex = [k[0] for k in ks if k[0] in exact]
            is_exact = bool(ex)
            e, p = (ex[0], None) if is_exact else ks[0]
            ciks = exact.get(e) or (prefix.get(p) if p else None) or set()
            best, dev = None, (np.inf if is_exact else 0.03)
            for k in ciks:
                for t in cik_t.get(k, []):
                    x = rp.get(t, np.nan) if rp is not None else np.nan
                    if is_exact and not (np.isfinite(x) and x > 0):
                        x = r["px"]                                     # exact name: price only picks the class
                    if not np.isfinite(x) or x <= 0:
                        continue
                    d = min(abs(r["px"] / x / s - 1) for s in SPLITS) if not is_exact else abs(np.log(r["px"] / x))
                    if d < dev:
                        best, dev = t, d
            if best:
                cmap[c] = best
        g = g[g.cusip.isin(cmap)].assign(t=lambda d: d.cusip.map(cmap))
        h = g.groupby(["acc", "t"]).value.sum()
        mkt = h.groupby(level="t").sum()
        mkt = mkt / mkt.sum()
        w = h / h.groupby(level="acc").transform("sum")
        n = h.groupby(level="acc").size()
        ok = n[n >= MIN_HOLD].index
        w = w[w.index.get_level_values("acc").isin(ok)]
        tilt = (w - mkt.reindex(w.index.get_level_values("t")).values).rename("tilt").reset_index()
        tilt = tilt.sort_values(["acc", "tilt"], ascending=[True, False])
        for k, (top, how) in VARIANTS.items():
            sel = tilt.groupby("acc").head(top)
            cnt = sel.t.value_counts()
            wt = cnt / cnt.sum() if how == "managers" else pd.Series(1.0 / len(cnt), cnt.index)
            port.setdefault(k, {})[P] = wt
        diag.append({"period": P.date(), "cusips mapped": len(cmap), "tickers": g.t.nunique(), "members": len(members),
                     "managers (>=20)": len(ok), "distinct best ideas": tilt.groupby("acc").head(1).t.nunique()})
    print(f"13F rows kept: {nrows}; periods used: {len(seen)}")
    d = pd.DataFrame(diag).sort_values("period")
    print(d.iloc[::4].to_string(index=False))
    A, R = A.reindex(idx), R.reindex(idx)
    A = r4.apply_delisting(A, R, idx[-1])
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy = etf["SPY"].reindex(idx).pct_change()
    port = {k: dict(sorted(v.items())) for k, v in port.items()}
    periods = sorted(port[MAIN])
    form = [idx[idx.searchsorted(P + pd.Timedelta(days=46))] for P in periods if idx.searchsorted(P + pd.Timedelta(days=46)) < len(idx) - 1]
    print(f"formations: {len(form)}, {form[0].date()} to {form[-1].date()}")
    top = port[MAIN][periods[-2]].sort_values(ascending=False).head(10)
    print("largest weights, period " + str(periods[-2].date()) + ": " + ", ".join(f"{t} {x:.1%}" for t, x in top.items()))
    rets = {}
    for k in VARIANTS:
        r, prev = pd.Series(np.nan, idx), pd.Series(dtype=float)
        for i, f in enumerate(form):
            wt = port[k][periods[i]]
            wt = wt[[t for t in wt.index if t in A.columns and pd.notna(A.at[f, t])]]
            wt = wt / wt.sum()
            end = form[i + 1] if i + 1 < len(form) else idx[-1]
            seg = A.loc[f:end, wt.index].ffill()
            path = (seg / seg.iloc[0]).mul(wt, axis=1).sum(axis=1)
            rr = path.pct_change().iloc[1:]
            tw = (wt.reindex(wt.index.union(prev.index), fill_value=0) - prev.reindex(wt.index.union(prev.index), fill_value=0)).abs().sum()
            if len(rr):
                rr.iloc[0] -= COST * tw
                r.loc[rr.index] = rr.values
            prev = wt
        rets[k] = r
    if os.environ.get("RUN41_SAVE"):                       # run 61: cache the daily returns
        pd.DataFrame(rets).to_csv(os.environ["RUN41_SAVE"])
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"history mid-2013 to 2019 (not gated)": HIST, "train 2020-2022": TRAIN,
                          "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        a = max(pd.Timestamp(a), form[0] + pd.Timedelta(days=1))
        rows_ = {"SPY buy and hold": stats(spy[a:z], cash)}
        for k, r in rets.items():
            st = stats(r[a:z], cash)
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a:z].dropna(), cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows_["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (spy[a:z] - cash[a:z]).dropna())
            rows_[k] = st
            v.setdefault(k, {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows_).T.round(3).to_string())
    T, m_ = "test 2023 on", v[MAIN]
    checks = [("test Sharpe above SPY", m_[T]["Sharpe - SPY"] > 0),
              ("test MaxDD smaller than SPY at same vol", m_[T]["MaxDD %"] > m_[T]["SPY same vol MaxDD %"]),
              ("train Sharpe not below SPY", m_["train 2020-2022"]["Sharpe - SPY"] >= 0)]
    checks += [(f"{k} same sign", np.sign(v[k][T]["Sharpe - SPY"]) == np.sign(m_[T]["Sharpe - SPY"])) for k in VARIANTS if k.startswith("neighbor")]
    print(f"\n64 13F best ideas: {'PASS' if all(ok for _, ok in checks) else 'KILL'}; test p {m_[T]['p (Sharpe > SPY)']:.4f} "
          f"(multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
