"""fp_status.py -- progress of fp_resweep2.py (read-only). python fp_status.py"""
import os, glob, time, json
HERE = os.path.dirname(os.path.abspath(__file__)); TAG = "20261022"
LOGS = os.path.join(HERE, "logs"); FULL = os.path.join(HERE, "full")
STORES = (["runs", "runs_A", "runs_B"]
          + [f"runs_{a}_h{h}" for a in "AB" for h in (6, 7, 9, 10, 11)]
          + [f"runs_{a}_h{h}_gfm" for a in "AB" for h in (6, 7, 8, 9, 10, 11)])
EXP = {s: (96 if s.endswith("_gfm") and "_A_" in s else 84 if s.endswith("_gfm")
           else 567 if s.startswith("runs_B") else 648) for s in STORES}
now = time.time()
def ago(t): return f"{(now - t) / 60:.0f} min ago"
print("now (UTC):", time.strftime("%H:%M", time.gmtime(now)))
for step in ["regression", "backup", "ladders"] + [f"sweep_{s}" for s in STORES] + ["count", "regression_after", "fp7"]:
    d = os.path.join(LOGS, f"fp_{TAG}_{step}.done")
    if os.path.isfile(d): print(f"DONE {step}  ({open(d).read().strip()})")
def reg(step):
    p = os.path.join(LOGS, f"fp_{TAG}_{step}.log")
    if not os.path.isfile(p): return
    txt = open(p, encoding="utf-8", errors="replace").read().replace("\0", "")
    run = txt[txt.rfind("[PASS] feeder_sync"):] if "[PASS] feeder_sync" in txt else txt
    lines = [l for l in run.splitlines() if l.startswith(("[PASS]", "[FAIL]"))]
    fails = [l[:150] for l in lines if l.startswith("[FAIL]")]
    tail = [l for l in run.splitlines() if l.strip()][-1:] 
    print(f"{step}: {len(lines)} checks in latest run, {len(fails)} FAIL; log updated {ago(os.path.getmtime(p))}")
    for f in fails: print("   ", f)
    if tail and "forrtl" in "".join(run.splitlines()[-8:]): print("    ABORTED (forrtl) at end of log")
reg("regression"); reg("regression_after")
if not os.path.isfile(os.path.join(LOGS, f"fp_{TAG}_backup.done")):
    print("sweep not started yet (stores still hold the old records)"); raise SystemExit
tot = totexp = 0; recent = 0; active = None; first = now
for s in STORES:
    fs = glob.glob(os.path.join(FULL, s, "*.json"))
    tot += len(fs); totexp += EXP[s]
    if fs: first = min(first, min(os.path.getmtime(f) for f in fs))
    r = [f for f in fs if now - os.path.getmtime(f) < 3600]; recent += len(r)
    if fs and len(fs) < EXP[s]: active = (s, len(fs), max(os.path.getmtime(f) for f in fs))
    print(f"  {s:18s} {len(fs):4d}/{EXP[s]}" + (f"  (+{len(r)} last hr)" if r else ""))
print(f"TOTAL {tot}/{totexp} records; {recent} written in the last hour")
if active: print(f"active store {active[0]}: {active[1]}/{EXP[active[0]]}, last record {ago(active[2])}")
if tot and tot < totexp and now - first > 300:
    rate = tot / ((now - first) / 3600)
    print(f"{rate:.0f} records/h since the sweep began -> ~{(totexp - tot) / rate:.1f} h of sweep left")
for step in ("ladders", "fp7"):
    p = os.path.join(LOGS, f"fp_{TAG}_{step}.log")
    if os.path.isfile(p) and not os.path.isfile(p[:-4] + ".done"):
        print(f"{step} log updated {ago(os.path.getmtime(p))}")
