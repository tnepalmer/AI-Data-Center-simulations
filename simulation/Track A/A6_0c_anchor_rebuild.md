# A6.0-c: validation dashboard rebuilt on anchors regenerated under the regression switches (7 Oct 2026)

**Closes open question A6.0-c.**

**The question:** "Rebuild the validation dashboard with anchors regenerated under the regression wrapper's switches."
- Run bare, `validate_sfr.py` showed a **102.9 % settle error**. That was because it included D1's secondary restoration, which the regression wrapper disables.
- Shipping that would have shown a reviewer a physics failure that is not one.

## 1 · What was wrong, in two places

| File | Defect | Fix |
|---|---|---|
| `validate_sfr.py` | It ran with the D1 secondary loop on. The closed form it checks against is a **primary-response equilibrium**. With the loop on, the island returns to 60 Hz, so "settle" compared a restored frequency against a droop equilibrium: −100 % by construction. | Sets `v12.SEC_ENABLED = False`, with an A6.0-c comment. This is the same switch the regression wrapper's `sfr_anchor` check uses. |
| `matlab_anchor/gen_ref_trace.py` | It still imported the v12 module names and pointed `sys.path` at an old sandbox path (`/root/a18`). It also wrote to `ref_trace/`, which the MATLAB/Octave script does not read. **It could not have run on this project as filed.** | It now imports `andes_v13 as v12` and `andes_base_v13 as v10`, resolves the parent folder, and writes `andes_ref/`. |

This is the configuration-drift family again: the reference generator drifted out of step with the thing it validates. That is the sixth instance on record. The fix is the same as the other five: one switch, set in one place, and asserted.

## 2 · Results, regenerated 7 Oct

**Closed-form SFR anchor** (`validation_sfr.csv`): a +50 MW step on each islanded microgrid.

| Reactor | ROCOF error | Settle error, bare | Settle error, deadband-corrected |
|---|---|---|---|
| Natrium | 1.7 % | −20.9 % | **−2.4 %** |
| NuScale | 2.2 % | −15.7 % | **−1.9 %** |
| BWRX-300 | 2.4 % | −15.6 % | **−1.9 %** |

- The bare settle residual is the IEEE 1547 ±0.036 Hz deadband, which the closed form omits.
- With the deadband applied the error is under 2.5 %.
- Before the fix it read 102.9 %.

**MATLAB/Octave SFR anchor** (`matlab_anchor/`, an independent implementation of the same physics):
- `andes_ref/` was regenerated, and the nadirs are identical to 11 Sep.
- Octave 3/3 PASS. ROCOF errors are −0.16 / −0.88 / −0.93 %.
- `matlab_anchor_validation.png` was re-plotted with matplotlib, because Octave's graphics toolkit is unavailable in the run environment. The data are Octave's.

**Falsification suite:** 27/27 PASS (`regression_results.txt`, log `Track A/logs_regression_20261007.log`).
- Two checks are new since 1 Oct: `campus_scale_identity` (G1) and `gfm_option_switch` (G5).
- The one moved figure is the A4-c-3 NuScale nadir, 59.6635 → 59.6634 Hz. That 0.1 mHz is the same platform rounding seen on 24 Sep.
- The three checks that read stored run records ran against this session's 24-record store. The 648/1,863-record pass is the 1 Oct device run, and nothing in those stores has changed since.

## 3 · Dashboard

`make_validation_dashboard.py` → `validation_dashboard_v13.html`, rebuilt from:
- the 27-line regression file;
- the corrected SFR table;
- a new boxed note in §4 that states the switch and the Octave result.

The other anchors (WSCC 9-bus, CCT, N-1, S7 turbine trip) are unchanged inputs.

**A6.0-c is closed.**
