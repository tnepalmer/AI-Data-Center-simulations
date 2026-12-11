"""Rev 82 -- FP-6: every number on the map rebuilt from the re-sweep of record (fixed physics, 20 Oct)."""
import json, sys, re
D = '/tmp/claude-0/-home-claude/e9f962ff-1878-5b51-98b8-0127c37a8919/scratchpad/map/'
s = open(D + 'project_map_Rev81.html', encoding='utf-8').read()
PL = json.load(open('/mnt/user-data/uploads/AI Data Centers/Current V13/Track A/fp6_scnplots.json'))['plots']

def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        print('MATCH', n, '::', old[:160]); sys.exit(1)
    s = s.replace(old, new)

# ---------------- header ----------------
rep('Rev 81 &middot; 2026-10-20 &middot;', 'Rev 82 &middot; 2026-10-20 &middot;')
rep('<b>Final processes: re-sweep on the fixed physics complete (8,370 runs, 19 Oct); the figures on the other tabs are rebuilt from it next</b>',
    '<b>Every figure on this map is from the re-sweep on the fixed physics (8,370 runs, 19 Oct; rebuilt 20 Oct, FP-6)</b>')

# ---------------- known limitations ----------------
rep('The results on this map are on the published physics. Four of these limitations are fixed (<b>Final processes</b> FP-1 to FP-4, Workbenches tab), and the re-sweep on the fixed physics is complete (19 Oct: 8,370 runs, 0 errors, suite 42/42). The figures on this map&rsquo;s other tabs are rebuilt from it in FP-6; until then they are the pre-fix values. Each open row is worked on the Final processes workbench.',
    'The results on this map are on the <b>fixed physics</b>. Four of these limitations are fixed (<b>Final processes</b> FP-1 to FP-4, Workbenches tab), the re-sweep is complete (19 Oct: 8,370 runs, 0 errors, suite 42/42), and every figure on the other tabs was rebuilt from it on 20 Oct (FP-6). Each open row is worked on the Final processes workbench.')
for fp in ('FP-1', 'FP-3', 'FP-2', 'FP-4'):
    rep('<td>%s &middot; in the runs; figures rebuilt in FP-6</td>' % fp, '<td>%s &middot; fixed, in every figure</td>' % fp)

# ---------------- Scenarios & studies ----------------
rep('BWRX-300 at 8 halls: <b>212&nbsp;MW</b> current floor; <b>275&nbsp;MW</b> holds the 58.7&nbsp;MW checkpoint at +58.0&nbsp;&plusmn;&nbsp;22.0&nbsp;mHz;',
    'BWRX-300 at 8 halls, with the current limit in the loop (REGF1L): below ~245&nbsp;MW the island collapses; 250&nbsp;MW survives but is uncallable on frequency (&minus;7.9&nbsp;&plusmn;&nbsp;24.8&nbsp;mHz); <b>275&nbsp;MW</b> holds the 58.7&nbsp;MW checkpoint at +58.9&nbsp;&plusmn;&nbsp;22.0&nbsp;mHz;')
rep('<td>Worst bus voltage at any instant of any traced run: <b>0.901&nbsp;pu</b>; none below 0.90.',
    '<td>Worst bus voltage at any instant of any traced run that holds its island: <b>0.966&nbsp;pu</b> at 8 halls, <b>0.929&nbsp;pu</b> across every size (BWRX-300 islanded with its inverter, S7a, 9 halls).')
rep('With a grid-forming inverter at its minimum size, a fast layer is still needed for S7a: without one the nadir misses 59.3&nbsp;Hz by 11&ndash;22&nbsp;mHz.',
    'With a grid-forming inverter at its minimum size, a fast layer is still needed for S7a: without one Natrium&rsquo;s nadir misses 59.3&nbsp;Hz by 11&ndash;20&nbsp;mHz at 6&ndash;10 halls (58 at 11), and only 2 of 36 configurations avoid FAIL.')
rep('The cheapest campus fills the reactor; storage sized to each campus fraction. 51 of 1,116 configurations pass every scenario.',
    'The cheapest campus fills the reactor; storage sized to each campus fraction. <b>56 of 1,116</b> configurations pass every scenario: 46 NuScale at 6 halls, and above that only Natrium grid-parallel with a grid-forming inverter.')

# ---------------- The 8 scenarios: at a glance ----------------
rep('<td><span class="pill p-warn">DEGRADED</span> most; 2 Natrium PASS; 6 BWRX-300 FAIL</td>',
    '<td><span class="pill p-warn">DEGRADED</span> all but 3; 3 BWRX-300 FAIL</td>')
rep('<td><span class="pill p-ok">PASS</span> Natrium, most NuScale; BWRX-300 DEGRADED. <b>Absent in B</b></td>',
    '<td><span class="pill p-ok">PASS</span> every configuration. <b>Absent in B</b></td>')
