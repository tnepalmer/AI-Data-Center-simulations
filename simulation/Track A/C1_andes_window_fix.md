# C-1 — The ANDES window lands at minute 0 (code audit, Critical) — fix and proof, 15 Oct 2026

Finding: `Claude outputs/code_audit_V13_2026-10-14.md`, C-1. `v13_full_pipeline.v12_frequency_pass` compared ANDES-local time (0–100 s, event at 5–10 s) with scenario time. So the transient landed in minute 0 whatever minute the event was at, and every other dispatch step was back-filled with the window's last sample.

## The change

`v13_full_pipeline.ANDES_WINDOW_AT_EVENT` (env var of the same name). Reference copy: `v13_full_pipeline_pre_C1_reference.py`.

- **On:**
  - The post-event part of the ANDES window is shifted to the event minute: `t_scen = ev_s + t_a − t_dist`.
  - It is mapped onto the dispatch steps it reaches with the same worst-deviation envelope as before.
  - Every other step keeps pass 1's frequency and voltage.
  - The pre-event part of the window (ANDES setup, e.g. the S7 island at 5 s) is not used.
- **Off:** the published code path, unchanged.
- **Default: OFF**, pending the decision below.

## Prediction (written before the proof runs)

- ANDES results identical: the cache keys are untouched.
- `freq_hz` moves in every validated run with an event; collapsed runs do not move (they return before the overlay).
- `f_min` mostly unchanged.
- The deviation integral and settle time move: up where the window ended off 60 Hz, possibly down where the dispatch layer has its own deviation.

## Proof — 24 runs, window shift only (superseded by option 1 below)

Architecture A, 8 halls: combos 1 (NuScale), 28 (BWRX-300) and 55 (Natrium), each with SkelGrid and Megapack 30u, all 8 scenarios.

**Off reproduces the published records: 24/24.**
- 12 are bit-identical: S1, S6, S7a and S7b, re-swept 14 Oct.
- 12 are equal to ≤ 1e-11 with identical scores: S2–S5, swept 1 Oct on another machine. The only other difference is a top-level `architecture: "A"` stamp written onto the stored files later (audit H-5).

**On:**
- The ANDES nadir is identical in 24/24.
- The worst frequency step moved from minute 0–1 to the event minute in every run with a validated transient (S1 30, S2 21, S4 15, S5 600, S6 49, S7a 30). BWRX-300 S7a collapses and is untouched, as predicted.
- Scores moved in 18/24 runs, from −3.3 to +5.6 points. No verdict changed.

## Why the fix is not switched on: a second defect it exposes

Outside the window, pass 1's frequency is **not** near 60 Hz:

- It sits at **60.09 Hz** (NuScale, BWRX-300) and **60.108 Hz** (Natrium) whenever generation exceeds load. That is the v7 surplus clamp, −0.03 pu × the governor droop (`smr_bess_sim_v13.py:1813-1821`).
- That holds in grid-parallel operation with the tie closed, where the grid sets frequency at 60.00.
- The dispatch layer has no secondary control, while ANDES runs with restoration on (`SEC_ENABLED`, 36 mHz deadband). So the two layers disagree about the island's steady state too.

Scoring settle time and the deviation integral against that standing +0.09 Hz would replace one artefact with another. Examples:

- BWRX-300 S6 settle goes 2 → 21 min.
- Natrium S4 goes 41.6 → 38.3.

The 0.05 Hz settle band sits inside the bias.

**Decision needed (Nathan): what frequency stands outside the ANDES window.**

1. **Recommended:** 60.00 Hz while grid-tied. While islanded, the dispatch governor with secondary restoration added, matching ANDES (`SEC_ENABLED`, 36 mHz deadband), so both layers agree on the island's steady state.
2. 60.00 Hz while grid-tied. Islanded steps keep the placeholder as it is, +0.09 Hz bias included. This affects S2 after the island, S7a/S7b and all of architecture B.
3. The audit's literal fix only: shift the window and keep the placeholder everywhere.

## Decision C1-a (Nathan, 15 Oct 2026): option 1

60.00 Hz while grid-tied. While islanded, the dispatch governor gets ANDES's secondary restoration.

**Code**, behind the same switch (`ANDES_WINDOW_AT_EVENT` also sets `smr_bess_sim_v13.DISPATCH_FREQ_C1`, because the two halves are one decision):

- `smr_bess_sim_v13.Microgrid.step`, frequency block:
  - Tie closed (scenario not islanded and `CB_GRID` closed): exactly 60.00 Hz.
  - Islanded: the droop target plus a secondary term. It removes the droop offset down to the 10 mHz deadband, within ±3 Hz of authority, at Ki = 0.15 /s, and holds once the reactor has scrammed.
