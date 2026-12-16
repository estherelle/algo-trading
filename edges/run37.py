"""Run 37 (trial #60): Lazy Prices, 10-K text similarity in S&P 500 stocks (docs/EDGES.md, run 37).
  python edges/lazy_fetch.py                      # word counts of each 10-K, data/lazy/
  python edges/run37.py > backtest/results_run37.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run12 import r4, b, stats, vol_matched, sharpe_diff_p, ROOT   # noqa: E402
from sec_8k import cik_map                                         # noqa: E402
import lazy_fetch as lf                                            # noqa: E402

N_TRIALS, COST = 60, 0.0007
TRAIN, TEST, HIST = ("2020-01-01", "2022-12-31"), "2023-01-01", ("2013-01-01", "2019-12-31")
TOPS = {"#60 top quintile (most similar)": 0.20, "neighbor top tercile": 1 / 3, "neighbor top decile": 0.10}
MAIN = "#60 top quintile (most similar)"


def cosine(a, b_):
    if len(a) > len(b_):
        a, b_ = b_, a
    dot = sum(v * b_.get(w, 0) for w, v in a.items())
    na = np.sqrt(sum(v * v for v in a.values()))
    nb = np.sqrt(sum(v * v for v in b_.values()))
    return dot / (na * nb) if na > 0 and nb > 0 else np.nan


def similarities():
    """cik, date (later filing's filingDate), sim for each company's consecutive 10-Ks."""
    ix = pd.read_csv(lf.INDEX).drop_duplicates("accession")
    ix = ix[ix.n_words > 0].sort_values(["cik", "filingDate", "accession"])
    rows = []
    for cik, g in ix.groupby("cik"):
        prev = None
        for r in g.itertuples():
            cur = lf.load(r.accession)
            if prev is not None:
                rows.append({"cik": cik, "date": pd.Timestamp(r.filingDate), "sim": cosine(prev, cur)})
            prev = cur
    return ix, pd.DataFrame(rows)


def main():
    ix, sim = similarities()
    print(f"10-Ks parsed: {len(ix)} ({ix.cik.nunique()} companies, filed {ix.filingDate.min()} to "
          f"{ix.filingDate.max()}); similarity values: {len(sim)}; median {sim.sim.median():.3f}")
    # latest filing per CIK (also those without a previous 10-K, which have no similarity)
    last_filing = {c: pd.to_datetime(g.filingDate).sort_values().values for c, g in ix.groupby("cik")}
    by = {c: g.set_index("date").sim.sort_index() for c, g in sim.groupby("cik")}
    m = cik_map()
    tick_cik = {t: c for t, c in m.items()}
    mem = pd.read_csv(f"{r4.D}/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
    A, R, _ = r4.load_prices()
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SHY"]})
    idx = etf.index[etf.index >= "2012-01-01"]
    A, R = A.reindex(idx), R.reindex(idx)
    A = r4.apply_delisting(A, R, idx[-1])
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy = etf["SPY"].reindex(idx).pct_change()
    me = [d for d in pd.Series(idx, index=idx).groupby([idx.year, idx.month]).max() if d >= pd.Timestamp("2013-01-01")]
    me = [d for d in me if d < idx[-1]]                                         # months with a following day
    picks = {k: {} for k in TOPS}
    n_ranked = []
    for d in me:
        val = {}
        for t in r4.members_at(mem, d):
            c = tick_cik.get(t)
            if c not in last_filing or t not in A.columns or pd.isna(A.at[d, t]):
                continue
            f = last_filing[c]
            f = f[f <= np.datetime64(d)]
            if not len(f) or f[-1] < np.datetime64(d - pd.Timedelta(days=365)):
                continue                                                        # latest 10-K not in past 12 months
            s = by.get(c)
            if s is None or pd.Timestamp(f[-1]) not in s.index:
                continue                                                        # latest 10-K has no previous one
            x = s.loc[[pd.Timestamp(f[-1])]].iloc[-1]
            if np.isfinite(x):
                val[t] = x
        s = pd.Series(val).sort_values(ascending=False)                          # most similar first
        n_ranked.append(len(s))
        for k, q in TOPS.items():
            picks[k][d] = list(s.index[:max(1, int(round(len(s) * q)))])
    print(f"month ends {me[0].date()} to {me[-1].date()}; stocks ranked per month: median {int(np.median(n_ranked))}, "
          f"min {min(n_ranked)}, max {max(n_ranked)}")
    rets = {}
    for k in TOPS:
        r = pd.Series(np.nan, idx)
        prev = set()
        for i, d in enumerate(me):
            names = picks[k][d]
            end = me[i + 1] if i + 1 < len(me) else idx[-1]
            seg = A.loc[d:end, names].ffill()
            if len(seg) < 2:
                continue
            path = (seg / seg.iloc[0]).mean(axis=1)          # buy and hold equal weights for the month
            rr = path.pct_change().iloc[1:]
            turnover = len(set(names) ^ prev) / max(len(names), 1)
            if len(rr):
                rr.iloc[0] -= COST * turnover
                r.loc[rr.index] = rr.values
            prev = set(names)
        rets[k] = r
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"history 2013-2019 (not gated)": HIST, "train 2020-2022": TRAIN,
                          "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        rows = {"SPY buy and hold": stats(spy[a:z], cash)}
        for k, r in rets.items():
            st = stats(r[a:z], cash)
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a:z].dropna(), cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (spy[a:z] - cash[a:z]).dropna())
            rows[k] = st
            v.setdefault(k, {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    T, m_ = "test 2023 on", v[MAIN]
    checks = [("test Sharpe above SPY", m_[T]["Sharpe - SPY"] > 0),
              ("test MaxDD smaller than SPY at same vol", m_[T]["MaxDD %"] > m_[T]["SPY same vol MaxDD %"]),
              ("train Sharpe not below SPY", m_["train 2020-2022"]["Sharpe - SPY"] >= 0)]
    checks += [(f"{k} same sign", np.sign(v[k][T]["Sharpe - SPY"]) == np.sign(m_[T]["Sharpe - SPY"])) for k in TOPS if k.startswith("neighbor")]
    print(f"\n60 Lazy Prices: {'PASS' if all(ok for _, ok in checks) else 'KILL'}; test p {m_[T]['p (Sharpe > SPY)']:.4f} "
          f"(multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