rep('<td><span class="pill p-warn">DEGRADED</span>; 9 NuScale PASS</td>',
    '<td><span class="pill p-ok">PASS</span> NuScale, Natrium; BWRX-300 9 PASS, 18 DEGRADED</td>')

# ---------------- The 8 scenarios: result lines ----------------
rep('<b>Result.</b> A: Natrium <b>74.6</b> &middot; NuScale <b>73.9</b> &middot; BWRX-300 <b>65.1</b>; DEGRADED except 2 Natrium PASS; <b>6 BWRX-300 configurations trip UFLS stage&nbsp;1</b> and FAIL (on the smaller fleets). B: 72.8 / 71.8 / 63.0 &mdash; islanded, each reactor loses about 2 points of grid voltage support.',
    '<b>Result.</b> A: Natrium <b>72.2</b> &middot; NuScale <b>71.6</b> &middot; BWRX-300 <b>65.9</b>; DEGRADED in every configuration but three: <b>3 BWRX-300 configurations trip UFLS stage&nbsp;1</b> and FAIL (the 24&nbsp;MW supercapacitor on the three smallest fleets). B: 71.9 / 71.3 / 65.6 &mdash; islanded, each reactor loses about 0.3 points of grid voltage support.')
rep('<b>Result.</b> A: Natrium <b>78.0</b> PASS (27/27) &middot; NuScale <b>77.0</b> (24 PASS, 3 DEGRADED) &middot; BWRX-300 <b>72.4</b> DEGRADED. Losing the tie is survivable for every reactor. B: not applicable.',
    '<b>Result.</b> A: Natrium <b>79.8</b> &middot; NuScale <b>79.5</b> &middot; BWRX-300 <b>77.6</b>, PASS in all 81. Losing the tie is survivable for every reactor. B: not applicable.')
rep('<b>Result.</b> PASS in every configuration, both architectures &mdash; A 82.1&ndash;82.6, B 80.5&ndash;81.3.',
    '<b>Result.</b> PASS in every configuration, both architectures &mdash; A 83.0&ndash;83.8, B 82.8&ndash;83.5.')
rep('so each run takes the 30-point protection penalty and FAILs (A 40.0&ndash;41.7, B 38.5&ndash;40.4).',
    'so each run takes the 30-point protection penalty and FAILs (A 40.8&ndash;42.6, B 40.7&ndash;42.5).')
rep('<b>Result.</b> PASS in every configuration, identical in both architectures &mdash; 85.1&ndash;86.3.',
    '<b>Result.</b> PASS in every configuration, the same range in both architectures &mdash; 85.2&ndash;86.7.')
rep('''<span class="sub2">A training job ends and the load falls off a cliff</span>
      <span class="w">180 min &middot; weight 1.0 &middot; <span class="pill p-warn">degraded</span></span>''',
    '''<span class="sub2">A training job ends and the load falls off a cliff</span>
      <span class="w">180 min &middot; weight 1.0 &middot; <span class="pill p-ok">mostly pass</span></span>''')
rep('<b>Result.</b> A: NuScale <b>74.0</b> (9 PASS, 18 DEGRADED) &middot; Natrium <b>72.4</b> &middot; BWRX-300 <b>69.1</b>, DEGRADED; B: 71.9 / 70.6 / 64.3. <b>The one non-scram scenario NuScale wins.</b>',
    '<b>Result.</b> A: Natrium <b>77.4</b> PASS (27/27) &middot; NuScale <b>76.6</b> PASS (27/27) &middot; BWRX-300 <b>73.5</b> (9 PASS, 18 DEGRADED); B: 77.0 / 76.2 / 73.3. Natrium leads by 0.8 points.')
rep('<b>Result.</b> NuScale <b>67.0</b> DEGRADED &mdash; <b>clears with no UFLS at all</b> (nadir 59.40&ndash;59.56&nbsp;Hz). Natrium <b>32.0</b> FAIL &mdash; stage&nbsp;1 trips in 27/27 and stage&nbsp;2 in 18, and takes the 30-point penalty. BWRX-300 <b>0</b> &mdash; the island collapses in every run. B: 65.1 / 30.1 / 0.',
    '<b>Result.</b> NuScale <b>73.5</b> DEGRADED &mdash; <b>clears with no UFLS at all</b> (nadir 59.39&ndash;59.55&nbsp;Hz). Natrium <b>40.3</b> FAIL &mdash; stage&nbsp;1 trips in 27/27 and stage&nbsp;2 in 15, and takes the 30-point penalty. BWRX-300 <b>0</b> &mdash; the island collapses in every run. B: 69.7 / 39.8 / 0.')
rep('If all four go: <b>72&ndash;79 in A, 3&ndash;11 in B</b>.', 'If all four go: <b>72&ndash;73 in A, 3&ndash;11 in B</b>.')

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
rep('Each reactor&rsquo;s best catalogue configuration, 8 halls, grid-parallel.', 'Each reactor&rsquo;s best catalogue configuration, 8 halls, grid-parallel (combinations 12, 75 and 39).', 8)

