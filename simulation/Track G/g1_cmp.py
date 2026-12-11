import json, glob, os, sys
import numpy as np
def flat(o, p=""):
    if isinstance(o, dict):
        for k, v in o.items(): yield from flat(v, p + "/" + k)
    elif isinstance(o, list) and o and not isinstance(o[0], (int, float, bool)) :
        for i, v in enumerate(o): yield from flat(v, f"{p}[{i}]")
    else: yield p, o
IGN = {"/elapsed_s"}
tot = bad = 0
rows = []
for f in sorted(glob.glob("g1out/new/*.json")):
    b = os.path.basename(f); g = os.path.join("g1out/old", b)
    if not os.path.exists(g): continue
    A = dict(flat(json.load(open(f)))); B = dict(flat(json.load(open(g))))
    diff = [k for k in set(A) | set(B) if k not in IGN and A.get(k) != B.get(k)]
    tot += 1; bad += bool(diff)
    rows.append((b, len(A), sorted(diff)[:8]))
for r in rows: print(r)
print(f"new-vs-old identical: {tot-bad}/{tot}")
