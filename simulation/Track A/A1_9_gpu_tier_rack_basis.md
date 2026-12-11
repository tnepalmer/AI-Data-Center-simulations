# A1.9 — The GPU tier is the rack count (199.9 MW)

_Decision 2026-10-14, Nathan. Recorded the same day. Supersedes the GPU figure of
A4-b (2026-09-07) and the A1.8 "design-intent" fill._

## Decision

**A1.9-a.** The campus GPU tier is **199.9 MW** — the A1.2 rack count, 8 halls ×
176 racks × 142 kW, measured at the rack PDU input. Scenarios are resized to it.

**A1.9-b.** No scenario draws more GPU power than 199.9 MW. Each builder clips its
GPU array there. **This is a chosen policy, not a model output:** racks cannot
exceed nameplate, so the seeded noise is power-capped at the top rather than the
plateaus being lowered. (Alternative considered: lowering each full-load plateau to
~185 MW so the noise stays symmetric. Rejected because "full training" would then
sit below nameplate.)

**A1.9-c.** The full-campus facility load is **derived**, not the 250 MW nameplate:

```
199.9 × (1 + 0.10 + 0.003) + 16.5 + 0.3 = 237.29 MW
```

It is defined once, `smr_bess_sim_v13.CAMPUS_FACILITY_FULL_MW`.

**A1.9-d.** `RECTIFIER_EFF` stays **1.0** (A1.1). The 0.945 factor that appeared on
14 Oct (`GFM_CKPT_RETAIN_MW = 58.7 / 0.945`, Track D `RECT`) is withdrawn. It was
199.9 / 211.4, a ratio between two load figures, not a conversion efficiency. The
480 VAC GPU bus (A2.4) has no conversion stage between it and the PDU. The
checkpoint floor is 58.7 MW in both layers.

## Why

211.4 MW came from A1.8, which solved `250 = 1.103·gpu + 16.8` to make S7 island
the full 250 MW nameplate. The rack count gives 199.9 MW. The two had never been
reconciled, and the 11.5 MW gap was being absorbed by an efficiency factor that
A1.1 had already ruled out.

## Figures that move

| Figure | Was | Now | Where |
|---|---|---|---|
| S7 full-campus GPU | 211.4 MW | **199.9 MW** | `_S7_GPU_FULL_MW`, `LOAD_S7` |
| S7 post-trip curtailment (25 %) | 52.85 MW | **49.98 MW** | `_S7_GPU_SHED_MW` |
| S7 reduced-ops GPU | 158.55 MW | **149.93 MW** | `_s7_pre_trip_profile` |
| `LOAD_S7` cool / net / bop | 21.14 / 17.13 / 0.3 | **19.99 / 17.10 / 0.3** | `andes_base_v13.py` |
| Full-campus facility load | 250.0 MW | **237.29 MW** | `CAMPUS_FACILITY_FULL_MW`, S7b adequacy `full_campus` |
| A4-c-3 Natrium shed (250 − 24.15 − 155) | 70.85 MW | **58.14 MW** | `shed_effective` |
| A4-c-3 NuScale shed | 19.0 MW | **6.29 MW** | `_shed_deficit_mw` |
| Pipeline fallback fractions | 0.8456 / 0.0846 / 0.0685 / 0.0012 | **0.8424 / 0.0842 / 0.0721 / 0.0013** | `v13_full_pipeline.py`, `f2b_prove_s1_s6.py` |
| GFM checkpoint retained | 62.1 MW (58.7 / 0.945) | **58.7 MW** | `andes_v13.GFM_CKPT_RETAIN_MW`, `c2_4_sweep.CKPT` |
| Track D facility / shed / RECT | 249.97 / 149.3 / 0.945 | **237.29 / 141.2 / 1.0** | `Track D/trackd_model.py` |

GPU samples clipped at 199.9 MW (of the stored arrays): S1 49/180, S6 12/180,
S7a 39/180, S7b 32/180. S2–S5 never exceeded 199.9 MW and are unchanged.

## What this invalidates