# ---------------- Conclusions ----------------
rep('<div class="big">51 of 1,116</div><span>configurations pass <b>every</b> scenario. 36 of them are NuScale at 6 halls. <b>Above 6 halls, every one of the 13 that passes has a grid-forming inverter</b></span>',
    '<div class="big">56 of 1,116</div><span>configurations pass <b>every</b> scenario. 46 of them are NuScale at 6 halls. <b>Above 6 halls, all 7 that pass are Natrium grid-parallel with a grid-forming inverter</b></span>')
rep('<div class="big">97.8&ndash;99.9&nbsp;%</div>', '<div class="big">98.6&ndash;99.9&nbsp;%</div>')
rep('<div class="big" style="color:var(--tes)">$220&ndash;285</div>', '<div class="big" style="color:var(--tes)">$221&ndash;286</div>')
rep('<td>The fast layer: the flywheel is best most often, but the three options differ by about a point &mdash; and the difference is mostly MW, not technology.</td>',
    '<td>The fast layer: the flywheel is best most often, the median difference between the three is under half a point, and frequency follows MW, not technology. It decides a verdict only near a UFLS setting.</td>')
# C1
rep('the reactor explains <b>97.8&ndash;99.9&nbsp;%</b> of the variance in configuration score from 6 to 10 halls. Nine slow-storage fleets spanning +71&nbsp;% power and &minus;25&nbsp;% energy explain <b>under 1&nbsp;%</b>; the three fast layers under 0.5&nbsp;%.</p>\n        <p>The exception is above the reactor\'s rating: at 11 halls the slow-storage share rises to <b>5&ndash;8&nbsp;%</b>, because there the battery has to carry energy the reactor cannot make.</p>',
    'the reactor explains <b>98.6&ndash;99.9&nbsp;%</b> of the variance in configuration score from 6 to 10 halls. Nine slow-storage fleets spanning +71&nbsp;% power and &minus;25&nbsp;% energy explain <b>under 1&nbsp;%</b>; the three fast layers under 0.5&nbsp;%.</p>\n        <p>The exception is above the reactor\'s rating: at 11 halls the reactor explains only <b>39&ndash;52&nbsp;%</b> and the <b>fast layer 25&ndash;30&nbsp;%</b>, because there the island is short of power in the first second (NuScale with the 24&nbsp;MW supercapacitor collapses on the scram); slow storage stays at 0.5&ndash;3&nbsp;%.</p>')
rep('Catalogue means, architecture A: NuScale <b>78.1 &rarr; 63.0</b>, Natrium <b>76.3 &rarr; 64.4</b>, BWRX-300 <b>58.1 &rarr; 47.3</b> from 6 to 11 halls.',
    'Catalogue means, architecture A: NuScale <b>80.0 &rarr; 60.7</b>, Natrium <b>77.5 &rarr; 67.2</b>, BWRX-300 <b>58.6 &rarr; 46.6</b> from 6 to 11 halls.')
# C2
rep('<b>All 13 zero-fail configurations at 7&ndash;10 halls carry a grid-forming inverter</b> &mdash; Natrium at 6&ndash;10 halls grid-parallel, NuScale at 7 halls in both architectures.',
    '<b>All 7 zero-fail configurations at 7&ndash;10 halls carry a grid-forming inverter</b>, and all 7 are Natrium grid-parallel.')
rep('because S7a misses the 59.3&nbsp;Hz stage-1 setting by 11&ndash;22&nbsp;mHz without one. With an inverter installed, the fast-layer choice swings S7a by about <b>30 points</b> (Natrium, 8 halls: 33.8 with none against 63.7 with a flywheel).',
    'because Natrium&rsquo;s S7a misses the 59.3&nbsp;Hz stage-1 setting by 11&ndash;20&nbsp;mHz without one (6&ndash;10 halls). With an inverter installed, the fast-layer choice swings S7a by about <b>30 points</b> (Natrium, 8 halls: 37.8 with none against 67.9 with a flywheel).')
rep('BWRX-300 gains <b>14&ndash;19 points</b> grid-parallel, Natrium <b>6&ndash;9</b> at 6&ndash;10 halls.</p>\n        <p>The Track&nbsp;G sizing page gives the minimum inverter at every point: NuScale 50&nbsp;MW, Natrium 250&rarr;175&nbsp;MW, BWRX-300 200&rarr;350&rarr;300&nbsp;MW.</p>',
    'BWRX-300 gains <b>11&ndash;15 points</b> grid-parallel, Natrium <b>6&ndash;9</b> at 6&ndash;10 halls; NuScale scores 1&ndash;3 points lower on its small inverter than on its best catalogue battery.</p>\n        <p>The Track&nbsp;G sizing page gives the minimum inverter at every point: NuScale 25&nbsp;MW at 6&ndash;8 halls and 50&nbsp;MW at 9&ndash;11, Natrium 250&rarr;175&nbsp;MW, BWRX-300 200&rarr;400&nbsp;MW.</p>')
