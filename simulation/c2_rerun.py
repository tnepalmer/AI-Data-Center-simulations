import sys, json
import andes_v13 as v12, c1_regf1 as c1, c2_freq as c2
from c2_windup_test import run   # reuses the patched-param runner
WDRP_LFL = 0.02 * v12.BASE_MVA / v12.SLOW_BESS_RATED_MW
print("like-for-like wdrp =", WDRP_LFL)
res = {}
for tag, kw in [("lfl_asbuilt", {"wdrp": WDRP_LFL}), ("lfl_KIplim0", {"wdrp": WDRP_LFL, "KIplim": 0.0})]:
    for rm in (0.0, 100.0, 190.0):
        res[f"{tag}_{rm:g}"] = run(rm, **kw); print(tag, rm, res[f"{tag}_{rm:g}"], flush=True)
g = c2.check_island_freq_responds(); print("GUARD", g); res["guard"] = g
json.dump(res, open("rerun.json","w"), indent=1)
