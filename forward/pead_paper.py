"""Paper trading of the earnings-drift rule (run 13 / trial #29: entered when the quarter's EPS
first appears in SEC XBRL data). Places no orders and never connects to a broker.
Rules: docs/EDGES.md (run 19, paper trading). Run once a trading day after the close:

  python forward/pead_paper.py    # idempotent; updates pead_ledger.csv and PEAD_STATUS.md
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
        open_ = led[led.exit_date.isna()]
        if len(open_) >= SLOTS:
            led.loc[len(led)] = [r.filed, r.ticker, r.sue, th, pd.NaT, np.nan, pd.NaT, pd.NaT, np.nan, "skipped: slots full"]
            continue
        led.loc[len(led)] = [r.filed, r.ticker, round(r.sue, 3), round(th, 3)] + [pd.NaT, np.nan, pd.NaT, pd.NaT, np.nan, np.nan]
    for c in ("signal_date", "entry_date", "exit_due", "exit_date"):
        led[c] = pd.to_datetime(led[c])
    for c in ("entry_price", "exit_price"):
        led[c] = pd.to_numeric(led[c])
    led["return"] = led["return"].astype(object)
    # fills at the next close after the signal; exits at the close HOLD trading days after entry
    for i, r in led.iterrows():
        if isinstance(r["return"], str):
            continue
        if r.ticker not in close:
            try:
                close[r.ticker] = b._yahoo_chart(r.ticker.replace(".", "-"))["Close"]
            except Exception:
                continue
        c = close[r.ticker]
        if pd.isna(r.entry_date):
            nxt = c.index[c.index > r.signal_date]
            if len(nxt):
                k = days.get_indexer([nxt[0]])[0]
                led.loc[i, ["entry_date", "entry_price"]] = [nxt[0], round(float(c[nxt[0]]), 4)]
                if k + HOLD < len(days):
                    led.loc[i, "exit_due"] = days[k + HOLD]
                else:
                    led.loc[i, "exit_due"] = pd.NaT
        r = led.loc[i]
        if pd.notna(r.entry_date) and pd.isna(r.exit_date):
            k = days.get_indexer([r.entry_date])[0]
            if k + HOLD < len(days) and days[k + HOLD] in c.index:
                x = days[k + HOLD]
                led.loc[i, ["exit_due", "exit_date", "exit_price"]] = [x, x, round(float(c[x]), 4)]
                led.loc[i, "return"] = round(float(c[x] / r.entry_price - 1 - 2 * 0.0007), 5)
    led.to_csv(LEDGER, index=False)
    status(led, spy, close)


def status(led, spy, close):
    done = led[pd.to_numeric(led["return"], errors="coerce").notna()].copy()
    done["return"] = done["return"].astype(float)
    open_ = led[led.entry_date.notna() & led.exit_date.isna()]
    pend = led[led.entry_date.isna() & ~led["return"].astype(str).str.startswith("skipped")]
    L = [f"# Earnings-drift paper trading (run 13 rule), data through {spy.index[-1].date()}", "",
         "Paper only. No orders are placed. Rules: docs/EDGES.md (run 19). Signals start with EPS filed on or after "
         f"{START.date()}. Goal: at least 60 closed trades before any real money.", "",
         f"Closed trades: {len(done)} of 60. Open: {len(open_)} of {SLOTS} slots. Waiting for a fill: {len(pend)}.", ""]
    if len(done):
        spy_r = [spy[r.exit_date] / spy[r.entry_date] - 1 for r in done.itertuples()]
        L += [f"Average closed trade {done['return'].mean():+.2%} (after 0.07% per side) vs SPY over the same days "
              f"{np.mean(spy_r):+.2%}; win rate {(done['return'] > 0).mean():.0%}.", ""]
    if len(open_):
        L += ["| Ticker | Signal | Entry | Entry price | Exit due | Now |", "|---|---|---|---|---|---|"]
        for r in open_.itertuples():
            c = close.get(r.ticker)
            now = f"{c.iloc[-1] / r.entry_price - 1:+.1%}" if c is not None else "?"
            due = r.exit_due.date() if pd.notna(r.exit_due) else "60 trading days after entry"
            L.append(f"| {r.ticker} | {r.signal_date.date()} | {r.entry_date.date()} | {r.entry_price} | {due} | {now} |")
        L.append("")
    if len(pend):
        L += ["Signals waiting for the next close: " + ", ".join(f"{r.ticker} ({r.signal_date.date()})" for r in pend.itertuples()), ""]
    open(STATUS, "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
    import nearmiss_paper            # near-miss ledgers (#53, #47) ride on the same daily run
    nearmiss_paper.main()
    try:                             # #84 ledger (13F best ideas + VIX filter); never blocks the others
        import bestideas_paper
        bestideas_paper.main()
    except Exception as e:
        print(f"#84 ledger not updated: {e}")
