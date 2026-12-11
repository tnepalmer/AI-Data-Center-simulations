import json, glob, os, statistics as st
import numpy as np

def load(d):
    out={}
    for fp in glob.glob(os.path.join(d,"*.json")):
        try:
            r=json.load(open(fp)); m=r.get("metrics") or {}
            out[(r.get("combo_id"), r.get("scenario"))]=dict(
                sc=r.get("scenario",""), smr=r.get("smr"), combo=r.get("combo_id"),
                label=r.get("combo_label",""), score=r.get("weighted_score"),
                verdict=r.get("verdict"),
                fmax=m.get("andes_f_max_hz"), trips=m.get("andes_of_trips") or 0,
                marg=m.get("andes_of_margin_hz"), stage=m.get("andes_of_first_stage"),
                nadir=m.get("f_min_hz"), dev=m.get("max_f_dev_hz"),
                ufls1=m.get("ufls_stage1"))
        except Exception: pass
    return out
new=load("full/runs"); old=load("full/runs_PRE_A4_7_20260909")
common=sorted(set(new)&set(old))
print(f"567-RUN SWEEP — POST-A4.7 vs PRE.  matched pairs: {len(common)}\n")

print("=== 1. OVER-FREQUENCY ===")
for tag,D in (("PRE ",old),("POST",new)):
    tr=[k for k in common if D[k]["trips"]>0]
    fm=[D[k]["fmax"] for k in common if D[k]["fmax"]]
    print(f"  {tag}: OF trips>0 in {len(tr):3d}/567 runs | f_max campus-wide max {max(fm):.4f} Hz")
    if tr:
        by={}
        for k in tr: by[D[k]["smr"]]=by.get(D[k]["smr"],0)+1
        print(f"        by SMR: {by}   first stage: {sorted({D[k]['stage'] for k in tr})}")
print()
print("  S6 peak frequency by SMR:")
print(f"  {'SMR':<28}{'PRE min':>10}{'PRE max':>10}{'POST min':>11}{'POST max':>10}{'delta max':>11}")
smrs=sorted({old[k]['smr'] for k in common})
for s in smrs:
    ks=[k for k in common if k[1].startswith("S6") and old[k]["smr"]==s]
    if not ks: continue
    po=[old[k]["fmax"] for k in ks if old[k]["fmax"]]
    pn=[new[k]["fmax"] for k in ks if new[k]["fmax"]]
    print(f"  {str(s)[:28]:<28}{min(po):>10.4f}{max(po):>10.4f}{min(pn):>11.4f}{max(pn):>10.4f}"
          f"{max(pn)-max(po):>+11.4f}")

print("\n=== 2. VERDICTS ===")
for tag,D in (("PRE ",old),("POST",new)):
    c={}
    for k in common: c[D[k]["verdict"]]=c.get(D[k]["verdict"],0)+1
    print(f"  {tag}: {c}")
ch=[k for k in common if old[k]["verdict"]!=new[k]["verdict"]]
print(f"  verdict changed in {len(ch)} runs")
if ch:
    t={}
    for k in ch:
        key=f"{old[k]['verdict']}->{new[k]['verdict']}"; t[key]=t.get(key,0)+1
    print(f"    {t}")
    bysc={}
    for k in ch: bysc[k[1][:2]]=bysc.get(k[1][:2],0)+1
    print(f"    by scenario: {bysc}")

print("\n=== 3. SCORES ===")
d=[new[k]["score"]-old[k]["score"] for k in common]
print(f"  mean {st.mean(d):+.2f}  median {st.median(d):+.2f}  "
      f"min {min(d):+.1f}  max {max(d):+.1f}")
for sc in sorted({k[1][:2] for k in common}):
    ks=[k for k in common if k[1].startswith(sc)]
    dd=[new[k]["score"]-old[k]["score"] for k in ks]
    print(f"    {sc}: n={len(ks):3d}  mean {st.mean(dd):+7.2f}  "
          f"PRE {st.mean([old[k]['score'] for k in ks]):6.2f} -> "
          f"POST {st.mean([new[k]['score'] for k in ks]):6.2f}")

print("\n=== 4. DESIGN-AXIS MEAN-SCORE SPREAD  (the A4.5 question) ===")
def axis(D, keyfn, label):
    g={}
    for k in common:
        g.setdefault(keyfn(D[k]), []).append(D[k]["score"])
    means={a:st.mean(v) for a,v in g.items()}
    return max(means.values())-min(means.values()), means
def slow(r):
    L=r["label"]; return L.split("|")[-1].strip() if "|" in L else L
def fast(r):
    L=r["label"]; p=L.split("|"); return p[1].strip() if len(p)>1 else L
print(f"  {'axis':<18}{'PRE':>9}{'POST':>9}{'change':>10}")
for nm,fn in (("SMR selection",lambda r:r["smr"]),
              ("Slow ESS",slow),("Fast layer",fast)):
    a,_=axis(old,fn,nm); b,_=axis(new,fn,nm)
    print(f"  {nm:<18}{a:>9.2f}{b:>9.2f}{b-a:>+10.2f}")

print("\n=== 5. UFLS S1 (the project headline) ===")
for tag,D in (("PRE ",old),("POST",new)):
    s7=[k for k in common if k[1].startswith("S7")]
    n=sum(1 for k in s7 if D[k]["ufls1"])
    print(f"  {tag}: S7 runs tripping UFLS S1: {n}/{len(s7)}")
