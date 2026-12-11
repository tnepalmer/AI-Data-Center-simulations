"""Rev 83 -- FP-7: fault / CCT and storage N-1 re-run on the real main transformer (21 Oct 2026)."""
import sys
D = '/tmp/claude-0/-home-claude/e9f962ff-1878-5b51-98b8-0127c37a8919/scratchpad/map/'
s = open(D + 'project_map_Rev82.html', encoding='utf-8').read()

def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        print('MATCH', n, '::', old[:160]); sys.exit(1)
    s = s.replace(old, new)

rep('Rev 82 &middot; 2026-10-20 &middot;', 'Rev 83 &middot; 2026-10-21 &middot;')

# ---- Scenarios & studies ----
rep('<td><b>Fault and critical clearing time (S8)</b></td><td>Three-phase fault at the 34.5&nbsp;kV bus. Islanded critical clearing time 18&ndash;21+ cycles, at least 3&times; a typical 3&ndash;6 cycle protection time. Natrium is best, through its thermal storage.</td><td><code>run_v13_cct.py</code></td>',
    '<td><b>Fault and critical clearing time (S8)</b></td><td>Three-phase fault at the 34.5&nbsp;kV bus, each reactor&rsquo;s configuration of record, real main transformer (FP-7, 21 Oct). '
    '<b>No reactor loses synchronism</b> up to 36 cycles islanded or 30 grid-tied, so <b>the limit is protection, not stability</b>: islanded, a 6-cycle clearing leaves <b>59.60&ndash;59.62&nbsp;Hz</b> with no relay operation; past 9 cycles UFLS stage&nbsp;1 operates, past 18 stage&nbsp;2, past 24&ndash;30 the frequency peak reaches 61.8&nbsp;Hz, and past 30 the GPU undervoltage element trips. '
    'The 0.19&nbsp;pu bank <b>helps</b>: on the placeholder, UFLS-free clearing was only 3&ndash;6 cycles (BWRX-300 at 6 cycles sat 1&nbsp;mHz below stage&nbsp;1; now 304&nbsp;mHz above). The reactors are within 25&nbsp;mHz of each other. '
    '<b>BWRX-300 islanded on its 275&nbsp;MW grid-forming inverter does not ride through even a 3-cycle fault</b> in this model (inverter current 9&ndash;10&nbsp;pu, voltage not restored); that is outside what the generic REGF1 model can represent, so it is a requirement for an EMT study on the vendor&rsquo;s model, not a verdict. '
    'Loads are constant impedance for this study only: constant power has no solution at a 0.05&nbsp;pu bus.</td><td><code>fp7_studies.py</code>, <code>Track A/FP7_fault_n1_20261021.md</code></td>')
rep('<td><b>Storage N-1</b></td><td>With one storage asset out at a time and relays in the loop, a single UFLS stage catches every case; NuScale with its fast layer out sits 15&nbsp;mHz above the stage-2 pickup.</td><td><code>run_v13_n1.py</code></td>',
    '<td><b>Storage N-1</b></td><td>S7a scram, relays in the loop, one storage asset out at a time, configurations of record, real transformer (FP-7). '
    '<b>NuScale</b> holds with its fast layer out (59.37&nbsp;Hz, no UFLS) but trips stage&nbsp;1 with its battery out (59.22). '
    '<b>Natrium</b> already trips stage&nbsp;1 with everything in; either battery or fast layer out adds <b>stage&nbsp;2</b> (58.33&ndash;58.37). With its TES out it clears with no UFLS (59.51), because the post-scram shed then stops crediting 155&nbsp;MW of TES that ramps at 10&nbsp;%/s: Natrium&rsquo;s S7a failure is a shed-sizing choice. '
    '<b>BWRX-300</b> on grid-following storage collapses in every case; on its 275&nbsp;MW inverter it holds with the fast layer out (+20&nbsp;mHz) and <b>collapses with the inverter out &mdash; a single point of failure</b>. '
    'The transformer moves every nadir by &le;&nbsp;15&nbsp;mHz.</td><td><code>fp7_studies.py</code></td>')

