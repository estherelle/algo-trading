"""Run 30 (trials #49-#50): FINRA short interest in S&P 500 stocks (docs/EDGES.md, run 30).
  python edges/finra_fetch.py
  python edges/run30.py > backtest/results_run30.txt
"""
import glob, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run12 import r4, b, stats, vol_matched, sharpe_diff_p, ROOT   # noqa: E402

COST = 0.0007
TRAIN, TEST, HIST = ("2020-01-01", "2022-12-31"), "2023-01-01", ("2018-03-01", "2019-12-31")
TAILS = {"": 0.10, " neighbor 20%": 0.20, " neighbor 5%": 0.05}


def norm(t):
    return str(t).upper().replace("/", ".").replace("-", ".").strip()


def load():
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "finra", "*.csv"))):
        d = pd.read_csv(f)
        d["sym"] = d.symbolCode.map(norm)
        out[pd.Timestamp(os.path.basename(f)[:-4])] = d.drop_duplicates("sym").set_index("sym")
    return out


def hold_returns(A, idx, forms, picks):
    r, prev = pd.Series(np.nan, idx), set()
    for i, f in enumerate(forms):
        names = picks.get(f, [])
        end = forms[i + 1] if i + 1 < len(forms) else idx[-1]
        if not names:
            continue
        seg = A.loc[f:end, names].ffill()
        if len(seg) < 2:
            continue
        rr = (seg / seg.iloc[0]).mean(axis=1).pct_change().iloc[1:]
        rr.iloc[0] -= COST * len(set(names) ^ prev) / len(names)
        r.loc[rr.index] = rr.values
        prev = set(names)
    return r


def main():
    si = load()
    dates = sorted(si)
    mem = pd.read_csv(f"{r4.D}/sp500_ticker_start_end.csv", parse_dates=["start_date", "end_date"])
    A, R, _ = r4.load_prices()
    etf = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SHY"]})
    idx = etf.index[etf.index >= "2018-01-01"]
    A, R = A.reindex(idx), R.reindex(idx)
    A = r4.apply_delisting(A, R, idx[-1])
    cash = (b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill() / 100 / 252).fillna(0)
    spy = etf["SPY"].reindex(idx).pct_change()
    forms, picks = [], {k: {} for k in ("49", "50")}
    picks = {f"{n}{tag}": {} for n in ("49", "50") for tag in TAILS}
    counts = []
    for j, s in enumerate(dates):
        k = idx.searchsorted(s + pd.offsets.BDay(8))
        if k >= len(idx):
            continue
        f = idx[k]
        forms.append(f)
        cur = si[s]
        members = [t for t in r4.members_at(mem, f) if t in A.columns and pd.notna(A.at[f, t]) and norm(t) in cur.index]
        # 50: lowest days to cover
        dtc = pd.Series({t: cur.at[norm(t), "daysToCoverQuantity"] for t in members}, dtype=float)
        dtc = dtc[(dtc > 0) & (dtc < 999)].sort_values()
        # 49: one-month drop in shares short
        chg = pd.Series(dtype=float)
        if j > 0:
            prev = si[dates[j - 1]]
            vals = {}
            for t in members:
                n = norm(t)
                if n in prev.index and pd.isna(cur.at[n, "stockSplitFlag"]) and pd.isna(prev.at[n, "stockSplitFlag"]):
                    p0, p1 = prev.at[n, "currentShortPositionQuantity"], cur.at[n, "currentShortPositionQuantity"]
                    if p0 and p0 > 0 and pd.notna(p1):
                        vals[t] = p1 / p0 - 1
            chg = pd.Series(vals, dtype=float).sort_values()
        counts.append((len(members), len(dtc), len(chg)))
        for tag, q in TAILS.items():
            if len(chg):
                picks[f"49{tag}"][f] = list(chg.index[:max(1, int(round(len(chg) * q)))])
            if len(dtc):
                picks[f"50{tag}"][f] = list(dtc.index[:max(1, int(round(len(dtc) * q)))])
    c = np.array(counts)
    print(f"{len(dates)} mid-month settlement dates {dates[0].date()} to {dates[-1].date()}; members matched per month: "
          f"median {int(np.median(c[:, 0]))}; with days-to-cover {int(np.median(c[:, 1]))}; with a one-month change {int(np.median(c[:, 2]))}")
    rets = {k: hold_returns(A, idx, forms, p) for k, p in picks.items()}
    names = {"49": "#49 short interest falling", "50": "#50 lightly shorted"}
    pd.set_option("display.width", 250)
    v = {}
    for wname, (a, z) in {"2018-2019 (not gated)": HIST, "train 2020-2022": TRAIN, "test 2023 on": (TEST, str(idx[-1].date()))}.items():
        rows = {"SPY buy and hold": stats(spy[a:z], cash)}
        for k, r in rets.items():
            lab = names[k[:2]] + k[2:]
            st = stats(r[a:z], cash)
            st["SPY same vol MaxDD %"] = stats(vol_matched(spy[a:z].dropna(), cash, st["Vol %"] / 100), cash)["MaxDD %"]
            st["Sharpe - SPY"] = st["Sharpe"] - rows["SPY buy and hold"]["Sharpe"]
            st["p (Sharpe > SPY)"] = sharpe_diff_p((r[a:z] - cash[a:z]).dropna(), (spy[a:z] - cash[a:z]).dropna())
            rows[lab] = st
            v.setdefault(k, {})[wname] = st
        print(f"\n== {wname} ==\n" + pd.DataFrame(rows).T.round(3).to_string())
    T = "test 2023 on"
    for n, trial in (("49", 49), ("50", 50)):
        m = v[n]
        checks = [("test Sharpe above SPY", m[T]["Sharpe - SPY"] > 0),
                  ("test MaxDD smaller than SPY at same vol", m[T]["MaxDD %"] > m[T]["SPY same vol MaxDD %"]),
                  ("train Sharpe not below SPY", m["train 2020-2022"]["Sharpe - SPY"] >= 0)]
        checks += [(f"{tag.strip()} same sign", np.sign(v[n + tag][T]["Sharpe - SPY"]) == np.sign(m[T]["Sharpe - SPY"]))
                   for tag in TAILS if tag]
        print(f"\n{names[n]}: {'PASS' if all(ok for _, ok in checks) else 'KILL'}; test p {m[T]['p (Sharpe > SPY)']:.4f} "
              f"(multiple-testing bar {0.05 / trial:.4f})")
        for k, ok in checks:
            print(f"    {'pass' if ok else 'FAIL'}  {k}")


if __name__ == "__main__":
    main()
