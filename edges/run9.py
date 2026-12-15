"""Run 9: calendar and auction edges in SPY (docs/EDGES.md, run 9 pre-registration).

  python edges/run9.py > backtest/results_run9.txt
"""
import json, os, sys, time, urllib.request
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "backtest"))
sys.path.insert(0, os.path.join(HERE, "..", "bigcap"))
import backtest as b               # noqa: E402
from run5 import sharpe_diff_p     # noqa: E402

N_TRIALS = 25
FEE, SLIP_CLOSE, SLIP_OPEN = 0.0005, 0.0002, 0.0005
C_CLOSE, C_OPEN = FEE + SLIP_CLOSE, FEE + SLIP_OPEN
TRAIN = ("2018-01-01", "2022-12-31")
TEST_START = "2023-01-01"
HIST = ("1993-02-01", "2017-12-31")
# Closures nobody could know about at the previous close (no look-ahead for #24)
UNSCHEDULED = {pd.Timestamp("2001-09-11"), pd.Timestamp("2012-10-29")}


def yahoo_close(t, start=-631152000):
    q = f"/v8/finance/chart/{t}?period1={start}&period2={int(time.time())}&interval=1d"
    req = urllib.request.Request("https://query1.finance.yahoo.com" + q, headers={"User-Agent": "Mozilla/5.0"})
    res = json.load(urllib.request.urlopen(req, timeout=60))["chart"]["result"][0]
    idx = pd.to_datetime(res["timestamp"], unit="s").normalize()
    s = pd.Series(res["indicators"]["quote"][0]["close"], index=idx, dtype=float)
    return s[~s.index.duplicated(keep="last")].dropna()


def pre_holiday_days(idx):
    """Trading days followed by a weekday with no trading (a scheduled closure)."""
    out = []
    for d, n in zip(idx[:-1], idx[1:]):
        gap = pd.bdate_range(d + pd.Timedelta(days=1), n - pd.Timedelta(days=1))
        if len(gap) and not (set(gap) & UNSCHEDULED):
            out.append(d)
    return pd.DatetimeIndex(out)


def month_days(idx):
    """Trading-day number within the month (1, 2, ...) and from the end (-1 = last)."""
    s = pd.Series(idx, index=idx)
    g = s.groupby([idx.year, idx.month])
    return pd.Series(g.cumcount().values + 1, index=idx), pd.Series(-(g.cumcount(ascending=False).values + 1), index=idx)


def strategies(o, c, cash):
    """Daily returns of each rule after costs, and its list of trades (net returns)."""
    cc, co, oc = c.pct_change(), o / c.shift() - 1, c / o - 1
    idx = c.index
    fwd, back = month_days(idx)
    pre = set(pre_holiday_days(idx))
    out = {}

    def hold_days(name, days):
        """Hold SPY over the close-to-close returns of the given days (consecutive runs = one trade)."""
        r = cash.copy()
        on = pd.Series(idx.isin(days), index=idx)
        r[on] = cc[on]
        start = on & ~on.shift(fill_value=False)
        end = on & ~on.shift(-1, fill_value=False)
        r[start] -= C_CLOSE   # bought at the previous close
        r[end] -= C_CLOSE     # sold at this close
        tid = start.cumsum()[on]
        trades = (1 + r[on]).groupby(tid).prod() - 1
        trades.index = idx[end.values]   # label each trade by its exit date
        out[name] = (r, trades)

    def tom(first_back, last_fwd):
        return idx[(back.values >= first_back) | (fwd.values <= last_fwd)]

    hold_days("22 Turn of month (days -1..+3)", tom(-1, 3))
    hold_days("   neighbor -2..+3", tom(-2, 3))
    hold_days("   neighbor -1..+2", tom(-1, 2))
    pre_idx = [i for i, d in enumerate(idx) if d in pre]
    hold_days("24 Pre-holiday (last day before)", idx[pre_idx])
    hold_days("   neighbor last 2 days before", idx[sorted({j for i in pre_idx for j in (i - 1, i) if j >= 0})])

    r = co - C_CLOSE - C_OPEN   # every day: bought at yesterday's close, sold at today's open
    out["23 Overnight (close to open)"] = (r, r.dropna())

    def gap(name, th, slip_open=C_OPEN):
        g = co <= -th
        r = cash.copy()
        r[g] = oc[g] - slip_open - C_CLOSE
        out[name] = (r, r[g])

    gap("25 Gap-down reversion (open <= -1%)", 0.01)
    gap("   neighbor -0.5%", 0.005)
    gap("   neighbor -1.5%", 0.015)
    gap("   -1% filled after the open (0.10% slippage)", 0.01, FEE + 0.0010)
    return out