- **Every stored run of S1, S6, S7a and S7b**, in `full/runs`, `full/runs_A` and
  `full/runs_B`. Their dispatch arrays changed. The ANDES cache key carries the
  operating-point loads rounded to whole MW (`v13_full_pipeline.py:294`), so the S7
  transient re-runs rather than hitting the cache.
  S2–S5 records are unaffected by this decision. S1's transient sits at its 80 MW
  job launch, so its cache entry stays valid and only its dispatch layer moves.
  S6's sits on the 200 MW plateau (`dyn_at_min` 49); it re-runs only if the
  sampled GPU value was clipped to a different whole MW.
- **The A4-b headline "at 250 MW all three SMRs trip UFLS S1."** That was a
  statement about a 250 MW island. The 237.29 MW island's UFLS outcomes are
  whatever the re-run gives — see the regression result below.
- **D-1's +24.9 mHz checkpoint margin** (Track D ladder, 14 Oct). It was computed at
  62.1 MW. Re-confirm at 58.7 MW with `c2_4_sweep.py`.
- Dashboards and CSVs until the re-sweep runs.

Dated sections of earlier notes (A1.8, A4-b, A4-c-3, the freeze memo) are left as
written. This note is the superseding record.

## Verification

Regression suite, same day, both runs logged:

| Run | Log | Result |
|---|---|---|
| Before A1.9 (baseline) | `logs/regression_v13_20261014_pre_A1_9.log` | 27/27 PASS, 498 s |
| After A1.9 | `logs/regression_v13_20261014_A1_9.log` | **27/27 PASS**, 464 s |

The A4-c-3 acceptance criterion still holds on the 237.29 MW island, but **both
nadirs moved down, not up**. The deficit-matched shed shrank by more than the
island did (Natrium 70.85 → 58.14 MW, NuScale 19.0 → 6.29 MW, against a 12.7 MW
smaller load):

| Reactor | Nadir at 250 MW | Nadir at 237.29 MW | UFLS | Criterion |
|---|---|---|---|---|
| NuScale | 59.6635 Hz | **59.5486 Hz** | none | no UFLS — holds |
| Natrium | 58.6278 Hz | **58.5435 Hz** | stage 1 only | never stage 2 — holds |

Other guard figures that moved: `scales with load` 70.8 MW at 250 → 58.1 MW at
237; `deficit policy responds to storage` 28.3 → 19.0 MW at 30 MW nameplate; the
24 h shed 214.48 → 201.77 MW (the 143.63 MW horizon decomposition is unchanged, as
it should be — it does not depend on the load).

Edited files each have a `*_pre_A1_9_reference.py` copy beside them
(`smr_bess_sim_v13`, `andes_base_v13`, `v13_full_pipeline`, `run_v13_regression`,
`f2b_prove_s1_s6`, `c3_enforce`) and `Track D/pre_gpu1999_trackd_model.py`.
`andes_v13` and `c2_4_sweep` carry `*_pre_ckpt_rect1_reference.py` for A1.9-d.

## Re-sweep of the 8-hall stores (2026-10-14, later)

S1, S6, S7a and S7b re-run in `full/runs` (sweep of record, A), `full/runs_A` (control)
and `full/runs_B` (islanded): 972 runs, **0 errors**, 32 min. Logs
`logs/sweep_v13_20261014_A1_9_{runs,runs_A,runs_B}.log`. Pre-change stores kept whole
as `full/{runs,runs_A,runs_B}_pre_A1_9_20261014`.

- S2–S5 records are byte-identical to the backups (324 A, 243 B).
- GPU never exceeds 199.90 MW in any record.
- Arm A still reproduces the sweep of record: 648/648 weighted scores equal.
- 54 records per store are not ANDES-validated. They are the BWRX-300 S7a/S7b
  island collapses, the same 54 as before. Physics, not an error.

What moved (simple mean change per reactor; positive = better):

| Scenario | A: BWRX-300 / Natrium / NuScale | B: BWRX-300 / Natrium / NuScale |
|---|---|---|
| S1 | +1.89 / +0.64 / +0.77 | +6.48 / +0.78 / +4.95 |
| S6 | +0.45 / +0.50 / +0.69 | +2.27 / +0.57 / +2.01 |
| S7a | 0.00 / **+5.60** / +2.44 | 0.00 / **+10.09** / +6.94 |
| S7b | 0.00 / 0.00 / 0.00 | 0.00 / +0.31 / 0.00 |

