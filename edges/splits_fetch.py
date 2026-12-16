"""Run 50 data: split ex-dates from Yahoo's chart API events (docs/EDGES.md, run 50).
  python edges/splits_fetch.py      # data/splits/<ticker>.csv (date, ratio); empty file if none
"""
import os, sys, json, time, urllib.request
import concurrent.futures as cf
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
OUT = os.path.join(ROOT, "data", "splits")


def fetch(t):
    p = f"{OUT}/{t}.csv"
    if os.path.exists(p):
        return t, "cached"
    q = f"/v8/finance/chart/{t.replace('.', '-')}?period1=883612800&period2={int(time.time())}&interval=1mo&events=split"
    for k in range(3):
        for host in ("query1.finance.yahoo.com", "query2.finance.yahoo.com"):
            try:
                req = urllib.request.Request(f"https://{host}{q}", headers={"User-Agent": "Mozilla/5.0"})
                res = json.load(urllib.request.urlopen(req, timeout=30))["chart"]["result"][0]
                sp = res.get("events", {}).get("splits", {})
                rows = [{"date": pd.to_datetime(v["date"], unit="s").normalize().date(),
                         "ratio": v["numerator"] / v["denominator"]} for v in sp.values() if v.get("denominator")]
                pd.DataFrame(rows, columns=["date", "ratio"]).to_csv(p, index=False)
                return t, len(rows)
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return t, "404"
            except Exception:
                pass
        time.sleep(2 * (k + 1))
    return t, "failed"


def main():
    os.makedirs(OUT, exist_ok=True)
    cov = pd.read_csv(os.path.join(ROOT, "data", "sp500", "yahoo_coverage.csv"))
    sp = set(os.path.splitext(f)[0] for f in os.listdir(os.path.join(ROOT, "data", "sp500", "yahoo")))
    sm = set(pd.read_csv(os.path.join(ROOT, "data", "smallmid", "listed.csv")).ticker)
    tick = sorted(sp | sm)
    print(f"tickers: {len(tick)}", flush=True)
    res = {}
    with cf.ThreadPoolExecutor(4) as ex:
        for t, r in ex.map(fetch, tick):
            res[t] = r
    s = pd.Series(res)
    print(f"done: with splits {(s.apply(lambda x: isinstance(x, int) and x > 0)).sum()}, none {(s == 0).sum()}, "
          f"404 {(s == '404').sum()}, failed {(s == 'failed').sum()}")


if __name__ == "__main__":
    main()
