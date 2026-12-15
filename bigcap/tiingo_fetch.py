"""Fetch Tiingo daily prices for the tickers in data/sp500/need_tiingo.csv.

Free plan limits: 50 requests an hour, 500 different tickers a month. Paced at 45 an hour and
resumable. The API key is injected by the session's network proxy (Authorization header);
elsewhere set TIINGO_API_KEY.
  python bigcap/tiingo_fetch.py
"""
import csv, io, json, os, sys, time, urllib.error, urllib.request
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "data", "sp500", "tiingo")
NEED = os.path.join(HERE, "..", "data", "sp500", "need_tiingo.csv")
PER_HOUR = 45


def fetch(t):
    key = os.environ.get("TIINGO_API_KEY", "proxy-injected")
    url = f"https://api.tiingo.com/tiingo/daily/{t}/prices?startDate=1998-01-01&format=csv&resampleFreq=daily"
    req = urllib.request.Request(url, headers={"Authorization": f"Token {key}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read().decode()


def rename_candidates():
    """Missing tickers that left the index within 3 days of exactly one ticker joining."""
    mem = pd.read_csv(os.path.join(HERE, "..", "data", "sp500", "sp500_ticker_start_end.csv"),
                      parse_dates=["start_date", "end_date"])
    out = {}
    for _, r in mem.dropna(subset=["end_date"]).iterrows():
        if not os.path.exists(f"{OUT}/{r.ticker}.missing"):
            continue
        y = mem[(mem.start_date - r.end_date).abs() <= pd.Timedelta(days=3)]
        if len(y) == 1:
            out[r.ticker] = y.ticker.iloc[0]
    return out


def fetch_meta():
    """Tiingo company names for rename candidates (run 4 amendment 1)."""
    todo = [t for t in rename_candidates() if not os.path.exists(f"{OUT}/{t}.meta.json")]
    print(f"{len(todo)} names to fetch", file=sys.stderr, flush=True)
    key = os.environ.get("TIINGO_API_KEY", "proxy-injected")
    for i, t in enumerate(todo):
        start = time.time()
        try:
            req = urllib.request.Request(f"https://api.tiingo.com/tiingo/daily/{t.replace('.', '-')}",
                                         headers={"Authorization": f"Token {key}"})
            with urllib.request.urlopen(req, timeout=60) as r:
                open(f"{OUT}/{t}.meta.json", "w").write(r.read().decode())
        except urllib.error.HTTPError as e:
            open(f"{OUT}/{t}.meta.json", "w").write(json.dumps({"error": e.code}))
        except Exception as e:
            print(f"{t}: {e}", file=sys.stderr, flush=True)
        print(f"meta {i + 1}/{len(todo)} {t}", file=sys.stderr, flush=True)
        time.sleep(max(0, 3600 / PER_HOUR - (time.time() - start)))


def main():
    os.makedirs(OUT, exist_ok=True)
    todo = [t for t in pd.read_csv(NEED)["ticker"] if not os.path.exists(f"{OUT}/{t}.csv")
            and not os.path.exists(f"{OUT}/{t}.missing")]
    print(f"{len(todo)} to fetch", file=sys.stderr, flush=True)
    i = 0
    while i < len(todo):
        t = todo[i]
        start = time.time()
        try:
            txt = fetch(t.replace(".", "-"))
            if txt.startswith("date"):
                open(f"{OUT}/{t}.csv", "w").write(txt)
            else:
                open(f"{OUT}/{t}.missing", "w").write(txt[:500])
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="ignore")[:500]
            if e.code == 404:
                open(f"{OUT}/{t}.missing", "w").write(body)
            elif e.code == 429 or "limit" in body.lower():
                print(f"rate limited at {t}: {body}", file=sys.stderr, flush=True)
                time.sleep(3600)
                continue  # retry the same ticker
            else:
                print(f"{t}: HTTP {e.code} {body}", file=sys.stderr, flush=True)
        except Exception as e:
            print(f"{t}: {e}", file=sys.stderr, flush=True)
        i += 1
        print(f"{i}/{len(todo)} {t}", file=sys.stderr, flush=True)
        time.sleep(max(0, 3600 / PER_HOUR - (time.time() - start)))


if __name__ == "__main__":
    main()
    fetch_meta()
