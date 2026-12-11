#!/usr/bin/env python3
"""Rev 79: the corrected Final-processes re-sweep (19 Oct) on the map.
usage: python patch_rev79.py IN.html OUT.html  (published source and STANDALONE copy)"""
import re, sys

REC = '<code>Track A/FP_resweep_result_20261019.md</code>'


def sub(s, old, new, n=1):
    c = s.count(old)
    if c != n:
        raise SystemExit(f"anchor found {c}x (want {n}): {old[:90]!r}")
    return s.replace(old, new)


def cut_row(s, start_marker):
    """remove the <tr> that contains start_marker (from its <tr to the matching </tr>)"""
    i = s.index(start_marker)
    a = s.rindex('<tr', 0, i)
    b = s.index('</tr>', i) + len('</tr>')
    while b < len(s) and s[b] in ' \n':
        b += 1
    return s[:a] + s[b:]


def in_row(s, row_id, old, new):
    i = s.index(f'id="{row_id}"')
    j = s.index('</tr>', i)
    seg = s[i:j]
    if seg.count(old) != 1:
        raise SystemExit(f"{row_id}: {old[:60]!r} found {seg.count(old)}x")
    return s[:i] + seg.replace(old, new) + s[j:]


def main(src, dst):
    s = open(src, encoding="utf-8").read()
    if 'id="tfp-23"' in s:
        raise SystemExit("already patched")

    # ── header ──
    s = sub(s, 'Rev 78 &middot; 2026-10-18', 'Rev 79 &middot; 2026-10-20')
    s = sub(s, 'regression suite 41/41 &middot;', 'regression suite 42/42 &middot;')
    s = sub(s, '<b>Final processes: 4 fixes in the code; the first re-sweep reused pre-fix transients and runs again</b>',
            '<b>Final processes: re-sweep on the fixed physics complete (9,018 runs, 19 Oct); the figures on the other tabs are rebuilt from it next</b>')

    # ── Simulation pipeline: known limitations ──
    s = sub(s, 'Four of these limitations are fixed in the code (<b>Final processes</b>, Workbenches tab) and take effect when the re-sweep has run; until then they still apply to every number shown.',
            'Four of these limitations are fixed (<b>Final processes</b> FP-1 to FP-4, Workbenches tab), and the re-sweep on the fixed physics is complete (19 Oct: 9,018 runs, 0 errors, suite 42/42). The figures on this map&rsquo;s other tabs are rebuilt from it in FP-6; until then they are the pre-fix values.')
    for k in ("FP-1", "FP-3", "FP-2", "FP-4"):
        s = sub(s, f'<td>{k} &middot; awaiting re-sweep</td>', f'<td>{k} &middot; in the runs; figures rebuilt in FP-6</td>')
    s = sub(s, 'so every inverter minimum is re-derived.</td>',
            'so every inverter minimum is re-derived: NuScale at 6&ndash;8 halls 25&nbsp;MW (with the 25&nbsp;MW fast layer), BWRX-300 at 11 halls 400&nbsp;MW, the rest unchanged.</td>')

    # ── Scenarios & studies: regression gate ──
    s = sub(s, '<h3>The regression gate &mdash; 26 checks</h3>', '<h3>The regression gate &mdash; 42 checks</h3>')
    s = sub(s, '<b>26/26 PASS</b> on the current code.',
            '<b>42/42 PASS</b> on the current code and on the 9,018 records of the 19 Oct re-sweep.')
    G = lambda t: f'<tr><td colspan="3" style="background:rgba(57,208,216,.06);font-weight:600">{t}</td></tr>'
    R = lambda n, g, r: f'      <tr><td><code>{n}</code></td><td>{g}</td><td>{r}</td></tr>\n'
    rows = ('      ' + G('Network, stores and the code audit') + '\n'
            + R('feeder_sync', 'the MV feeder impedances held in only one of the two layers', '5 feeders matched in both layers; 7 transformers tap-consistent')
            + R('store_integrity', 'a record scored without ANDES, misnamed, or missing its architecture, size or configuration stamp', '9,018 live records: every one validated or a recorded collapse, every one stamped')
            + R('cache_fingerprint', 'a cached transient served to physics other than the one that computed it', 'fingerprint 1c847cb74c = published; an entry from other physics, or unstamped, is a miss')
            + R('uv_relay_all_sags', 'the GPU undervoltage element reading only the first sag', 'a short then a sustained sag trips at 10.5&nbsp;s, as required')
            + R('gpu_bus_label_sync', 'the 480&nbsp;VAC GPU bus labelled or scaled as 800&nbsp;VDC anywhere', '0 uses in the scorer, the dispatch and the dashboard')
            + R('rankings_complete', 'a ranking built from a combination missing a scenario, or a mixed store', 'missing, unknown, incomplete and mixed all refused')
            + R('driver_config_guard', 'a sweep run on anything but the published configuration', 'published accepted; every off-published setting refused')
            + R('ufls_pickup_sync', 'the two UFLS models drifting apart', 'pickups 59.3 / 58.5&nbsp;Hz in four places; shed sizes aligned')
            + R('audit_low_guards', 'five low-severity audit defects returning', 'all five hold')
            + R('c1_freq_placement', 'the transient landing on the wrong minute, or its residual on another', 'S2 and S7a: worst step at the event minute; minimum equals the ANDES nadir')
            + '      ' + G('Final processes') + '\n'
            + R('upstream_z_sync', 'the main transformer and GSU held differently in the two layers', 'L_MV x&nbsp;0.1874&nbsp;pu in both; OFF restores the placeholders')
            + R('oltc_holds_mv', 'a tap changer that does not hold the 34.5&nbsp;kV bus', 'bus 4 at 1.00&nbsp;pu; tap pinned at neutral leaves 0.967 (falsification)')
            + R('fs_settle_continuous', 'a settling score that jumps a whole minute at the threshold', '0.2&nbsp;mHz across moves it 2.8008 &rarr; 2.7960 (was 2.80 &rarr; 2.40)')
            + R('freq_envelope_both', 'a dip and an overshoot in one minute losing the smaller', 'the 59.864&nbsp;Hz dip is scored (was read as 60.000)')
            + R('gfm_current_limit_in_loop', 'a grid-forming unit passing on power while its current exceeds 1.2&nbsp;pu', '250&nbsp;MW unlimited carries 1.217&nbsp;pu; REGF1L holds it (15.7&nbsp;ms at the limit)')
            + R('gfm_limit_not_held', 'a current limit that fails without a verdict', 'a run-away current is charged as an overcurrent trip; a held one is not'))
    i = s.index('<td><code>tie_credit_arch</code>')
    j = s.index('</tr>', i) + len('</tr>\n')
    s = s[:j] + rows + s[j:]

    # ── Final processes workbench ──
    anchor = ('<div class="card" style="border-color:var(--relay);border-left-width:4px;margin-bottom:12px">\n'
              '    <b style="color:var(--relay)">18 Oct (Rev 78)')
    banner = f'''<div class="card" style="border-color:var(--bess);border-left-width:4px;margin-bottom:12px">
    <b style="color:var(--bess)">19 Oct (Rev 79) &mdash; the corrected re-sweep is complete and accepted: 9,018 runs on the fixed physics, 0 errors, suite 42/42.</b>
    <p class="note" style="margin:6px 0 8px"><b>Run:</b> the 8-hall sweep and both arms by 21:44 on 18 Oct; the ten catalogue stores by 02:50; the twelve grid-forming stores by 14:26; post-sweep suite 14:49. The 6&ndash;8-hall grid-forming stores in architecture A took 3&ndash;3.5&nbsp;h each, almost all of it NuScale with no fast layer, whose island runs take 2&ndash;3.5&nbsp;h before diverging. <b>Cache fix verified (FP-21):</b> 2,773 transient windows computed after the reset (112 in the discarded pass), every one stamped <code>1c847cb74c</code>; the 490 older, unstamped entries were never read.</p>
    <p class="note" style="margin:0 0 8px"><b>Against the discarded pass:</b> the 8-hall stores move 3 verdicts each and +0.1&ndash;0.2 points; 6&ndash;10 halls within &plusmn;0.4. <b>11 halls is where the network and current-limit fixes bite:</b> 51 verdicts flip in architecture A (mean 60.0 &rarr; 56.7) and 42 in B (51.6 &rarr; 48.2); the grid-forming stores at 9&ndash;11 halls lose 2&ndash;6 points. The dispatch-side fixes, already in the first pass, carried most of the change; the ANDES-side ones bite only where the island is weakest &mdash; the largest campus and the smallest inverter or fast layer.</p>
    <p class="note" style="margin:0"><b>Three findings.</b> <b>F-1:</b> at 11 halls, NuScale with the 24&nbsp;MW supercapacitor collapses on S6, S7a and S7b with every one of the nine bulk-storage options, in both architectures &mdash; set by the fast layer and the network, not energy; the 42.5&nbsp;MW flywheel and the 66.5&nbsp;MW hybrid survive. <b>F-2:</b> NuScale&rsquo;s grid-forming minimum with no fast layer passes its ladder but collapses on the scenarios of record at every size (25&nbsp;MW at 6&ndash;8 halls, 50&nbsp;MW at 9&ndash;11). <b>F-3:</b> BWRX-300&rsquo;s 350&nbsp;MW at 10 halls collapses on S7b with every fast layer (about 75 &rarr; 0). F-2 and F-3 are FP-23, a decision before FP-6. Record: {REC}.</p>
  </div>

  '''
    s = sub(s, anchor, banner + anchor)
    s = sub(s, '<div class="stat"><div class="big" style="color:var(--bess)">4</div><span><b>fixed in the code</b>, awaiting the re-sweep: FP-1 &ndash; FP-4</span></div>',
            '<div class="stat"><div class="big" style="color:var(--bess)">4</div><span><b>fixed and in the runs</b>: FP-1 &ndash; FP-4, re-sweep complete 19 Oct</span></div>')
    s = sub(s, '<div class="stat"><div class="big">9,018</div><span>runs in the re-sweep (25 stores). <b>First pass discarded</b> (pre-fix transients reused); to run again. The 18-point inverter ladder is done</span></div>',
            '<div class="stat"><div class="big">9,018</div><span>runs in the re-sweep of record (25 stores), complete 19 Oct: 0 errors, suite 42/42, 2,773 transients computed fresh</span></div>')
    for rid in ("tfp-1", "tfp-2", "tfp-4"):
        s = in_row(s, rid, '<span class="pill p-warn">code done &middot; re-sweep</span>', '<span class="pill p-ok">in the runs</span>')
    s = in_row(s, "tfp-3", '<span class="pill p-warn">code done &middot; ladders done &middot; re-sweep</span>', '<span class="pill p-ok">in the runs</span>')
    s = in_row(s, "tfp-5", '<span class="pill p-bad">re-run required</span>', '<span class="pill p-ok">done 19 Oct</span>')
    s = in_row(s, "tfp-5", 'Record: <code>Track A/FP_resweep_20261018.md</code>.</span></td>',
               'Record: <code>Track A/FP_resweep_20261018.md</code>.</span> <span class="note" style="margin:0"><b>Second pass, 18&ndash;19 Oct: complete and accepted as the sweep of record</b> &mdash; 9,018 records, 0 errors, suite 42/42. Record: ' + REC + '.</span></td>')
    s = in_row(s, "tfp-21", '<span class="pill p-warn">code done &middot; suite pending</span>', '<span class="pill p-ok">verified 19 Oct</span>')
    s = in_row(s, "tfp-21", 'the re-sweep computed on fresh windows.</span>',
               'the re-sweep computed on fresh windows.</span> <span class="note" style="margin:0"><b>Verified 19 Oct:</b> 2,773 windows written after the reset, all stamped <code>1c847cb74c</code>; the 490 older, unstamped entries were never read.</span>')
    s = in_row(s, "tfp-22", '<span class="pill p-warn">code done &middot; suite pending</span>', '<span class="pill p-ok">done 19 Oct</span>')
    fp23 = ('\n      <tr id="tfp-23"><td><b>FP-23</b></td><td><b>Grid-forming minima that pass their ladder but not the scenarios</b> &mdash; <i>found in FP-5</i>. '
            'The minimum inverter is found on a sizing ladder (one scenario at a time); the scenarios of record then run it against everything. With the current limit in the loop, '
            '<b>NuScale with no fast layer collapses on the scenarios of record at every size</b> (25&nbsp;MW at 6&ndash;8 halls on S3/S6; 50&nbsp;MW at 9&ndash;11 halls on S6, S7a and S7b), '
            'and <b>BWRX-300&rsquo;s 350&nbsp;MW at 10 halls collapses on S7b</b> with every fast layer. Two answers: publish them as minima that need a fast layer (NuScale) or fail one scenario (BWRX-300 at 10 halls), '
            'or run the prepared design-value study (<code>G5_DESIGN_MW</code> in <code>g5_gfm.py</code>), which sizes them to pass the scenarios into separate <code>_design</code> stores and leaves the stores of record untouched. '
            '<span class="note" style="margin:0">Exit: the decision recorded, and the Track&nbsp;G sizing page built on it.</span></td><td><span class="pill p-warn">decision</span></td></tr>')
    i = s.index('id="tfp-22"')
    j = s.index('</tr>', i) + len('</tr>')
    s = s[:j] + fp23 + s[j:]
    s = in_row(s, "tfp-6", '<span class="pill p-def">after FP-5</span>', '<span class="pill p-warn">next &middot; after FP-23</span>')
    s = in_row(s, "tfp-6", 'Exit: no page older than the stores.',
               'Exit: no page older than the stores. At 11 halls it carries F-1: NuScale with the 24&nbsp;MW supercapacitor collapses, so its fast-layer minimum there is above 24&nbsp;MW.')
    s = in_row(s, "tfp-7", '<span class="pill p-def">after FP-5</span>', '<span class="pill p-def">ready</span>')

    # ── Open questions ──
    s = cut_row(s, '<td><b>A4-d</b></td>')
    s = sub(s, '<tr><td><b>D-q2</b></td>',
            '<tr><td><b>FP-23</b></td>\n'
            '        <td><b>Do the published grid-forming minima stand, or are they replaced by design values?</b> With the current limit in the simulation, NuScale&rsquo;s minimum inverter with no fast layer passes its sizing ladder but collapses on the scenarios of record at every campus size (25&nbsp;MW at 6&ndash;8 halls, 50&nbsp;MW at 9&ndash;11), and BWRX-300&rsquo;s 350&nbsp;MW at 10 halls collapses on S7b. A prepared design-value study (<code>G5_DESIGN_MW</code>) would size them to pass, in separate stores. Record: ' + REC + '.</td>\n'
            '        <td>The Track&nbsp;G sizing page and the rebuild of every figure from the re-sweep (FP-6)</td>\n'
            '        <td><span class="pill p-warn">decision</span></td></tr>\n'
            '      <tr><td><b>D-q2</b></td>')
    s = cut_row(s, '<tr><td>Main-transformer impedance in ANDES</td>')

    # ── Status & next ──
    s = sub(s, '<div class="stat"><div class="big" style="color:var(--bess)">26 / 26</div>',
            '<div class="stat"><div class="big" style="color:var(--bess)">42 / 42</div>')
    s = sub(s, '<div class="big">Week 8 / 14</div><span>Fall 2026, week 1 = 24 Aug</span>', '<div class="big">Week 9 / 14</div><span>Fall 2026, week 1 = 24 Aug</span>')
    a = s.index('<h3>Next</h3>')
    b = s.index('</table>', a)
    blk = s[a:b]
    old = re.findall(r'<tr><td><b>(\d)</b></td><td>(.*?)</td></tr>', blk)
    if [n for n, _ in old] != ['1', '2', '3', '4', '5'] or 'Reconcile the suite count' not in old[4][1]:
        raise SystemExit("Next table not as expected")
    new_items = [
        '<b>Decide FP-23</b> &mdash; publish the grid-forming minima as they stand, or run the design-value study first (NuScale with no fast layer at every size; BWRX-300 at 10 halls).',
        '<b>FP-6: rebuild every figure from the re-sweep</b> &mdash; dashboards, CSVs, Track&nbsp;G sizing and economics, Conclusions, plot plans, the final dashboard and this map; old against new for every verdict that moved.',
        '<b>FP-7 and FP-8 on the new runs</b> &mdash; fault, critical clearing time and N-1 on the 0.187&nbsp;pu main transformer; the battery-floor bound.',
    ] + [t for _, t in old[:4]]
    rows = ''.join(f'      <tr><td><b>{k}</b></td><td>{t}</td></tr>\n' for k, t in enumerate(new_items, 1))
    first = blk.index('<tr><td><b>1</b>')
    head = blk[:first]
    s = s[:a] + head + rows.lstrip(' ') .rstrip('\n') + '\n    ' + s[b:]
    for li in ('<li>The adopted main-transformer impedance (0.19&nbsp;pu) in the ANDES network.</li>',
               '<li>A continuous settling-frequency score (A4-d) and the re-sweep it needs.</li>'):
        i = s.index(li)
        a2 = s.rindex('\n', 0, i)
        s = s[:a2] + s[i + len(li):]

    # ── Change log ──
    s = sub(s, '<tr><td><b>Rev 78</b><br>18 Oct 2026</td>',
            '<tr><td><b>Rev 79</b><br>20 Oct 2026</td><td><b>The corrected re-sweep on the map.</b> FP-5 done: 9,018 runs on the fixed physics, 0 errors, suite 42/42, '
            '2,773 transients computed fresh (FP-21 verified). FP-1 to FP-4 and FP-22 now &ldquo;in the runs&rdquo;. Against the discarded pass the change concentrates at 11 halls '
            '(51 / 42 verdicts flip in A / B). New <b>FP-23</b>, also on Open questions: NuScale&rsquo;s grid-forming minimum with no fast layer collapses on the scenarios of record at '
            'every size, and BWRX-300&rsquo;s 350&nbsp;MW at 10 halls on S7b &mdash; publish as minima or run the design-value study. F-1: at 11 halls NuScale with the 24&nbsp;MW '
            'supercapacitor collapses, carried into FP-6. <b>Closed:</b> A4-d (the continuous settling score is in the runs) and the main-transformer study (in the runs); the '
            'suite count is reconciled at 42. Regression gate on Scenarios &amp; studies lists all 42 checks; Status &amp; next, header and known limitations brought level. '
            '<b>The figures on the other tabs are still the pre-fix values until FP-6.</b> Record: ' + REC + '.</td></tr>\n'
            '      <tr><td><b>Rev 78</b><br>18 Oct 2026</td>')

    open(dst, "w", encoding="utf-8", newline="").write(s)
    print("wrote", dst, len(s))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
