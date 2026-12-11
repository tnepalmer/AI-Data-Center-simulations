"""Rev 85 -- FP-24 (grid-forming minima and stores on the batch-2 physics) and FP-25 (fault study on
the rectifier load) closed; the provisional labels removed; Final processes workbench 0 open."""
import json, sys, re
D = '/home/claude/map85/Track A/'
s = open(D + 'project_map_Rev84.html', encoding='utf-8').read()
COST = json.load(open('/home/claude/map85/cost_rows.json')) if len(sys.argv) > 1 else None


def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        print('MATCH', n, '::', old[:200]); sys.exit(1)
    s = s.replace(old, new)


def row_replace(first_cell, new_row):
    global s
    key = '<tr><td><b>%s</b></td>' % first_cell
    assert s.count(key) == 1, (key, s.count(key))
    i = s.index(key); j = s.index('</tr>', i) + 5
    s = s[:i] + new_row + s[j:]


PROV = ' <span style="opacity:.75">(provisional &mdash; FP-24)</span>'

# ---------------- header ----------------
rep('Rev 84 &middot; 2026-10-23 &middot;', 'Rev 85 &middot; 2026-10-23 &middot;')
rep('run end-to-end in ANDES&nbsp;1.10.1.<br>',
    'run end-to-end in ANDES (2.0.0 on the PC that runs the sweeps; the fault study cross-checked on 1.10.1, identical to 1&nbsp;mHz).<br>')
rep('<b>Every figure on this map is from the batch-2 re-sweep (9,018 records, 22&ndash;23 Oct: FP-9 to FP-19 in the physics); grid-forming inverter sizes provisional until FP-24</b>',
    '<b>Every figure on this map is from the batch-2 re-sweep (9,018 records, 22&ndash;23 Oct: FP-9 to FP-19 in the physics; grid-forming sizes re-derived on it, FP-24)</b>')

# ---------------- known limitations ----------------
rep(' Every figure on the other tabs is computed from it. <b>One exception:</b> the grid-forming inverter sizes are still the 17 Oct ladders, so the 1,080 grid-forming records are provisional until FP-24 re-derives them (Workbenches tab, Final processes).</p>',
    ' The grid-forming inverter sizes were re-derived on it and the 1,080 grid-forming runs re-run at them (FP-24). Every figure on the other tabs is computed from it.</p>')
rep('the tightest headroom is 10.6&times; (to be repeated after FP-24).</td>', 'the tightest headroom is 13.8&times;.</td>')
row_replace('Grid-forming current limit was a verdict',
    '<tr><td><b>Grid-forming current limit was a verdict</b></td><td>ANDES&rsquo;s REGF1 does not limit current; the published results applied 1.2&nbsp;pu to output power after the run. <b>Fixed in the code:</b> a current-limited model (REGF1L) with the limit inside the simulation &mdash; stricter, because reactive current counts and an undersized former collapses the island instead of failing a check &mdash; and every inverter minimum is derived with it (Track&nbsp;G).</td><td>FP-3 &middot; fixed, in every figure</td></tr>')
row_replace('Load model in the fault study',
    '<tr><td><b>Load model in the fault study</b></td><td>The fault study runs on the sweep&rsquo;s own rectifier load (FP-25). Where the solver stops, it stops on the converters&rsquo; discrete low- and high-voltage logic (REECA1 dip flag at 0.8 / 1.2&nbsp;pu, REGCA1 high-voltage limit at 1.2&nbsp;pu), not on a runaway island; every such stop is classified, and none shows instability. Cases beyond about 24 cycles stop at the 1.2&nbsp;pu thresholds and are left unresolved; they lie past the overvoltage and UFLS limits. The grid-forming inverter&rsquo;s fault response, and the 25&nbsp;ms reactive-current overvoltage spike after Natrium&rsquo;s clearing, are beyond the generic converter models: EMT on the vendor&rsquo;s model.</td><td>FP-7, FP-25 &middot; stated</td></tr>')

