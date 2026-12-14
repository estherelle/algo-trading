"""Run 2: the pre-registered candidates in docs/preregistration-run2.md.

Usage (after backtest.py --download has filled ./data, and data/extra_close.csv exists):
  python candidates.py --check-sim     # compare simulated leveraged funds with the real ones
  python candidates.py > results_run2.txt
"""
import argparse, sys
from statistics import NormalDist
import numpy as np, pandas as pd
import backtest as b

SPLIT = pd.Timestamp("2018-01-01")
EXPENSE, SPREAD = 0.0095, 0.005  # leveraged fund expense ratio and financing spread over T-bills
N_TRIALS = 17                    # run 1 (10) + run 2 (7), see docs/run-log.md


# ---------- data ----------

def load_all():
    close, open_ = b.load()
    extra = pd.read_csv("data/extra_close.csv", index_col=0, parse_dates=True).sort_index()
    close = close.join(extra.drop(columns=[c for c in extra if c in close]), how="left")
    rf_annual = (close["^IRX"].ffill() / 100).shift(1)  # yesterday's 13-week T-bill yield
    syn = {}
    for under in ["SPY", "QQQ", "TLT"]:
        r = close[under].pct_change()
        for L in (2, 3):
            rl = L * r - (L - 1) * (rf_annual + SPREAD) / 252 - EXPENSE / 252
            syn[f"{under}x{L}"] = (1 + rl.where(close[under].notna())).cumprod()
    syn = pd.DataFrame(syn)
    close = close.drop(columns=["^IRX"]).join(syn)
    return close, open_.reindex(index=close.index, columns=close.columns), rf_annual


def check_sim(close):
    pairs = {"SSO": "SPYx2", "UPRO": "SPYx3", "QLD": "QQQx2", "TQQQ": "QQQx3", "TMF": "TLTx3"}
    print("Simulated vs real leveraged funds, over each real fund's history")
    for real, sim in pairs.items():
        s = close[[real, sim]].dropna()
        yrs = (s.index[-1] - s.index[0]).days / 365.25
        cagr = (s.iloc[-1] / s.iloc[0]) ** (1 / yrs) - 1
        corr = s.pct_change().corr().iloc[0, 1]
        print(f"  {real:5} from {s.index[0].date()}: real {cagr[real]:7.2%}/yr, simulated "
              f"{cagr[sim]:7.2%}/yr, gap {cagr[sim] - cagr[real]:+.2%}/yr, daily corr {corr:.4f}")


# ---------- signals (decided at day t's close) ----------

def zeros(close):
    return pd.DataFrame(0.0, index=close.index, columns=close.columns)


def w_lrs(close, under="SPY", fund="SPYx2", n=200):
    """Gayed-Bilello: hold the leveraged fund while the index is above its n-day average."""
    s = close[under]
    on = (s > s.rolling(n).mean()) & s.rolling(n).mean().notna()
    w = zeros(close)
    w[fund] = on.astype(float)
    w[b.CASH] = 1 - w[fund]
    return w.where(s.rolling(n).mean().notna(), 0.0)


def quarter_ends(idx):
    me = sorted(b.month_ends(idx))
    return {d for d in me if d.month in (3, 6, 9, 12)}


def w_hfea(close, eq_w=0.55):
    w = zeros(close)
    w["SPYx3"], w["TLTx3"] = eq_w, 1 - eq_w
    ok = close[["SPYx3", "TLTx3"]].notna().all(axis=1)
    return w.where(ok, 0.0)


def w_gem(close, lookback=252):
    me = b.month_ends(close.index)
    w = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
    for d in sorted(me):
        h = close.loc[:d, ["SPY", "EFA", b.CASH, "IEF"]].dropna()
        if len(h) <= lookback:
            continue
        r = h.iloc[-1] / h.iloc[-1 - lookback] - 1
        row = pd.Series(0.0, index=close.columns)
        if r["SPY"] > r[b.CASH]:
            row["SPY" if r["SPY"] >= r["EFA"] else "EFA"] = 1.0
        else:
            row["IEF"] = 1.0
        w.loc[d] = row
    return w.ffill().fillna(0.0)


def w_vaa_g4(close):
    off, dfn = ["SPY", "EFA", "EEM", "AGG"], ["LQD", "IEF", "SHY"]
    me = sorted(b.month_ends(close.index))
    m = close[off + dfn].loc[me]  # month-end closes
    w = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
    for i, d in enumerate(me):
        if i < 12 or m.iloc[i - 12][off + dfn].isna().any():
            continue
        p = m.iloc[i]
        score = (12 * (p / m.iloc[i - 1] - 1) + 4 * (p / m.iloc[i - 3] - 1)
                 + 2 * (p / m.iloc[i - 6] - 1) + (p / m.iloc[i - 12] - 1))
        row = pd.Series(0.0, index=close.columns)
        pick = score[off].idxmax() if (score[off] > 0).all() else score[dfn].idxmax()
        row[pick] = 1.0
        w.loc[d] = row
    return w.ffill().fillna(0.0)