- **Verdicts, architecture A:** 267 PASS / 213 DEGRADED / 168 FAIL → **278 / 202 / 168**.
  Eleven runs moved DEGRADED → PASS; no FAIL moved. **Architecture B:** unchanged at
  189 / 183 / 195.
- **Reactor order is unchanged** in both architectures: NuScale > Natrium > BWRX-300.
- **Top configuration** is unchanged (NuScale | CleanSource flywheel 42.5 MW | Megapack
  48u), 74.7 → **75.0**, scenarios passed 4 → 5 of 8.
- BWRX-300 S7 does not move: its island collapses at any load (A5.3 zeroes it).

Dashboards rebuilt from the re-swept stores with the published renderers:
`dashboard_v13_full`, `dashboard_v13_islanded`, `dashboard_v13_combined` (each with
`_STANDALONE`). Before re-rendering, the route was checked by rendering the backed-up
store: it reproduced the published `dashboard_v13_full.html` line for line (LF line
endings restored). Previous pages kept as `*_pre_A1_9.html`. CSVs re-exported; previous
as `batch_v13_full_*_pre_A1_9.csv`.

Two fixes were needed on the way, both audit finding H-5:

- `gen_merged_dash.py` read the F-11 tie region and credit from the top level of each
  record only.
- `run_v13_regression.py`'s `tie_credit_arch` check did the same.

Fresh records carry those fields under `metrics`; the old top-level copies were
stamped by `f11_rescore.py`. Both now read either location, as `generate_dashboard_v13`
already did. Reference copies: `gen_merged_dash_pre_A1_9_reference.py`,
`run_v13_regression_pre_A1_9_tieread_reference.py`.

The G5 campus bar on `dashboard_v13_combined.html` was put back by hand, as G5 first
added it. It now reads 8 halls = 237.29 MW (NuScale 77 %, BWRX-300 79 %, Natrium 69 %)
and states that the 6–7 and 9–11-hall pages and the 8-hall grid-forming page are still
on the old basis.

Regression suite on the re-swept stores: **27/27 PASS**
(`logs/regression_v13_20261014_A1_9_resweep.log`), including `metric_budgets` over all
648 records and `tie_credit_arch` (81 S7b records carry ERCOT).

**Not yet done:** Track G (G2 ladders, the 6–11-hall catalogue and grid-forming stores,
G4/G5 economics, Conclusions, campus pages). It is held until another session working
in this folder finishes, and is scheduled for 02:15 on 15 Oct. Also not yet done: the
D-1 margin re-check at 58.7 MW, and `g2_ladder.py:68` still carries `58.7 / 0.945`.

## Track G re-run on the A1.9 basis (15 Oct 2026, 02:15–06:30 EDT)

Started on schedule after confirming the Track D audit session had stopped writing
(last file 00:27; no simulation processes running). Its handoff below was kept: its
`g2_ladder.py` fix, its D-1 check and its Track D outputs all stand. Only results on
the withdrawn 62.1 MW checkpoint or the 249.97 MW campus were redone.

### Fixed before running

- `campus_scale.HALL_FACILITY_MW` 249.97/8 → **237.29/8 = 29.66 MW**. It labels and
  stamps records only; every physical MW was already scaled by K = halls/8.
