import json, sys
D = '/tmp/claude-0/-home-claude/e375da06-cd63-52dc-9a2f-6d4f0ffe5249/scratchpad/map/'
s = open(D + 'project_map_Rev67.html', encoding='utf-8').read()
data = json.load(open('/mnt/user-data/uploads/AI Data Centers/Current V13/Track A/scnplot_tmp.json'))

def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        print('MATCH', n, '::', old[:120]); sys.exit(1)
    s = s.replace(old, new)

RX = [('NuScale', 'NuScale', '--smr'), ('Natrium', 'Natrium', '--tes'), ('BWRX-300', 'BWRX-300', '--relay')]
EVENT = {'S1': 30, 'S2': 20, 'S3': 30, 'S4': 15, 'S5': 600, 'S6': 49, 'S7a': 30, 'S7b': 30}
EVLBL = {'S1': 'job launch', 'S2': 'tie opens', 'S3': 'coolant loop trips', 'S4': 'power-on inrush',
         'S5': 'inference ripple', 'S6': 'job drain', 'S7a': 'scram', 'S7b': 'scram'}

def nice(v):
    for st in (10, 20, 25, 50, 100):
        if v / st <= 6: return st
    return 100

def plot(sid):
    d = data[sid]; base = d['NuScale']
    t = base['t']; hours = t[-1] > 600
    X0, X1, Y0, Y1 = 46, 508, 14, 196           # power panel
    xmax = t[-1]
    load_series = [base['gpu'], base['cool'], [a + b for a, b in zip(base['net'], base['bop'])]]
    ymax_data = max(max(base['load']), *(max(d[r]['smr'][1:]) for r, _, _ in RX))
    if sid in ('S7a', 'S7b'):
        ymax_data = max(ymax_data, max(d['BWRX-300']['unmet']))
    stp = nice(ymax_data * 1.08)
    ymax = stp * (int(ymax_data * 1.05 // stp) + 1)
    sx = lambda x: X0 + (X1 - X0) * x / xmax
    sy = lambda y: Y1 - (Y1 - Y0) * max(0.0, y) / ymax
    o = ['<svg viewBox="0 0 520 340" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Power and frequency, %s">' % sid]
    # grid + y labels
    for k in range(0, int(ymax) + 1, stp):
        y = sy(k)
        o.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" style="stroke:var(--line);stroke-width:1"/>' % (X0, X1, y, y))
        o.append('<text x="%d" y="%.1f" text-anchor="end" style="fill:var(--tx3);font:10px sans-serif">%d</text>' % (X0 - 5, y + 3.5, k))
    o.append('<text x="10" y="%d" transform="rotate(-90 10 %d)" text-anchor="middle" style="fill:var(--tx3);font:10px sans-serif">MW</text>' % ((Y0 + Y1) // 2, (Y0 + Y1) // 2))
    # x labels
    if hours:
        ticks = [h * 60 for h in range(0, 25, 4)]
        lab = lambda m: '%dh' % (m // 60)
    else:
        step = 30 if xmax > 100 else 15
        ticks = list(range(0, int(xmax) + 1, step))
        lab = lambda m: '%d' % m
    for m in ticks:
        o.append('<text x="%.1f" y="%d" text-anchor="middle" style="fill:var(--tx3);font:10px sans-serif">%s</text>' % (sx(m), Y1 + 13, lab(m)))
    o.append('<text x="%d" y="%d" text-anchor="end" style="fill:var(--tx3);font:10px sans-serif">%s</text>' % (X1, Y1 + 26, 'hours' if hours else 'minutes'))
    # stacked areas
    cum = [0.0] * len(t)
    for arr, col in zip(load_series, ['--gpu', '--load', '--grid']):
        top = [c + a for c, a in zip(cum, arr)]
        pts = ['%.1f,%.1f' % (sx(x), sy(y)) for x, y in zip(t, top)] + ['%.1f,%.1f' % (sx(x), sy(y)) for x, y in reversed(list(zip(t, cum)))]
        o.append('<polygon points="%s" style="fill:var(%s);fill-opacity:.28;stroke:none"/>' % (' '.join(pts), col))
        cum = top
    # event marker
    ev = EVENT[sid]
    o.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" style="stroke:var(--acc);stroke-width:1.2;stroke-dasharray:4 3"/>' % (sx(ev), sx(ev), Y0, Y1))
    anchor = 'end' if sx(ev) > 400 else 'start'
    dx = -4 if anchor == 'end' else 4
    o.append('<text x="%.1f" y="%d" text-anchor="%s" style="fill:var(--acc);font:600 10px sans-serif">%s</text>' % (sx(ev) + dx, Y0 + 9, anchor, EVLBL[sid]))
    # reactor output lines (skip t=0 initial value)
    for r, name, col in RX:
        y = d[r]['smr']; L = d[r]['load']
        i0 = next((i for i in range(1, len(y)) if y[i] <= L[i] + 1.0), 1)   # skip the dispatch start-up ramp from rated output
        pts = ' '.join('%.1f,%.1f' % (sx(x), sy(v)) for x, v in list(zip(t, y))[i0:])
        o.append('<polyline points="%s" style="fill:none;stroke:var(%s);stroke-width:1.6;stroke-linejoin:round"/>' % (pts, col))
    if sid in ('S7a', 'S7b'):
        u = d['BWRX-300']['unmet']
        pts = ' '.join('%.1f,%.1f' % (sx(x), sy(v)) for x, v in zip(t, u))
        o.append('<polyline points="%s" style="fill:none;stroke:var(--relay);stroke-width:1.4;stroke-dasharray:2 3"/>' % pts)
    o.append('<rect x="%d" y="%d" width="%d" height="%d" style="fill:none;stroke:var(--line)"/>' % (X0, Y0, X1 - X0, Y1 - Y0))
    # frequency panel
    F0, F1, G0, G1 = 46, 508, 248, 318
    fs = [d[r]['af'] for r, _, _ in RX if d[r]['af']]
    fmin = min(min(f) for f in fs); fmax = max(max(f) for f in fs)
    lo = min(fmin, 59.3) - 0.1; hi = max(fmax, 60.05) + 0.1
    tmax = max(max(d[r]['at']) for r, _, _ in RX if d[r]['at'])
    fx = lambda x: F0 + (F1 - F0) * x / tmax
    fy = lambda y: G1 - (G1 - G0) * (y - lo) / (hi - lo)
    o.append('<text x="%d" y="%d" style="fill:var(--tx2);font:600 10.5px sans-serif">The event, seconds &mdash; frequency (Hz) in the ANDES window</text>' % (F0, G0 - 8))
    for lvl, lab_ in ((60.0, '60.0'), (59.3, '59.3 UFLS 1'), (58.5, '58.5 UFLS 2')):
        if lo <= lvl <= hi:
            style = 'stroke:var(--line)' if lvl == 60.0 else 'stroke:var(--relay);stroke-dasharray:3 3;stroke-opacity:.7'
            o.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" style="%s"/>' % (F0, F1, fy(lvl), fy(lvl), style))
            o.append('<text x="%d" y="%.1f" text-anchor="end" style="fill:var(--tx3);font:9.5px sans-serif">%s</text>' % (F0 - 4, fy(lvl) + 3, lab_.split()[0]))
    for r, name, col in RX:
        if not d[r]['af']: continue
        pts = ' '.join('%.1f,%.1f' % (fx(x), fy(v)) for x, v in zip(d[r]['at'], d[r]['af']))
        o.append('<polyline points="%s" style="fill:none;stroke:var(%s);stroke-width:1.4"/>' % (pts, col))
    if not d['BWRX-300']['af']:
        o.append('<text x="%d" y="%d" text-anchor="end" style="fill:var(--relay);font:600 10px sans-serif">BWRX-300: island collapsed, no trace</text>' % (F1 - 4, G1 - 6))
    o.append('<rect x="%d" y="%d" width="%d" height="%d" style="fill:none;stroke:var(--line)"/>' % (F0, G0, F1 - F0, G1 - G0))
    o.append('<text x="%d" y="%d" text-anchor="end" style="fill:var(--tx3);font:10px sans-serif">0 &ndash; %d s</text>' % (F1, G1 + 13, round(tmax)))
    o.append('</svg>')
    leg = ('<div class="plotleg">'
           '<span><i style="background:var(--gpu)"></i>GPU</span><span><i style="background:var(--load)"></i>cooling</span>'
           '<span><i style="background:var(--grid)"></i>network + BOP</span>'
           '<span><b style="background:var(--smr)"></b>NuScale</span><span><b style="background:var(--tes)"></b>Natrium</span>'
           '<span><b style="background:var(--relay)"></b>BWRX-300</span>'
           + ('<span><b style="border-top:2px dotted var(--relay);background:none"></b>BWRX-300 unserved</span>' if sid in ('S7a', 'S7b') else '')
           + '</div>')
    cap = ('<p class="plotcap">Facility load (shaded, stacked) and reactor output (lines) over the scenario; below, frequency through the transient. Each reactor&rsquo;s best catalogue configuration, 8 halls, grid-parallel.'
           + (' Reactor output follows the load, so the lines sit on its upper edge.' if sid not in ('S7a', 'S7b', 'S4') else '')
           + (' After the scram each line is the reactor&rsquo;s surviving output; the dotted line is BWRX-300&rsquo;s unserved load.' if sid in ('S7a', 'S7b') else '')
           + (' The reactor starts warm at 5&nbsp;% and picks the campus up in stages.' if sid == 'S4' else '')
           + '</p>')
    return '      <div class="lens l-pl"><h4>Power plot</h4>\n' + ''.join(o) + leg + cap + '</div>\n'

# ---- insert plots into the 8 scenario cards ----
i0 = s.index('<section class="pane" id="scn">'); i1 = s.index('</section>', i0)
sec = s[i0:i1]
for sid in ['S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'S7a', 'S7b']:
    a = sec.index('<!-- %s -->' % sid)
    b = sec.index('<div class="trk-b">', a)
    sec = sec[:b] + '<div class="trk-b wplot">' + sec[b + len('<div class="trk-b">'):]
    c = sec.index('\n    <div class="trk-f">', a)
    k = sec.rindex('</div>', a, c)
    sec = sec[:k] + plot(sid).lstrip() + '    ' + sec[k:]
s = s[:i0] + sec + s[i1:]

rep('  .flow.seven .step{',
    '''  .trk-b.wplot{grid-template-columns:repeat(3,minmax(190px,1fr)) minmax(400px,1.7fr)}
  @media (max-width:1150px){.trk-b.wplot{grid-template-columns:repeat(auto-fit,minmax(280px,1fr))}}
  .l-pl h4{color:var(--acc)} .l-pl svg{margin:2px 0 6px}
  .plotleg{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:10.5px;color:var(--tx2);margin:0 0 6px}
  .plotleg i{width:10px;height:10px;border-radius:2px;display:inline-block;margin-right:4px;vertical-align:-1px;opacity:.55}
  .plotleg b{width:14px;height:2px;display:inline-block;margin-right:4px;vertical-align:3px}
  .plotcap{font-size:11px;color:var(--tx3);margin:0}
  .subtabs{display:flex;gap:6px;margin:4px 0 18px;flex-wrap:wrap}
  .subtab{background:var(--panel);border:1px solid var(--line);color:var(--tx2);font:inherit;font-size:12px;font-weight:600;
    padding:5px 13px;border-radius:16px;cursor:pointer}
  .subtab:hover{color:var(--tx)} .subtab.on{color:#0b0e13;background:var(--acc);border-color:var(--acc)}
  .subpane{display:none} .subpane.on{display:block}
  .flow.seven .step{''')

# ---- workbenches: one tab, lettered sub-tabs ----
rep('''  <button class="tab" data-p="ta">Track A workbench</button>
  <button class="tab" data-p="tc">Track C workbench</button>
  <button class="tab" data-p="tf">Track F workbench</button>
  <button class="tab" data-p="td">Track D workbench</button>
  <button class="tab" data-p="tg">Track G workbench</button>
''', '''  <button class="tab" data-p="wb">Workbenches</button>
''')
blocks = {}
for pid, marker in [('ta', '<!-- ============ TRACK A WORKBENCH ============ -->'), ('tc', '<!-- ============ TRACK C WORKBENCH ============ -->'),
                    ('tf', '<!-- ============ OUTSTANDING ============ -->\n<!-- ============ TRACK F WORKBENCH ============ -->'),
                    ('td', '<!-- ============ TRACK D WORKBENCH ============ -->'), ('tg', '<!-- ============ TRACK G WORKBENCH ============ -->')]:
    a = s.index(marker)
    b = s.index('</section>', s.index('id="%s">' % pid)) + len('</section>')
    blk = s[a:b]
    rep(blk, '')
    blk = blk.replace('<section class="pane" id="%s">' % pid, '<section class="subpane" id="%s">' % pid)
    blocks[pid] = blk
order = ['ta', 'tc', 'td', 'tf', 'tg']
blocks['ta'] = blocks['ta'].replace('<section class="subpane" id="ta">', '<section class="subpane on" id="ta">')
WB = ('<!-- ============ WORKBENCHES ============ -->\n<section class="pane" id="wb">\n'
      '  <h2>Workbenches</h2>\n'
      '  <p class="note">Each track&rsquo;s working record &mdash; sub-tasks, decisions, open items and dated notes, kept as the work happened. Pick a track.</p>\n'
      '  <div class="subtabs">\n'
      + ''.join('    <button class="subtab%s" data-s="%s" title="Track %s workbench">%s</button>\n' % (' on' if p == 'ta' else '', p, p[1].upper(), p[1].upper()) for p in order)
      + '  </div>\n' + '\n'.join(blocks[p] for p in order) + '\n</section>\n\n')
anchor = '<section class="pane" id="out">'
k = s.index(anchor)
s = s[:k] + WB + s[k:]
rep('''<script>
document.querySelectorAll('.tab').forEach(function(t){''', '''<script>
document.querySelectorAll('.subtab').forEach(function(t){
  t.addEventListener('click', function(){
    document.querySelectorAll('.subtab').forEach(function(x){x.classList.remove('on')});
    document.querySelectorAll('.subpane').forEach(function(x){x.classList.remove('on')});
    t.classList.add('on');
    document.getElementById(t.dataset.s).classList.add('on');
  });
});
document.querySelectorAll('.tab').forEach(function(t){''')

ROW = '''      <tr><td><b>Rev 68</b><br>15 Oct 2026</td><td><b>Power plots on The 8 scenarios, and one Workbenches tab (Nathan).</b> Each scenario card gains a fourth column: facility load over the scenario (GPU, cooling, network + BOP, stacked), each reactor&rsquo;s output, the event marked, and below it frequency through the ANDES transient with the UFLS settings. Data: each reactor&rsquo;s best catalogue configuration at 8 halls, architecture A, read from <code>full/runs</code> (combos 15, 66, 37). The five track workbench tabs are now one <b>Workbenches</b> tab with lettered sub-tabs A, C, D, F, G; their content is unchanged.</td></tr>
'''
rep('      <tr><td><b>Rev 67</b><br>15 Oct 2026</td>', ROW + '      <tr><td><b>Rev 67</b><br>15 Oct 2026</td>')
rep('Rev 67 &middot; 2026-10-15 &middot;', 'Rev 68 &middot; 2026-10-15 &middot;')
open(D + 'project_map_Rev68.html', 'w', encoding='utf-8').write(s)
print('ok', len(s))
