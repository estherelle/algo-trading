"""Run 21: trial #35's procedure, unchanged, on 2013-2019 (docs/EDGES.md, run 21).
  python edges/run21.py > backtest/results_run21.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run12 as e12                                                     # noqa: E402
from run12 import r4, sc, b, stats, vol_matched, sharpe_diff_p, COST     # noqa: E402
from run19 import entries, sharpe, HOLDS, QS                            # noqa: E402

SIM_START, WIN = "2012-01-01", ("2013-01-01", "2019-12-31")
F = os.path.join(e12.ROOT, "data", "sec")


def announce_dates(ev):
    f = pd.concat([pd.read_csv(f"{F}/filings_sp500_2010.csv"), pd.read_csv(f"{F}/filings_sp500.csv")])
    f["filingDate"] = pd.to_datetime(f["filingDate"], errors="coerce")
    k8 = f[(f.form == "8-K") & f["items"].fillna("").astype(str).str.contains("2.02")]
    k8 = {c: np.sort(g.filingDate.dropna().unique()) for c, g in k8.groupby("cik")}
    dates, src = [], []
    for r in ev.itertuples():
        a = k8.get(r.cik, np.array([], dtype="datetime64[ns]"))
        hit = a[(a > np.datetime64(r.end)) & (a <= np.datetime64(r.end + pd.Timedelta(days=90)))]
        if len(hit):
            dates.append(pd.Timestamp(hit[0])); src.append("8-K 2.02")
        else:
            dates.append(r.filed); src.append("10-Q/10-K filed")
    return ev.assign(date=dates, src=src)


def main():
    e12.announce_dates = announce_dates
    ev = e12.events()
    ev = ev[(ev.date >= "2011-01-01") & (ev.date < "2020-01-01")]
    print(f"{len(ev)} events 2011-2019; by source {ev.src.value_counts().to_dict()}; per year "
          f"{ev.groupby(ev.date.dt.year).size().to_dict()}")
    A, R, _ = r4.load_prices()
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SHY"]})
    idx = etf.index[(etf.index >= SIM_START) & (etf.index < "2020-01-01")]
    A, R = A.reindex(idx), R.reindex(idx)
    mem = pd.read_csv(f"{r4.D}/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
    me = [d for d in b.month_ends(idx)]
    print("price coverage of members by year:", r4.coverage_by_year(A, mem, me).round(3).to_dict())
    A = r4.apply_delisting(A, R, idx[-1])
    P = {"close": A, "raw": R.ffill()}
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy = etf["SPY"].reindex(idx).pct_change()
    combos = {}
    for hold in HOLDS:
        for q in QS:
            ent = entries(ev[ev.date >= SIM_START], P, hold, q)
            eq, n = sc.simulate(P, etf["SHY"].reindex(idx), sc.pead_orders(ent, slots=20), cost=COST, cash_cost=0.0)
            combos[(hold, q)] = eq.pct_change()
            print(f"combo hold {hold}, q {q:.2f}: {len(ent)} signals, {n} positions", flush=True)
    wf, prev = pd.Series(np.nan, idx), None
    print("\nYearly choice:")
    for y in range(2013, 2020):
        start = pd.Timestamp(f"{y}-01-01")
        past = {k: sharpe(r[r.index < start], cash) for k, r in combos.items()}
        best = max(past, key=past.get)
        days = idx.year == y
        wf[days] = combos[best][days]
        if prev is not None and best != prev:
            wf[idx[days][0]] -= 2 * COST
        prev = best
        print(f"  {y}: hold {best[0]}, {int(best[1] * 100)}th percentile (past Sharpe {past[best]:.3f})")
    a, z = WIN
    rows = {"SPY buy and hold": stats(spy[a:z], cash)}
    series = {"#35 procedure, walk-forward": wf}
    series.update({f"   combo hold {h}, q {q:.2f}": combos[(h, q)] for h in HOLDS for q in QS})
    for name, r in series.items():
        st = stats(r[a:z], cash)
        st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a:z].dropna(), cash, st["Vol %"] / 100), cash)["MaxDD %"]
        st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
        st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (spy[a:z] - cash[a:z]).dropna())
        rows[name] = st
    pd.set_option("display.width", 250)
    print(f"\n== 2013-2019 (unseen by #35) ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    t = rows["#35 procedure, walk-forward"]
    ok1, ok2 = t["Sharpe - SPY"] > 0, t["MaxDD %"] > t["SPY same vol MaxDD %"]
    print(f"\n#35 on 2013-2019: {'CONFIRMS' if ok1 and ok2 else 'UNDERMINES'} #35; p {t['p (Sharpe > SPY)']:.4f}")
    print(f"    {'pass' if ok1 else 'FAIL'}  Sharpe above SPY\n    {'pass' if ok2 else 'FAIL'}  MaxDD smaller than SPY at same vol")


if __name__ == "__main__":
    main()
