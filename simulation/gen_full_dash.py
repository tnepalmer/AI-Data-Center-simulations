import os as _os_
_HERE_ = _os_.path.dirname(_os_.path.abspath(__file__))
import os, sys, json, glob
sys.path.insert(0, _HERE_)
from v13_full_pipeline import sim, dash

# Read whatever is in the runs directory rather than rebuilding each filename.
# The old version reconstructed 63 hard-coded names containing a colon, which
# broke twice over: the combo count was pinned, and the names were not
# Windows-legal.  Globbing is immune to both.
#
# F-6 / F-int (2026-09-28): the store is a parameter, so the islanded dashboard
# decision F-6 requires is the SAME renderer pointed at a different store --
#     RUNS_STORE=full/runs_B  python gen_full_dash.py
# The page takes its architecture label from the records themselves
# (generate_dashboard_v13.ARCH_TEXT), never from this script.
STORE = os.environ.get("RUNS_STORE", "full/runs")
RUNS_DIR = _os_.path.join(_HERE_, *STORE.split("/"))
files = sorted(glob.glob(os.path.join(RUNS_DIR, "*.json")))
all_runs = [json.load(open(f, encoding="utf-8")) for f in files]
all_runs.sort(key=lambda r: (r["combo_id"], r["scenario"]))
print(f"loaded {len(all_runs)} runs / "
      f"{len(set(r['combo_label'] for r in all_runs))} combos from {STORE}/")
if not all_runs:
    raise SystemExit("no runs found — run run_v13_full.py first")

rankings = dash.build_rankings(all_runs)
summary  = dash.build_summary(all_runs)
arch = {r.get("architecture") for r in all_runs}   # H-5: no default -- a missing label is refused
assert None not in arch, "records without an architecture: stamp the store, do not assume A"
assert len(arch) == 1, arch
arch = arch.pop()
name = ("scenario_dashboard_v13.html" if STORE == "full/runs"
        else f"scenario_dashboard_v13_arch{arch}.html")
out = _os_.path.join(_HERE_, "full", name)
dash.generate_html(all_runs, rankings, summary, out)

html = open(out, encoding="utf-8").read().replace("{DASHBOARD_VERSION}", "v13")
open(out, "w", encoding="utf-8").write(html)
print("size MB:", round(os.path.getsize(out) / 1e6, 1), "->", out)
