"""Run 11: intraday momentum in SPY (docs/EDGES.md, run 11 pre-registration).

  python edges/run11.py > backtest/results_run11.txt
"""
import json, os, sys, time, urllib.request
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run9 import b, stats, vol_matched, sharpe_diff_p, C_CLOSE  # noqa: E402

N_TRIALS = 27
SPLIT = pd.Timestamp("2025-12-16")
COST = 2 * C_CLOSE


def dividends():
    q = f"/v8/finance/chart/SPY?period1=1700000000&period2={int(time.time())}&interval=1d&events=div"
    req = urllib.request.Request("https://query1.finance.yahoo.com" + q, headers={"User-Agent": "Mozilla/5.0"})
    ev = json.load(urllib.request.urlopen(req, timeout=30))["chart"]["result"][0].get("events", {}).get("dividends", {})
    return pd.Series({pd.Timestamp(int(v["date"]), unit="s").normalize(): v["amount"] for v in ev.values()})


def daily_points():
    bars = pd.read_csv(os.path.join(HERE, "..", "data", "massive", "SPY_30m.csv"))
    t = pd.to_datetime(bars["t"], utc=True).dt.tz_convert("America/New_York")
    bars["date"], bars["hm"] = t.dt.tz_localize(None).dt.normalize(), t.dt.strftime("%H:%M")
    piv = lambda col: bars.pivot_table(index="date", columns="hm", values=col, aggfunc="last")
    c, o = piv("close"), piv("open")
    d = pd.DataFrame({"open930": o["09:30"], "p1000": c["09:30"], "p1500": c["14:30"],
                      "p1530": c["15:00"], "p1600": c["15:30"]})
    d = d[d.notna().all(axis=1)]   # drops half days (no 3:30 bar)
    return d


def main():
    d = daily_points()
    div = dividends().reindex(d.index).fillna(0.0)
    prev = d["p1600"].shift()
    d["r_first"] = (d["p1000"] + div) / prev - 1           # previous close -> 10:00
    d["r_open"] = d["p1000"] / d["open930"] - 1             # neighbor: 9:30 -> 10:00
    d["r_12"] = d["p1530"] / d["p1500"] - 1                 # neighbor: 3:00 -> 3:30
    d["r_last"] = d["p1600"] / d["p1530"] - 1               # 3:30 -> 4:00
    d = d.dropna()
    print(f"{len(d)} full trading days, {d.index[0].date()} to {d.index[-1].date()}; "
          f"train to {(SPLIT - pd.Timedelta(days=1)).date()}, test from {SPLIT.date()}")

    px = b._yahoo_chart("SPY")["Close"]
    irx = b._yahoo_chart("^IRX")["Close"].reindex(px.index).ffill()
    cash = (irx / 100 / 252).fillna(0).reindex(d.index).fillna(0)
    spy = px.pct_change().reindex(d.index)

    def strat(signal, cost=COST):
        on = d[signal] > 0
        r = cash.copy()
        r[on] = r[on] + d["r_last"][on] - cost
        return r, (d["r_last"][on] - cost)

    rules = {"27 Intraday momentum (close->10:00 > 0)": "r_first",
             "   neighbor 9:30->10:00 > 0": "r_open", "   neighbor 3:00->3:30 > 0": "r_12"}
    pd.set_option("display.width", 250)
    v = {}
    for wname, sl in {"train": slice(None, SPLIT - pd.Timedelta(days=1)), "test": slice(SPLIT, None)}.items():
        rows = {"SPY buy and hold": stats(spy[sl], cash)}
        for n, sig in rules.items():
            for tag, cost in (("", COST), (" [before costs]", 0.0)):
                r, tr = strat(sig, cost)
                st = stats(r[sl], cash, tr[sl])
                st["SPY same vol MaxDD %"] = stats(vol_matched(spy[sl].dropna(), cash, st["Vol %"] / 100), cash)["MaxDD %"]
                st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
                st["p (Sharpe > SPY)"] = sharpe_diff_p((r[sl] - cash[sl]).dropna(), (spy[sl] - cash[sl]).dropna())
                rows[n + tag] = st
                v.setdefault(n + tag, {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
        x = d[sl]
        for sig in ("r_first", "r_open", "r_12"):
            rho = x[sig].corr(x["r_last"])
            print(f"   correlation of {sig} with last half hour: {rho:.3f} (t {rho * np.sqrt(len(x) - 2) / np.sqrt(1 - rho ** 2):.2f}); "
                  f"last half hour after positive {sig}: {x['r_last'][x[sig] > 0].mean() * 100:.3f}%, "
                  f"after negative: {x['r_last'][x[sig] <= 0].mean() * 100:.3f}%")
        gross = x["r_last"][x["r_first"] > 0].mean()
        print(f"   break-even cost (main rule): {gross / 2 * 1e4:.1f} bp per side")
    n = "27 Intraday momentum (close->10:00 > 0)"
    t, tr = v[n]["test"], v[n]["train"]
    nbs = [k for k in rules if k.startswith("   ")]
    checks = [("test Sharpe above SPY", t["Sharpe - SPY"] > 0),
              ("test MaxDD smaller than SPY at same vol", t["MaxDD %"] > t["SPY same vol MaxDD %"]),
              ("train Sharpe not below SPY", tr["Sharpe - SPY"] >= 0),
              ("neighbors same sign in test", all(np.sign(v[k]["test"]["Sharpe - SPY"]) == np.sign(t["Sharpe - SPY"])
                                                   for k in nbs))]
    print(f"\n{n}: {'PASS (owner rule)' if all(c for _, c in checks) else 'KILL'}; "
          f"test p {t['p (Sharpe > SPY)']:.4f} (multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
