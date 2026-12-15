"""Free fundamentals from SEC EDGAR XBRL (run 3, amendment 1).

  python -m smallcap.sec        # resumable; writes data/sec/{companies.csv, facts.csv}

Stays under the SEC's 10 requests/second fair-access limit.
"""
import concurrent.futures as cf, csv, json, os, sys, threading, time, urllib.request

ROOT = os.path.join(os.path.dirname(__file__), "..", "data", "sec")
UA = os.environ.get("SEC_USER_AGENT", "algo-trading-backtest research script")
FRAME = "https://data.sec.gov/api/xbrl/frames/us-gaap/{c}/USD-per-shares/{p}.json"
FACTS = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
SUBS = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
CONCEPTS = {
    "us-gaap": ["EarningsPerShareBasic", "EarningsPerShareBasicAndDiluted", "NetIncomeLoss",
                "Assets", "AssetsCurrent", "LiabilitiesCurrent", "StockholdersEquity",
                "NetCashProvidedByUsedInOperatingActivities", "LongTermDebtNoncurrent",
                "LongTermDebt", "GrossProfit", "Revenues", "SalesRevenueNet",
                "RevenueFromContractWithCustomerExcludingAssessedTax", "CostOfRevenue",
                "WeightedAverageNumberOfSharesOutstandingBasic"],
    "dei": ["EntityCommonStockSharesOutstanding"],
}
_lock, _last = threading.Lock(), [0.0]


def get(url, tries=5):
    for k in range(tries):
        with _lock:  # global pacing: at most ~8 requests a second
            wait = _last[0] + 0.125 - time.time()
            if wait > 0:
                time.sleep(wait)
            _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 ** k)
        except Exception:
            time.sleep(2 ** k)
    return None


def list_ciks():
    ciks = {}
    periods = [f"CY{y}Q{q}" for y in range(2009, 2027) for q in range(1, 5)]
    for c in ("EarningsPerShareBasic", "EarningsPerShareBasicAndDiluted"):
        for p in periods:
            d = get(FRAME.format(c=c, p=p))
            for row in (d or {}).get("data", []):
                ciks.setdefault(row["cik"], row["entityName"])
    return ciks


def one(cik):
    facts, subs = get(FACTS.format(cik=cik)), get(SUBS.format(cik=cik))
    rows = []
    for ns, names in CONCEPTS.items():
        for name in names:
            units = (facts or {}).get("facts", {}).get(ns, {}).get(name, {}).get("units", {})
            for unit, vals in units.items():
                for v in vals:
                    if v.get("form") not in ("10-K", "10-Q", "10-K/A", "10-Q/A", "10-KT"):
                        continue
                    rows.append([cik, name, unit, v.get("start", ""), v["end"], v["val"], v["filed"],
                                 v["form"], v.get("fp", ""), v.get("fy", ""), v["accn"], v.get("frame", "")])
    s = subs or {}
    meta = [cik, s.get("name", ""), "|".join(str(x or "") for x in s.get("tickers", [])),
            "|".join(str(x or "") for x in s.get("exchanges", [])),
            s.get("sic", ""), s.get("sicDescription", ""),
            "|".join(str(f.get("name") or "") for f in s.get("formerNames", [])), s.get("entityType", "")]
    return meta, rows


def main():
    os.makedirs(ROOT, exist_ok=True)
    cik_file = f"{ROOT}/ciks.json"
    if not os.path.exists(cik_file):
        json.dump(list_ciks(), open(cik_file, "w"))
    ciks = sorted(int(k) for k in json.load(open(cik_file)))
    comp_f, fact_f = f"{ROOT}/companies.csv", f"{ROOT}/facts.csv"
    done = set()
    if os.path.exists(comp_f):
        done = {int(r[0]) for r in csv.reader(open(comp_f)) if r and r[0].isdigit()}
    todo = [c for c in ciks if c not in done]
    print(f"{len(ciks)} companies, {len(done)} done, {len(todo)} to fetch", file=sys.stderr)
    new = not os.path.exists(comp_f)
    with open(comp_f, "a", newline="") as fc, open(fact_f, "a", newline="") as ff:
        wc, wf = csv.writer(fc), csv.writer(ff)
        if new:
            wc.writerow(["cik", "name", "tickers", "exchanges", "sic", "sic_desc", "former_names", "type"])
            wf.writerow(["cik", "concept", "unit", "start", "end", "val", "filed", "form", "fp", "fy", "accn", "frame"])
        with cf.ThreadPoolExecutor(6) as ex:
            for i, (meta, rows) in enumerate(ex.map(one, todo), 1):
                wf.writerows(rows)
                wc.writerow(meta)  # company row last, so a restart refetches partial ones
                if i % 250 == 0:
                    fc.flush(); ff.flush()
                    print(f"{i}/{len(todo)}", file=sys.stderr)


if __name__ == "__main__":
    main()
