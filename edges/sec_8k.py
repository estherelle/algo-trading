"""Earnings-release dates (8-K item 2.02) and 10-Q/10-K filing dates from SEC submissions
data, for S&P 500 members since 2019. Resumable.
  python edges/sec_8k.py
"""
import json, os, sys, time, urllib.request
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data")
OUT = os.path.join(D, "sec", "filings_sp500.csv")
UA = "algo-trading-backtest research script"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def cik_map():
    c = pd.read_csv(os.path.join(D, "sec", "companies.csv"))
    m = {}
    for r in c.itertuples():
        for t in str(r.tickers).split("|"):
            if t and t != "nan":
                m.setdefault(t.replace("-", "."), r.cik)
    cur = pd.read_csv(os.path.join(D, "sp500", "sp500_current.csv"))   # Wikipedia list with CIKs
    for r in cur.itertuples():
        m[r.Symbol] = int(r.CIK)
    sys.path.insert(0, os.path.join(HERE, "..", "bigcap"))
    from run4 import renames
    for old, new in renames(set()).items():   # run 4 amendment 1 renames (e.g. ABC -> COR)
        if new in m:
            m.setdefault(old, m[new])
    return m


def members_since(year=2019):
    mem = pd.read_csv(os.path.join(D, "sp500", "sp500_ticker_start_end.csv"), parse_dates=["start_date", "end_date"])
    return sorted(set(mem.loc[mem.end_date.isna() | (mem.end_date >= f"{year}-01-01"), "ticker"]))


def rows_from(block, cik):
    keys = ["form", "filingDate", "reportDate", "items"]
    df = pd.DataFrame({k: block.get(k, []) for k in keys})
    df = df[df.form.isin(["8-K", "10-Q", "10-K"]) & (df.filingDate >= "2018-01-01")]
    df.insert(0, "cik", cik)
    return df


def main():
    m = cik_map()
    tick = members_since()
    ciks = sorted({m[t] for t in tick if t in m})
    print(f"{len(tick)} members since 2019, {len(ciks)} linked to an SEC CIK; unlinked: "
          f"{[t for t in tick if t not in m]}", file=sys.stderr)
    done = set(pd.read_csv(OUT).cik) if os.path.exists(OUT) else set()
    for i, cik in enumerate(c for c in ciks if c not in done):
        j = get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
        parts = [rows_from(j["filings"]["recent"], cik)]
        for f in j["filings"].get("files", []):
            if f.get("filingTo", "9999") >= "2018-01-01":
                time.sleep(0.15)
                parts.append(rows_from(get(f"https://data.sec.gov/submissions/{f['name']}"), cik))
        df = pd.concat(parts)
        if not len(df):
            df = pd.DataFrame([{"cik": cik, "form": "none", "filingDate": "", "reportDate": "", "items": ""}])
        df.to_csv(OUT, mode="a", header=not os.path.exists(OUT), index=False)
        if i % 50 == 0:
            print(i, cik, file=sys.stderr, flush=True)
        time.sleep(0.15)


if __name__ == "__main__":
    main()