# ---------------- Scenarios & studies ----------------
rep('without one Natrium&rsquo;s nadir misses 59.3&nbsp;Hz by 12&ndash;21&nbsp;mHz at 6&ndash;10 halls (22 at 11), and only 6 of 36 configurations avoid FAIL' + PROV + '.',
    'without one Natrium&rsquo;s nadir misses 59.3&nbsp;Hz by 12&ndash;21&nbsp;mHz at 6&ndash;10 halls (22 at 11), and only 6 of 36 configurations avoid FAIL. No grid-forming island collapses in any scenario at any size.')
rep('and <b>0.896&nbsp;pu</b> with a grid-forming inverter (BWRX-300 islanded, S7a, 11 halls' + PROV + ').',
    'and <b>0.916&nbsp;pu</b> with a grid-forming inverter (BWRX-300 islanded, S7a, 11 halls).')
a = s.index('These figures are on constant-impedance load. On the sweep&rsquo;s own rectifier load (FP-12)')
b = s.index('</td>', a)
s = s[:a] + ('These figures are on constant-impedance load. <b>On the sweep&rsquo;s own rectifier load (FP-25)</b> nothing loses stability up to 18 cycles on either network, and up to 24 on the real bank (Natrium 36); NuScale and BWRX-300 islanded stay off UFLS to 15 cycles. The binding limit moves to <b>post-clearing overvoltage</b>: the AVR forces the field during the fault and the voltage overshoots after it, reaching 1.06 / 1.10 / 1.12&nbsp;pu on the GPU bus at 6 / 12 / 15 cycles &mdash; above 1.10&nbsp;pu for 0.95&nbsp;s at 15, outside the ITIC envelope. Longer clearings drive the island to the converters&rsquo; 1.2&nbsp;pu thresholds, where the model stops (unresolved, not unstable). '
             'The two converter forms (dip logic on and off) agree within 33&nbsp;mHz, median 6.') + s[b:]
rep('<code>fp7_studies.py</code>, <code>Track A/FP7_fault_n1_20261021.md</code>, <code>Track A/FP7_FP2/</code></td>',
    '<code>fp7_studies.py</code>, <code>fp25_cct.py</code>, <code>Track A/FP7_fault_n1_20261021.md</code>, <code>Track A/FP25_fault_rectifier_load_20261023.md</code></td>')
rep('<b>57 of 1,116</b> configurations pass every scenario: 46 NuScale at 6 halls, and otherwise only Natrium grid-parallel with a grid-forming inverter (11, at 6&ndash;10 halls).',
    '<b>57 of 1,116</b> configurations pass every scenario: 46 NuScale at 6 halls, and otherwise only Natrium grid-parallel with a grid-forming inverter (11, at 6&ndash;10 halls). Minimum inverter: NuScale 25&ndash;50&nbsp;MW, Natrium 175&ndash;250, BWRX-300 200&ndash;350.')

# ---------------- Conclusions ----------------
rep('BWRX-300 gains <b>14&ndash;19 points</b> grid-parallel, Natrium <b>6&ndash;9</b> at 6&ndash;10 halls; NuScale scores 1&ndash;2 points lower on its small inverter than on its best catalogue battery.' + PROV + '</p>',
    'BWRX-300 gains <b>14&ndash;18 points</b> grid-parallel, Natrium <b>6&ndash;9</b> at 6&ndash;10 halls; NuScale scores 1&ndash;2 points lower on its small inverter than on its best catalogue battery.</p>')
rep('Natrium 250&rarr;175&nbsp;MW, BWRX-300 200&rarr;400&nbsp;MW &mdash; from the 17 Oct ladders, re-derived on the batch-2 physics in FP-24.</p>',
    'Natrium 250&rarr;175&nbsp;MW, BWRX-300 200&rarr;350&nbsp;MW at 6&ndash;10 halls and 300 at 11. At these sizes no grid-forming island collapses in any scenario.</p>')
