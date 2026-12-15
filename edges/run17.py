"""Run 17 (trial #33): buying SPY's overnight gap-downs (docs/EDGES.md, run 17).

  python edges/run17.py > backtest/results_run17.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run9 import b, stats, vol_matched, sharpe_diff_p, C_CLOSE, C_OPEN   # noqa: E402

N_TRIALS = 33
TRAIN, TEST, HIST = ("2020-01-01", "2022-12-31"), "2023-01-01", ("1998-03-01", "2019-12-31")


def strategy(o, c, cash, gap, hold, k=1.0):
    """Gap day t (open <= (1 - gap) x previous close): buy at the open, sell at the close of day
    t + hold - 1. Gaps while holding are ignored. k scales costs (2 = double)."""
    spy = c.pct_change().values
    oc = (c / o - 1).values
    sig = (o / c.shift(1) - 1 <= -gap).values
    n = len(c)
    r = cash.values.copy()
    held = np.zeros(n, bool)
    trades, t = [], 1
    while t < n:
        if sig[t]:
            x = min(t + hold - 1, n - 1)
            r[t] = oc[t] - k * C_OPEN
            r[t + 1:x + 1] = spy[t + 1:x + 1]
            held[t:x + 1] = True
            if t + hold - 1 <= n - 1:     # still open at the data end: no sale yet
                r[x] -= k * C_CLOSE
            trades.append((c.index[t], np.prod(1 + r[t:x + 1]) - 1))
            t = x + 1
            continue
        t += 1
    return pd.Series(r, c.index), pd.Series(held, c.index), pd.Series(dict(trades))


def main():
    px = b._yahoo_chart("SPY")
    o, c = px["Open"], px["Close"]
    idx = c.index
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy = c.pct_change().fillna(0)
    print(f"Data: SPY {idx[0].date()} to {idx[-1].date()}; missing opens: {o.isna().sum()}")
    runs = {}
    for gap, hold in [(0.01, 60), (0.01, 30), (0.01, 90), (0.005, 60), (0.015, 60), (0.01, 1)]:
        for tag, k in (("", 1.0), (" [2x costs]", 2.0)):
            lab = "#33 gap-down 1%" if gap == 0.01 and hold != 1 else (
                "context: same day (trial #25)" if hold == 1 else f"neighbor: gap {gap:.1%}")
            runs[(gap, hold, tag)] = (f"{lab}, hold {hold}{tag}",) + strategy(o, c, cash, gap, hold, k)
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"history 1998-2019 (not gated)": HIST, "train 2020-2022": TRAIN,
                          "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        rows = {"SPY buy and hold": stats(spy[a:z], cash)}
        for key, (name, r, held, tr) in runs.items():
            st = stats(r[a:z], cash, tr[a:z])
            st["In SPY %"] = held[a:z].mean() * 100
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a:z], cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (spy[a:z] - cash[a:z]).dropna())
            rows[name] = st
            v.setdefault(key, {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    T = "test 2023 on"
    m = v[(0.01, 60, "")]
    same = lambda key: np.sign(v[key][T]["Sharpe - SPY"]) == np.sign(m[T]["Sharpe - SPY"])
    checks = [("test Sharpe above SPY, hold 30", v[(0.01, 30, "")][T]["Sharpe - SPY"] > 0),
              ("test Sharpe above SPY, hold 60", m[T]["Sharpe - SPY"] > 0),
              ("test Sharpe above SPY, hold 90", v[(0.01, 90, "")][T]["Sharpe - SPY"] > 0),
              ("test MaxDD (hold 60) smaller than SPY at same vol", m[T]["MaxDD %"] > m[T]["SPY same vol MaxDD %"]),
              ("train Sharpe (hold 60) not below SPY", m["train 2020-2022"]["Sharpe - SPY"] >= 0),
              ("neighbor gap 0.5% same sign", same((0.005, 60, ""))),
              ("neighbor gap 1.5% same sign", same((0.015, 60, "")))]
    print(f"\n33 Buying SPY gap-downs: {'PASS' if all(ok for _, ok in checks) else 'KILL'}; "
          f"test p {m[T]['p (Sharpe > SPY)']:.4f} (multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
