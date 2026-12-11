"""
gen_campus_dash.py -- Track G, G3 (5-6 Oct 2026): the combined A/B dashboard
at one campus size.

    python gen_campus_dash.py N     (N = 6..11) -> dashboard_v13_combined_h{N}.html (+ _STANDALONE)

G5 (7 Oct 2026): every page now holds the 81 catalogue combinations plus the 12
grid-forming ones (combos 82-93), and the campus bar links all six sizes.  At 8
halls the catalogue is the sweep of record (full/runs, full/runs_B), read only;
dashboard_v13_combined.html itself is not touched.

gen_merged_dash.py is NOT modified.  This script points its STORES at the G3
catalogue stores for one campus size (full/runs_A_h{N}, full/runs_B_h{N}),
calls the same build(), and adds one bar at the top of the page: the campus
size on screen, each reactor's loading at that size, and links to the 6-, 8-
and 10-hall pages.  The 8-hall page is the existing dashboard_v13_combined.html
(the sweep of record), linked as-is.

Every record carries campus_halls; build() is made to refuse a store that mixes
sizes, or a size that is not the one asked for.
"""
import os, sys, json, glob
_HERE_ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE_)
import gen_merged_dash as gm

HALL_MW = 237.29 / 8      # A1.9 (14 Oct 2026): was 249.97 / 8
RATING = {"NuScale VOYGR-4": 308, "BWRX-300": 300, "Natrium": 345}
# G5 (7 Oct 2026): every size 6-11 has its own page, each holding the 81 catalogue
# combinations PLUS the 12 grid-forming ones (combos 82-93, full/runs_{A,B}_h{N}_gfm).
# The 8-hall page is dashboard_v13_combined_h8.html (record + grid-forming); the
# record page dashboard_v13_combined.html is left exactly as it was.
PAGES = {h: f"dashboard_v13_combined_h{h}.html" for h in range(6, 12)}
RECORD_PAGE = "dashboard_v13_combined.html"
CAT_STORE = {h: {"A": f"full/runs_A_h{h}", "B": f"full/runs_B_h{h}"} for h in range(6, 12)}
CAT_STORE[8] = {"A": "full/runs", "B": "full/runs_B"}     # the sweep of record


def bar_html(n):
    mw = n * HALL_MW
    load = " &middot; ".join(f"{k} <b>{mw / v * 100:.0f}&nbsp;%</b>" for k, v in RATING.items())
    links = " ".join(
        (f'<b style="padding:3px 9px;border-radius:5px;background:#39d0d8;color:#0b0e13">{h} halls</b>'
         if h == n else
         f'<a href="{PAGES[h]}" style="padding:3px 9px;border-radius:5px;border:1px solid #39d0d8;'
         f'color:#39d0d8;text-decoration:none">{h} halls</a>')
        for h in sorted(PAGES))
    note = (("8 halls is the sweep of record (unchanged; its own page is "
             f'<a href="{RECORD_PAGE}" style="color:#39d0d8">{RECORD_PAGE}</a>). ' if n == 8 else
             "Track&nbsp;G catalogue sweep: the same 81 storage combinations and pass criteria as the "
             "sweep of record, with the campus scaled in whole halls (<code>campus_scale.py</code>). ")
            + "<b>Combos 82&ndash;93 are the grid-forming option (G5):</b> the G2 minimum grid-forming "
            "inverter for this reactor and size (battery = 2&nbsp;h &times; inverter) with each fast layer "
            "or none. Results: <code>Track G/G5_results.md</code>.")
    return ('<div id="campus-bar" style="font:13px/1.5 -apple-system,Segoe UI,sans-serif;'
            'background:#101a1c;color:#c9d4df;border-bottom:2px solid #39d0d8;padding:10px 18px">'
            f'<b style="color:#fff">Campus size: {n} halls = {mw:.2f}&nbsp;MW</b> '
            f'&nbsp;&middot;&nbsp; loading of each reactor&rsquo;s published rating: {load}'
            f' &nbsp;&nbsp; {links} &nbsp;<a href="dashboard_v13_trackG_sizing.html" style="padding:3px 9px;border-radius:5px;border:1px solid #3fb950;color:#3fb950;text-decoration:none">Track&nbsp;G sizing &rarr;</a><br><span style="opacity:.8">{note}</span></div>')


_load = gm.load

