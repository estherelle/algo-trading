"""Data for run 15: listed companies from the SEC records, their Yahoo daily prices and volume,
earnings-release 8-K dates, and shares outstanding. Resumable.
  python edges/smallmid_data.py
"""
import concurrent.futures as cf, json, os, sys, time, urllib.request
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
from sec_8k import get, rows_from   # noqa: E402

OUT = os.path.join(ROOT, "data", "smallmid")
FIL = os.path.join(ROOT, "data", "sec", "filings_smallmid.csv")
SHARES = os.path.join(ROOT, "data", "sec", "shares.csv")


def listed():
    c = pd.read_csv(os.path.join(ROOT, "data", "sec", "companies.csv"))
    rows = []
    for r in c.itertuples():
        ts, ex = str(r.tickers).split("|"), str(r.exchanges).split("|")
        for t, e in zip(ts, ex):
            if e in ("Nasdaq", "NYSE") and t and t != "nan":
                rows.append((r.cik, t))
                break   # first listed class per company
    return pd.DataFrame(rows, columns=["cik", "ticker"])


def yahoo(t):
    p = f"{OUT}/yahoo/{t}.csv"
    if os.path.exists(p) or os.path.exists(p + ".missing"):
        return
    q = f"/v8/finance/chart/{t}?period1=1514764800&period2={int(time.time())}&interval=1d&events=div%2Csplit"
    try:
        req = urllib.request.Request("https://query1.finance.yahoo.com" + q, headers={"User-Agent": "Mozilla/5.0"})
        res = json.load(urllib.request.urlopen(req, timeout=30))["chart"]["result"][0]
        idx = pd.to_datetime(res["timestamp"], unit="s").normalize()
        qt = res["indicators"]["quote"][0]
        df = pd.DataFrame({"adj": res["indicators"]["adjclose"][0]["adjclose"], "raw": qt["close"],
                           "volume": qt["volume"]}, index=idx, dtype=float)
        df[~df.index.duplicated(keep="last")].dropna().to_csv(p)
    except Exception:
        open(p + ".missing", "w").write("")


def main():
    os.makedirs(f"{OUT}/yahoo", exist_ok=True)
    L = listed()
    L.to_csv(f"{OUT}/listed.csv", index=False)
    print(f"{len(L)} Nasdaq/NYSE companies", flush=True)
    with cf.ThreadPoolExecutor(6) as ex:
        list(ex.map(yahoo, [t.replace(".", "-") for t in L.ticker] + ["IWM"]))
    print("prices:", len([f for f in os.listdir(f"{OUT}/yahoo") if f.endswith(".csv")]), flush=True)

    if not os.path.exists(SHARES):
        parts = []
        for ch in pd.read_csv(os.path.join(ROOT, "data", "sec", "facts.csv"), chunksize=2_000_000,
                              usecols=["cik", "concept", "end", "val", "filed"]):
            parts.append(ch[(ch.concept == "EntityCommonStockSharesOutstanding") & ch.cik.isin(set(L.cik))])
        pd.concat(parts).to_csv(SHARES, index=False)
    print("shares rows:", len(pd.read_csv(SHARES)), flush=True)

    done = set(pd.read_csv(FIL).cik) if os.path.exists(FIL) else set()
    for i, cik in enumerate(c for c in sorted(set(L.cik)) if c not in done):
        try:
            j = get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
            parts = [rows_from(j["filings"]["recent"], cik)]
            for f in j["filings"].get("files", []):
                if f.get("filingTo", "9999") >= "2018-01-01":
                    time.sleep(0.15)
                    parts.append(rows_from(get(f"https://data.sec.gov/submissions/{f['name']}"), cik))
            df = pd.concat(parts)
        except Exception as e:
            print(cik, e, flush=True)
            continue
        if not len(df):
            df = pd.DataFrame([{"cik": cik, "form": "none", "filingDate": "", "reportDate": "", "items": ""}])
        df.to_csv(FIL, mode="a", header=not os.path.exists(FIL), index=False)
        if i % 250 == 0:
            print("sec", i, flush=True)
        time.sleep(0.15)


if __name__ == "__main__":
    main()
