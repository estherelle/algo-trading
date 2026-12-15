"""Run 10: pre-FOMC drift in SPY (docs/EDGES.md, run 10 pre-registration).

  python edges/run10.py --dates    # parse and print the announcement dates only
  python edges/run10.py > backtest/results_run10.txt
"""
import os, re, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run9 as r9                  # noqa: E402
from run9 import b, stats, vol_matched, sharpe_diff_p, C_CLOSE, TRAIN, TEST_START, HIST  # noqa: E402

N_TRIALS = 26
D = os.path.join(HERE, "..", "data", "fomc")
SKIP = re.compile(r"unscheduled|cancel|notation|conference call", re.I)


def _last_day(months, days, year):
    """'April/May', '30-1' -> date of the last day."""
    month = months.split("/")[-1].strip()
    day = re.split(r"[-–]", days.strip())[-1]
    return pd.Timestamp(f"{month} {int(day)} {year}")


def announcement_dates():
    out = []
    for y in range(1994, 2021):
        s = open(f"{D}/h{y}.htm", encoding="utf-8", errors="ignore").read()
        for h in re.findall(r"<h5[^>]*>([^<]*)</h5>", s):
            h = " ".join(h.split())
            m = re.match(r"(.+?) Meeting - (\d{4})$", h)
            if not m or SKIP.search(h):
                continue
            text, year = m.groups()
            cross = re.match(r"[A-Za-z]+ \d+\s*[-–]\s*([A-Za-z]+) (\d+)$", text)   # "June 30-July 1"
            if cross:
                out.append(pd.Timestamp(f"{cross.group(1)} {cross.group(2)} {year}"))
            else:
                mo, da = text.split(" ", 1)
                out.append(_last_day(mo, da, year))
    s = open(f"{D}/cal.htm", encoding="utf-8", errors="ignore").read()
    parts = re.split(r"(\d{4}) FOMC Meetings", s)
    for year, body in zip(parts[1::2], parts[2::2]):
        if int(year) < 2021:
            continue
        months = re.findall(r'fomc-meeting__month[^"]*"[^>]*>\s*(?:<strong>)?([^<]+)', body)
        dates = re.findall(r'fomc-meeting__date[^"]*"[^>]*>([^<]+)<', body)
        for mo, da in zip(months, dates):
            if SKIP.search(da) or SKIP.search(mo):
                continue
            da = da.replace("*", "").strip()
            if not re.fullmatch(r"[\d\-–]+", da):
                continue
            out.append(_last_day(mo.strip(), da, year))
    out = sorted(set(out))
    # two "meetings" a day apart (2003-09-15/16): only the later one ended with the statement
    out = [d for i, d in enumerate(out) if not (i + 1 < len(out) and (out[i + 1] - d).days <= 3)]
    return pd.DatetimeIndex(out)


def main():
    dates = announcement_dates()
    if "--dates" in sys.argv:
        print(len(dates), "scheduled announcement dates")
        for y, g in pd.Series(dates, index=dates).groupby(dates.year):
            print(y, len(g), [d.strftime("%m-%d") for d in g])
        return
    px = b._yahoo_chart("SPY")
    c = px["Close"]
    irx = b._yahoo_chart("^IRX")["Close"].reindex(c.index).ffill()
    cash = (irx / 100 / 252).fillna(0)
    spy, cc, idx = c.pct_change(), c.pct_change(), c.index
    ann = idx[idx.isin(dates)]
    missing = [d.date() for d in dates if d not in set(idx) and d <= idx[-1] and d >= idx[0]]
    print(f"{len(ann)} announcement days in SPY's history; not trading days: {missing}")

    def hold(days):
        r = cash.copy()
        on = pd.Series(idx.isin(days), index=idx)
        r[on] = cc[on]
        start, end = on & ~on.shift(fill_value=False), on & ~on.shift(-1, fill_value=False)
        r[start] -= C_CLOSE
        r[end] -= C_CLOSE
        tr = (1 + r[on]).groupby(start.cumsum()[on]).prod() - 1
        tr.index = idx[end.values]
        return r, tr

    pos = np.flatnonzero(idx.isin(ann))
    strat = {"26 Pre-FOMC (announcement day)": hold(ann),
             "   neighbor day before + announcement day": hold(idx[sorted({j for i in pos for j in (i - 1, i)})])}
    windows = {"history 1994-2017": ("1994-01-01", HIST[1]), "train 2018-2022": TRAIN,
               "test 2023 on": (TEST_START, str(idx[-1].date()))}
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in windows.items():
        sl = slice(a, z)
        rows = {"SPY buy and hold": stats(spy[sl], cash)}
        for n, (r, tr) in strat.items():
            st = stats(r[sl], cash, tr[sl])
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[sl].dropna(), cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[sl] - cash[sl]).dropna(), (spy[sl] - cash[sl]).dropna())
            rows[n] = st
            v.setdefault(n, {})[wname] = st
        print(f"\n== {wname} ({a} to {z}) ==\n" + pd.DataFrame(rows).T.round(3).to_string())
        x = cc[sl]
        on = x[x.index.isin(ann)]
        off = x[~x.index.isin(ann)]
        print(f"Announcement-day mean {on.mean() * 100:.3f}% (n {len(on)}) vs other days {off.mean() * 100:.3f}%; "
              f"t = {(on.mean() - off.mean()) / np.sqrt(on.var() / len(on) + off.var() / len(off)):.2f}")
    n = "26 Pre-FOMC (announcement day)"
    t, tr = v[n]["test 2023 on"], v[n]["train 2018-2022"]
    nb = v["   neighbor day before + announcement day"]["test 2023 on"]
    checks = [("test Sharpe above SPY", t["Sharpe - SPY"] > 0),
              ("test MaxDD smaller than SPY at same vol", t["MaxDD %"] > t["SPY same vol MaxDD %"]),
              ("train Sharpe not below SPY", tr["Sharpe - SPY"] >= 0),
              ("neighbor same sign in test", np.sign(nb["Sharpe - SPY"]) == np.sign(t["Sharpe - SPY"]))]
    print(f"\n{n}: {'PASS (owner rule)' if all(c for _, c in checks) else 'KILL'}; "
          f"test p {t['p (Sharpe > SPY)']:.4f} (multiple-testing bar {0.05 / N_TRIALS:.4f})")
    for k, ok in checks:
        print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
