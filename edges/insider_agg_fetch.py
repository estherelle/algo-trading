"""Run 55 data: per-issuer counts of Form 4 filings with open-market purchases (P) and sales (S),
by filing date (docs/EDGES.md, run 55).
  python edges/insider_agg_fetch.py      # data/insider/agg_<quarter>.csv
"""
import io, os, sys, time, zipfile, urllib.request
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from insider_fetch import D, UA, URL   # noqa: E402


def quarter(q):
    out = f"{D}/agg_{q}.csv"
    if os.path.exists(out):
        return "cached"
    req = urllib.request.Request(URL.format(q=q), headers={"User-Agent": UA})
    try:
        data = urllib.request.urlopen(req, timeout=300).read()
    except urllib.error.HTTPError as e:
        return "not published" if e.code == 404 else f"error {e.code}"
    z = zipfile.ZipFile(io.BytesIO(data))
    rd = lambda n, cols: pd.read_csv(z.open(n), sep="\t", usecols=cols, dtype=str, quoting=3, on_bad_lines="skip")
    sub = rd("SUBMISSION.tsv", ["ACCESSION_NUMBER", "FILING_DATE", "DOCUMENT_TYPE", "ISSUERCIK"])
    tr = rd("NONDERIV_TRANS.tsv", ["ACCESSION_NUMBER", "TRANS_CODE", "TRANS_ACQUIRED_DISP_CD"])
    tr = tr[((tr.TRANS_CODE == "P") & (tr.TRANS_ACQUIRED_DISP_CD == "A")) | ((tr.TRANS_CODE == "S") & (tr.TRANS_ACQUIRED_DISP_CD == "D"))]
    f = tr.groupby("ACCESSION_NUMBER").TRANS_CODE.agg(lambda s: "".join(sorted(set(s)))).rename("codes").reset_index()
    df = f.merge(sub[sub.DOCUMENT_TYPE == "4"], on="ACCESSION_NUMBER")
    df["buy"] = df.codes.str.contains("P").astype(int)
    df["sell"] = df.codes.str.contains("S").astype(int)
    df = df.groupby(["FILING_DATE", "ISSUERCIK"], as_index=False)[["buy", "sell"]].sum()
    df.rename(columns={"FILING_DATE": "filed", "ISSUERCIK": "cik"}).to_csv(out, index=False)
    return len(df)


def main():
    for y in range(2012, 2027):
        for k in range(1, 5):
            q = f"{y}q{k}"
            print(q, quarter(q), flush=True)
            time.sleep(0.5)


if __name__ == "__main__":
    main()