rep('but the 2&nbsp;h battery reaches its floor and the dispatch sheds 102&ndash;202&nbsp;MWh at 6&ndash;10 halls. At 10&ndash;11 halls the island on the 350 / 400&nbsp;MW inverter holds on the scram, so S7b is DEGRADED or PASS there while S7a still FAILs' + PROV + '.',
    'but the 2&nbsp;h battery reaches its floor and the dispatch sheds 102&ndash;202&nbsp;MWh at 6&ndash;10 halls (93&ndash;97 at 11). The island holds on the scram at every size, so S7b is DEGRADED at 10&ndash;11 halls; S7a still FAILs.')
rep('(0.965 across every catalogue size; 0.896 on a grid-forming inverter at 11 halls, provisional)',
    '(0.965 across every catalogue size; 0.916 on a grid-forming inverter at 11 halls)')
rep('configurations passing every scenario: 1 / 2 / 5 / <b>7</b>' + PROV + '.', 'configurations passing every scenario: 1 / 2 / 5 / <b>7</b>.')
rep('Stability was not the limit on constant-impedance load; on the rectifier load it is not yet established (FP-25).</li>',
    'Stability is not the limit on either load model; on the sweep&rsquo;s rectifier load post-clearing overvoltage binds next, at about 12&ndash;15 cycles (FP-25).</li>\n'
    '      <li><b>Post-fault temporary overvoltage coordinated:</b> generator field forcing and its limiter, an overvoltage element (ANSI&nbsp;59) and the GPU power supplies&rsquo; tolerance. A 15-cycle islanded clearing holds the GPU bus above 1.10&nbsp;pu for about 1&nbsp;s, outside ITIC (FP-25).</li>')

# ---------------- Findings ----------------
rep('and <b>0.896&nbsp;pu</b> on a grid-forming inverter (BWRX-300 islanded, S7a, 11 halls; provisional), in every run that holds its island.',
    'and <b>0.916&nbsp;pu</b> on a grid-forming inverter (BWRX-300 islanded, S7a, 11 halls), in every run that holds its island.')
rep('BWRX-300 200 / 250 / 275 / 300 / 350 / 400&nbsp;MW at 6&ndash;11 halls; Natrium 250 / 225 / 225 / 200 / 200 / 175; NuScale 25&nbsp;MW at 6&ndash;8 halls and 50&nbsp;MW at 9&ndash;11, valid only with a fast layer. These are the 17 Oct ladders; FP-24 re-derives them on the batch-2 physics. BWRX-300&rsquo;s minima at 10&ndash;11 halls hold their island on both scram scenarios, and S7a still FAILs.',
    'BWRX-300 200 / 250 / 275 / 300 / 350 / 300&nbsp;MW at 6&ndash;11 halls; Natrium 250 / 225 / 225 / 200 / 200 / 175; NuScale 25&nbsp;MW at 6&ndash;8 halls and 50&nbsp;MW at 9&ndash;11. At these sizes no grid-forming island collapses in any scenario; without a fast layer NuScale still FAILs S7a at 6&ndash;8 and 11 halls (14&ndash;50&nbsp;mHz short of 59.3&nbsp;Hz), and BWRX-300 FAILs S7a at every size.')

# ---------------- What the tracks are ----------------
rep('Minimum inverter: NuScale 25&ndash;50&nbsp;MW; Natrium 175&ndash;250; BWRX-300 200&ndash;400.', 'Minimum inverter: NuScale 25&ndash;50&nbsp;MW; Natrium 175&ndash;250; BWRX-300 200&ndash;350.')

