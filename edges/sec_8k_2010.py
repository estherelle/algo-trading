"""8-K and 10-Q/10-K filing dates 2010-2017 for S&P 500 members since 2010 (run 21). Resumable.
  python edges/sec_8k_2010.py
"""
import os, sys, time
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sec_8k import get, cik_map, members_since, D   # noqa: E402

OUT = os.path.join(D, "sec", "filings_sp500_2010.csv")


def rows(block, cik):
    keys = ["form", "filingDate", "reportDate", "items"]
    df = pd.DataFrame({k: block.get(k, []) for k in keys})
    df = df[df.form.isin(["8-K", "10-Q", "10-K"]) & (df.filingDate >= "2010-01-01") & (df.filingDate < "2018-01-01")]
    df.insert(0, "cik", cik)
    return df


def main():
    m = cik_map()
    ciks = sorted({m[t] for t in members_since(2010) if t in m})
    done = set(pd.read_csv(OUT).cik) if os.path.exists(OUT) else set()
    print(f"{len(ciks)} CIKs, {len(done)} done", file=sys.stderr)
    for i, cik in enumerate(c for c in ciks if c not in done):
        try:
            j = get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
        except Exception as e:
            print("skip", cik, e, file=sys.stderr); continue
        parts = [rows(j["filings"]["recent"], cik)]
        for f in j["filings"].get("files", []):
            if f.get("filingTo", "9999") >= "2010-01-01" and f.get("filingFrom", "0000") < "2018-01-01":
                time.sleep(0.12)
                parts.append(rows(get(f"https://data.sec.gov/submissions/{f['name']}"), cik))
        df = pd.concat(parts)
        if not len(df):
            df = pd.DataFrame([{"cik": cik, "form": "none", "filingDate": "", "reportDate": "", "items": ""}])
        df.to_csv(OUT, mode="a", header=not os.path.exists(OUT), index=False)
        if i % 100 == 0:
            print(i, file=sys.stderr, flush=True)
        time.sleep(0.12)


if __name__ == "__main__":
    main()
