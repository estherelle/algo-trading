"""Download SPY 30-minute bars from Massive (formerly Polygon), month by month (free plan:
5 requests a minute). The key is injected by the session's network proxy.
  python edges/massive_fetch.py
"""
import json, os, time, urllib.request
import pandas as pd

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "massive")


def get(url):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer proxy-injected"})
    return json.load(urllib.request.urlopen(req, timeout=60))


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for a in pd.date_range("2024-12-01", pd.Timestamp.today(), freq="MS"):
        z = a + pd.offsets.MonthEnd(0)
        url = (f"https://api.massive.com/v2/aggs/ticker/SPY/range/30/minute/{a.date()}/{z.date()}"
               "?adjusted=true&sort=asc&limit=50000")
        j = get(url)
        res = j.get("results") or []
        print(a.date(), j.get("status"), len(res), (j.get("message") or "")[:80], flush=True)
        rows += res
        time.sleep(13)
    df = pd.DataFrame(rows)
    df["t"] = pd.to_datetime(df["t"], unit="ms", utc=True).dt.tz_convert("America/New_York")
    df.rename(columns={"o": "open", "h": "high", "l": "low", "c": "close", "v": "volume"})[
        ["t", "open", "high", "low", "close", "volume"]].drop_duplicates("t").to_csv(f"{OUT}/SPY_30m.csv", index=False)


if __name__ == "__main__":
    main()
