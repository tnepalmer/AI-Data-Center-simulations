"""Read-only result-store audit; writes only its own review evidence JSON."""
from pathlib import Path
import collections
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[1]

def main():
    stores = sorted(p for p in (ROOT / 'full').iterdir()
                    if p.is_dir() and re.fullmatch(r'runs(?:_[AB](?:_h(?:6|7|8|9|10|11)(?:_gfm)?)?)?', p.name))
    out = {'scope': 'Stored JSON inspection only; no physics simulation', 'stores': {}}
    for store in stores:
        counts = collections.Counter()
        fps = collections.Counter()
        versions = collections.Counter()
        groups = collections.defaultdict(set)
        issues = []
        missing_versions = 0
        for p in sorted(store.glob('*.json')):
            try:
                d = json.loads(p.read_text(encoding='utf-8'), parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))
                counts[d.get('verdict', '<missing>')] += 1
                cfg = d.get('run_config') or {}
                fps[cfg.get('physics_fp', '<missing>')] += 1
                versions[cfg.get('andes_version', '<missing>')] += 1
                missing_versions += 'andes_version' not in cfg
                tag = d['scenario'].split(':')[0]
                groups[d['combo_id']].add(tag)
                arch = 'B' if store.name.startswith('runs_B') else 'A'
                hall_match = re.search(r'_h(\d+)', store.name)
                halls = int(hall_match[1]) if hall_match else 8
                if d.get('architecture') != arch or d.get('campus_halls') != halls:
                    issues.append([p.name, 'architecture/campus mismatch'])
                if not isinstance(d.get('weighted_score'), (float, int)) or not 0 <= d['weighted_score'] <= 100:
                    issues.append([p.name, 'invalid score'])
            except Exception as exc:
                issues.append([p.name, str(exc)])
        expected = {'S1', 'S3', 'S4', 'S5', 'S6', 'S7a', 'S7b'}
        if not store.name.startswith('runs_B'):
            expected.add('S2')
        for combo, tags in groups.items():
            if tags != expected:
                issues.append([combo, 'incomplete scenario set', sorted(tags)])
        out['stores'][store.name] = dict(records=sum(counts.values()), combos=len(groups), verdicts=dict(counts),
            physics_fingerprints=dict(fps), andes_versions=dict(versions), missing_solver_version=missing_versions, issues=issues)
        print(store.name, sum(counts.values()), dict(counts), dict(fps), 'issues', len(issues), flush=True)
    a, b = ROOT / 'full/runs', ROOT / 'full/runs_A'
    names_a, names_b = {p.name for p in a.glob('*.json')}, {p.name for p in b.glob('*.json')}
    out['A_control'] = {'same_filenames': names_a == names_b,
        'byte_differences': [n for n in sorted(names_a & names_b)
            if hashlib.sha256((a/n).read_bytes()).digest() != hashlib.sha256((b/n).read_bytes()).digest()]}
    stats = json.loads((ROOT / 'Conclusions/conclusions_stats.json').read_text())
    out['conclusions'] = {k: stats[k] for k in ['n_runs', 'n_unique', 'n_combinations', 'verdicts_all', 'zero_fail_total', 'zero_fail']}
    out['total_records_with_A_control'] = sum(s['records'] for s in out['stores'].values())
    out['distinct_records_excluding_A_control'] = sum(s['records'] for n,s in out['stores'].items() if n != 'runs_A')
    target = Path(__file__).with_suffix('.json')
    target.write_text(json.dumps(out, indent=2), encoding='utf-8')
    print('A control', out['A_control'], flush=True)
    print('Totals', out['total_records_with_A_control'], out['distinct_records_excluding_A_control'], flush=True)

if __name__ == '__main__':
    main()
