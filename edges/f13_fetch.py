"""Run 41 data: SEC Form 13F data sets -> holdings of S&P 500 names (docs/EDGES.md, run 41).
  python edges/f13_fetch.py      # writes data/f13/rows_<file>.csv.gz, deletes each zip after use
Keeps original 13F-HR filings filed within 46 days of the quarter end, share positions only,
and only rows whose normalized issuer name matches a name of an S&P 500 member since 2012.
"""
import os, re, sys, io, zipfile, time, urllib.request
import concurrent.futures as cf
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.join(HERE, "..")
OUT = os.path.join(ROOT, "data", "f13")
PAGE = "https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets"
SUFFIX = set("INC INCORPORATED CORP CORPORATION CO COMPANY LTD LIMITED PLC THE HOLDINGS HOLDING HLDGS "
             "GROUP GRP NV SA AG LP LLC NEW DEL DE MD COS CL COM".split())


def ua():
    return {"User-Agent": "algo-trading research " + open(os.path.join(ROOT, ".sec_contact")).read().strip()}


def norm(name):
    s = re.sub(r"/[A-Z]{2,3}/?\s*$", " ", str(name).upper()).replace("&", " AND ")
    toks = [t for t in re.sub(r"[^A-Z0-9 ]", " ", s).split() if t not in SUFFIX]
    return " ".join(toks)


def keys(name):
    """Exact key and a 2-token prefix key."""
    n = norm(name)
    t = n.split()
    return n, " ".join(t[:2]) if len(t) >= 2 else (n if len(n) >= 5 else None)


def sp500_names():
    """normalized name -> set of CIKs, for S&P 500 members since 2012 (current and former names)."""
    from sec_8k import cik_map
    mem = pd.read_csv(os.path.join(ROOT, "data", "sp500", "sp500_ticker_start_end.csv"), parse_dates=["start_date", "end_date"])
    tick = set(mem.loc[mem.end_date.isna() | (mem.end_date >= "2012-01-01"), "ticker"])
    m = cik_map()
    ciks = {m[t] for t in tick if t in m}
    c = pd.read_csv(os.path.join(ROOT, "data", "sec", "companies.csv"))
    c = c[c.cik.isin(ciks)]
    exact, prefix = {}, {}
    for r in c.itertuples():
        for nm in [r.name] + (str(r.former_names).split("|") if isinstance(r.former_names, str) else []):
            e, p = keys(nm)
            if e:
                exact.setdefault(e, set()).add(r.cik)
            if p:
                prefix.setdefault(p, set()).add(r.cik)
    cur = pd.read_csv(os.path.join(ROOT, "data", "sp500", "sp500_current.csv"))   # amendment 1
    for r in cur.itertuples():
        if int(r.CIK) in ciks:
            e, p = keys(r.Security)
            if e:
                exact.setdefault(e, set()).add(int(r.CIK))
            if p:
                prefix.setdefault(p, set()).add(int(r.CIK))
    return exact, prefix


def smallmid_names():
    """Run 43: normalized name -> set of CIKs for run 15's listed companies."""
    L = pd.read_csv(os.path.join(ROOT, "data", "smallmid", "listed.csv"))
    ciks = set(L.cik)
    c = pd.read_csv(os.path.join(ROOT, "data", "sec", "companies.csv"))
    c = c[c.cik.isin(ciks)]
    exact, prefix = {}, {}
    for r in c.itertuples():
        for nm in [r.name] + (str(r.former_names).split("|") if isinstance(r.former_names, str) else []):
            e, p = keys(nm)
            if e:
                exact.setdefault(e, set()).add(r.cik)
            if p:
                prefix.setdefault(p, set()).add(r.cik)
    return exact, prefix


def urls():
    req = urllib.request.Request(PAGE, headers=ua())
    html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
    return sorted(set("https://www.sec.gov" + u for u in re.findall(r'href="(/files/[^"]*form13f\.zip)"', html)))


