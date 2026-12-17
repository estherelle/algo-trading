"""Paper trading of trial #35: earnings drift entered on the earnings-release day, with basic EPS
read from the press release (8-K item 2.02, exhibit 99.1). Places no orders and never connects
to a broker. Rules: docs/EDGES.md (runs 19 and 22); results: backtest/RESULTS_run22.md. Run once a trading day after the close:

  python forward/pead35_paper.py --variant wf      # #35 walk-forward settings
  python forward/pead35_paper.py --variant run12   # run 12's fixed settings
Idempotent; updates pead35_<variant>_ledger.csv (the signal log) and PEAD35_<VARIANT>_STATUS.md.
Since 2026-12-16 this script only logs signals ("BUY" rows). Fills, exits and costs are done by
forward/paper_engine.py under forward/PAPER_RULES.md (next-session 9:45 fills).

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
        row["note"] = "below threshold" if x <= th else "BUY"
        led.loc[len(led)] = row
    for c in ("release_date", "period_end", "entry_date", "exit_date"):
        led[c] = pd.to_datetime(led[c])
    spy = b._yahoo_chart("SPY")["Close"]
    led.to_csv(LEDGER, index=False)
    status(led, spy)


def status(led, spy):
    buys = led[led.note == "BUY"]
    L = [f"# Release-day earnings drift signals, variant '{VARIANT}', data through {spy.index[-1].date()}", "",
         f"Signal log only. Releases from {START.date()}; settings {SETTINGS}. Fills and the ledger's",
         "equity are in forward/PAPER_STATUS.md (forward/paper_engine.py, rules in forward/PAPER_RULES.md).", "",
         f"Releases checked: {len(led)} (EPS not read: {(led.note == 'basic EPS not found in release').sum()}). "
         f"Buy signals: {len(buys)}.", ""]
    if len(buys):
        L += ["Latest buy signals: " + ", ".join(f"{x.ticker} ({x.release_date.date()}, surprise {x.sue})"
                                                 for x in buys.tail(10).itertuples()), ""]
    open(STATUS, "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
