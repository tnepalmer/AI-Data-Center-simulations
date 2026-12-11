#!/usr/bin/env python3
"""
fp6_rebuild.py -- Final processes FP-6 (20 Oct 2026): rebuild every output from the
re-sweep of record (the 25 stores written 18-19 Oct, physics 1c847cb74c).

Run from the Current V13 folder in Anaconda Prompt:

    python fp6_rebuild.py

Resumable: each finished step leaves logs/fp6_<step>.done; run it again after a stop and it
carries on.  Nothing is simulated -- every step reads stored records.

STEPS
  backup      copy every output it will replace to *_pre_FP (kept, never deleted)
  compare     old (full/*_pre_FP_20261017) against new, store by store -> Track A/fp6_old_vs_new.json
  route       render the OLD 8-hall store and check it reproduces the published page byte for
              byte (line endings normalised).  If it does not, the script STOPS before
              overwriting anything else.
  dash8       dashboard_v13_full / _islanded (+ _STANDALONE)
  combined    dashboard_v13_combined (+ _STANDALONE), campus bar carried over
  campus_hN   dashboard_v13_combined_hN (+ _STANDALONE), N = 6..11
  csv         batch_v13_full_results.csv / _rankings.csv
  g5rows      Track G/g5_rows_device.json, g5_rows_cloud.json
  g5analyse   Track G/g5_results.json
  g4          Track G/g4_economics.py -> g4_results.json
  g5econ      Track G/g5_economics.py -> g5_econ.json
  sizing      dashboard_v13_trackG_sizing.html (now on the Final-processes ladders)
  conclusions Conclusions/conclusions_stats.json
  plotplans   Track A/site_layout_cases.json, a9_2_site_plans.html, and the Final Products copy
  final       Final Products/SMR_BESS_Dashboard_v13_STANDALONE.html
  shareable   Final Products/SMR_BESS_Dashboard_v13_ALL_SIZES_STANDALONE.html (needs zstandard)
"""
import os, sys, json, glob, shutil, subprocess, time, collections

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
LOGS = os.path.join(HERE, "logs")
FP = os.path.normpath(os.path.join(HERE, "..", "Final Products"))
PY = sys.executable
TAG = "pre_FP"
OLD = "_pre_FP_20261017"
os.makedirs(LOGS, exist_ok=True)

STORES = (["runs", "runs_A", "runs_B"]
          + [f"runs_{a}_h{h}" for a in "AB" for h in (6, 7, 9, 10, 11)]
          + [f"runs_{a}_h{h}_gfm" for a in "AB" for h in (6, 7, 8, 9, 10, 11)])
PAGES = (["dashboard_v13_full", "dashboard_v13_islanded", "dashboard_v13_combined"]
         + [f"dashboard_v13_combined_h{h}" for h in range(6, 12)])
TAGCDN = '<script src="https://cdn.jsdelivr.net/npm/plotly.js@2.35.2/dist/plotly.min.js"></script>'


def done(step):
    return os.path.isfile(os.path.join(LOGS, f"fp6_{step}.done"))


def mark(step):
    open(os.path.join(LOGS, f"fp6_{step}.done"), "w").write(time.ctime())


def say(step, msg):
    print(msg, flush=True)
    with open(os.path.join(LOGS, f"fp6_{step}.log"), "a", encoding="utf-8") as fh:
        fh.write(msg + "\n")


