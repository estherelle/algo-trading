"""Run 42 (trial #65): industry return seasonality with Select Sector SPDR ETFs (docs/EDGES.md, run 42).
  python edges/run42.py > backtest/results_run42.txt
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "bigcap"))
from run12 import b, stats, vol_matched, sharpe_diff_p   # noqa: E402
from run24 import yahoo                                 # noqa: E402
import run6                                             # noqa: E402

N_TRIALS, COST = 65, 0.0007
TRAIN, TEST, HIST = ("2020-01-01", "2022-12-31"), "2023-01-01", ("2009-01-01", "2019-12-31")
ETFS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY", "XLRE", "XLC"]
TOPS = {"#65 top 3": 3, "neighbor top 2": 2, "neighbor top 4": 4}
MAIN = "#65 top 3"


def seasonal_signal(mret, i, min_obs, max_years):
    """Average return in the calendar month of row i+1 over up to max_years previous same months."""
    nxt = mret.index[i] + pd.offsets.MonthEnd(1)
    past = mret.loc[:mret.index[i]]
    same = past[past.index.month == nxt.month].tail(max_years)
    n = same.notna().sum()
    return same.mean()[n >= min_obs]


def etf_test():
    P = pd.DataFrame({t: yahoo(t) for t in ETFS + ["SPY"]}).sort_index()
    idx = P.index[P.index >= "1998-12-01"]
    P = P.reindex(idx)
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy = P["SPY"].pct_change()
    me = pd.Series(idx, index=idx).groupby([idx.year, idx.month]).max().values
    me = pd.DatetimeIndex([d for d in me if d < idx[-1]])
    mclose = P[ETFS].loc[me]
    mret = mclose.pct_change()
    mret.index = mret.index + pd.offsets.MonthEnd(0)
    rets, held = {}, {}
    for k, top in TOPS.items():
        r, prev = pd.Series(np.nan, idx), []
        held[k] = {}
        for i, d in enumerate(me):
            sig = seasonal_signal(mret, i, 10, 20)
            names = list(sig.sort_values(ascending=False).index[:top]) if len(sig) >= top else []
            held[k][d] = names
            if not names:
                continue
            end = me[i + 1] if i + 1 < len(me) else idx[-1]
            seg = P.loc[d:end, names]
            path = (seg / seg.iloc[0]).mean(axis=1)
            rr = path.pct_change().iloc[1:]
            turnover = len(set(names) ^ set(prev)) / top
            rr.iloc[0] -= COST * turnover
            r.loc[rr.index] = rr.values
            prev = names
        rets[k] = r
    return idx, spy, cash, rets, held


def french_history():
    ind = run6.section("12_Industry_Portfolios.csv", "Average Value Weighted Returns -- Monthly")
    mkt, rf = run6.factors()
    ind = ind.loc[:"2019-12-31"]
    out = {}
    for k, top in TOPS.items():
        r, prev = pd.Series(np.nan, ind.index), []
        for i in range(len(ind) - 1):
            sig = seasonal_signal(ind, i, 20, 20)
            if len(sig) < len(ind.columns):
                continue
            names = list(sig.sort_values(ascending=False).index[:top])
            turnover = len(set(names) ^ set(prev)) / top
            r.iloc[i + 1] = ind.iloc[i + 1][names].mean() - COST * turnover
            prev = names
        out[k] = r.dropna()
    return out, mkt, rf


def main():
    pd.set_option("display.width", 250)
    hist, mkt, rf = french_history()
    a = max(r.index[0] for r in hist.values())
    rows = {"French market": run6.stats(mkt[a:"2019-12-31"], rf)}
    for k, r in hist.items():
        rows[k] = run6.stats(r[a:], rf)
    print(f"== long history, French 12 value-weighted industries, 20-year same-month average, {a.date()} to 2019-12 (not gated) ==")
    print(pd.DataFrame(rows).T.round(3).to_string())
    m = hist[MAIN][a:]
    print(f"p (Sharpe > market) {sharpe_diff_p((m - rf.reindex(m.index)).dropna(), (mkt[a:'2019-12-31'] - rf[a:'2019-12-31']).dropna()):.4f}")

    idx, spy, cash, rets, held = etf_test()
    first = min(d for d, n in held[MAIN].items() if n)
    print(f"\nfirst ETF formation: {first.date()}")
    v = {}
    for wname, (a_, z) in {"ETF history 2009-2019 (not gated)": HIST, "train 2020-2022": TRAIN,
                           "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        a_ = max(pd.Timestamp(a_), first + pd.Timedelta(days=1))
        rows = {"SPY buy and hold": stats(spy[a_:z], cash)}
        for k, r in rets.items():
            st = stats(r[a_:z], cash)
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a_:z].dropna(), cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a_:z] - cash[a_:z]).dropna(), (spy[a_:z] - cash[a_:z]).dropna())
            rows[k] = st
            v.setdefault(k, {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    counts = pd.Series([t for d, n in held[MAIN].items() if d >= pd.Timestamp("2019-12-31") for t in n]).value_counts()
    print("\nmonths held since 2020 (main rule): " + ", ".join(f"{t} {c}" for t, c in counts.items()))
    T, m_ = "test 2023 on", v[MAIN]
    checks = [("test Sharpe above SPY", m_[T]["Sharpe - SPY"] > 0),
              ("test MaxDD smaller than SPY at same vol", m_[T]["MaxDD %"] > m_[T]["SPY same vol MaxDD %"]),
              ("train Sharpe not below SPY", m_["train 2020-2022"]["Sharpe - SPY"] >= 0)]
    checks += [(f"{k} same sign", np.sign(v[k][T]["Sharpe - SPY"]) == np.sign(m_[T]["Sharpe - SPY"])) for k in TOPS if k.startswith("neighbor")]
    print(f"\n65 industry seasonality: {'PASS' if all(ok for _, ok in checks) else 'KILL'}; test p {m_[T]['p (Sharpe > SPY)']:.4f} "
          f"(multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
