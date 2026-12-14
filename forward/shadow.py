"""Forward (paper) test. Places no orders. Rules: docs/forward-test.md.

  python forward/shadow.py     # idempotent; updates signals.csv, paper_nav.csv, STATUS.md
"""
import json, os, sys
import pandas as pd
import pandas_market_calendars as mcal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "backtest"))
import backtest as b      # noqa: E402
import candidates as c    # noqa: E402

START = pd.Timestamp("2026-12-14")
SYMBOLS = ["SPY", "EFA", "IEF", "GLD", "DBC", "VNQ", "SHY", "SSO"]
SIGNALS, NAV, STATUS = (os.path.join(HERE, f) for f in ("signals.csv", "paper_nav.csv", "STATUS.md"))


def prices():
    close = pd.DataFrame({t: b._yahoo_chart(t)["Close"] for t in SYMBOLS}).sort_index()
    close["SPYx2"] = close.pop("SSO")  # the real 2x fund stands in for the simulated one
    return close


def true_month_ends(idx):
    """Last NYSE trading day of each month, only for months that have ended in the data."""
    sched = mcal.get_calendar("NYSE").schedule(idx[0], idx[-1] + pd.Timedelta(days=40)).index
    me = pd.Series(sched, index=sched).groupby([sched.year, sched.month]).max()
    return [d for d in me if d <= idx[-1] and d in idx]


def same(a, b_, tol=1e-4):
    """Signals match if every weight agrees within 0.01% (data vendors re-round prices)."""
    return all(abs(a.get(k, 0) - b_.get(k, 0)) <= tol for k in set(a) | set(b_))


def strategies(close):
    me = set(b.month_ends(close.index))
    return {
        "Vol-target SPY 2x cap": (c.w_voltarget(close), "month"),
        "Trend 10m SMA": (b.w_trend(close, "sma"), None),
        "SPY buy and hold": (b.w_buy_hold(close), None),
    }, me


def main():
    close = prices()
    last = close.index[-1]
    strat, _ = strategies(close)
    ends = [d for d in true_month_ends(close.index) if d >= START]
    log = pd.read_csv(SIGNALS, parse_dates=["date"]) if os.path.exists(SIGNALS) else \
        pd.DataFrame(columns=["date", "strategy", "weights"])
    warnings, new = [], []
    for name, (w, _) in strat.items():
        for d in ends:
            wt = {k: round(float(v), 6) for k, v in w.loc[d].items() if abs(v) > 1e-9}
            hit = log[(log["date"] == d) & (log["strategy"] == name)]
            if hit.empty:
                new.append({"date": d, "strategy": name, "weights": json.dumps(wt, sort_keys=True)})
            elif not same(json.loads(hit["weights"].iloc[0]), wt):
                warnings.append(f"{name} {d.date()}: recomputed signal differs from the log "
                                f"(logged {hit['weights'].iloc[0]}, now {json.dumps(wt, sort_keys=True)})")
    if new:
        log = pd.concat([log, pd.DataFrame(new)], ignore_index=True)
        log["date"] = pd.to_datetime(log["date"])
        out = log.sort_values(["date", "strategy"]).copy()
        out["date"] = out["date"].dt.strftime("%Y-%m-%d")
        out.to_csv(SIGNALS, index=False)

    # Paper NAV from logged signals only.
    nav = {}
    for name, (_, sched) in strat.items():
        rows = log[log["strategy"] == name]
        if rows.empty:
            continue
        tgt = pd.DataFrame(0.0, index=close.index, columns=close.columns)
        tgt[:] = float("nan")
        for r in rows.itertuples():
            for k, v in json.loads(r.weights).items():
                tgt.loc[r.date, k] = v
            tgt.loc[r.date] = tgt.loc[r.date].fillna(0.0)
        tgt = tgt.ffill().fillna(0.0)
        rebal = set(rows["date"]) if sched == "month" else None
        try:
            nav[name] = b.run(close, close, tgt, "close", rebal=rebal)
        except IndexError:  # first fill day not reached yet
            pass
    if nav:
        pd.DataFrame(nav).round(2).to_csv(NAV)

    # Status file.
    cal = mcal.get_calendar("NYSE").schedule(last, last + pd.Timedelta(days=10)).index
    is_me = len(cal) > 1 and cal[1].month != last.month
    lines = [f"# Forward test status, data through {last.date()}", "",
             "Paper only. No orders are placed. Rules: docs/forward-test.md.", ""]
    if not ends:
        lines += [f"No month-end signal logged yet; the first is the last trading day of "
                  f"{START.strftime('%B %Y')}.", ""]
    lines += ["## Paper value of $1,000", ""]
    if nav:
        lines += ["| Strategy | Start | Value |", "|---|---|---:|"]
        lines += [f"| {n} | {s.index[0].date()} | ${s.iloc[-1]:,.2f} |" for n, s in nav.items()]
    else:
        lines += ["Starts the trading day after the first month-end signal."]
    lines += ["", f"## Targets as of {last.date()} " +
              ("(today is a month-end: this is the signal)" if is_me else "(preview; the signal is set at month-end)"), ""]
    for name, (w, _) in strat.items():
        row = w.loc[last]
        row = row[row.abs() > 1e-9].rename({"SPYx2": "SSO"})
        lines.append(f"- **{name}**: " + ", ".join(f"{k} {v:.0%} (${1000 * v:,.0f} of $1,000)"
                                                    for k, v in row.sort_values(ascending=False).items()))
    if warnings:
        lines += ["", "## Warnings", ""] + [f"- {x}" for x in warnings]
    open(STATUS, "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
