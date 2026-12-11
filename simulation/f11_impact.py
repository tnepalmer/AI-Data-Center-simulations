import os, sys, json, glob
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import smr_bess_sim_v13 as sim
runs=[json.load(open(f,encoding='utf-8')) for f in sorted(glob.glob(os.path.join(HERE,'full/runs/*.json')))]
tab=json.load(open(os.path.join(HERE,'Track F/f11_s7b_by_region.json')))
combos={}
for r in runs: combos.setdefault(r['combo_label'],{})[r['scenario']]=r['weighted_score']
out={}
for region,rows in tab.items():
    means={}
    for lab,d in combos.items():
        d=dict(d)
        for k in d:
            if k.startswith('S7b'): d[k]=rows[lab]['ws']
        means[lab]=sim.weighted_avg_score(list(d),list(d.values()))
    best={}
    for lab,m in means.items():
        smr=lab.split(' | ')[0]
        if smr not in best or m>best[smr][0]: best[smr]=(m,lab)
    rmean={}
    for lab,m in means.items(): rmean.setdefault(lab.split(' | ')[0],[]).append(m)
    nus=best['NuScale 4x77 MWe'][0]; nat=best['Natrium 345+155 MWe'][0]
    top=max(means.items(),key=lambda x:x[1])
    out[region]=dict(best={k:[round(v[0],3),v[1]] for k,v in best.items()},
                     mean_over_27={k:round(sum(v)/len(v),3) for k,v in rmean.items()},
                     margin_nuscale_minus_natrium_best=round(nus-nat,3), top=[top[0],round(top[1],3)])
    print(f"{region:12s} NuS {nus:.3f} Nat {nat:.3f} BWRX {best['BWRX-300 300 MWe'][0]:.3f} margin {nus-nat:.3f}  means27 {out[region]['mean_over_27']}")
json.dump(out,open(os.path.join(HERE,'Track F/f11_impact.json'),'w'),indent=1)
