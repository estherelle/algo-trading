"""Run 4: S&P 500 momentum on point-in-time membership (docs/preregistration-run4.md).

  python bigcap/run4.py --coverage    # data checks only, prints no returns
  python bigcap/run4.py > backtest/results_run4.txt    # the one real run
"""
import argparse, concurrent.futures as cf, json, os, sys, time, urllib.request
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "backtest"))
import backtest as b             # noqa: E402
from candidates import dsr       # noqa: E402

D = os.path.join(HERE, "..", "data", "sp500")
SPLIT, START = pd.Timestamp("2018-01-01"), pd.Timestamp("2003-01-01")
N_TRIALS = 18
COST = 0.0010


def yahoo_both(t):
    """Adjusted and raw daily close from Yahoo's chart API."""
    q = f"/v8/finance/chart/{t}?period1=883612800&period2={int(time.time())}&interval=1d&events=div%2Csplit"
    req = urllib.request.Request("https://query1.finance.yahoo.com" + q, headers={"User-Agent": "Mozilla/5.0"})
    res = json.load(urllib.request.urlopen(req, timeout=30))["chart"]["result"][0]
    idx = pd.to_datetime(res["timestamp"], unit="s").normalize()
    df = pd.DataFrame({"adj": res["indicators"]["adjclose"][0]["adjclose"],
                       "raw": res["indicators"]["quote"][0]["close"]}, index=idx, dtype=float)
    return df[~df.index.duplicated(keep="last")].dropna()


def load_prices():
    cov = pd.read_csv(f"{D}/yahoo_coverage.csv", parse_dates=["first", "s", "e"])
    need_t = set(pd.read_csv(f"{D}/need_tiingo.csv")["ticker"])
    window = cov["e"].isna() | (cov["e"] >= "2002-06-01")
    yahoo_t = sorted(set(cov.loc[window, "ticker"]) - need_t)
    cache = f"{D}/yahoo"
    os.makedirs(cache, exist_ok=True)

    def get_y(t):
        p = f"{cache}/{t}.csv"
        if not os.path.exists(p):
            try:
                yahoo_both(t.replace(".", "-")).to_csv(p)
            except Exception:
                return t, None
        return t, pd.read_csv(p, index_col=0, parse_dates=True)

    adj, raw, src = {}, {}, {}
    with cf.ThreadPoolExecutor(8) as ex:
        for t, df in ex.map(get_y, yahoo_t):
            if df is not None and len(df):
                adj[t], raw[t], src[t] = df["adj"], df["raw"], "yahoo"
    for t in need_t:
        p = f"{D}/tiingo/{t}.csv"
        if os.path.exists(p):
            df = pd.read_csv(p, parse_dates=["date"]).set_index("date")
            df.index = df.index.tz_localize(None) if df.index.tz is not None else df.index
            adj[t], raw[t], src[t] = df["adjClose"], df["close"], "tiingo"
    for x, y in renames(set(adj)).items():
        if y in adj:
            adj[x], raw[x], src[x] = adj[y], raw[y], f"renamed to {y}"
    A = pd.DataFrame(adj).sort_index()
    R = pd.DataFrame(raw).reindex_like(A)
    return A, R, src


def _norm(name):
    w = "".join(ch if ch.isalnum() else " " for ch in str(name).upper()).split()
    drop = {"INC", "CORP", "CORPORATION", "CO", "COMPANY", "COMPANIES", "LTD", "PLC", "THE"}
    return " ".join(x for x in w if x not in drop)


