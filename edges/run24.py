"""Run 24 (trials #38-#40): S&P 500 option spreads from Cboe strategy indexes (docs/EDGES.md, run 24).
  python edges/run24.py > backtest/results_run24.txt
"""
import json, os, sys, time, urllib.request
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run9 import stats, vol_matched, sharpe_diff_p   # noqa: E402
from run18 import roll_days                          # noqa: E402

TRAIN, TEST, HIST = ("2020-01-01", "2022-12-31"), "2023-01-01", ("1993-02-01", "2019-12-31")
CB = os.path.join(HERE, "..", "data", "cboe")
TRIALS = {"#38 Iron condor (CNDR)": ("CNDR", 0.0025), "#39 Iron butterfly (BFLY)": ("BFLY", 0.0025),
          "#40 Put-spread collar (CLLZ)": ("CLLZ", 0.0005)}


def yahoo(t):
    """Adjusted daily close from the start of Yahoo's history (SPY from 1993)."""
    q = f"/v8/finance/chart/{t}?period1=0&period2={int(time.time())}&interval=1d&events=div%2Csplit"
    req = urllib.request.Request(f"https://query1.finance.yahoo.com{q}", headers={"User-Agent": "Mozilla/5.0"})
    res = json.load(urllib.request.urlopen(req, timeout=30))["chart"]["result"][0]
    idx = pd.to_datetime(res["timestamp"], unit="s").normalize()
    adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose") or res["indicators"]["quote"][0]["close"]
    s = pd.Series(adj, index=idx, dtype=float)
    return s[~s.index.duplicated(keep="last")].dropna()


def cboe(sym):
    d = pd.read_csv(f"{CB}/{sym}.csv")
    d.columns = ["date", "close"] + list(d.columns[2:])
    s = pd.Series(pd.to_numeric(d["close"], errors="coerce").values, index=pd.to_datetime(d["date"], format="%m/%d/%Y"))
    return s[~s.index.duplicated(keep="last")].dropna()


def main():
    spy_px = yahoo("SPY")
    idx = spy_px.index
    spy = spy_px.pct_change().fillna(0)
    cash = (yahoo("^IRX").reindex(idx).ffill() / 100 / 252).fillna(0)
    rolls = roll_days(idx)
    series = {}
    for name, (sym, c) in TRIALS.items():
        r = cboe(sym).reindex(idx).ffill().pct_change().fillna(0)
        for tag, k in (("", 1), (" [2x costs]", 2), (" [no costs]", 0)):
            x = r.copy()
            x.loc[rolls] -= k * c
            series[name + tag] = x
        print(f"{name}: {sym} from {cboe(sym).index[0].date()}; big one-day moves (|r| > 15%): "
              f"{int((r.abs() > 0.15).sum())}")
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"history 1993-2019": HIST, "train 2020-2022": TRAIN, "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        rows = {"SPY buy and hold": stats(spy[a:z], cash)}
        for name, r in series.items():
            st = stats(r[a:z], cash)
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a:z], cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (spy[a:z] - cash[a:z]).dropna())
            rows[name] = st
            v.setdefault(name, {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    T = "test 2023 on"
    for name in TRIALS:
        d = v[name]
        checks = [("test Sharpe above SPY", d[T]["Sharpe - SPY"] > 0),
                  ("test MaxDD smaller than SPY at same vol", d[T]["MaxDD %"] > d[T]["SPY same vol MaxDD %"]),
                  ("train Sharpe not below SPY", d["train 2020-2022"]["Sharpe - SPY"] >= 0),
                  ("1993-2019 Sharpe not below SPY", d["history 1993-2019"]["Sharpe - SPY"] >= 0)]
        print(f"\n{name}: {'PASS' if all(ok for _, ok in checks) else 'KILL'}; test p {d[T]['p (Sharpe > SPY)']:.4f} "
              f"(multiple-testing bar {0.05 / 40:.4f})")
        for k, ok in checks:
            print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
