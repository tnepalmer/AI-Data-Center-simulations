#!/usr/bin/env python3
"""Rev 81: FP-23 decided -- the design-value study is skipped and moved to Future ideas (idea 10);
the minima are published as they stand, with their conditions.
usage: python patch_rev81.py IN.html OUT.html"""
import re, sys


def sub(s, old, new, n=1):
    c = s.count(old)
    if c != n:
        raise SystemExit(f"anchor found {c}x (want {n}): {old[:90]!r}")
    return s.replace(old, new)


def in_row(s, row_id, old, new):
    i = s.index(f'id="{row_id}"')
    j = s.index('</tr>', i)
    seg = s[i:j]
    if seg.count(old) != 1:
        raise SystemExit(f"{row_id}: {old[:60]!r} found {seg.count(old)}x")
    return s[:i] + seg.replace(old, new) + s[j:]


def cut_row(s, marker):
    i = s.index(marker)
    a = s.rindex('<tr', 0, i)
    b = s.index('</tr>', i) + len('</tr>')
    while b < len(s) and s[b] in ' \n':
        b += 1
    return s[:a] + s[b:]


IDEA_ROW = ('      <tr><td><b>10</b></td><td>Inverter design values a customer can build to</td>'
            '<td>Track&nbsp;G sizing ladders, the 19 Oct re-sweep, the design mode in <code>g5_gfm.py</code></td></tr>\n')

IDEA_CARD = '''  <div class="trk">
    <div class="trk-h"><b style="color:var(--acc)">10 &middot; Inverter design values a customer can build to</b><span class="sub2">a rating that survives every scenario, not just the sizing test</span></div>
    <div class="trk-b">
      <div class="lens l-pw"><h4>What the customer gets</h4>
        <p>A grid-forming inverter rating to put in a procurement spec that holds the island through every scenario, not only the one it was sized on. And two design rules that fall out of it: <b>NuScale&rsquo;s inverter needs a fast layer</b>, and <b>the largest campus a single BWRX-300 can carry islanded through a scram</b> &mdash; 9 halls (about 267&nbsp;MW), if the BWRX-300 result holds up.</p></div>
      <div class="lens l-cd"><h4>What already exists</h4>
        <p>The minimum inverter for every reactor and campus size, from the sizing ladders, and the 19 Oct runs showing where it is not enough: NuScale with no fast layer collapses at every size; BWRX-300&rsquo;s 350 and 400&nbsp;MW at 10 and 11 halls collapse on both scram scenarios with every fast layer. A design-value mode in <code>g5_gfm.py</code> steps a rating up into separate stores, leaving the stores of record untouched.</p></div>
      <div class="lens l-ly"><h4>What is missing</h4>
        <p>First, a check of why the BWRX-300 ladder passes 350&nbsp;MW at 10 halls while the scenario runs collapse at the same rating &mdash; the two set up the scram differently somewhere (retained load, shed timing or starting state), and a modelling mismatch must not be hidden by a bigger number. Then the step-up runs: about a day or two of PC time for every failing case, half a day to a day for BWRX-300 alone.</p></div>
    </div>
    <div class="trk-f"><b>Why it matters:</b> a minimum that collapses in a real scenario is a number nobody can build to; each 25&nbsp;MW of inverter is $4&ndash;10&nbsp;M, and an island collapse darkens the whole campus at $0.23&ndash;1.06&nbsp;M per hour.</div>
  </div>

'''


