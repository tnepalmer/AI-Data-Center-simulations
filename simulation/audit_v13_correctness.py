"""Independent correctness probes. Does not write run stores or model caches.

Run from V13: .venv-v13/Scripts/python.exe audit_v13_correctness.py
Assertions describe the intended behavior, so confirmed defects fail loudly.
"""
import ast
import json
from pathlib import Path
import unittest
import sys
from unittest.mock import patch

import numpy as np
import v13_full_pipeline as P

ROOT = Path(__file__).resolve().parent
sim = P.sim

# Load only the changed function definitions into this test process. Importing
# duplicate model modules would create separate globals and invalidate the test.
if '--candidate' in sys.argv:
    sys.argv.remove('--candidate')
    for module, filename, names in (
        (sim, 'smr_bess_sim_v13_audit_20261105_candidate.py',
         {'validate_powerflow_v6', 'score_result_weighted'}),
        (P, 'v13_full_pipeline_audit_20261105_candidate.py', {'v12_frequency_pass'}),
    ):
        tree = ast.parse((ROOT / filename).read_text(encoding='utf-8'))
        nodes = [node for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name in names]
        assert len(nodes) == len(names)
        exec(compile(ast.Module(body=nodes, type_ignores=[]), filename, 'exec'), module.__dict__)
    sim.andes_frequency_pass = P.v12_frequency_pass


