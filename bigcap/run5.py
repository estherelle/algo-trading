"""Run 5: low volatility, 52-week-high momentum, same-month seasonality on point-in-time
S&P 500 members (docs/preregistration-run5.md). Run after run 4 (needs its equity curve).

  python bigcap/run5.py > backtest/results_run5.txt
"""
import os, sys
from statistics import NormalDist
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run4 as r4                # noqa: E402
from run4 import b, dsr          # noqa: E402

N_TRIALS = 21
BT = os.path.join(HERE, "..", "backtest")


def _members(mem, d, cols):
    return [t for t in r4.members_at(mem, d) if t in cols]


def w_lowvol(close, mem, me, n=100):
    rets = close.pct_change(fill_method=None)
    qe = [d for d in me if d.month in (3, 6, 9, 12) and d >= r4.START]
    w = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
    for d in qe:
        names = _members(mem, d, close.columns)
        win = rets.loc[:d, names].iloc[-252:]
        vol = win.std()[win.count() >= 200]
        vol = vol[close.loc[d, vol.index].notna() & (vol > 0)]
        row = pd.Series(0.0, index=close.columns)
        if len(vol) >= n:
            pick = vol.nsmallest(n)
            row[pick.index] = (1 / pick) / (1 / pick).sum()
        else:
            row[b.CASH] = 1.0
        w.loc[d] = row
    return w.ffill().fillna(0.0)


def w_52wk(close, mem, me, n=50, hold=6):
    hi = close.rolling(252, min_periods=200).max()
    me = [d for d in me if d >= r4.START]
    cohorts = []
    w = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
    for d in me:
        names = _members(mem, d, close.columns)
        ratio = (close.loc[d, names] / hi.loc[d, names]).dropna()
        c = pd.Series(0.0, index=close.columns)
        if len(ratio) >= n:
            c[ratio.nlargest(n).index] = 1.0 / n
        cohorts = (cohorts + [c])[-hold:]
        row = sum(cohorts) / hold
        row[b.CASH] += 1 - row.sum()
        w.loc[d] = row
    return w.ffill().fillna(0.0)


def w_season(close, mem, me, n=50, years=20, min_obs=5):
    m = close.loc[sorted(me)]
    mret = m.pct_change(fill_method=None)
    w = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
    for d in m.index:
        if d < r4.START:
            continue
        nxt = d.month % 12 + 1
        past = mret[(mret.index < d) & (mret.index.month == nxt)].iloc[-years:]
        names = [t for t in _members(mem, d, close.columns) if pd.notna(close.at[d, t])]
        avg = past[names].mean()[past[names].count() >= min_obs]
        row = pd.Series(0.0, index=close.columns)
        if len(avg) >= n:
            row[avg.nlargest(n).index] = 1.0 / n
        else:
            row[b.CASH] = 1.0
        w.loc[d] = row
    return w.ffill().fillna(0.0)


def sharpe_diff_p(r1, r2):
    """One-sided p-value that Sharpe(r1) > Sharpe(r2): Jobson-Korkie with Memmel's correction."""
    x = pd.concat([r1, r2], axis=1).dropna()
    a, c = x.iloc[:, 0], x.iloc[:, 1]
    T, s1, s2, rho = len(x), a.mean() / a.std(), c.mean() / c.std(), a.corr(c)
    v = (2 - 2 * rho + 0.5 * (s1 ** 2 + s2 ** 2 - 2 * s1 * s2 * rho ** 2)) / T
    return 1 - NormalDist().cdf((s1 - s2) / np.sqrt(v))


