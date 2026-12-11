import json, glob, os, statistics as st
def load(d):
    out={}
    for fp in glob.glob(os.path.join(d,"*.json")):
        try:
            r=json.load(open(fp))
            out[(r.get("combo_id"), r.get("scenario"))]=dict(
                sc=r.get("scenario",""), smr=r.get("smr"), label=r.get("combo_label",""),
                score=r.get("weighted_score"))
        except Exception: pass
    return out
new=load("full/runs"); old=load("full/runs_PRE_A4_7_20260909")
c=sorted(set(new)&set(old))
def fast(r):
    p=r["label"].split("|"); return p[1].strip() if len(p)>1 else r["label"]
def slow(r):
    p=r["label"].split("|"); return p[-1].strip()
def spread(D, keys, fn):
    g={}
    for k in keys: g.setdefault(fn(D[k]), []).append(D[k]["score"])
    m={a:st.mean(v) for a,v in g.items()}
    return max(m.values())-min(m.values()), m
def block(keys, tag):
    print(f"\n{tag}  (n={len(keys)})")
    print(f"  {'axis':<18}{'PRE':>9}{'POST':>9}{'change':>10}{'factor':>9}")
    res={}
    for nm,fn in (("SMR selection",lambda r:r["smr"]),("Slow ESS",slow),("Fast layer",fast)):
        a,_=spread(old,keys,fn); b,_=spread(new,keys,fn); res[nm]=(a,b)
        print(f"  {nm:<18}{a:>9.2f}{b:>9.2f}{b-a:>+10.2f}{(b/a if a else float('nan')):>9.2f}x")
    print(f"  SMR : fast layer   {res['SMR selection'][0]/res['Fast layer'][0]:>6.0f}:1"
          f"   ->   {res['SMR selection'][1]/res['Fast layer'][1]:>4.0f}:1")
    print(f"  SMR : slow ESS     {res['SMR selection'][0]/res['Slow ESS'][0]:>6.0f}:1"
          f"   ->   {res['SMR selection'][1]/res['Slow ESS'][1]:>4.0f}:1")
block(c, "ALL 567 RUNS")
block([k for k in c if k[1][:2] in ("S2","S7")], "S2 + S7 only (the pre-A4 'dynamic' subset)")
block([k for k in c if not k[1].startswith("S4")], "EXCLUDING S4 (the b9 / L_BOP artifact)")
print("\nSlow-ESS mean score by option, POST (all 567):")
_,m = spread(new, c, slow)
for a,v in sorted(m.items(), key=lambda kv:-kv[1]): print(f"   {v:6.2f}  {a[:62]}")
print("\nFast-layer mean score by option, POST:")
_,m = spread(new, c, fast)
for a,v in sorted(m.items(), key=lambda kv:-kv[1]): print(f"   {v:6.2f}  {a[:62]}")
