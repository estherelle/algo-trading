"""Ken French daily files: tables of 8-digit dated rows (YYYYMMDD) as decimal returns."""
import io, os
import pandas as pd

F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "french")


def table(fname, after=None):
    """The first table of daily rows in a French CSV (after the line `after` if given)."""
    lines = open(os.path.join(F, fname), encoding="latin-1").read().splitlines()
    start = 0 if after is None else next(k for k, l in enumerate(lines) if l.strip() == after) + 1
    h = next(k for k in range(start, len(lines)) if lines[k].startswith(","))
    j = h + 1
    while j < len(lines) and len(lines[j].split(",")[0].strip()) == 8 and lines[j].strip()[:8].isdigit():
        j += 1
    df = pd.read_csv(io.StringIO("\n".join(lines[h:j])), index_col=0)
    df.index = pd.to_datetime(df.index.astype(str).str.strip(), format="%Y%m%d")
    df.columns = [c.strip() for c in df.columns]
    df = df.astype(float)
    return df.mask(df <= -99) / 100
