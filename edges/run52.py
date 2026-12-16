"""Runs 52-53 (trials #75-#76): weekly reversal in S&P 500 stocks; country momentum
(docs/EDGES.md, runs 52-53).
  python edges/run52.py > backtest/results_run52.txt
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run12 import r4, b     # noqa: E402
from run24 import yahoo     # noqa: E402
from run44 import judge     # noqa: E402
from run49 import clean     # noqa: E402
import run44                # noqa: E402

run44.N_TRIALS = 76
COST = 0.0007


def basket_returns(P, picks, dates, idx, cash):
    """Equal-weight buy-and-hold between consecutive rebalance dates; cost on turnover."""
    r, prev = pd.Series(np.nan, idx), set()
    for i, d in enumerate(dates):
        names = picks[d]
        end = dates[i + 1] if i + 1 < len(dates) else idx[-1]
        if not names:
            seg = cash.loc[d:end].iloc[1:]
            r.loc[seg.index] = seg.values
            prev = set()
            continue
        seg = P.loc[d:end, names].ffill()
        path = (seg / seg.iloc[0]).mean(axis=1)
        rr = path.pct_change().iloc[1:]
        turnover = len(set(names) ^ prev) / len(names)
        if len(rr):
            rr.iloc[0] -= COST * turnover
            r.loc[rr.index] = rr.values
        prev = set(names)
    return r


def reversal():
    print("#" * 30 + " run 52: weekly reversal, S&P 500 (#75) " + "#" * 30)
    mem = pd.read_csv(f"{r4.D}/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
    A_all, R_all, _ = r4.load_prices()
    spy = b._yahoo_chart("SPY")["Close"]
    idx = spy.index[spy.index >= "2002-06-01"]
    A0, R0, A = clean(A_all, R_all, idx)
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    wk = pd.Series(idx, index=idx).groupby(idx.to_period("W-FRI")).max()
    fri = pd.DatetimeIndex([d for d in wk.values if d < idx[-1]])
    past = A0 / A0.shift(5) - 1
    rets = {}
    sizes = {"#75 50 biggest losers": 50, "neighbor 25": 25, "neighbor 100": 100}
    mcache = {}
    for d in fri:
        mcache[d] = [t for t in r4.members_at(mem, d) if t in past.columns and pd.notna(past.at[d, t])]
    for k, n in sizes.items():
        picks = {d: list(past.loc[d, mcache[d]].sort_values().index[:n]) for d in fri}
        rets[k] = basket_returns(A, picks, list(fri), idx, cash)
    judge("75 weekly reversal", rets, "#75 50 biggest losers", spy.reindex(idx).pct_change(), cash, ("2003-01-01", "2019-12-31"))


def country():
    print("\n" + "#" * 30 + " run 53: country momentum (#76) " + "#" * 30)
    T = ["SPY", "EWA", "EWC", "EWD", "EWG", "EWH", "EWI", "EWJ", "EWK", "EWL", "EWM", "EWN", "EWO", "EWP",
         "EWQ", "EWS", "EWU", "EWW", "EWY", "EWZ", "EWT", "EZA"]
    P = pd.DataFrame({t: yahoo(t) for t in T}).sort_index()
    idx = P.index[P.index >= "1996-04-01"]
    P = P.reindex(idx)
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    me = pd.DatetimeIndex([d for d in pd.Series(idx, index=idx).groupby([idx.year, idx.month]).max().values if d < idx[-1]])
    mc = P.loc[me]
    rets = {}
    for k, (L, top) in {"#76 12-1 months, top 3": (12, 3), "neighbor 6-1 months, top 3": (6, 3), "neighbor 12-1 months, top 5": (12, 5)}.items():
        picks = {}
        for i, d in enumerate(me):
            if i < 13:
                picks[d] = []
                continue
            ok = mc.iloc[i - 13].notna() & mc.iloc[i].notna()
            sig = (mc.iloc[i - 1] / mc.iloc[i - L - 1] - 1)[ok].dropna()
            picks[d] = list(sig.sort_values(ascending=False).index[:top]) if len(sig) >= 10 else []
        first = next(d for d in me if picks[d])
        dates = [d for d in me if d >= first]
        rets[k] = basket_returns(P, picks, dates, idx, cash)
        if k.startswith("#76"):
            cnt = pd.Series([t for d in dates if d >= pd.Timestamp("2019-12-31") for t in picks[d]]).value_counts()
            print(f"first formation {first.date()}; months held since 2020: " + ", ".join(f"{t} {c}" for t, c in cnt.head(10).items()))
    judge("76 country momentum", rets, "#76 12-1 months, top 3", P["SPY"].pct_change(), cash, ("1998-01-01", "2019-12-31"))


def main():
    pd.set_option("display.width", 250)
    reversal()
    country()


if __name__ == "__main__":
    main()
