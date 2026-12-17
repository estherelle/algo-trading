#!/usr/bin/env bash
# Daily forward paper-trading update: signals, then fills and marks for every ledger.
# Paper only: nothing here connects to a broker or places an order. Safe to run once per weekday
# after the close (re-running the same day changes nothing). Rules: forward/PAPER_RULES.md.
cd "$(dirname "$0")/.." || exit 1
status=0
run() { echo "== $*"; "$@" || { echo "FAILED: $*"; status=1; }; }
run python3 forward/pead_paper.py                      # run 13 signals (XBRL EPS)
run python3 forward/pead35_paper.py --variant wf       # #35 walk-forward release-day signals
run python3 forward/pead35_paper.py --variant run12    # run 12 release-day signals (also feeds #86-#88)
run python3 forward/paper_engine.py                    # fills, dividends, marks, new orders, status
exit $status
