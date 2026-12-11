"""Rev 84 -- Final processes batch 1 and 2 on the map: FP-8 to FP-20 closed, every figure from the
batch-2 re-sweep (9,018 records, 22-23 Oct, physics dd80bea525), FP-7 re-run, FP-24 and FP-25 opened."""
import json, sys, re
D = '/home/claude/map84/Track A/'
s = open(D + 'project_map_Rev83.html', encoding='utf-8').read()
PL = json.load(open(D + 'fp2_scnplots.json'))['plots']


def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        print('MATCH', n, '::', old[:200]); sys.exit(1)
    s = s.replace(old, new)


def row_replace(first_cell, new_row):
    """Replace the whole <tr> whose first cell is <td><b>first_cell</b></td>."""
    global s
    key = '<tr><td><b>%s</b></td>' % first_cell
    assert s.count(key) == 1, (key, s.count(key))
    i = s.index(key); j = s.index('</tr>', i) + 5
    s = s[:i] + new_row + s[j:]


PROV = ' <span style="opacity:.75">(provisional &mdash; FP-24)</span>'

# ---------------- header ----------------
rep('Rev 83 &middot; 2026-10-21 &middot;', 'Rev 84 &middot; 2026-10-23 &middot;')
rep('regression suite 42/42 &middot; <b>Every figure on this map is from the re-sweep on the fixed physics (8,370 runs, 19 Oct; rebuilt 20 Oct, FP-6)</b>',
    'regression suite 49/49 &middot; <b>Every figure on this map is from the batch-2 re-sweep (9,018 records, 22&ndash;23 Oct: FP-9 to FP-19 in the physics); grid-forming inverter sizes provisional until FP-24</b>')

# ---------------- known limitations ----------------
rep('The results on this map are on the <b>fixed physics</b>. Four of these limitations are fixed (<b>Final processes</b> FP-1 to FP-4, Workbenches tab), the re-sweep is complete (19 Oct: 8,370 runs, 0 errors, suite 42/42), and every figure on the other tabs was rebuilt from it on 20 Oct (FP-6). Each open row is worked on the Final processes workbench.',
    'The results on this map are on the <b>batch-2 physics</b>: the four fixes of batch&nbsp;1 (FP-1 to FP-4) and the seven of batch&nbsp;2 (FP-9 to FP-13, FP-18, FP-19), re-swept 22&ndash;23 Oct (9,018 records, 0 errors, suite 49/49 before and after). Every figure on the other tabs is computed from it. <b>One exception:</b> the grid-forming inverter sizes are still the 17 Oct ladders, so the 1,080 grid-forming records are provisional until FP-24 re-derives them (Workbenches tab, Final processes).')
row_replace('One transient window per scenario',
    '<tr><td><b>One transient window per scenario</b></td><td>Fixed (FP-9). S1, the scenario with a second fast event of its own, now runs a second ANDES window at its 120-minute oscillation peak, and the worse of the two windows is scored. At 8 halls it costs NuScale and Natrium 0.2&ndash;0.4 points on S1; <b>at 11 halls the second window collapses the island in 48 configurations</b> (NuScale with the flywheel or both fast layers, Natrium with the supercapacitor alone).</td><td>FP-9 &middot; fixed, in every figure</td></tr>')
row_replace('Two layers, not co-iterated',
    '<tr><td><b>Two layers, not co-iterated</b></td><td>Fixed (FP-10). The relay operations ANDES finds are forced into the dispatch at the event minute and the scenario is run again until nothing changes. A second pass is needed wherever ANDES operates UFLS (S4 in every run, Natrium&rsquo;s S7a and S7b, two BWRX-300 S1 runs) and every run reaches a fixed point on it. Natrium&rsquo;s S7a gains about 2 points. The screening breakers still read 60&nbsp;s snapshots; fast protection is the ANDES relay model.</td><td>FP-10 &middot; fixed, in every figure</td></tr>')
row_replace('Battery floor inside the window',
    '<tr><td><b>Battery floor inside the window</b></td><td>The grid-forming model has no energy state inside the ANDES window. Shown not to matter: across 1,080 grid-forming runs the window could not reach the 0.05 floor in any; the tightest headroom is 10.6&times; (to be repeated after FP-24).</td><td>FP-8 &middot; non-binding</td></tr>')
row_replace('Load and cooling models',
    '<tr><td><b>Load and cooling models</b></td><td>Fixed. <b>Load (FP-12):</b> every load is a rectifier characteristic &mdash; constant power above about 0.7&nbsp;pu, falling smoothly to 0.6&nbsp;% of load at 0.05&nbsp;pu &mdash; in place of pure constant power, which has no solution at a faulted bus. <b>Cooling (FP-11):</b> two lags fitted to A1.3&rsquo;s 130&nbsp;s mean, 40&nbsp;% in 40&nbsp;s (pumps and fans) and 60&nbsp;% in 190&nbsp;s (plant), in both layers.</td><td>FP-11, FP-12 &middot; fixed, in every figure</td></tr>')
row_replace('Assumed inputs with no primary source',
    '<tr><td><b>Assumed inputs with no primary source</b></td><td>Carried as bands, with the verdicts each can move (FP-15, FP-16, computed before batch&nbsp;2). <b>S4 inrush</b> (+100&nbsp;MW over 30&nbsp;s): S4 FAILs for any inrush above &asymp;&nbsp;64&nbsp;MW (BWRX-300), 77 (NuScale) or 83 (Natrium) at 8 halls; the decay time does not matter. <b>BWRX-300 post-scram house load</b> (7&nbsp;MW, band 5&ndash;16): moves no verdict, at most 1.7 points. <b>Grid tie credit</b> c: Natrium&rsquo;s grid-parallel lead needs c&nbsp;&ge;&nbsp;0.15&ndash;0.70 depending on size, and every zero-fail design above 6 halls needs c&nbsp;&ge;&nbsp;0.20&ndash;0.35; every firm service studied is above 0.9 (PJM Interim NITS 0.908, band 0.48&ndash;0.995). <b>Reactor availability</b>: vendor projections, none of the three has run. <b>GSU impedance</b> 8&ndash;14&nbsp;%Z: the knife-edge for BWRX-300&rsquo;s catalogue S1. The OLTC timing does not matter (FP-14).</td><td>FP-15, 16 &middot; banded</td></tr>')
row_replace('Load model in the fault study',
    '<tr><td><b>Load model in the fault study</b></td><td>The fault study&rsquo;s critical clearing times are on constant-impedance load. On the sweep&rsquo;s own rectifier load (FP-12) several islanded fault cases stop with a non-convergent solve &mdash; Natrium on the real bank at the 6-cycle clearing instant, others 0.9&ndash;1.6&nbsp;s after clearing &mdash; and one case fails on one ANDES version and solves on another. These are solver failures, not shown losses of synchronism: <b>the critical clearing time on the rectifier load is not established</b> (FP-25). The &le;&nbsp;9-cycle protection requirement stands on the constant-impedance study, and every case that solves agrees with it. The grid-forming inverter&rsquo;s fault response is beyond the generic REGF1 model: EMT on the vendor&rsquo;s model.</td><td>FP-7, FP-25 &middot; open</td></tr>')