def run(step, args, env=None):
    say(step, "$ python " + " ".join(args))
    e = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8", **(env or {}))
    with open(os.path.join(LOGS, f"fp6_{step}.log"), "a", encoding="utf-8") as fh:
        p = subprocess.Popen([PY] + args, cwd=HERE, env=e, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        for line in p.stdout:
            sys.stdout.write(line); fh.write(line)
        rc = p.wait()
    if rc:
        raise SystemExit(f"[{step}] {args[0]} exited {rc} -- see logs/fp6_{step}.log; run fp6_rebuild.py again to resume")


def read(p):
    return open(p, encoding="utf-8").read()


def write_lf(p, s):
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(s)


def norm(s):
    return s.replace("\r\n", "\n")


def standalone(page):
    plotly = read(os.path.join(HERE, "full", "plotly-2.35.2.min.js"))
    assert page.count(TAGCDN) == 1, "Plotly CDN tag not found exactly once"
    return page.replace(TAGCDN, "<script>" + plotly + "</script>")


def bak(src, dst):
    if os.path.isfile(src) and not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
        shutil.copy2(src, dst)
        return 1
    return 0


# ───────────────────────────────────────────────────────────── steps
def s_backup():
    n = 0
    for p in PAGES:
        n += bak(f"{p}.html", f"{p}_{TAG}.html") + bak(f"{p}_STANDALONE.html", f"{p}_STANDALONE_{TAG}.html")
    n += bak("dashboard_v13_trackG_sizing.html", f"dashboard_v13_trackG_sizing_{TAG}.html")
    for c in ("batch_v13_full_results.csv", "batch_v13_full_rankings.csv"):
        n += bak(c, c[:-4] + f"_{TAG}.csv")
    for f in ("g4_results.json", "g5_econ.json", "g5_results.json", "g5_rows_device.json", "g5_rows_cloud.json"):
        n += bak(os.path.join("Track G", f), os.path.join("Track G", "pre_FP_20261017", f))
    n += bak(os.path.join("Conclusions", "conclusions_stats.json"), os.path.join("Conclusions", f"conclusions_stats_{TAG}.json"))
    n += bak(os.path.join("Track A", "site_layout_cases.json"), os.path.join("Track A", f"site_layout_cases_{TAG}.json"))
    n += bak(os.path.join("Track A", "a9_2_site_plans.html"), os.path.join("Track A", f"a9_2_site_plans_{TAG}.html"))
    for f in ("SMR_BESS_Dashboard_v13_STANDALONE.html", "SMR_BESS_Campus_Plot_Plans_A9_2_STANDALONE.html",
              "SMR_BESS_Dashboard_v13_ALL_SIZES_STANDALONE.html"):
        n += bak(os.path.join(FP, f), os.path.join(FP, "_pre_FP_20261017", f))
    say("backup", f"backed up {n} files as *_{TAG} (existing backups left as they were)")


def s_compare():
    out = {}
    tot = collections.Counter()
    for st in STORES:
        new_d, old_d = os.path.join("full", st), os.path.join("full", st + OLD)
        if not os.path.isdir(old_d):
            say("compare", f"  {st}: no {OLD} store, skipped"); continue
        def load(d):
            r = {}
            for p in glob.glob(os.path.join(d, "*.json")):
                j = json.load(open(p, encoding="utf-8"))
                r[os.path.basename(p)] = (j.get("weighted_score"), j.get("verdict"), bool(j.get("andes_collapsed")),
                                          j.get("combo_label", ""), j.get("scenario", ""))
            return r
        a, b = load(old_d), load(new_d)
        common = sorted(set(a) & set(b))
        flips = collections.Counter(); moved = []
        for k in common:
            (s0, v0, c0, lab, sc), (s1, v1, c1, _, _) = a[k], b[k]
            if v0 != v1:
                flips[f"{v0}->{v1}"] += 1
                moved.append(dict(run=k, label=lab, scenario=sc, old=[s0, v0, c0], new=[s1, v1, c1]))
        mean = lambda d: round(sum(x[0] for x in d.values() if x[0] is not None) / max(1, len(d)), 2)
        cnt = lambda d: dict(collections.Counter(x[1] for x in d.values()))
        out[st] = dict(n_old=len(a), n_new=len(b), only_old=len(set(a) - set(b)), only_new=len(set(b) - set(a)),
                       mean_old=mean(a), mean_new=mean(b), verdicts_old=cnt(a), verdicts_new=cnt(b),
                       collapses_old=sum(x[2] for x in a.values()), collapses_new=sum(x[2] for x in b.values()),
                       flips=dict(flips), moved=moved)
        tot["flips"] += sum(flips.values())
        say("compare", f"  {st:16s} {len(b):4d} runs  mean {out[st]['mean_old']:6.2f} -> {out[st]['mean_new']:6.2f}  "
                       f"verdict flips {sum(flips.values()):3d} {dict(flips)}  collapses "
                       f"{out[st]['collapses_old']} -> {out[st]['collapses_new']}")
    json.dump(out, open(os.path.join("Track A", "fp6_old_vs_new.json"), "w", encoding="utf-8"), indent=1)
    say("compare", f"total verdict flips {tot['flips']} -> Track A/fp6_old_vs_new.json")


def s_route():
    # Render the OLD 8-hall store with the published renderer; it must reproduce the
    # published (pre-FP) page, or the route is not the one that made it.
    tmp = os.path.join("full", "scenario_dashboard_v13_archA.html")
    run("route", ["gen_full_dash.py"], env={"RUNS_STORE": "full/runs" + OLD})
    got, want = norm(read(tmp)), norm(read(f"dashboard_v13_full_{TAG}.html"))
    os.remove(tmp)
    if got != want:
        gl, wl = got.split("\n"), want.split("\n")
        i = next((k for k in range(min(len(gl), len(wl))) if gl[k] != wl[k]), min(len(gl), len(wl)))
        say("route", f"ROUTE CHECK FAILED at line {i + 1}: got {gl[i][:160] if i < len(gl) else '<eof>'!r} "
                     f"want {wl[i][:160] if i < len(wl) else '<eof>'!r}")
        raise SystemExit("route check failed -- nothing after the backup has been overwritten; send logs/fp6_route.log")
    say("route", f"route check passed: the old store reproduces dashboard_v13_full_{TAG}.html ({len(want):,} chars)")


def s_dash8():
    for store, src, dst in (("full/runs", "scenario_dashboard_v13.html", "dashboard_v13_full"),
                            ("full/runs_B", "scenario_dashboard_v13_archB.html", "dashboard_v13_islanded")):
        run("dash8", ["gen_full_dash.py"], env={"RUNS_STORE": store})
        page = norm(read(os.path.join("full", src)))
        os.remove(os.path.join("full", src))
        write_lf(f"{dst}.html", page)
        write_lf(f"{dst}_STANDALONE.html", standalone(page))
        say("dash8", f"  wrote {dst}.html and _STANDALONE")


def bar_block(s):
    i = s.index('<div id="campus-bar"')
    depth, k = 0, i
    while True:
        o, c = s.find("<div", k), s.find("</div>", k)
        if o != -1 and o < c:
            depth += 1; k = o + 4
        else:
            depth -= 1; k = c + 6
            if depth == 0:
                return s[i:k]


def s_combined():
    bar = bar_block(read(f"dashboard_v13_combined_{TAG}.html"))
    run("combined", ["gen_merged_dash.py"])
    for f in ("dashboard_v13_combined.html", "dashboard_v13_combined_STANDALONE.html"):
        s = norm(read(f))
        if 'id="campus-bar"' not in s:
            assert s.count("<body>") == 1
            s = s.replace("<body>", "<body>\n" + bar, 1)
        write_lf(f, s)
    say("combined", "  campus bar carried over onto dashboard_v13_combined (+ _STANDALONE)")


def s_campus(n):
    run(f"campus_h{n}", ["gen_campus_dash.py", str(n)])


def s_csv():
    run("csv", ["export_csvs_v13.py"])


def s_g5rows():
    dev = ["runs", "runs_B", "runs_A_h6", "runs_B_h6", "runs_A_h10", "runs_B_h10"]
    cld = ([f"runs_{a}_h{h}" for a in "AB" for h in (7, 9, 11)]
           + [f"runs_{a}_h{h}_gfm" for a in "AB" for h in range(6, 12)])
    run("g5rows", [os.path.join("Track G", "g5_extract.py"), os.path.join(HERE, "Track G", "g5_rows_device.json")] + dev)
    run("g5rows", [os.path.join("Track G", "g5_extract.py"), os.path.join(HERE, "Track G", "g5_rows_cloud.json")] + cld)
    n = len(json.load(open(os.path.join("Track G", "g5_rows_device.json")))) + len(json.load(open(os.path.join("Track G", "g5_rows_cloud.json"))))
    assert n == 8370, f"expected 8,370 compact rows, got {n}"
    say("g5rows", f"  {n} compact rows")


def s_plotplans():
    ta = os.path.join(HERE, "Track A")
    run("plotplans", [os.path.join("Track A", "site_layout_cases.py"), os.path.join(HERE, "dashboard_v13_trackG_sizing.html"),
                      os.path.join(ta, "site_layout_cases.json")])
    run("plotplans", [os.path.join("Track A", "a9_2_build_page.py"), os.path.join(ta, "site_layout_cases.json"),
                      os.path.join(ta, "a9_2_site_plans.html"), os.path.join(ta, "a9_2_page_template.html")])

    def wrap(page):
        L = norm(page).split("\n")
        k = next(i for i, x in enumerate(L) if x.strip() == "</style>") + 2
        head = ["<!doctype html>", '<html lang="en">', "<head>", '<meta charset="utf-8">',
                '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">']
        tail = ["</body>", "</html>", ""] if L and L[-1] == "" else ["", "</body>", "</html>", ""]
        return "\n".join(head + L[:k] + ["</head>", "<body>"] + L[k:] + tail)
    old_page = os.path.join(ta, f"a9_2_site_plans_{TAG}.html")
    old_sa = os.path.join(FP, "_pre_FP_20261017", "SMR_BESS_Campus_Plot_Plans_A9_2_STANDALONE.html")
    if os.path.isfile(old_page) and os.path.isfile(old_sa):
        ok = norm(wrap(read(old_page))).rstrip("\n") == norm(read(old_sa)).rstrip("\n")
        say("plotplans", f"  standalone wrapper reproduces the previous Final Products copy: {ok}")
    write_lf(os.path.join(FP, "SMR_BESS_Campus_Plot_Plans_A9_2_STANDALONE.html"), wrap(read(os.path.join(ta, "a9_2_site_plans.html"))))
    say("plotplans", "  wrote Final Products/SMR_BESS_Campus_Plot_Plans_A9_2_STANDALONE.html")


def s_final():
    out = os.path.join(FP, "SMR_BESS_Dashboard_v13_STANDALONE.html")
    old_out = os.path.join(FP, "_pre_FP_20261017", "SMR_BESS_Dashboard_v13_STANDALONE.html")
    plot_new = {"page": os.path.join("Track A", "a9_2_site_plans.html"),
                "standalone": os.path.join(FP, "SMR_BESS_Campus_Plot_Plans_A9_2_STANDALONE.html")}
    plot_old = {"page": os.path.join("Track A", f"a9_2_site_plans_{TAG}.html"),
                "standalone": os.path.join(FP, "_pre_FP_20261017", "SMR_BESS_Campus_Plot_Plans_A9_2_STANDALONE.html")}
    use = "page"
    if os.path.isfile(old_out):          # which plot-plan input made the published copy?
        tmp = os.path.join(LOGS, "fp6_final_check.html")
        for kind in ("page", "standalone"):
            run("final", ["build_final_dashboard.py", f"dashboard_v13_combined_h8_STANDALONE_{TAG}.html",
                          f"dashboard_v13_trackG_sizing_{TAG}.html", plot_old[kind], tmp])
            same = norm(read(tmp)) == norm(read(old_out))
            say("final", f"  old inputs with the plot-plan {kind}: reproduces the published final dashboard: {same}")
            if same:
                use = kind; break
        os.remove(tmp)
    run("final", ["build_final_dashboard.py", "dashboard_v13_combined_h8_STANDALONE.html",
                  "dashboard_v13_trackG_sizing.html", plot_new[use], out])


def s_shareable():
    try:
        import zstandard  # noqa
    except ImportError:
        if not shutil.which("zstd"):
            say("shareable", "SKIPPED: needs `pip install zstandard`, then run fp6_rebuild.py again")
            return False
    run("shareable", ["build_shareable_dashboard.py"])
    return True


STEPS = ([("backup", s_backup), ("compare", s_compare), ("route", s_route), ("dash8", s_dash8),
          ("combined", s_combined)]
         + [(f"campus_h{n}", (lambda n=n: s_campus(n))) for n in range(6, 12)]
         + [("csv", s_csv), ("g5rows", s_g5rows),
            ("g5analyse", lambda: run("g5analyse", [os.path.join("Track G", "g5_analyse.py")])),
            ("g4", lambda: run("g4", [os.path.join("Track G", "g4_economics.py")])),
            ("g5econ", lambda: run("g5econ", [os.path.join("Track G", "g5_economics.py")])),
            ("sizing", lambda: run("sizing", [os.path.join("Track G", "gen_trackG_dash.py")])),
            ("conclusions", lambda: run("conclusions", [os.path.join("Conclusions", "conclusions_stats.py")])),
            ("plotplans", s_plotplans), ("final", s_final), ("shareable", s_shareable)])


def main():
    t0 = time.time()
    for step, fn in STEPS:
        if done(step):
            print(f"[{step}] done already", flush=True); continue
        print(f"\n==== {step} ====", flush=True)
        t = time.time()
        r = fn()
        if r is False:
            continue
        mark(step)
        say(step, f"[{step}] finished in {time.time() - t:.0f} s")
    print(f"\nFP-6 rebuild complete in {(time.time() - t0) / 60:.1f} min", flush=True)


if __name__ == "__main__":
    main()
