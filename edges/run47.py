"""Runs 47-48 (trials #70-#71): S&P 500 deletions; spin-off ETF (docs/EDGES.md, runs 47-48).
  python edges/run47.py > backtest/results_run47.txt
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run12 import r4, b, stats, sharpe_diff_p   # noqa: E402
from run24 import yahoo                        # noqa: E402
from run44 import judge                        # noqa: E402
import run44                                   # noqa: E402

run44.N_TRIALS = 71
COST = 0.0025
HOLDS = {"#70 hold 12 months": 252, "neighbor hold 6 months": 126, "neighbor hold 24 months": 504}
MAIN = "#70 hold 12 months"


def deletions():
    print("#" * 30 + " run 47: S&P 500 deletions (#70) " + "#" * 30)
    mem = pd.read_csv(f"{r4.D}/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
    A0, R0, _ = r4.load_prices()
    ren = r4.renames(set(A0.columns))
    spy = b._yahoo_chart("SPY")["Close"]
    idx = spy.index[spy.index >= "2002-01-01"]
    A0, R0 = A0.reindex(idx), R0.reindex(idx)
    cut = 0
    for t in A0.columns:                                  # amendment 1: cut series at gaps > 20 days
        v = A0[t].notna().values
        pos = np.flatnonzero(v)
        if len(pos) < 2:
            continue
        gaps = np.flatnonzero(np.diff(pos) > 21)
        if len(gaps):
            stop = idx[pos[gaps[0]]]
            A0.loc[A0.index > stop, t] = np.nan
            R0.loc[R0.index > stop, t] = np.nan
            cut += 1
    print(f"price series cut at a gap of more than 20 trading days: {cut}")
    if "--under1" in sys.argv:                            # amendment 2 (sensitivity only)
        n1 = 0
        for t in R0.columns:
            low = R0[t] < 1
            if low.any():
                stop = low.idxmax()
                A0.loc[A0.index > stop, t] = np.nan
                R0.loc[R0.index > stop, t] = np.nan
                n1 += 1
        print(f"sensitivity: series cut at the first close under $1: {n1}")
    A = r4.apply_delisting(A0, R0, idx[-1])
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    ev, skipped = [], {"rename": 0, "no price next day": 0, "same price as an added ticker": 0}
    for r in mem.dropna(subset=["end_date"]).itertuples():
        if r.end_date < pd.Timestamp("2002-01-01") or r.end_date >= idx[-1]:
            continue
        if r.ticker in ren:
            skipped["rename"] += 1
            continue
        j = idx.searchsorted(r.end_date, side="right")
        if j >= len(idx) or r.ticker not in A0.columns or pd.isna(A0.iat[j, A0.columns.get_loc(r.ticker)]):
            skipped["no price next day"] += 1
            continue
        d = idx[j]
        added = mem[(mem.start_date - r.end_date).abs() <= pd.Timedelta(days=3)].ticker
        px = R0.at[d, r.ticker]
        if any(t in R0.columns and t != r.ticker and abs(R0.at[d, t] / px - 1) < 0.005 for t in added if pd.notna(R0.at[d, t] if t in R0.columns else np.nan)):
            skipped["same price as an added ticker"] += 1
            continue
        ev.append((d, r.ticker))
    ev = pd.DataFrame(ev, columns=["entry", "ticker"]).sort_values("entry")
    print(f"deletion events with a price the day after removal, 2002 on: {len(ev)}; skipped: {skipped}")
    print("per year: " + ", ".join(f"{y} {n}" for y, n in ev.entry.dt.year.value_counts().sort_index().items()))
    R = A.pct_change().replace([np.inf, -np.inf], np.nan).fillna(0).clip(lower=-1.0)
    rets = {}
    for k, H in HOLDS.items():
        opens = {}                                        # day index -> list of (ticker, exit index)
        evs = [(idx.get_loc(e.entry), e.ticker) for e in ev.itertuples()]
        event_days = set(i for i, _ in evs) | set(i + H for i, _ in evs)
        hold, open_pos = {}, []                           # ticker -> value; list of (ticker, exit index)
        cash_v, out, nheld = 1.0, np.zeros(len(idx)), []
        for i in range(len(idx)):
            before = cash_v + sum(hold.values())
            for t in hold:
                hold[t] *= 1 + R.iat[i, R.columns.get_loc(t)]
            cash_v *= 1 + cash.iat[i]
            after = cash_v + sum(hold.values())
            out[i] = after / before - 1 if before > 0 else 0.0
            if i in event_days:
                open_pos = [(t, x) for t, x in open_pos if x > i] + [(t, i + H) for j, t in evs if j == i]
                names = sorted(set(t for t, _ in open_pos))
                total = after
                new = {t: total / len(names) for t in names} if names else {}
                turnover = sum(abs(new.get(t, 0) - hold.get(t, 0)) for t in set(new) | set(hold))
                total -= turnover * COST
                hold = {t: total / len(names) for t in names} if names else {}
                cash_v = 0.0 if names else total
                out[i] = (cash_v + sum(hold.values())) / before - 1 if before > 0 else 0.0
            nheld.append(len(hold))
        rets[k] = pd.Series(out, idx)
        nh = pd.Series(nheld, idx)
        print(f"{k}: stocks held, median {int(nh[nh > 0].median())}, days with none {int((nh == 0).sum())}")
    judge("70 S&P 500 deletions", rets, MAIN, spy.reindex(idx).pct_change(), cash, ("2003-01-01", "2019-12-31"))


def spinoff_etf():
    print("\n" + "#" * 30 + " run 48: spin-off ETF CSD (#71) " + "#" * 30)
    P = pd.DataFrame({t: yahoo(t) for t in ["CSD", "SPY"]}).dropna()
    idx = P.index
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    R = P.pct_change()
    print(f"CSD from {idx[0].date()}")
    rets = {"#71 CSD": R["CSD"]}
    judge("71 spin-off ETF", rets, "#71 CSD", R["SPY"], cash, ("2007-01-01", "2019-12-31"))
    h = ("2007-01-01", "2019-12-31")
    a, s_ = stats(R["CSD"][h[0]:h[1]], cash), stats(R["SPY"][h[0]:h[1]], cash)
    print(f"    {'pass' if a['Sharpe'] >= s_['Sharpe'] else 'FAIL'}  2007-2019 Sharpe not below SPY (gate in place of neighbors): "
          f"{a['Sharpe']:.3f} vs {s_['Sharpe']:.3f}")


def main():
    pd.set_option("display.width", 250)
    deletions()
    if "--under1" not in sys.argv:
        spinoff_etf()


if __name__ == "__main__":
    main()