row_replace('Out of scope',
    '<tr><td><b>Resynchronisation after an island</b></td><td>Fixed (FP-18). Reconnection waits for a sync check at the tie (|&Delta;f|&nbsp;&le;&nbsp;0.1&nbsp;Hz, |&Delta;V|&nbsp;&le;&nbsp;0.03&nbsp;pu). At 8 halls every S7a reconnection closes at its scheduled minute except BWRX-300&rsquo;s, held up to 3&nbsp;min.</td><td>FP-18 &middot; fixed, in every figure</td></tr>\n'
    '      <tr><td><b>Storage step-up transformer</b></td><td>Fixed (FP-19). Each storage plant connects through its own step-up transformer, 6&nbsp;%Z on its MVA (MW&nbsp;/&nbsp;0.95), as FP-1 does for the main transformer and the GSUs. In the samples it moves the 8-hall frequency figures by &le;&nbsp;9&nbsp;mHz.</td><td>FP-19 &middot; fixed, in every figure</td></tr>\n'
    '      <tr><td><b>Out of scope</b></td><td>Short-circuit coordination (TCC), arc flash, ground fault and relay setting sheets (FP-17, decided 21 Oct: the inputs a protection engineer needs are on record &mdash; the A2.7 one-line, the FP-1 impedances, the 32.8&nbsp;kA MV fault duty, FP-7&rsquo;s clearing limit); harmonics in the time domain (FP-20; studied in the frequency domain, A8). Both need EMT or protection software; the time-domain harmonics and the inverter&rsquo;s fault ride-through would share one EMT model.</td><td>FP-17, 20</td></tr>')
row_replace('Stored traces',
    '<tr><td><b>Stored traces</b></td><td>Fixed (FP-13). Each record keeps a native-rate window &plusmn;6&nbsp;s around the nadir and the peak, and the oscillation frequency measured from it (8 halls): <b>0.19&ndash;0.26&nbsp;Hz</b> in S1, 0.29&ndash;0.34 in S2, 0.37&ndash;0.38 in S4, 0.22&ndash;0.25 in S5, and <b>0.12&ndash;0.13 and 0.67&ndash;0.68&nbsp;Hz</b> after a scram.</td><td>FP-13 &middot; fixed, in every record</td></tr>')

# ---------------- Scenarios & studies ----------------
rep('without one Natrium&rsquo;s nadir misses 59.3&nbsp;Hz by 11&ndash;20&nbsp;mHz at 6&ndash;10 halls (58 at 11), and only 2 of 36 configurations avoid FAIL.',
    'without one Natrium&rsquo;s nadir misses 59.3&nbsp;Hz by 12&ndash;21&nbsp;mHz at 6&ndash;10 halls (22 at 11), and only 6 of 36 configurations avoid FAIL' + PROV + '.')
rep('<td>Worst bus voltage at any instant of any traced run that holds its island: <b>0.966&nbsp;pu</b> at 8 halls, <b>0.929&nbsp;pu</b> across every size (BWRX-300 islanded with its inverter, S7a, 9 halls).',
    '<td>Worst bus voltage at any instant of any traced run that holds its island: <b>0.966&nbsp;pu</b> at 8 halls, <b>0.965&nbsp;pu</b> across every catalogue size, and <b>0.896&nbsp;pu</b> with a grid-forming inverter (BWRX-300 islanded, S7a, 11 halls' + PROV + ').')
rep('<b>56 of 1,116</b> configurations pass every scenario: 46 NuScale at 6 halls, and above that only Natrium grid-parallel with a grid-forming inverter.',
    '<b>57 of 1,116</b> configurations pass every scenario: 46 NuScale at 6 halls, and otherwise only Natrium grid-parallel with a grid-forming inverter (11, at 6&ndash;10 halls).')
# S8 and N-1 (FP-7 re-run on batch 2)
rep('Loads are constant impedance for this study only: constant power has no solution at a 0.05&nbsp;pu bus.</td><td><code>fp7_studies.py</code>, <code>Track A/FP7_fault_n1_20261021.md</code></td>',
    'These figures are on constant-impedance load. On the sweep&rsquo;s own rectifier load (FP-12) every case that solves stays synchronous with a wider UFLS-free window &mdash; on the real bank NuScale holds 59.37&nbsp;Hz at 15 cycles and BWRX-300 59.30 &mdash; but several islanded cases stop with a non-convergent solve (Natrium on the real bank at the 6-cycle clearing instant), so the critical clearing time on that load is not established (FP-25).</td><td><code>fp7_studies.py</code>, <code>Track A/FP7_fault_n1_20261021.md</code>, <code>Track A/FP7_FP2/</code></td>')
rep('The transformer moves every nadir by &le;&nbsp;15&nbsp;mHz.</td><td><code>fp7_studies.py</code></td>',
    'The transformer moves every nadir by &le;&nbsp;17&nbsp;mHz.</td><td><code>fp7_studies.py</code>, <code>Track A/FP7_FP2/</code></td>')
rep('but trips stage&nbsp;1 with its battery out (59.22)', 'but trips stage&nbsp;1 with its battery out (59.23)')
rep('adds <b>stage&nbsp;2</b> (58.33&ndash;58.37)', 'adds <b>stage&nbsp;2</b> (58.34&ndash;58.36)')
rep('it holds with the fast layer out (+20&nbsp;mHz)', 'it holds with the fast layer out (+13&nbsp;mHz)')

# ---------------- The 8 scenarios: at a glance ----------------
rep('<td><span class="pill p-warn">DEGRADED</span> all but 3; 3 BWRX-300 FAIL</td>',
    '<td><span class="pill p-warn">DEGRADED</span> all but 2; 2 BWRX-300 FAIL</td>')

# ---------------- The 8 scenarios: result lines ----------------
rep('<b>Result.</b> A: Natrium <b>72.2</b> &middot; NuScale <b>71.6</b> &middot; BWRX-300 <b>65.9</b>; DEGRADED in every configuration but three: <b>3 BWRX-300 configurations trip UFLS stage&nbsp;1</b> and FAIL (the 24&nbsp;MW supercapacitor on the three smallest fleets). B: 71.9 / 71.3 / 65.6 &mdash; islanded, each reactor loses about 0.3 points of grid voltage support.',
    '<b>Result.</b> A: Natrium <b>71.7</b> &middot; NuScale <b>71.3</b> &middot; BWRX-300 <b>67.1</b>; DEGRADED in every configuration but two: <b>2 BWRX-300 configurations trip UFLS stage&nbsp;1</b> and FAIL (the 24&nbsp;MW supercapacitor on two of the three smallest fleets). B: 71.4 / 71.1 / 66.8 &mdash; islanded, each reactor loses about 0.3 points of grid voltage support. The score takes the worse of two windows: the surge and its 120-minute oscillation peak (FP-9).')