# ---------------- Future ideas: idea 10 ----------------
rep('And two design rules that fall out of it: <b>NuScale&rsquo;s inverter needs a fast layer</b>, and <b>the largest campus a single BWRX-300 can carry islanded through a scram</b> &mdash; 9 halls (about 267&nbsp;MW), if the BWRX-300 result holds up.</p>',
    'At the minimum sizes the island already holds in every scenario; what fails is S7a&rsquo;s first stage of UFLS. So the design value is <b>the rating that also keeps S7a off UFLS</b>, per reactor and size &mdash; or the proof that no rating does, because it is the 2&nbsp;h battery&rsquo;s energy and not the inverter that runs out.</p>')
rep('<p>The minimum inverter for every reactor and campus size, from the sizing ladders, and the 19 Oct runs showing where it is not enough: NuScale with no fast layer collapses at every size; BWRX-300&rsquo;s 350 and 400&nbsp;MW at 10 and 11 halls collapse on both scram scenarios with every fast layer. A design-value mode in <code>g5_gfm.py</code> steps a rating up into separate stores, leaving the stores of record untouched.</p>',
    '<p>The minimum inverter for every reactor and campus size, from the sizing ladders, re-run on the current physics with every grid-forming configuration: no island collapses; S7a FAILs for BWRX-300 at every size and for NuScale without a fast layer at 6&ndash;8 and 11 halls. A design-value mode in <code>g5_gfm.py</code> steps a rating up into separate stores, leaving the stores of record untouched.</p>')
rep('<p>First, a check of why the BWRX-300 ladder passes 350&nbsp;MW at 10 halls while the scenario runs collapse at the same rating &mdash; the two set up the scram differently somewhere (retained load, shed timing or starting state), and a modelling mismatch must not be hidden by a bigger number. Then the step-up runs: about a day or two of PC time for every failing case, half a day to a day for BWRX-300 alone.</p>',
    '<p>The step-up runs on the S7a failures, with the battery&rsquo;s energy tracked separately from the inverter&rsquo;s rating, so the answer says which one binds: about a day of PC time for BWRX-300 alone.</p>')

# ---------------- Code map ----------------
rep('      <tr><td><code>rectload.py</code></td>',
    '      <tr><td><code>fp25_cct.py</code></td><td>The fault study on the rectifier load, every solver stop classified (dip logic on and off), and the post-clearing overvoltage on the GPU bus (FP-25).</td><td><code>Track A/FP25/</code></td></tr>\n'
    '      <tr><td><code>rectload.py</code></td>')
rep('<td><code>fp_rebuild2.py</code></td><td>Every output rebuilt from the batch-2 stores, after a route check against the published pages (FP-24).</td>',
    '<td><code>fp_rebuild2.py</code> &middot; <code>fp_ladders.py</code></td><td>Every output rebuilt from the batch-2 stores, after a route check against the published pages; the inverter ladders, each rung stamped with the physics it ran on (FP-24).</td>')

# ---------------- Status & next ----------------
a = s.index('      <tr><td><b>1</b></td><td><b>FP-24: the grid-forming sizes on the batch-2 physics</b>')
b = s.index('      <tr><td><b>3</b></td><td><b>Track H scope</b>')
s = s[:a] + s[b:]
rep('<tr><td><b>3</b></td><td><b>Track H scope</b>', '<tr><td><b>1</b></td><td><b>Track H scope</b>')
rep('<tr><td><b>4</b></td><td><b>D-int</b>', '<tr><td><b>2</b></td><td><b>D-int</b>')
rep('<tr><td><b>5</b></td><td><b>Design basis on the dashboard</b>', '<tr><td><b>3</b></td><td><b>Design basis on the dashboard</b>')
rep('<tr><td><b>6</b></td><td><b>Re-run the MATLAB validation', '<tr><td><b>4</b></td><td><b>Re-run the MATLAB validation')
rep('      <li>An EMT study (PSCAD) of the grid-forming inverter&rsquo;s fault ride-through on the vendor&rsquo;s model.</li>',
    '      <li>An EMT study (PSCAD) on the vendors&rsquo; converter models: the grid-forming inverter&rsquo;s fault ride-through, the reactive-current overvoltage spike after a fault clears (Natrium, 1.22&nbsp;pu for 25&nbsp;ms), and the time-domain harmonics.</li>\n'
    '      <li>Which batch-2 change removed every grid-forming collapse and added the 11-hall catalogue collapses: one switch at a time on the affected cases.</li>')

