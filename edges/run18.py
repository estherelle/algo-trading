"""Run 18 (trial #34): selling S&P 500 options (docs/EDGES.md, run 18).

  python edges/run18.py > backtest/results_run18.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run9 import b, stats, vol_matched, sharpe_diff_p   # noqa: E402

N_TRIALS = 34
ROLL_COST = 0.0010
TRAIN, TEST, HIST = ("2020-01-01", "2022-12-31"), "2023-01-01", ("1998-03-01", "2019-12-31")


def roll_days(idx):
    """Last trading day on or before each month's third Friday (SPX monthly expiration)."""
    out = []
    for m in pd.period_range(idx[0], idx[-1], freq="M"):
        first = m.start_time
        fri = first + pd.Timedelta(days=(4 - first.weekday()) % 7 + 14)
        k = idx.searchsorted(fri, side="right") - 1
        if k >= 0 and idx[k].to_period("M") == m:
            out.append(idx[k])
    return pd.DatetimeIndex(out)


def main():
    spx_put = b._yahoo_chart("^PUT")["Close"]
    idx = spx_put.index
    # Bad prints: a close whose return and the next day's are opposite and each at least
    # 5 points away from the S&P 500's return that day is dropped (price carried forward).
    rp, rs = spx_put.pct_change(), b._yahoo_chart("^SPX")["Close"].reindex(idx).pct_change()
    bad = (np.sign(rp) == -np.sign(rp.shift(-1))) & ((rp - rs).abs() >= 0.05) & ((rp - rs).shift(-1).abs() >= 0.05)
    print("Bad ^PUT closes dropped:", [str(d.date()) for d in idx[bad.fillna(False).values]])
    spx_put = spx_put.mask(bad.fillna(False)).ffill()
    spy = b._yahoo_chart("SPY")["Close"].reindex(idx).pct_change().fillna(0)
    xyld = b._yahoo_chart("XYLD")["Close"].reindex(idx).pct_change()
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    put = spx_put.pct_change().fillna(0)
    rolls = roll_days(idx)
    put_net = {k: put.copy() for k in (1, 2)}
    for k in (1, 2):
        put_net[k].loc[rolls] -= k * ROLL_COST
    print(f"Data: ^PUT {idx[0].date()} to {idx[-1].date()}, {len(rolls)} monthly rolls; XYLD from {xyld.first_valid_index().date()}")
    series = {"#34 PutWrite index (^PUT), net of costs": put_net[1],
              "#34 PutWrite index, 2x costs": put_net[2],
              "PutWrite index, no costs (context)": put,
              "XYLD covered-call ETF (tradable)": xyld}
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"history 1998-2019": HIST, "train 2020-2022": TRAIN,
                          "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        rows = {"SPY buy and hold": stats(spy[a:z], cash)}
        for name, r in series.items():
            rr = r[a:z].dropna()
            if len(rr) < 252:
                continue
            s_ = spy.reindex(rr.index)
            st = stats(rr, cash)
            st["SPY same vol MaxDD %"] = stats(vol_matched(s_, cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["SPY Sharpe, same days"] = stats(s_, cash)["Sharpe"]
            st["Sharpe - SPY"] = st["Sharpe"] - st["SPY Sharpe, same days"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((rr - cash.reindex(rr.index)), (s_ - cash.reindex(rr.index)))
            rows[name] = st
            v.setdefault(name, {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    P, X, T = v["#34 PutWrite index (^PUT), net of costs"], v["XYLD covered-call ETF (tradable)"], "test 2023 on"
    checks = []
    for lab, d in (("^PUT net", P), ("XYLD", X)):
        checks += [(f"{lab}: test Sharpe above SPY", d[T]["Sharpe - SPY"] > 0),
                   (f"{lab}: test MaxDD smaller than SPY at same vol", d[T]["MaxDD %"] > d[T]["SPY same vol MaxDD %"]),
                   (f"{lab}: train Sharpe not below SPY", d["train 2020-2022"]["Sharpe - SPY"] >= 0)]
    checks.append(("^PUT net: 1998-2019 Sharpe not below SPY", P["history 1998-2019"]["Sharpe - SPY"] >= 0))
    print(f"\n34 Selling S&P 500 options: {'PASS' if all(ok for _, ok in checks) else 'KILL'}; "
          f"test p (^PUT net) {P[T]['p (Sharpe > SPY)']:.4f} (multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