def renames(have):
    """Run 4 amendment 1, rule 1: tickers with no prices that left the index within 3 days of
    exactly one ticker joining, whose Tiingo company name matches that ticker's SEC name."""
    mem = pd.read_csv(f"{D}/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
    sec = pd.read_csv(os.path.join(HERE, "..", "data", "sec", "companies.csv"))
    names = {}
    for _, r in sec.iterrows():
        for t in str(r.tickers).split("|"):
            names.setdefault(t.replace("-", "."), set()).update(
                _norm(n) for n in [r["name"]] + str(r.former_names).split("|") if n != "nan")
    out = {}
    for _, r in mem.dropna(subset=["end_date"]).iterrows():
        meta = f"{D}/tiingo/{r.ticker}.meta.json"
        if r.ticker in have or not os.path.exists(meta):
            continue
        y = mem[(mem.start_date - r.end_date).abs() <= pd.Timedelta(days=3)]
        x_name = _norm(json.load(open(meta)).get("name", ""))
        if len(y) == 1 and x_name and x_name in names.get(y.ticker.iloc[0], set()):
            out[r.ticker] = y.ticker.iloc[0]
    return out


def apply_delisting(A, R, data_end):
    """A series that stops more than 5 trading days before the data's end is treated as
    delisted: the next day it is worth its last close, minus 30% if that close was under $5."""
    A = A.copy()
    for t in A.columns:
        last = A[t].last_valid_index()
        if last is None or last >= data_end - pd.Timedelta(days=7):
            continue
        i = A.index.get_loc(last)
        if i + 1 < len(A):
            cut = 0.7 if R.at[last, t] < 5 else 1.0
            A.iloc[i + 1, A.columns.get_loc(t)] = A.at[last, t] * cut
    return A.ffill()


def members_at(mem, d):
    m = mem[(mem["start_date"] <= d) & (mem["end_date"].isna() | (mem["end_date"] > d))]
    return set(m["ticker"])


def coverage(A, mem, me):
    tot = hit = 0
    missing = {}
    for d in me:
        if d < START:
            continue
        for t in members_at(mem, d):
            tot += 1
            if t in A.columns and pd.notna(A.at[d, t]):
                hit += 1
            else:
                missing[t] = missing.get(t, 0) + 1
    return hit / tot, tot, missing


def coverage_by_year(A, mem, me):
    hit, tot = {}, {}
    for d in me:
        for t in members_at(mem, d):
            tot[d.year] = tot.get(d.year, 0) + 1
            hit[d.year] = hit.get(d.year, 0) + (t in A.columns and pd.notna(A.at[d, t]))
    return pd.Series({y: hit[y] / tot[y] for y in tot}).sort_index()


def choose_start(A, mem, me):
    """Run 4 amendment 1, rule 2: start of the test window from coverage only."""
    global START
    cov, tot, missing = coverage(A, mem, me)
    by_year = coverage_by_year(A, mem, [d for d in me if d >= pd.Timestamp("2003-01-01")])
    print("coverage by year:", by_year.round(3).to_dict())
    if cov < 0.95:
        ok = by_year >= 0.95
        bad = ok.index[~ok]
        y = (bad.max() + 1) if len(bad) else by_year.index.min()
        if y > 2012:
            return None
        START = pd.Timestamp(f"{y}-01-01")
        cov, tot, missing = coverage(A, mem, me)
    return cov, tot, missing


def w_momentum(A, spy, mem, me, top=10, filt=True):
    m = A.loc[sorted(me)]
    s = spy.reindex(m.index)
    w = pd.DataFrame(np.nan, index=A.index, columns=A.columns)
    for i, d in enumerate(m.index):
        if i < 13 or d < START:
            continue
        row = pd.Series(0.0, index=A.columns)
        risk_off = filt and s.iloc[i] < s.iloc[i - 9:i + 1].mean()
        names = [t for t in members_at(mem, d) if t in A.columns]
        mom = (m[names].iloc[i - 1] / m[names].iloc[i - 12] - 1).dropna()
        mom = mom[m.loc[d, mom.index].notna()]
        if risk_off or len(mom) < top:
            row[b.CASH] = 1.0
        else:
            for t in mom.nlargest(top).index:
                row[t] = 1.0 / top
        w.loc[d] = row
    return w.ffill().fillna(0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--coverage", action="store_true")
    a = ap.parse_args()
    mem = pd.read_csv(f"{D}/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
    A, R, src = load_prices()
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SHY"]})
    A = A.drop(columns=[c for c in ("SPY", "SHY") if c in A], errors="ignore")
    idx = etf.index[etf.index >= "1998-01-01"]
    A, R = A.reindex(idx), R.reindex(idx)
    me = sorted(b.month_ends(idx))[:-1]  # drop the current, unfinished month
    got = choose_start(A, mem, me)
    if got is None:
        sys.exit("No start year in 2003-2012 has 95% coverage in every later year: stopping without results.")
    cov, tot, missing = got
    print("renamed:", {t: v for t, v in src.items() if v.startswith("renamed")})
    worst = sorted(missing.items(), key=lambda x: -x[1])[:15]
    print(f"prices: {sum(v == 'yahoo' for v in src.values())} Yahoo, {sum(v == 'tiingo' for v in src.values())} Tiingo; "
          f"member-month coverage from {START.date()}: {cov:.1%} of {tot}; most-missing: {worst}")
    if a.coverage:
        return
    if cov < 0.95:
        sys.exit("Coverage below the pre-registered 95%: stopping without results.")
    A = apply_delisting(A, R, idx[-1])
    close = A.join(etf)
    close = close.loc[:, close.notna().any()]
    b.COST_BPS.update({t: COST * 1e4 for t in A.columns})
    cash = close[b.CASH].dropna()

    def run(top, filt, mult=1.0):
        w = w_momentum(close, close["SPY"], mem, me, top, filt)
        return b.run(close, close, w, "close", mult)

    eqs = {"SPY buy and hold": b.run(close, close, b.w_buy_hold(close), "close"),
           "18 S&P 500 momentum top 10 + filter": run(10, True)}
    eq2 = run(10, True, 2.0)
    s0 = max(e.index[0] for e in eqs.values())
    end = idx[-1]
    st = lambda e, x, y: b.stats(b.rebase(e, x, y), cash)
    ins = {n: st(e, s0, SPLIT - pd.Timedelta(days=1)) for n, e in eqs.items()}
    oos = {n: st(e, SPLIT, end) for n, e in eqs.items()}
    pd.set_option("display.width", 220)
    for nm, t in [("In-sample", ins), ("Out-of-sample", oos)]:
        print(f"\n== {nm} ==\n" + pd.DataFrame(t).T.round(2).to_string())
    yearly = pd.DataFrame({n: b.rebase(e, s0, end).resample("YE").last().pct_change() * 100
                           for n, e in eqs.items()}).iloc[1:].round(1)
    print("\n== Calendar-year returns % ==\n" + yearly.to_string())

    n = "18 S&P 500 momentum top 10 + filter"
    spy_r = b.rebase(eqs["SPY buy and hold"], SPLIT, end).pct_change()
    prev = []
    for f in ("equity_curves.csv", "equity_curves_run2.csv"):
        e = pd.read_csv(os.path.join(HERE, "..", "backtest", f), index_col=0, parse_dates=True)
        prev += [b.rebase(e[c], SPLIT, end).pct_change() - spy_r for c in e if c != "SPY buy and hold"]
    ex = (b.rebase(eqs[n], SPLIT, end).pct_change() - spy_r).dropna()
    srs = [x.mean() / x.std() for x in prev] + [ex.mean() / ex.std()]
    assert len(srs) == N_TRIALS - 1, len(srs)
    d = dsr(ex, srs, N_TRIALS)
    o, i, o2 = oos[n], ins[n], st(eq2, SPLIT, end)
    nb = {f"top {k}": st(run(k, True), SPLIT, end)["Sharpe"] for k in (5, 20)}
    tests = [
        ("OOS Sharpe >= 0.5 and >= SPY", o["Sharpe"] >= 0.5 and o["Sharpe"] >= oos["SPY buy and hold"]["Sharpe"]),
        ("OOS max DD smaller than SPY", o["MaxDD %"] > oos["SPY buy and hold"]["MaxDD %"]),
        ("OOS 2x-cost Sharpe >= 0.3", o2["Sharpe"] >= 0.3),
        ("In-sample Sharpe > 0 and > SPY", i["Sharpe"] > 0 and i["Sharpe"] > ins["SPY buy and hold"]["Sharpe"]),
        (">= 60% positive years", (yearly[n] > 0).mean() >= 0.6),
        ("Deflated Sharpe >= 0.95", d >= 0.95),
        ("Neighbors keep 70% of Sharpe", all(v >= 0.7 * o["Sharpe"] for v in nb.values())),
    ]
    failed = [t for t, ok in tests if not ok]
    print(f"\n{n}: OOS 2x-cost Sharpe {o2['Sharpe']:.2f}, DSR {d:.3f}, neighbors {nb}")
    print("   ", "PASS" if not failed else "fail: " + "; ".join(failed))
    pd.DataFrame({k: b.rebase(e, s0, end) for k, e in eqs.items()}).to_csv(
        os.path.join(HERE, "..", "backtest", "equity_curves_run4.csv"))


if __name__ == "__main__":
    main()
