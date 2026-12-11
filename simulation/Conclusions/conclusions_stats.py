"""conclusions_stats.py -- 13 Oct 2026. Reads the stored G5 compact rows (all 8,370 runs:
catalogue at 6-11 halls both architectures, plus the grid-forming option) and computes the
statistics the project map's Conclusions tab quotes. Reads stored results only; nothing is
re-simulated. Output: conclusions_stats.json beside this file."""
import json, os, statistics as st
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(HERE, '..', 'Track G')
rows = json.load(open(os.path.join(G, 'g5_rows_device.json'))) + json.load(open(os.path.join(G, 'g5_rows_cloud.json')))
R = lambda s: 'NuScale' if s.startswith('NuScale') else ('BWRX-300' if s.startswith('BWRX') else 'Natrium')
SC = lambda s: s.split(':')[0]
out = {'n_runs': len(rows)}
# de-duplicate (store, combo, scenario) in case device and cloud overlap
seen = {}
for r in rows:
    seen[(r['store'], r['architecture'], r['campus_halls'], r['combo_id'], SC(r['scenario']))] = r
rows = list(seen.values()); out['n_unique'] = len(rows)
cnt = defaultdict(int)
for r in rows: cnt[(r['architecture'], r['campus_halls'], 'gfm' if r['gfm'] else 'cat')] += 1
out['runs_by_set'] = {f'{a}|{h}|{k}': v for (a, h, k), v in sorted(cnt.items())}
out['verdicts_all'] = {v: sum(1 for r in rows if r['verdict'] == v) for v in ('PASS', 'DEGRADED', 'FAIL')}
# per combination: weighted mean + fails
combos = defaultdict(list)
for r in rows: combos[(r['architecture'], r['campus_halls'], r['gfm'], r['combo_id'])].append(r)
C = []
for (a, h, g, cid), rs in combos.items():
    w = sum(x['scenario_weight'] or 1 for x in rs)
    sc = sum((x['weighted_score'] or 0) * (x['scenario_weight'] or 1) for x in rs) / w
    C.append(dict(arch=a, halls=h, gfm=g, combo=cid, reactor=R(rs[0]['smr']), fast=rs[0]['fast'], ess=rs[0]['ess'],
                  n=len(rs), score=round(sc, 2), fails=sorted(SC(x['scenario']) for x in rs if x['verdict'] == 'FAIL')))
out['n_combinations'] = len(C)
# zero-fail configurations
zf = defaultdict(list)
for c in C:
    if not c['fails']: zf[(c['arch'], c['halls'], c['reactor'])].append(c)
out['zero_fail'] = {f'{a}|{h}|{rx}': dict(n=len(v), n_gfm=sum(1 for c in v if c['gfm']), best=max(c['score'] for c in v))
                    for (a, h, rx), v in sorted(zf.items())}
out['zero_fail_total'] = sum(len(v) for v in zf.values())
# what fails: per scenario, share of FAIL verdicts, catalogue vs gfm
fs = defaultdict(lambda: [0, 0])
for r in rows:
    k = (SC(r['scenario']), R(r['smr']), 'gfm' if r['gfm'] else 'cat'); fs[k][1] += 1
    if r['verdict'] == 'FAIL': fs[k][0] += 1
out['fail_rate'] = {f'{s}|{rx}|{k}': round(f / n, 3) for (s, rx, k), (f, n) in sorted(fs.items())}
# variance decomposition in the catalogue: how much of combo-score spread is reactor vs fast vs slow ESS
dec = {}
for a in 'AB':
    for h in range(6, 12):
        cs = [c for c in C if c['arch'] == a and c['halls'] == h and not c['gfm']]
        if not cs: continue
        tot = st.pvariance([c['score'] for c in cs]); mu = st.mean(c['score'] for c in cs)
        def between(key):
            g = defaultdict(list)
            for c in cs: g[c[key]].append(c['score'])
            return sum(len(v) * (st.mean(v) - mu) ** 2 for v in g.values()) / len(cs)
        within = defaultdict(list)
        for c in cs: within[c['reactor']].append(c['score'])
        dec[f'{a}|{h}'] = dict(total_var=round(tot, 2), reactor_share=round(between('reactor') / tot, 3),
                              fast_share=round(between('fast') / tot, 4), ess_share=round(between('ess') / tot, 4),
                              within_reactor_range=round(max(max(v) - min(v) for v in within.values()), 2))
out['catalogue_variance'] = dec
# grid-forming gain: best gfm minus best catalogue per reactor/size/arch
gain = {}
for a in 'AB':
    for h in range(6, 12):
        for rx in ('NuScale', 'BWRX-300', 'Natrium'):
            cat = [c for c in C if c['arch'] == a and c['halls'] == h and c['reactor'] == rx and not c['gfm']]
            gf = [c for c in C if c['arch'] == a and c['halls'] == h and c['reactor'] == rx and c['gfm']]
            if cat and gf:
                bc = max(cat, key=lambda c: c['score']); bg = max(gf, key=lambda c: c['score'])
                gain[f'{a}|{h}|{rx}'] = dict(cat=bc['score'], cat_fails=bc['fails'], gfm=bg['score'], gfm_fails=bg['fails'],
                                             gfm_fast=bg['fast'], delta=round(bg['score'] - bc['score'], 2))
out['gfm_gain'] = gain
# best overall per arch/size
best = {}
for a in 'AB':
    for h in range(6, 12):
        cs = [c for c in C if c['arch'] == a and c['halls'] == h]
        b = max(cs, key=lambda c: (len(c['fails']) == 0, c['score']))
        best[f'{a}|{h}'] = dict(reactor=b['reactor'], gfm=b['gfm'], fast=b['fast'], ess=b['ess'], score=b['score'], fails=b['fails'])
out['best_zero_fail_first'] = best
# scenario means across everything (catalogue, A, 8 halls) for the record view
sm = defaultdict(list)
for r in rows:
    if r['architecture'] == 'A' and r['campus_halls'] == 8 and not r['gfm']:
        sm[SC(r['scenario'])].append(r)
out['record_8h_A'] = {s: dict(mean=round(st.mean(x['weighted_score'] for x in v), 1),
                              P=sum(x['verdict'] == 'PASS' for x in v), D=sum(x['verdict'] == 'DEGRADED' for x in v),
                              F=sum(x['verdict'] == 'FAIL' for x in v)) for s, v in sorted(sm.items())}
json.dump(out, open(os.path.join(HERE, 'conclusions_stats.json'), 'w'), indent=1)
print(json.dumps({k: out[k] for k in ('n_runs', 'n_unique', 'n_combinations', 'verdicts_all', 'zero_fail_total')}))
print('record 8h A', out['record_8h_A'])
for k, v in out['zero_fail'].items(): print('ZF', k, v)
for k, v in out['catalogue_variance'].items(): print('VAR', k, v)
for k, v in out['best_zero_fail_first'].items(): print('BEST', k, v)
