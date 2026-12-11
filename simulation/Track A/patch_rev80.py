#!/usr/bin/env python3
"""Rev 80: Final processes tab reorganised -- open rows grouped first, finished rows at the
bottom, the dated notes (Rev 75 / 78 / 79) moved to the Change log; 9,018 -> 8,370 runs.
usage: python patch_rev80.py IN.html OUT.html"""
import re, sys


def sub(s, old, new, n=1):
    c = s.count(old)
    if c != n:
        raise SystemExit(f"anchor found {c}x (want {n}): {old[:90]!r}")
    return s.replace(old, new)


OPEN_GROUPS = [
    ("Open &mdash; could change a verdict", [23, 6, 7, 8, 9]),
    ("Open &mdash; model fidelity", [10, 11, 12, 13]),
    ("Open &mdash; inputs with no primary source", [15, 16]),
    ("Open &mdash; outside the time-domain model", [17, 18, 19, 20]),
]
DONE = [1, 2, 3, 4, 5, 21, 22, 14]
DONE_BG = 'style="background:rgba(63,185,80,.06)"'


def main(src, dst):
    s = open(src, encoding="utf-8").read()
    if "Finished &mdash; at the bottom" in s:
        raise SystemExit("already patched")

    a = s.index('<section class="subpane" id="tfp">')
    b = s.index('</section>', a)
    tab = s[a:b]

    # 1 -- lift the three dated notes out of the tab
    n0 = tab.index('<div class="card" style="border-color:var(--bess);border-left-width:4px;margin-bottom:12px">')
    n1 = tab.index('<div class="grid2" style="margin-bottom:18px">')
    notes = tab[n0:n1].rstrip()
    if notes.count('border-left-width:4px') != 3:
        raise SystemExit("expected three dated notes")
    tab = (tab[:n0]
           + '<p class="note">Open rows first, grouped by what they could affect; finished rows at the bottom. '
           + 'The dated notes from this workbench (Rev&nbsp;75, 78 and 79) are on the '
           + '<a href="#" onclick="document.querySelector(\'.tab[data-p=&quot;log&quot;]\').click();return false;">Change log</a>.</p>\n\n  '
           + tab[n1:])

    # 2 -- stats
    g0 = tab.index('<div class="grid2" style="margin-bottom:18px">')
    g1 = tab.index('<h3>Rows</h3>')
    tab = (tab[:g0] + '''<div class="grid2" style="margin-bottom:18px">
    <div class="stat"><div class="big" id="tfp-count">&mdash;</div><span><b>rows below, counted from the page</b></span></div>
    <div class="stat"><div class="big" style="color:var(--relay)">15 open</div><span>grouped first; <b>8 finished</b>, at the bottom</span></div>
    <div class="stat"><div class="big">8,370</div><span>runs on the fixed physics, complete 19 Oct: 0 errors, suite 42/42. The script writes 9,018 records because the 8-hall sweep of record and Track&nbsp;G&rsquo;s 8-hall architecture-A store hold the same 648 configurations</span></div>
    <div class="stat"><div class="big" style="color:var(--acc)">1c847cb74c</div><span>physics fingerprint of the runs &mdash; a re-sweep is refused under any other</span></div>
  </div>

  ''' + tab[g1:])

    # 3 -- rows regrouped
    rows = {int(m.group(1)): m.group(0) for m in re.finditer(r'<tr id="tfp-(\d+)"[^>]*>.*?</tr>', tab)}
    if sorted(rows) != list(range(1, 24)):
        raise SystemExit(f"rows found: {sorted(rows)}")
    hstyle = re.search(r'<tr><td colspan="3" (style="[^"]*")><b>Could change a verdict</b></td></tr>', tab).group(1)
    H = lambda t: f'      <tr><td colspan="3" {hstyle}><b>{t}</b></td></tr>\n'
    body = ""
    for title, ids in OPEN_GROUPS:
        body += H(title) + "".join(f"      {rows[i]}\n" for i in ids) + "\n"
    body += H("Finished &mdash; at the bottom")
    for i in DONE:
        r = re.sub(r'^<tr id="tfp-(\d+)"[^>]*>', lambda m: f'<tr id="tfp-{m.group(1)}" {DONE_BG}>', rows[i])
        body += f"      {r}\n"
    t0 = tab.index('<tr><th style="width:64px">#</th>')
    t0 = tab.index('</tr>', t0) + len('</tr>')
    t1 = tab.index('</table>', t0)
    tab = tab[:t0] + "\n\n" + body + "    " + tab[t1:]
    s = s[:a] + tab + s[b:]

    # 4 -- the dated notes into the Change log, after the revisions table
    L = s.index('<section class="pane" id="log">')
    e = s.index('</table>', L)
    e = s.index('</div>', e) + len('</div>')
    s = (s[:e] + '\n\n  <h3>Final processes workbench &mdash; dated notes</h3>\n'
         '  <p class="note">Moved here from the Final processes workbench in Rev&nbsp;80, as written. Two later corrections: '
         'the Rev&nbsp;75 note&rsquo;s re-sweep plan was carried out twice (the first pass, Rev&nbsp;78, reused pre-fix transients and was discarded); '
         'and &ldquo;9,018 runs&rdquo; in the Rev&nbsp;79 note is 9,018 <i>records</i> &mdash; 8,370 distinct runs, the 8-hall sweep being stored twice.</p>\n  '
         + notes + '\n' + s[e:])

    # 5 -- 9,018 runs -> 8,370 elsewhere
    s = sub(s, '<b>Final processes: re-sweep on the fixed physics complete (9,018 runs, 19 Oct); the figures on the other tabs are rebuilt from it next</b>',
            '<b>Final processes: re-sweep on the fixed physics complete (8,370 runs, 19 Oct); the figures on the other tabs are rebuilt from it next</b>')
    s = sub(s, '(19 Oct: 9,018 runs, 0 errors, suite 42/42)', '(19 Oct: 8,370 runs, 0 errors, suite 42/42)')

    # 6 -- header and change log
    s = sub(s, 'Rev 79 &middot; 2026-10-20', 'Rev 80 &middot; 2026-10-20')
    s = sub(s, '<tr><td><b>Rev 79</b><br>20 Oct 2026</td>',
            '<tr><td><b>Rev 80</b><br>20 Oct 2026</td><td><b>Final processes workbench reorganised.</b> Open rows first, grouped by what they could affect '
            '(15: FP-23, FP-6 to FP-13, FP-15 to FP-20); finished rows at the bottom (8: FP-1 to FP-5, FP-14, FP-21, FP-22). The three dated notes '
            '(Rev&nbsp;75, 78, 79) moved from the workbench to this tab, below the revisions. <b>Correction:</b> the re-sweep is <b>8,370 runs</b>, not 9,018 &mdash; '
            'the script writes 9,018 records because the 8-hall sweep of record (<code>runs</code>) and Track&nbsp;G&rsquo;s 8-hall architecture-A store '
            '(<code>runs_A</code>) hold the same 648 configurations. Header, known limitations and the workbench now say 8,370; the Rev&nbsp;79 row below is left as written. '
            'No result changed.</td></tr>\n      <tr><td><b>Rev 79</b><br>20 Oct 2026</td>')

    open(dst, "w", encoding="utf-8", newline="").write(s)
    print("wrote", dst, len(s))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