def stats(r, cash, trades=None):
    r = r.dropna()
    ex = r - cash.reindex(r.index)
    eq = (1 + r).cumprod()
    down = ex[ex < 0]
    s = {"CAGR %": (eq.iloc[-1] ** (252 / len(r)) - 1) * 100, "Vol %": r.std() * np.sqrt(252) * 100,
         "Sharpe": ex.mean() / ex.std() * np.sqrt(252),
         "Sortino": ex.mean() / np.sqrt((down ** 2).mean()) * np.sqrt(252) if len(down) else np.nan,
         "MaxDD %": (eq / eq.cummax() - 1).min() * 100}
    if trades is not None:
        s.update({"Trades": len(trades), "Win %": (trades > 0).mean() * 100,
                  "Avg trade %": trades.mean() * 100,
                  "t (trades)": trades.mean() / trades.std() * np.sqrt(len(trades)) if len(trades) > 1 else np.nan})
    return s


def vol_matched(spy_r, cash, vol):
    k = vol / (spy_r.std() * np.sqrt(252))
    return k * spy_r + (1 - k) * cash


def main():
    px = b._yahoo_chart("SPY")
    o, c = px["Open"], px["Close"]
    irx = b._yahoo_chart("^IRX")["Close"].reindex(c.index).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy = c.pct_change()
    strat = strategies(o, c, cash)
    end = c.index[-1]
    windows = {"history 1993-2017": HIST, "train 2018-2022": TRAIN, "test 2023 on": (TEST_START, str(end.date()))}
    pd.set_option("display.width", 250)
    verdict = {}
    for wname, (a, z) in windows.items():
        rows, sl = {}, slice(a, z)
        rows["SPY buy and hold"] = stats(spy[sl], cash)
        for n, (r, tr) in strat.items():
            st = stats(r[sl], cash, tr[sl])
            vm = vol_matched(spy[sl].dropna(), cash, st["Vol %"] / 100)
            st["SPY same vol MaxDD %"] = stats(vm, cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[sl] - cash[sl]).dropna(), (spy[sl] - cash[sl]).dropna())
            rows[n] = st
            verdict.setdefault(n, {})[wname] = st
        print(f"\n== {wname} ({a} to {z}) ==")
        print(pd.DataFrame(rows).T.round(3).to_string())

    print("\n== Pass rule: test Sharpe > SPY, test MaxDD smaller than SPY at the same volatility, "
          "train Sharpe >= SPY, neighbors same sign ==")
    groups = {"22": [k for k in strat if k.startswith("22")] + ["   neighbor -2..+3", "   neighbor -1..+2"],
              "23": ["23 Overnight (close to open)"],
              "24": [k for k in strat if k.startswith("24")] + ["   neighbor last 2 days before"],
              "25": [k for k in strat if k.startswith("25")] + ["   neighbor -0.5%", "   neighbor -1.5%"]}
    for g, names in groups.items():
        n = names[0]
        t, tr = verdict[n]["test 2023 on"], verdict[n]["train 2018-2022"]
        checks = [("test Sharpe above SPY", t["Sharpe - SPY"] > 0),
                  ("test MaxDD smaller than SPY at same vol", t["MaxDD %"] > t["SPY same vol MaxDD %"]),
                  ("train Sharpe not below SPY", tr["Sharpe - SPY"] >= 0),
                  ("neighbors same sign in test", all(np.sign(verdict[k]["test 2023 on"]["Sharpe - SPY"])
                                                      == np.sign(t["Sharpe - SPY"]) for k in names[1:]))]
        ok = all(v for _, v in checks)
        print(f"{n}: {'PASS (owner rule)' if ok else 'KILL'}; test p {t['p (Sharpe > SPY)']:.4f} "
              f"(multiple-testing bar {0.05 / N_TRIALS:.4f})")
        for k, v in checks:
            print(f"    {'pass' if v else 'FAIL'}  {k}")

    print("\n== Long history on the S&P 500 price index (closes only, no costs): mean daily return % ==")
    g = yahoo_close("^GSPC")
    g = g[g.index >= "1953-01-01"]   # five-day trading weeks from 1953
    gr = g.pct_change()
    fwd, back = month_days(g.index)
    tomd = (back >= -1) | (fwd <= 3)
    pre = gr.index.isin(pre_holiday_days(g.index))
    for lab, (a, z) in {"1953-1987 (before the papers)": ("1953", "1987"), "1988-2017": ("1988", "2017"),
                        "2018 on": ("2018", "2100")}.items():
        x = gr[a:z]
        m = lambda mask: x[mask[(gr.index >= x.index[0]) & (gr.index <= x.index[-1])]]
        t_, o_, h_ = m(tomd.values), m(~tomd.values & ~pre), m(pre)
        tt = (t_.mean() - o_.mean()) / np.sqrt(t_.var() / len(t_) + o_.var() / len(o_))
        print(f"{lab}: turn-of-month days {t_.mean() * 100:.3f} (n {len(t_)}), pre-holiday {h_.mean() * 100:.3f} "
              f"(n {len(h_)}), other days {o_.mean() * 100:.3f}; turn-of-month minus other t = {tt:.2f}")


if __name__ == "__main__":
    main()