# C3
rep('<b>Grid-parallel with a grid-forming inverter, Natrium leads at 6&ndash;10 halls</b> and passes every scenario at all five of those sizes (82.3 &rarr; 77.9, inverter plus a flywheel or both fast layers). NuScale also passes everything at 6&ndash;7 halls, about half a point behind (81.9 and 80.6). The tie carries its 24&ndash;72&nbsp;h outage.',
    '<b>Grid-parallel with a grid-forming inverter, Natrium leads at 6&ndash;10 halls</b> and passes every scenario at all five of those sizes (83.2 &rarr; 78.4, inverter plus a fast layer). NuScale passes everything only at 6 halls, on catalogue storage, two points behind (81.1). The tie carries Natrium&rsquo;s 24&ndash;72&nbsp;h outage.')
# C4
rep('The inverter fixes the transient (S1 and S4 pass at every size with it) but the 2&nbsp;h battery reaches its floor and the dispatch sheds 200&ndash;320&nbsp;MWh.',
    'The inverter fixes the transient (with it S1 and S4 never FAIL: PASS up to 7&ndash;8 halls, DEGRADED above) but the 2&nbsp;h battery reaches its floor and the dispatch sheds 114&ndash;251&nbsp;MWh. At 10&ndash;11 halls the minimum inverter&rsquo;s island collapses on the scram, so S7b is lost as well.')
# C5
rep('Across every size the catalogue fails it 100&nbsp;% for BWRX-300, 91&nbsp;% for NuScale and 83&nbsp;% for Natrium.',
    'Across every size the catalogue fails it 100&nbsp;% for BWRX-300, 87&nbsp;% for NuScale and 83&nbsp;% for Natrium.')
rep('<b>NuScale\'s 50&nbsp;MW minimum inverter does not</b>: from 8 halls up S4 fails with any storage, which is why <b>7 halls is NuScale\'s largest zero-fail campus</b>.',
    '<b>NuScale\'s 25&ndash;50&nbsp;MW minimum inverter does not</b>: from 7 halls up S4 fails with any storage, which is why <b>6 halls is NuScale\'s largest zero-fail campus</b>.')
rep('NuScale\'s S4 failure was measured only at its 50&nbsp;MW minimum inverter; a larger inverter is the untested case.',
    'NuScale\'s S4 failure was measured only at its 25&ndash;50&nbsp;MW minimum inverter; a larger inverter is the untested case.')
# C6
rep('each added hall cuts all-in cost by <b>$18&ndash;52/MWh</b>.', 'each added hall cuts all-in cost by <b>$18&ndash;53/MWh</b>.')
rep('''          <tr><td>Natrium 10 halls, A</td><td><b>none</b></td><td><b>220&ndash;285</b></td></tr>
          <tr><td>Natrium 9 halls, A</td><td><b>none</b></td><td>241&ndash;313</td></tr>
          <tr><td>NuScale 7 halls, A</td><td><b>none</b></td><td>275&ndash;330</td></tr>
          <tr><td>NuScale 7 halls, B</td><td><b>none</b></td><td>277&ndash;333</td></tr>
          <tr><td>NuScale 9 halls, A</td><td>S4</td><td>217&ndash;261</td></tr>
          <tr><td>BWRX-300 10 halls, A</td><td>S7a</td><td>213&ndash;267</td></tr>
          <tr><td>BWRX-300 11 halls, A</td><td>S7a</td><td>194&ndash;242</td></tr>''',
    '''          <tr><td>Natrium 10 halls, A</td><td><b>none</b></td><td><b>221&ndash;286</b></td></tr>
          <tr><td>Natrium 9 halls, A</td><td><b>none</b></td><td>241&ndash;313</td></tr>
          <tr><td>NuScale 6 halls, A</td><td><b>none</b></td><td>316&ndash;381</td></tr>
          <tr><td>NuScale 7 halls, A</td><td>S4</td><td>274&ndash;330</td></tr>
          <tr><td>NuScale 9 halls, A</td><td>S4</td><td>219&ndash;262</td></tr>
          <tr><td>BWRX-300 10 halls, A</td><td>S7a, S7b</td><td>213&ndash;267</td></tr>
          <tr><td>BWRX-300 11 halls, A</td><td>S7a, S7b</td><td>198&ndash;247</td></tr>''')
# C7
rep('The cheapest design that fails nothing ($220&ndash;285/MWh, Natrium at 10 halls) costs <b>1.5&ndash;3.2&times; grid power plus a firm nuclear PPA</b>',
    'The cheapest design that fails nothing ($221&ndash;286/MWh, Natrium at 10 halls) costs <b>1.5&ndash;3.3&times; grid power plus a firm nuclear PPA</b>')
