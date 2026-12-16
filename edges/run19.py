"""Run 19 (trial #35): walk-forward optimized earnings drift (docs/EDGES.md, run 19).

Nine combinations (hold 30/60/90 x threshold 80th/90th/95th percentile) of run 12's rules are
simulated from 2019; each January the combination with the best Sharpe on all earlier daily
returns is traded for the year.
  python edges/run19.py > backtest/results_run19.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run12 as e12                                                     # noqa: E402
from run12 import r4, sc, b, stats, vol_matched, sharpe_diff_p, COST     # noqa: E402

N_TRIALS = 35
TRAIN, TEST = ("2020-01-01", "2022-12-31"), "2023-01-01"
HOLDS, QS = (30, 60, 90), (0.80, 0.90, 0.95)


def entries(ev, P, hold, q):
    """run12.entries with the percentile as a parameter (identical at q = 0.90)."""
    rows, hist = [], []
    for r in ev.itertuples():
        d = sc._decision_day(P, r.date)
        if d is None or r.ticker not in P["close"].columns or pd.isna(P["close"].at[d, r.ticker]):
            hist.append((r.date, r.sue))
            continue
        window = [s for k, s in hist if r.date - pd.Timedelta(days=365) <= k < r.date]
        if len(window) >= 50 and r.sue > np.quantile(window, q):
            rows.append((d, r.ticker, hold))
        hist.append((r.date, r.sue))
    return rows


def sharpe(r, cash):
    ex = (r - cash.reindex(r.index)).dropna()
    return ex.mean() / ex.std() * np.sqrt(252) if len(ex) > 20 and ex.std() > 0 else -np.inf


def main():
    global N_TRIALS
    ev = e12.events()
    if "--at-10q" in sys.argv:   # run 20 (trial #36): act when the EPS is first filed in XBRL
        N_TRIALS = 36
        ev = ev.assign(date=ev["filed"]).sort_values("date")
        print("Trial #36: events dated at the 10-Q/10-K filing")
    ev = ev[ev.date >= "2018-01-01"]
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
    wf = pd.Series(np.nan, idx)
    choice, prev = {}, None
    for y in range(2020, idx[-1].year + 1):
        start = pd.Timestamp(f"{y}-01-01")
        past = {k: sharpe(r[r.index < start], cash) for k, r in combos.items()}
        best = max(past, key=past.get)
        choice[y] = (best, round(past[best], 3))
        days = (idx.year == y)
        wf[days] = combos[best][days]
        if prev is not None and best != prev:
            wf[idx[days][0]] -= 2 * COST
        prev = best
    print("\nYearly choice (hold, percentile) and its Sharpe on earlier data:")
    for y, (k, s) in choice.items():
        print(f"  {y}: hold {k[0]}, {int(k[1] * 100)}th percentile (past Sharpe {s})")
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"train 2020-2022": TRAIN, "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        rows = {"SPY buy and hold": stats(spy[a:z], cash)}
        series = {f"{N_TRIALS} Walk-forward optimized drift": wf}
        series.update({f"   combo hold {h}, q {q:.2f}": combos[(h, q)] for h in HOLDS for q in QS})
        for name, r in series.items():
            st = stats(r[a:z], cash)
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a:z].dropna(), cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (spy[a:z] - cash[a:z]).dropna())
            rows[name] = st
            v.setdefault(name, {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    t, tr = v[f"{N_TRIALS} Walk-forward optimized drift"]["test 2023 on"], v[f"{N_TRIALS} Walk-forward optimized drift"]["train 2020-2022"]
    b1 = t["Sharpe - SPY"] > 0
    b2 = t["MaxDD %"] > t["SPY same vol MaxDD %"]
    b3 = tr["Sharpe - SPY"] >= 0
    print(f"\n{N_TRIALS} Walk-forward optimized drift: owner's rule {'PASS' if b1 and b2 and b3 else 'KILL'}; "
          f"rule B {'PASS' if b1 and b2 else 'KILL'}; test p {t['p (Sharpe > SPY)']:.4f} (multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in (("test Sharpe above SPY", b1), ("test MaxDD smaller than SPY at same vol", b2),
                  ("train Sharpe not below SPY (owner's rule only)", b3)):
        print(f"    {'pass' if ok else 'FAIL'}  {k}")
    print("\nNote: the nine combinations are shown for transparency; picking the best of them by its test"
          " result would be the in-sample choice the walk-forward avoids.")


if __name__ == "__main__":
    main()
