"""FINRA consolidated short interest, mid-month settlement dates 2018 on (run 30). Resumable.
  python edges/finra_fetch.py
"""
import json, os, sys, time, urllib.request
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "finra")
URL = "https://api.finra.org/data/group/otcMarket/name/consolidatedShortInterest"
FIELDS = ["settlementDate", "symbolCode", "marketClassCode", "currentShortPositionQuantity",
          "averageDailyVolumeQuantity", "daysToCoverQuantity", "stockSplitFlag"]


def page(date, offset):
    body = {"limit": 5000, "offset": offset, "fields": FIELDS,
            "compareFilters": [{"compareType": "EQUAL", "fieldName": "settlementDate", "fieldValue": date}]}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "Accept": "application/json"})
    for k in range(4):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                body = r.read()
                return (json.loads(body) if body.strip() else []), int(r.headers.get("record-total", 0) or 0)
        except Exception:
            if k == 3:
                raise
            time.sleep(5 * (k + 1))


def settle_dates():
    """FINRA's mid-month settlement date: the 15th, or the business day before if it is not one;
    found by asking for the 15th and stepping back."""
    out = []
    for m in pd.period_range("2018-01", pd.Timestamp.today().strftime("%Y-%m"), freq="M"):
        out.append([str((m.start_time + pd.Timedelta(days=14) - pd.Timedelta(days=k)).date()) for k in range(5)])
    return out


def main():
    os.makedirs(D, exist_ok=True)
    for cands in settle_dates():
        if any(os.path.exists(f"{D}/{d}.csv") for d in cands):
            continue
        for d in cands:
            rows, total = page(d, 0)
            if total:
                while len(rows) < total:
                    more, _ = page(d, len(rows))
                    if not more:
                        break
                    rows += more
                pd.DataFrame(rows).to_csv(f"{D}/{d}.csv", index=False)
                print(d, total, file=sys.stderr, flush=True)
                break
            time.sleep(0.3)


if __name__ == "__main__":
    main()
