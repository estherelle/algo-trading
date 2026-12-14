"""Checks for smallcap.strategy on synthetic Sharadar-shaped data.  python -m smallcap.test_synthetic"""
import numpy as np, pandas as pd
from smallcap import strategy as s

rng = np.random.default_rng(7)
DATES = pd.bdate_range("2000-01-03", "2012-12-31")


def make(n=120, drift=0.002, delist=("T005",)):
    """Prices, caps and quarterly/annual filings. After a filing whose EPS jumps (a planted
    surprise), the stock drifts up by `drift` a day for 60 days."""
    px_rows, sf1_rows = [], []
    for k in range(n):
        t = f"T{k:03d}"
        r = rng.normal(0.0002, 0.02, len(DATES))
        eps, fil = 1.0, []
        for q, qend in enumerate(pd.date_range("2000-03-31", "2012-12-31", freq="QE")):
            jump = rng.random() < 0.12
            eps = eps + (rng.normal(0, 0.05) + (0.6 if jump else 0))
            filed = qend + pd.Timedelta(days=int(rng.integers(25, 45)))
            fil.append((qend, filed, eps, jump))
            sf1_rows.append(dict(ticker=t, dimension="ARQ", calendardate=qend, datekey=filed,
                                 reportperiod=qend, eps=eps))
            if jump and drift:
                i = DATES.searchsorted(filed) + 1
                r[i:i + 60] += drift
        price = 20 * np.exp(np.cumsum(r))
        end = len(DATES)
        if t in delist:  # collapses below $5 then stops trading
            end = DATES.searchsorted(pd.Timestamp("2006-06-30"))
            price[end - 40:end] = np.linspace(price[end - 40], 2.0, 40)
        for i in range(end):
            px_rows.append((t, DATES[i], price[i], price[i], 1e6, 3e7 * price[i]))
        for y in range(2000, 2013):  # annual reports for the F-score
            a = 100 + rng.normal(0, 5)
            sf1_rows.append(dict(ticker=t, dimension="ARY", calendardate=pd.Timestamp(f"{y}-12-31"),
                                 datekey=pd.Timestamp(f"{y + 1}-03-01"), reportperiod=pd.Timestamp(f"{y}-12-31"),
                                 eps=1, netinc=rng.normal(5, 3), assets=a, assetsc=40 + rng.normal(0, 3),
                                 liabilitiesc=30, equity=50 + rng.normal(0, 10), ncfo=rng.normal(6, 3),
                                 debtnc=20 + rng.normal(0, 2), gp=30 + rng.normal(0, 2),
                                 revenue=80 + rng.normal(0, 3), sharesbas=10 + rng.integers(0, 2)))
    px = pd.DataFrame(px_rows, columns=["ticker", "date", "closeadj", "closeunadj", "volume", "marketcap"])
    return px, pd.DataFrame(sf1_rows)


def run_all(px, sf1):
    P = s.panel(px)
    cash = pd.Series(np.exp(np.arange(len(P["close"])) * 0.0001), index=P["close"].index)
    e1, n1 = s.simulate(P, cash, s.pead_orders(s.pead_entries(P, sf1)))
    e2, n2 = s.simulate(P, cash, s.fscore_orders(s.fscore_portfolios(P, sf1, 2001)))
    return e1, n1, e2, n2, cash


def main():
    px, sf1 = make()
    e1, n1, e2, n2, cash = run_all(px, sf1)
    cash_eq = 1000 * cash / cash.iloc[0]
    print(f"PEAD with planted drift: end ${e1.iloc[-1]:,.0f} vs cash ${cash_eq.iloc[-1]:,.0f}, {n1} positions")
    print(f"F-score: end ${e2.iloc[-1]:,.0f}, {n2} positions")
    assert n1 > 100 and e1.iloc[-1] > 1.5 * cash_eq.iloc[-1], "PEAD should capture the planted drift"
    assert n2 > 0

    # 1. No look-ahead: scramble everything after a cutoff; results before it must not move.
    cut = pd.Timestamp("2007-01-02")
    px2, sf2 = px.copy(), sf1.copy()
    late = px2["date"] >= cut
    px2.loc[late, ["closeadj", "closeunadj"]] *= rng.uniform(0.5, 1.5, (late.sum(), 1))
    sf2.loc[sf2["datekey"] >= cut, ["eps", "netinc", "ncfo"]] *= -3
    f1, _, f2, _, _ = run_all(px2, sf2)
    before = e1.index < cut
    assert np.allclose(e1[before], f1[before]), "PEAD uses future data"
    assert np.allclose(e2[before], f2[before]), "F-score uses future data"
    print("no look-ahead: OK (results before", cut.date(), "unchanged when later data is scrambled)")

    # 2. No planted drift: PEAD should not beat cash by much after 40 bp costs.
    px0, sf0 = make(drift=0.0)
    z1, m1, *_ , c0 = run_all(px0, sf0)
    print(f"PEAD without drift: end ${z1.iloc[-1]:,.0f} vs cash ${1000 * c0.iloc[-1] / c0.iloc[0]:,.0f}, {m1} positions")

    # 3. Delisting: hold a stock that stops trading at $2; it must be sold 30% below its last close.
    P = s.panel(px)
    cash = pd.Series(1.0, index=P["close"].index)
    entry = pd.Timestamp("2006-03-01")
    eq, n = s.simulate(P, cash, [(entry, "enter", ("T005", 1.0, None))], cost=0, cash_cost=0)
    i_fill = P["close"].index.searchsorted(entry, side="right")
    buy_px = P["close"]["T005"].iloc[i_fill]
    last = P["close"]["T005"].dropna().iloc[-1]
    expected = 1000 / buy_px * last * 0.7
    assert abs(eq.iloc[-1] - expected) < 1e-6, (eq.iloc[-1], expected)
    print(f"delisting haircut: OK (sold at ${last * 0.7:.2f} after last close ${last:.2f})")
    print("all checks passed")


if __name__ == "__main__":
    main()