class CorrectnessAudit(unittest.TestCase):
    def _reference_function(self, filename, name, namespace):
        tree = ast.parse((ROOT / filename).read_text(encoding='utf-8'))
        node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
        scope = dict(namespace)
        exec(compile(ast.Module(body=[node], type_ignores=[]), filename, 'exec'), scope)
        return scope[name]

    def test_zero_storage_powerflow_inert(self):
        ref = ROOT / 'smr_bess_sim_v13_pre_audit_20261105_reference.py'
        if not ref.exists():
            self.skipTest('Reference is created by prepare_audit_candidate_20261105.py')
        old = self._reference_function(ref.name, 'validate_powerflow_v6', sim.__dict__)
        args = (150, 0, 0, 100, 10, 10, 0.3, False)
        old_pf, new_pf = sim.build_network_v6(308), sim.build_network_v6(308)
        self.assertEqual(old(old_pf, *args), sim.validate_powerflow_v6(new_pf, *args))

    def test_single_window_pipeline_inert(self):
        ref = ROOT / 'v13_full_pipeline_pre_audit_20261105_reference.py'
        if not ref.exists():
            self.skipTest('Reference is created by prepare_audit_candidate_20261105.py')
        old = self._reference_function(ref.name, 'v12_frequency_pass', P.__dict__)
        t = np.linspace(0, 100, 1001)
        f = 60.0 - 0.1 * np.exp(-((t - 15) / 3) ** 2)
        def fake_window(*args, **kwargs):
            return t, f, np.ones((len(t), 9)), False, True, False, {'events': [], 'loop': True}
        outputs = []
        for fn in (old, P.v12_frequency_pass):
            with patch.object(P, '_run_andes', fake_window), \
                 patch.dict(fn.__globals__, {'_run_andes': fake_window}), \
                 patch.object(sim, 'andes_frequency_pass', fn), \
                 patch.object(sim, 'DISPATCH_FEEDBACK', False):
                outputs.append(sim.run_scenario(sim.make_nuscale_set1, sim.make_ess_megapack_lg,
                    sim.scenario_3_cooling_failure(), fast_factory=sim.make_fast_sc_hd))
        for key in ('freq_hz', 'v_buses'):
            np.testing.assert_array_equal(outputs[0][key], outputs[1][key])
        for key in ('andes_nadir_hz', 'andes_nadir_rocof', 'andes_f_max_hz',
                    'andes_of_trips', 'andes_of_margin_hz', 'andes_n_tds_ok', 'cb_events'):
            self.assertEqual(outputs[0].get(key), outputs[1].get(key), key)

    def test_live_python_syntax(self):
        files = [p for p in ROOT.glob('*.py')
                 if not any(s in p.stem.lower() for s in ('_pre_', 'reference'))]
        for p in files:
            with self.subTest(file=p.name):
                ast.parse(p.read_text(encoding='utf-8-sig'), filename=str(p))
        print(f'Parsed {len(files)} root Python modules without executing them.')

    def test_battery_discharge_reduces_grid_import(self):
        pf = sim.build_network_v6(308)
        def solve(slow, fast):
            r = sim.validate_powerflow_v6(pf, 150, slow, fast,
                                         100, 10, 10, 0.3, False)
            self.assertEqual(r['pf_mode'], 'ac')
            return float(pf['net'].res_ext_grid.p_mw.sum())
        zero = solve(0, 0)
        slow = solve(25, 0)
        fast = solve(0, 25)
        charge = solve(-25, 0)
        print('Grid MW: idle', zero, 'slow discharge', slow,
              'fast discharge', fast, 'slow charge', charge)
        self.assertLess(slow, zero - 20, 'Slow discharge must supply, not consume, power')
        self.assertLess(fast, zero - 20, 'Fast discharge must supply, not consume, power')
        self.assertGreater(charge, zero + 20, 'Charging must consume power')

    def _two_windows(self):
        limits = []
        def fake_window(key, kind, smr_key, loads, dyn_events=None, trip_event='reactor'):
            limits.append(P.v12.FAST_BESS_USABLE_MWH)
            t = np.linspace(0, 100, 1001)
            f = np.full_like(t, 60.0)
            if len(limits) == 2:
                f[(t >= 15) & (t <= 80)] = 62.0
            else:
                f[(t >= 15) & (t <= 20)] = 59.9
            return t, f, np.ones((len(t), 9)), False, True, False, {'events': [], 'loop': True}
        # These are process-local patches. No production cache writes or TDS solves.
        with patch.object(P, '_run_andes', fake_window), \
             patch.object(sim, 'DISPATCH_FEEDBACK', False):
            res = sim.run_scenario(sim.make_nuscale_set1, sim.make_ess_megapack_lg,
                                   sim.scenario_1_training_surge(),
                                   fast_factory=sim.make_fast_sc_hd)
        self.assertEqual(len(limits), 2)
        return limits, res

    def test_second_window_keeps_fast_energy_limit(self):
        limits, _ = self._two_windows()
        print('Per-window usable fast energy (MWh):', limits)
        self.assertIsNotNone(limits[0])
        self.assertIsNotNone(limits[1], 'The second window silently disables fast-energy limits')

    def test_second_window_overfrequency_is_reported(self):
        _, res = self._two_windows()
        print('Second-window max:', res['andes_window2']['f_hi_hz'],
              'reported max:', res['andes_f_max_hz'], 'trips:', res['andes_of_trips'])
        self.assertEqual(res['andes_f_max_hz'], 62.0,
                         'Overall transient metrics must include the second window')
        self.assertGreater(res['andes_of_trips'], 0,
                           'A sustained second-window overfrequency must be scanned')

    def test_frequency_settle_requires_remaining_in_band(self):
        _, res = self._two_windows()
        n = len(res['freq_hz'])
        res['time_min'] = np.arange(n, dtype=float)
        res['freq_hz'] = np.full(n, 60.0)
        res['freq_hz'][2] = 59.0
        res['freq_hz'][6:10] = 59.8
        res['pf_v_min'][:] = 1.0
        res['pf_v_max'][:] = 1.0
        res['pf_v_gpu'][:] = 1.0
        res['pf_converged'][:] = True
        res['pf_mode'] = ['ac'] * n
        res['andes_window_f_lo_hz'] = None
        res['andes_window_f_hi_hz'] = None
        score = sim.score_result_weighted(res)
        print('Settling time for re-excursion at minutes 6-9:', score['settle_min'])
        self.assertGreater(score['settle_min'], 7.0,
                           'First return to band is not sustained settling')


if __name__ == '__main__':
    unittest.main(verbosity=2)