# ---- Known limitations: fault load model ----
rep('      <tr><td><b>Out of scope</b></td><td>Short-circuit coordination (TCC),',
    '      <tr><td><b>Load model in the fault study</b></td><td>The sweep uses constant-power load (A2.10-a). ANDES&nbsp;1.10 converts constant power to impedance at low voltage only in the power flow, not in the time simulation, so a 34.5&nbsp;kV fault (bus at ~0.05&nbsp;pu) has no solution. The fault study uses constant impedance, the usual fault-study representation and the June basis. The grid-forming inverter&rsquo;s fault response is beyond the generic REGF1 model: EMT on the vendor&rsquo;s model.</td><td>FP-7 &middot; stated</td></tr>\n'
    '      <tr><td><b>Out of scope</b></td><td>Short-circuit coordination (TCC),')

# ---- Code map ----
rep('<td><code>run_v13_cct.py</code> &middot; <code>run_v13_n1.py</code></td><td>Fault and critical clearing time; storage N-1 with relays.</td><td><code>cct_results.csv</code>, <code>n1_*.csv</code></td>',
    '<td><code>fp7_studies.py</code></td><td>Fault and critical clearing time; storage N-1 with relays &mdash; configurations of record, real and placeholder transformer. Supersedes <code>run_v13_cct.py</code> and <code>run_v13_n1.py</code> (June basis).</td><td><code>Track A/FP7/fp7_cct.csv</code>, <code>fp7_n1.csv</code>, <code>fp7_summary.json</code></td>')

# ---- Conclusions requirements ----
rep('<li><b>A grid-forming inverter</b> at or above the minimum for the chosen reactor and size, with a fast layer, and a black-start control mode.</li>',
    '<li><b>A grid-forming inverter</b> at or above the minimum for the chosen reactor and size, with a fast layer, and a black-start control mode. Its <b>fault ride-through</b> on a 34.5&nbsp;kV three-phase fault cleared in 6 cycles, islanded, must be shown by EMT study on the vendor&rsquo;s model, and it is a single point of failure: one unit out collapses a BWRX-300 island (FP-7).</li>\n'
    '      <li><b>Primary protection at the 34.5&nbsp;kV bus clearing in &le;&nbsp;9 cycles</b>: slower clearing operates UFLS when islanded (FP-7). Stability is not the limit.</li>')

# ---- Status & next ----
rep('''      <tr><td><b>1</b></td><td><b>FP-7 and FP-8 on the new runs</b> &mdash; fault, critical clearing time and N-1 on the 0.187&nbsp;pu main transformer; the battery-floor bound.</td></tr>
      <tr><td><b>2</b></td><td><b>Track H scope</b>''', '''      <tr><td><b>1</b></td><td><b>Track H scope</b>''')
rep('<tr><td><b>3</b></td><td><b>D-int</b>', '<tr><td><b>2</b></td><td><b>D-int</b>')
rep('<tr><td><b>4</b></td><td><b>Design basis on the dashboard</b>', '<tr><td><b>3</b></td><td><b>Design basis on the dashboard</b>')
rep('<tr><td><b>5</b></td><td><b>Re-run the MATLAB validation', '<tr><td><b>4</b></td><td><b>Re-run the MATLAB validation')
rep('      <li>A two-lag cooling model (pumps and fans fast, plant slow).</li>',
    '      <li>A two-lag cooling model (pumps and fans fast, plant slow).</li>\n'
    '      <li>Natrium&rsquo;s post-scram shed without the TES credit in the first seconds: FP-7 shows it clears S7a with no UFLS, at the cost of a larger GPU shed.</li>\n'
    '      <li>An EMT study (PSCAD) of the grid-forming inverter&rsquo;s fault ride-through on the vendor&rsquo;s model.</li>')