# C8
rep('The training surge (S1) and the job drain (S6) are degraded everywhere and rarely trip (S1: 6 of 81). What fails is the scram (S7a/S7b) and the black start (S4).</p>\n        <p>The worst bus voltage at any instant of any traced transient is <b>0.9468&nbsp;pu</b> at 8 halls (0.901 across every size); no run goes below 0.90&nbsp;pu, so GPU rectifier ride-through is not a concern.</p>',
    'The job drain (S6) passes in 63 of 81, and the training surge (S1) is degraded everywhere and trips in 3 of 81. What fails is the scram (S7a/S7b) and the black start (S4).</p>\n        <p>The worst bus voltage at any instant of any traced transient that holds its island is <b>0.966&nbsp;pu</b> at 8 halls (0.929 across every size), so GPU rectifier ride-through is not a concern.</p>')
rep('Verdict counts at 8 halls: <b>278 PASS / 202 DEGRADED / 168 FAIL</b> .', 'Verdict counts at 8 halls: <b>360 PASS / 123 DEGRADED / 165 FAIL</b>.')
# C9
rep('the <b>flywheel scores best in 237 (73&nbsp;%)</b>, both together in 54, the supercapacitor in 33.</p>\n        <p><b>But the margins are small.</b> The median gap between the best and worst of the three is <b>0.5 points</b> (mean 1.1, largest 5.8). Average scores: flywheel 62.4, both 62.2, supercapacitor 61.7 &mdash; against a 19-point spread between reactors.</p>',
    'the <b>flywheel scores best in 199 (61&nbsp;%)</b>, both together in 125, the supercapacitor alone in none.</p>\n        <p><b>But the margins are usually small.</b> The median gap between the best and worst of the three is <b>0.4 points</b>; the mean is 2.9 and the largest 34.1, from the few sets where the supercapacitor alone FAILs the scram. Average scores: both 65.0, flywheel 64.9, supercapacitor 62.2 &mdash; against a 19-point spread between reactors.</p>')
rep('''          <tr><td>S1 nadir, Hz</td><td>59.386</td><td>59.409</td><td><b>59.437</b></td></tr>
          <tr><td>S4 nadir, Hz</td><td>58.899</td><td>58.928</td><td><b>58.947</b></td></tr>
          <tr><td>S7a nadir, Hz</td><td>58.546</td><td>58.596</td><td><b>58.623</b></td></tr>
          <tr><td>S6 peak deviation, Hz</td><td>0.74</td><td>0.68</td><td><b>0.62</b></td></tr>
          <tr><td>S1 score</td><td>58.2</td><td>60.7</td><td><b>61.3</b></td></tr>
          <tr><td>S6 score</td><td>68.6</td><td><b>69.2</b></td><td>67.4</td></tr>''',
    '''          <tr><td>S1 nadir, Hz</td><td>59.405</td><td>59.427</td><td><b>59.454</b></td></tr>
          <tr><td>S4 nadir, Hz</td><td>58.937</td><td>58.965</td><td><b>58.985</b></td></tr>
          <tr><td>S7a nadir, Hz</td><td>58.954</td><td>59.037</td><td><b>59.082</b></td></tr>
          <tr><td>S6 peak deviation, Hz</td><td>0.84</td><td>0.78</td><td><b>0.71</b></td></tr>
          <tr><td>S1 score</td><td>59.8</td><td>61.7</td><td><b>63.7</b></td></tr>
          <tr><td>S6 score</td><td>66.6</td><td><b>75.1</b></td><td>74.0</td></tr>''')
rep('in <b>S1</b> the supercapacitor alone FAILs 24 configurations that the flywheel holds (29 that both together hold), and in <b>S4</b> the flywheel keeps 12 NuScale configurations off UFLS and both together 18. No configuration fails with the flywheel and holds with the supercapacitor alone. In S7a the extra 50&ndash;80&nbsp;mHz changes no verdict.',
    'in <b>S1</b> the supercapacitor alone FAILs 16 configurations that the flywheel holds (32 that both together hold), and in <b>S4</b> the flywheel keeps 12 NuScale configurations off UFLS, as does the pair. No configuration fails with the flywheel and holds with the supercapacitor alone. In <b>S7a</b> the choice changes 30 verdicts, most of them NuScale at 9 and 11 halls, where the campus is at or past three modules&rsquo; output and the supercapacitor alone FAILs (nadirs above exclude collapsed runs).')
rep('S7a avoids FAIL in 4 of 36 cases with no fast layer, 12 with the supercapacitor, 16 with the flywheel and <b>20 with both</b>; configurations passing every scenario: 5 / 7 / <b>9</b>.',
    'S7a avoids FAIL in 2 of 36 cases with no fast layer, 6 with the supercapacitor, 13 with the flywheel and <b>20 with both</b>; configurations passing every scenario: 1 / 1 / 5 / <b>7</b>.')

