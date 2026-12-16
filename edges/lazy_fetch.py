"""Run 37 (trial #60, Lazy Prices) data: word counts of each S&P 500 member's 10-K, 2011 on.

  python edges/lazy_fetch.py            # resumable; re-run to continue or retry errors

For every CIK of a point-in-time S&P 500 member since 2010 (sec_8k.cik_map / members_since),
lists its 10-K filings (form exactly "10-K") filed 2011-01-01 on, downloads the primary document,
converts it to plain text (BeautifulSoup get_text), lower-cases it, keeps words of letters only
([a-z]+) and stores only the word counts (gzip pickle of a collections.Counter) under
data/lazy/counts/. data/lazy/index.csv lists cik, filingDate, accession, n_words.

Submissions are listed with all of EDGAR's older pages that reach 2011 or later. (pr_eps.submissions
only reads older pages reaching 2018 or later, which drops 2011-2017 10-Ks of heavy filers whose
"recent" block - the latest 1000 filings - does not reach back that far.)
"""
import gzip, json, os, pickle, re, sys, time, warnings
from collections import Counter
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pr_eps                                   # noqa: E402
from sec_8k import cik_map, members_since       # noqa: E402

D = os.path.join(HERE, "..", "data", "lazy")
CNT, SUBS = os.path.join(D, "counts"), os.path.join(D, "subs")
for _d in (CNT, SUBS):
    os.makedirs(_d, exist_ok=True)
INDEX, ERR = os.path.join(D, "index.csv"), os.path.join(D, "errors.csv")
START = "2011-01-01"
NPROC = 4
WORD = re.compile(r"[a-z]+")


def submissions(cik):
    """form, filingDate, accessionNumber, primaryDocument of all filings, pages reaching 2011+."""
    p = f"{SUBS}/{cik}.json"
    if os.path.exists(p):
        return json.load(open(p))
    j = json.loads(pr_eps.fetch(f"https://data.sec.gov/submissions/CIK{cik:010d}.json"))
    rows = [j["filings"]["recent"]]
    for f in j["filings"].get("files", []):
        if f.get("filingTo", "9999") >= START:
            rows.append(json.loads(pr_eps.fetch(f"https://data.sec.gov/submissions/{f['name']}")))
    keys = ["form", "filingDate", "accessionNumber", "primaryDocument"]
    out = {k: sum((list(r.get(k, [])) for r in rows), []) for k in keys}
    json.dump(out, open(p, "w"))
    return out


def counts(html):
    from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
    warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
    text = BeautifulSoup(html, "lxml").get_text(" ")
    return Counter(WORD.findall(text.lower()))


def _init():
    pr_eps.SPACING = 0.125 * NPROC     # 4 processes x one request per 0.5 s = 8 requests a second


def _read(job):
    cik, date, acc, doc = job
    try:
        url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{doc}"
        c = counts(pr_eps.fetch(url))
        with gzip.open(f"{CNT}/{acc}.pkl.gz", "wb") as f:
            pickle.dump(dict(c), f, protocol=4)
        return {"cik": cik, "filingDate": date, "accession": acc, "n_words": sum(c.values())}, None
    except Exception as ex:
        return None, {"cik": cik, "filingDate": date, "accession": acc, "error": f"{type(ex).__name__}: {ex}"[:200]}


def load(acc):
    with gzip.open(f"{CNT}/{acc}.pkl.gz", "rb") as f:
        return pickle.load(f)


def main():
    from concurrent.futures import ProcessPoolExecutor
    pr_eps.SPACING = 0.125
    m = cik_map()
    tick = members_since(2010)
    ciks = sorted({m[t] for t in tick if t in m})
    print(f"{len(tick)} members since 2010, {len(ciks)} CIKs", flush=True)
    jobs = []
    for i, c in enumerate(ciks):
        try:
            s = pd.DataFrame(submissions(c))
        except Exception as ex:
            print(f"submissions {c}: {type(ex).__name__}", flush=True)
            continue
        s = s[(s.form == "10-K") & (s.filingDate >= START)].drop_duplicates("accessionNumber")
        jobs += [(c, r.filingDate, r.accessionNumber, r.primaryDocument) for r in s.itertuples()
                 if isinstance(r.primaryDocument, str) and r.primaryDocument]
        if i % 100 == 0:
            print(f"submissions {i}/{len(ciks)}, {len(jobs)} 10-Ks so far", flush=True)
    done = set(pd.read_csv(INDEX).accession) if os.path.exists(INDEX) else set()
    todo = [j for j in jobs if j[2] not in done]
    print(f"{len(jobs)} 10-Ks listed, {len(todo)} to read", flush=True)
    t0 = time.time()
    with ProcessPoolExecutor(NPROC, initializer=_init) as pool:
        for k, (row, err) in enumerate(pool.map(_read, todo, chunksize=2)):
            if row:
                pd.DataFrame([row]).to_csv(INDEX, mode="a", header=not os.path.exists(INDEX), index=False)
            else:
                pd.DataFrame([err]).to_csv(ERR, mode="a", header=not os.path.exists(ERR), index=False)
            if k % 200 == 0:
                print(f"{k}/{len(todo)} read, {time.time() - t0:.0f} s", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
