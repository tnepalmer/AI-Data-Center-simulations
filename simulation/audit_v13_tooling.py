"""Regression tests for audit tooling fixes; never modify production run stores."""
import ast
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import arch_v13 as arch
import run_v13_full as full
import run_v13_arch as arm

ROOT = Path(__file__).resolve().parent


class ToolingAudit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'record.json'
        self.record = json.loads(next((ROOT / 'full/runs').glob('*.json')).read_text())

    def check_record(self):
        return arch.resume_record_exists(str(self.path), self.record['combo_id'],
            self.record['scenario'], 'A', full.RUN_CONFIG)

    def test_valid_historical_record_and_missing_file(self):
        self.assertFalse(self.check_record())
        self.path.write_text(json.dumps(self.record), encoding='utf-8')
        self.assertTrue(self.check_record())

    def test_corrupt_resume_is_refused_and_preserved(self):
        self.path.write_text('{"partial":', encoding='utf-8')
        with self.assertRaisesRegex(RuntimeError, 'preserved'):
            self.check_record()
        self.assertEqual(self.path.read_text(), '{"partial":')

    def test_stale_or_incomplete_resume_is_refused(self):
        for key, value in (('physics_fp', 'wrong'), ('campus_halls', 9),
                           ('dispatch_grid_import', False)):
            row = json.loads(json.dumps(self.record))
            row['run_config'][key] = value
            self.path.write_text(json.dumps(row), encoding='utf-8')
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                self.check_record()
        row['weighted_score'] = None
        self.path.write_text(json.dumps(row), encoding='utf-8')
        with self.assertRaises(RuntimeError):
            self.check_record()

    def test_nonfinite_resume_is_refused(self):
        self.path.write_text('{"weighted_score": NaN}', encoding='utf-8')
        with self.assertRaisesRegex(RuntimeError, 'non-finite'):
            self.check_record()

    def test_unknown_regression_check_exits_nonzero(self):
        out = subprocess.run([sys.executable, str(ROOT / 'run_v13_regression.py'),
                              '--check=definitely_not_a_check'], capture_output=True)
        self.assertEqual(out.returncode, 2)
        self.assertIn(b'invalid choice', out.stderr)

    def test_completed_sweep_is_inert_against_reference(self):
        # Compare the successful resume path to the exact pre-fix main body.
        for driver in (full, arm):
            ref = ROOT / (driver.__name__ + '_pre_audit_20261105_reference.py')
            tree = ast.parse(ref.read_text(encoding='utf-8'))
            node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
            scope = dict(driver.__dict__)
            exec(compile(ast.Module(body=[node], type_ignores=[]), str(ref), 'exec'), scope)
            texts = []
            for fn in (scope['main'], driver.main):
                out = io.StringIO()
                with patch.object(driver.mp, 'Pool', side_effect=AssertionError('must not spawn')), \
                     contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as stop:
                    fn()
                self.assertEqual(stop.exception.code, 0)
                texts.append(out.getvalue())
            self.assertEqual(texts[0], texts[1], driver.__name__)

    def test_budget_stop_is_nonzero_and_writes_only_finished_result(self):
        for driver in (full, arm):
            pool = MagicMock()
            pool.imap_unordered.return_value = iter([(1, 'S3', {'weighted_score': 80, 'verdict': 'PASS'}, None)])
            cm = MagicMock()
            cm.__enter__.return_value = pool
            scenarios = [lambda: {'short_name': 'S3'}, lambda: {'short_name': 'S5'}]
            with contextlib.ExitStack() as stack:
                stack.enter_context(patch.object(driver, 'COMBOS', [None]))
                stack.enter_context(patch.object(driver, 'T_BUDGET', -1))
                stack.enter_context(patch.object(driver, '_fp', return_value=str(self.path)))
                stack.enter_context(patch.object(driver.mp, 'Pool', return_value=cm))
                writer = stack.enter_context(patch.object(arch, 'write_record'))
                if driver is full:
                    stack.enter_context(patch.object(driver.dash, 'ALL_SCENARIOS', scenarios))
                else:
                    stack.enter_context(patch.object(driver, 'SCENARIOS', [(s, s()['short_name']) for s in scenarios]))
                stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
                with self.assertRaises(SystemExit) as stop:
                    driver.main()
                self.assertEqual(stop.exception.code, 2)
                writer.assert_called_once()
                pool.terminate.assert_called_once()


if __name__ == '__main__':
    unittest.main(verbosity=2)
