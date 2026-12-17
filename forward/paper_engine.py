"""Forward paper-trading engine: realistic next-session fills for every live paper ledger.
Paper only: it never connects to Robinhood or any broker and never places an order.
Rules: forward/PAPER_RULES.md (fixed before the first fill). Run once per weekday after the close:

  bash forward/run_all.sh          # signals first, then this engine
  python forward/paper_engine.py   # the engine alone (idempotent: a second run the same day changes nothing)

Each run processes every trading day since the last one it saw, in order:
  1. fills of orders decided at an earlier close, at the open of the first 5-minute bar at or after 9:45 ET
     (no fills on half days); sells first, buys funded from BIL, leftover cash into BIL;
  2. dividends for shares held at the previous close, on the ex-date;
  3. marking at the close;
  4. new orders from data available at that close.
"""
import json, math, os, sys, time, urllib.request
import concurrent.futures as cf
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "edges"))
sys.path.insert(0, os.path.join(ROOT, "backtest"))

OUT = os.environ.get("PAPER_TEST_OUT", os.path.join(HERE, "paper"))        # test override only
STATUS = os.path.join(OUT, "PAPER_STATUS.md") if "PAPER_TEST_OUT" in os.environ else os.path.join(HERE, "PAPER_STATUS.md")
WEEKLY = os.path.join(OUT, "WEEKLY.md") if "PAPER_TEST_OUT" in os.environ else os.path.join(HERE, "WEEKLY.md")
START = pd.Timestamp(os.environ.get("PAPER_TEST_START", "2026-12-16"))   # $1,000 cash at this close; first fills the next session
SIGDIR = os.environ.get("PAPER_TEST_SIGNALS", HERE)
CAPITAL = 1000.0
ETFS = {"SPY", "BIL", "SPHQ"}
SLIP_ETF, SLIP_STOCK = 0.0005, 0.0015
SEC_RATE, TAF_SHARE, TAF_MAX = 27.80e-6, 0.000195, 9.79
MIN_ORDER = 1.0
SLOTS, GATE_TRADES, GATE_DAYS = 20, 60, 252
LEDGERS = {   # name: (kind, description, gate)
    "spy_benchmark": ("target", "SPY buy and hold (benchmark)", None),
    "e12_run12": ("event", "Run 12 release-day earnings drift", "trades"),
    "e12_sma50": ("event", "#86 run 12 + close above 50-day SMA", "trades"),
    "e12_rsi75": ("event", "#87 run 12, skip if RSI(14) > 75", "trades"),
    "e12_volume": ("event", "#88 run 12 + volume above 20-day average", "trades"),
    "e35_wf": ("event", "#35 walk-forward earnings drift", "trades"),
    "e13_run13": ("event", "Run 13 earnings drift (EPS in XBRL)", "trades"),
    "q53_sphq": ("target", "#53 quality: 100% SPHQ", "days"),
    "v47_voltarget": ("target", "#47 SPY 12% volatility target", "days"),
    "b84_bestideas_vix": ("target", "#84 13F best ideas + VIX filter", "days"),
}
SIGNALS = {   # event ledger -> (signal log, date column, filter)
    "e12_run12": ("pead35_run12_ledger.csv", "release_date", None),
    "e12_sma50": ("pead35_run12_ledger.csv", "release_date", "sma50"),
    "e12_rsi75": ("pead35_run12_ledger.csv", "release_date", "rsi75"),
    "e12_volume": ("pead35_run12_ledger.csv", "release_date", "volume"),
    "e35_wf": ("pead35_wf_ledger.csv", "release_date", None),
    "e13_run13": ("pead_ledger.csv", "signal_date", None),
}


