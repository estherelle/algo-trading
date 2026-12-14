"""Run 3 evaluation on Sharadar data (docs/preregistration-run3.md). Look at the output once.

  python -m smallcap.data download        # needs a Sharadar subscription (see README)
  python -m smallcap.run3 > backtest/results_run3.txt
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backtest"))
import backtest as b          # noqa: E402
from candidates import dsr    # noqa: E402
from smallcap import data, strategy as s  # noqa: E402

SPLIT = pd.Timestamp("2018-01-01")
N_TRIALS = 19
BT = os.path.join(os.path.dirname(__file__), "..", "backtest")


def sanity(tk, sf1, px):
    """Stop before any result if the data does not look like what the rules assume."""
    med_cap = px.groupby("ticker")["marketcap"].median().median()
    n_del = int((tk["isdelisted"] == "Y").sum())
    print(f"tickers {len(tk)}, delisted {n_del}, price rows {len(px):,}, "
          f"median market cap ${med_cap / 1e6:,.0f}M, SF1 rows {len(sf1):,}", file=sys.stderr)
    assert 5e7 < med_cap < 2e10, "market cap units look wrong (DAILY is expected in $ millions)"
    assert n_del > 1000, "too few delisted tickers: data may have survivorship bias"
    assert px["date"].min() <= pd.Timestamp("2000-06-30"), "history starts too late"


def benchmarks(idx):
    out = {}
    for t in ["SPY", "IWM", "SHY"]:
        out[t] = b._yahoo_chart(t)["Close"].reindex(idx).ffill()
    # Cash: T-bill rate (^IRX) until SHY starts trading (2002-07-30), then SHY, chained.
    irx = b._yahoo_chart("^IRX")["Close"].reindex(idx).ffill().bfill() / 100
    bill = (1 + irx.shift(1).fillna(irx.iloc[0]) / 252).cumprod()
    shy = out["SHY"]
    first = shy.first_valid_index()
    out["SHY"] = pd.concat([bill.loc[:first].iloc[:-1] / bill.loc[first] * shy.loc[first], shy.loc[first:]])
    return out


def main():
    tk, sf1, px = data.load()
    sanity(tk, sf1, px)
    ever_small = px.loc[px["marketcap"].between(s.MIN_CAP, s.MAX_CAP), "ticker"].unique()
    P = s.panel(px[px["ticker"].isin(ever_small)])
    idx = P["close"].index
    bm = benchmarks(idx)
    cash = bm["SHY"]

    pead = s.pead_entries(P, sf1)
    port = s.fscore_portfolios(P, sf1)
    runs = {
        "18 Small-cap PEAD": s.pead_orders(pead),
        "19 Small-cap F-score": s.fscore_orders(port),
    }
    neighbors = {
        "18 Small-cap PEAD": {"hold 40": s.pead_orders([(d, t, 40) for d, t, _ in pead]),
                              "hold 80": s.pead_orders([(d, t, 80) for d, t, _ in pead])},
        "19 Small-cap F-score": {"F 7+": s.fscore_orders(s.fscore_portfolios(P, sf1, min_f=7)),
                                 "F 9": s.fscore_orders(s.fscore_portfolios(P, sf1, min_f=9))},
    }
    eqs, eqs2, entered = {}, {}, {}
    for n, o in runs.items():
        eqs[n], entered[n] = s.simulate(P, cash, o)
        eqs2[n], _ = s.simulate(P, cash, o, cost=2 * s.COST, cash_cost=2 * s.CASH_COST)
    start = max(e[e != e.iloc[0]].index[0] for e in eqs.values())  # first day with a trade
    for k in ("SPY", "IWM"):
        eqs[k] = bm[k].loc[start:]
    end = idx[-1]

    def st(e, a, z):
        return b.stats(b.rebase(e.dropna(), a, z), cash)

    ins = {n: st(e, start, SPLIT - pd.Timedelta(days=1)) for n, e in eqs.items()}
    oos = {n: st(e, SPLIT, end) for n, e in eqs.items()}
    pd.set_option("display.width", 250)
    for name, t in [("In-sample", ins), ("Out-of-sample", oos)]:
        print(f"\n== {name} ==")
        print(pd.DataFrame(t).T.round(2).to_string())

    spy_r = b.rebase(eqs["SPY"], SPLIT, end).pct_change()
    prev = []
    for f in ("equity_curves.csv", "equity_curves_run2.csv"):
        e = pd.read_csv(os.path.join(BT, f), index_col=0, parse_dates=True)
        prev += [b.rebase(e[c], SPLIT, end).pct_change() - spy_r for c in e if c != "SPY buy and hold"]
    ex = {n: (b.rebase(eqs[n], SPLIT, end).pct_change() - spy_r).dropna() for n in runs}
    srs = [x.mean() / x.std() for x in prev + list(ex.values())]
    assert len(srs) == N_TRIALS - 1, len(srs)

    yearly = pd.DataFrame({n: b.rebase(eqs[n].dropna(), start, end).resample("YE").last().pct_change()
                           for n in eqs}).iloc[1:]
    print("\n== Calendar-year returns % ==")
    print((100 * yearly).round(1).to_string())
    for n in runs:
        o, i = oos[n], ins[n]
        o2 = st(eqs2[n], SPLIT, end)
        nb = {k: st(s.simulate(P, cash, v)[0], SPLIT, end)["Sharpe"] for k, v in neighbors[n].items()}
        oos_entries = sum(1 for d, *_ in runs[n] if d >= SPLIT) if n.startswith("18") else None
        d = dsr(ex[n], srs, N_TRIALS)
        tests = [
            ("OOS Sharpe >= 0.5 and >= SPY", o["Sharpe"] >= 0.5 and o["Sharpe"] >= oos["SPY"]["Sharpe"]),
            ("OOS max DD smaller than SPY", o["MaxDD %"] > oos["SPY"]["MaxDD %"]),
            ("OOS 2x-cost Sharpe >= 0.3", o2["Sharpe"] >= 0.3),
            ("In-sample Sharpe > 0 and > SPY", i["Sharpe"] > 0 and i["Sharpe"] > ins["SPY"]["Sharpe"]),
            (">= 60% positive years", (yearly[n] > 0).mean() >= 0.6),
            ("Deflated Sharpe >= 0.95", d >= 0.95),
            ("Neighbors keep 70% of Sharpe", all(v >= 0.7 * o["Sharpe"] for v in nb.values())),
            (">= 100 positions out of sample", oos_entries is None or oos_entries >= 100),
        ]
        failed = [t for t, ok in tests if not ok]
        print(f"\n{n}: OOS CAGR {o['CAGR %']:.1f}% (SPY {oos['SPY']['CAGR %']:.1f}%, IWM {oos['IWM']['CAGR %']:.1f}%), "
              f"Sharpe {o['Sharpe']:.2f}, max DD {o['MaxDD %']:.1f}%, 2x-cost Sharpe {o2['Sharpe']:.2f}, "
              f"DSR {d:.3f}, neighbors {nb}, positions {entered[n]} (OOS signals {oos_entries})")
        print("   ", "PASS" if not failed else "fail: " + "; ".join(failed))
    pd.DataFrame({n: b.rebase(eqs[n].dropna(), start, end) for n in eqs}).to_csv(
        os.path.join(BT, "equity_curves_run3.csv"))


if __name__ == "__main__":
    main()