# ---------------- Workbench ----------------
rep('<div class="big" style="color:var(--relay)">2 open</div><span>both found in the batch-2 re-sweep; <b>23 finished</b>, at the bottom</span>',
    '<div class="big" style="color:var(--bess)">0 open</div><span>every row finished; <b>25 finished</b></span>')
GREEN = ' style="background:rgba(63,185,80,.06)"'
FP24 = ('      <tr id="tfp-24"' + GREEN + '><td><b>FP-24</b></td><td><b>Grid-forming minima on the batch-2 physics &mdash; found in the re-sweep.</b> <code>fp_ladders.py</code> kept every rung it had run, keyed by reactor, size and MW but not by physics, so on 22 Oct it re-read the 17 Oct ladders in 28&nbsp;s and the 12 grid-forming stores ran at those sizes. '
        '<span class="note" style="margin:0"><b>Done 23 Oct.</b> Every rung is now stamped with its physics fingerprint and a rung from other physics is re-run. Ladders re-run on dd80bea525 (~55&nbsp;min): <b>17 of 18 minima unchanged; BWRX-300 at 11 halls 400 &rarr; 300&nbsp;MW.</b> '
        'The 12 stores re-run (1,080 records; the 17 unchanged points from the physics-keyed window cache): <b>56 records changed, all BWRX-300 at 11 halls</b>; every other grid-forming record identical. On these sizes <b>no grid-forming island collapses in any scenario</b> (11 did on the 20 Oct physics). Final regression 49/49; FP-8 repeated on the new stores (0 of 1,080 reach the 0.05 floor, tightest headroom 13.8&times;); '
        '<code>fp_rebuild2.py</code> rebuilt every output after its route check. Record: <code>Track A/FP_batch2_20261023.md</code>.</span></td><td><span class="pill p-ok">done 23 Oct</span></td></tr>\n')
FP25 = ('      <tr id="tfp-25"' + GREEN + '><td><b>FP-25</b></td><td><b>The fault study on the rectifier load &mdash; found in the batch-2 FP-7 re-run.</b> With PQR in place of constant impedance, several islanded fault cases stopped with a non-convergent solve, one on ANDES&nbsp;2.0.0 and not on 1.10.1. '
        '<span class="note" style="margin:0"><b>Done 23 Oct</b> (<code>fp25_cct.py</code>, 122 runs + 21 overvoltage runs). <b>Cause:</b> REECA1&rsquo;s voltage-dip flag (0.8 / 1.2&nbsp;pu) is a hard switch in the algebraic equations, and the Newton iteration flips it as the voltage crosses back at clearance; mismatches sit at buses 8 and 11; a finer step, honest Newton, more iterations, every Fault restore mode and a ramped clearing do not help; with the dip logic off the case solves. '
        '<b>Method:</b> every case run with the dip logic on and off (agreement within 33&nbsp;mHz, median 6); a stop counts as UNSTABLE only if the island is already running away after clearing. <b>Result:</b> nothing UNSTABLE; stable to 18 cycles everywhere and to 24 on the real bank (Natrium 36); later cases stop at the converters&rsquo; 1.2&nbsp;pu thresholds (unresolved). '
        '<b>New limit:</b> post-clearing overvoltage on the GPU bus, 1.10&nbsp;pu at 12 cycles, 1.12 for 0.95&nbsp;s at 15 (outside ITIC), then UFLS stage&nbsp;1 at 15&ndash;18. The &le;&nbsp;9-cycle requirement stands with ~3 cycles of margin. The PC runs ANDES&nbsp;2.0.0; every case that solves on both versions agrees to 1&nbsp;mHz. Record: <code>Track A/FP25_fault_rectifier_load_20261023.md</code>.</span></td><td><span class="pill p-ok">done 23 Oct</span></td></tr>\n')
