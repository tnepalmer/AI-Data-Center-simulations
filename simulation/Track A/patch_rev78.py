#!/usr/bin/env python3
"""Rev 78: bring the Final processes workbench level with 17-18 Oct (first re-sweep discarded,
cache fingerprint fix, limit-not-held verdict, ladder minima).
usage: python patch_rev78.py IN.html OUT.html  (published source and STANDALONE copy)"""
import sys

R = []   # (old, new)

R.append(('Rev 77 &middot; 2026-10-18', 'Rev 78 &middot; 2026-10-18'))
R.append(('<b>Final processes: 4 fixes in the code, re-sweep running</b>',
          '<b>Final processes: 4 fixes in the code; the first re-sweep reused pre-fix transients and runs again</b>'))

BANNER_ANCHOR = ('<div class="card" style="border-color:var(--acc);border-left-width:4px;margin-bottom:12px">\n'
                 '    <b style="color:var(--acc)">17 Oct (Rev 75)')
BANNER = '''<div class="card" style="border-color:var(--relay);border-left-width:4px;margin-bottom:12px">
    <b style="color:var(--relay)">18 Oct (Rev 78) &mdash; the first re-sweep ran to completion and is discarded: it reused pre-fix transient windows. The inverter ladders stand.</b>
    <p class="note" style="margin:6px 0 8px"><b>What ran:</b> the ladders finished 17 Oct 23:56 (131&nbsp;min); the 25 stores, 9,018 runs, by 12:03 on 18 Oct; post-sweep suite 41/41. <b>What went wrong (FP-21):</b> the ANDES cache key carried the physics fingerprint only off the published state, and the re-sweep moved the published fingerprint itself &mdash; so the new physics read the windows the old physics had written. Only <b>112 windows</b> (the new inverter ratings) were computed fresh. The dispatch-side fixes landed (FP-2, FP-4, the OLTC in dispatch); the ANDES-side ones &mdash; FP-1&rsquo;s 0.187&nbsp;pu network and FP-3&rsquo;s current limit &mdash; mostly did not. Fixed: every cache entry now carries the fingerprint it was computed under. <b>Found in the fresh windows (FP-22):</b> where a 25&nbsp;MW former with no fast layer cannot hold the island, its current ran to 6&ndash;150,000&nbsp;pu with no collapse flagged; that is now an overcurrent trip.</p>
    <p class="note" style="margin:0"><b>Inverter minima with the limit in the loop</b> (direct runs, untouched by the cache): NuScale 6&ndash;8 halls 50 &rarr; <b>25&nbsp;MW</b>, only with the 25&nbsp;MW fast layer; BWRX-300 11 halls 300 &rarr; <b>400&nbsp;MW</b>; the other 13 points unchanged (BWRX-300 8 halls still 275). <b>To run, in order:</b> the regression suite (42 checks; not run since the two fixes), <code>python fp_resweep_reset.py</code> (stale stores to <code>full/*_FPstale_20261018</code>, ladders kept), <code>python fp_resweep.py</code>. Expect a much longer run than the first pass. Nothing elsewhere on this map has moved. Record: <code>Track A/FP_resweep_20261018.md</code>.</p>
  </div>

  '''
R.append((BANNER_ANCHOR, BANNER + BANNER_ANCHOR))

R.append(('<div class="stat"><div class="big">9,018</div><span>runs in the re-sweep (25 stores) after the 18-point inverter ladder</span></div>',
          '<div class="stat"><div class="big">9,018</div><span>runs in the re-sweep (25 stores). <b>First pass discarded</b> (pre-fix transients reused); to run again. The 18-point inverter ladder is done</span></div>'))

R.append(('Exit: the 18 inverter minima re-derived (<code>fp_ladders.py</code>), not assumed.</span></td><td><span class="pill p-warn">code done &middot; ladders + re-sweep</span>',
          'Exit: the 18 inverter minima re-derived (<code>fp_ladders.py</code>), not assumed.</span> '
          '<span class="note" style="margin:0"><b>Ladders done 17 Oct</b> (direct runs, unaffected by FP-21): NuScale 6&ndash;8 halls 50 &rarr; <b>25&nbsp;MW</b>, '
          'only with the 25&nbsp;MW fast layer (without one it collapses on S6); BWRX-300 11 halls 300 &rarr; <b>400&nbsp;MW</b>; the other 13 points unchanged. '
          'A limit that does not hold is now an overcurrent trip (FP-22).</span></td>'
          '<td><span class="pill p-warn">code done &middot; ladders done &middot; re-sweep</span>'))

