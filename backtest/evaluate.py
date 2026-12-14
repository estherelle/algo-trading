"""Apply the handoff doc's pass/fail rules to a backtest run.

Reads equity_curves.csv (1x costs, written by backtest.py) and the "Out-of-sample at
double costs" table in results.txt. Run after:  python backtest.py > results.txt
"""
import io, re, sys
import pandas as pd
import backtest as b

SPLIT = pd.Timestamp("2018-01-01")


def double_cost_table(path="results.txt"):
    txt = open(path).read()
    block = txt.split("== Out-of-sample at double costs ==")[1].split("\n\n")[0].strip("\n")
    rows = {}
    for line in block.splitlines()[1:]:
        parts = line.rsplit(None, 5)
        rows[parts[0].strip()] = dict(zip(["CAGR %", "Vol %", "Sharpe", "MaxDD %", "End $"],
                                          map(float, parts[1:])))
    return pd.DataFrame(rows).T


def main():
    eq = pd.read_csv("equity_curves.csv", index_col=0, parse_dates=True)
    close, _ = b.load()
    cash = close[b.CASH].dropna()
    end = eq.index[-1]
    ins = {n: b.stats(b.rebase(eq[n], eq.index[0], SPLIT - pd.Timedelta(days=1)), cash) for n in eq}
    oos = {n: b.stats(b.rebase(eq[n], SPLIT, end), cash) for n in eq}
    x2 = double_cost_table()
    yearly = eq.resample("YE").last().pct_change().iloc[1:]
    spy = "SPY buy and hold"
    rows = []
    for n in eq:
        o, i = oos[n], ins[n]
        tests = [
            ("OOS Sharpe >= 0.5 and >= SPY", o["Sharpe"] >= 0.5 and o["Sharpe"] >= oos[spy]["Sharpe"]),
            ("OOS max DD smaller than SPY", o["MaxDD %"] > oos[spy]["MaxDD %"]),
            ("OOS 2x-cost Sharpe >= 0.3", x2.loc[n, "Sharpe"] >= 0.3),
            ("In-sample Sharpe > 0 and > SPY", i["Sharpe"] > 0 and i["Sharpe"] > ins[spy]["Sharpe"]),
            (">= 60% positive years", (yearly[n] > 0).mean() >= 0.6),
        ]
        failed = [t for t, ok in tests if not ok]
        rows.append({"Strategy": n, "CAGR %": o["CAGR %"], "Vol %": o["Vol %"],
                     "Sharpe": o["Sharpe"], "MaxDD %": o["MaxDD %"], "End $": o["End $"],
                     "2x Sharpe": x2.loc[n, "Sharpe"], "IS Sharpe": i["Sharpe"],
                     "% yrs up": 100 * (yearly[n] > 0).mean(),
                     "Result": "PASS" if not failed else f"fail: {failed[0]} ({len(failed)} failed)"})
    df = pd.DataFrame(rows).set_index("Strategy").round(2)
    pd.set_option("display.width", 250)
    print(f"== Pass/fail, out of sample {SPLIT.date()} to {end.date()} (1x costs) ==")
    print(df.to_string())
    passing = df[df["Result"] == "PASS"].drop(index=spy, errors="ignore")
    print("\nWinner:", passing["Sharpe"].idxmax() if len(passing) else "none passes")


if __name__ == "__main__":
    main()
