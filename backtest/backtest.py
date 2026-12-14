"""Backtest the plan's strategies against SPY buy-and-hold.

Usage:
  pip install pandas numpy
  python backtest.py --download --source yahoo   # fetch prices into ./data, then run
  python backtest.py --download                  # same, trying Stooq first, Yahoo as fallback
  python backtest.py                             # rerun on ./data/close.csv and ./data/open.csv

All strategies are long-only, fractional shares, $1,000 start.
Signals use data up to day t's close; trades fill at t+1 (close for monthly
strategies, open for mean reversion). Costs are charged on traded notional.
"""
import argparse, os, sys
import numpy as np, pandas as pd

START_CAPITAL = 1000.0
TREND = ["SPY", "EFA", "IEF", "GLD", "DBC", "VNQ"]
SECTORS = ["XLK", "XLF", "XLV", "XLE", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC"]
MR = ["SPY", "QQQ"]
# Large US stocks from the mid-2000s large-cap list that still trade today. Picking from an
# older list cuts look-back bias, but names that went bust or were acquired are missing from
# Yahoo, so stock results still look better than reality.
STOCKS = ["XOM", "GE", "MSFT", "C", "BAC", "WMT", "PG", "JNJ", "PFE", "AIG", "IBM", "INTC",
          "CSCO", "JPM", "KO", "PEP", "CVX", "MO", "VZ", "T", "HD", "WFC", "MRK", "ORCL",
          "AMGN", "QCOM", "UPS", "COP", "BA", "MMM", "ABT", "MDT", "UNH", "HPQ", "LLY", "BMY",
          "DIS", "MCD", "CMCSA", "TXN", "GS", "MS", "F", "AAPL", "AMZN", "GOOGL", "NVDA",
          "LOW", "CAT", "HON", "UNP", "SLB", "EMC" ]
STOCKS = [t for t in STOCKS if t != "EMC"]
CASH = "SHY"  # 1-3y Treasuries; BIL starts 2007, SHY 2002
COST_BPS = {t: 5 for t in ["SPY", "QQQ", "IEF", "SHY", "BIL", "EFA"]}  # per side
DEFAULT_COST = 10
ALL = sorted(set(TREND + SECTORS + MR + STOCKS + [CASH, "BIL"]))


def _stooq(t):
    """Daily OHLC CSV from Stooq (symbol like spy.us). Returns DataFrame or None."""
    import io, urllib.request
    url = f"https://stooq.com/q/d/l/?s={t.lower()}.us&i=d"
    with urllib.request.urlopen(url, timeout=30) as r:
        txt = r.read().decode()
    if not txt.startswith("Date"):
        return None  # Stooq answers with a text message (no data, limit or key needed)
    df = pd.read_csv(io.StringIO(txt), parse_dates=["Date"], index_col="Date")
    return df[["Open", "Close"]]


def _yahoo_chart(t):
    """Daily bars from Yahoo's chart API (query1, then query2). No cookie or consent page
    needed. Close is dividend- and split-adjusted; Open is scaled by the same factor."""
    import json, time, urllib.request
    q = f"/v8/finance/chart/{t}?period1=883612800&period2={int(time.time())}&interval=1d&events=div%2Csplit"
    last = None
    for host in ("query1.finance.yahoo.com", "query2.finance.yahoo.com"):
        try:
            req = urllib.request.Request(f"https://{host}{q}", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                res = json.load(r)["chart"]["result"][0]
            break
        except Exception as e:
            last = e
    else:
        raise last
    idx = pd.to_datetime(res["timestamp"], unit="s").normalize()
    quote = res["indicators"]["quote"][0]
    raw_close = pd.Series(quote["close"], index=idx, dtype=float)
    adj = pd.Series(res["indicators"]["adjclose"][0]["adjclose"], index=idx, dtype=float)
    factor = adj / raw_close
    df = pd.DataFrame({"Open": pd.Series(quote["open"], index=idx, dtype=float) * factor,
                       "Close": adj})
    return df[~df.index.duplicated(keep="last")].dropna(subset=["Close"])


def _yahoo(tickers):
    close, opn = {}, {}
    for t in tickers:
        try:
            df = _yahoo_chart(t)
            close[t], opn[t] = df["Close"], df["Open"]
        except Exception as e:
            print(f"yahoo {t}: {e.__class__.__name__}: {e}", file=sys.stderr)
    return pd.DataFrame(close), pd.DataFrame(opn)


def download(path="data", source="stooq"):
    """Fetch daily prices into path/close.csv and path/open.csv.
    Stooq first, one symbol at a time; anything it can't serve falls back to Yahoo."""
    os.makedirs(path, exist_ok=True)
    close, opn, missing = {}, {}, []
    if source == "stooq":
        for t in ALL:
            try:
                df = _stooq(t)
            except Exception as e:  # network refusal, timeout
                print(f"stooq {t}: {e.__class__.__name__}: {e}", file=sys.stderr)
                df = None
            if df is None or df.empty:
                missing.append(t)
                if t == ALL[0]:  # first symbol refused: Stooq is not serving CSVs here
                    missing = list(ALL)
                    break
            else:
                close[t], opn[t] = df["Close"], df["Open"]
    else:
        missing = list(ALL)
    if missing:
        print(f"falling back to Yahoo for {len(missing)} symbols", file=sys.stderr)
        c, o = _yahoo(missing)
        for t in missing:
            if t in c and c[t].notna().any():
                close[t], opn[t] = c[t], o[t]
    if not close:
        sys.exit("No prices downloaded. Check network access to stooq.com or Yahoo Finance.")
    pd.DataFrame(close).sort_index().to_csv(f"{path}/close.csv")
    pd.DataFrame(opn).sort_index().to_csv(f"{path}/open.csv")
    got = sorted(close)
    print(f"downloaded {len(got)} of {len(ALL)} symbols; missing: {sorted(set(ALL) - set(got))}",
          file=sys.stderr)


def check_dividends(close):
    """Warn if SPY prices look price-only. SPY's total return 2010-2019 was about 13.4% a year,
    price only about 11.2%."""
    s = close["SPY"].dropna().loc["2010-01-01":"2019-12-31"]
    if len(s) > 2000:
        cagr = (s.iloc[-1] / s.iloc[0]) ** (1 / ((s.index[-1] - s.index[0]).days / 365.25)) - 1
        if cagr < 0.125:
            print(f"WARNING: SPY 2010-2019 growth {cagr:.1%}/yr looks like prices without dividends;"
                  " results will understate dividend-heavy assets.", file=sys.stderr)


def load(path="data"):
    c = pd.read_csv(f"{path}/close.csv", index_col=0, parse_dates=True).sort_index()
    o = pd.read_csv(f"{path}/open.csv", index_col=0, parse_dates=True).sort_index()
    return c, o.reindex_like(c)


def month_ends(idx):
    s = pd.Series(idx, index=idx)
    return set(s.groupby([idx.year, idx.month]).max())


# ---------- signals: each returns target weights decided at day t's close ----------

def w_buy_hold(close, sym="SPY"):
    w = pd.DataFrame(0.0, index=close.index, columns=close.columns)
    w[sym] = 1.0
    return w.where(close[sym].notna(), 0.0)


def w_trend(close, rule="tsmom", lookback=252, vol_win=60, cap=0.30):
    """Hold assets with positive 12m excess return (tsmom) or price > 10m SMA (sma).
    Inverse-vol weights across the TREND universe, capped; rest to CASH. Monthly."""
    me = month_ends(close.index)
    rets = close.pct_change()
    w = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
    for d in close.index:
        if d not in me:
            continue
        hist = close.loc[:d]
        row = pd.Series(0.0, index=close.columns)
        avail = [t for t in TREND if hist[t].notna().sum() > lookback + 1]
        if not avail or hist[CASH].notna().sum() < lookback + 1:
            continue
        cash_ret = hist[CASH].iloc[-1] / hist[CASH].iloc[-1 - lookback] - 1
        on = []
        for t in avail:
            if rule == "tsmom":
                r = hist[t].iloc[-1] / hist[t].iloc[-1 - lookback] - 1
                if r > cash_ret:
                    on.append(t)
            else:
                m = hist[t].resample("ME").last().dropna()
                if len(m) >= 10 and m.iloc[-1] > m.iloc[-10:].mean():
                    on.append(t)
        inv = 1 / (rets.loc[:d, avail].iloc[-vol_win:].std())
        base = inv / inv.sum()  # risk budget across all available assets
        for t in on:
            row[t] = min(base[t], cap)
        row[CASH] = 1 - row.sum()
        w.loc[d] = row
    return w.ffill().fillna(0.0)


def w_sectors(close, top=3, filt=True):
    """Top-N sectors by 12-1 month return, equal weight; to CASH if SPY < 10m SMA."""
    me = month_ends(close.index)
    w = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
    for d in close.index:
        if d not in me:
            continue
        m = close.loc[:d].resample("ME").last()
        if len(m) < 13:
            continue
        row = pd.Series(0.0, index=close.columns)
        spy = m["SPY"].dropna()
        risk_off = filt and len(spy) >= 10 and spy.iloc[-1] < spy.iloc[-10:].mean()
        mom = (m[SECTORS].iloc[-2] / m[SECTORS].iloc[-13] - 1).dropna()
        if risk_off or len(mom) < top:
            row[CASH] = 1.0
        else:
            for t in mom.nlargest(top).index:
                row[t] = 1.0 / top
        w.loc[d] = row
    return w.ffill().fillna(0.0)


def w_stock_mom(close, top=10, filt=True):
    """Top-N stocks by 12-1 month return, equal weight, monthly; to CASH if SPY < 10m SMA."""
    me = month_ends(close.index)
    names = [t for t in STOCKS if t in close.columns]
    w = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
    for d in close.index:
        if d not in me:
            continue
        m = close.loc[:d].resample("ME").last()
        if len(m) < 13:
            continue
        row = pd.Series(0.0, index=close.columns)
        spy = m["SPY"].dropna()
        risk_off = filt and len(spy) >= 10 and spy.iloc[-1] < spy.iloc[-10:].mean()
        mom = (m[names].iloc[-2] / m[names].iloc[-13] - 1).dropna()
        if risk_off or len(mom) < top:
            row[CASH] = 1.0
        else:
            for t in mom.nlargest(top).index:
                row[t] = 1.0 / top
        w.loc[d] = row
    return w.ffill().fillna(0.0)


def w_spy_timing(close):
    """Faber's single-asset rule: hold SPY when its month-end close is above its 10-month
    average, otherwise CASH."""
    me = month_ends(close.index)
    w = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
    for d in close.index:
        if d not in me:
            continue
        m = close["SPY"].loc[:d].resample("ME").last().dropna()
        if len(m) < 10:
            continue
        row = pd.Series(0.0, index=close.columns)
        row["SPY" if m.iloc[-1] > m.iloc[-10:].mean() else CASH] = 1.0
        w.loc[d] = row
    return w.ffill().fillna(0.0)


def rsi(s, n=2):
    d = s.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def w_meanrev(close, entry=10, max_days=10):
    """Each of SPY, QQQ gets half the sleeve. Long when close > 200d SMA and RSI(2) < entry;
    exit when close > 5d SMA or after max_days. Idle money sits in CASH."""
    w = pd.DataFrame(0.0, index=close.index, columns=close.columns)
    for t in MR:
        s = close[t]
        sma200, sma5, r = s.rolling(200).mean(), s.rolling(5).mean(), rsi(s)
        pos, held = 0, 0
        for i, d in enumerate(s.index):
            if pd.isna(s.iloc[i]) or pd.isna(sma200.iloc[i]):
                continue
            if pos:
                held += 1
                if s.iloc[i] > sma5.iloc[i] or held >= max_days:
                    pos, held = 0, 0
            elif s.iloc[i] > sma200.iloc[i] and r.iloc[i] < entry:
                pos, held = 1, 0
            w.loc[d, t] = 0.5 * pos
    w[CASH] = 1 - w[MR].sum(axis=1)
    return w


# ---------- engine ----------

def run(close, open_, target, fill="close", cost_mult=1.0, rebal=None):
    """Daily simulation. target at t is traded at t+1 (close or open). Returns equity series.
    rebal: optional set of signal dates on which to trade back to target even if the target
    weights did not change (fixed-weight mixes). Default None: trade only on a change."""
    cols = close.columns
    cost = pd.Series({c: COST_BPS.get(c, DEFAULT_COST) / 1e4 * cost_mult for c in cols})
    px_c = close.ffill()
    px_o = open_.fillna(close).ffill()
    tgt = target.shift(1)  # decided yesterday, executed today
    # Start on the first day the target is fully invested AND every asset it holds has a
    # price (SHY only starts in 2002; before that a cash weight would buy nothing).
    # Every strategy can rotate into CASH at any month-end, so none starts before CASH trades.
    priced = ~((tgt > 0) & px_c.isna()).any(axis=1) & close[CASH].notna().cummax()
    start = tgt.index[(tgt.sum(axis=1) > 0.99) & priced][0]
    eq, units = START_CAPITAL, pd.Series(0.0, index=cols)
    out, last_w, traded, prev_d = {}, None, 0.0, None
    for d in tgt.loc[start:].index:
        w = tgt.loc[d]
        px_fill = (px_o if fill == "open" else px_c).loc[d]
        val_at_fill = (units * px_fill).fillna(0).sum() if units.any() else eq
        due = rebal is not None and prev_d in rebal
        if last_w is None or due or not w.equals(last_w):
            new_units = (w * val_at_fill / px_fill).fillna(0.0)
            notional = ((new_units - units).abs() * px_fill).fillna(0).sum()
            fee = ((new_units - units).abs() * px_fill * cost).fillna(0).sum()
            traded += notional
            units = new_units * (1 - fee / max(val_at_fill, 1e-9))
            last_w = w
        eq = (units * px_c.loc[d]).fillna(0).sum()
        if eq <= 0:
            raise RuntimeError(f"equity fell to {eq} on {d.date()}: a held asset has no price")
        out[d] = eq
        prev_d = d
    s = pd.Series(out)
    s.attrs["turnover"] = traded / START_CAPITAL / max((s.index[-1] - s.index[0]).days / 365.25, 1e-9)
    return s


def stats(eq, cash_eq=None):
    r = eq.pct_change().dropna()
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    cagr = (eq.iloc[-1] / eq.iloc[0]) ** (1 / yrs) - 1
    vol = r.std() * np.sqrt(252)
    rf = 0.0
    if cash_eq is not None:
        cr = cash_eq.reindex(eq.index).ffill().pct_change().dropna()
        rf = cr.mean() * 252
    sharpe = (r.mean() * 252 - rf) / vol if vol else np.nan
    dd = (eq / eq.cummax() - 1).min()
    return {"CAGR %": 100 * cagr, "Vol %": 100 * vol, "Sharpe": sharpe,
            "MaxDD %": 100 * dd, "End $": eq.iloc[-1] / eq.iloc[0] * START_CAPITAL}


def rebase(eq, a, b):
    e = eq.loc[a:b]
    return e / e.iloc[0] * START_CAPITAL


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--download", action="store_true")
    ap.add_argument("--source", default="stooq", choices=["stooq", "yahoo"])
    ap.add_argument("--data", default="data")
    ap.add_argument("--split", default="2018-01-01", help="start of out-of-sample period")
    a = ap.parse_args(argv)
    if a.download:
        download(a.data, a.source)
    close, open_ = load(a.data)
    check_dividends(close)
    cash = close[CASH].dropna()
    strategies = {
        "SPY buy and hold": (w_buy_hold(close), "close"),
        "60/40 SPY/IEF": (None, "close"),
        "Trend (12m TSMOM)": (w_trend(close, "tsmom"), "close"),
        "Trend (10m SMA)": (w_trend(close, "sma"), "close"),
        "Sector momentum + filter": (w_sectors(close), "close"),
        "Sector momentum, no filter": (w_sectors(close, filt=False), "close"),
        "Index mean reversion": (w_meanrev(close), "open"),
        "SPY 10m SMA timing": (w_spy_timing(close), "close"),
        "Stock momentum top 10 + filter": (w_stock_mom(close), "close"),
    }
    w6040 = pd.DataFrame(0.0, index=close.index, columns=close.columns)
    me = month_ends(close.index)
    for d in close.index:
        if d in me and close.loc[d, ["SPY", "IEF"]].notna().all():
            w6040.loc[d, "SPY"], w6040.loc[d, "IEF"] = 0.6, 0.4
    w6040 = w6040.replace(0.0, np.nan).where(w6040.sum(axis=1) > 0).ffill().fillna(0.0)
    strategies["60/40 SPY/IEF"] = (w6040, "close")
    blend = 0.5 * strategies["Trend (12m TSMOM)"][0] + 0.35 * strategies["Sector momentum + filter"][0] \
        + 0.15 * strategies["Index mean reversion"][0]
    strategies["Blend 50/35/15"] = (blend, "close")

    eqs, eqs2x = {}, {}
    for name, (w, fill) in strategies.items():
        eqs[name] = run(close, open_, w, fill)
        eqs2x[name] = run(close, open_, w, fill, cost_mult=2.0)
    common = max(e.index[0] for e in eqs.values())
    end = min(e.index[-1] for e in eqs.values())
    split = pd.Timestamp(a.split)
    periods = {"Full": (common, end), "In-sample": (common, split - pd.Timedelta(days=1)),
               "Out-of-sample": (split, end)}
    pd.set_option("display.width", 200)
    for pname, (s, e) in periods.items():
        rows = {n: stats(rebase(eq, s, e), cash) for n, eq in eqs.items()}
        df = pd.DataFrame(rows).T.round(2)
        print(f"\n== {pname}: {s.date()} to {e.date()} ==")
        print(df.to_string())
    rows = {n: stats(rebase(eq, split, end), cash) for n, eq in eqs2x.items()}
    print(f"\n== Out-of-sample at double costs ==")
    print(pd.DataFrame(rows).T.round(2).to_string())
    mrw = strategies["Index mean reversion"][0]
    trades = {t: int(((mrw[t] > 0) & (mrw[t].shift(1).fillna(0) == 0)).sum()) for t in MR}
    print("\nMean reversion trades:", trades)
    print("\nTurnover (x per year):", {n: round(e.attrs["turnover"], 1) for n, e in eqs.items()})
    # yearly returns
    yr = pd.DataFrame({n: rebase(eq, common, end).resample("YE").last().pct_change() * 100
                       for n, eq in eqs.items()}).round(1)
    print("\n== Calendar-year returns % ==")
    print(yr.to_string())
    pd.DataFrame({n: rebase(eq, common, end) for n, eq in eqs.items()}).to_csv("equity_curves.csv")
    print("\nNote: stock momentum picks from a list of large companies that still trade today,"
          " so its results are biased upward.")


if __name__ == "__main__":
    main()
