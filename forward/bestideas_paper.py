"""Forward paper ledger for #84 (13F best ideas + VIX term-structure filter). #84 FAILED the
owner's full rule (neighbor check); it passes Rule B and was chosen after seeing its parts' results
(docs/EDGES.md, runs 61-62). Tracked only to build a forward record. Places no orders and never
connects to a broker.

Rule (as run 41 + run 61, adapted to live data):
  - Portfolio: from the latest quarterly SEC Form 13F data set, original 13F-HR filings filed
    within 46 days of the quarter end; holdings matched by issuer name to CURRENT S&P 500 members
    (data/sp500/sp500_current.csv and SEC company_tickers.json titles). For each manager with at
    least 20 matched holdings, the best idea is the largest weight minus market weight; stocks are
    weighted by the number of managers. Rebuilt when SEC publishes the data set covering a new
    quarter's filings (this comes 2-6 weeks after the backtest's day-46 formation, a disclosed lag).
  - Daily: hold the basket (drifting between rebuilds) on days after VIX / VIX3M closed below 1;
    otherwise BIL (1-3 month T-bill ETF). 0.07% per side on switches and on rebuild turnover.
  - Gate: judged after 252 trading days against SPY: Sharpe above SPY's, worst loss smaller than
    SPY's scaled to the same volatility. Nothing is traded before that, and only by the owner.
Since 2026-12-16 the ledger itself is kept by forward/paper_engine.py (realistic 9:45 fills,
forward/PAPER_RULES.md). This file supplies the quarterly 13F rebuild (update_holdings, build).
main() is the superseded close-fill version, kept for reference.
"""
import io, json, os, re, sys, time, zipfile, urllib.request
import concurrent.futures as cf
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "backtest"))
sys.path.insert(0, os.path.join(ROOT, "edges"))
import backtest as b          # noqa: E402
from f13_fetch import keys     # noqa: E402

START = pd.Timestamp("2026-12-16")
COST, MIN_HOLD, GATE_DAYS = 0.0007, 20, 252
SPLITS = [1, 2, 3, 4, 5, 10, 20, 1 / 2, 1 / 3, 3 / 2, 2 / 3]
HOLD = os.path.join(HERE, "bestideas_holdings.csv")
NAV = os.path.join(HERE, "bestideas_nav.csv")
STATUS = os.path.join(HERE, "BESTIDEAS_STATUS.md")
PAGE = "https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets"


def closes(tickers):
    """Yahoo closes for many tickers, 8 at a time; a ticker that fails is left out."""
    def one(t):
        try:
            return t, b._yahoo_chart(t.replace(".", "-"))["Close"]
        except Exception:
            return t, None
    with cf.ThreadPoolExecutor(8) as ex:
        return {t: s for t, s in ex.map(one, tickers) if s is not None}


def ua():
    return {"User-Agent": "algo-trading research " + open(os.path.join(ROOT, ".sec_contact")).read().strip()}


def get(url, timeout=600):
    req = urllib.request.Request(url, headers=ua())
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def windows():
    """[(start, end, url)] of the 13F data set files."""
    html = get(PAGE, 60).decode("utf-8", "replace")
    out = []
    for u in sorted(set(re.findall(r'href="(/files/[^"]*form13f\.zip)"', html))):
        tag = u.rsplit("/", 1)[1].replace("_form13f.zip", "")
        m = re.fullmatch(r"(\d{2}[a-z]{3}\d{4})-(\d{2}[a-z]{3}\d{4})", tag)
        if m:
            a, z = (pd.Timestamp(pd.to_datetime(x, format="%d%b%Y")) for x in m.groups())
        else:
            q = re.fullmatch(r"(\d{4})q(\d)", tag)
            if not q:
                continue
            a = pd.Timestamp(int(q.group(1)), 3 * int(q.group(2)) - 2, 1)
            z = a + pd.offsets.QuarterEnd(0)
        out.append((a, z, "https://www.sec.gov" + u))
    return out