def main():
    mem = pd.read_csv(f"{r4.D}/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
    A, R, src = r4.load_prices()
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SHY"]})
    A = A.drop(columns=[c for c in ("SPY", "SHY") if c in A], errors="ignore")
    idx = etf.index[etf.index >= "1998-01-01"]
    A, R = A.reindex(idx), R.reindex(idx)
    me = sorted(b.month_ends(idx))[:-1]
    got = r4.choose_start(A, mem, me)
    if got is None:
        sys.exit("No start year in 2003-2012 has 95% coverage in every later year: stopping without results.")
    cov, tot, _ = got
    print(f"test window from {r4.START.date()}; member-month coverage {cov:.1%} of {tot}")
    if cov < 0.95:
        sys.exit("Coverage below the pre-registered 95%: stopping without results.")
    A = r4.apply_delisting(A, R, idx[-1])
    close = A.join(etf)
    close = close.loc[:, close.notna().any()]
    b.COST_BPS.update({t: r4.COST * 1e4 for t in A.columns})
    cash = close[b.CASH].dropna()

    specs = {
        "19 Low volatility 100": (lambda k: w_lowvol(close, mem, me, k), 100, (50, 150), "risk"),
        "20 52-week-high momentum": (lambda k: w_52wk(close, mem, me, k), 50, (25, 100), "return"),
        "21 Same-month seasonality": (lambda k: w_season(close, mem, me, k), 50, (25, 100), "return"),
    }
    eqs = {"SPY buy and hold": b.run(close, close, b.w_buy_hold(close), "close")}
    eq2, weights = {}, {}
    for n, (f, k, _, _) in specs.items():
        weights[n] = f(k)
        eqs[n] = b.run(close, close, weights[n], "close")
        eq2[n] = b.run(close, close, weights[n], "close", 2.0)
    s0 = max(e.index[0] for e in eqs.values())
    end = idx[-1]
    split = r4.SPLIT
    st = lambda e, x, y: b.stats(b.rebase(e, x, y), cash)
    ins = {n: st(e, s0, split - pd.Timedelta(days=1)) for n, e in eqs.items()}
    oos = {n: st(e, split, end) for n, e in eqs.items()}
    pd.set_option("display.width", 220)
    for nm, t in [("In-sample", ins), ("Out-of-sample", oos)]:
        print(f"\n== {nm} ==\n" + pd.DataFrame(t).T.round(2).to_string())
    yearly = pd.DataFrame({n: b.rebase(e, s0, end).resample("YE").last().pct_change() * 100
                           for n, e in eqs.items()}).iloc[1:].round(1)
    print("\n== Calendar-year returns % ==\n" + yearly.to_string())

    spy_n = "SPY buy and hold"
    spy_r = b.rebase(eqs[spy_n], split, end).pct_change()
    prev = []
    for f in ("equity_curves.csv", "equity_curves_run2.csv", "equity_curves_run4.csv"):
        e = pd.read_csv(os.path.join(BT, f), index_col=0, parse_dates=True)
        prev += [b.rebase(e[c].dropna(), split, end).pct_change() - spy_r for c in e if c != spy_n]
    ex = {n: (b.rebase(eqs[n], split, end).pct_change() - spy_r).dropna() for n in specs}
    srs = [x.mean() / x.std() for x in prev + list(ex.values())]
    assert len(srs) == N_TRIALS - 1, len(srs)
    for n, (f, k, nbk, claim) in specs.items():
        o, i, o2 = oos[n], ins[n], st(eq2[n], split, end)
        d = dsr(ex[n], srs, N_TRIALS)
        p = sharpe_diff_p(b.rebase(eqs[n], split, end).pct_change(), spy_r)
        nb = {kk: st(b.run(close, close, f(kk), "close"), split, end)["Sharpe"] for kk in nbk}
        luck = (d >= 0.95) if claim == "return" else (p < 0.05 / N_TRIALS)
        tests = [
            ("OOS Sharpe >= 0.5 and >= SPY", o["Sharpe"] >= 0.5 and o["Sharpe"] >= oos[spy_n]["Sharpe"]),
            ("OOS max DD smaller than SPY", o["MaxDD %"] > oos[spy_n]["MaxDD %"]),
            ("OOS 2x-cost Sharpe >= 0.3", o2["Sharpe"] >= 0.3),
            ("In-sample Sharpe > 0 and > SPY", i["Sharpe"] > 0 and i["Sharpe"] > ins[spy_n]["Sharpe"]),
            (">= 60% positive years", (yearly[n] > 0).mean() >= 0.6),
            ("Luck test (" + ("deflated Sharpe" if claim == "return" else "Sharpe-difference p") + ")", luck),
            ("Neighbors keep 70% of Sharpe", all(v >= 0.7 * o["Sharpe"] for v in nb.values())),
        ]
        failed = [t for t, ok in tests if not ok]
        print(f"\n{n} [{claim}]: 2x-cost Sharpe {o2['Sharpe']:.2f}, DSR {d:.3f}, "
              f"Sharpe-diff p {p:.4f} (bar {0.05 / N_TRIALS:.4f}), neighbors {nb}, "
              f"turnover {eqs[n].attrs['turnover']:.1f}x/yr")
        print("   ", "PASS" if not failed else "fail: " + "; ".join(failed))
    pd.DataFrame({k: b.rebase(e, s0, end) for k, e in eqs.items() if k != spy_n}).to_csv(
        os.path.join(BT, "equity_curves_run5.csv"))


if __name__ == "__main__":
    main()