FP5_OLD = ('Exit: 9,018 records, 0 errors, every store complete.</span></td><td><span class="pill p-def">ready to run</span></td></tr>')
FP5_NEW = ('Exit: 9,018 records, 0 errors, every store complete, on windows computed under the new physics.</span> '
           '<span class="note" style="margin:0"><b>First pass, 17&ndash;18 Oct: complete but discarded.</b> 9,018 records by 12:03 on 18 Oct, suite 41/41 after, '
           'but every run except the 112 at new inverter ratings read a pre-fix ANDES window (FP-21). <b>To run again:</b> the suite (42 checks), '
           '<code>fp_resweep_reset.py</code>, then <code>fp_resweep.py</code>. Record: <code>Track A/FP_resweep_20261018.md</code>.</span></td>'
           '<td><span class="pill p-bad">re-run required</span></td></tr>\n'
           '      <tr id="tfp-21"><td><b>FP-21</b></td><td><b>Cache keyed to the physics that computed it</b> &mdash; <i>found in FP-5</i>. '
           'The ANDES cache key carried the physics fingerprint only off the published state; the re-sweep moved the published fingerprint itself '
           '(232108d7cd &rarr; 1c847cb74c), so the new physics read the windows the old physics had written. The post-sweep suite did not catch it: '
           'no check compared the physics a window was computed under with the physics reading it. Now every entry stores its fingerprint, and an '
           'entry with none or another is a miss. <span class="note" style="margin:0">Exit: <code>check_cache_fingerprint</code> (item 5) passes; '
           'the re-sweep computed on fresh windows.</span></td><td><span class="pill p-warn">code done &middot; suite pending</span></td></tr>\n'
           '      <tr id="tfp-22"><td><b>FP-22</b></td><td><b>A current limit that does not hold is an overcurrent trip</b> &mdash; <i>found in FP-5</i>. '
           'REGF1L bounds the current <i>references</i>, not the current. In 18 records &mdash; NuScale with the 25&nbsp;MW minimum and no fast layer, '
           '6&ndash;8 halls, A and B &mdash; the current ran to 6&ndash;150,000&nbsp;pu after the first 100&nbsp;ms and no collapse check fired. '
           '<code>GFM_OVERCURRENT</code> is now charged whenever the current stays above 1.2&nbsp;pu &times; 1.005 past 100&nbsp;ms, on fresh and cached '
           'reads alike. The 18 records are kept in <code>full/_fp_limit_not_held_20261018/</code> (S3, S6 and S7a were already FAIL). A design-value '
           'study beside the minimum (<code>G5_DESIGN_MW</code>, e.g. NuScale at 50&nbsp;MW) is prepared in <code>g5_gfm.py</code>, not run. '
           '<span class="note" style="margin:0">Exit: <code>check_gfm_limit_not_held</code> passes; applied across the re-sweep.</span></td>'
           '<td><span class="pill p-warn">code done &middot; suite pending</span></td></tr>')
R.append((FP5_OLD, FP5_NEW))

R.append(('It closes when the re-sweep now running lands.</td>',
          'It closes when the re-sweep lands; its first pass reused pre-fix transients and runs again (Final processes FP-5).</td>'))
R.append(('<td><span class="pill p-warn">re-sweep running</span></td></tr>',
          '<td><span class="pill p-warn">re-sweep to run again</span></td></tr>'))
R.append(('<b>In the re-sweep now running</b> (Final processes FP-1, with the OLTC and a GSU per reactor).',
          '<b>In the re-sweep</b> (Final processes FP-1, with the OLTC and a GSU per reactor); its first pass did not apply it and runs again.'))

LOG_ANCHOR = '<tr><td><b>Rev 77</b><br>18 Oct 2026</td>'
LOG_ROW = ('<tr><td><b>Rev 78</b><br>18 Oct 2026</td><td><b>Final processes brought level with the re-sweep.</b> The ladders finished 17 Oct '
           '(NuScale 6&ndash;8 halls 50 &rarr; 25&nbsp;MW with the 25&nbsp;MW fast layer; BWRX-300 11 halls 300 &rarr; 400&nbsp;MW; 13 points unchanged). '
           'The 25 stores (9,018 runs) finished 18 Oct with the suite at 41/41, <b>but the pass is discarded</b>: the cache served pre-fix ANDES '
           'windows to every run except 112, so FP-1&rsquo;s network and FP-3&rsquo;s limit mostly did not apply. New rows <b>FP-21</b> (cache entries '
           'stamped with the physics that computed them) and <b>FP-22</b> (a current limit that does not hold is an overcurrent trip; 18 records '
           'with currents of 6&ndash;150,000&nbsp;pu). FP-5 now reads &ldquo;re-run required&rdquo;; header and Open questions no longer say '
           '&ldquo;running&rdquo;. Record: <code>Track A/FP_resweep_20261018.md</code>. No published result changed.</td></tr>\n      ')
R.append((LOG_ANCHOR, LOG_ROW + LOG_ANCHOR))


def main(src, dst):
    s = open(src, encoding="utf-8").read()
    if 'id="tfp-21"' in s:
        raise SystemExit("already patched")
    for old, new in R:
        c = s.count(old)
        if c != 1:
            raise SystemExit(f"anchor found {c}x: {old[:80]!r}")
        s = s.replace(old, new)
    open(dst, "w", encoding="utf-8", newline="").write(s)
    print("wrote", dst, len(s))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