- The constants are read at call time from `andes_v13.SEC_*` (`_dispatch_sec_params`), not copied. Ki is converted with `ANDES_TSTEP_SWEEP` (1/30 s), the step the per-step gain is actually integrated at, not `ANDES_DT`.
- Reference copy: `smr_bess_sim_v13_pre_C1_reference.py`.

**Proof, the same 24 runs:**

- **Off: 24/24 reproduce the published records**, as before. The governor change is inert when off.
- **On:**
  - Pre-event frequency is exactly **60.00 Hz in 24/24** (it was off by up to 1.6 Hz).
  - The ANDES nadir is identical in 24/24.
  - The worst step sits at the event minute.

What moved, on vs published:

| | Published | Option 1 |
|---|---|---|
| Scores up / unchanged / down | — | **18 / 6 / 0** |
| Range of change | — | +0.1 to +7.0 points |
| Verdicts | — | 2 DEGRADED → PASS (BWRX-300 S2, Natrium S6) |
| S7a NuScale / Natrium | 66.1 / 32.1 | **71.1 / 39.1** |
| Deviation integral, S7a NuScale | 83.19 Hz·min | 11.85 |
| Settle, S7a NuScale / Natrium | 179 / 179 min | **2 / 2 min** |

- **Protection, one effect, BWRX-300 S7a/S7b only** (the island collapses, so ANDES is not overlaid and the dispatch layer is the record).
  - The dispatch layer's UFLS stage 1 now fires at minute 41, after the island at 35, instead of at minute 30. Between the scram (30) and the island (35) the tie is closed, so the grid holds frequency.
  - The two runs are scored 0 either way (A5.3).
- **Not covered by this proof:** architecture B and the Track G sizes. Option 1's islanded half is exercised in arm A only after S2's island and in S7a/S7b.

**Proof, architecture B (islanded), the same 3 combinations.** S2 does not exist in B, so 21 runs, compared with `full/runs_B`.

- **Off: 21/21 reproduce the published records.** 12 are bit-identical; S3–S5 match to ≤ 1.3e-11 with identical scores.
- **On:**
  - Pre-event frequency sits at **exactly 60.010 Hz**, the secondary loop's 10 mHz deadband, in 21/21 (it was off by up to 1.6 Hz).
  - The ANDES nadir is identical in 21/21; the worst step sits at the event minute.
  - Scores: **up in 13, unchanged in 6, down in 2 (both −0.1)**: BWRX-300 S1 39.3 → 39.2 and Natrium S1 72.5 → 72.4.
  - Largest gains: Natrium S7a 30.3 → 37.2, Natrium S6 70.7 → 74.6, NuScale S7a 64.2 → 65.9.
  - **No verdict changed. No protection or load event changed.**
- **NuScale S7a still settles late in B** (143 min, against 2 min in A). After the module trip the secondary loop is frozen, as ANDES freezes it, and in B there is no tie to restore 60 Hz. That is the decided behaviour, not a defect.

**Regression:**

- **Off: 27/27** (`logs/regression_v13_20261015_C1_off.log`).
- **On: 27/27** (`logs/regression_v13_20261015_C1_on.log`). The only line that differs is `collapse_recorded`: Natrium S7a 32.2 → 39.2.

**New check `c1_freq_placement`**, registered last because it imports the pipeline:

- It forces the fix on for itself and asserts, on NuScale combo 1, architecture A, S2 and S7a:
  - pre-event frequency exactly 60.00 Hz;
  - the worst step at the event minute;
  - the ANDES nadir is what lands there.
- It passes. It restores the storage ratings the pipeline sets.
- It is not vacuous: on the published path the same records show 0.41–0.59 Hz before the event and the worst step at minute 0–1, so it would fail.

## Re-sweep with the fix ON (15 Oct 2026, 13:49–19:49 EDT)

Switched on by default after the arm-B proof (`ANDES_WINDOW_AT_EVENT` default "1" in both modules). All 25 stores were moved aside whole to `full/<store>_pre_C1_20261015` (a rename, nothing deleted) and re-run from empty:

- **9,018 records, 0 errors, 360 min.** Logs: `logs/sweep_c1_20261015_*.log`.
- The arm-A control still reproduces the sweep of record: 648/648.

**What moved** (each record against its own pre-C1 copy):

| | Count |
|---|---|
| Frequency trace changed | **9,018 / 9,018** |
| Score changed | **6,122** (5,678 up, 444 down) |
| Verdict changed | **461**: 452 DEGRADED → PASS, 3 FAIL → DEGRADED, 6 PASS → DEGRADED |
| S7b (adequacy-scored) | 0 / 1,197 moved, as predicted |

| Scenario | Scores moved | Mean change |
|---|---|---|
| S1 | 837 / 1,197 | −0.17 |
| S2 | 597 / 639 | +2.07 |
| S3 | 592 / 1,197 | +0.10 |
| S4 | 1,120 / 1,197 | +0.11 |
| S5 | 999 / 1,197 | +0.16 |
| S6 | 1,162 / 1,197 | +2.56 |
| S7a | 815 / 1,197 | **+5.03** |

