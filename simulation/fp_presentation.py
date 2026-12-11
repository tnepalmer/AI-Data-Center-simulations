#!/usr/bin/env python3
"""
fp_presentation.py -- presentation audit (23 Oct 2026): re-render every dashboard from the
stores of record with the updated page generators (units, legends, plain-language labels,
a 'How to read this page' panel; the sizing page's notes now written from the data).

Nothing is simulated and no stored result changes: the same records, the same scores,
new text and layout.  Run from the Current V13 folder in Anaconda Prompt:

    python fp_presentation.py

Steps (resumable; markers logs/pres_<step>.done):
    backup     current pages -> *_pre_PRES.html, Final Products/_pre_PRES_20261023/
    dash8      dashboard_v13_full / _islanded (+ _STANDALONE)
    combined   dashboard_v13_combined (+ _STANDALONE), campus bar carried over
    campus_h6 .. campus_h11
    sizing     dashboard_v13_trackG_sizing.html
    final      Final Products/SMR_BESS_Dashboard_v13_STANDALONE.html
    shareable  Final Products/SMR_BESS_Dashboard_v13_ALL_SIZES_STANDALONE.html
    check      every page carries the new panel; no stale banner; scores unchanged
"""
import os, sys, re, json, shutil, subprocess, time

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
LOGS = os.path.join(HERE, "logs")
FP = os.path.normpath(os.path.join(HERE, "..", "Final Products"))
FPBAK = os.path.join(FP, "_pre_PRES_20261023")
PY = sys.executable
TAG = "pre_PRES"
os.makedirs(LOGS, exist_ok=True)
PAGES = (["dashboard_v13_full", "dashboard_v13_islanded", "dashboard_v13_combined"]
         + [f"dashboard_v13_combined_h{h}" for h in range(6, 12)])
TAGCDN = '<script src="https://cdn.jsdelivr.net/npm/plotly.js@2.35.2/dist/plotly.min.js"></script>'
FINALS = ("SMR_BESS_Dashboard_v13_STANDALONE.html", "SMR_BESS_Dashboard_v13_ALL_SIZES_STANDALONE.html")


def done(step):
    return os.path.isfile(os.path.join(LOGS, f"pres_{step}.done"))


def mark(step):
    open(os.path.join(LOGS, f"pres_{step}.done"), "w").write(time.ctime())


def say(step, msg):
    print(msg, flush=True)
    with open(os.path.join(LOGS, f"pres_{step}.log"), "a", encoding="utf-8") as fh:
        fh.write(msg + "\n")


def run(step, args, env=None):
    say(step, "$ python " + " ".join(args))
    e = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8", **(env or {}))
    with open(os.path.join(LOGS, f"pres_{step}.log"), "a", encoding="utf-8") as fh:
        p = subprocess.Popen([PY] + args, cwd=HERE, env=e, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        for line in p.stdout:
            sys.stdout.write(line); fh.write(line)
        rc = p.wait()
    if rc:
        raise SystemExit(f"[{step}] {args[0]} exited {rc} -- see logs/pres_{step}.log; run fp_presentation.py again to resume")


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


def s_backup():
    n = 0
    for p in PAGES:
        n += bak(f"{p}.html", f"{p}_{TAG}.html") + bak(f"{p}_STANDALONE.html", f"{p}_STANDALONE_{TAG}.html")
    n += bak("dashboard_v13_trackG_sizing.html", f"dashboard_v13_trackG_sizing_{TAG}.html")
    for f in FINALS:
        n += bak(os.path.join(FP, f), os.path.join(FPBAK, f))
    say("backup", f"backed up {n} files as *_{TAG} and Final Products/_pre_PRES_20261023/")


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


def s_final():
    run("final", ["build_final_dashboard.py", "dashboard_v13_combined_h8_STANDALONE.html",
                  "dashboard_v13_trackG_sizing.html", os.path.join("Track A", "a9_2_site_plans.html"),
                  os.path.join(FP, FINALS[0])])


def s_shareable():
    try:
        import zstandard  # noqa
    except ImportError:
        if not shutil.which("zstd"):
            say("shareable", "SKIPPED: needs `pip install zstandard`, then run fp_presentation.py again")
            return False
    run("shareable", ["build_shareable_dashboard.py"])
    return True


def scores(page):
    """Every run's (id, score, verdict) from a page's inline data -- must not move."""
    return sorted(re.findall(r'"run_id":\s*"([^"]+)".{0,4000}?"weighted_score":\s*([0-9.]+).{0,400}?"verdict":\s*"([A-Z]+)"',
                                 page, flags=re.S))


def s_check():
    bad = []
    for p in PAGES:
        new = read(f"{p}_STANDALONE.html")
        if "How to read this page" not in new:
            bad.append(f"{p}: no panel")
        old = f"{p}_STANDALONE_{TAG}.html"
        if os.path.isfile(old):
            a, b = scores(read(old)), scores(new)
            if a != b:
                bad.append(f"{p}: scores differ ({len(a)} vs {len(b)} runs)")
            else:
                say("check", f"  {p}: {len(b)} runs, scores and verdicts identical to the previous page")
    z = read("dashboard_v13_trackG_sizing.html")
    for s in ("How to read this page", "no rating below"):
        if s not in z:
            bad.append(f"sizing: missing '{s}'")
    for f in FINALS:
        fp = os.path.join(FP, f)
        if os.path.isfile(fp) and "running now" in read(fp):
            bad.append(f"{f}: stale banner")
    if bad:
        for b in bad:
            say("check", "  PROBLEM: " + b)
        raise SystemExit("check failed -- send logs/pres_check.log")
    say("check", "  all pages carry the new text; no score or verdict moved")


STEPS = ([("backup", s_backup), ("dash8", s_dash8), ("combined", s_combined)]
         + [(f"campus_h{n}", (lambda n=n: run(f"campus_h{n}", ["gen_campus_dash.py", str(n)]))) for n in range(6, 12)]
         + [("sizing", lambda: run("sizing", [os.path.join("Track G", "gen_trackG_dash.py")])),
            ("final", s_final), ("shareable", s_shareable), ("check", s_check)])


def main():
    t0 = time.time()
    for step, fn in STEPS:
        if done(step):
            print(f"[{step}] done already", flush=True); continue
        print(f"\n==== {step} ====", flush=True)
        t = time.time()
        if fn() is False:
            continue
        mark(step)
        say(step, f"[{step}] finished in {time.time() - t:.0f} s")
    print(f"\nPresentation re-render complete in {(time.time() - t0) / 60:.1f} min", flush=True)


if __name__ == "__main__":
    main()