# ---------------------------------------------------------------- data
def _chart(t, q):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{t.replace('.', '-')}?{q}"
    for k in range(3):
        for host in ("query1", "query2"):
            try:
                req = urllib.request.Request(url.replace("query1", host), headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    return json.load(r)["chart"]["result"][0]
            except Exception:
                pass
        time.sleep(1 + k)
    return None


class Data:
    """Daily bars (raw close, total-return close, volume, dividends) and 5-minute bars, cached per run."""
    def __init__(self):
        self.d, self.i = {}, {}

    def daily(self, t):
        if t not in self.d:
            r = _chart(t, f"period1={int(pd.Timestamp('2025-06-01').timestamp())}&period2={int(time.time())}"
                          "&interval=1d&events=div%7Csplit")
            if r is None or "timestamp" not in r:
                self.d[t] = None
            else:
                idx = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
                q = r["indicators"]["quote"][0]
                adj = r["indicators"].get("adjclose", [{}])[0].get("adjclose") or q["close"]
                df = pd.DataFrame({"close": q["close"], "adj": adj, "volume": q["volume"]}, index=idx, dtype=float)
                df = df[~df.index.duplicated(keep="last")].dropna(subset=["close"])
                div = {}
                for v in r.get("events", {}).get("dividends", {}).values():
                    day = pd.Timestamp(v["date"], unit="s", tz="UTC").tz_convert("America/New_York").normalize().tz_localize(None)
                    div[day] = div.get(day, 0) + float(v["amount"])
                df.attrs["div"] = div
                self.d[t] = df
        return self.d[t]

    def prefetch(self, tickers, intraday=False):
        todo = [t for t in set(tickers) if t not in (self.i if intraday else self.d)]
        with cf.ThreadPoolExecutor(8) as ex:
            list(ex.map(self.intraday if intraday else self.daily, todo))

    def intraday(self, t):
        if t not in self.i:
            r = _chart(t, "range=60d&interval=5m")
            if r is None or "timestamp" not in r:
                self.i[t] = None
            else:
                ts = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
                df = pd.DataFrame({"open": r["indicators"]["quote"][0]["open"]}, index=ts, dtype=float).dropna()
                self.i[t] = df[~df.index.duplicated(keep="last")]
        return self.i[t]

    def fill_price(self, t, day):
        df = self.intraday(t)
        if df is None:
            return None
        x = df[(df.index >= day + pd.Timedelta(hours=9, minutes=45)) & (df.index < day + pd.Timedelta(hours=10))]
        return float(x.open.iloc[0]) if len(x) else None

    def session(self, day):
        """'full', 'half' or None (no intraday data for that day yet)."""
        df = self.intraday("SPY")
        if df is None:
            return None
        x = df[(df.index >= day) & (df.index < day + pd.Timedelta(days=1))]
        if not len(x):
            return None
        return "half" if x.index[-1] < day + pd.Timedelta(hours=13, minutes=5) else "full"

    def close(self, t, day):
        df = self.daily(t)
        if df is None:
            return None
        x = df.close.loc[:day]
        return float(x.iloc[-1]) if len(x) else None


# ---------------------------------------------------------------- costs
def ceil_cent(x):
    return math.ceil(round(x * 100, 6)) / 100 if x > 0 else 0.0


def sell_fees(value, shares):
    return ceil_cent(value * SEC_RATE) + ceil_cent(min(shares * TAF_SHARE, TAF_MAX))


def slip(t):
    return SLIP_ETF if t in ETFS else SLIP_STOCK


# ---------------------------------------------------------------- ledger state
def load(name):
    p = os.path.join(OUT, f"state_{name}.json")
    if os.path.exists(p):
        return json.load(open(p))
    return {"name": name, "cash": CAPITAL, "pos": {}, "pending": [], "trades": [], "seen": [], "last_day": None,
            "extra": {}, "closed": 0}


def save(st):
    json.dump(st, open(os.path.join(OUT, f"state_{st['name']}.json"), "w"), indent=1, sort_keys=True, default=str)


def append(path, row, cols):
    new = not os.path.exists(path)
    pd.DataFrame([row], columns=cols).to_csv(path, mode="a", header=new, index=False, float_format="%.6f")


FILL_COLS = ["date", "ticker", "side", "shares", "price", "fill_price", "value", "fees", "reason"]
EQ_COLS = ["date", "equity", "cash", "bil", "invested", "positions"]


def equity(st, data, day):
    v = st["cash"]
    for t, sh in st["pos"].items():
        c = data.close(t, day)
        v += sh * (c if c is not None else 0.0)
    return v


# ---------------------------------------------------------------- fills
def do_fills(st, data, day):
    """Fill the pending orders at 9:45 on `day`. Returns notes."""
    if not st["pending"] and st["cash"] < MIN_ORDER:
        return
    data.prefetch([o["ticker"] for o in st["pending"]] + ["BIL"], intraday=True)
    keep, buys = [], []
    fp = os.path.join(OUT, f"{st['name']}_fills.csv")
    for o in sorted(st["pending"], key=lambda o: o["side"] != "sell"):
        if o["side"] == "buy":
            buys.append(o)
            continue
        t, have = o["ticker"], st["pos"].get(o["ticker"], 0.0)
        sh = have if o.get("all") else min(have, o["shares"])
        if sh <= 0:
            continue
        p = data.fill_price(t, day)
        if p is None:
            keep.append(o)                                      # an exit waits for the next session
            append(fp, [day.date(), t, "sell", sh, None, None, None, None, f"waiting, no 9:45 price: {o['reason']}"], FILL_COLS)
            continue
        px = p * (1 - slip(t))
        fees = sell_fees(sh * px, sh)
        st["cash"] += sh * px - fees
        st["pos"][t] = have - sh
        if st["pos"][t] <= 1e-9:
            st["pos"].pop(t)
        append(fp, [day.date(), t, "sell", round(sh, 6), p, px, sh * px, fees, o["reason"]], FILL_COLS)
        if o.get("trade"):
            tr = next(x for x in st["trades"] if x["id"] == o["trade"])
            tr.update(exit_day=str(day.date()), exit_value=sh * px - fees, status="closed")
            st["closed"] += 1
    # buys, funded by selling BIL if needed
    priced = []
    for o in buys:
        p = data.fill_price(o["ticker"], day)
        if p is None:
            append(fp, [day.date(), o["ticker"], "buy", None, None, None, o["value"], 0, f"skipped, no 9:45 price: {o['reason']}"], FILL_COLS)
            if o.get("trade"):
                tr = next(x for x in st["trades"] if x["id"] == o["trade"])
                tr["status"] = "skipped (no price)"
            continue
        priced.append((o, p))
    need = sum(o["value"] for o, _ in priced if o["ticker"] != "BIL")
    pb = data.fill_price("BIL", day)
    if need > st["cash"] and st["pos"].get("BIL", 0) > 0 and pb:
        px = pb * (1 - SLIP_ETF)
        sh = min(st["pos"]["BIL"], (need - st["cash"]) / px * 1.0001 + 0.0001)
        fees = sell_fees(sh * px, sh)
        st["cash"] += sh * px - fees
        st["pos"]["BIL"] -= sh
        if st["pos"]["BIL"] <= 1e-9:
            st["pos"].pop("BIL")
        append(fp, [day.date(), "BIL", "sell", round(sh, 6), pb, px, sh * px, fees, "fund buys"], FILL_COLS)
    avail = max(st["cash"], 0.0)
    scale = min(1.0, avail / need) if need > 0 else 1.0
    for o, p in priced:
        if o["ticker"] == "BIL":
            continue
        val = o["value"] * scale
        if val < MIN_ORDER:
            continue
        px = p * (1 + slip(o["ticker"]))
        sh = val / px
        st["cash"] -= val
        st["pos"][o["ticker"]] = st["pos"].get(o["ticker"], 0.0) + sh
        append(fp, [day.date(), o["ticker"], "buy", round(sh, 6), p, px, val, 0, o["reason"]], FILL_COLS)
        if o.get("trade"):
            tr = next(x for x in st["trades"] if x["id"] == o["trade"])
            tr.update(entry_day=str(day.date()), entry_value=val, shares=sh, status="open")
    # leftover cash into BIL
    if st["cash"] >= MIN_ORDER and pb:
        px = pb * (1 + SLIP_ETF)
        val = st["cash"]
        st["pos"]["BIL"] = st["pos"].get("BIL", 0.0) + val / px
        st["cash"] = 0.0
        append(fp, [day.date(), "BIL", "buy", round(val / px, 6), pb, px, val, 0, "sweep cash"], FILL_COLS)
    st["pending"] = keep


def dividends(st, data, day, prev_pos):
    for t, sh in prev_pos.items():
        df = data.daily(t)
        if df is not None and day in df.attrs["div"]:
            amt = sh * df.attrs["div"][day]
            st["cash"] += amt
            append(os.path.join(OUT, f"{st['name']}_fills.csv"),
                   [day.date(), t, "dividend", round(sh, 6), df.attrs["div"][day], None, amt, 0, "ex-date credit"], FILL_COLS)


# ---------------------------------------------------------------- signals
def target_orders(st, data, day, targets, reason):
    """Orders to move non-BIL holdings to `targets` (weights of equity at this close)."""
    eq = equity(st, data, day)
    names = set(targets) | {t for t in st["pos"] if t != "BIL"}
    orders = []
    for t in sorted(names):
        c = data.close(t, day)
        if c is None:
            continue
        cur = st["pos"].get(t, 0.0) * c
        want = targets.get(t, 0.0) * eq
        d = want - cur
        if abs(d) < MIN_ORDER:
            continue
        if d > 0:
            orders.append({"side": "buy", "ticker": t, "value": d, "reason": reason, "decided": str(day.date())})
        else:
            full = targets.get(t, 0.0) == 0
            orders.append({"side": "sell", "ticker": t, "shares": -d / c, "all": full, "reason": reason, "decided": str(day.date())})
    return orders


def rsi(c, n=14):
    d = c.diff().dropna()
    up, dn = d.clip(lower=0), -d.clip(upper=0)
    au, ad = up.ewm(alpha=1 / n, adjust=False).mean(), dn.ewm(alpha=1 / n, adjust=False).mean()
    return float(100 - 100 / (1 + au.iloc[-1] / ad.iloc[-1])) if ad.iloc[-1] > 0 else 100.0


def ta_ok(kind, data, t, day):
    df = data.daily(t)
    if df is None:
        return False, "no daily data"
    x = df.loc[:day]
    if len(x) < 60:
        return False, "under 60 days of prices"
    c, v = x.close, x.volume
    if kind == "sma50":
        s = float(c.iloc[-50:].mean())
        return c.iloc[-1] > s, f"close {c.iloc[-1]:.2f} vs SMA50 {s:.2f}"
    if kind == "rsi75":
        r = rsi(c)
        return r <= 75, f"RSI14 {r:.1f}"
    if kind == "volume":
        a = float(v.iloc[-21:-1].mean())
        return v.iloc[-1] > a, f"volume {v.iloc[-1]:,.0f} vs 20-day avg {a:,.0f}"
    return True, ""


def signal_rows(name):
    f, col, _ = SIGNALS[name]
    p = os.path.join(SIGDIR, f)
    if not os.path.exists(p):
        return pd.DataFrame(columns=["date", "ticker", "hold"])
    led = pd.read_csv(p)
    led = led[led["note"] == "BUY"] if "note" in led.columns else led[led["return"].astype(str) == "BUY"]
    out = pd.DataFrame({"date": pd.to_datetime(led[col]), "ticker": led.ticker,
                        "hold": pd.to_numeric(led["hold"], errors="coerce").fillna(60) if "hold" in led.columns else 60})
    return out.dropna(subset=["date"])


def event_orders(st, data, day, days, sig):
    orders = []
    eq = equity(st, data, day)
    # exits: placed at the close of the 59th trading day after the entry fill
    for tr in st["trades"]:
        if tr["status"] == "open" and not tr.get("exit_ordered"):
            k = days.get_loc(pd.Timestamp(tr["entry_day"]))
            if days.get_loc(day) >= k + int(tr["hold"]) - 1:
                orders.append({"side": "sell", "ticker": tr["ticker"], "shares": tr["shares"], "all": False,
                               "trade": tr["id"], "reason": f"exit after {tr['hold']} days", "decided": str(day.date())})
                tr["exit_ordered"] = True
    open_n = sum(1 for tr in st["trades"] if tr["status"] in ("open", "ordered"))
    held = {tr["ticker"] for tr in st["trades"] if tr["status"] in ("open", "ordered")}
    seen = set(st["seen"])
    filt = SIGNALS[st["name"]][2]
    for r in sig[sig.date <= day].sort_values("date").itertuples():
        key = f"{r.date.date()}|{r.ticker}"
        if key in seen:
            continue
        st["seen"].append(key)
        note = "BUY"
        if r.date < START:
            note = "before start"
        elif r.ticker in held:
            note = "already held"
        elif open_n >= SLOTS:
            note = "slots full"
        elif filt:
            data.prefetch([r.ticker])
            ok, why = ta_ok(filt, data, r.ticker, day)
            note = "BUY" if ok else f"filtered ({why})"
        tid = f"{key}|{len(st['trades'])}"
        st["trades"].append({"id": tid, "ticker": r.ticker, "signal": str(r.date.date()), "hold": int(r.hold),
                             "decided": str(day.date()), "status": "ordered" if note == "BUY" else note})
        if note == "BUY":
            orders.append({"side": "buy", "ticker": r.ticker, "value": eq / SLOTS, "trade": tid,
                           "reason": f"earnings signal {r.date.date()}", "decided": str(day.date())})
            open_n += 1
            held.add(r.ticker)
    return orders


def vol_weight(data, day):
    a = data.daily("SPY").adj.loc[:day].pct_change().dropna().iloc[-20:]
    return float(min(1.0, 0.12 / (a.std() * np.sqrt(252))))


def bestideas_targets(st, data, day, hold):
    """(in_market, weights) for #84 at this close."""
    v, v3 = data.close("^VIX", day), data.close("^VIX3M", day)
    inside = v is not None and v3 is not None and v / v3 < 1
    avail = hold[pd.to_datetime(hold.available) <= day]
    if avail.empty:
        return False, {}, None
    P = avail.period.max()
    h = avail[avail.period == P]
    base_day = pd.Timestamp(h.available.iloc[0])
    w = {}
    for r in h.itertuples():
        c0, c1 = data.close(r.ticker, base_day), data.close(r.ticker, day)
        if c0 and c1:
            w[r.ticker] = r.weight * c1 / c0                   # drifted since the basket was built
    s = sum(w.values())
    return inside, ({t: x / s for t, x in w.items()} if s > 0 else {}), str(P)


def make_orders(st, data, day, days, ctx):
    name = st["name"]
    if name == "spy_benchmark":
        return [] if st["extra"].get("bought") else (st["extra"].update(bought=True) or target_orders(st, data, day, {"SPY": 1.0}, "buy and hold"))
    if name == "q53_sphq":
        return [] if st["extra"].get("bought") else (st["extra"].update(bought=True) or target_orders(st, data, day, {"SPHQ": 1.0}, "buy and hold"))
    if name == "v47_voltarget":
        w = vol_weight(data, day)
        st["extra"]["weight"] = w
        return target_orders(st, data, day, {"SPY": w}, f"vol target weight {w:.3f}")
    if name == "b84_bestideas_vix":
        inside, w, P = bestideas_targets(st, data, day, ctx["hold"])
        was, wasP = st["extra"].get("in"), st["extra"].get("period")
        st["extra"].update({"in": inside, "period": P})
        if inside and (not was or P != wasP):
            return target_orders(st, data, day, w, f"best ideas {P}, VIX below VIX3M")
        if not inside and was is not False and any(t != "BIL" for t in st["pos"]):
            return target_orders(st, data, day, {}, "VIX at or above VIX3M: all BIL")
        return []
    return event_orders(st, data, day, days, ctx["signals"][name])


# ---------------------------------------------------------------- reporting
def stats(eq, cash_r):
    r = eq.pct_change().dropna()
    if len(r) < 20:
        return None, None, float((eq / eq.cummax() - 1).min())
    ex = r - cash_r.reindex(r.index).fillna(0)
    sh = float(ex.mean() / ex.std() * np.sqrt(252)) if ex.std() > 0 else None
    return sh, float(r.std() * np.sqrt(252)), float((eq / eq.cummax() - 1).min())


def report(data, last):
    eqs = {}
    for n in LEDGERS:
        p = os.path.join(OUT, f"{n}_equity.csv")
        if os.path.exists(p):
            eqs[n] = pd.read_csv(p, parse_dates=["date"]).drop_duplicates("date", keep="last").set_index("date").equity
    if not eqs:
        return
    bil = data.daily("BIL")
    cash_r = bil.adj.pct_change() if bil is not None else pd.Series(dtype=float)
    spy = eqs.get("spy_benchmark")
    L = [f"# Forward paper trading, data through {last.date()}", "",
         "Paper only: no broker, no orders. Rules: forward/PAPER_RULES.md (fills at 9:45 ET the next full",
         "session, 5/15 bps slippage, SEC and FINRA fees on sells, cash in BIL). $1,000 per ledger from the close",
         f"of {START.date()}.", "",
         "| Ledger | Value | Return | vs SPY | Vol | Sharpe | Worst loss | Gate |", "|---|---|---|---|---|---|---|---|"]
    for n, (kind, desc, gate) in LEDGERS.items():
        if n not in eqs:
            continue
        e = eqs[n]
        st = load(n)
        sh, vo, dd = stats(e, cash_r)
        vs = f"{e.iloc[-1] / spy.iloc[-1] - 1:+.2%}" if spy is not None and n != "spy_benchmark" else ""
        if gate == "trades":
            g = f"{st['closed']} of {GATE_TRADES} closed; {sum(1 for t in st['trades'] if t['status'] == 'open')} open"
        elif gate == "days":
            g = f"{len(e) - 1} of {GATE_DAYS} days"
        else:
            g = ""
        L.append(f"| {desc} ({n}) | ${e.iloc[-1]:,.2f} | {e.iloc[-1] / CAPITAL - 1:+.2%} | {vs} | "
                 f"{'n/a' if vo is None else f'{vo:.1%}'} | {'n/a' if sh is None else f'{sh:.2f}'} | {dd:.2%} | {g} |")
    L += ["", "Sharpe and volatility need 20 trading days. Event ledgers list each signal in state_<ledger>.json",
          "(trades) and every fill in <ledger>_fills.csv, both in forward/paper/.", ""]
    open(STATUS, "w").write("\n".join(L))
    print("\n".join(L))
    # weekly summary each Friday
    if last.weekday() == 4:
        txt = open(WEEKLY).read() if os.path.exists(WEEKLY) else "# Weekly paper-trading summary\n\nPaper only. Rules: forward/PAPER_RULES.md.\n"
        head = f"## Week ending {last.date()}"
        if head not in txt:
            W = ["", head, "", "| Ledger | Value | Week | Since start | vs SPY |", "|---|---|---|---|---|"]
            for n, (kind, desc, gate) in LEDGERS.items():
                if n not in eqs:
                    continue
                e = eqs[n]
                prev = e[e.index <= last - pd.Timedelta(days=7)]
                wk = e.iloc[-1] / (prev.iloc[-1] if len(prev) else CAPITAL) - 1
                vs = f"{e.iloc[-1] / spy.iloc[-1] - 1:+.2%}" if spy is not None and n != "spy_benchmark" else ""
                W.append(f"| {desc} | ${e.iloc[-1]:,.2f} | {wk:+.2%} | {e.iloc[-1] / CAPITAL - 1:+.2%} | {vs} |")
            open(WEEKLY, "w").write(txt.rstrip("\n") + "\n" + "\n".join(W) + "\n")


# ---------------------------------------------------------------- main
def main():
    os.makedirs(OUT, exist_ok=True)
    data = Data()
    spy = data.daily("SPY")
    days = spy.index
    last = days[-1]
    # a close is final only after 16:00 ET; before that today's bar is still forming
    now = pd.Timestamp.now(tz="America/New_York").tz_localize(None)
    if last == now.normalize() and now < now.normalize() + pd.Timedelta(hours=16, minutes=15):
        last = days[-2]
    ctx = {"signals": {n: signal_rows(n) for n in SIGNALS}}
    hp = os.path.join(HERE, "bestideas_holdings.csv")
    try:
        import bestideas_paper
        bestideas_paper.update_holdings(now.normalize())
    except Exception as e:
        print(f"13F holdings not refreshed: {e}")
    ctx["hold"] = pd.read_csv(hp) if os.path.exists(hp) else pd.DataFrame(columns=["period", "available", "ticker", "weight"])
    data.prefetch(["BIL", "SPHQ", "^VIX", "^VIX3M"] + list(ctx["hold"].ticker.unique()))
    for n in LEDGERS:
        st = load(n)
        todo = [d for d in days if d >= START and d <= last and (st["last_day"] is None or d > pd.Timestamp(st["last_day"]))]
        data.prefetch(list(st["pos"]) + [o["ticker"] for o in st["pending"]])
        for d in todo:
            prev_pos = dict(st["pos"])
            if d > START and (st["pending"] or st["cash"] >= MIN_ORDER):
                s = data.session(d)
                if s is None:
                    print(f"{n}: no intraday data for {d.date()}; fills wait")
                elif s == "half":
                    print(f"{n}: {d.date()} is a half day; fills wait for the next full session")
                else:
                    do_fills(st, data, d)
            dividends(st, data, d, prev_pos)
            eq = equity(st, data, d)
            append(os.path.join(OUT, f"{n}_equity.csv"),
                   [d.date(), round(eq, 4), round(st["cash"], 4),
                    round(st["pos"].get("BIL", 0) * (data.close("BIL", d) or 0), 4),
                    round(eq - st["cash"] - st["pos"].get("BIL", 0) * (data.close("BIL", d) or 0), 4),
                    sum(1 for t in st["pos"] if t != "BIL")], EQ_COLS)
            new = make_orders(st, data, d, days, ctx)
            if LEDGERS[n][0] == "target" and new:
                st["pending"] = new                    # newer targets replace unfilled older ones (netted)
            else:
                st["pending"] += new
            st["last_day"] = str(d.date())
        save(st)
    report(data, last)


if __name__ == "__main__":
    main()
