"""Runs 56-57 (trials #79-#80): FOMC cycle; aggregate short interest (docs/EDGES.md, runs 56-57).
  python edges/run56.py > backtest/results_run56.txt
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run12 import r4, b           # noqa: E402
from run44 import judge           # noqa: E402
from run54 import timed           # noqa: E402
from sec_8k import cik_map        # noqa: E402
import run10, run30, run44, run54  # noqa: E402

run44.N_TRIALS = 80
run54.COST = 0.0007
EVEN = [(-1, 3), (9, 13), (19, 23), (29, 33)]


def fomc(spy_r, cash):
    print("#" * 30 + " run 56: FOMC cycle (#79) " + "#" * 30)
    idx = spy_r.index
    dates = [d for d in run10.announcement_dates() if d <= idx[-1] + pd.Timedelta(days=60)]
    mi = sorted(set(idx.searchsorted(d) for d in dates if d >= idx[0]))      # index of each announcement day
    print(f"announcements used: {len(mi)}, {idx[mi[0]].date()} to {idx[min(mi[-1], len(idx) - 1)].date()}")
    rets = {}
    for k, sh in {"#79 even weeks": 0, "neighbor shifted 1 day earlier": -1, "neighbor shifted 1 day later": 1}.items():
        pos = pd.Series(0.0, idx)
        for j, m in enumerate(mi):
            for a, z in EVEN:
                lo, hi = m + a + sh, m + z + sh
                nxt = mi[j + 1] if j + 1 < len(mi) else None
                if nxt is not None:
                    hi = min(hi, nxt - 2 + sh)                           # stop before next cycle's day -1
                if a == -1:
                    continue
                pos.iloc[max(lo, 0):max(min(hi + 1, len(idx)), 0)] = 1.0
            d1 = m - 1 + sh                                              # day -1 and days 0-3 of this meeting
            pos.iloc[max(d1, 0):max(min(m + 3 + sh + 1, len(idx)), 0)] = 1.0
        rets[k] = timed(spy_r, cash, pos)[idx[mi[0]]:]
        if k.startswith("#79"):
            p = pos[idx[mi[0]]:]
            print(f"share of days held {p.mean():.0%}; switches a year {p.diff().abs().sum() / (len(p) / 252):.0f}")
            ex = (spy_r - cash)[idx[mi[0]]:"2019-12-31"]
            print(f"SPY mean daily excess 1994-2019: even-week days {ex[p[:'2019-12-31'] == 1].mean() * 1e4:.2f} bp, "
                  f"other days {ex[p[:'2019-12-31'] == 0].mean() * 1e4:.2f} bp")
    judge("79 FOMC cycle", rets, "#79 even weeks", spy_r[idx[mi[0]]:], cash, ("1994-01-01", "2019-12-31"))


def short_interest(spy_r, cash):
    print("\n" + "#" * 30 + " run 57: aggregate short interest (#80) " + "#" * 30)
    si = run30.load()
    mem = pd.read_csv(f"{r4.D}/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
    sh = pd.read_csv(os.path.join(HERE, "..", "data", "sec", "shares.csv"), parse_dates=["filed"]).dropna(subset=["val"])
    sh = sh[sh.val > 0].sort_values("filed")
    m = cik_map()
    idx = spy_r.index
    vals = {}
    for d, df in sorted(si.items()):
        s = sh[(sh.filed <= d) & (sh.filed > d - pd.Timedelta(days=400))].groupby("cik").val.last()
        x = []
        for t in r4.members_at(mem, d):
            c = m.get(t)
            n = run30.norm(t)
            if c in s.index and n in df.index:
                q = df.at[n, "currentShortPositionQuantity"]
                if q > 0:
                    x.append(np.log(q / s[c]))
        if len(x) >= 300:
            vals[d] = np.mean(x)
    sii = pd.Series(vals).sort_index()
    print(f"settlement dates with an index: {len(sii)}, {sii.index[0].date()} to {sii.index[-1].date()}; "
          f"stocks per date >= 300")
    rets = {}
    for k, months in {"#80 12-month mean": 12, "neighbor 6-month mean": 6, "neighbor 24-month mean": 24}.items():
        pos = pd.Series(np.nan, idx)
        first = None
        for d, v in sii.items():
            past = sii[(sii.index < d) & (sii.index >= d - pd.DateOffset(months=months))]
            if sii.index[0] > d - pd.DateOffset(months=months):
                continue                                               # not a full window yet
            j = idx.searchsorted(d) + 8                                # published about 7 business days later
            if j < len(idx):
                pos.iloc[j:] = float(v <= past.mean())
                first = first or idx[j]
        rets[k] = timed(spy_r, cash, pos.ffill())[first:]
        if k.startswith("#80"):
            print(f"first signal day {first.date()}; share of days in SPY {pos[first:].mean():.0%}")
    a = rets["#80 12-month mean"].index[0]
    judge("80 aggregate short interest", rets, "#80 12-month mean", spy_r[a:], cash, (str(a.date()), "2019-12-31"))


def main():
    pd.set_option("display.width", 250)
    px = b._yahoo_chart("SPY")["Close"]
    irx = b._yahoo_chart("^IRX")["Close"].reindex(px.index).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy_r = px.pct_change()
    fomc(spy_r, cash)
    short_interest(spy_r, cash)


if __name__ == "__main__":
    main()
