"""Run 3 signals and simulator (rules in docs/preregistration-run3.md).

Inputs are the long-format frames from smallcap.data.load(). Every signal uses only rows
dated on or before its decision date: fundamentals by filing date (datekey), prices and
market cap by trading date.
"""
import numpy as np, pandas as pd

MIN_CAP, MAX_CAP = 50e6, 2e9
MIN_PRICE, MIN_DOLLAR_VOL = 3.0, 250_000
COST, CASH_COST = 0.0040, 0.0005
DELIST_HAIRCUT, DELIST_PRICE = 0.30, 5.0


def panel(px):
    """Wide daily matrices (dates x tickers) for adjusted close, raw close, cap, dollar volume."""
    w = lambda col: px.pivot(index="date", columns="ticker", values=col).sort_index()
    close, raw, cap = w("closeadj"), w("closeunadj"), w("marketcap")
    dvol = (raw * w("volume")).rolling(20, min_periods=15).mean()
    return {"close": close, "raw": raw, "cap": cap.ffill(limit=5), "dvol": dvol}


def eligible(P, date, tickers=None):
    """Boolean Series: small, priced and liquid on `date` (data up to that date only)."""
    cap, raw, dvol = P["cap"].loc[date], P["raw"].loc[date], P["dvol"].loc[date]
    ok = cap.between(MIN_CAP, MAX_CAP) & (raw >= MIN_PRICE) & (dvol >= MIN_DOLLAR_VOL)
    return ok if tickers is None else ok.reindex(tickers, fill_value=False)


def _decision_day(P, when):
    """Last trading day on or before `when` (a filing made after the close is still only acted
    on at the next close, which the simulator enforces)."""
    idx = P["close"].index
    i = idx.searchsorted(when, side="right") - 1
    return idx[i] if i >= 0 else None


# ---------- candidate 18: post-earnings announcement drift ----------

def sue_events(sf1):
    q = sf1[sf1["dimension"] == "ARQ"].dropna(subset=["eps"]).sort_values(["ticker", "calendardate"])
    q = q.drop_duplicates(["ticker", "calendardate"], keep="first")  # first filing, not restatement
    out = []
    for t, g in q.groupby("ticker"):
        g = g.set_index("calendardate")
        prior = g["eps"].reindex(g.index - pd.DateOffset(years=1))
        diff = pd.Series(g["eps"].values - prior.values, index=g.index)
        sd = diff.shift(1).rolling(8, min_periods=6).std()
        sue = diff / sd
        e = pd.DataFrame({"ticker": t, "datekey": g["datekey"].values, "sue": sue.values})
        out.append(e.replace([np.inf, -np.inf], np.nan).dropna())
    return pd.concat(out, ignore_index=True).sort_values("datekey") if out else pd.DataFrame(
        columns=["ticker", "datekey", "sue"])


def pead_entries(P, sf1, hold=60):
    """List of (signal_date, ticker, hold_days). Threshold = 90th percentile of eligible SUEs
    filed in the 365 days before the event (never including the event itself)."""
    ev = sue_events(sf1)
    rows, hist = [], []  # hist: (datekey, sue) of eligible past events
    for e in ev.itertuples():
        d = _decision_day(P, e.datekey)
        if d is None or e.ticker not in P["close"].columns or not eligible(P, d, [e.ticker]).iloc[0]:
            continue
        window = [s for k, s in hist if e.datekey - pd.Timedelta(days=365) <= k < e.datekey]
        if len(window) >= 50 and e.sue > np.quantile(window, 0.9):
            rows.append((d, e.ticker, hold))
        hist.append((e.datekey, e.sue))
        if len(hist) > 50_000:
            hist = hist[-20_000:]
    return rows


# ---------- candidate 19: Piotroski F-score on small value stocks ----------

def fscore(cur, prev):
    roa, roa0 = cur.netinc / cur.assets, prev.netinc / prev.assets
    tests = [roa > 0, cur.ncfo > 0, roa > roa0, cur.ncfo > cur.netinc,
             cur.debtnc / cur.assets < prev.debtnc / prev.assets,
             cur.assetsc / cur.liabilitiesc > prev.assetsc / prev.liabilitiesc,
             cur.sharesbas <= prev.sharesbas,
             cur.gp / cur.revenue > prev.gp / prev.revenue,
             cur.revenue / cur.assets > prev.revenue / prev.assets]
    return int(sum(bool(x) for x in tests if pd.notna(x)))