# ---- Workbench: FP-7 to Finished ----
a = s.index('      <tr id="tfp-7">'); b = s.index('</tr>\n', a) + len('</tr>\n')
s = s[:a] + s[b:]
FP7 = ('      <tr id="tfp-7" style="background:rgba(63,185,80,.06)"><td><b>FP-7</b></td><td><b>Fault, CCT and N-1 studies on the new main transformer.</b> '
       '<code>run_v13_cct.py</code> and <code>run_v13_n1.py</code> used the placeholder L_MV; the 0.187&nbsp;pu bank lengthens the electrical distance to the reactor. '
       '<span class="note" style="margin:0">Exit: both re-run; the Scenarios &amp; studies rows updated. <b>Done 21 Oct</b> (<code>fp7_studies.py</code>; 107 runs: 81 fault, 26 N-1). Both studies on each reactor&rsquo;s configuration of record and on <b>both</b> networks, so the transformer&rsquo;s effect is measured. '
       'Found first: with the sweep&rsquo;s constant-power load every fault failed to solve (ANDES converts to impedance only in the power flow), so the old scripts could not be re-run as they stood; the fault study uses constant impedance. '
       '<b>CCT:</b> no loss of synchronism to 36 cycles; protection binds (UFLS stage&nbsp;1 past 9 cycles islanded); the bank widens the UFLS-free window from 3&ndash;6 to 9 cycles. BWRX-300 islanded on its inverter does not ride through 3 cycles in this model &mdash; an EMT requirement. '
       '<b>N-1:</b> NuScale battery out &rarr; stage&nbsp;1; Natrium battery or fast layer out &rarr; stage&nbsp;2; BWRX-300 inverter out &rarr; collapse. Transformer effect &le;&nbsp;15&nbsp;mHz. '
       'Record: <code>Track A/FP7_fault_n1_20261021.md</code>.</span></td><td><span class="pill p-ok">done 21 Oct</span></td></tr>\n')
k = s.index('<b>Finished &mdash; at the bottom</b>'); e = s.index('    </table>', k)
s = s[:e] + FP7 + s[e:]
rep('<div class="big" style="color:var(--relay)">13 open</div><span>grouped first; <b>10 finished</b>, at the bottom</span>',
    '<div class="big" style="color:var(--relay)">12 open</div><span>grouped first; <b>11 finished</b>, at the bottom</span>')

# ---- Change log ----
ROW = ('      <tr><td><b>Rev 83</b><br>21 Oct 2026</td><td><b>FP-7 done: fault, critical clearing time and storage N-1 on the real main transformer.</b> '
       '<code>fp7_studies.py</code> re-runs both studies on each reactor&rsquo;s configuration of record (the June scripts used 150 / 75 / 155&nbsp;MW of generic storage) on the real and the placeholder transformer. '
       'The June fault results could not be reproduced as they stood: since A2.10-a the loads are constant power, and every fault failed to solve at the fault instant; the fault study now states constant impedance. '
       '<b>What changed on the map:</b> the S8 row (no loss of synchronism to 36 cycles &mdash; was &ldquo;18&ndash;21+&rdquo;; protection binds at 9 cycles islanded; the bank helps), the Storage N-1 row (NuScale battery out trips stage&nbsp;1, Natrium battery or fast layer out trips stage&nbsp;2 &mdash; was &ldquo;a single UFLS stage catches every case&rdquo;; BWRX-300&rsquo;s inverter is a single point of failure), a new known limitation (fault load model), two requirements on the Conclusions tab (inverter fault ride-through by EMT; &le;&nbsp;9-cycle MV clearing), the code map, Status &amp; next and two further-work items. '
       'FP-7 moves to Finished (12 open, 11 finished). No sweep result changed.</td></tr>\n')
rep('      <tr><td><b>Rev 82</b><br>20 Oct 2026</td>', ROW + '      <tr><td><b>Rev 82</b><br>20 Oct 2026</td>')

open(D + 'project_map_Rev83.html', 'w', encoding='utf-8').write(s)
print('ok', len(s))
