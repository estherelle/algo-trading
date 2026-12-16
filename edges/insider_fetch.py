"""Download SEC Insider Transactions Data Sets (2012 Q1 on) and extract open-market purchases.
  python edges/insider_fetch.py    # resumable; writes data/insider/purchases.csv
"""
import io, os, sys, time, zipfile, urllib.request
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "data", "insider")
CONTACT = open(os.path.join(HERE, "..", ".sec_contact")).read().strip()
UA = f"algo-trading-backtest research script {CONTACT}"
URL = "https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/{q}_form345.zip"


def quarter(q):
    out = f"{D}/{q}.csv"
    if os.path.exists(out):
        return pd.read_csv(out)
    req = urllib.request.Request(URL.format(q=q), headers={"User-Agent": UA})
    try:
        data = urllib.request.urlopen(req, timeout=300).read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    z = zipfile.ZipFile(io.BytesIO(data))
    rd = lambda n, cols: pd.read_csv(z.open(n), sep="\t", usecols=cols, dtype=str, quoting=3, on_bad_lines="skip")
    sub = rd("SUBMISSION.tsv", ["ACCESSION_NUMBER", "FILING_DATE", "DOCUMENT_TYPE", "ISSUERCIK", "ISSUERTRADINGSYMBOL"])
    own = rd("REPORTINGOWNER.tsv", ["ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNER_RELATIONSHIP"])
    tr = rd("NONDERIV_TRANS.tsv", ["ACCESSION_NUMBER", "TRANS_CODE", "TRANS_ACQUIRED_DISP_CD", "TRANS_SHARES",
                                   "TRANS_PRICEPERSHARE", "TRANS_DATE"])
    tr = tr[(tr.TRANS_CODE == "P") & (tr.TRANS_ACQUIRED_DISP_CD == "A")].copy()
    tr["value"] = pd.to_numeric(tr.TRANS_SHARES, errors="coerce") * pd.to_numeric(tr.TRANS_PRICEPERSHARE, errors="coerce")
    tr = tr.groupby("ACCESSION_NUMBER", as_index=False).agg(value=("value", "sum"), trans_date=("TRANS_DATE", "min"))
    df = tr.merge(sub[sub.DOCUMENT_TYPE == "4"], on="ACCESSION_NUMBER").merge(own, on="ACCESSION_NUMBER")
    df = df.rename(columns=str.lower)
    df.to_csv(out, index=False)
    return df


def main():
    os.makedirs(D, exist_ok=True)
    parts = []
    for y in range(2012, 2027):
        for k in range(1, 5):
            q = f"{y}q{k}"
            df = quarter(q)
            if df is None:
                print(q, "not published", file=sys.stderr)
                continue
            parts.append(df)
            print(q, len(df), file=sys.stderr, flush=True)
            time.sleep(0.5)
    pd.concat(parts).to_csv(f"{D}/purchases.csv", index=False)


if __name__ == "__main__":
    main()
