import json,glob,os,sys
store=sys.argv[1]; out=sys.argv[2]
rows=[]
for p in sorted(glob.glob(os.path.join('full',store,'*.json'))):
    r=json.load(open(p,encoding='utf-8')); m=r.get('metrics') or {}
    g=(r.get('andes_relay') or {}).get('gfm') or {}
    rows.append(dict(f=os.path.basename(p),c=r['combo_id'],s=r['scenario'].split(':')[0],lab=r.get('combo_label'),
        w=r['weighted_score'],v=r['verdict'],sw=r.get('scenario_weight'),col=r.get('andes_collapsed'),
        ev=[e.get('name') for e in (r.get('andes_relay') or {}).get('events') or []],
        fmin=m.get('f_min_hz'),fmax=m.get('f_max_hz'),vmin=m.get('v_min_pu'),
        gmw=r.get('gfm_mw'),ip=g.get('i_peak_pu'),ia=g.get('i_after_100ms_pu')))
json.dump(rows,open(out,'w'))
print(store,len(rows))