# ---------------- Findings ----------------
rep('<div class="big">278 / 202 / 168</div><span>PASS / DEGRADED / FAIL in the sweep of record. FAIL = 54 BWRX-300 island collapses + 114 runs charged a protection operation</span>',
    '<div class="big">360 / 123 / 165</div><span>PASS / DEGRADED / FAIL in the sweep of record. FAIL = 54 BWRX-300 island collapses + 111 runs charged a protection operation</span>')
rep('<div class="big">19.4 : 1.2 : 0.6</div>', '<div class="big">19.0 : 0.8 : 0.9</div>')
rep('<div class="big">51 of 1,116</div><span>configurations across all sizes', '<div class="big">56 of 1,116</div><span>configurations across all sizes')
rep('<b>NuScale 4&times;77 + 42.5&nbsp;MW flywheel + TENER 64u &mdash; 75.03</b>, with Megapack 48u and Na-ion 100u under the same pair within 0.01.',
    '<b>NuScale 4&times;77 + 42.5&nbsp;MW flywheel + Megapack 48u &mdash; 76.28</b>, with TENER 64u and Na-ion 100u under the same pair within 0.01.')
rep('<b>NuScale 74.65 &middot; Natrium 70.64 &middot; BWRX-300 55.22</b>, a 19.4-point spread against 1.2 for the fast layer and 0.6 for nine slow-storage fleets.',
    '<b>NuScale 75.96 &middot; Natrium 72.34 &middot; BWRX-300 56.91</b>, a 19.0-point spread against 0.8 for the fast layer and 0.9 for nine slow-storage fleets.')
rep('Best per reactor 75.03 / 71.19 / 56.83. <b>Natrium wins S1&ndash;S5</b> by 0.1&ndash;1.0 point; NuScale wins S6 by 1.6, <b>S7a 67.0 to 32.0</b> and S7b 100 to 93.8.',
    'Best per reactor 76.28 / 72.94 / 57.91. <b>Natrium wins S1&ndash;S6</b> by 0.04&ndash;0.8 points; NuScale wins <b>S7a 73.5 to 40.3</b> and S7b 100 to 93.8.')
rep('All 27 S7a runs collapse and S7b is zeroed with them: <b>54 of the 168 FAILs</b>.', 'All 27 S7a runs collapse and S7b is zeroed with them: <b>54 of the 165 FAILs</b>.')
rep('(nadir 59.40&ndash;59.56&nbsp;Hz). Natrium S7a trips stage&nbsp;1 in 27/27 and stage&nbsp;2 in 18. The S4 inrush trips stage&nbsp;1 in <b>all 81</b>. BWRX-300 S1 trips in 6 of 27.',
    '(nadir 59.39&ndash;59.55&nbsp;Hz). Natrium S7a trips stage&nbsp;1 in 27/27 and stage&nbsp;2 in 15. The S4 inrush trips stage&nbsp;1 in <b>all 81</b>. BWRX-300 S1 trips in 3 of 27.')
rep('<b>flywheel 42.5&nbsp;MW 67.36</b>, both 66.95, supercapacitor 66.19.', '<b>flywheel 42.5&nbsp;MW 68.77</b>, both 68.52, supercapacitor 67.92.')
rep('move the mean by 0.6 points.', 'move the mean by 0.9 points.')
rep('Worst bus voltage at any instant: <b>0.9468&nbsp;pu</b> at 8 halls, <b>0.901&nbsp;pu</b> across every size; no run below 0.90&nbsp;pu. Collapsed BWRX-300 runs carry no trace.',
    'Worst bus voltage at any instant: <b>0.966&nbsp;pu</b> at 8 halls, <b>0.929&nbsp;pu</b> across every size, in every run that holds its island. Collapsed runs are excluded: their last samples are the collapse, not a ride-through.')
rep('Islanding costs about <b>4.3 points</b> on the seven scenarios', 'Islanding costs about <b>2.8 points</b> on the seven scenarios')
rep('BWRX-300 at 8 halls needs <b>&ge;&nbsp;212&nbsp;MW</b> for current and <b>275&nbsp;MW</b> to hold the 58.7&nbsp;MW checkpoint (+58.0&nbsp;&plusmn;&nbsp;22.0&nbsp;mHz above 59.3&nbsp;Hz),',
    'BWRX-300 at 8 halls, with the current limit in the loop, collapses below ~245&nbsp;MW, is uncallable at 250 and needs <b>275&nbsp;MW</b> to hold the 58.7&nbsp;MW checkpoint (+58.9&nbsp;&plusmn;&nbsp;22.0&nbsp;mHz above 59.3&nbsp;Hz),')
