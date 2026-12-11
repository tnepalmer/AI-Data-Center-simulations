"""Why the fleet eigenvalues did not move: the droop path sits inside its deadband."""
import json, numpy as np, andes_v13 as v12, c2_1_eig as e
res={}
for tag,(kpg,kig,db) in {
    "asbuilt_db_on":  (0.1,0.5,True), "A4.5_db_on":  (2.0,5.0,True),
    "asbuilt_db_off": (0.1,0.5,False),"A4.5_db_off": (2.0,5.0,False),
    "A4.5_Kpg2_Kig0.5_db_off": (2.0,0.5,False), "Kpg5_Kig5_db_off": (5.0,5.0,False),
}.items():
    ss=e.build_fleet(kpg,kig)
    if not db:
        r=ss.REPCA1
        for i in range(r.n): r.fdbd1.v[i]=0.0; r.fdbd2.v[i]=0.0
    try: res[tag]=e.go(ss)
    except Exception as ex: res[tag]={"error":str(ex)[:100]}
    print(f"{tag:26s} unstable={res[tag].get('n_unstable')} min_zeta={res[tag].get('min_zeta_osc')} max_real={res[tag].get('max_real')}", flush=True)
json.dump(res,open("c2_1_eig2.json","w"),indent=1,default=float)
