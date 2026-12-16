"""Runs 44-46 (trials #67-#69): Halloween effect, low accruals, unlevered risk parity
(docs/EDGES.md, runs 44-46).
  python edges/run44.py > backtest/results_run44.txt
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "bigcap"))
from run12 import b, stats, vol_matched, sharpe_diff_p   # noqa: E402
from run24 import yahoo                                 # noqa: E402
from run32 import mstats                                # noqa: E402
import run6                                             # noqa: E402

N_TRIALS, COST = 69, 0.0007
TRAIN, TEST = ("2020-01-01", "2022-12-31"), "2023-01-01"


def judge(name, rets, main, spy, cash, hist, daily=True):
    """Owner's full rule on a dict of return series (main + neighbors) against SPY."""
    st_ = stats if daily else mstats
    ann = 252 if daily else 12
    v = {}
    for wname, (a, z) in {f"history {hist[0][:4]}-{hist[1][:4]} (not gated)": hist, "train 2020-2022": TRAIN,
                          "test 2023 on": (TEST, str(spy.index[-1].date()))}.items():
        rows = {"SPY buy and hold": st_(spy[a:z], cash)}
        for k, r in rets.items():
            if r[a:z].dropna().shape[0] < 20:
                continue                                     # no data in this window (run 57 fix)
            st = st_(r[a:z], cash)
            s_ = spy[a:z].dropna()
            kk = (st["Vol %"] / 100) / (s_.std() * np.sqrt(ann))
            st["SPY same vol MaxDD %"] = st_(kk * s_ + (1 - kk) * cash.reindex(s_.index), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (s_ - cash.reindex(s_.index)).dropna())
            rows[k] = st
            v.setdefault(k, {})[wname] = st
        print(f"\n== {name}: {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    T, m_ = "test 2023 on", v[main]
    checks = [("test Sharpe above SPY", m_[T]["Sharpe - SPY"] > 0),
              ("test MaxDD smaller than SPY at same vol", m_[T]["MaxDD %"] > m_[T]["SPY same vol MaxDD %"]),
              ("train Sharpe not below SPY", m_["train 2020-2022"]["Sharpe - SPY"] >= 0)]
    checks += [(f"{k} same sign", np.sign(v[k][T]["Sharpe - SPY"]) == np.sign(m_[T]["Sharpe - SPY"])) for k in rets if k != main]
    print(f"\n{name}: {'PASS' if all(ok for _, ok in checks) else 'KILL'}; test p {m_[T]['p (Sharpe > SPY)']:.4f} "
          f"(multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


def seasonal(px, cash, months_in):
    """Hold px in months_in (calendar months), cash otherwise; switch at month-end closes."""
    r = px.pct_change()
    idx = px.index
    me = pd.Series(idx, index=idx).groupby([idx.year, idx.month]).max()
    inm = pd.Series(False, idx)
    for d in idx:
        inm[d] = d.month in months_in
    # position on day t is decided at the previous month end: in the market during months in months_in
    pos = inm.astype(float)
    out = pos * r + (1 - pos) * cash
    sw = pos.diff().abs().fillna(0)
    return out - sw * COST


def halloween(spy, cash):
    print("#" * 30 + " run 44: Halloween effect (#67) " + "#" * 30)
    rules = {"#67 in Nov-Apr": [11, 12, 1, 2, 3, 4], "neighbor in Nov-May": [11, 12, 1, 2, 3, 4, 5],
             "neighbor in Oct-Apr": [10, 11, 12, 1, 2, 3, 4]}
    px = (1 + spy.fillna(0)).cumprod()
    rets = {k: seasonal(px, cash, m) for k, m in rules.items()}
    g = b._yahoo_chart("^GSPC")["Close"]
    irx = b._yahoo_chart("^IRX")["Close"].reindex(g.index).ffill()
    gc = (irx / 100 / 252).fillna(0)
    gi = g.index[(g.index >= "1960-01-01") & (g.index <= "2019-12-31")]
    gr = {k: seasonal(g.reindex(gi), gc.reindex(gi), m) for k, m in rules.items()}
    rows = {"^GSPC buy and hold (price only)": stats(g.reindex(gi).pct_change(), gc)}
    rows.update({k: stats(r, gc) for k, r in gr.items()})
    print("== long history ^GSPC price returns + T-bills, 1960-2019 (not gated) ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    judge("67 Halloween", rets, "#67 in Nov-Apr", spy, cash, ("1994-01-01", "2019-12-31"))


def accruals():
    print("\n" + "#" * 30 + " run 45: low accruals (#68) " + "#" * 30)
    t = run6.section("Portfolios_Formed_on_AC.csv", "Value Weighted Returns -- Monthly")
    mkt, rf = run6.factors()
    rets = {"#68 lowest accrual quintile": t["Lo 20"] - 0.003 / 12, "neighbor lowest decile": t["Lo 10"] - 0.003 / 12,
            "neighbor lowest two quintiles": (t["Lo 20"] + t["Qnt 2"]) / 2 - 0.003 / 12}
    rows = {"French market": mstats(mkt["1963-07-01":"2019-12-31"], rf)}
    rows.update({k: mstats(r["1963-07-01":"2019-12-31"], rf) for k, r in rets.items()})
    print("== long history 1963-2019 vs French market (not gated) ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    m = rets["#68 lowest accrual quintile"]["1963-07-01":"2019-12-31"]
    print(f"p (Sharpe > market) {sharpe_diff_p((m - rf.reindex(m.index)).dropna(), (mkt['1963-07-01':'2019-12-31'] - rf['1963-07-01':'2019-12-31']).dropna()):.4f}")
    spy = yahoo("SPY").resample("ME").last().pct_change().dropna()
    end = min(t.index[-1], spy.index[-1])
    spy = spy[:end]
    rets = {k: r[:end] for k, r in rets.items()}
    judge("68 low accruals (monthly)", rets, "#68 lowest accrual quintile", spy, rf, ("1994-01-01", "2019-12-31"), daily=False)


def risk_parity(cash_all):
    print("\n" + "#" * 30 + " run 46: unlevered risk parity (#69) " + "#" * 30)
    P = pd.DataFrame({t: yahoo(t) for t in ["SPY", "TLT", "GLD"]}).dropna()
    idx = P.index
    R = P.pct_change()
    cash = cash_all.reindex(idx).fillna(0)
    me = pd.DatetimeIndex(pd.Series(idx, index=idx).groupby([idx.year, idx.month]).max().values)
    rets = {}
    for k, win in {"#69 60-day volatility": 60, "neighbor 20-day volatility": 20, "neighbor 120-day volatility": 120}.items():
        vol = R.rolling(win).std()
        r, prev = pd.Series(np.nan, idx), pd.Series(0.0, P.columns)
        for i, d in enumerate(me[:-1]):
            if vol.loc[d].isna().any():
                continue
            w = 1 / vol.loc[d]
            w = w / w.sum()
            seg = P.loc[d:me[i + 1]]
            path = (seg / seg.iloc[0]).mul(w, axis=1).sum(axis=1)
            rr = path.pct_change().iloc[1:]
            rr.iloc[0] -= COST * (w - prev).abs().sum()
            r.loc[rr.index] = rr.values
            drift = (seg.iloc[-1] / seg.iloc[0]) * w
            prev = drift / drift.sum()
        rets[k] = r
    first = rets["#69 60-day volatility"].first_valid_index()
    print(f"first day: {first.date()}")
    judge("69 risk parity", rets, "#69 60-day volatility", R["SPY"], cash, ("2005-06-01", "2019-12-31"))


def main():
    pd.set_option("display.width", 250)
    px = b._yahoo_chart("SPY")["Close"]
    irx = b._yahoo_chart("^IRX")["Close"].reindex(px.index).ffill()
    cash = (irx / 100 / 252).fillna(0)
    halloween(px.pct_change(), cash)
    accruals()
    risk_parity(cash)


if __name__ == "__main__":
    main()
