"""Paper trading of the earnings-drift rule (run 13 / trial #29: entered when the quarter's EPS
first appears in SEC XBRL data). Places no orders and never connects to a broker.
Rules: docs/EDGES.md (run 19, paper trading). Run once a trading day after the close:

  python forward/pead_paper.py    # idempotent; updates pead_ledger.csv (signal log) and PEAD_STATUS.md
Since 2026-12-16 this script only logs signals. Fills, exits and costs are done by
forward/paper_engine.py under forward/PAPER_RULES.md (next-session 9:45 fills).
"""
import json, os, sys, time, urllib.request
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "edges"))
sys.path.insert(0, os.path.join(ROOT, "backtest"))
import backtest as b                    # noqa: E402
from run12 import sue                   # noqa: E402

START = pd.Timestamp("2026-12-16")      # first filing date that can produce a paper trade
SLOTS, HOLD, Q = 20, 60, 0.90
LEDGER, STATUS = os.path.join(HERE, "pead_ledger.csv"), os.path.join(HERE, "PEAD_STATUS.md")
CACHE = os.path.join(ROOT, "data", "sec", "concept")
UA = "algo-trading-backtest research script"


def concept(cik):
    """Quarterly basic EPS facts of one company (SEC companyconcept API), cached for 12 hours."""
    p = f"{CACHE}/{cik}.json"
    if not (os.path.exists(p) and time.time() - os.path.getmtime(p) < 43200):
        url = f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/us-gaap/EarningsPerShareBasic.json"
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                j = json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
            j = {"units": {}}
        json.dump(j, open(p, "w"))
        time.sleep(0.12)
    j = json.load(open(p))
    rows = [dict(f, cik=cik) for f in j.get("units", {}).get("USD/shares", [])]
    return pd.DataFrame(rows)


def eps_table(ciks):
    os.makedirs(CACHE, exist_ok=True)
    e = pd.concat([concept(c) for c in ciks], ignore_index=True)
    e = e[e.form.isin(["10-Q", "10-K", "10-Q/A", "10-K/A"])].copy()
    for c in ("start", "end", "filed"):
        e[c] = pd.to_datetime(e[c], errors="coerce")
    e = e[(e.end - e.start).dt.days.between(75, 100)].dropna(subset=["end", "filed", "val"])
    return e.sort_values("filed").drop_duplicates(["cik", "end"], keep="first")


def main():
    mem = pd.read_csv(os.path.join(ROOT, "data", "sp500", "sp500_current.csv"))
    tick = {int(r.CIK): r.Symbol for r in mem.itertuples()}
    s = sue(eps_table(sorted(tick))).assign(ticker=lambda d: d.cik.map(tick)).sort_values("filed")
    close = {}
    spy = b._yahoo_chart("SPY")["Close"]
    days = spy.index
    led = pd.read_csv(LEDGER, parse_dates=["signal_date", "entry_date", "exit_due", "exit_date"]) if os.path.exists(LEDGER) \
        else pd.DataFrame(columns=["signal_date", "ticker", "sue", "threshold", "entry_date", "entry_price",
                                   "exit_due", "exit_date", "exit_price", "return"])
    seen = set(zip(led.signal_date, led.ticker))
    for r in s[s.filed >= START].itertuples():
        past = s[(s.filed >= r.filed - pd.Timedelta(days=365)) & (s.filed < r.filed)].sue
        if len(past) < 50 or (r.filed, r.ticker) in seen:
            continue
        th = float(np.quantile(past, Q))
        if r.sue <= th:
            continue
        led.loc[len(led)] = [r.filed, r.ticker, round(r.sue, 3), round(th, 3)] + [pd.NaT, np.nan, pd.NaT, pd.NaT, np.nan, "BUY"]
    led["signal_date"] = pd.to_datetime(led["signal_date"])
    led.to_csv(LEDGER, index=False)
    status(led, spy)


def status(led, spy):
    L = [f"# Earnings-drift signals (run 13 rule), data through {spy.index[-1].date()}", "",
         f"Signal log only. Signals start with EPS filed on or after {START.date()}. Fills and the ledger's equity",
         "are in forward/PAPER_STATUS.md (forward/paper_engine.py, rules in forward/PAPER_RULES.md).", "",
         f"Buy signals: {len(led)}.", ""]
    if len(led):
        L += ["Latest: " + ", ".join(f"{r.ticker} ({r.signal_date.date()})" for r in led.tail(10).itertuples()), ""]
    open(STATUS, "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
