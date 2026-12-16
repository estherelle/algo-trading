"""Paper trading of trial #35: earnings drift entered on the earnings-release day, with basic EPS
read from the press release (8-K item 2.02, exhibit 99.1). Places no orders and never connects
to a broker. Rules: docs/EDGES.md (runs 19 and 22); results: backtest/RESULTS_run22.md. Run once a trading day after the close:

  python forward/pead35_paper.py --variant wf      # #35 walk-forward settings
  python forward/pead35_paper.py --variant run12   # run 12's fixed settings
Idempotent; updates pead35_<variant>_ledger.csv and PEAD35_<VARIANT>_STATUS.md.

Settings (hold, percentile) are the walk-forward choice for the calendar year (run19.py output);
add next year's choice to SETTINGS each January after re-running edges/run19.py.
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "edges"))
sys.path.insert(0, os.path.join(ROOT, "backtest"))
sys.path.insert(0, HERE)
import backtest as b                          # noqa: E402
import pr_eps                                 # noqa: E402
from run12 import sue                         # noqa: E402
from pead_paper import eps_table              # noqa: E402

START = pd.Timestamp("2026-12-16")
VARIANTS = {   # name: {year: (hold, percentile)}
    "wf": {2026: (60, 0.80)},       # #35 walk-forward choice on release-day EPS (backtest/results_run22.txt)
    "run12": {2026: (60, 0.90)},    # run 12's fixed, pre-registered rule
}
VARIANT = sys.argv[sys.argv.index("--variant") + 1] if "--variant" in sys.argv else "wf"
SETTINGS = VARIANTS[VARIANT]
SLOTS, COST = 20, 0.0007
LEDGER = os.path.join(HERE, f"pead35_{VARIANT}_ledger.csv")
STATUS = os.path.join(HERE, f"PEAD35_{VARIANT.upper()}_STATUS.md")
COLS = ["release_date", "ticker", "period_end", "eps_release", "sue", "threshold", "hold",
        "entry_date", "entry_price", "exit_date", "exit_price", "return", "note"]


def history_sues(e, k8):
    """Past surprises dated at their release (8-K) date, as in the backtest."""
    s = sue(e)
    dates = []
    for r in s.itertuples():
        a = k8.get(r.cik, [])
        hit = [d for d in a if r.end < d <= r.end + pd.Timedelta(days=90)]
        dates.append(min(hit) if hit else r.filed)
    return s.assign(date=dates)


def main():
    mem = pd.read_csv(os.path.join(ROOT, "data", "sp500", "sp500_current.csv"))
    tick = {int(r.CIK): r.Symbol for r in mem.itertuples()}
    e = eps_table(sorted(tick))
    k8, new = {}, []
    for cik in tick:
        rel = pr_eps.releases(cik, recent_only=True)
        k8[cik] = sorted(pd.to_datetime(rel.filingDate))
        for r in rel[pd.to_datetime(rel.filingDate) >= START].itertuples():
            new.append((pd.Timestamp(r.filingDate), cik, r.accessionNumber, r.primaryDocument))
    hist = history_sues(e, k8)
    led = pd.read_csv(LEDGER, parse_dates=["release_date", "period_end", "entry_date", "exit_date"]) \
        if os.path.exists(LEDGER) else pd.DataFrame(columns=COLS)
    seen = set(zip(led.release_date, led.ticker))
    for d, cik, acc, prim in sorted(new):
        t = tick[cik]
        if (d, t) in seen:
            continue
        hold, q = SETTINGS.get(d.year, SETTINGS[max(SETTINGS)])
        row = dict.fromkeys(COLS, np.nan) | {"release_date": d, "ticker": t, "hold": hold}
        g = e[(e.cik == cik) & (e.filed < d)].sort_values("end")   # only what was filed before the release
        if g.empty:
            led.loc[len(led)] = row | {"note": "no EPS history"}; continue
        # the quarter reported: one year after a known quarter, ending within 100 days before the
        # release and after the last quarter already filed (handles 12- and 16-week quarters)
        cands = (g.end + pd.DateOffset(years=1))
        cands = cands[(cands < d) & (cands >= d - pd.Timedelta(days=100)) & (cands > g.end.max() + pd.Timedelta(days=10))]
        if cands.empty:
            led.loc[len(led)] = row | {"note": "no surprise (prior-year quarter missing)"}; continue
        end = cands.max()
        v, kind = pr_eps.release_eps(cik, acc, prim)
        if v is None:
            led.loc[len(led)] = row | {"note": "basic EPS not found in release"}; continue
        g2 = pd.concat([g, pd.DataFrame([{"cik": cik, "end": end, "val": v, "filed": d}])])
        s = sue(g2)
        s = s[(s.end - end).abs() <= pd.Timedelta(days=10)]
        if s.empty:
            led.loc[len(led)] = row | {"period_end": end, "eps_release": v, "note": "no surprise (prior-year quarter missing)"}; continue
        past = hist[(hist.date >= d - pd.Timedelta(days=365)) & (hist.date < d)].sue
        th = float(np.quantile(past, q))
        x = float(s.sue.iloc[0])
        row |= {"period_end": end, "eps_release": v, "sue": round(x, 3), "threshold": round(th, 3)}
        if x <= th:
            row["note"] = "below threshold"
        elif led["entry_date"].notna().sum() - led["exit_date"].notna().sum() >= SLOTS:
            row["note"] = "skipped: slots full"
        else:
            row["note"] = "BUY"
        led.loc[len(led)] = row
    for c in ("release_date", "period_end", "entry_date", "exit_date"):
        led[c] = pd.to_datetime(led[c])
    for c in ("entry_price", "exit_price", "return", "hold"):
        led[c] = pd.to_numeric(led[c])
    spy = b._yahoo_chart("SPY")["Close"]
    days, close = spy.index, {}
    for i, r in led[led.note == "BUY"].iterrows():
        if pd.notna(r.exit_date):
            continue
        if r.ticker not in close:
            close[r.ticker] = b._yahoo_chart(r.ticker.replace(".", "-"))["Close"]
        c = close[r.ticker]
        k = days.searchsorted(r.release_date, side="right") - 1     # decision day
        if pd.isna(r.entry_date) and k + 1 < len(days) and days[k + 1] in c.index:
            led.loc[i, ["entry_date", "entry_price"]] = [days[k + 1], round(float(c[days[k + 1]]), 4)]
        r = led.loc[i]
        if pd.notna(r.entry_date):
            j = days.get_indexer([r.entry_date])[0] + int(r.hold)
            if j < len(days) and days[j] in c.index:
                led.loc[i, ["exit_date", "exit_price"]] = [days[j], round(float(c[days[j]]), 4)]
                led.loc[i, "return"] = round(float(c[days[j]] / r.entry_price - 1 - 2 * COST), 5)
    led.to_csv(LEDGER, index=False)
    status(led, spy, close)


def status(led, spy, close):
    buys = led[led.note == "BUY"]
    done, open_ = buys[buys.exit_date.notna()], buys[buys.entry_date.notna() & buys.exit_date.isna()]
    L = [f"# Release-day earnings drift paper trading, variant '{VARIANT}', data through {spy.index[-1].date()}", "",
         f"Paper only. No orders are placed. Releases from {START.date()}; settings {SETTINGS}. "
         "Goal: at least 60 closed trades before any real money.", "",
         f"Releases checked: {len(led)} (EPS not read: {(led.note == 'basic EPS not found in release').sum()}). "
         f"Buy signals: {len(buys)}. Closed: {len(done)} of 60. Open: {len(open_)} of {SLOTS}.", ""]
    if len(done):
        r = done["return"].astype(float)
        spy_r = [spy[x.exit_date] / spy[x.entry_date] - 1 for x in done.itertuples()]
        L += [f"Average closed trade {r.mean():+.2%} (after costs) vs SPY over the same days {np.mean(spy_r):+.2%}; "
              f"win rate {(r > 0).mean():.0%}.", ""]
    if len(open_):
        L += ["| Ticker | Release | Entry | Entry price | Surprise | Now |", "|---|---|---|---|---|---|"]
        for x in open_.itertuples():
            c = close.get(x.ticker)
            now = f"{c.iloc[-1] / x.entry_price - 1:+.1%}" if c is not None else "?"
            L.append(f"| {x.ticker} | {x.release_date.date()} | {x.entry_date.date()} | {x.entry_price} | {x.sue} | {now} |")
        L.append("")
    pend = buys[buys.entry_date.isna()]
    if len(pend):
        L += ["Buy signals waiting for the next close: " + ", ".join(f"{x.ticker} ({x.release_date.date()})" for x in pend.itertuples()), ""]
    open(STATUS, "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
