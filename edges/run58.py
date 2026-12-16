"""Run 58 (trial #81): Russell 1000-to-2000 movers, proxy ranks (docs/EDGES.md, run 58).
  python edges/run58.py > backtest/results_run58.txt
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run12 import b        # noqa: E402
from run44 import judge    # noqa: E402
from run52 import basket_returns  # noqa: E402
import run15, run44, run52  # noqa: E402

run44.N_TRIALS = 81
run52.COST = 0.0025


def ranks(R, tick):
    sh = pd.read_csv(os.path.join(run15.ROOT, "data", "sec", "shares.csv"), parse_dates=["filed"]).dropna(subset=["val"])
    sh = sh[sh.cik.isin(tick)].sort_values("filed")
    out = {}
    for y in range(2018, 2027):
        days = R.index[(R.index.year == y) & (R.index.month == 5)]
        d = days[-1]
        s = sh[(sh.filed <= d) & (sh.filed > d - pd.Timedelta(days=400))].groupby("cik").val.last()
        px = R.loc[:d].iloc[-5:].ffill().iloc[-1]
        cap = pd.Series({tick[c]: v * px.get(tick[c], np.nan) for c, v in s.items()}).dropna()
        cap = cap[cap > 0].sort_values(ascending=False)
        out[y] = pd.Series(np.arange(1, len(cap) + 1), cap.index)
    return out


def main():
    pd.set_option("display.width", 250)
    A, R, _, tick = run15.prices()
    rk = ranks(R, tick)
    spy = b._yahoo_chart("SPY")["Close"]
    idx = spy.index[spy.index >= "2018-01-01"]
    A = A.reindex(idx)
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    rets = {}
    for k, months in {"#81 hold July-December": 6, "neighbor hold July-September": 3, "neighbor hold 12 months": 12}.items():
        dates, picks = [], {}
        for y in range(2019, 2027):
            cur, prev = rk[y], rk[y - 1]
            movers = [t for t, r in cur.items() if 1001 <= r <= 1250 and prev.get(t, 10 ** 6) <= 1000]
            june = idx[(idx.year == y) & (idx.month == 6)]
            if not len(june):
                continue
            d = june[-1]
            movers = [t for t in movers if t in A.columns and pd.notna(A.at[d, t])]
            endm = d + pd.DateOffset(months=months)
            ends = idx[idx <= endm + pd.offsets.MonthEnd(0)]
            e = ends[-1] if len(ends) else idx[-1]
            if k.startswith("#81"):
                print(f"{y}: {len(movers)} movers, held {d.date()} to {e.date()}")
            dates += [d, e]
            picks[d] = movers
            picks[e] = []
        dates = sorted(set(dates))
        picks = {d: picks.get(d, []) for d in dates}
        r = basket_returns(A, picks, dates, idx, cash)
        r = r.fillna(cash)
        rets[k] = r[dates[0]:]
    a = rets["#81 hold July-December"].index[0]
    judge("81 Russell movers", rets, "#81 hold July-December", spy.reindex(idx).pct_change()[a:], cash, (str(a.date()), "2019-12-31"))


if __name__ == "__main__":
    main()
