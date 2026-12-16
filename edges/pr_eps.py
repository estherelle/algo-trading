"""Basic EPS read from earnings press releases (8-K item 2.02, exhibit 99.1) on release day.

  python edges/pr_eps.py --validate 300   # compare with the later XBRL value on past releases
"""
import json, os, re, sys, time, urllib.request
import numpy as np, pandas as pd
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "sec")
UA = "algo-trading-backtest research script"
NUM = re.compile(r"(\()?\s*[-—–]?\s*\$?\s*(\()?\s*(\d{1,3}(?:,\d{3})*\.\d+|\d+\.\d+)")
_last = [0.0]


def fetch(url, binary=False):
    wait = 0.12 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    for k in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                _last[0] = time.time()
                data = r.read()
            return data if binary else data.decode("utf-8", "replace")
        except Exception:
            if k == 3:
                raise
            time.sleep(2 * (k + 1))


def submissions(cik):
    p = f"{D}/subs/{cik}.json"
    if os.path.exists(p) and time.time() - os.path.getmtime(p) < 86400:
        return json.load(open(p))
    j = json.loads(fetch(f"https://data.sec.gov/submissions/CIK{cik:010d}.json"))
    rows = [j["filings"]["recent"]]
    for f in j["filings"].get("files", []):
        if f.get("filingTo", "9999") >= "2018-01-01":
            rows.append(json.loads(fetch(f"https://data.sec.gov/submissions/{f['name']}")))
    keys = ["form", "filingDate", "items", "accessionNumber", "primaryDocument"]
    out = {k: sum((list(r.get(k, [])) for r in rows), []) for k in keys}
    json.dump(out, open(p, "w"))
    return out


def releases(cik, date=None):
    s = submissions(cik)
    df = pd.DataFrame(s)
    df = df[(df.form == "8-K") & df["items"].fillna("").str.contains("2.02")]
    return df if date is None else df[df.filingDate == str(pd.Timestamp(date).date())]


def exhibit_html(cik, acc, primary):
    p = f"{D}/pr/{acc}.htm"
    if os.path.exists(p):
        return open(p, encoding="utf-8").read()
    base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}"
    items = json.loads(fetch(f"{base}/index.json"))["directory"]["item"]
    htm = [i for i in items if i["name"].lower().endswith((".htm", ".html"))]
    ex = [i for i in htm if re.search(r"(ex|exhibit|dex)[-_]?99[-_.]?0?1|99[-_.]?1\b|ex99", i["name"].lower())]
    if not ex:
        ex = sorted([i for i in htm if i["name"] != primary], key=lambda i: -int(i.get("size") or 0))
    name = ex[0]["name"] if ex else primary
    html = fetch(f"{base}/{name}")
    open(p, "w", encoding="utf-8").write(html)
    return html


def parse_basic_eps(html):
    """First number on the first table row labelled 'basic' in an earnings-per-share context
    (not a share count). Returns None when no such row is found."""
    soup = BeautifulSoup(html, "lxml")
    context = []
    for tr in soup.find_all("tr"):
        cells = [re.sub(r"\s+", " ", c.get_text(" ", strip=True).replace("\xa0", " ")).strip() for c in tr.find_all(["td", "th"])]
        cells = [c for c in cells if c]
        if not cells:
            continue
        label = cells[0].lower()
        rest = " ".join(cells[1:])
        ctx = " ".join(context[-4:])
        context.append(label)
        if "basic" not in label or any(w in label for w in ("weighted", "shares", "average", "dilut")):
            continue
        if not ("per share" in label or "per common share" in label or "eps" in label or
                "per share" in ctx or "per common share" in ctx or "eps" in ctx or "earnings" in label):
            continue
        m = NUM.search(rest)
        if not m:
            continue
        txt = m.group(3)
        if "," in txt or len(txt.split(".")[1]) != 2:
            continue   # a share count, not EPS
        v = float(txt)
        if m.group(1) or m.group(2) or re.match(r"\s*[-—–]\s*\$?\s*\d", rest[m.start():m.start() + 6] or ""):
            v = -v
        if abs(v) < 500:
            return v
    return None


def validate(n):
    sys.path.insert(0, HERE)
    import run12 as e12
    ev = e12.events()
    ev = ev[(ev.src == "8-K 2.02") & (ev.date >= "2019-01-01")]
    e = pd.read_csv(f"{D}/eps_quarterly.csv", parse_dates=["end"])
    ev = ev.merge(e[["cik", "end", "val"]], on=["cik", "end"], how="left")
    smp = ev.sample(n, random_state=7)
    rows = []
    for k, r in enumerate(smp.itertuples()):
        try:
            rel = releases(r.cik, r.date)
            if not len(rel):
                rows.append((r.cik, r.date, r.val, None, "no 8-K")); continue
            rr = rel.iloc[0]
            v = parse_basic_eps(exhibit_html(r.cik, rr.accessionNumber, rr.primaryDocument))
            rows.append((r.cik, r.date, r.val, v, "ok" if v is not None else "not parsed"))
        except Exception as ex:
            rows.append((r.cik, r.date, r.val, None, f"error {type(ex).__name__}"))
        if k % 50 == 0:
            print(k, file=sys.stderr, flush=True)
    out = pd.DataFrame(rows, columns=["cik", "date", "xbrl", "release", "status"])
    out.to_csv(f"{D}/pr_validation.csv", index=False)
    ok = out[out.status == "ok"]
    match = (ok.release - ok.xbrl).abs() <= 0.005
    print(f"sample {len(out)}; parsed {len(ok)} ({len(ok) / len(out):.0%}); status {out.status.value_counts().to_dict()}")
    print(f"parsed value equals the later XBRL basic EPS: {match.mean():.1%} ({match.sum()} of {len(ok)})")
    print(f"sign agrees: {(np.sign(ok.release) == np.sign(ok.xbrl)).mean():.1%}")
    print(ok[~match].head(15).to_string())


if __name__ == "__main__":
    if "--validate" in sys.argv:
        validate(int(sys.argv[sys.argv.index("--validate") + 1]))
