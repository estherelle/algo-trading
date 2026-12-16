"""Run 28 (trial #44): net share buybacks in S&P 500 stocks (docs/EDGES.md, run 28).
  python edges/run28.py > backtest/results_run28.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run12 import r4, b, stats, vol_matched, sharpe_diff_p, ROOT   # noqa: E402
from sec_8k import cik_map                                         # noqa: E402

N_TRIALS, COST = 44, 0.0007
TRAIN, TEST, HIST = ("2020-01-01", "2022-12-31"), "2023-01-01", ("2013-01-01", "2019-12-31")
TAILS = {"#44 biggest 10% reductions": 0.10, "neighbor 20%": 0.20, "neighbor 5%": 0.05}


def main():
    sh = pd.read_csv(os.path.join(ROOT, "data", "sec", "shares.csv"), parse_dates=["filed", "end"]).dropna(subset=["val"])
    sh = sh[sh.val > 0]
    sh = sh.groupby(["cik", "filed", "end"], as_index=False).val.sum()          # share classes summed
    sh = sh.sort_values(["filed", "end"]).drop_duplicates(["cik", "filed"], keep="last")
    m = cik_map()
    tick_cik = {t: c for t, c in m.items()}
    mem = pd.read_csv(f"{r4.D}/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
    A, R, _ = r4.load_prices()
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SHY"]})
    idx = etf.index[etf.index >= "2012-01-01"]
    A, R = A.reindex(idx), R.reindex(idx)
    A = r4.apply_delisting(A, R, idx[-1])
    # split factor: cumulative product of one-day jumps > 15% in raw/adjusted
    ratio = (R.ffill() / A.ffill())
    jump = np.log(ratio).diff()
    split = np.exp(jump.where(jump.abs() > np.log(1.15), 0).fillna(0).cumsum())   # rises at reverse splits, falls at splits
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy = etf["SPY"].reindex(idx).pct_change()
    by = {c: g.set_index("filed").val for c, g in sh.groupby("cik")}
    me = [d for d in pd.Series(idx, index=idx).groupby([idx.year, idx.month]).max() if d >= pd.Timestamp("2013-01-01")]
    me = [d for d in me if d < idx[-1]]                                         # months with a following day
    picks = {k: {} for k in TAILS}
    n_ranked = []
    for d in me:
        chg = {}
        for t in r4.members_at(mem, d):
            c = tick_cik.get(t)
            if c not in by or t not in A.columns or pd.isna(A.at[d, t]):
                continue
            s = by[c]
            now = s[s.index <= d]
            ago = s[(s.index <= d - pd.Timedelta(days=365)) & (s.index >= d - pd.Timedelta(days=455))]
            if not len(now) or not len(ago):
                continue
            d0, d1 = ago.index[-1], now.index[-1]
            k0, k1 = split[t].asof(d0) if d0 >= idx[0] else np.nan, split[t].asof(d1)
            if not (np.isfinite(k0) and np.isfinite(k1)):
                continue
            x = (now.iloc[-1] * k1) / (ago.iloc[-1] * k0) - 1     # shares in today's split terms
            if abs(x) <= 0.5:
                chg[t] = x
        s = pd.Series(chg).sort_values()
        n_ranked.append(len(s))
        for k, q in TAILS.items():
            picks[k][d] = list(s.index[:max(1, int(round(len(s) * q)))])
    print(f"month ends {me[0].date()} to {me[-1].date()}; stocks ranked per month: median {int(np.median(n_ranked))}, "
          f"min {min(n_ranked)}")
    rets = {}
    for k in TAILS:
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
    T, m_ = "test 2023 on", v["#44 biggest 10% reductions"]
    checks = [("test Sharpe above SPY", m_[T]["Sharpe - SPY"] > 0),
              ("test MaxDD smaller than SPY at same vol", m_[T]["MaxDD %"] > m_[T]["SPY same vol MaxDD %"]),
              ("train Sharpe not below SPY", m_["train 2020-2022"]["Sharpe - SPY"] >= 0)]
    checks += [(f"{k} same sign", np.sign(v[k][T]["Sharpe - SPY"]) == np.sign(m_[T]["Sharpe - SPY"])) for k in TAILS if k.startswith("neighbor")]
    print(f"\n44 Net share buybacks: {'PASS' if all(ok for _, ok in checks) else 'KILL'}; test p {m_[T]['p (Sharpe > SPY)']:.4f} "
          f"(multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
