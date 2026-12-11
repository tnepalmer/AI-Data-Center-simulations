"""A4-e PREDICTION (arithmetic, written before the re-sweep).
Rule predicted: a transient-scored run gains a -30 penalty iff it is not
already hard-tripped and its stored ROTOR f_min < 59.3 Hz (stored ufls_stage1).
The re-sweep will instead charge ANDES relay events scanned on the bus-8
island signal with the 6-cycle delay; differences between the two are the
test of this prediction."""
import json, glob, os, sys, collections
sys.path.insert(0, '.')
import smr_bess_sim_v13 as sim
CB = sim.CB_PENALTY
out = {}
for store in ['full/runs_A', 'full/runs_B']:
    recs = [json.load(open(f)) for f in sorted(glob.glob(store + '/*.json'))]
    groups = collections.defaultdict(list); charged = collections.Counter()
    for r in recs:
        m = r['metrics']; ws = r['weighted_score']
        trans = r.get('score_basis', m.get('score_basis')) != 'adequacy' and not r['scenario'].startswith('S7b')
        if trans and not sim.hard_cb_trip(r) and m.get('ufls_stage1'):
            raw = m.get('raw_score', ws)
            new = max(0.0, raw - CB)
            # collapse/verdict caps are unchanged; only the penalty moves
            ws_new = min(ws, new)
            charged[(r['scenario'][:3].rstrip(':'), r['smr'].split()[0])] += 1
        else:
            ws_new = ws
        groups[r['combo_label']].append((r['scenario'], ws, ws_new, r['smr'].split()[0]))
    rows = []
    for lab, g in groups.items():
        names = [x[0] for x in g]
        rows.append((lab, g[0][3], round(sim.weighted_avg_score(names, [x[1] for x in g]), 2),
                     round(sim.weighted_avg_score(names, [x[2] for x in g]), 2)))
    best = {}
    for lab, smr, a, b in rows:
        for i, v in ((0, a), (1, b)):
            k = (smr, i)
            if k not in best or v > best[k][1]: best[k] = (lab, v)
    out[store] = dict(charged={f'{k[0]} {k[1]}': v for k, v in sorted(charged.items())},
                      best_before={s: best[(s, 0)] for s in ('NuScale', 'Natrium', 'BWRX-300')},
                      best_after={s: best[(s, 1)] for s in ('NuScale', 'Natrium', 'BWRX-300')},
                      mean_shift=round(sum(b - a for _, _, a, b in rows) / len(rows), 3))
print(json.dumps(out, indent=1))
json.dump(out, open('Track D/a4e/a4e_prediction.json', 'w'), indent=1)