def sp500_names():
    cur = pd.read_csv(os.path.join(ROOT, "data", "sp500", "sp500_current.csv"))
    tick_cik = {r.Symbol: int(r.CIK) for r in cur.itertuples()}
    names = {}
    for r in cur.itertuples():
        names.setdefault(int(r.CIK), set()).add(r.Security)
    try:
        ct = json.loads(get("https://www.sec.gov/files/company_tickers.json", 60))
        for v in ct.values():
            if int(v["cik_str"]) in names:
                names[int(v["cik_str"])].add(v["title"])
    except Exception as e:
        print(f"company_tickers.json not read ({e}); using index names only")
    exact, prefix = {}, {}
    for c, ns in names.items():
        for n in ns:
            e, p = keys(n)
            if e:
                exact.setdefault(e, set()).add(c)
            if p:
                prefix.setdefault(p, set()).add(c)
    cik_t = {}
    for t, c in tick_cik.items():
        cik_t.setdefault(c, []).append(t)
    return exact, prefix, cik_t


def build(period, url):
    """Best-ideas weights for one quarter from one 13F data set file."""
    exact, prefix, cik_t = sp500_names()
    z = zipfile.ZipFile(io.BytesIO(get(url)))
    nm = {n.rsplit("/", 1)[-1].upper(): n for n in z.namelist() if not n.endswith("/")}
    sub = pd.read_csv(z.open(nm["SUBMISSION.TSV"]), sep="\t", dtype=str)
    sub = sub[sub.SUBMISSIONTYPE == "13F-HR"].copy()
    sub["fd"] = pd.to_datetime(sub.FILING_DATE, format="%d-%b-%Y")
    sub["period"] = pd.to_datetime(sub.PERIODOFREPORT, format="%d-%b-%Y")
    sub = sub[(sub.period == period) & (sub.fd <= period + pd.Timedelta(days=46)) & (sub.fd > period)]
    acc = set(sub.ACCESSION_NUMBER)
    cols = ["ACCESSION_NUMBER", "NAMEOFISSUER", "TITLEOFCLASS", "CUSIP", "VALUE", "SSHPRNAMT", "SSHPRNAMTTYPE", "PUTCALL"]
    parts = []
    for ch in pd.read_csv(z.open(nm["INFOTABLE.TSV"]), sep="\t", dtype=str, usecols=cols, chunksize=500_000, quoting=3, on_bad_lines="skip"):
        ch = ch[ch.ACCESSION_NUMBER.isin(acc) & (ch.SSHPRNAMTTYPE == "SH") & ch.PUTCALL.isna()]
        ch = ch[~ch.TITLEOFCLASS.fillna("").str.upper().str.contains(r"PFD|PREF|WARRANT|\bWTS?\b|RIGHT|\bRTS?\b|NOTE|\bDEB|\bUNITS?\b")]
        if len(ch):
            k = ch.NAMEOFISSUER.map(keys)
            parts.append(ch[k.map(lambda x: x[0] in exact or (x[1] is not None and x[1] in prefix)).astype(bool).values])
    g = pd.concat(parts)
    g["value"] = pd.to_numeric(g.VALUE, errors="coerce")
    g["shares"] = pd.to_numeric(g.SSHPRNAMT, errors="coerce")
    g = g[(g.value > 0) & (g.shares > 0)].assign(px=lambda d: d.value / d.shares)
    tick = sorted({t for ts in cik_t.values() for t in ts})
    close = {t: (float(s.loc[:period].iloc[-1]) if len(s.loc[:period]) else np.nan) for t, s in closes(tick).items()}
    cu = g.groupby("CUSIP").agg(names=("NAMEOFISSUER", lambda s: list(s.value_counts().index)), px=("px", "median"))
    cmap = {}
    for c, r in cu.iterrows():
        ks = [keys(n) for n in r["names"]]
        ex = [k[0] for k in ks if k[0] in exact]
        is_exact = bool(ex)
        e, p = (ex[0], None) if is_exact else ks[0]
        ciks = exact.get(e) or (prefix.get(p) if p else None) or set()
        best, dev = None, (np.inf if is_exact else 0.03)
        for k in ciks:
            for t in cik_t.get(k, []):
                x = close.get(t, np.nan)
                if is_exact and not (np.isfinite(x) and x > 0):
                    x = r["px"]
                if not np.isfinite(x) or x <= 0:
                    continue
                d = abs(np.log(r["px"] / x)) if is_exact else min(abs(r["px"] / x / s - 1) for s in SPLITS)
                if d < dev:
                    best, dev = t, d
        if best:
            cmap[c] = best
    g = g[g.CUSIP.isin(cmap)].assign(t=lambda d: d.CUSIP.map(cmap))
    h = g.groupby(["ACCESSION_NUMBER", "t"]).value.sum()
    mkt = h.groupby(level="t").sum()
    mkt = mkt / mkt.sum()
    w = h / h.groupby(level="ACCESSION_NUMBER").transform("sum")
    n = h.groupby(level="ACCESSION_NUMBER").size()
    w = w[w.index.get_level_values(0).isin(n[n >= MIN_HOLD].index)]
    tilt = (w - mkt.reindex(w.index.get_level_values("t")).values).rename("tilt").reset_index()
    best = tilt.sort_values(["ACCESSION_NUMBER", "tilt"], ascending=[True, False]).groupby("ACCESSION_NUMBER").head(1)
    cnt = best.t.value_counts()
    print(f"period {period.date()}: {len(acc)} timely filings, {g.t.nunique()} tickers matched, "
          f"{(n >= MIN_HOLD).sum()} managers, {len(cnt)} distinct best ideas")
    return cnt / cnt.sum()