def w_voltarget(close, win=21, cap=2.0):
    r = close["SPY"].pct_change()
    longrun = r.expanding(min_periods=252).std()  # only data up to each date
    recent = r.rolling(win).std()
    expo = (longrun / recent).clip(upper=cap)
    me = b.month_ends(close.index)
    w = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
    for d in me:
        if pd.notna(expo.loc[d]) and pd.notna(close.loc[d, "SPYx2"]):
            row = pd.Series(0.0, index=close.columns)
            row["SPYx2"] = expo.loc[d] / 2
            row[b.CASH] = 1 - row["SPYx2"]
            w.loc[d] = row
    return w.ffill().fillna(0.0)


# ---------- evaluation ----------

def dsr(excess, sr_trials, n_trials):
    """Deflated Sharpe ratio (Bailey and Lopez de Prado 2014) on daily excess returns.
    sr_trials: per-period Sharpe ratios of all trials, for the variance across trials."""
    x = excess.dropna()
    T, sr = len(x), x.mean() / x.std()
    g3, g4 = x.skew(), x.kurt() + 3
    nd, gamma = NormalDist(), 0.5772156649
    v = np.var(sr_trials, ddof=1)
    sr0 = np.sqrt(v) * ((1 - gamma) * nd.inv_cdf(1 - 1 / n_trials)
                        + gamma * nd.inv_cdf(1 - 1 / (n_trials * np.e)))
    z = (sr - sr0) * np.sqrt(T - 1) / np.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2)
    return nd.cdf(z)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-sim", action="store_true")
    a = ap.parse_args()
    close, open_, _ = load_all()
    if a.check_sim:
        check_sim(close)
        return
    keep = ["SPY", "QQQ", "EFA", "EEM", "AGG", "LQD", "IEF", "SHY", "TLT",
            "SPYx2", "SPYx3", "QQQx3", "TLTx3"]
    close, open_ = close[keep], open_[keep]
    cash = close[b.CASH].dropna()
    qe, me = quarter_ends(close.index), b.month_ends(close.index)
    main_set = {
        "SPY buy and hold": (b.w_buy_hold(close), None),
        "11 LRS 2x": (w_lrs(close, "SPY", "SPYx2"), None),
        "12 LRS 3x": (w_lrs(close, "SPY", "SPYx3"), None),
        "13 TQQQ 200-day": (w_lrs(close, "QQQ", "QQQx3"), None),
        "14 HFEA 55/45": (w_hfea(close), qe),
        "15 GEM dual momentum": (w_gem(close), None),
        "16 VAA-G4": (w_vaa_g4(close), None),
        "17 Vol-target 2x cap": (w_voltarget(close), me),
    }
    neighbors = {
        "11 LRS 2x": [("150d", w_lrs(close, "SPY", "SPYx2", 150), None),
                      ("250d", w_lrs(close, "SPY", "SPYx2", 250), None)],
        "12 LRS 3x": [("150d", w_lrs(close, "SPY", "SPYx3", 150), None),
                      ("250d", w_lrs(close, "SPY", "SPYx3", 250), None)],
        "13 TQQQ 200-day": [("150d", w_lrs(close, "QQQ", "QQQx3", 150), None),
                            ("250d", w_lrs(close, "QQQ", "QQQx3", 250), None)],
        "14 HFEA 55/45": [("50/50", w_hfea(close, 0.5), qe), ("60/40", w_hfea(close, 0.6), qe)],
        "15 GEM dual momentum": [("9m", w_gem(close, 189), None), ("15m", w_gem(close, 315), None)],
        "17 Vol-target 2x cap": [("10d", w_voltarget(close, 10), me),
                                 ("42d", w_voltarget(close, 42), me)],
    }
    eqs = {n: b.run(close, open_, w, "close", rebal=r) for n, (w, r) in main_set.items()}
    eqs2 = {n: b.run(close, open_, w, "close", 2.0, rebal=r) for n, (w, r) in main_set.items()}
    common = max(e.index[0] for e in eqs.values())
    end = min(e.index[-1] for e in eqs.values())
    pd.set_option("display.width", 250)

    def table(src, s, e):
        return pd.DataFrame({n: b.stats(b.rebase(q, s, e), cash) for n, q in src.items()}).T

    ins = table(eqs, common, SPLIT - pd.Timedelta(days=1))
    oos = table(eqs, SPLIT, end)
    oos2 = table(eqs2, SPLIT, end)
    last_is = SPLIT - pd.Timedelta(days=1)
    for name, (s_, e_), df in [("Full", (common, end), table(eqs, common, end)),
                               ("In-sample", (common, last_is), ins), ("Out-of-sample", (SPLIT, end), oos),
                               ("Out-of-sample at double costs", (SPLIT, end), oos2)]:
        print(f"\n== {name}: {s_.date()} to {e_.date()} ==")
        print(df.round(2).to_string())
    yearly = pd.DataFrame({n: b.rebase(q, common, end).resample("YE").last().pct_change()
                           for n, q in eqs.items()}).iloc[1:]
    print("\n== Calendar-year returns % ==")
    print((100 * yearly).round(1).to_string())
    print("\nTurnover (x start capital per year):",
          {n: round(float(e.attrs["turnover"]), 1) for n, e in eqs.items()})

    # Deflated Sharpe on daily returns in excess of SPY, out of sample, across all 17 trials.
    spy_r = b.rebase(eqs["SPY buy and hold"], SPLIT, end).pct_change()
    run1 = pd.read_csv("equity_curves.csv", index_col=0, parse_dates=True)
    all_ex = {}
    for n, q in list(eqs.items()) + [(c, run1[c]) for c in run1 if c != "SPY buy and hold"]:
        if n == "SPY buy and hold":
            continue
        all_ex[n] = (b.rebase(q, SPLIT, end).pct_change() - spy_r).dropna()
    srs = [x.mean() / x.std() for x in all_ex.values()]
    assert len(srs) == N_TRIALS - 1, len(srs)  # SPY itself is a trial with zero excess

    spy = "SPY buy and hold"
    rows = []
    for n in main_set:
        if n == spy:
            continue
        o, i = oos.loc[n], ins.loc[n]
        nb = [(lab, b.stats(b.rebase(b.run(close, open_, w, "close", rebal=r), SPLIT, end), cash)["Sharpe"])
              for lab, w, r in neighbors.get(n, [])]
        nb_ok = all(s >= 0.7 * o["Sharpe"] for _, s in nb) if nb else None
        d = dsr(all_ex[n], srs, N_TRIALS)
        tests = [
            ("OOS Sharpe >= 0.5 and >= SPY", o["Sharpe"] >= 0.5 and o["Sharpe"] >= oos.loc[spy, "Sharpe"]),
            ("OOS max DD smaller than SPY", o["MaxDD %"] > oos.loc[spy, "MaxDD %"]),
            ("OOS 2x-cost Sharpe >= 0.3", oos2.loc[n, "Sharpe"] >= 0.3),
            ("In-sample Sharpe > 0 and > SPY", i["Sharpe"] > 0 and i["Sharpe"] > ins.loc[spy, "Sharpe"]),
            (">= 60% positive years", (yearly[n] > 0).mean() >= 0.6),
            ("Deflated Sharpe >= 0.95", d >= 0.95),
            ("Neighbors keep 70% of Sharpe", nb_ok is not False),
        ]
        failed = [t for t, ok in tests if not ok]
        rows.append({"Strategy": n, "CAGR %": o["CAGR %"], "Vol %": o["Vol %"], "Sharpe": o["Sharpe"],
                     "MaxDD %": o["MaxDD %"], "End $": o["End $"], "2x Sharpe": oos2.loc[n, "Sharpe"],
                     "IS Sharpe": i["Sharpe"], "% yrs up": 100 * (yearly[n] > 0).mean(), "DSR": d,
                     "Neighbors": ", ".join(f"{lab} {s:.2f}" for lab, s in nb) or "n/a",
                     "Result": "PASS" if not failed else "fail: " + "; ".join(failed)})
    df = pd.DataFrame(rows).set_index("Strategy").round(3)
    print(f"\n== Pass/fail, out of sample {SPLIT.date()} to {end.date()} "
          f"(SPY: Sharpe {oos.loc[spy, 'Sharpe']:.2f}, max DD {oos.loc[spy, 'MaxDD %']:.1f}%, "
          f"CAGR {oos.loc[spy, 'CAGR %']:.1f}%) ==")
    print(df.drop(columns="Result").to_string())
    print()
    for n, r in df["Result"].items():
        print(f"{n:24} {r}")
    pd.DataFrame({n: b.rebase(q, common, end) for n, q in eqs.items()}).to_csv("equity_curves_run2.csv")


if __name__ == "__main__":
    main()
