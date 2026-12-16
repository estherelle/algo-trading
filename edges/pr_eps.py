"""Basic EPS read from earnings press releases (8-K item 2.02, exhibit 99.1) on release day.

  python edges/pr_eps.py --validate 300   # compare with the later XBRL value on past releases
"""
import json, os, re, sys, threading, time, urllib.request
import numpy as np, pandas as pd
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "sec")
for _d in ("subs", "pr"):
    os.makedirs(os.path.join(D, _d), exist_ok=True)
_CONTACT = os.path.join(HERE, "..", ".sec_contact")   # untracked; SEC asks automated clients for a contact
UA = "algo-trading-backtest research script" + (f" {open(_CONTACT).read().strip()}" if os.path.exists(_CONTACT) else "")
NUM = re.compile(r"(\()?\s*[-—–]?\s*\$?\s*(\()?\s*(\d{1,3}(?:,\d{3})*\.\d+|\d+\.\d+)")
_last, _lock = [0.0], threading.Lock()
SPACING = 0.12   # seconds between request starts in this process


def fetch(url, binary=False):
    """SEC allows 10 requests a second; requests start at most every 0.12 s across threads."""
    with _lock:
        wait = SPACING - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    for k in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            return data if binary else data.decode("utf-8", "replace")
        except Exception:
            if k == 3:
                raise
            time.sleep(2 * (k + 1))


def submissions(cik, recent_only=False):
    p = f"{D}/subs/{cik}{'_recent' if recent_only else ''}.json"
    if os.path.exists(p) and time.time() - os.path.getmtime(p) < 86400:
        return json.load(open(p))
    j = json.loads(fetch(f"https://data.sec.gov/submissions/CIK{cik:010d}.json"))
    rows = [j["filings"]["recent"]]
    for f in ([] if recent_only else j["filings"].get("files", [])):
        if f.get("filingTo", "9999") >= "2018-01-01":
            rows.append(json.loads(fetch(f"https://data.sec.gov/submissions/{f['name']}")))
    keys = ["form", "filingDate", "items", "accessionNumber", "primaryDocument"]
    out = {k: sum((list(r.get(k, [])) for r in rows), []) for k in keys}
    json.dump(out, open(p, "w"))
    return out


def releases(cik, date=None, recent_only=False):
    s = submissions(cik, recent_only)
    df = pd.DataFrame(s)
    df = df[(df.form == "8-K") & df["items"].fillna("").str.contains("2.02")]
    return df if date is None else df[df.filingDate == str(pd.Timestamp(date).date())]


def _files(cik, acc, primary):
    base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}"
    p = f"{D}/pr/{acc}.index.json"
    if os.path.exists(p):
        items = json.load(open(p))
    else:
        items = json.loads(fetch(f"{base}/index.json"))["directory"]["item"]
        json.dump(items, open(p, "w"))
    htm = [i for i in items if i["name"].lower().endswith((".htm", ".html"))]
    ex1 = [i for i in htm if re.search(r"(ex|exhibit|dex)[-_]?99[-_.]?0?1|99[-_.]?1\b|ex991", i["name"].lower())]
    rest = sorted([i for i in htm if i not in ex1 and i["name"] != primary], key=lambda i: -int(i.get("size") or 0))
    return base, [i["name"] for i in ex1 + rest] + [primary]


def _html(cik, acc, base, name, k):
    p = f"{D}/pr/{acc}.htm" if k == 0 else f"{D}/pr/{acc}.{k}.htm"
    if not os.path.exists(p):
        open(p, "w", encoding="utf-8").write(fetch(f"{base}/{name}"))
    return open(p, encoding="utf-8").read()


def exhibit_html(cik, acc, primary):
    base, names = _files(cik, acc, primary)
    return _html(cik, acc, base, names[0], 0)


def release_eps(cik, acc, primary, max_docs=3, diluted_fallback=False):
    """(value, kind) from the release: basic EPS, looked for in exhibit 99.1 first, then the
    filing's other documents. (None, None) if not found. The diluted fallback failed validation
    (docs/EDGES.md, run 22) and is off by default."""
    base, names = _files(cik, acc, primary)
    found_diluted = None
    for k, name in enumerate(names[:max_docs]):
        h = _html(cik, acc, base, name, k)
        v = parse_basic_eps(h)
        if v is not None:
            return v, "basic"
        if diluted_fallback and found_diluted is None:
            found_diluted = parse_eps(h, "diluted")
    return (found_diluted, "diluted") if found_diluted is not None else (None, None)


def parse_basic_eps(html):
    return parse_eps(html, "basic")


def parse_eps(html, kind):
    """First number on the first table row labelled `kind` ('basic' or 'diluted') in an
    earnings-per-share context (not a share count, not an adjusted figure). None if not found."""
    other = "dilut" if kind == "basic" else "basic"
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
        if kind not in label or any(w in label for w in ("weighted", "shares", "average", other, "adjust", "non-gaap", "excluding", "pro forma")):
            continue
        if any(w in ctx for w in ("adjusted", "non-gaap")) and kind == "diluted":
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


def validate(n, seed=7):
    sys.path.insert(0, HERE)
    import run12 as e12
    ev = e12.events()
    ev = ev[(ev.src == "8-K 2.02") & (ev.date >= "2019-01-01")]
    e = pd.read_csv(f"{D}/eps_quarterly.csv", parse_dates=["end"])
    ev = ev.merge(e[["cik", "end", "val"]], on=["cik", "end"], how="left")
    smp = ev.sample(n, random_state=seed)
    rows = []
    for k, r in enumerate(smp.itertuples()):
        try:
            rel = releases(r.cik, r.date)
            if not len(rel):
                rows.append((r.cik, r.date, r.val, None, "no 8-K")); continue
            rr = rel.iloc[0]
            v, kind = release_eps(r.cik, rr.accessionNumber, rr.primaryDocument)
            rows.append((r.cik, r.date, r.val, v, kind if v is not None else "not parsed"))
        except Exception as ex:
            rows.append((r.cik, r.date, r.val, None, f"error {type(ex).__name__}"))
        if k % 50 == 0:
            print(k, file=sys.stderr, flush=True)
    out = pd.DataFrame(rows, columns=["cik", "date", "xbrl", "release", "status"])
    out.to_csv(f"{D}/pr_validation_seed{seed}.csv", index=False)
    print(f"sample {len(out)}; status {out.status.value_counts().to_dict()}")
    for kind in ("basic", "diluted"):
        ok = out[out.status == kind]
        if not len(ok):
            continue
        exact = (ok.release - ok.xbrl).abs() <= 0.005
        near = (ok.release - ok.xbrl).abs() <= 0.02
        print(f"{kind}: {len(ok)} read; equal to XBRL basic {exact.mean():.1%}; within 2 cents {near.mean():.1%}; "
              f"sign agrees {(np.sign(ok.release) == np.sign(ok.xbrl)).mean():.1%}")
    ok = out[out.status.isin(["basic", "diluted"])]
    print(f"all read: {len(ok)} of {len(out)} ({len(ok) / len(out):.0%}); within 2 cents {((ok.release - ok.xbrl).abs() <= 0.02).mean():.1%}")
    print(ok[(ok.release - ok.xbrl).abs() > 0.02].head(12).to_string())


if __name__ == "__main__":
    if "--validate" in sys.argv:
        seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 7
        validate(int(sys.argv[sys.argv.index("--validate") + 1]), seed)