# The selectors are independent, so they can name a combination that does not
# exist: a grid-forming inverter belongs to ONE reactor at this size, and "No fast
# layer" exists only with a grid-forming inverter.  Say so instead of showing a
# stale run.
NOT_RUN_JS = """<script>
(function(){
  const box = document.createElement('div');
  box.id = 'g5-not-run';
  box.style.cssText = 'display:none;margin:0 20px 14px;padding:10px 14px;border:1px solid #d29922;border-radius:8px;background:#2a2110;color:#e3b341;font:13px/1.5 -apple-system,Segoe UI,sans-serif';
  let anchor = document.getElementById('smrSelect');
  const last = document.getElementById('scenarioSelect');
  while (anchor && !anchor.contains(last)) anchor = anchor.parentElement;   // the row holding all four selectors
  anchor.parentElement.insertBefore(box, anchor.nextSibling);
  function check(){
    const ok = combos.some(c => c.smr === smrSelect.value && c.fast === fastSelect.value && c.ess === essSelect.value);
    if (ok) { box.style.display = 'none'; return; }
    const gf = combos.filter(c => c.smr === smrSelect.value && /Grid-forming/.test(c.ess)).map(c => c.ess);
    box.innerHTML = '<b>This combination was not run.</b> The grid-forming option (combos 82&ndash;93) pairs each reactor with its own minimum inverter at this campus size' +
      (gf.length ? ' (for this reactor: <b>' + gf[0] + '</b>)' : '') +
      ', and <b>No fast layer</b> exists only with a grid-forming inverter. The cards below still show the previous selection.';
    box.style.display = 'block';
  }
  ['smrSelect','fastSelect','essSelect','scenarioSelect'].forEach(id => document.getElementById(id).addEventListener('change', check));
  check();
})();
</script>"""


def _load_one(store):
    """Fresh runs carry the F-11 tie credit in metrics; the record of record had it
    stamped top-level by f11_rescore.py.  gen_merged_dash reads the top level, so
    promote it -- the same fallback generate_dashboard_v13 already applies."""
    runs = _load(store)
    for r in runs:
        m = r.get("metrics") or {}
        for k in ("s7b_tie_credit", "s7b_tie_region"):
            if r.get(k) is None and k in m:
                r[k] = m[k]
    return runs


def main(n):
    gfm = {"A": f"full/runs_A_h{n}_gfm", "B": f"full/runs_B_h{n}_gfm"}

    def load_both(store):
        a = "B" if store == CAT_STORE[n]["B"] else "A"
        runs = _load_one(store) + _load_one(gfm[a])
        # H-5 (code audit, 16 Oct 2026): every record now carries its campus size;
        # a missing one is refused rather than defaulted to the page's size.
        missing = [r.get("run_id") for r in runs if r.get("campus_halls") is None]
        assert not missing, f"{store}: {len(missing)} record(s) without campus_halls, e.g. {missing[:3]}"
        sizes = {r["campus_halls"] for r in runs}
        assert sizes == {n}, (store, sizes)
        keys = [(r["combo_id"], r["scenario"]) for r in runs]
        assert len(keys) == len(set(keys)), "duplicate (combo, scenario)"
        assert len({r["combo_id"] for r in runs}) == 93, (store, len({r["combo_id"] for r in runs}))
        runs.sort(key=lambda r: (r["combo_id"], r["scenario"]))
        return runs

    gm.load = load_both
    gm.STORES = dict(CAT_STORE[n])
    page, meta = gm.build()
    assert page.count("<body>") == 1
    page = page.replace("<body>", "<body>\n" + bar_html(n), 1)
    hdr = "3 SMRs × 3 fast ESS × 9 slow ESS × "
    assert page.count(hdr) == 1
    page = page.replace(hdr, "81 catalogue combinations (3 SMRs × 3 fast × 9 slow ESS) + 12 grid-forming "
                        "(3 SMRs × 4 fast choices, each reactor with its own G2-minimum inverter) = 93 × ", 1)
    assert page.count("</body>") == 1
    page = page.replace("</body>", NOT_RUN_JS + "\n</body>", 1)
    page = page.replace("<title>", f"<title>[{n} halls] ", 1)
    out = os.path.join(_HERE_, PAGES[n])
    open(out, "w", encoding="utf-8").write(page)
    print("  wrote", out, round(os.path.getsize(out) / 1e6, 1), "MB")
    plotly = open(os.path.join(_HERE_, "full", "plotly-2.35.2.min.js"), encoding="utf-8").read()
    tag = '<script src="https://cdn.jsdelivr.net/npm/plotly.js@2.35.2/dist/plotly.min.js"></script>'
    assert page.count(tag) == 1
    sa = page.replace(tag, "<script>" + plotly + "</script>")
    for h, p in PAGES.items():      # standalone pages link to standalone siblings
        sa = sa.replace(f'href="{p}"', f'href="{p.replace(".html", "_STANDALONE.html")}"')
    out2 = out.replace(".html", "_STANDALONE.html")
    open(out2, "w", encoding="utf-8").write(sa)
    print("  wrote", out2, round(os.path.getsize(out2) / 1e6, 1), "MB")


if __name__ == "__main__":
    main(int(sys.argv[1]))