a = s.index('      <tr><td colspan="3" style="color:var(--tx2);font-size:11px;text-transform:uppercase;letter-spacing:.05em;padding-top:12px"><b>Open &mdash; found in the batch-2 re-sweep</b></td></tr>')
b = s.index('      <tr><td colspan="3" style="color:var(--tx2);font-size:11px;text-transform:uppercase;letter-spacing:.05em;padding-top:12px"><b>Finished &mdash; at the bottom</b></td></tr>')
s = s[:a] + s[b:]
rep('<b>Finished &mdash; at the bottom</b>', '<b>Finished</b>')
k = s.index('<b>Finished</b></td></tr>', s.index('id="tfp"')); e = s.index('    </table>', k)
s = s[:e] + FP24 + FP25 + s[e:]
rep('To repeat on the FP-24 stores. Record:', 'Repeated 23 Oct on the batch-2 grid-forming stores: 0 of 1,080, tightest headroom 13.8&times; (NuScale&rsquo;s 50&nbsp;MW / 100&nbsp;MWh at 10 halls, S1), 24 at the 0.20 floor. Record:')

# ---------------- Cost table (from the rebuilt g5_econ.json) ----------------
if COST:
    for old, new in COST:
        rep(old, new)
    n = s.count('18&ndash;53/MWh')
    rep('18&ndash;53/MWh', '17&ndash;53/MWh', n)

# ---------------- Change log ----------------
ROW = ('      <tr><td><b>Rev 85</b><br>23 Oct 2026</td><td><b>FP-24 and FP-25 done; the Final processes workbench is closed (25 of 25).</b> '
       '<b>FP-24:</b> the inverter ladders now stamp each rung with the physics it ran on; re-run on the batch-2 physics, 17 of 18 minima are unchanged and BWRX-300 at 11 halls drops from 400 to 300&nbsp;MW. The 12 grid-forming stores re-run: 56 records changed, all BWRX-300 at 11 halls; no grid-forming island collapses in any scenario; final regression 49/49; every output rebuilt (<code>fp_rebuild2.py</code>). The provisional labels are removed; against the 20 Oct stores, 150 of 8,370 runs changed verdict in the final batch-2 set (<code>Track A/fp2_old_vs_new.json</code>), and the cost of BWRX-300 at 11 halls falls to $194&ndash;242/MWh (each added hall now cuts cost by $17&ndash;53/MWh). '
       '<b>FP-25:</b> the fault study on the rectifier load. The solver stops come from REECA1&rsquo;s voltage-dip switch; with each stop classified, nothing loses stability to 18 cycles (24 on the real bank, Natrium 36), and the binding limit becomes post-clearing overvoltage on the GPU bus (1.10&nbsp;pu at 12 cycles, outside ITIC at 15), ahead of UFLS (15&ndash;18). The &le;&nbsp;9-cycle requirement stands; a new requirement covers post-fault temporary overvoltage. '
       'The header now states ANDES&nbsp;2.0.0 on the PC (fault cases identical to 1&nbsp;mHz on 1.10.1). Future idea 10 rewritten: at the minima the island holds, so the open design value is the rating that keeps S7a off UFLS.</td></tr>\n')
rep('      <tr><td><b>Rev 84</b><br>23 Oct 2026</td>', ROW + '      <tr><td><b>Rev 84</b><br>23 Oct 2026</td>')

assert 'provisional &mdash; FP-24' not in s, 'a provisional label is left'
open(D + 'project_map_Rev85.html', 'w', encoding='utf-8').write(s)
print('ok', len(s))