def process(url, exact, prefix, stem="rows_"):
    tag = url.rsplit("/", 1)[1].replace("_form13f.zip", "")
    out = os.path.join(OUT, f"{stem}{tag}.csv.gz")
    if os.path.exists(out):
        return tag, "cached"
    zp = os.path.join(OUT, f"{tag}.zip")
    for k in range(4):
        try:
            if not os.path.exists(zp):
                req = urllib.request.Request(url, headers=ua())
                with urllib.request.urlopen(req, timeout=600) as r, open(zp + ".part", "wb") as f:
                    while True:
                        b = r.read(1 << 20)
                        if not b:
                            break
                        f.write(b)
                os.rename(zp + ".part", zp)
            z = zipfile.ZipFile(zp)
            break
        except Exception as e:
            for p in (zp, zp + ".part"):
                if os.path.exists(p):
                    os.remove(p)
            time.sleep(5 * (k + 1))
    else:
        return tag, "download failed"
    names = {n.rsplit("/", 1)[-1].upper(): n for n in z.namelist() if not n.endswith("/")}
    sub = pd.read_csv(z.open(names["SUBMISSION.TSV"]), sep="\t", dtype=str)
    sub = sub[sub.SUBMISSIONTYPE == "13F-HR"].copy()
    sub["fd"] = pd.to_datetime(sub.FILING_DATE, format="%d-%b-%Y")
    sub["period"] = pd.to_datetime(sub.PERIODOFREPORT, format="%d-%b-%Y")
    sub = sub[(sub.fd <= sub.period + pd.Timedelta(days=46)) & (sub.fd > sub.period)]
    acc = set(sub.ACCESSION_NUMBER)
    cols = ["ACCESSION_NUMBER", "NAMEOFISSUER", "TITLEOFCLASS", "CUSIP", "VALUE", "SSHPRNAMT", "SSHPRNAMTTYPE", "PUTCALL"]
    parts = []
    for ch in pd.read_csv(z.open(names["INFOTABLE.TSV"]), sep="\t", dtype=str, usecols=cols, chunksize=500_000,
                          quoting=3, on_bad_lines="skip"):
        ch = ch[ch.ACCESSION_NUMBER.isin(acc) & (ch.SSHPRNAMTTYPE == "SH") & ch.PUTCALL.isna()]
        if ch.empty:
            continue
        k = ch.NAMEOFISSUER.map(keys)
        ok = k.map(lambda x: x[0] in exact or (x[1] is not None and x[1] in prefix))
        parts.append(ch[ok.astype(bool).values])
    info = pd.concat(parts) if parts else pd.DataFrame(columns=cols)
    info = info.merge(sub[["ACCESSION_NUMBER", "CIK", "fd", "period"]], on="ACCESSION_NUMBER")
    info["value"] = pd.to_numeric(info.VALUE, errors="coerce")
    info["shares"] = pd.to_numeric(info.SSHPRNAMT, errors="coerce")
    info.loc[info.fd < "2023-01-03", "value"] *= 1000          # values were in thousands before 2023
    info = info[(info.value > 0) & (info.shares > 0)]
    info = info.rename(columns={"ACCESSION_NUMBER": "acc", "NAMEOFISSUER": "name", "TITLEOFCLASS": "title",
                                "CUSIP": "cusip", "CIK": "filer"})
    info[["period", "fd", "acc", "filer", "cusip", "name", "title", "value", "shares"]].to_csv(out, index=False)
    z.close()
    os.remove(zp)
    return tag, f"{len(sub)} timely filings, {len(info)} S&P-name rows"


def main():
    os.makedirs(OUT, exist_ok=True)
    sm = "--smallmid" in sys.argv                     # run 43
    exact, prefix = smallmid_names() if sm else sp500_names()
    stem = "rows_sm_" if sm else "rows_"
    print(f"{'small/mid' if sm else 'S&P 500'} name keys: {len(exact)} exact, {len(prefix)} prefix", flush=True)
    us = urls()
    if sm:
        us = [u for u in us if not re.search(r"/(2013|2014|2015|2016|2017|2018q1|2018q2)", u)]
    print(f"files: {len(us)}", flush=True)
    with cf.ThreadPoolExecutor(2) as ex:
        for tag, msg in ex.map(lambda u: process(u, exact, prefix, stem), us):
            print(tag, msg, flush=True)


if __name__ == "__main__":
    main()