def update_holdings(today):
    hold = pd.read_csv(HOLD, parse_dates=["period", "available"]) if os.path.exists(HOLD) else pd.DataFrame(columns=["period", "available", "ticker", "weight"])
    have = set(hold.period)
    try:
        wins = windows()
    except Exception as e:
        print(f"13F page not read ({e}); keeping current holdings")
        return hold
    # latest quarter end whose day-46 filings sit inside a published window
    for P in [today - pd.offsets.QuarterEnd(k) for k in range(1, 4)]:
        P = pd.Timestamp(P.date())
        if P in have:
            break
        f = [u for a, z, u in wins if a <= P + pd.Timedelta(days=46) <= z or a <= P + pd.Timedelta(days=30) <= z]
        if not f:
            continue
        wt = build(P, f[-1])
        new = pd.DataFrame({"period": P, "available": today, "ticker": wt.index, "weight": wt.values})
        hold = pd.concat([hold, new], ignore_index=True)
        hold.to_csv(HOLD, index=False, float_format="%.6f")
        break
    return hold


def main():
    today = pd.Timestamp.today().normalize()
    hold = update_holdings(today)
    if hold.empty:
        print("No 13F holdings yet."); return
    tick = sorted(set(hold.ticker))
    px = pd.DataFrame(closes(tick + ["SPY", "BIL", "^VIX", "^VIX3M"])).sort_index()
    for t in tick:
        if t not in px.columns:
            px[t] = np.nan                                  # no price: weight dropped at rebuild
    px = px[px.index >= START - pd.Timedelta(days=10)]
    ratio = px["^VIX"] / px["^VIX3M"]
    pos_sig = (ratio < 1).astype(float)                    # decided at close t, held from t to t+1
    r = px.pct_change()
    days = px.index[px.index >= START]
    if not len(days):
        print("No trading day on or after START yet."); return
    # basket that applies on each day: the latest holdings available by the previous close
    hold = hold.sort_values("available")
    rows, nav, spy = [], None, None
    wts, cur_period, basket_val = None, None, None
    for i, d in enumerate(days):
        k = px.index.get_loc(d)
        avail = hold[hold.available <= days[max(i - 1, 0)] if i else hold.available <= d]
        P = avail.period.max()
        if nav is None:
            wts = avail[avail.period == P].set_index("ticker").weight
            wts = wts[[t for t in wts.index if pd.notna(px.at[d, t])]]
            wts = wts / wts.sum()
            pos = float(pos_sig.iloc[k - 1])
            nav = 1000 * (1 - COST * pos)
            spy = 1000 * (1 - COST)
            cur_period = P
            rows.append((d, nav, spy, pos, str(P.date()), len(wts)))
            continue
        br = float((wts * r.loc[d, wts.index].fillna(0)).sum())             # drifting basket
        nav *= 1 + pos * br + (1 - pos) * r.at[d, "BIL"]
        spy *= 1 + r.at[d, "SPY"]
        wts = wts * (1 + r.loc[d, wts.index].fillna(0))
        wts = wts / wts.sum()
        if P != cur_period:                                                 # rebuild at this close
            new = avail[avail.period == P].set_index("ticker").weight
            new = new[[t for t in new.index if pd.notna(px.at[d, t])]]
            new = new / new.sum()
            turn = (new.reindex(new.index.union(wts.index), fill_value=0) - wts.reindex(new.index.union(wts.index), fill_value=0)).abs().sum()
            nav *= 1 - COST * turn * pos
            wts, cur_period = new, P
        new_pos = float(pos_sig.iloc[k])
        nav *= 1 - COST * abs(new_pos - pos)
        pos = new_pos
        rows.append((d, nav, spy, pos, str(cur_period.date()), len(wts)))
    df = pd.DataFrame(rows, columns=["date", "bestideas_vix", "SPY", "in_basket_next_day", "holdings_period", "names"]).set_index("date")
    df.round(4).to_csv(NAV)
    status(df, r["BIL"].reindex(df.index).fillna(0), wts)


