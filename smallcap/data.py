"""Sharadar (Nasdaq Data Link) download and loading for run 3.

The API key is never stored here. In a Claude cloud session it is injected by the network
proxy as the X-Api-Token header; elsewhere set NASDAQ_DATA_LINK_API_KEY.

  python -m smallcap.data download     # bulk-export TICKERS, SF1, SEP, DAILY into data/sharadar
"""
import io, json, os, sys, time, urllib.parse, urllib.request, zipfile
import pandas as pd

ROOT = os.path.join(os.path.dirname(__file__), "..", "data", "sharadar")
API = "https://data.nasdaq.com/api/v3/datatables/SHARADAR/{table}.json"
COLUMNS = {
    "TICKERS": "table,ticker,name,exchange,isdelisted,category,firstpricedate,lastpricedate",
    "SF1": ("ticker,dimension,calendardate,datekey,reportperiod,eps,netinc,assets,assetsc,"
            "liabilitiesc,equity,ncfo,debtnc,gp,revenue,sharesbas"),
    "SEP": "ticker,date,closeadj,closeunadj,volume",
    "DAILY": "ticker,date,marketcap",
}
FILTERS = {"TICKERS": {"table": "SEP"}, "SF1": {"dimension": "ARQ,ARY"}}
COMMON = {"Domestic Common Stock", "Domestic Common Stock Primary Class",
          "Domestic Common Stock Secondary Class"}
EXCHANGES = {"NYSE", "NASDAQ", "NYSEMKT"}


def _get(url):
    key = os.environ.get("NASDAQ_DATA_LINK_API_KEY", "injected-by-proxy")
    req = urllib.request.Request(url, headers={"X-Api-Token": key, "User-Agent": "algo-backtest"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def export(table):
    """Bulk export: ask for a zip link, wait until it is ready, download and unzip one CSV."""
    q = {"qopts.export": "true", "qopts.columns": COLUMNS[table], **FILTERS.get(table, {})}
    url = API.format(table=table) + "?" + urllib.parse.urlencode(q)
    for _ in range(60):
        info = json.loads(_get(url))["datatable_bulk_download"]["file"]
        if info["status"].lower() == "fresh" and info.get("link"):
            break
        time.sleep(10)
    else:
        sys.exit(f"{table}: export not ready after 10 minutes")
    raw = urllib.request.urlopen(info["link"], timeout=600).read()  # pre-signed link, no key
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        name = [n for n in z.namelist() if n.endswith(".csv")][0]
        out = os.path.join(ROOT, f"{table}.csv")
        with z.open(name) as src, open(out, "wb") as dst:
            dst.write(src.read())
    print(f"{table}: {os.path.getsize(out) / 1e6:.0f} MB", file=sys.stderr)


def download():
    os.makedirs(ROOT, exist_ok=True)
    for t in COLUMNS:
        export(t)


# ---------- loading ----------

def load(root=ROOT):
    """Return (tickers, sf1, prices) where prices is long-format daily rows for the
    tradable common-stock universe: ticker, date, closeadj, closeunadj, volume, marketcap."""
    tk = pd.read_csv(f"{root}/TICKERS.csv", parse_dates=["firstpricedate", "lastpricedate"])
    tk = tk[tk["category"].isin(COMMON) & tk["exchange"].isin(EXCHANGES)].drop_duplicates("ticker")
    keep = set(tk["ticker"])
    sf1 = pd.read_csv(f"{root}/SF1.csv", parse_dates=["calendardate", "datekey", "reportperiod"])
    sf1 = sf1[sf1["ticker"].isin(keep)]
    parts = []
    for ch in pd.read_csv(f"{root}/SEP.csv", parse_dates=["date"], chunksize=2_000_000,
                          dtype={"closeadj": "float32", "closeunadj": "float32", "volume": "float32"}):
        parts.append(ch[ch["ticker"].isin(keep)])
    px = pd.concat(parts, ignore_index=True)
    mc = []
    for ch in pd.read_csv(f"{root}/DAILY.csv", parse_dates=["date"], chunksize=2_000_000,
                          dtype={"marketcap": "float32"}):
        mc.append(ch[ch["ticker"].isin(keep)])
    mc = pd.concat(mc, ignore_index=True)
    mc["marketcap"] *= 1e6  # Sharadar DAILY reports market cap in millions
    px = px.merge(mc, on=["ticker", "date"], how="left")
    return tk, sf1, px


if __name__ == "__main__":
    if sys.argv[1:] == ["download"]:
        download()
    else:
        print(__doc__)
