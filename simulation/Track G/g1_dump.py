import os, sys, json, time, tempfile
tree = sys.argv[1]; outdir = sys.argv[2]; tasks = json.loads(sys.argv[3])
os.chdir(tree); sys.path.insert(0, tree)
os.environ.setdefault("ARCHITECTURE", "A")
import v13_full_pipeline as P
P.ACACHE = tempfile.mkdtemp(prefix="acache_")
import run_v13_arch as R
os.makedirs(outdir, exist_ok=True)
for cid, si in tasks:
    t0 = time.time()
    c, name, rd, err = R.work((cid, si))
    fn = R.safe_run_name(cid, name)
    if err: print("ERR", cid, name, err, flush=True); continue
    json.dump(rd, open(os.path.join(outdir, fn), "w"), default=R._conv)
    print(f"{cid} {name} {time.time()-t0:.1f}s {rd.get('weighted_score')} {rd.get('verdict')}", flush=True)