rep('<b>Result.</b> PASS in every configuration, both architectures &mdash; A 83.0&ndash;83.8, B 82.8&ndash;83.5.',
    '<b>Result.</b> PASS in every configuration, both architectures &mdash; A 83.0&ndash;83.8, B 82.7&ndash;83.5.')
rep('so each run takes the 30-point protection penalty and FAILs (A 40.8&ndash;42.6, B 40.7&ndash;42.5).',
    'so each run takes the 30-point protection penalty and FAILs (A 41.2&ndash;42.7, B 41.2&ndash;42.6).')
rep('<b>Result.</b> A: Natrium <b>77.4</b> PASS (27/27) &middot; NuScale <b>76.6</b> PASS (27/27) &middot; BWRX-300 <b>73.5</b> (9 PASS, 18 DEGRADED); B: 77.0 / 76.2 / 73.3. Natrium leads by 0.8 points.',
    '<b>Result.</b> A: Natrium <b>77.4</b> PASS (27/27) &middot; NuScale <b>76.6</b> PASS (27/27) &middot; BWRX-300 <b>73.6</b> (9 PASS, 18 DEGRADED); B: 77.0 / 76.2 / 73.2. Natrium leads by 0.8 points.')
rep('<b>Result.</b> NuScale <b>73.5</b> DEGRADED &mdash; <b>clears with no UFLS at all</b> (nadir 59.39&ndash;59.55&nbsp;Hz). Natrium <b>40.3</b> FAIL &mdash; stage&nbsp;1 trips in 27/27 and stage&nbsp;2 in 15, and takes the 30-point penalty. BWRX-300 <b>0</b> &mdash; the island collapses in every run. B: 69.7 / 39.8 / 0.',
    '<b>Result.</b> NuScale <b>73.4</b> DEGRADED &mdash; <b>clears with no UFLS at all</b> (nadir 59.39&ndash;59.55&nbsp;Hz). Natrium <b>42.6</b> FAIL &mdash; stage&nbsp;1 trips in 27/27 and stage&nbsp;2 in 16, and takes the 30-point penalty. BWRX-300 <b>0</b> &mdash; the island collapses in every run. B: 69.8 / 42.0 / 0.')

