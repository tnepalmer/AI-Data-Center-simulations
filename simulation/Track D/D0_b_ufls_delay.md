# D0-b — UFLS stage-1 delay study (1 Oct 2026)

**Question.** D-6 put the campus UFLS inside the NERC/IEEE envelope: definite-time, 6–30 cycles intentional delay. Does a delay in that range let a **250 MW** grid-forming inverter hold the checkpoint with **no shed**, which is D-1's revisit condition?

**Model.** `c3_relay.relay_case` (BWRX-300 × S7a scram at t = 10 s, C2-a Rev C former, 20 ms post-scram shed, tstep 1/240 s, tf 40 s), fixed-point relay coupling. Only the stage-1 delay is patched (59.3 Hz pickup); stage 2 (58.5 Hz, 100 ms) unchanged. Script `d0b_ufls_delay.py`; results `d0b_ufls_delay.json`; log `d0b_run.log`.

**Prediction written before running** (timestamp file `d0b_prediction_written_at.txt`, 2026-10-01T22:46:58Z): P1 250/6 cyc reproduces C3-relay (stage 1 fires, 25 MW shed); P2/P3 250/30 and 15 cyc do not fire (225 ms dwell < delay); P4a/b 275 MW never dips below 59.3; P5 (3 halls retained, a real deficit) still fires at 30 cyc, ~400 ms later. Falsification: P2 sheds, or P5 does not.

## Result — every prediction held (`measured`)

| Case | Inverter | Retained | Stage-1 delay | Stage 1 | Nadir (Hz) | Time < 59.3 Hz | Final (Hz) |
|---|---|---|---|---|---|---|---|
| P1 | 250 MW | 58.7 MW (checkpoint) | 6 cyc / 100 ms | **fires t+0.353 s, 25 MW** | — | — | 59.9082 |
| P2 | 250 MW | 58.7 MW | 30 cyc / 500 ms | no shed | 59.2869 | 225.0 ms | 59.8780 |
| P3 | 250 MW | 58.7 MW | 15 cyc / 250 ms | no shed | 59.2869 | 225.0 ms | 59.8780 |
| P4a | 275 MW | 58.7 MW | 6 cyc | no shed | 59.3499 | 0 | 59.8766 |
| P4b | 275 MW | 58.7 MW | 30 cyc | no shed | 59.3499 | 0 | 59.8766 |
| P5 | 250 MW | 74.97 MW (3 halls) | 30 cyc | **fires t+0.612 s, 25 MW** (t+0.212 s at 6 cyc) | 59.1556 | 541.8 ms | 59.8881 |

Voltage: minimum 0.7338 pu (250 MW) / 0.7318 pu (275 MW); peak 1.0153 / 0.9231 pu.

## What it means

1. **D-1's revisit condition is met.** With any stage-1 delay ≥ 225 ms (13.5 cycles), 250 MW holds the checkpoint with zero shed. At 30 cycles the margin on the timer is 2.2× the dwell.
2. **The two options hold the checkpoint for different reasons.** 275 MW stays +50 mHz above pickup regardless of relay settings (`measured`, C2.4). 250 MW dips 13.1 mHz *below* pickup for 225 ms and survives only because the timer is longer than the dip — the margin is in a setting, not in the physics. A relay set to 6 cycles (the Xcel default) would shed.
3. **The longer delay is not free.** P5 shows a real deficit is still caught, but ~400 ms later. The nadir is unchanged (it precedes the shed), so in this case the delay costs nothing measurable — but a larger deficit would see a deeper, longer excursion before stage 1 acts.
4. **Setting choice.** The 30-cycle limit is from SPP's PRC-006 program; ERCOT's was found later the same day (D0-d): ≤ 30 cycles relay delay, ≤ 40 cycles total, no minimum (2008 Operating Guides). An **islanded-mode relay setting group** (switched by breaker status) would let the campus use the long delay only when islanded, decoupling it from the regional grid-connected rule.

## Saving had D-1 reopened to 250 MW (`derived`, not taken)
−25 MW of inverter; at 0.125–0.5 C, roughly −50 MWh of cells with it. Not yet priced (D1-a/D1-b).

## Not yet done
- ~~Full re-sweep (A4-e)~~ **Done 1 Oct** — ANDES relay events now charged; the prediction (written first) held. Charged: S4 ×81, Natrium S7a ×27 (9 also stage 2), BWRX S1 ×6. See `a4e/A4e_result.md`.
- **For D1:** the former was sized on BWRX × S7a; for NuScale it covers a common-cause all-module scram.

## Decision (Nathan, 1 Oct 2026): design to the worst case
The worst case is the **6-cycle** stage-1 setting: it is the shortest delay in the envelope and the one at which 250 MW sheds. Designing to it:
- **D-1 stays 275 MW.** It holds the checkpoint across the whole 6–30 cycle envelope, so the rating does not depend on how the relay is set. Revisit condition closed.
- **D-6 design basis: stage-1 delay 6 cycles (100 ms).** The ANDES relay loop already uses it, so no delay changes anywhere. *Correction:* I first said the dispatch layer trips with no delay; it steps every 60 s, so any trip it sees is sustained far beyond the delay. The gap A4-e closes is that the ANDES relay events never reached the scorer.