def main(src, dst):
    s = open(src, encoding="utf-8").read()
    if "10 &middot; Inverter design values" in s:
        raise SystemExit("already patched")

    # ── Future ideas: idea 10 under Credibility ──
    i = s.index('<tr><td><b>8</b></td><td>An owner&rsquo;s-engineer feasibility package</td>')
    j = s.index('</tr>', i) + len('</tr>\n')
    s = s[:j] + IDEA_ROW + s[j:]
    s = sub(s, '  <h3>If this becomes a business</h3>', IDEA_CARD + '  <h3>If this becomes a business</h3>')

    # ── Final processes: FP-23 decided -> Finished ──
    s = in_row(s, "tfp-23", '<span class="pill p-warn">decision</span>', '<span class="pill p-ok">decided 20 Oct</span>')
    s = in_row(s, "tfp-23", 'Exit: the decision recorded, and the Track&nbsp;G sizing page built on it.</span>',
               'Exit: the decision recorded, and the Track&nbsp;G sizing page built on it.</span> <span class="note" style="margin:0"><b>Decided 20 Oct:</b> the design-value study is skipped and kept as Future idea 10. The minima are published as they stand, with their conditions (FP-6).</span>')
    i = s.index('<tr id="tfp-23"')
    j = s.index('</tr>', i) + len('</tr>')
    row = s[i:j]
    k = j
    while k < len(s) and s[k] in ' \n':
        k += 1
    s = s[:i] + s[k:]
    row = row.replace('<tr id="tfp-23">', '<tr id="tfp-23" style="background:rgba(63,185,80,.06)">', 1)
    t = s.index('id="tfp-14"')
    t = s.index('</tr>', t) + len('</tr>')
    s = s[:t] + '\n      ' + row + s[t:]
    s = in_row(s, "tfp-6", '<span class="pill p-warn">next &middot; after FP-23</span>', '<span class="pill p-warn">next</span>')
    s = in_row(s, "tfp-6", 'At 11 halls it carries F-1:',
               'It publishes the inverter minima as they stand, with their conditions: NuScale&rsquo;s valid only with a fast layer; BWRX-300 at 10 and 11 halls marked as collapsing on both scram scenarios. At 11 halls it also carries F-1:')
    s = sub(s, '<div class="stat"><div class="big" style="color:var(--relay)">15 open</div><span>grouped first; <b>8 finished</b>, at the bottom</span></div>',
            '<div class="stat"><div class="big" style="color:var(--relay)">14 open</div><span>grouped first; <b>9 finished</b>, at the bottom</span></div>')

    # ── Open questions: FP-23 closed ──
    a = s.index('<section class="pane" id="out">')
    b = s.index('</section>', a)
    pane = cut_row(s[a:b], '<td><b>FP-23</b></td>')
    pane = sub(pane, '<div class="stat"><div class="big">3</div><span>open questions</span></div>',
               '<div class="stat"><div class="big">2</div><span>open questions</span></div>')
    s = s[:a] + pane + s[b:]
    s = sub(s, '<b>open questions: 3</b>', '<b>open questions: 2</b>')
    s = sub(s, '<div class="stat"><div class="big">3</div><span>open questions</span></div>',
            '<div class="stat"><div class="big">2</div><span>open questions</span></div>')

    # ── Status & next: drop the decision item, renumber ──
    a = s.index('<h3>Next</h3>')
    b = s.index('</table>', a)
    blk = s[a:b]
    items = re.findall(r'<tr><td><b>(\d)</b></td><td>(.*?)</td></tr>', blk)
    if not items or 'Decide FP-23' not in items[0][1]:
        raise SystemExit("Next table not as expected")
    first = blk.index('<tr><td><b>1</b>')
    rows = '\n      '.join(f'<tr><td><b>{n}</b></td><td>{t}</td></tr>' for n, (_, t) in enumerate(items[1:], 1))
    s = s[:a] + blk[:first] + rows + '\n    ' + s[b:]

    # ── Change log: closed questions + Rev 81 ──
    s = sub(s, '      <tr><td><b>A2.3-d</b></td><td>MV bus arrangement for fault duty</td>',
            '      <tr><td><b>FP-23</b></td><td>Do the grid-forming minima stand, or are they replaced by design values?</td><td>They stand, published with their conditions: NuScale&rsquo;s only with a fast layer; BWRX-300 at 10&ndash;11 halls collapses on both scram scenarios. The design-value study is skipped and kept as Future idea 10.</td><td>20 Oct</td></tr>\n'
            '      <tr><td><b>A4-d</b></td><td>Make the settling-frequency score continuous</td><td>Done as Final processes FP-2: the threshold crossing is interpolated, with the UFLS dispatch shed aligned; in the 19 Oct re-sweep.</td><td>19 Oct</td></tr>\n'
            '      <tr><td><b>A2.3-d</b></td><td>MV bus arrangement for fault duty</td>')
    s = sub(s, 'Rev 80 &middot; 2026-10-20', 'Rev 81 &middot; 2026-10-20')
    s = sub(s, '<tr><td><b>Rev 80</b><br>20 Oct 2026</td>',
            '<tr><td><b>Rev 81</b><br>20 Oct 2026</td><td><b>FP-23 decided: the design-value study is skipped.</b> The grid-forming minima are published as they stand, with their conditions (NuScale&rsquo;s only with a fast layer; BWRX-300 at 10&ndash;11 halls collapsing on both scram scenarios), in the FP-6 rebuild. The study, and the check of why the BWRX-300 ladder and scenario runs disagree, become <b>Future idea 10</b>, &ldquo;Inverter design values a customer can build to&rdquo;. FP-23 moves to Finished on the workbench (14 open, 9 finished); Open questions 3 &rarr; 2; FP-23 and A4-d added to the closed questions; Status &amp; next drops the decision item. No result changed.</td></tr>\n'
            '      <tr><td><b>Rev 80</b><br>20 Oct 2026</td>')

    open(dst, "w", encoding="utf-8", newline="").write(s)
    print("wrote", dst, len(s))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