# ---------------- The 8 scenarios: plots ----------------
i0 = s.index('<section class="pane" id="scn">'); i1 = s.index('</section>', i0)
sec = s[i0:i1]
for sid in ['S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'S7a', 'S7b']:
    a = sec.index('<!-- %s -->' % sid)
    b = sec.index('<div class="lens l-pl">', a)
    e = sec.index('</p></div>\n', b) + len('</p></div>\n')
    new = PL[sid].lstrip()
    assert new.startswith('<div class="lens l-pl">') and new.endswith('</p></div>\n')
    sec = sec[:b] + new + sec[e:]
s = s[:i0] + sec + s[i1:]
rep('Each reactor&rsquo;s best catalogue configuration, 8 halls, grid-parallel.',
    'Each reactor&rsquo;s best catalogue configuration, 8 halls, grid-parallel (combinations 12, 75 and 39; NuScale&rsquo;s combination 18 scores 0.02 points higher).', 8)

# ---------------- Conclusions ----------------
rep('<div class="big">56 of 1,116</div><span>configurations pass <b>every</b> scenario. 46 of them are NuScale at 6 halls. <b>Above 6 halls, all 7 that pass are Natrium grid-parallel with a grid-forming inverter</b></span>',
    '<div class="big">57 of 1,116</div><span>configurations pass <b>every</b> scenario. 46 of them are NuScale at 6 halls. <b>Above 6 halls, all 7 that pass are Natrium grid-parallel with a grid-forming inverter</b></span>')
rep('<div class="big">98.6&ndash;99.9&nbsp;%</div>', '<div class="big">94.6&ndash;99.9&nbsp;%</div>')
# C1
rep('the reactor explains <b>98.6&ndash;99.9&nbsp;%</b> of the variance in configuration score from 6 to 10 halls. Nine slow-storage fleets spanning +71&nbsp;% power and &minus;25&nbsp;% energy explain <b>under 1&nbsp;%</b>; the three fast layers under 0.5&nbsp;%.</p>',
    'the reactor explains <b>94.6&ndash;99.9&nbsp;%</b> of the variance in configuration score from 6 to 10 halls. Nine slow-storage fleets spanning +71&nbsp;% power and &minus;25&nbsp;% energy explain <b>under 1&nbsp;%</b>; the three fast layers under 0.5&nbsp;% at 6&ndash;9 halls and about 1&nbsp;% at 10.</p>')
rep('at 11 halls the reactor explains only <b>39&ndash;52&nbsp;%</b> and the <b>fast layer 25&ndash;30&nbsp;%</b>, because there the island is short of power in the first second (NuScale with the 24&nbsp;MW supercapacitor collapses on the scram); slow storage stays at 0.5&ndash;3&nbsp;%.</p>',
    'at 11 halls the reactor explains only <b>16&ndash;20&nbsp;%</b> and the <b>fast layer 64&ndash;68&nbsp;%</b>, because there the island is short of power in the first second: with the 24&nbsp;MW supercapacitor alone both NuScale and Natrium collapse on the scram, and S1&rsquo;s second window (FP-9) collapses NuScale even with the flywheel. Slow storage stays at 0.6&ndash;2&nbsp;%.</p>')
rep('Catalogue means, architecture A: NuScale <b>80.0 &rarr; 60.7</b>, Natrium <b>77.5 &rarr; 67.2</b>, BWRX-300 <b>58.6 &rarr; 46.6</b> from 6 to 11 halls.',
    'Catalogue means, architecture A: NuScale <b>79.9 &rarr; 56.8</b>, Natrium <b>77.5 &rarr; 58.2</b>, BWRX-300 <b>58.6 &rarr; 46.7</b> from 6 to 11 halls.')
# C2
rep('because Natrium&rsquo;s S7a misses the 59.3&nbsp;Hz stage-1 setting by 11&ndash;20&nbsp;mHz without one (6&ndash;10 halls). With an inverter installed, the fast-layer choice swings S7a by about <b>30 points</b> (Natrium, 8 halls: 37.8 with none against 67.9 with a flywheel).',
    'because Natrium&rsquo;s S7a misses the 59.3&nbsp;Hz stage-1 setting by 12&ndash;21&nbsp;mHz without one (6&ndash;10 halls). With an inverter installed, the fast-layer choice swings S7a by about <b>30 points</b> (Natrium, 8 halls: 39.5 with none against 68.0 with a flywheel).')
rep('BWRX-300 gains <b>11&ndash;15 points</b> grid-parallel, Natrium <b>6&ndash;9</b> at 6&ndash;10 halls; NuScale scores 1&ndash;3 points lower on its small inverter than on its best catalogue battery.</p>',
    'BWRX-300 gains <b>14&ndash;19 points</b> grid-parallel, Natrium <b>6&ndash;9</b> at 6&ndash;10 halls; NuScale scores 1&ndash;2 points lower on its small inverter than on its best catalogue battery.' + PROV + '</p>')
rep('Natrium 250&rarr;175&nbsp;MW, BWRX-300 200&rarr;400&nbsp;MW.</p>',
    'Natrium 250&rarr;175&nbsp;MW, BWRX-300 200&rarr;400&nbsp;MW &mdash; from the 17 Oct ladders, re-derived on the batch-2 physics in FP-24.</p>')
# C3
rep('The tie carries Natrium&rsquo;s 24&ndash;72&nbsp;h outage.',
    'The tie carries Natrium&rsquo;s 24&ndash;72&nbsp;h outage, and <b>the lead rests on it</b>: with no tie credit nothing above 6 halls passes every scenario and NuScale leads at every size. Natrium leads from a credit of about 0.15&ndash;0.45 at 7&ndash;10 halls (0.70 at 6), far below every firm service studied (FP-16).')
# C4
rep('but the 2&nbsp;h battery reaches its floor and the dispatch sheds 114&ndash;251&nbsp;MWh. At 10&ndash;11 halls the minimum inverter&rsquo;s island collapses on the scram, so S7b is lost as well.',
    'but the 2&nbsp;h battery reaches its floor and the dispatch sheds 102&ndash;202&nbsp;MWh at 6&ndash;10 halls. At 10&ndash;11 halls the island on the 350 / 400&nbsp;MW inverter holds on the scram, so S7b is DEGRADED or PASS there while S7a still FAILs' + PROV + '.')
# C5
rep('Across every size the catalogue fails it 100&nbsp;% for BWRX-300, 87&nbsp;% for NuScale and 83&nbsp;% for Natrium.',
    'Across every size the catalogue fails it 100&nbsp;% for BWRX-300, 87&nbsp;% for NuScale and 83&nbsp;% for Natrium. The verdict holds for any inrush above about 64&ndash;83&nbsp;MW at 8 halls (FP-15), so the staggered power-on requirement is a number: no single re-energisation block above about 60&nbsp;MW.')
# C6 table
rep('''          <tr><td>BWRX-300 10 halls, A</td><td>S7a, S7b</td><td>213&ndash;267</td></tr>
          <tr><td>BWRX-300 11 halls, A</td><td>S7a, S7b</td><td>198&ndash;247</td></tr>''',
    '''          <tr><td>BWRX-300 10 halls, A</td><td>S7a</td><td>213&ndash;267</td></tr>
          <tr><td>BWRX-300 11 halls, A</td><td>S7a</td><td>198&ndash;247</td></tr>''')
# C8
rep('The job drain (S6) passes in 63 of 81, and the training surge (S1) is degraded everywhere and trips in 3 of 81.',
    'The job drain (S6) passes in 63 of 81, and the training surge (S1) is degraded everywhere and trips in 2 of 81.')
rep('The worst bus voltage at any instant of any traced transient that holds its island is <b>0.966&nbsp;pu</b> at 8 halls (0.929 across every size), so GPU rectifier ride-through is not a concern.</p>',
    'The worst bus voltage at any instant of any traced transient that holds its island is <b>0.966&nbsp;pu</b> at 8 halls (0.965 across every catalogue size; 0.896 on a grid-forming inverter at 11 halls, provisional), far above the GPU&rsquo;s 0.70&nbsp;pu undervoltage pickup, so GPU rectifier ride-through is not a concern.</p>')
rep('Verdict counts at 8 halls: <b>360 PASS / 123 DEGRADED / 165 FAIL</b>.', 'Verdict counts at 8 halls: <b>360 PASS / 124 DEGRADED / 164 FAIL</b>.')
# C9
rep('the <b>flywheel scores best in 199 (61&nbsp;%)</b>, both together in 125, the supercapacitor alone in none.</p>',
    'the <b>flywheel scores best in 204 (63&nbsp;%)</b>, both together in 99, the supercapacitor alone in 21.</p>')
rep('The median gap between the best and worst of the three is <b>0.4 points</b>; the mean is 2.9 and the largest 34.1, from the few sets where the supercapacitor alone FAILs the scram. Average scores: both 65.0, flywheel 64.9, supercapacitor 62.2 &mdash; against a 19-point spread between reactors.</p>',
    'The median gap between the best and worst of the three is <b>0.45 points</b>; the mean is 4.3 and the largest 30.9, from the sets where the supercapacitor alone collapses or FAILs the scram. Average scores: both 64.9, flywheel 64.8, supercapacitor 60.9 &mdash; against a 19-point spread between reactors.</p>')
rep('''          <tr><td>S1 nadir, Hz</td><td>59.405</td><td>59.427</td><td><b>59.454</b></td></tr>
          <tr><td>S4 nadir, Hz</td><td>58.937</td><td>58.965</td><td><b>58.985</b></td></tr>
          <tr><td>S7a nadir, Hz</td><td>58.954</td><td>59.037</td><td><b>59.082</b></td></tr>
          <tr><td>S6 peak deviation, Hz</td><td>0.84</td><td>0.78</td><td><b>0.71</b></td></tr>
          <tr><td>S1 score</td><td>59.8</td><td>61.7</td><td><b>63.7</b></td></tr>
          <tr><td>S6 score</td><td>66.6</td><td><b>75.1</b></td><td>74.0</td></tr>''',
    '''          <tr><td>S1 nadir, Hz</td><td>59.410</td><td>59.433</td><td><b>59.462</b></td></tr>
          <tr><td>S4 nadir, Hz</td><td>58.938</td><td>58.966</td><td><b>58.986</b></td></tr>
          <tr><td>S7a nadir, Hz</td><td>58.987</td><td>59.060</td><td><b>59.101</b></td></tr>
          <tr><td>S6 peak deviation, Hz</td><td>0.78</td><td>0.73</td><td><b>0.66</b></td></tr>
          <tr><td>S1 score</td><td>58.3</td><td>61.0</td><td><b>61.6</b></td></tr>
          <tr><td>S6 score</td><td>60.0</td><td>73.9</td><td><b>74.1</b></td></tr>''')
rep('in <b>S1</b> the supercapacitor alone FAILs 16 configurations that the flywheel holds (32 that both together hold), and in <b>S4</b> the flywheel keeps 12 NuScale configurations off UFLS, as does the pair. No configuration fails with the flywheel and holds with the supercapacitor alone. In <b>S7a</b> the choice changes 30 verdicts, most of them NuScale at 9 and 11 halls, where the campus is at or past three modules&rsquo; output and the supercapacitor alone FAILs (nadirs above exclude collapsed runs).',
    'in <b>S1</b> the supercapacitor alone FAILs 22 configurations that the flywheel holds (34 that both together hold), and in <b>S4</b> the flywheel keeps 12 NuScale configurations off UFLS, as does the pair. No configuration fails with the flywheel and holds with the supercapacitor alone. In <b>S7a</b> the choice changes 29 verdicts, all NuScale at 11 halls, where the campus is past three modules&rsquo; output and the supercapacitor alone FAILs (nadirs above exclude collapsed runs).')
rep('S7a avoids FAIL in 2 of 36 cases with no fast layer, 6 with the supercapacitor, 13 with the flywheel and <b>20 with both</b>; configurations passing every scenario: 1 / 1 / 5 / <b>7</b>.',
    'S7a avoids FAIL in 6 of 36 cases with no fast layer, 8 with the supercapacitor, 12 with the flywheel and <b>20 with both</b>; configurations passing every scenario: 1 / 2 / 5 / <b>7</b>' + PROV + '.')
# requirements
rep('Primary protection at the 34.5&nbsp;kV bus clearing in &le;&nbsp;9 cycles</b>: slower clearing operates UFLS when islanded (FP-7). Stability is not the limit.</li>',
    'Primary protection at the 34.5&nbsp;kV bus clearing in &le;&nbsp;9 cycles</b>: slower clearing operates UFLS when islanded (FP-7). Stability was not the limit on constant-impedance load; on the rectifier load it is not yet established (FP-25).</li>')

# ---------------- Findings ----------------
rep('<div class="big">360 / 123 / 165</div><span>PASS / DEGRADED / FAIL in the sweep of record. FAIL = 54 BWRX-300 island collapses + 111 runs charged a protection operation</span>',
    '<div class="big">360 / 124 / 164</div><span>PASS / DEGRADED / FAIL in the sweep of record. FAIL = 54 BWRX-300 island collapses + 110 runs charged a protection operation</span>')
rep('<div class="big">19.0 : 0.8 : 0.9</div>', '<div class="big">18.8 : 0.7 : 0.8</div>')
rep('<div class="big">56 of 1,116</div><span>configurations across all sizes', '<div class="big">57 of 1,116</div><span>configurations across all sizes')
rep('<b>NuScale 4&times;77 + 42.5&nbsp;MW flywheel + Megapack 48u &mdash; 76.28</b>, with TENER 64u and Na-ion 100u under the same pair within 0.01.',
    '<b>NuScale 4&times;77 + 42.5&nbsp;MW flywheel + TENER 64u &mdash; 76.27</b>, with Na-ion 100u equal and Megapack 48u 0.02 behind.')
rep('<b>NuScale 75.96 &middot; Natrium 72.34 &middot; BWRX-300 56.91</b>, a 19.0-point spread against 0.8 for the fast layer and 0.9 for nine slow-storage fleets.',
    '<b>NuScale 75.94 &middot; Natrium 72.53 &middot; BWRX-300 57.11</b>, an 18.8-point spread against 0.7 for the fast layer and 0.8 for nine slow-storage fleets.')
rep('Best per reactor 76.28 / 72.94 / 57.91. <b>Natrium wins S1&ndash;S6</b> by 0.04&ndash;0.8 points; NuScale wins <b>S7a 73.5 to 40.3</b> and S7b 100 to 93.8.',
    'Best per reactor 76.27 / 73.02 / 57.95. <b>Natrium wins S1&ndash;S6</b> by 0.04&ndash;0.8 points; NuScale wins <b>S7a 73.4 to 42.6</b> and S7b 100 to 93.8.')
rep('All 27 S7a runs collapse and S7b is zeroed with them: <b>54 of the 165 FAILs</b>.', 'All 27 S7a runs collapse and S7b is zeroed with them: <b>54 of the 164 FAILs</b>.')
rep('Natrium S7a trips stage&nbsp;1 in 27/27 and stage&nbsp;2 in 15. The S4 inrush trips stage&nbsp;1 in <b>all 81</b>. BWRX-300 S1 trips in 3 of 27.',
    'Natrium S7a trips stage&nbsp;1 in 27/27 and stage&nbsp;2 in 16. The S4 inrush trips stage&nbsp;1 in <b>all 81</b>. BWRX-300 S1 trips in 2 of 27.')
rep('<b>flywheel 42.5&nbsp;MW 68.77</b>, both 68.52, supercapacitor 67.92.', '<b>flywheel 42.5&nbsp;MW 68.85</b>, both 68.56, supercapacitor 68.17.')
rep('move the mean by 0.9 points.', 'move the mean by 0.8 points.')
rep('Worst bus voltage at any instant: <b>0.966&nbsp;pu</b> at 8 halls, <b>0.929&nbsp;pu</b> across every size, in every run that holds its island.',
    'Worst bus voltage at any instant: <b>0.966&nbsp;pu</b> at 8 halls, <b>0.965&nbsp;pu</b> across every catalogue size, and <b>0.896&nbsp;pu</b> on a grid-forming inverter (BWRX-300 islanded, S7a, 11 halls; provisional), in every run that holds its island.')
rep('Islanding costs about <b>2.8 points</b> on the seven scenarios', 'Islanding costs about <b>2.7 points</b> on the seven scenarios')
rep('BWRX-300&rsquo;s minima at 10&ndash;11 halls pass their ladder but collapse on both scram scenarios of record.',
    'These are the 17 Oct ladders; FP-24 re-derives them on the batch-2 physics. BWRX-300&rsquo;s minima at 10&ndash;11 halls hold their island on both scram scenarios, and S7a still FAILs.')
rep('<td><b>42/42 PASS</b>, zero state leaks, on ANDES 1.10.1 and pandapower 3.5.5, on the current code and every record of the re-sweep.</td>',
    '<td><b>49/49 PASS</b> before and after the batch-2 re-sweep (22&ndash;23 Oct), on the current code and every record of it; seven new checks, one per batch-2 fix.</td>')

# ---------------- What the tracks are ----------------
rep('Islanding costs ~2.8 points of score and does not change the reactor order.', 'Islanding costs ~2.7 points of score and does not change the reactor order.')

# ---------------- Status & next ----------------
rep('''      <tr><td><b>1</b></td><td><b>Track H scope</b>''',
    '''      <tr><td><b>1</b></td><td><b>FP-24: the grid-forming sizes on the batch-2 physics</b> &mdash; re-run the inverter ladders, then the 12 grid-forming stores, then <code>fp_rebuild2.py</code> (dashboards, CSVs, Track&nbsp;G sizing and economics, plot plans, final products) and the provisional figures on this map. About 5 hours on the PC.</td></tr>
      <tr><td><b>2</b></td><td><b>FP-25: the fault study on the rectifier load</b> &mdash; make the solve through the clearing instant robust and repeat the CCT sweep.</td></tr>
      <tr><td><b>3</b></td><td><b>Track H scope</b>''')
rep('<tr><td><b>2</b></td><td><b>D-int</b>', '<tr><td><b>4</b></td><td><b>D-int</b>')
rep('<tr><td><b>3</b></td><td><b>Design basis on the dashboard</b>', '<tr><td><b>5</b></td><td><b>Design basis on the dashboard</b>')
rep('<tr><td><b>4</b></td><td><b>Re-run the MATLAB validation', '<tr><td><b>6</b></td><td><b>Re-run the MATLAB validation')
rep('      <li>A two-lag cooling model (pumps and fans fast, plant slow).</li>\n', '')
rep('<li><b>Assumed inputs carry real weight:</b> the S4 inrush, the BWRX-300 house load, the grid tie credit, and NuScale&rsquo;s gross-vs-net module rating.</li>',
    '<li><b>Assumed inputs carry real weight:</b> the S4 inrush (S4 FAILs above about 64&ndash;83&nbsp;MW), the grid tie credit (Natrium&rsquo;s grid-parallel lead and every zero-fail design above 6 halls need it), and NuScale&rsquo;s gross-vs-net module rating. The BWRX-300 house load moves no verdict (FP-15, FP-16).</li>')

# ---------------- Final processes workbench ----------------
rep('<div class="big" style="color:var(--relay)">12 open</div><span>grouped first; <b>11 finished</b>, at the bottom</span>',
    '<div class="big" style="color:var(--relay)">2 open</div><span>both found in the batch-2 re-sweep; <b>23 finished</b>, at the bottom</span>')
rep('<div class="big">8,370</div><span>runs on the fixed physics, complete 19 Oct: 0 errors, suite 42/42. The script writes 9,018 records because the 8-hall sweep of record and Track&nbsp;G&rsquo;s 8-hall architecture-A store hold the same 648 configurations</span>',
    '<div class="big">9,018</div><span>records on the batch-2 physics, complete 23 Oct (12&nbsp;h on the PC): 0 errors, suite 49/49 before and after; 8,370 distinct runs, because the 8-hall sweep of record and Track&nbsp;G&rsquo;s 8-hall architecture-A store hold the same 648 configurations</span>')
rep('<div class="big" style="color:var(--acc)">1c847cb74c</div><span>physics fingerprint of the runs &mdash; a re-sweep is refused under any other</span>',
    '<div class="big" style="color:var(--acc)">dd80bea525</div><span>physics fingerprint of the runs (batch&nbsp;2; was 1c847cb74c) &mdash; a re-sweep is refused under any other</span>')

GREEN = ' style="background:rgba(63,185,80,.06)"'
DONE = {
    8: ('<br><b>Closed 21 Oct</b>, re-run on the 20 Oct stores: 0 of 1,080 can reach the 0.05 floor; tightest headroom <b>10.6&times;</b> (NuScale&rsquo;s 50&nbsp;MW / 100&nbsp;MWh inverter at 11 halls, S6); 24 runs could reach a 0.20 floor, unchanged. To repeat on the FP-24 stores. Record: <code>Track A/FP_batch1_8_15_16_17_20_20261021.md</code>.', 'p-ok', 'non-binding'),
    9: ('<br><b>Done 22 Oct, in the runs.</b> S1 runs a second window at its 120-minute oscillation peak (<code>dyn_events_2</code>, scaled with the campus); the worse window is scored and both are stored (<code>andes_window2</code>). The other scenarios&rsquo; later events are carried by FP-10 and FP-18. Effect: S1 &minus;0.2 to &minus;0.4 at 8 halls; at 11 halls 48 configurations collapse in the second window. Check <code>second_window</code>.', 'p-ok', 'in the runs'),
    10: ('<br><b>Done 22 Oct, in the runs.</b> UFLS stages ANDES operates are forced into the dispatch at the event minute and the scenario re-run; the record carries <code>dispatch_feedback</code>. A second pass is needed in every S4 run, Natrium&rsquo;s S7a/S7b and two BWRX-300 S1 runs; all reach a fixed point. Natrium S7a +2.3 points. Check <code>dispatch_feedback</code>.', 'p-ok', 'in the runs'),
    11: ('<br><b>Done 22 Oct, in the runs.</b> 40&nbsp;% of cooling in 40&nbsp;s, 60&nbsp;% in 190&nbsp;s (weighted mean 130&nbsp;s = A1.3), in the dispatch and as a cooling follower in ANDES; S4&rsquo;s restart events carry no heat. S3 and S6 move by &le;&nbsp;0.1 point at 8 halls. Check <code>cooling_two_lag</code>.', 'p-ok', 'in the runs'),
    12: ('<br><b>Done 22 Oct, in the runs.</b> A rectifier characteristic (<code>rectload.py</code>, model PQR) on all four loads: constant power above about 0.7&nbsp;pu, a smooth fall to 0.6&nbsp;% of load at 0.05&nbsp;pu. It is what lets a fault solve on the sweep&rsquo;s own load &mdash; the BWRX-300 house load (0.3&nbsp;MW behind 64&nbsp;pu) had made every fault unsolvable. Discrete-limiter and constant-current forms both failed to converge. Check <code>rectifier_load</code>.', 'p-ok', 'in the runs'),
    13: ('<br><b>Done 22 Oct, in every record.</b> &plusmn;6&nbsp;s native window around the nadir and the peak (&plusmn;2&nbsp;s cannot hold one cycle of a 0.2&nbsp;Hz mode), with <code>osc_hz</code> from zero crossings: 0.19&ndash;0.26&nbsp;Hz in S1, 0.37&ndash;0.38 in S4, 0.12&ndash;0.13 and 0.67&ndash;0.68 after a scram. Check <code>trace_native</code>.', 'p-ok', 'in the records'),
    15: ('<br><b>Closed 21 Oct, carried as bands</b> (<code>fp15_bands.py</code>, production drivers, nothing written to the stores): S4 FAILs above an inrush of &asymp;&nbsp;64 / 77 / 83&nbsp;MW (BWRX-300 / NuScale / Natrium, 8 halls), decay time irrelevant; on the inverter minimum NuScale fails at 100&nbsp;MW, BWRX-300 at 150, Natrium passes 150. BWRX-300 house load 5&ndash;16&nbsp;MW moves no verdict (&le;&nbsp;1.7 points). Record: <code>Track A/FP_batch1_8_15_16_17_20_20261021.md</code>.', 'p-ok', 'banded'),
    16: ('<br><b>Closed 21 Oct, with a finding</b> (<code>fp16_tie_sweep.py</code>, 558 S7b records re-scored at c&nbsp;=&nbsp;0&ndash;1; c&nbsp;=&nbsp;0.9956 reproduces every record). <b>With no tie, nothing above 6 halls passes every scenario and NuScale leads at every size.</b> Natrium leads from c&nbsp;&asymp;&nbsp;0.70 / 0.15 / 0.25 / 0.35 / 0.45 at 6&ndash;10 halls, never at 11; its zero-fail designs need c&nbsp;&ge;&nbsp;0.20&ndash;0.35. Every firm service studied is &ge;&nbsp;0.908. No curtailment history exists yet under ERCOT&rsquo;s or PJM&rsquo;s new rules, so c stays a band.', 'p-ok', 'banded'),
    17: ('<br><b>Closed 21 Oct as out of scope</b> (decision: the project has no ETAP or SKM). A2.6-c stands; the inputs a protection engineer needs are on record: the A2.7 one-line, the FP-1 impedances, the 32.8&nbsp;kA MV fault duty, and FP-7&rsquo;s results.', 'p-def', 'out of scope'),
    18: ('<br><b>Done 22 Oct, in the runs.</b> Reclose only inside the closing window (|&Delta;f|&nbsp;&le;&nbsp;0.1&nbsp;Hz, |&Delta;V|&nbsp;&le;&nbsp;0.03&nbsp;pu); the record carries <code>resync_min</code> and the delay. At 8 halls every S7a reconnection closes on time except BWRX-300&rsquo;s (up to 3&nbsp;min). Check <code>sync_check</code>.', 'p-ok', 'in the runs'),
    19: ('<br><b>Done 22 Oct, in the runs.</b> <code>storage_tie_z</code>: 6&nbsp;%Z, X/R from 0.6&nbsp;% resistance, on MW&nbsp;/&nbsp;0.95, for the slow-storage plant and the grid-forming plant. &le;&nbsp;9&nbsp;mHz in the samples. Check <code>storage_tie_z</code>.', 'p-ok', 'in the runs'),
    20: ('<br><b>Closed 21 Oct as out of scope.</b> A8 stands; the EMT model it needs is the one FP-7 now needs for the inverter&rsquo;s fault ride-through, so both are one future study.', 'p-def', 'out of scope'),
}
finished = ''
for n in (8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20):
    i = s.index('      <tr id="tfp-%d">' % n); j = s.index('</tr>\n', i) + len('</tr>\n')
    row = s[i:j]
    note, pill, label = DONE[n]
    k = row.rindex('</span></td><td><span class="pill')
    row = row[:k] + note + '</span></td><td><span class="pill %s">%s</span></td></tr>\n' % (pill, label)
    row = row.replace('<tr id="tfp-%d">' % n, '<tr id="tfp-%d"%s>' % (n, GREEN), 1)
    finished += row
# drop the open block (headers and rows) and put the two new open rows in its place
a = s.index('      <tr><td colspan="3" style="color:var(--tx2);font-size:11px;text-transform:uppercase;letter-spacing:.05em;padding-top:12px"><b>Open &mdash; could change a verdict</b></td></tr>')
b = s.index('      <tr><td colspan="3" style="color:var(--tx2);font-size:11px;text-transform:uppercase;letter-spacing:.05em;padding-top:12px"><b>Finished &mdash; at the bottom</b></td></tr>')
HDR = '      <tr><td colspan="3" style="color:var(--tx2);font-size:11px;text-transform:uppercase;letter-spacing:.05em;padding-top:12px"><b>Open &mdash; %s</b></td></tr>\n'
OPEN = (HDR % 'found in the batch-2 re-sweep'
        + '      <tr id="tfp-24"><td><b>FP-24</b></td><td><b>Grid-forming minima on the batch-2 physics &mdash; found in the re-sweep.</b> <code>fp_ladders.py</code> keeps every rung it has run, keyed by reactor, size and MW but not by physics, so on 22 Oct it re-read the 17 Oct ladders in 28&nbsp;s and the 12 grid-forming stores (1,080 records) ran at those sizes. The records are valid at the sizes they ran; whether those are still the minima is not known. On batch&nbsp;2 BWRX-300&rsquo;s 350 / 400&nbsp;MW islands at 10&ndash;11 halls no longer collapse on the scram, so the minima may move. '
          '<span class="note" style="margin:0">Exit: the ladder folder set aside and <code>fp_ladders.py</code> re-run (~3&nbsp;h on 15 workers); the 12 grid-forming stores moved aside and re-run (~1.5&nbsp;h); <code>fp_rebuild2.py</code> run (every output, after a route check against the published pages); the figures marked provisional on this map replaced. The ladder store keyed to the physics fingerprint, as FP-21 did for the ANDES cache.</span></td><td><span class="pill p-bad">open</span></td></tr>\n'
        + '      <tr id="tfp-25"><td><b>FP-25</b></td><td><b>The fault study on the rectifier load &mdash; found in the batch-2 FP-7 re-run.</b> With PQR in place of constant impedance, several islanded fault cases stop with a non-convergent solve: Natrium on the real bank at the 6-cycle clearing instant (stable at 3), NuScale and BWRX-300 on the real bank 0.9&nbsp;s after a 30-cycle clearing, Natrium on the placeholder 1.6&nbsp;s after 24 cycles. NuScale on the placeholder at 12 cycles fails on the PC (ANDES&nbsp;2.0.0, per the FP-7 log) and solves under ANDES&nbsp;1.10.1. Every case that solves stays synchronous with a wider UFLS-free window than on constant impedance (NuScale, real bank: 59.37&nbsp;Hz at 15 cycles). '
          '<span class="note" style="margin:0">Exit: the solve through the switching instants made robust (a smaller step around clearing, or a re-initialised algebraic solve), the CCT sweep repeated, and the cases that still fail shown to be physical (angle or voltage) rather than numerical. The ANDES version on the PC confirmed and stated on this map.</span></td><td><span class="pill p-bad">open</span></td></tr>\n\n')
s = s[:a] + OPEN + s[b:]
k = s.index('<b>Finished &mdash; at the bottom</b>'); e = s.index('    </table>', k)
s = s[:e] + finished + s[e:]


# ---------------- Regression suite (pipeline tab) ----------------
rep('<b>42/42 PASS</b> on the current code and on the 9,018 records of the 19 Oct re-sweep.</p>',
    '<b>49/49 PASS</b> on the current code, before and after the batch-2 re-sweep (22&ndash;23 Oct, 9,018 records).</p>')
rep('<td>fingerprint 1c847cb74c = published; an entry from other physics, or unstamped, is a miss</td>',
    '<td>fingerprint dd80bea525 = published (batch&nbsp;2); an entry from other physics, or unstamped, is a miss</td>')
rep('<td>a run-away current is charged as an overcurrent trip; a held one is not</td></tr>\n',
    '<td>a run-away current is charged as an overcurrent trip; a held one is not</td></tr>\n'
    '      <tr><td><code>storage_tie_z</code></td><td>one storage branch for every fleet size (FP-19)</td><td>OFF reproduces the published tie; ON 150&nbsp;MW gives x&nbsp;0.189&nbsp;pu, as derived</td></tr>\n'
    '      <tr><td><code>cooling_two_lag</code></td><td>cooling on one lag (FP-11)</td><td>the two lags&rsquo; weighted mean is A1.3&rsquo;s 130&nbsp;s; one step OFF and ON differ as fitted</td></tr>\n'
    '      <tr><td><code>trace_native</code></td><td>a frequency claimed from a 300-point trace (FP-13)</td><td>a decaying 0.7&nbsp;Hz test signal is recovered from the native window</td></tr>\n'
    '      <tr><td><code>sync_check</code></td><td>a reclose with no synchronism check (FP-18)</td><td>closes inside the window on time; an unmeetable window blocks the reclose; ON = OFF once closed</td></tr>\n'
    '      <tr><td><code>dispatch_feedback</code></td><td>ANDES&rsquo;s relay operations not reaching the dispatch (FP-10)</td><td>UFLS stages 1 and 2 forced at the scram minute</td></tr>\n'
    '      <tr><td><code>second_window</code></td><td>a second fast event in a scenario left to the dispatch (FP-9)</td><td>only S1 gets one, at its own load; campus scaling covers it</td></tr>\n'
    '      <tr><td><code>rectifier_load</code></td><td>constant-power load that has no solution at a faulted bus (FP-12)</td><td>the curve is exact at the operating point and 0.6&nbsp;% of load at 0.05&nbsp;pu; a 6-cycle fault fails on constant power and solves on the rectifier load</td></tr>\n')

# ---------------- Code map ----------------
rep('<td><code>Track A/FP7/fp7_cct.csv</code>, <code>fp7_n1.csv</code>, <code>fp7_summary.json</code></td></tr>\n',
    '<td><code>Track A/FP7/fp7_cct.csv</code>, <code>fp7_n1.csv</code>, <code>fp7_summary.json</code>; the batch-2 re-run in <code>Track A/FP7_FP2/</code></td></tr>\n'
    '      <tr><td><code>rectload.py</code></td><td>The rectifier load model (PQR, FP-12), registered with ANDES by <code>andes_v13</code>.</td><td>&mdash;</td></tr>\n'
    '      <tr><td><code>fp_resweep2.py</code> &middot; <code>fp_status.py</code></td><td>The batch-2 re-sweep (guard, regression, backups to <code>*_pre_FP2_20261022</code>, ladders, 25 stores, count, regression, FP-7), resumable; and a read-only progress report.</td><td><code>full/*</code>, <code>logs/fp_20261022_*</code></td></tr>\n'
    '      <tr><td><code>fp_rebuild2.py</code></td><td>Every output rebuilt from the batch-2 stores, after a route check against the published pages (FP-24).</td><td>dashboards, CSVs, Track&nbsp;G, plot plans, Final Products</td></tr>\n'
    '      <tr><td><code>fp15_bands.py</code> &middot; <code>fp16_tie_sweep.py</code></td><td>The assumed-input bands and the tie-credit sweep (FP-15, FP-16), through the production drivers; nothing written to the stores.</td><td><code>Track A/FP15/</code>, <code>Track F/fp16_tie_sweep*.json</code></td></tr>\n'
    '      <tr><td><code>Track A/FP2_map/fp2_mapstats.py</code> &middot; <code>fp2_scnplots.py</code></td><td>Every figure on this map, computed from the compact rows of the stores; the eight scenario plots.</td><td><code>Track A/FP2_map/*.json</code></td></tr>\n')

# ---------------- Change log ----------------
ROW = ('      <tr><td><b>Rev 84</b><br>23 Oct 2026</td><td><b>Final processes batch&nbsp;1 and 2 closed; every figure from the batch-2 re-sweep.</b> '
       '<b>Batch&nbsp;1</b> (no physics change, 21 Oct): FP-8 re-run (headroom 10.6&times;, non-binding), FP-15 and FP-16 carried as bands with the verdicts they move, FP-17 and FP-20 closed as out of scope. '
       '<b>Batch&nbsp;2</b> (physics, 22 Oct): FP-9 second window (S1), FP-10 dispatch fed back from ANDES, FP-11 two-lag cooling, FP-12 rectifier load, FP-13 native traces with oscillation frequency, FP-18 sync check, FP-19 storage step-up transformer; seven new regression checks; physics 1c847cb74c &rarr; dd80bea525. '
       'Re-swept by <code>fp_resweep2.py</code> 22&ndash;23 Oct: 9,018 records, 0 errors, suite 49/49 before and after; FP-7 re-run on the new physics. '
       '<b>What moved:</b> 149 of 8,370 runs changed verdict, collapses 774 &rarr; 840. At 8 halls very little: 360 / 124 / 164; reactor means 75.94 / 72.53 / 57.11; Natrium S7a +2.3 (FP-10); BWRX-300 S1 FAILs 3 &rarr; 2. '
       '<b>At 11 halls a lot:</b> Natrium with the supercapacitor alone now collapses on the scram (as NuScale did), and S1&rsquo;s second window collapses 48 configurations; the catalogue means fall to 56.8 (NuScale) and 58.2 (Natrium), and the fast layer now explains 64&ndash;68&nbsp;% of the score there. '
       'Zero-fail configurations 56 &rarr; 57. Conclusion 3 now states that Natrium&rsquo;s lead rests on the tie (FP-16), Conclusion 5 gives the S4 inrush threshold (FP-15). '
       '<b>Opened:</b> FP-24 (the inverter ladders re-read their 17 Oct results, so the grid-forming sizes and 1,080 records are provisional) and FP-25 (fault cases on the rectifier load that fail to solve; the CCT on that load is not established). '
       'Workbench: 2 open, 23 finished. Figures computed from the stores by <code>fp2_mapstats.py</code> and the scenario plots redrawn (<code>fp2_scnplots.py</code>); record <code>Track A/FP_batch2_20261023.md</code>.</td></tr>\n')
rep('      <tr><td><b>Rev 83</b><br>21 Oct 2026</td>', ROW + '      <tr><td><b>Rev 83</b><br>21 Oct 2026</td>')

open(D + 'project_map_Rev84.html', 'w', encoding='utf-8').write(s)
print('ok', len(s))
