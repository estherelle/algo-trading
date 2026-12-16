"""Forward paper ledgers for the two best NEAR-MISSES. Both FAILED the owner's full rule; they are
tracked only to see how they behave going forward. Places no orders and never connects to a broker.

  #53 large-cap quality: 100% SPHQ (Invesco S&P 500 Quality ETF) as the tradable proxy for French's
      BIG HiOP portfolio; reviewed monthly (a single fund, so nothing to rebalance between holdings).
  #47 SPY volatility target 12%: weight in SPY = min(1, 12% / annualized 20-day realized volatility),
      decided at each close and traded at the next close; the rest in BIL (1-3 month T-bill ETF).
Costs: 0.07% per side on the traded fraction. Both and SPY start at $1,000 at the START close.
Run daily after the close (forward/pead_paper.py calls it, so the scheduled routine updates it):

  python forward/nearmiss_paper.py   # idempotent; rewrites nearmiss_nav.csv and NEARMISS_STATUS.md
"""
import os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "backtest"))
import backtest as b      # noqa: E402

START = pd.Timestamp("2026-12-16")
COST, TARGET = 0.0007, 0.12
NAV, STATUS = os.path.join(HERE, "nearmiss_nav.csv"), os.path.join(HERE, "NEARMISS_STATUS.md")


def main():
    px = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in ["SPY", "SPHQ", "BIL"]}).sort_index().ffill().dropna()
    r = px.pct_change()
    vol = r["SPY"].rolling(20).std() * np.sqrt(252)
    w_sig = (TARGET / vol).clip(upper=1.0)            # decided at close t
    days = px.index[px.index >= START]
    if not len(days):
        print("No trading day on or after START yet."); return
    rows, nav = [], {"quality": 1000 * (1 - COST), "voltarget": None, "spy": 1000 * (1 - COST)}
    k0 = px.index.get_loc(days[0])
    w = float(w_sig.iloc[k0 - 1])                      # decided the close before START, bought at START close
    nav["voltarget"] = 1000 * (1 - COST * w)
    rows.append((days[0], nav["quality"], nav["voltarget"], nav["spy"], w))
    for d in days[1:]:
        k = px.index.get_loc(d)
        nav["quality"] *= 1 + r.at[d, "SPHQ"]
        nav["spy"] *= 1 + r.at[d, "SPY"]
        nav["voltarget"] *= 1 + w * r.at[d, "SPY"] + (1 - w) * r.at[d, "BIL"]
        w_new = float(w_sig.iloc[k - 1])                # yesterday's signal, traded at today's close
        nav["voltarget"] *= 1 - COST * abs(w_new - w)
        w = w_new
        rows.append((d, nav["quality"], nav["voltarget"], nav["spy"], w))
    df = pd.DataFrame(rows, columns=["date", "quality_SPHQ", "voltarget_12pct", "SPY", "voltarget_weight"]).set_index("date")
    df.round(4).to_csv(NAV)
    status(df, px["BIL"].reindex(df.index).pct_change())


def status(df, cash):
    L = [f"# Near-miss paper ledgers (data through {df.index[-1].date()})", "",
         "**These are near-misses that FAILED the owner's full rule** (#53 missed only the 2023-on Sharpe;",
         "#47 missed the 2023-on Sharpe). Paper only, no orders. Started at the close of "
         f"{df.index[0].date()} with $1,000 each. Rules: forward/nearmiss_paper.py; backtests: "
         "backtest/RESULTS_run32.md (#53), backtest/RESULTS_run29.md (#47).", "",
         "| | Value | Return | Vol (ann.) | Sharpe (ann.) | Worst loss |", "|---|---|---|---|---|---|"]
    for col, name in (("SPY", "SPY buy and hold"), ("quality_SPHQ", "#53 quality (SPHQ)"), ("voltarget_12pct", "#47 SPY vol target 12%")):
        s = df[col]
        rr = s.pct_change().dropna()
        ex = rr - cash.reindex(rr.index).fillna(0)
        sh = f"{ex.mean() / ex.std() * np.sqrt(252):.2f}" if len(rr) >= 20 and ex.std() > 0 else "n/a (under 20 days)"
        vo = f"{rr.std() * np.sqrt(252):.1%}" if len(rr) >= 20 else "n/a"
        L.append(f"| {name} | ${s.iloc[-1]:,.2f} | {s.iloc[-1] / 1000 - 1:+.2%} | {vo} | {sh} | {(s / s.cummax() - 1).min():.2%} |")
    L += ["", f"Vol target's current SPY weight: {df['voltarget_weight'].iloc[-1]:.0%} (rest in BIL).", ""]
    open(STATUS, "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