def fscore_portfolios(P, sf1, start_year=2000, min_f=8, max_f=9):
    """{formation_date: [tickers]} at each June month-end."""
    a = sf1[sf1["dimension"] == "ARY"].sort_values(["ticker", "reportperiod", "datekey"])
    a = a.drop_duplicates(["ticker", "reportperiod"], keep="first")
    idx = P["close"].index
    out = {}
    for y in range(start_year, idx[-1].year + 1):
        june = idx[(idx.year == y) & (idx.month == 6)]
        if not len(june):
            continue
        d = june[-1]
        avail = a[(a["datekey"] <= d) & (a["reportperiod"] <= d - pd.DateOffset(months=4))]
        last2 = avail.groupby("ticker").tail(2)
        elig = eligible(P, d)
        cands = []
        for t, g in last2.groupby("ticker"):
            if len(g) < 2 or not elig.get(t, False):
                continue
            prev, cur = g.iloc[0], g.iloc[1]
            if (cur.reportperiod - prev.reportperiod).days > 400 or not cur.equity > 0:
                continue
            cands.append((t, cur.equity / P["cap"].loc[d, t], fscore(cur, prev)))
        if not cands:
            out[d] = []
            continue
        c = pd.DataFrame(cands, columns=["ticker", "bm", "f"])
        value = c[c["bm"] >= c["bm"].quantile(0.8)]
        out[d] = sorted(value.loc[value["f"].between(min_f, max_f), "ticker"])
    return out


# ---------- simulator ----------

def simulate(P, cash_px, orders, cost=COST, cash_cost=CASH_COST, start_capital=1000.0):
    """orders: list of (signal_date, action, payload)
        ("enter", (ticker, weight, hold_days or None))  weight of current equity
        ("rebalance", {ticker: weight})                  sell all stock, buy these weights
    Fills at the next trading day's close. Idle money is held in cash_px (SHY).
    Returns (equity Series, number of positions entered)."""
    close = P["close"]
    idx = close.index
    pos = {}  # ticker -> [units, exit_index or None]
    cash_units = start_capital / cash_px.loc[idx[0]]
    by_fill = {}
    for sig, act, pay in orders:
        i = idx.searchsorted(sig, side="right")  # next trading day after the signal
        if i < len(idx):
            by_fill.setdefault(i, []).append((act, pay))
    last_valid = close.apply(lambda s: s.last_valid_index())
    px = close.ffill()
    entered, eq = 0, {}

    def cash_val(i):
        return cash_units * cash_px.iloc[i]

    def sell(t, i, price):
        nonlocal cash_units
        units = pos.pop(t)[0]
        proceeds = units * price * (1 - cost)
        cash_units += proceeds * (1 - cash_cost) / cash_px.iloc[i]

    def buy(t, i, amount, exit_i):
        nonlocal cash_units, entered
        amount = min(amount, cash_val(i))
        if amount <= 0 or not np.isfinite(px.iat[i, px.columns.get_loc(t)]):
            return
        cash_units -= amount / cash_px.iloc[i]
        units = amount * (1 - cash_cost) * (1 - cost) / px.at[idx[i], t]
        if t in pos:
            pos[t][0] += units
        else:
            pos[t] = [units, exit_i]
            entered += 1

    for i, d in enumerate(idx):
        # delistings: a held stock with no price after its last trading day
        for t in [t for t in pos if last_valid[t] is not None and last_valid[t] < d]:
            last = px.at[last_valid[t], t]
            raw_last = P["raw"].at[last_valid[t], t]
            sell(t, i, last * (1 - DELIST_HAIRCUT) if raw_last < DELIST_PRICE else last)
        for t in [t for t, (u, x) in pos.items() if x is not None and x <= i]:
            sell(t, i, px.at[d, t])
        for act, pay in by_fill.get(i, []):
            if act == "enter":
                t, w, hold = pay
                if t in pos or t not in px.columns or pd.isna(close.at[d, t]):
                    continue
                total = cash_val(i) + sum(u * px.at[d, k] for k, (u, _) in pos.items())
                buy(t, i, w * total, None if hold is None else i + hold)
            else:  # rebalance
                for t in list(pos):
                    sell(t, i, px.at[d, t])
                total = cash_val(i)
                for t, w in pay.items():
                    if t in px.columns and pd.notna(close.at[d, t]):
                        buy(t, i, w * total, None)
        eq[d] = cash_val(i) + sum(u * px.at[d, k] for k, (u, _) in pos.items())
    return pd.Series(eq), entered


def pead_orders(entries, slots=20):
    """Equal-weight slots; a signal is skipped when all slots are full (tracked here from the
    hold length so the rule does not depend on fills)."""
    orders, open_until = [], []
    for d, t, hold in sorted(entries):
        open_until = [x for x in open_until if x > d]
        if len(open_until) >= slots:
            continue
        orders.append((d, "enter", (t, 1 / slots, hold)))
        open_until.append(d + pd.tseries.offsets.BDay(hold + 1))
    return orders


def fscore_orders(portfolios, min_names=5):
    return [(d, "rebalance", {t: 1 / max(len(n), min_names) for t in n})
            for d, n in sorted(portfolios.items())]
