"""FP-6: regenerate the 8-scenario power/frequency plots on the project map from full/runs (sweep of record)."""
import ast, glob, json, os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
COMBOS = {'NuScale': 12, 'Natrium': 75, 'BWRX-300': 39}
SC = ['S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'S7a', 'S7b']
data = {}
for sid in SC:
    data[sid] = {}
    for rx, c in COMBOS.items():
        f = glob.glob('full/runs/%03d__%s_*.json' % (c, sid))
        assert len(f) == 1, (c, sid, f)
        r = json.load(open(f[0]))
        assert r['smr'].startswith(rx), (rx, r['smr'])
        tr = r.get('andes_trace') or {}
        data[sid][rx] = dict(label=r['combo_label'], score=r['weighted_score'], verdict=r['verdict'],
                             t=r['time_min'], gpu=r['gpu_mw'], cool=r['cool_mw'], net=r['net_mw'], bop=r['bop_mw'],
                             load=r['load'], smr=r['smr_mw'], unmet=r['unmet_mw'],
                             at=tr.get('t') or [], af=tr.get('f') or [], collapsed=bool(r.get('andes_collapsed')))
src = open('Track A/map_build68_scenario_plots.py', encoding='utf-8').read()
tree = ast.parse(src)
keep = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name in ('nice', 'plot')) or
        (isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') in ('RX', 'EVENT', 'EVLBL'))]
g = {'data': data}
exec(compile(ast.Module(body=keep, type_ignores=[]), 'plots', 'exec'), g)
out = {sid: g['plot'](sid) for sid in SC}
summ = {sid: {rx: [v['score'], v['verdict'], v['collapsed']] for rx, v in data[sid].items()} for sid in SC}
json.dump({'plots': out, 'summary': summ, 'combos': COMBOS,
           'labels': {rx: data['S1'][rx]['label'] for rx in COMBOS}}, open('Track A/fp6_scnplots.json', 'w'))
print(json.dumps(summ))
