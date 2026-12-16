"""Run 22: #35 with EPS read from the press release on release day (docs/EDGES.md, run 22).

  python edges/run22.py --fetch     # resumable: reads every release 2018 on into data/sec/release_eps.csv
  python edges/run22.py > backtest/results_run22.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run12 as e12                                                     # noqa: E402
import pr_eps                                                           # noqa: E402
from run12 import r4, sc, b, stats, vol_matched, sharpe_diff_p, COST     # noqa: E402
from run19 import entries, sharpe, HOLDS, QS, TRAIN, TEST                # noqa: E402

OUT = os.path.join(e12.ROOT, "data", "sec", "release_eps.csv")


NPROC = 6


def _read(r):
    """One release -> row dict. Runs in a worker process (own SEC rate limit share)."""
    cik, end, date = r
    v, kind, note = None, None, ""
    try:
        rel = pr_eps.releases(cik, date)
        if len(rel):
            rr = rel.iloc[0]
            v, kind = pr_eps.release_eps(cik, rr.accessionNumber, rr.primaryDocument)
        else:
            note = "no 8-K"
    except Exception as ex:
        note = f"error {type(ex).__name__}"
    return {"cik": cik, "end": end.date(), "date": date.date(), "eps": v, "kind": kind, "note": note}


def _init():
    pr_eps.SPACING = 0.12 * NPROC     # 6 processes x one request per 0.72 s = 8.3 requests a second


def fetch():
    from concurrent.futures import ProcessPoolExecutor
    ev = e12.events()
    ev = ev[(ev.src == "8-K 2.02") & (ev.date >= "2018-01-01")]
    done = set()
    if os.path.exists(OUT):
        d = pd.read_csv(OUT, parse_dates=["end"])
        done = set(zip(d.cik, d.end))
    todo = [(r.cik, r.end, r.date) for r in ev.itertuples() if (r.cik, r.end) not in done]
    print(f"{len(ev)} events, {len(todo)} to read", flush=True)
    for c in sorted({t[0] for t in todo}):    # submissions cached first, sequentially
        pr_eps.submissions(c)
    with ProcessPoolExecutor(NPROC, initializer=_init) as pool:
        for k, row in enumerate(pool.map(_read, todo, chunksize=4)):
            pd.DataFrame([row]).to_csv(OUT, mode="a", header=not os.path.exists(OUT), index=False)
            if k % 200 == 0:
                print(k, flush=True)


def release_sue(e, rel):
    """Surprise with the release-day EPS: (release EPS - XBRL EPS of the same quarter a year
    earlier) / std of the previous 8 XBRL year-over-year changes (at least 6), as run12.sue."""
    rel = rel.dropna(subset=["eps"]).set_index(["cik", "end"])
    out = []
    for cik, g in e.sort_values("end").groupby("cik"):
        g = g.reset_index(drop=True)
        diffs = []
        for i, r in g.iterrows():
            prior = g[(g.end - (r.end - pd.DateOffset(years=1))).abs() <= pd.Timedelta(days=10)]
            past = [x for x in diffs[-8:] if np.isfinite(x)]
            if (cik, r.end) in rel.index and len(prior) and len(past) >= 6 and np.std(past, ddof=1) > 0:
                x = rel.loc[(cik, r.end)]
                out.append((cik, r.end, (x.eps - prior.val.iloc[0]) / np.std(past, ddof=1), x.kind))
            diffs.append(r.val - prior.val.iloc[0] if len(prior) else np.nan)
    return pd.DataFrame(out, columns=["cik", "end", "sue_release", "kind"])


def main():
    if "--fetch" in sys.argv:
        return fetch()
    ev = e12.events()
    ev = ev[(ev.src == "8-K 2.02") & (ev.date >= "2018-01-01")]
    rel = pd.read_csv(OUT, parse_dates=["end", "date"]).drop_duplicates(["cik", "end"], keep="last")
    e = pd.read_csv(os.path.join(e12.ROOT, "data", "sec", "eps_quarterly.csv"), parse_dates=["start", "end", "filed"])
    rs = release_sue(e, rel)
    m = ev.merge(rs, on=["cik", "end"], how="left")
    print(f"{len(ev)} release-day events 2018 on; release read for {rel.eps.notna().sum()} "
          f"({rel.kind.value_counts().to_dict()}); usable surprises {m.sue_release.notna().sum()}")
    both = m.dropna(subset=["sue_release"])
    print(f"surprise from release vs from XBRL: correlation {np.corrcoef(both.sue, both.sue_release)[0, 1]:.3f}; "
          f"same top-decile call in {((both.sue > both.sue.quantile(.9)) == (both.sue_release > both.sue.quantile(.9))).mean():.1%}")
    ev = both.assign(sue=both.sue_release).sort_values("date")
    A, R, _ = r4.load_prices()
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SHY"]})
    idx = etf.index[etf.index >= "2019-01-01"]
    A, R = A.reindex(idx), R.reindex(idx)
    A = r4.apply_delisting(A, R, idx[-1])
    P = {"close": A, "raw": R.ffill()}
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy = etf["SPY"].reindex(idx).pct_change()
    combos = {}
    for hold in HOLDS:
        for q in QS:
            ent = entries(ev[ev.date >= "2019-01-01"], P, hold, q)
            eq, n = sc.simulate(P, etf["SHY"].reindex(idx), sc.pead_orders(ent, slots=20), cost=COST, cash_cost=0.0)
            combos[(hold, q)] = eq.pct_change()
            print(f"combo hold {hold}, q {q:.2f}: {len(ent)} signals, {n} positions", flush=True)
    wf, prev = pd.Series(np.nan, idx), None
    print("\nYearly choice:")
    for y in range(2020, idx[-1].year + 1):
        start = pd.Timestamp(f"{y}-01-01")
        past = {k: sharpe(r[r.index < start], cash) for k, r in combos.items()}
        best = max(past, key=past.get)
        days = idx.year == y
        wf[days] = combos[best][days]
        if prev is not None and best != prev:
            wf[idx[days][0]] -= 2 * COST
        prev = best
        print(f"  {y}: hold {best[0]}, {int(best[1] * 100)}th percentile (past Sharpe {past[best]:.3f})")
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"train 2020-2022": TRAIN, "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        rows = {"SPY buy and hold": stats(spy[a:z], cash)}
        series = {"#35 with release-day EPS": wf}
        series.update({f"   combo hold {h}, q {q:.2f}": combos[(h, q)] for h in HOLDS for q in QS})
        for name, r in series.items():
            st = stats(r[a:z], cash)
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a:z].dropna(), cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (spy[a:z] - cash[a:z]).dropna())
            rows[name] = st
            v.setdefault(name, {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    t, tr = v["#35 with release-day EPS"]["test 2023 on"], v["#35 with release-day EPS"]["train 2020-2022"]
    b1, b2, b3 = t["Sharpe - SPY"] > 0, t["MaxDD %"] > t["SPY same vol MaxDD %"], tr["Sharpe - SPY"] >= 0
    print(f"\n#35 with release-day EPS: owner's rule {'PASS' if b1 and b2 and b3 else 'KILL'}; rule B {'PASS' if b1 and b2 else 'KILL'}; "
          f"test p {t['p (Sharpe > SPY)']:.4f}")
    for k, ok in (("test Sharpe above SPY", b1), ("test MaxDD smaller than SPY at same vol", b2), ("train Sharpe not below SPY", b3)):
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
