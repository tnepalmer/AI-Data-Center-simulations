#!/usr/bin/env python3
"""
recover_regression_results.py — rebuild `regression_results.txt` from the
already-generated validation dashboard.

Why this exists: make_validation_dashboard.py reads `regression_results.txt`
(the console output of run_v13_regression.py, which nobody tee'd to disk), so
the validation dashboard could not be re-rendered without re-running the whole
regression suite under ANDES.  The five PASS/FAIL rows are, however, embedded in
validation_dashboard_v13.html — this pulls them back out so the dashboard is
re-renderable from CSVs alone.

Going forward, capture it properly instead:
    python run_v13_regression.py | tee regression_results.txt
"""
import re, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "validation_dashboard_v13.html")
OUT = os.path.join(HERE, "regression_results.txt")

html = open(SRC, encoding="utf-8").read()
rows = re.findall(
    r"<tr class='\w+'><td>(PASS|FAIL)</td><td>(\w+)</td><td>(.*?)</td></tr>", html)
if not rows:
    sys.exit("no regression rows found in " + SRC)

lines = [f"[{st}] {chk}: {det}" for st, chk, det in rows]
with open(OUT, "w", encoding="utf-8") as fh:
    fh.write("# recovered from validation_dashboard_v13.html "
             "(original console capture was never saved)\n")
    fh.write("\n".join(lines) + "\n")
print(f"recovered {len(lines)} regression rows -> regression_results.txt")
for l in lines:
    print("   ", l)
