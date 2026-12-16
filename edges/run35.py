"""Run 35 (trial #57): microcap earnings drift (docs/EDGES.md, run 35).
  python edges/run35.py > backtest/results_run35.txt            # stage 1: XBRL EPS (upper bound)
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run15 as r15                                                     # noqa: E402
import run23 as r23                                                     # noqa: E402
from run12 import r4, sc, b, stats, vol_matched, sharpe_diff_p          # noqa: E402

N_TRIALS = 57
COST, COST_HI = 0.0075, 0.015
TRAIN, TEST = ("2020-01-01", "2022-12-31"), "2023-01-01"
MINPX, MINDV, HISTDAYS = 2.0, 250_000, 730


def breakpoints():
    """NYSE 20th-percentile market value (USD) each June, from Ken French's ME breakpoints."""
    out = {}
    for line in open(os.path.join(r15.ROOT, "data", "french", "ME_Breakpoints.csv"), encoding="latin-1"):
        p = [x.strip() for x in line.split(",")]
        if len(p) > 6 and len(p[0]) == 6 and p[0].isdigit() and p[0].endswith("06"):
            out[int(p[0][:4])] = float(p[5]) * 1e6
    return out


def universe(R, tick):
    sh = pd.read_csv(os.path.join(r15.ROOT, "data", "sec", "shares.csv"), parse_dates=["filed"]).dropna(subset=["val"])
    sh = sh[sh.cik.isin(tick)].sort_values("filed")
    bp, out = breakpoints(), {}
    for y in range(2018, 2027):
        days = R.index[(R.index.year == y) & (R.index.month == 5)]
        if not len(days) or y not in bp:
            continue
        d = days[-1]
        s = sh[(sh.filed <= d) & (sh.filed > d - pd.Timedelta(days=400))].groupby("cik").val.last()
        px = R.loc[:d].iloc[-5:].ffill().iloc[-1]
        cap = pd.Series({tick[c]: v * px.get(tick[c], np.nan) for c, v in s.items()}).dropna()
        cap = cap[(cap > 0) & (cap < bp[y])]
        out[y] = set(cap.index)
        print(f"rank day {d.date()}: NYSE 20th percentile ${bp[y] / 1e6:,.0f}M; microcaps with market value {len(cap)}")
    return out


def entries(ev, A, R, V, U, hold, first):
    idx = A.index
    dvol = (R * V).rolling(20, min_periods=15).mean()
    col = {t: i for i, t in enumerate(A.columns)}
    Rv, Dv = R.values, dvol.values
    cand = []
    for r in ev.itertuples():
        k = idx.searchsorted(r.date, side="right") - 1
        if k < 0 or r.ticker not in col:
            continue
        d, j = idx[k], col[r.ticker]
        f = first.get(r.ticker)
        if f is None or (d - f).days < HISTDAYS:
            continue
        if not r15.in_universe(U, r.ticker, d) or not (Rv[k, j] >= MINPX and Dv[k, j] >= MINDV):
            continue
        cand.append((d, r.ticker, r.sue))
    ds = np.array([c[0] for c in cand], dtype="datetime64[ns]")
    ss = np.array([c[2] for c in cand])
    year, out = np.timedelta64(365, "D"), []
    for n, (d, t, x) in enumerate(cand):
        a, z = np.searchsorted(ds[:n], ds[n] - year, "left"), np.searchsorted(ds[:n], ds[n], "left")
        if z - a >= 50 and x > np.quantile(ss[a:z], 0.90):
            out.append((d, t, hold))
    return out, len(cand)


def main():
    A, R, V, tick = r15.prices()
    first = {t: A[t].first_valid_index() for t in A.columns}
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SHY", "IWM"]})
    idx = etf.index[etf.index >= "2018-01-01"]
    A, R, V = A.reindex(idx), R.reindex(idx), V.reindex(idx)
    U = universe(R, tick)
    ev = r23.events(tick)
    ev = ev[ev.date >= "2019-06-01"]
    e20 = os.path.join(r15.ROOT, "data", "sec", "eps_ciks_2020.csv")
    if os.path.exists(e20):
        f20 = pd.read_csv(e20)
        print(f"Survivorship gap (all sizes): of {len(f20)} companies with quarterly EPS in 2020, "
              f"{(~f20.cik.isin(tick)).mean():.0%} have no current listing with free prices (larger among microcaps)")
    A = r4.apply_delisting(A, R, idx[-1])
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy, iwm_r = etf["SPY"].reindex(idx).pct_change(), etf["IWM"].reindex(idx).pct_change()
    sim_idx = idx[idx >= "2019-06-01"]
    Ps = {"close": A.loc[sim_idx], "raw": R.ffill().loc[sim_idx]}
    res = {}
    for hold in (60, 30, 90):
        ent, nc = entries(ev, A, R, V, U, hold, first)
        ent = [e for e in ent if e[0] >= sim_idx[0]]
        for tag, cost in (("", COST), (" [1.5%/side]", COST_HI)):
            eq, n = sc.simulate(Ps, etf["SHY"].reindex(sim_idx), sc.pead_orders(ent, slots=20), cost=cost, cash_cost=0.0)
            res[(hold, tag)] = eq.pct_change()
        print(f"hold {hold}: {nc} eligible microcap surprises, {len(ent)} signals", flush=True)
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"train 2020-2022": TRAIN, "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        rows = {"SPY buy and hold": stats(spy[a:z], cash), "IWM buy and hold": stats(iwm_r[a:z], cash)}
        for (hold, tag), r in res.items():
            st = stats(r[a:z], cash)
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a:z].dropna(), cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (spy[a:z] - cash[a:z]).dropna())
            rows[f"57 Microcap surprise drift, hold {hold}{tag}"] = st
            v.setdefault((hold, tag), {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    T, t, tr = "test 2023 on", v[(60, "")]["test 2023 on"], v[(60, "")]["train 2020-2022"]
    checks = [(f"test Sharpe above SPY, hold {h}", v[(h, "")][T]["Sharpe - SPY"] > 0) for h in (30, 60, 90)]
    checks += [("test MaxDD (hold 60) smaller than SPY at same vol", t["MaxDD %"] > t["SPY same vol MaxDD %"]),
               ("train Sharpe (hold 60) not below SPY", tr["Sharpe - SPY"] >= 0)]
    print(f"\n57 Microcap surprise drift, stage 1 (XBRL EPS, upper bound): {'PASS -> stage 2 needed' if all(ok for _, ok in checks) else 'KILL'}; "
          f"test p {t['p (Sharpe > SPY)']:.4f} (multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
