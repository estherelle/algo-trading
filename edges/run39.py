"""Run 39 (trial #62): industry momentum with Select Sector SPDR ETFs (docs/EDGES.md, run 39).
  python edges/run39.py > backtest/results_run39.txt
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "bigcap"))
from run12 import b, stats, vol_matched, sharpe_diff_p   # noqa: E402
from run24 import yahoo                                 # noqa: E402
import run6                                             # noqa: E402

N_TRIALS, COST, TOP = 62, 0.0007, 3
TRAIN, TEST = ("2020-01-01", "2022-12-31"), "2023-01-01"
ETFS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY", "XLRE", "XLC"]
LOOK = {"#62 6-month lookback": 6, "neighbor 3-month lookback": 3, "neighbor 12-month lookback": 12}
MAIN = "#62 6-month lookback"


def picks_at(mclose, d, months):
    """Top 3 by total return over the past `months` month ends; needs max(6, months) months of history."""
    i = mclose.index.get_loc(d)
    need = max(6, months)
    if i < need:
        return []
    past = mclose.iloc[i - months]
    hist = mclose.iloc[i - need]
    ret = (mclose.iloc[i] / past - 1)[hist.notna() & mclose.iloc[i].notna()]
    return list(ret.dropna().sort_values(ascending=False).index[:TOP])


def etf_test():
    P = pd.DataFrame({t: yahoo(t) for t in ETFS + ["SPY"]}).sort_index()
    idx = P.index[P.index >= "1999-01-01"]
    P = P.reindex(idx)
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy = P["SPY"].pct_change()
    me = pd.Series(idx, index=idx).groupby([idx.year, idx.month]).max().values
    me = pd.DatetimeIndex([d for d in me if d < idx[-1]])
    mclose = P[ETFS].loc[me]
    rets, held = {}, {}
    for k, L in LOOK.items():
        r, prev = pd.Series(np.nan, idx), []
        held[k] = {}
        for i, d in enumerate(me):
            names = picks_at(mclose, d, L)
            held[k][d] = names
            if not names:
                continue
            end = me[i + 1] if i + 1 < len(me) else idx[-1]
            seg = P.loc[d:end, names]
            path = (seg / seg.iloc[0]).mean(axis=1)
            rr = path.pct_change().iloc[1:]
            turnover = len(set(names) ^ set(prev)) / TOP
            rr.iloc[0] -= COST * turnover
            r.loc[rr.index] = rr.values
            prev = names
        rets[k] = r
    return idx, spy, cash, rets, held


def french_history():
    ind = run6.section("12_Industry_Portfolios.csv", "Average Value Weighted Returns -- Monthly")
    mkt, rf = run6.factors()
    ind = ind.loc[:"2019-12-31"]
    lvl = (1 + ind).cumprod()
    out = {}
    for k, L in LOOK.items():
        r, prev = pd.Series(np.nan, ind.index), []
        for i in range(max(6, L), len(ind) - 1):
            ret = lvl.iloc[i] / lvl.iloc[i - L] - 1
            names = list(ret.sort_values(ascending=False).index[:TOP])
            turnover = len(set(names) ^ set(prev)) / TOP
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
    print(f"== long history, French 12 value-weighted industries, top 3, {a.date()} to 2019-12 (not gated) ==")
    print(pd.DataFrame(rows).T.round(3).to_string())
    m = hist[MAIN][a:]
    print(f"p (Sharpe > market) {sharpe_diff_p((m - rf.reindex(m.index)).dropna(), (mkt[a:'2019-12-31'] - rf[a:'2019-12-31']).dropna()):.4f}")

    idx, spy, cash, rets, held = etf_test()
    v = {}
    for wname, (a_, z) in {"ETF history 1999-2019 (not gated)": ("1999-07-01", "2019-12-31"), "train 2020-2022": TRAIN,
                           "test 2023 on": (TEST, str(idx[-1].date()))}.items():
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
    checks += [(f"{k} same sign", np.sign(v[k][T]["Sharpe - SPY"]) == np.sign(m_[T]["Sharpe - SPY"])) for k in LOOK if k.startswith("neighbor")]
    print(f"\n62 sector momentum: {'PASS' if all(ok for _, ok in checks) else 'KILL'}; test p {m_[T]['p (Sharpe > SPY)']:.4f} "
          f"(multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
