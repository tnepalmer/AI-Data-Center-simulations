import json, glob, os, statistics as st
import numpy as np
def load(d):
    out={}
    for fp in glob.glob(os.path.join(d,"*.json")):
        try:
            r=json.load(open(fp)); m=r.get("metrics") or {}
            v=r.get("pf_v_min"); v=float(np.min(v)) if isinstance(v,list) and v else None
            out[(r.get("combo_id"), r.get("scenario"))]=dict(sc=r.get("scenario",""),
                m=m, cbt=m.get("cb_tripped"), ev=m.get("cb_events") or r.get("cb_events") or [],
                vmin=v, verdict=r.get("verdict"), score=r.get("weighted_score"))
        except Exception: pass
    return out
new=load("full/runs"); old=load("full/runs_PRE_A4_7_20260909")
c=sorted(set(new)&set(old))
for tag,D in (("PRE ",old),("POST",new)):
    tr=[x for x in c if D[x]["cbt"]]
    bysc={}; bycb={}
    for x in tr:
        bysc[x[1][:2]]=bysc.get(x[1][:2],0)+1
        for e in D[x]["ev"]:
            s=str(e.get("breaker") or e.get("stage") or "?")
            bycb[s]=bycb.get(s,0)+1
    print(f"{tag}: {len(tr)} runs with a CB trip")
    print(f"     by scenario: {dict(sorted(bysc.items()))}")
    print(f"     events: {dict(sorted(bycb.items(), key=lambda kv:-kv[1])[:8])}")
vo=[old[x]['vmin'] for x in c if old[x]['vmin'] is not None]
vn=[new[x]['vmin'] for x in c if new[x]['vmin'] is not None]
print(f"\npf_v_min (worst over the run): PRE mean {st.mean(vo):.4f}  POST mean {st.mean(vn):.4f}"
      f"   ({st.mean(vn)-st.mean(vo):+.4f})")
print(f"  PRE  below 0.90 pu in {sum(1 for v in vo if v<0.90)}/567 runs")
print(f"  POST below 0.90 pu in {sum(1 for v in vn if v<0.90)}/567 runs")
print("\nNEW CB trips (POST only), by scenario:")
newtr=[x for x in c if new[x]["cbt"] and not old[x]["cbt"]]
d={}
for x in newtr: d[x[1][:2]]=d.get(x[1][:2],0)+1
print(f"  {len(newtr)} runs: {dict(sorted(d.items()))}")
if newtr:
    x=newtr[0]
    print(f"\n  example {x}: v_min {new[x]['vmin']:.4f} (was {old[x]['vmin']:.4f})")
    print(f"    events: {new[x]['ev'][:3]}")
