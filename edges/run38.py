"""Run 38 (trial #61): dividend month premium in S&P 500 stocks (docs/EDGES.md, run 38).
  python edges/run38.py > backtest/results_run38.txt
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run12 import r4, b, stats, vol_matched, sharpe_diff_p, ROOT   # noqa: E402

N_TRIALS, COST = 62, 0.0007
TRAIN, TEST, HIST = ("2020-01-01", "2022-12-31"), "2023-01-01", ("2013-01-01", "2019-12-31")
LAGS = {"#61 ex-date 12 months earlier": (12,), "neighbor ex-date 3 months earlier": (3,),
        "neighbor ex-date 3 and 12 months earlier": (3, 12)}
TOPS = LAGS
MAIN = "#61 ex-date 12 months earlier"


def main():
    mem = pd.read_csv(f"{r4.D}/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
    A, R, _ = r4.load_prices()
    q = (A / R).replace([np.inf, -np.inf], np.nan)
    step = q / q.ffill().shift(1) - 1
    ex = (step > 0.0002) & (step < 0.15)
    exm = {t: set(zip(ex.index[ex[t]].year, ex.index[ex[t]].month)) for t in ex.columns}
    nex = int(ex.loc["2012":].values.sum())
    print(f"ex-dividend days found 2012 on: {nex}; tickers with any: {sum(1 for t in exm if exm[t])}")
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SHY"]})
    idx = etf.index[etf.index >= "2012-01-01"]
    A, R = A.reindex(idx), R.reindex(idx)
    A = r4.apply_delisting(A, R, idx[-1])
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy = etf["SPY"].reindex(idx).pct_change()
    me = [d for d in pd.Series(idx, index=idx).groupby([idx.year, idx.month]).max() if d >= pd.Timestamp("2012-12-01")]
    me = [d for d in me if d < idx[-1]]
    picks = {k: {} for k in LAGS}
    n_ranked = []
    for d in me:
        nxt = d + pd.offsets.MonthBegin(1)                       # the month being held
        members = [t for t in r4.members_at(mem, d) if t in A.columns and pd.notna(A.at[d, t])]
        n_ranked.append(len(members))
        for k, lags in LAGS.items():
            want = [((nxt - pd.DateOffset(months=L)).year, (nxt - pd.DateOffset(months=L)).month) for L in lags]
            picks[k][d] = [t for t in members if all(w in exm.get(t, ()) for w in want)]
    print("held per month, median: " + ", ".join(f"{k}: {int(np.median([len(v) for v in picks[k].values()]))}" for k in LAGS))
    print(f"month ends {me[0].date()} to {me[-1].date()}; members with prices per month: median {int(np.median(n_ranked))}, "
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
    print(f"\n61 dividend month premium: {'PASS' if all(ok for _, ok in checks) else 'KILL'}; test p {m_[T]['p (Sharpe > SPY)']:.4f} "
          f"(multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