rep('BWRX-300 200 / 250 / 275 / 300 / 350 / 300&nbsp;MW at 6&ndash;11 halls; Natrium 250 / 225 / 225 / 200 / 200 / 175; NuScale 50&nbsp;MW at every size.',
    'BWRX-300 200 / 250 / 275 / 300 / 350 / 400&nbsp;MW at 6&ndash;11 halls; Natrium 250 / 225 / 225 / 200 / 200 / 175; NuScale 25&nbsp;MW at 6&ndash;8 halls and 50&nbsp;MW at 9&ndash;11, valid only with a fast layer. BWRX-300&rsquo;s minima at 10&ndash;11 halls pass their ladder but collapse on both scram scenarios of record.')
rep('each added hall cuts all-in cost by $18&ndash;52/MWh. The cheapest design that passes every scenario is Natrium at 10 halls with a 200&nbsp;MW inverter, <b>$220&ndash;285/MWh</b>.',
    'each added hall cuts all-in cost by $18&ndash;53/MWh. The cheapest design that passes every scenario is Natrium at 10 halls with a 200&nbsp;MW inverter and both fast layers, <b>$221&ndash;286/MWh</b>.')
rep('NuScale&rsquo;s 50&nbsp;MW inverter clears it only up to 7 halls.', 'NuScale&rsquo;s 25&ndash;50&nbsp;MW inverter clears it only at 6 halls.')
rep('<td><b>26/26 PASS</b>, zero state leaks, on ANDES 1.10.1 and pandapower 3.5.5.</td>',
    '<td><b>42/42 PASS</b>, zero state leaks, on ANDES 1.10.1 and pandapower 3.5.5, on the current code and every record of the re-sweep.</td>')

# ---------------- What the tracks are ----------------
rep('BWRX-300 at 8 halls: <b>212&nbsp;MW</b> current floor, <b>275&nbsp;MW</b> to hold the checkpoint (+58.0&nbsp;&plusmn;&nbsp;22.0&nbsp;mHz),',
    'BWRX-300 at 8 halls: collapses below ~245&nbsp;MW with the current limit in the loop, <b>275&nbsp;MW</b> to hold the checkpoint (+58.9&nbsp;&plusmn;&nbsp;22.0&nbsp;mHz),')
rep('Islanding costs ~4.3 points of score and does not change the reactor order.', 'Islanding costs ~2.8 points of score and does not change the reactor order.')
rep('Minimum inverter: NuScale 50&nbsp;MW at every size; Natrium 175&ndash;250; BWRX-300 200&ndash;350. With an inverter, Natrium passes everything grid-parallel at 6&ndash;10 halls; NuScale leads islanded and passes everything up to 7 halls.',
    'Minimum inverter: NuScale 25&ndash;50&nbsp;MW; Natrium 175&ndash;250; BWRX-300 200&ndash;400. With an inverter, Natrium passes everything grid-parallel at 6&ndash;10 halls; NuScale leads islanded and passes everything only at 6 halls.')

# ---------------- Status & next ----------------
rep('<td>The inverter requirement (212 floor / 275&nbsp;MW / &le;&nbsp;20&nbsp;ms shed), ride-through energy, the null test.</td>',
    '<td>The inverter requirement (275&nbsp;MW at 8 halls / &le;&nbsp;20&nbsp;ms shed), ride-through energy, the null test.</td>')
rep('''      <tr><td><b>1</b></td><td><b>FP-6: rebuild every figure from the re-sweep</b> &mdash; dashboards, CSVs, Track&nbsp;G sizing and economics, Conclusions, plot plans, the final dashboard and this map; old against new for every verdict that moved.</td></tr>
      <tr><td><b>2</b></td><td><b>FP-7 and FP-8''', '''      <tr><td><b>1</b></td><td><b>FP-7 and FP-8''')
for a, b in (('3', '2'), ('4', '3'), ('5', '4'), ('6', '5')):
    rep('<tr><td><b>%s</b></td><td><b>%s' % (a, {'3': 'Track H scope', '4': 'D-int', '5': 'Design basis on the dashboard', '6': 'Re-run the MATLAB'}[a]),
        '<tr><td><b>%s</b></td><td><b>%s' % (b, {'3': 'Track H scope', '4': 'D-int', '5': 'Design basis on the dashboard', '6': 'Re-run the MATLAB'}[a]))

# ---------------- Track D sources & method ----------------
rep('holds the 58.7&nbsp;MW checkpoint at +58.0&nbsp;mHz against &plusmn;22.0</td>',
    'holds the 58.7&nbsp;MW checkpoint at +58.9&nbsp;mHz against &plusmn;22.0 (re-derived with the current limit in the loop, FP-3)</td>')

