"""Runs 49-50 (trials #72-#73): dividend initiations; post-split drift (docs/EDGES.md, runs 49-50).
  python edges/run49.py --initiations > backtest/results_run49.txt
  python edges/splits_fetch.py && python edges/run49.py --splits > backtest/results_run50.txt
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run12 import r4, b   # noqa: E402
from run44 import judge   # noqa: E402
import run44, run15       # noqa: E402

run44.N_TRIALS = 74
COST = 0.0025
HOLDS = {"hold 12 months": 252, "neighbor hold 6 months": 126, "neighbor hold 24 months": 504}
SPLITS = os.path.join(HERE, "..", "data", "splits")


def load():
    A4, R4, src = r4.load_prices()
    A15, R15, _, tick = run15.prices()
    U = run15.universe(R15, tick)
    extra = [t for t in A15.columns if t not in A4.columns]
    A = pd.concat([A4, A15[extra]], axis=1).sort_index()
    R = pd.concat([R4, R15[extra]], axis=1).sort_index().reindex_like(A)
    return A, R, src, U


def clean(A0, R0, idx):
    """Run 47 data rules: cut at gaps > 20 trading days, then run 4's delisting rule."""
    A0, R0 = A0.reindex(idx).copy(), R0.reindex(idx).copy()
    for t in A0.columns:
        pos = np.flatnonzero(A0[t].notna().values)
        if len(pos) < 2:
            continue
        gaps = np.flatnonzero(np.diff(pos) > 21)
        if len(gaps):
            stop = idx[pos[gaps[0]]]
            A0.loc[A0.index > stop, t] = np.nan
            R0.loc[R0.index > stop, t] = np.nan
    return A0, R0, r4.apply_delisting(A0, R0, idx[-1])


def portfolio(ev, A, idx, cash, H):
    """Equal weight over open positions, rebalanced only at entries and exits (run 47 amendment 1)."""
    R = A.pct_change().replace([np.inf, -np.inf], np.nan).fillna(0).clip(lower=-1.0)
    evs = [(idx.get_loc(e.entry), e.ticker) for e in ev.itertuples()]
    starts = {}
    for i, t in evs:
        starts.setdefault(i, []).append(t)
    event_days = set(starts) | set(i + H for i, _ in evs)
    hold, open_pos, cash_v, out, nheld = {}, [], 1.0, np.zeros(len(idx)), []
    col = {t: R.columns.get_loc(t) for t in set(ev.ticker)}
    for i in range(len(idx)):
        before = cash_v + sum(hold.values())
        for t in hold:
            hold[t] *= 1 + R.iat[i, col[t]]
        cash_v *= 1 + cash.iat[i]
        after = cash_v + sum(hold.values())
        out[i] = after / before - 1 if before > 0 else 0.0
        if i in event_days:
            open_pos = [(t, x) for t, x in open_pos if x > i] + [(t, i + H) for t in starts.get(i, [])]
            names = sorted(set(t for t, _ in open_pos))
            new = {t: after / len(names) for t in names} if names else {}
            turnover = sum(abs(new.get(t, 0) - hold.get(t, 0)) for t in set(new) | set(hold))
            total = after - turnover * COST
            hold = {t: total / len(names) for t in names} if names else {}
            cash_v = 0.0 if names else total
            out[i] = (cash_v + sum(hold.values())) / before - 1 if before > 0 else 0.0
        nheld.append(len(hold))
    return pd.Series(out, idx), pd.Series(nheld, idx)


def initiation_dates(A, R):
    q = (A / R).replace([np.inf, -np.inf], np.nan)
    step = q / q.ffill().shift(1) - 1
    ex = (step > 0.0002) & (step < 0.15)
    out = {}
    for t in A.columns:
        d = ex.index[ex[t].values]
        if not len(d):
            continue
        first = A[t].first_valid_index()
        prev = pd.Series(d).shift(1)
        ok = [x for x, p in zip(d, prev) if (pd.isna(p) or (x - p).days > 730) and (x - first).days >= 730]
        if ok:
            out[t] = ok
    return out


def split_dates(src, A):
    out = {}
    for t in A.columns:
        rows = []
        if src.get(t) == "tiingo":
            p = f"{r4.D}/tiingo/{t}.csv"
            if os.path.exists(p):
                df = pd.read_csv(p, usecols=["date", "splitFactor"], parse_dates=["date"])
                df["date"] = df.date.dt.tz_localize(None) if df.date.dt.tz is not None else df.date
                rows = [(r.date.normalize(), r.splitFactor) for r in df.itertuples() if r.splitFactor >= 1.25]
        else:
            p = f"{SPLITS}/{t.replace('.', '-')}.csv"
            if not os.path.exists(p):
                p = f"{SPLITS}/{t}.csv"
            if os.path.exists(p) and os.path.getsize(p) > 0:
                df = pd.read_csv(p, parse_dates=["date"])
                rows = [(r.date, r.ratio) for r in df.itertuples() if r.ratio >= 1.25]
        if rows:
            out[t] = [d for d, _ in rows]
    return out


def main():
    kind = "initiations" if "--initiations" in sys.argv else "splits"
    trial = {"initiations": "72 dividend initiations", "splits": "73 post-split drift"}[kind]
    print("#" * 30 + f" #{trial} " + "#" * 30)
    mem = pd.read_csv(f"{r4.D}/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
    A_all, R_all, src, U = load()
    dates = initiation_dates(A_all, R_all) if kind == "initiations" else split_dates(src, A_all)
    spy = b._yahoo_chart("SPY")["Close"]
    idx = spy.index[spy.index >= "2002-01-01"]
    A0, R0, A = clean(A_all, R_all, idx)
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    ev = []
    members = {}
    for t, ds in dates.items():
        for d in ds:
            if d < idx[0] or d >= idx[-1]:
                continue
            j = idx.searchsorted(d, side="right")                 # first trading day after the ex-date
            if j >= len(idx) or pd.isna(A0.iat[j, A0.columns.get_loc(t)]):
                continue
            yr = d.year
            if yr not in members:
                members[yr] = {}
            key = d.to_period("M")
            if key not in members[yr]:
                members[yr][key] = set(r4.members_at(mem, d))
            if t in members[yr][key] or run15.in_universe(U, t, d):
                ev.append((idx[j], t, "S&P 500" if t in members[yr][key] else "small/mid"))
    ev = pd.DataFrame(ev, columns=["entry", "ticker", "universe"]).drop_duplicates(["entry", "ticker"]).sort_values("entry")
    print(f"events: {len(ev)} ({ev.universe.value_counts().to_dict()})")
    print("per year: " + ", ".join(f"{y} {n}" for y, n in ev.entry.dt.year.value_counts().sort_index().items()))
    rets = {}
    for k, H in HOLDS.items():
        name = f"#{trial.split()[0]} {k}" if not k.startswith("neighbor") else k
        rets[name], nh = portfolio(ev, A, idx, cash, H)
        print(f"{name}: stocks held, median {int(nh[nh > 0].median())}, days with none {int((nh == 0).sum())}")
    main_name = f"#{trial.split()[0]} hold 12 months"
    pd.set_option("display.width", 250)
    judge(trial, rets, main_name, spy.reindex(idx).pct_change(), cash, ("2003-01-01", "2019-12-31"))


if __name__ == "__main__":
    main()
