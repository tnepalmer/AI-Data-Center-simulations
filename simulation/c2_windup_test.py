import sys, json, numpy as np
sys.argv=[sys.argv[0]]
import andes_v13 as v12, c1_regf1 as c1, c2_freq as c2
print("BASE_MVA", v12.BASE_MVA)
orig = c1.add_gfm_plant
def run(retain, **extra):
    def patched(ss, tag, host_bus, plant_bus, rated_mw, wdrp=c1.GFM_WDRP, qdrp=c1.GFM_QDRP):
        pv = orig(ss, tag, host_bus, plant_bus, rated_mw, wdrp, qdrp)
        m = ss.REGF1
        i = m.idx.v.index(f"REGF_{tag}")
        for k, v in extra.items(): getattr(m, k).v[i] = v
        return pv
    c1.add_gfm_plant = patched
    try:
        ss = c1.build_retained("bwrx300", retain, gfm=True)
        r = c2.run_island(ss, tf=40.0)
        s = c2.summarize(r)
        s["Pmax_sys_after_setup"] = float(ss.REGF1.Pmax.v[0]); s["Sn"]=float(ss.REGF1.Sn.v[0])
        # other devices at end
        out = {k:v for k,v in s.items() if k in ("end_bus8","nadir_bus8","P_gfm_end_mw","P_gfm_max_mw","dw_end_hz","dw_at_limit","PIplim_xi_end","Pmax_sys_after_setup","Sn","vmin")}
        return out
    except v12.TDSFailed as e:
        return {"collapsed": str(e)}
    finally:
        c1.add_gfm_plant = orig
if __name__ == "__main__":
  res = {}
  for tag, kw in [("asbuilt", {}), ("KIplim0", {"KIplim": 0.0})]:
      for rm in (0.0, 190.0):
          res[f"{tag}_{rm:g}"] = run(rm, **kw); print(tag, rm, res[f"{tag}_{rm:g}"], flush=True)
  json.dump(res, open("windup.json","w"), indent=1)