# ---------------- Final processes workbench: FP-6 to Finished ----------------
a = s.index('      <tr id="tfp-6">'); b = s.index('</tr>\n', a) + len('</tr>\n')
s = s[:a] + s[b:]
FP6 = ('      <tr id="tfp-6" style="background:rgba(63,185,80,.06)"><td><b>FP-6</b></td><td><b>Rebuild everything from the new stores.</b> '
       'Dashboards (6&ndash;11 halls, combined, islanded, validation), CSVs, Track&nbsp;G sizing and economics, Conclusions statistics, plot plans, the final dashboard, and every number on this map; old against new for every verdict that moved. '
       '<span class="note" style="margin:0">Exit: no page older than the stores. <b>Done 20 Oct</b> (<code>fp6_rebuild.py</code>, 17 steps): 32 outputs kept as <code>*_pre_FP</code>; the renderer first shown to reproduce the published pre-FP dashboard byte for byte; then every output rebuilt. '
       '<code>g5_economics</code> now reads <code>g5_minima.json</code> (BWRX-300 at 11 halls 300 &rarr; 400&nbsp;MW); the Track&nbsp;G sizing page draws its ladders from the Final-processes ladders (313 runs, current limit in the loop). '
       'The minima are published with their conditions: NuScale&rsquo;s 25&ndash;50&nbsp;MW only with a fast layer; BWRX-300 at 10&ndash;11 halls collapsing on both scram scenarios; F-1 (NuScale with the 24&nbsp;MW supercapacitor collapses at 11 halls). '
       '<b>Old against new</b> (<code>Track A/fp6_old_vs_new.json</code>): <b>768 of 8,370 runs changed verdict</b> &mdash; 436 DEGRADED&rarr;PASS, 144 PASS&rarr;DEGRADED, 86 DEGRADED&rarr;FAIL, 66 FAIL&rarr;DEGRADED, 36 PASS&rarr;FAIL; collapses 648 &rarr; 774; mean score +0.35. '
       'This map: Rev&nbsp;82, the eight scenario plots redrawn from <code>full/runs</code>. Record: <code>Track A/FP6_rebuild_20261020.md</code>.</span></td><td><span class="pill p-ok">done 20 Oct</span></td></tr>\n')
k = s.index('<b>Finished &mdash; at the bottom</b>'); e = s.index('    </table>', k)
s = s[:e] + FP6 + s[e:]
rep('<div class="big" style="color:var(--relay)">14 open</div><span>grouped first; <b>9 finished</b>, at the bottom</span>',
    '<div class="big" style="color:var(--relay)">13 open</div><span>grouped first; <b>10 finished</b>, at the bottom</span>')

# ---------------- Change log ----------------
ROW = ('      <tr><td><b>Rev 82</b><br>20 Oct 2026</td><td><b>FP-6 done: every figure rebuilt from the re-sweep on the fixed physics.</b> '
       'Dashboards, CSVs, Track&nbsp;G sizing and economics, Conclusions statistics, plot plans and the final dashboard rebuilt by <code>fp6_rebuild.py</code>; 768 of 8,370 runs changed verdict against the pre-fix stores (<code>Track A/fp6_old_vs_new.json</code>). '
       'On this map every number on Findings, Conclusions, The 8 scenarios, Scenarios &amp; studies, What the tracks are and Status &amp; next is now computed from the stores (<code>fp6_mapstats.py</code>, <code>fp6_mapstats2.py</code>), and the eight scenario plots are redrawn (combinations 12, 75, 39). '
       'Several sweep-of-record figures on Findings and The 8 scenarios had not been refreshed since the A1.9 basis; they are now current too. '
       '<b>What moved:</b> sweep of record 278 / 202 / 168 &rarr; <b>360 / 123 / 165</b>; zero-fail configurations 51 &rarr; <b>56</b> (46 NuScale at 6 halls; above 6 halls only Natrium grid-parallel with an inverter); '
       'NuScale&rsquo;s largest zero-fail campus 7 &rarr; <b>6 halls</b> (S4 fails from 7 with its 25&ndash;50&nbsp;MW inverter); S6 DEGRADED &rarr; <b>mostly PASS</b>, and Natrium now wins it; Natrium wins S1&ndash;S6, NuScale the scram cases; '
       'minimum inverters NuScale 25&nbsp;MW at 6&ndash;8 halls and BWRX-300 400&nbsp;MW at 11; cheapest zero-fail design $220&ndash;285 &rarr; <b>$221&ndash;286/MWh</b>; '
       'worst voltage 0.966&nbsp;pu at 8 halls, 0.929 across sizes (runs that hold their island); islanding cost 4.3 &rarr; 2.8 points; the fast-layer choice now changes 30 S7a verdicts. '
       'No conclusion is reversed; Conclusion 3&rsquo;s NuScale clause and Conclusion 5&rsquo;s size limit are narrowed. FP-6 moves to Finished (13 open, 10 finished).</td></tr>\n')
rep('      <tr><td><b>Rev 81</b><br>20 Oct 2026</td>', ROW + '      <tr><td><b>Rev 81</b><br>20 Oct 2026</td>')

open(D + 'project_map_Rev82.html', 'w', encoding='utf-8').write(s)
print('ok', len(s))