The prediction (three in four scores, one in twelve verdicts) was close on scores (6,122 / 9,018 = 68 %). It was too high on verdicts: 461 / 9,018 = 5 %.

**The largest moves both come from the dispatch layer's own UFLS, which reads pass 1's frequency.**

- **Rises up to +34**, e.g. NuScale S7a at 11 halls, A: 8.5 → 42.6.
  - The old placeholder fell below 59.3 Hz after the tie reconnected and fired a dispatch-layer UFLS stage 1 at minute 178, carrying the −30 breaker penalty.
  - With the grid holding 60.00 Hz, that event is gone. An artefact removed.
- **Falls up to −7.4**, e.g. BWRX-300 S1 at 11 halls, A: 18.6 → 11.4.
  - The frequency category barely moves (13.5 → 13.6). The power category falls, 15.1 → 7.9: a dispatch-layer UFLS at minute 143 no longer sheds load.
  - At 11 halls the campus (326 MW) is above the reactor's 300 MW rating, and **the dispatch layer has no grid import at all**. A grid-tied shortfall is counted as unmet load; import appears only in the S7b adequacy layer.
  - Before C-1 the false frequency dip shed load and hid part of that gap. Now frequency correctly reads 60.00 Hz while grid-tied, and the gap shows in the power score.
  - **This is a pre-existing energy-layer simplification that C-1 exposes, not one it creates.** Architecture A's import-only tie is not used by the dispatch layer.
  - **Open decision (Nathan):** whether architecture A's dispatch should import to cover a grid-tied shortfall. It matters mainly above the reactor rating; 37 of the 444 falls are A at 11 halls.

**Conclusions and rankings** (all 8,370 Track G runs, `Conclusions/conclusions_stats.json`):

- **Verdicts:** 3,476 PASS / 2,432 DEGRADED / 2,462 FAIL → **3,864 / 2,047 / 2,459**.
- **Configurations passing every scenario: 51 → 51.**
- **Unchanged:** the best zero-fail design at every size and architecture. Natrium plus grid-forming leads A at 6–10 halls; NuScale leads A at 11 and B at every size.
- Their scores move by −0.2 to +1.3 points, e.g. A 10 halls 77.88 → 78.40.
- 8-hall sweep of record: top configuration unchanged (NuScale | CleanSource 42.5 MW | Megapack 48u), 75.0 → **75.7**.
- Reactor means: NuScale 75.44, Natrium 72.00, BWRX-300 56.13; the order is unchanged.

**Rebuilt:**

- `dashboard_v13_full`, `_islanded`, `_combined`, `_combined_h6` … `_h11` (each with `_STANDALONE`), and `dashboard_v13_trackG_sizing.html`. Previous versions: `*_pre_C1.html`.
- Both CSVs (previous: `*_pre_C1.csv`).
- `Track G/g5_rows_*.json`, `g5_results.json`, `g5_econ.json`, `Conclusions/conclusions_stats.json`. Previous versions: `Track G/pre_C1_20261015/`.
- The record page's campus bar, put back with a line stating the C-1 fix.
- G2 ladders and G4 economics are not affected: they are ANDES-only or do not read the dispatch frequency.

**Regression after the re-sweep: 28/28 PASS, no state leaks** (`logs/regression_v13_20261015_C1_resweep.log`).

- It includes `c1_freq_placement`: pre-event 0.0 Hz deviation; worst step at minutes 21 and 30; ANDES nadirs 59.712 / 59.408 land there.
- It includes `metric_budgets`, `tie_credit_arch` and `relay_events_charged` over the re-swept stores.

**C-1 is closed.** The open item it exposed, whether architecture A's dispatch should import to cover a grid-tied shortfall, is above.

## Scope of a re-sweep (written before it ran)

The fix changes the frequency trace of every run with a validated ANDES transient, in every scenario, not only the four A1.9 re-ran. A re-sweep after the decision is therefore every store:

- the 8-hall `full/runs`, `runs_A`, `runs_B`;
- the Track G catalogue at 6, 7, 9, 10, 11 halls;
- all grid-forming stores.

That is **9,018 records**. The ANDES windows are unchanged and cached, so the cost is mostly the dispatch layer.

**Prediction from the 24-run sample:**

- Essentially every record changes in some field: `freq_hz` everywhere, and the dispatch protection timing in BWRX-300 S7a/S7b.
- Scored frequency terms move in about **three in four** runs (18/24).
- Verdicts move in about **one in twelve** (2/24), all upward.
- S7b scores do not move (adequacy-scored).
- No score fell in the sample.

This is a sample of 3 configurations in architecture A. Architecture B, which is islanded throughout, exercises the secondary-restoration half far more and is not yet sampled. The exact count needs the re-sweep itself, because pass 1's frequency is not stored.
