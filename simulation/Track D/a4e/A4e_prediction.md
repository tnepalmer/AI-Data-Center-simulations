# A4-e — prediction, written before the re-sweep (1 Oct 2026)

## What changes
The ANDES relay loop (`run_with_relays`) already runs UFLS with the 6-cycle (100 ms) definite-time delay on the bus-8 island frequency, for the S7 and dyn paths (S1, S3, S4, S5, S6). Its events are **discarded**: `v13_full_pipeline._run_andes` drops `info["relay_events"]` (S7) and `_relay_ev` (dyn), and the cache stores only the trace. The scorer charges the 30-point penalty from `cb_events`, which only the 60-s dispatch layer writes, so a sub-second relay trip is never charged.

The fix carries the ANDES relay events into `cb_events` as hard protection operations. **No physics changes**: the relay sheds were already in the simulated traces.

Correction to what I told Nathan on 1 Oct: the dispatch layer does not "trip with no delay, outside the envelope". It steps every 60 s, so anything it sees below 59.3 Hz is held for a full step, far longer than any permitted delay. Its check stays as it is. The gap was the discarded ANDES events, not the dispatch timer.

## Predictions
- **P1 (control).** Every rerun ANDES window reproduces its cached trace (deterministic; cache built after the last change to `andes_v13.py`). Every record field other than the CB fields, score and verdict is unchanged.
- **P2 (who is charged).** Approximated by stored rotor f_min < 59.3 Hz, i.e. the same runs in both arms:
  - S4, all 81 runs (rotor nadir 58.79–59.13 Hz)
  - S7a Natrium, 27 runs (58.41–58.65 Hz; 9 also below the 58.5 Hz stage 2)
  - S1 BWRX-300, 7 runs (59.27–59.30 Hz)
  - S7a BWRX-300 already collapsed and charged, so no change. S2 and S3 never go below 59.3 Hz. S7b is scored on adequacy, which carries no transient penalty, so its score cannot move.
- **P3 (scores, arithmetic).**

| Arm | Reactor | Best before | Best after |
|---|---|---|---|
| A | NuScale | 78.66 | 74.66 (−4.0, S4) |
| A | Natrium | 77.57 | 70.57 (−7.0, S4 + S7a) |
| A | BWRX-300 | 60.61 | 56.61 |
| B | NuScale | 76.03 | 71.42 |
| B | Natrium | 68.48 | 60.41 |
| B | BWRX-300 | 56.31 | 51.69 |

  NuScale's arm-A lead over Natrium goes from 1.09 to 4.09. The best configuration in each reactor does not change.
- **Falsifiers.**
  - Any cached trace that fails to reproduce.
  - The relay set differs from P2. Two directions are possible:
    - The island signal can sit lower than the rotor, adding runs. The candidates are NuScale S1 (3 runs at 59.43–59.45 Hz) and NuScale S7a (lowest 59.57 Hz).
    - A rotor dip shorter than 100 ms subtracts runs. The candidates are the 7 BWRX S1 runs, which dip only 0–31 mHz below pickup.
  - Either arm's best-by-reactor order changes.

The arithmetic is in `a4e_predict.py` → `a4e_prediction.json`.