- `gen_campus_dash.HALL_MW` the same.
- `g4_economics` hall facility comment (it reads Track D's `facility_mw`, already 237.29).
- Reference copies: `*_pre_A1_9_reference.py` beside each file.

### G2 — inverter ladders, every rung re-run (270 runs) and fast-layer ladders (50 runs)

Same harness, rungs and pass test as G2. Anchor: BWRX-300 at 8 halls gives 250 MW
uncallable (+1.8 ± 24.8 mHz) and 275 MW passing (+58.0 ± 22.0), identical to the audit
session's D-1 check, and `c2_4_sweep.run` gives the same two margins independently.

**Minimum grid-forming inverter (MW)** — scram ladder, then S1/S6 at that rating:

| Halls | Campus MW | BWRX-300 | Natrium | NuScale |
|---|---|---|---|---|
| 6 | 177.97 | 200 | 250 | 50 |
| 7 | 207.63 | 250 | 225 | 50 |
| 8 | 237.29 | 275 | **225** (was 200) | 50 |
| 9 | 266.95 | 300 | 200 | 50 |
| 10 | 296.61 | **350** (was 300) | **200** (was 175) | 50 |
| 11 | 326.27 | 300 | 175 | 50 |

"Was" is the 5–7 Oct table on the 249.97 MW basis. Every BWRX-300 change the audit
session made at 62.1 MW (225 / 325 / 325 at 6 / 9 / 10 halls) is reverted, except
10 halls, which rises to 350 MW (325 MW uncallable, +13 ± 22).

- **Natrium needs more at 8 and 10 halls on a smaller campus.** Its deficit shed
  shrinks with the load (8 halls 71 → 58 MW), so the inverter carries more of the
  transfer. This is G2 finding 4 with the sign it predicts.
- **NuScale stays at 50 MW.** At 9 and 10 halls the scram passes with no inverter, but
  S1 trips UFLS at every fast-layer size (−415 to −502 mHz), so 50 MW is required, as
  in G2 finding 2. At 8 halls the scram now needs the inverter itself (6 MW shed),
  not only S1. At 10 halls the campus (296.6 MW) is now below NuScale's 308 MW rating.
- **G2 finding 1 holds:** at every minimum, S1 and S6 pass with no fast layer.
- Battery energy: the 0.5 C floor still governs every point with an inverter.

Files: `Track G/g2_ladder.json`, `g5_ladder_{a,b}.json`, `g2_fast.json`,
`g5_fast_{a,b}.json`, `g2_energy.json`; per-point runs in `Track G/a19_ladders/`.
Minima written to `g5_gfm.G2_MIN`, `g5_minima.json`, `g4_economics.G2_INV`,
`gen_trackG_dash.G2_MIN` (with its "what sets it" notes re-derived from the ladder).

### G3 / G5 — run stores

- **Catalogue**, 6 / 7 / 9 / 10 / 11 halls × A / B: S1, S6, S7a, S7b re-run, 3,240 runs,
  0 errors. S2–S5 kept (they never reach the 199.9 × K cap); their `campus_mw` label
  re-stamped, with a `campus_mw_restamped` note.
- **Grid-forming option**, 6–11 halls × A / B: 716 runs, 0 errors. The stale scenarios
  were redone in every combination. Every combination whose minimum inverter changed
  (28 records per change) was re-run in full.
- Checked: every store complete; GPU ≤ 199.9 × halls/8 in every record; campus labels
  and inverter ratings correct. Logs `logs/sweep_g3_20261015_A1_9_*`,
  `logs/sweep_g5gfm_20261015_A1_9_*`. Backups `full/*_pre_A1_9_20261015`.

### What moved (8,370 runs, `Conclusions/conclusions_stats.json`)

- Verdicts 3,355 PASS / 2,519 DEGRADED / 2,496 FAIL → **3,476 / 2,432 / 2,462**.
- Configurations passing every scenario: **47 → 51**.
- **New zero-fail design: architecture A, 10 halls, Natrium + 200 MW grid-forming +
  flywheel, 77.9.** Natrium is now zero-fail in grid-parallel at 6–10 halls (was 6–9).
- **Unchanged conclusions:**
  - Architecture A: Natrium with a grid-forming inverter is the top configuration at
    6–10 halls (82.3 → 77.9); NuScale catalogue at 11.
  - Architecture B: NuScale leads at every size; its largest zero-fail campus is
    still 7 halls.
  - Reactor order at every size and arm: NuScale > Natrium > BWRX-300 on the catalogue.
- 8-hall record, architecture A: S1 71.2 (was 70.1), S6 71.8 (71.3), S7a 33.0 (30.3).

### G4 / G5 economics (Track D model, already on A1.9)

All-in $/MWh rises about 4–6 % at every point. The same fixed cost spreads over less
energy (NuScale A ERCOT, 8 halls, mid: $252 → **$264**). The exception is NuScale
islanded at 10 halls, which falls, $251 → **$241**, because the campus is now below
the reactor rating. NuScale remains the cheapest reactor at every size in both
architectures. Anchor: record NuScale A ERCOT mid $277.47, matching Track D.

### Rebuilt

- `dashboard_v13_combined_h6` … `_h11` (+ `_STANDALONE`), LF line endings; previous
  as `*_pre_A1_9.html`.
- `dashboard_v13_trackG_sizing.html`.
- The 8-hall record page's campus bar now says Track G is re-run.
- Track D's D-1 ladder text (+58.0 ± 22.0; 250 MW uncallable +1.8 ± 24.8);
  `trackd_model.py` re-run, numbers identical to the audit session's outputs to the
  last digit. Previous outputs: `Track D/pre_A1_9_D1text_outputs/`.

Regression suite after the Track G re-run: **27/27 PASS**
(`logs/regression_v13_20261015_A1_9_trackG.log`), including `campus_scale_identity`
and `gfm_option_switch`.

**Not done here:**

- **`matlab_anchor` Part B** stays as the audit session left it. Two of its rungs
  collapse in TDS and need a decision before it is re-issued.
- **The project map** is the audit session's to update.
- **`c2_4_sweep.py`'s preset cases** still carry `total_mw=250.0` as an inverter
  rating. That is a Track C harness parameter, not the campus, and it was not changed.

## Handoff from the Track D audit session (15 Oct 2026, ~00:30 EDT)

The Track D audit session was working in this folder in parallel. What it left, so the
A1.9 Track G re-run starts from a known state:

- **`g2_ladder.py:68` fixed** to `CKPT_8H = 58.7` (A1.9-d). `andes_v13` and `c2_4_sweep` were already at 58.7.
- **D-1 re-check done on the A1.9 basis** (cloud ANDES 1.10.1, `g2_ladder.run`, BWRX-300, 8 halls, 237.29 MW island, shed 141.2 MW):
  225 collapse · **250 uncallable +1.8 ± 24.8** · **275 pass +58.0 ± 22.0** · 300 pass +108.5 ± 19.6 · 325 pass +151.7 ± 17.6. Not written to `g2_ladder.json`.
- **Superseded by A1.9, overwrite freely in the re-run** (all computed at 62.1 MW retained on the 211.4 MW GPU bus):
  - `Track G/g2_ladder.json` BWRX-300 rows 6–10 halls and `g5_ladder_b.json` (11 halls);
  - BWRX-300 minima **225 / 250 / 275 / 325 / 325 / 300** written into `g5_gfm.G2_MIN`, `g4_economics.G2_INV`, `gen_trackG_dash.G2_MIN` and `g5_minima.json` — **re-derive these from the A1.9 ladder before re-running G5**;
  - BWRX-300 grid-forming records 086–089 in `full/runs_{A,B}_h{6..11}_gfm` (228 files; the pre-audit originals are in `archives_pre_audit_20261014/full/`);
  - `g5_rows_cloud.json`, `g5_results.json`, `g5_econ.json`, `dashboard_v13_trackG_sizing.html` (regenerated 15 Oct 04:17 UTC from those stores);
  - `matlab_anchor/team22_matlab_validation.m` Part B (re-issued at 149.28 MW shed). On the A1.9 basis `gen_gfm_ref.py` gives nadirs 58.829 / — / 59.119 / — / 59.302 / 59.358 / 59.408 / 59.452 / 59.487 / 59.519 / 59.539 Hz for 150…400 MW, and **the 175 and 225 MW runs end early (TDS collapse)**, so Part B needs those rungs handled before it can be re-issued. Part A is a self-consistent 250 MW anchor case and does not need to move.
- **`v13_full_pipeline.py` cache key** now carries `("gfm", f"ck{GFM_CKPT_RETAIN_MW:.1f}")`, so grid-forming cache entries made on any earlier checkpoint basis are never reused.
- **Track D is on the A1.9 basis**: `trackd_model.py` (your edit) re-run, outputs regenerated, and D1/D2/D3 numbers updated (all-in NuScale ERCOT $253–304/MWh, mid 277). `D_audit_20261014.md` has a status table.
- **Project map**: the audit session will update the map at ~02:00 EDT with the Track D / F / C audit results and will mark Track G figures as pending this re-run rather than quote the superseded ones.