def status(df, cash, wts):
    def st(s):
        rr = s.pct_change().dropna()
        ex = rr - cash.reindex(rr.index).fillna(0)
        ok = len(rr) >= 20 and ex.std() > 0
        return (f"{ex.mean() / ex.std() * np.sqrt(252):.2f}" if ok else "n/a (under 20 days)",
                f"{rr.std() * np.sqrt(252):.1%}" if len(rr) >= 20 else "n/a", (s / s.cummax() - 1).min())
    L = [f"# #84 paper ledger: 13F best ideas + VIX filter (data through {df.index[-1].date()})", "",
         "**#84 FAILED the owner's full rule** (neighbor check); it passes Rule B and was chosen after",
         "seeing its parts' results. Paper only, no orders. Started at the close of "
         f"{df.index[0].date()} with $1,000. Rules: forward/bestideas_paper.py; backtest: backtest/RESULTS_run61.md.",
         f"Gate: {GATE_DAYS} trading days ({len(df) - 1} so far), then Sharpe above SPY's and a smaller worst loss",
         "than SPY at the same volatility.", "",
         "| | Value | Return | Vol (ann.) | Sharpe (ann.) | Worst loss |", "|---|---|---|---|---|---|"]
    for col, name in (("SPY", "SPY buy and hold"), ("bestideas_vix", "#84 best ideas + VIX filter")):
        sh, vo, dd = st(df[col])
        L.append(f"| {name} | ${df[col].iloc[-1]:,.2f} | {df[col].iloc[-1] / 1000 - 1:+.2%} | {vo} | {sh} | {dd:.2%} |")
    top = wts.sort_values(ascending=False).head(10)
    L += ["", f"Holdings from the 13F quarter ending {df.holdings_period.iloc[-1]} ({int(df.names.iloc[-1])} names); "
          f"next day: {'in the basket' if df.in_basket_next_day.iloc[-1] else 'in BIL (VIX at or above VIX3M)'}.",
          "Largest weights: " + ", ".join(f"{t} {x:.1%}" for t, x in top.items()), ""]
    open(STATUS, "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
