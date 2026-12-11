# A4-e — result: the D-4 penalty is live (1 Oct 2026)

Prediction: `A4e_prediction.md`, timestamped 2026-10-01T23:40:29Z, written before the run. Both architecture arms were re-swept through the patched pipeline: arm A, 648 runs, and arm B, 567 runs, with no errors. Arm A was promoted to `full/runs`, the sweep of record. The pre-A4-e stores are kept as `full/runs*_pre_A4e_20261001`.

## What changed in code
- `v13_full_pipeline.py`
  - `_run_andes` keeps the relay loop's events in a sidecar `acache/<key>.relay.json`. On the S7 and dyn paths, a cache entry with no sidecar counts as a miss, and the rerun is diffed against the cached trace.
  - `_charge_relay_events` writes each event as a hard `cb_event`, with source "ANDES relay loop (A4-e)".
  - `A4E=0` switches it off.
- `generate_dashboard_v13.py`: the stored `cb_events` keep `hard`/`source`/`shed_mw`, so a record re-scores itself, and `andes_relay` is kept on the record.
- `run_v13_regression.py`: new check `relay_events_charged`. It has three legs: a synthetic event, store-wide agreement, and a guard that it is not vacuous.
- Backups: `*_pre_A4e.py`.
- No physics changed: the relay sheds were already in the traces.

## Prediction vs result (`measured`)

| Prediction | Result |
|---|---|
| P1: cached traces reproduce; only CB fields, score and verdict change | **Held.**<br>• Of the 324 unique ANDES windows rerun, 322 reproduce the cached trace to ≤ 4×10⁻⁸ Hz (300 of them to ≤ 10⁻⁹). Two reproduce to 1.9 and 0.56 mHz; they touch 4 combos and move f_min by ≤ 0.3 mHz.<br>• **Raw score unchanged on every run in both arms.**<br>• Every score that moved, moved by exactly −30.0.<br>• Other differences: the decimated trace picks a different sample inside the same bin (t ≤ 0.3 s); the F-11 provenance text; and `collapse_reason`, which the F-11 rewrite had dropped and this sweep restores. |
| P2: charged runs = S4 ×81, Natrium S7a ×27, BWRX S1 ×7 | **Held with one exception.** BWRX S1 gets 6 of 7: combo 030 dips to 59.2999 Hz, about 0.1 mHz under pickup, for less than 100 ms, so the 6-cycle timer does not run out. Nothing was added: NuScale S1 and S7a stay clear on the island signal too. |
| P3: best by reactor | **Held exactly** (table below). |

The relay events by stage in both arms are: S4 UFLS_S1 ×81; Natrium S7a UFLS_S1 ×27 and UFLS_S2 ×9; BWRX S1 UFLS_S1 ×6. Natrium S7b carries the same 27 + 9 events, but S7b is scored on adequacy, so they are recorded and not charged.

| Arm | Reactor | Before | After | Rank of best |
|---|---|---|---|---|
| A | NuScale | 78.66 | **74.66** | 1 |
| A | Natrium | 77.57 | **70.57** | 27 → 28 |
| A | BWRX-300 | 60.61 | **56.61** | 55 |
| B | NuScale | 76.03 | **71.42** | 1 |
| B | Natrium | 68.48 | **60.41** | 28 |
| B | BWRX-300 | 56.31 | **51.69** | 55 |

- **NuScale's lead over Natrium:** arm A 1.09 → **4.09**; arm B 7.55 → **11.01**.
- **Ranking order:** the top 10 are unchanged in both arms, and so is each reactor's best configuration. The 78.66 tie with TENER 64u still holds, because both lose the same S4 penalty.
- **Mean configuration score:** −5.30 in arm A and −6.11 in arm B. Arm B moves more because S2 is not in that arm, so each remaining scenario carries more weight.
- **Verdicts in arm A:** PASS 267 (unchanged), DEGRADED 327 → 213, FAIL 54 → 168. All 114 charged runs went from DEGRADED to FAIL.

## What it means
1. **The D-4 penalty is now live, as decided.** Natrium's checkpoint-loss shed in S7a is charged, which moves it a further 3.0 points behind NuScale.
2. **S4 (black start) now fails for every configuration.** The scenario energises a +100 MW mass GPU power-on (Phase 3, t = 15 min) on an island carrying about 40 MW. Every reactor and storage combination trips UFLS stage 1, at a nadir of 58.79–59.13 Hz. The penalty is uniform (−4.0 per configuration in arm A), so it changes no ranking. It does say that, as modelled, the black start depends on load shedding to survive. Whether the restart sequence should power the GPUs on in smaller blocks is a scenario and procedure question, not a sizing one.
3. **The relay timing matters at the margin.** One BWRX S1 run sat 0.1 mHz under pickup and was not charged, because the dip did not last 100 ms. That is the D-6 delay doing its job.

## Files
`a4e_predict.py`, `a4e_prediction.json`, `A4e_prediction.md`, `a4e_prediction_written_at.txt`, `a4e_smoke.py`, `a4e_compare.py`, `a4e_result.json`, this note. Logs: `logs/a4e_armA.log`, `logs/a4e_armB.log`, `logs/regression_v13_20261001_a4e.log`.
