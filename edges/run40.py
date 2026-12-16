"""Run 40 (trial #63): high-volume return premium in S&P 500 stocks (docs/EDGES.md, run 40).
  python edges/run40.py > backtest/results_run40.txt    # downloads Yahoo volume once (data/sp500/yahoo_vol/)
"""
import os, sys, json, time, urllib.request
import concurrent.futures as cf
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run12 import r4, b, stats, vol_matched, sharpe_diff_p   # noqa: E402

N_TRIALS, COST = 63, 0.0007
TRAIN, TEST, HIST = ("2020-01-01", "2022-12-31"), "2023-01-01", ("2013-01-01", "2019-12-31")
HOLDS = {"#63 hold 4 weeks": 4, "neighbor hold 2 weeks": 2, "neighbor hold 10 weeks": 10}
MAIN = "#63 hold 4 weeks"
VC = f"{r4.D}/yahoo_vol"


def yahoo_volume(t):
    p = f"{VC}/{t}.csv"
    if os.path.exists(p):
        return pd.read_csv(p, index_col=0, parse_dates=True)["volume"]
    q = f"/v8/finance/chart/{t.replace('.', '-')}?period1=1104537600&period2={int(time.time())}&interval=1d"
    for host in ("query1.finance.yahoo.com", "query2.finance.yahoo.com"):
        try:
            req = urllib.request.Request(f"https://{host}{q}", headers={"User-Agent": "Mozilla/5.0"})
            res = json.load(urllib.request.urlopen(req, timeout=30))["chart"]["result"][0]
            break
        except Exception:
            res = None
            time.sleep(1)
    if res is None or "timestamp" not in res:
        return None
    idx = pd.to_datetime(res["timestamp"], unit="s").normalize()
    s = pd.Series(res["indicators"]["quote"][0]["volume"], index=idx, dtype=float)
    s = s[~s.index.duplicated(keep="last")]
    s.rename("volume").to_frame().to_csv(p)
    return s


def volumes(tickers, src):
    os.makedirs(VC, exist_ok=True)
    out = {}
    tiingo = [t for t in tickers if src.get(t) == "tiingo"]
    for t in tiingo:
        df = pd.read_csv(f"{r4.D}/tiingo/{t}.csv", parse_dates=["date"]).set_index("date")
        df.index = df.index.tz_localize(None) if df.index.tz is not None else df.index
        out[t] = df["volume"].astype(float)
    ya = [t for t in tickers if src.get(t) == "yahoo"]
    with cf.ThreadPoolExecutor(4) as ex:
        for t, s in zip(ya, ex.map(yahoo_volume, ya)):
            if s is not None and len(s):
                out[t] = s
    return pd.DataFrame(out)


def main():
    mem = pd.read_csv(f"{r4.D}/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
    A, R, src = r4.load_prices()
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SHY"]})
    idx = etf.index[etf.index >= "2012-01-01"]
    V = volumes(list(A.columns), src).reindex(idx)
    print(f"tickers with prices: {A.shape[1]}; with volume: {V.notna().any().sum()} "
          f"(Tiingo {sum(1 for t in V.columns if src.get(t) == 'tiingo')}, Yahoo {sum(1 for t in V.columns if src.get(t) == 'yahoo')})")
    A, R = A.reindex(idx), R.reindex(idx)
    A = r4.apply_delisting(A, R, idx[-1])
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy = etf["SPY"].reindex(idx).pct_change()
    wk = pd.Series(idx, index=idx).groupby(idx.to_period("W-FRI")).max()
    fri = pd.DatetimeIndex([d for d in wk.values if d < idx[-1]])
    wv = V.groupby(idx.to_period("W-FRI")).sum(min_count=3)
    wv.index = wk.reindex(wv.index).values
    wv = wv.reindex(fri)
    prior = wv.shift(1).rolling(10, min_periods=10).max()
    flag = (wv > prior) & wv.notna()
    flagged = {}
    for d in fri[fri >= "2012-11-01"]:
        members = [t for t in r4.members_at(mem, d) if t in flag.columns and pd.notna(A.at[d, t])]
        flagged[d] = [t for t in members if flag.at[d, t]]
    fl = list(flagged)
    print(f"weeks: {len(fl)}; flagged per week, median {int(np.median([len(v) for v in flagged.values()]))}")
    rets = {}
    for k, H in HOLDS.items():
        r, prev = pd.Series(np.nan, idx), set()
        held_n = []
        for i, d in enumerate(fl):
            names = sorted(set(t for dd in fl[max(0, i - H + 1):i + 1] for t in flagged[dd]))
            names = [t for t in names if pd.notna(A.at[d, t])]
            held_n.append(len(names))
            end = fl[i + 1] if i + 1 < len(fl) else idx[-1]
            if not names:
                r.loc[cash.loc[d:end].index[1:]] = cash.loc[d:end].iloc[1:].values
                prev = set()
                continue
            seg = A.loc[d:end, names].ffill()
            path = (seg / seg.iloc[0]).mean(axis=1)
            rr = path.pct_change().iloc[1:]
            turnover = len(set(names) ^ prev) / max(len(names), 1)
            if len(rr):
                rr.iloc[0] -= COST * turnover
                r.loc[rr.index] = rr.values
            prev = set(names)
        rets[k] = r
        print(f"{k}: stocks held, median {int(np.median(held_n))}")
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
    checks += [(f"{k} same sign", np.sign(v[k][T]["Sharpe - SPY"]) == np.sign(m_[T]["Sharpe - SPY"])) for k in HOLDS if k.startswith("neighbor")]
    print(f"\n63 high-volume return premium: {'PASS' if all(ok for _, ok in checks) else 'KILL'}; test p {m_[T]['p (Sharpe > SPY)']:.4f} "
          f"(multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
