"""Run 16 (trial #32): SPY after VIX spikes (docs/EDGES.md, run 16).

  python edges/run16.py > backtest/results_run16.txt
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run9 import b, stats, vol_matched, sharpe_diff_p, C_CLOSE   # noqa: E402

N_TRIALS = 32
TRAIN, TEST, HIST = ("2020-01-01", "2022-12-31"), "2023-01-01", ("1998-03-01", "2019-12-31")
STRETCH, SMA = 0.05, 10


def strategy(spy, vix, cash, days, hold, cost):
    """Signal day s: VIX close >= 5% above its 10-day SMA on `days` consecutive closes.
    Buy SPY at the close of s+1, sell at the close of s+1+hold. Signals while holding are ignored."""
    st = vix >= (1 + STRETCH) * vix.rolling(SMA).mean()
    sig = st.rolling(days).sum().eq(days).values
    n = len(spy)
    r = cash.values.copy()
    held = np.zeros(n, bool)
    trades, s = [], 0
    while s < n:
        if sig[s] and s + 1 < n:
            e, x = s + 1, min(s + 1 + hold, n - 1)
            r[e + 1:x + 1] = spy.values[e + 1:x + 1]
            held[e + 1:x + 1] = True
            if x > e:
                r[e + 1] -= cost
                if s + 1 + hold <= n - 1:   # still open at the data end: no sale yet
                    r[x] -= cost
            trades.append((spy.index[e], np.prod(1 + r[e + 1:x + 1]) - 1))
            s = x
            continue
        s += 1
    return pd.Series(r, spy.index), pd.Series(held, spy.index), pd.Series(dict(trades))


def main():
    px = b._yahoo_chart("SPY")["Close"]
    idx = px.index
    vix = b._yahoo_chart("^VIX")["Close"].reindex(idx).ffill()
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy = px.pct_change().fillna(0)
    print(f"Data: SPY {idx[0].date()} to {idx[-1].date()}; VIX days missing after ffill: {vix.isna().sum()}")
    runs = {}
    for days, label in ((2, "#32 VIX stretch 2 days"), (3, "neighbor: 3 days")):
        for hold in ((60, 30, 90) if days == 2 else (60,)):
            for tag, c in (("", C_CLOSE), (" [2x costs]", 2 * C_CLOSE)):
                runs[(days, hold, tag)] = (f"{label}, hold {hold}{tag}",) + strategy(spy, vix, cash, days, hold, c)
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"history 1998-2019 (not gated)": HIST, "train 2020-2022": TRAIN,
                          "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        rows = {"SPY buy and hold": stats(spy[a:z], cash)}
        for k, (name, r, held, tr) in runs.items():
            st = stats(r[a:z], cash, tr[a:z])
            st["In SPY %"] = held[a:z].mean() * 100
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a:z], cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (spy[a:z] - cash[a:z]).dropna())
            rows[name] = st
            v.setdefault(k, {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    T = "test 2023 on"
    m = v[(2, 60, "")]
    checks = [("test Sharpe above SPY, hold 30", v[(2, 30, "")][T]["Sharpe - SPY"] > 0),
              ("test Sharpe above SPY, hold 60", m[T]["Sharpe - SPY"] > 0),
              ("test Sharpe above SPY, hold 90", v[(2, 90, "")][T]["Sharpe - SPY"] > 0),
              ("test MaxDD (hold 60) smaller than SPY at same vol", m[T]["MaxDD %"] > m[T]["SPY same vol MaxDD %"]),
              ("train Sharpe (hold 60) not below SPY", m["train 2020-2022"]["Sharpe - SPY"] >= 0),
              ("neighbor (3 days, hold 60) same sign", np.sign(v[(3, 60, "")][T]["Sharpe - SPY"]) == np.sign(m[T]["Sharpe - SPY"]))]
    print(f"\n32 SPY after VIX spikes: {'PASS' if all(c for _, c in checks) else 'KILL'}; "
          f"test p {m[T]['p (Sharpe > SPY)']:.4f} (multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
