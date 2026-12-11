# Final processes — the verdict-changing limitations fixed (17 Oct 2026)

**Status:** code changed and validated in the cloud copy; regression suite **41/41** (36 before + 5 new; three existing checks re-based, see section 8);
**the re-sweep of all 25 stores (9,018 runs) and the Track G ladders is ready to run on
the 16-thread PC** (`python fp_resweep.py`). Until it has run, every published result
stands on the pre-FP physics and is marked as such.

Request (17 Oct): "do the three verdict changing options now. Create a final processes
workbench and we'll work on all of the things you just looked at in that."

The three are the Known-limitations rows that could move a verdict on their own:

| # | Limitation (Known limitations, Rev 74) | Fix | Switch (default = published) |
|---|---|---|---|
| FP-1 | Main-transformer branch carries a placeholder impedance (0.008 pu) | The adopted 2 × 200 MVA, 15 %Z bank (A2.3-d) with its on-load tap changer, and a GSU per reactor, at derived impedances, in **both** layers | `UPSTREAM_Z_DERIVED=1` |
| FP-2 | `fs_settle` is a step at ±0.05 Hz (A4-d) | Settling time interpolated across the threshold — continuous; with it the A4-e dispatch UFLS shed fractions aligned with ANDES (0.10 / 0.25) | `FS_SETTLE_CONTINUOUS=1`, `UFLS_DISPATCH_ALIGNED=1` |
| FP-3 | Grid-forming current limit is a verdict after the run | A current-limited grid-forming model, REGF1L, with the 1.2 pu limit **inside** the simulation | `GFM_ILIM_IN_LOOP=1` |

A fourth was **found while validating FP-1** and fixed with them, because it also moves
verdicts:

| FP-4 | The per-minute frequency envelope keeps one signed extreme per 60 s step | f_min / f_max also read the ANDES window's own extremes | `FREQ_ENVELOPE_BOTH=1` |

Every switch set to 0 reproduces the published records (section 5). The published-config
guard (M-4) refuses to write a store with any of them off.

---

## 1 · FP-1 — main transformer, GSU and OLTC at their derived values

**Requirement.** A2.3-d (15 Oct) adopted two 200 MVA main transformers at 15 %Z on a
normally-open split 34.5 kV bus, with an OLTC. The network still carried the pre-decision
placeholder (L_MV x = 0.008 pu) and no tap changer.

**What changed.**

- `andes_v13.upstream_z_pu(rated_mw)` derives both branches on the 100 MVA system base:
  - **L_MV (main transformer)**: 2 × 200 MVA in parallel, vk 15 %, vkr 0.5 % →
    x ≈ 0.0375 pu per 400 MVA → **x = 0.1874, r = 0.0063 pu** on 100 MVA
    (was x 0.008). *Assumption:* vkr 0.5 % (typical X/R ≈ 30 for this size; no vendor
    data).
  - **L_SMR (GSU)**: 8 %Z, vkr 0.5 %, sized at 1.3 MVA per MWe with a 400 MVA floor
    (assumptions — typical GSU impedance and sizing; no vendor data).
- **OLTC**: ±16 steps of 0.625 % on the HV side, target 1.00 pu at the 34.5 kV bus.
  - ANDES: `_oltc_settle` moves the L_MV tap before the event (up to four power-flow
    passes). Inside the window the tap does not move — real OLTCs take tens of seconds.
  - Dispatch (pandapower): the tap **carries over between 60 s steps and moves at most
    3 positions per step**. *Assumption (a setting, not physics):* ~30 s first-step delay
    and ~10 s per further step, so ≤ 3 moves per minute. At the start of a scenario it is
    settled (steady state before the event).
- `check_oltc_holds_mv` (regression): ANDES bus 4 within half a step; the angle across
  the main transformer at full load 0.22° → 5.18° (the impedance is really there);
  dispatch bus 4 1.0019 tied / 1.0006 islanded; **falsification** — tap pinned at
  neutral leaves bus 4 at 0.9671 pu; rate limit — from neutral the tap goes −3, −5
  (moves 3, 2) and holds.

**Effect (sample, section 6).** The 34.5 kV bus is held near 1.0 pu instead of sagging to
0.96: the voltage terms (`vq_ac`, `vq_gpu`, `vq_band`) rise 0.3–1.2 points in every
transient scenario. That is the adopted design doing what it was specified to do.
**Sensitivity (FP-14, same day, with all four fixes in):** 1, 3 and unlimited tap moves
per minute agree to ≤ 0.2 points with no verdict change; only an OLTC held at its
starting tap costs points (0.9–2.3, one S6 verdict). The timing setting is not a design
driver; automatic control is. (An earlier check, made before FP-4, had an instant OLTC
moving NuScale S1 across PASS — that sensitivity disappeared once both frequency
extremes were scored.) Record: `FP14_15_oltc_and_inputs_20261017.md`.

## 2 · FP-2 — continuous settling time (closes A4-d) and the aligned UFLS dispatch

- `fs_settle` used whole minutes: a run whose frequency sat 0.2 mHz either side of the
  ±0.05 Hz band moved 0.4 points (a whole minute). Now the crossing minute is
  interpolated: `t_in = t0 + (a − 0.05)/(a − b)·(t_in − t0)`. Regression
  `check_fs_settle_continuous`: 0.2 mHz across the threshold moves the term
  2.8008 → 2.7960 (was 2.80 → 2.40); OFF reproduces the published step; a run that
  settles later still scores lower.
- A4-e recorded that the dispatch layer's UFLS shed fractions (7 % / 14 % of GPU) should
  be aligned with ANDES (10 % / 25 % of load) when A4-d landed. Done
  (`UFLS_DISPATCH_SHED = (0.10, 0.25)`); `check_ufls_pickup_sync` pins both.

## 3 · FP-3 — the grid-forming current limit inside the simulation

**Requirement.** ANDES's REGF1 has no current limit; the project applied 1.2 pu as a
pass/fail verdict on output **power** after the run. That is optimistic twice over:
the limit is on **current** (reactive current counts), and once a real unit reaches it it
stops being a voltage source.

**Fix — `regf1l.py`.** REGF1L = REGF1 with the outer voltage-PI outputs bounded, real-power
priority:

  |Id_ref| ≤ I_max,   |Iq_ref| ≤ √(I_max² − Id_ref²),   I_max = 1.2 · Sn / S_base

Both PIs are anti-windup hard limits. Everything else (droop, power-limit PI, inner
current loop, the C2.1 anti-windup tracking and restoration) is inherited unchanged.
Registered into ANDES at import; the pipeline, the G2 ladders, C1/C2.1 and G5 use it
whenever `GFM_ILIM_IN_LOOP=1`.

**What the record now carries.** `i_peak_pu`, `t_at_limit_s` and `i_after_100ms_pu`
(the worst current once the first 100 ms at the limit have passed). The references are
bounded, but the averaged inner loop (Te 5 ms) lets the instantaneous current overshoot
for a few ms at the event — a hardware limiter clips that, the model cannot — so the
test reads the current after the first 100 ms. A limited former no longer produces a
`GFM_OVERCURRENT` verdict: if it is too small, the run collapses or fails on frequency,
which is what would physically happen.

**Probe — BWRX-300, 8 halls, scram (the D-1 anchor case):**

| Former MW | Unlimited: power / current pu | Limited (REGF1L) |
|---|---|---|
| 180 | 1.34 / — | collapses (TDS does not converge) |
| 200 | 1.21 / — | collapses |
| 220 | 1.10 / 1.38 | collapses |
| 240 | — | diverges (V < 0.5 pu) |
| 250 | **0.97 / 1.217** | **survives**: 15.7 ms at the limit, 0.402 pu after 100 ms |
| 275 | 0.88 / 1.107 | identical to unlimited (limit never reached) |

- At 250 MW the old power-based test **passed** a unit whose current exceeded 1.2 pu;
  in the loop it survives because the limit binds for only 16 ms.
- Below ~245 MW the limited unit cannot hold the island at all. Under the old verdict,
  200 MW "failed on current at 1.20 pu" — the physical outcome is a collapse.
- The anchor stays at 275 MW (the 250 MW rung remains frequency-uncallable). Every
  other ladder point is re-derived in the re-sweep (`fp_ladders.py`), not assumed.

Regression `check_gfm_current_limit_in_loop`: 250 MW unlimited carries 1.217 pu current at
0.967 pu power; REGF1L holds it (15.7 ms at the limit, 0.402 pu after 100 ms); at
400 MW, where the limit is never reached, REGF1L and REGF1 agree to 0.0000 mHz.

## 4 · FP-4 — both frequency extremes of the transient window (found in validation)

The ANDES window is mapped onto the 60 s dispatch grid by a worst-deviation envelope —
one signed value per step. When a dip and an overshoot fall in the same minute the
smaller is lost. Found when FP-1's slight timing shift moved the NuScale reference
configuration's S5 dip (59.864 Hz) into the same minute as its overshoot (60.137 Hz):
f_min read 60.000 and `fs_under` jumped 1.6 points. Pre-existing, so it also affects
published records wherever the two extremes share a minute (S1's oscillation is the
main one: its overshoot was being dropped).

Fix: the pipeline records the window's own extremes (`andes_window_f_lo_hz`,
`andes_window_f_hi_hz`, stored in the record) and the scorer takes
`f_min = min(envelope, window low)`, `f_max = max(envelope, window high)`.
Regression `check_freq_envelope_both`.

## 5 · Off-path proof — every switch at 0 reproduces the published records

`fp_harness.py` re-runs stored cases through the production drivers without writing a
store. With `UPSTREAM_Z_DERIVED=0 FS_SETTLE_CONTINUOUS=0 UFLS_DISPATCH_ALIGNED=0
GFM_ILIM_IN_LOOP=0` (the first pass, before FP-4 existed):

- full/runs combos 1, 28, 55 (one per reactor) × S1–S7b: **24 / 24 identical** score and
  verdict; record-level differences only in cache-replay metadata and the time stamps
  of the downsampled trace tail (Linux vs Windows step placement, no metric moves).
- GFM store, combo 87 (BWRX-300 + 275 MW former) S7a: identical.
- After FP-4 and the OLTC rate limit were added, with **all five** switches at 0
  (`FREQ_ENVELOPE_BOTH=0` too): combo 1 × S1–S7b and combo 55 × S1, S6, **10 / 10
  identical**.

## 6 · On-path sample — what the re-sweep will move (prediction, not the result)

39 runs re-run with all four fixes through the production drivers (no store written):
the catalogue sweep of record, combos 1 / 28 / 55 (NuScale / BWRX-300 / Natrium, each
with the supercapacitor and the Megapack) × S1–S7b; and the 8-hall grid-forming store,
architecture A, combos 82, 85 (NuScale + 50 MW), 87 (BWRX-300 + 275 MW), 90, 93
(Natrium + 225 MW) × S7a, S1, S6.

**3 of 39 verdicts change:**

| Run | Published | With the fixes | What moved it |
|---|---|---|---|
| NuScale catalogue (combo 1), S6 | 75.0 DEGRADED | **76.0 PASS** | voltage +1.0 (FP-1) |
| NuScale + 50 MW grid-forming + supercapacitor (82), S1 | 78.0 PASS | **73.3 DEGRADED** | `fs_under` −5.7: the 59.49 Hz dip was never scored (FP-4) |
| NuScale + 50 MW grid-forming, no fast layer (85), S1 | 78.0 PASS | **72.9 DEGRADED** | `fs_under` −6.2, same cause |

**By fix:**

- **FP-4 is the largest mover.** In every S1 run one side of the swing was missing from
  the score: in the catalogue the overshoot (published f_max 60.000 Hz against a trace
  peak of 60.30–60.41), in the NuScale grid-forming runs the dip (published f_min
  60.000 against 59.45–59.50). Catalogue S1 −2.7 to −2.9 points (`fs_over` −4.0);
  NuScale grid-forming S1 −4.7 to −5.1. Across the five stores held here, **251 of 267
  S1 records** lost an extreme by more than 50 mHz; S4 10, S5 18, S7a 17, S6 8 of their
  records likewise. S2 none.
- **FP-1** lifts the voltage terms in every transient scenario: +0.3 to +1.5 points.
- **FP-2** moves `fs_settle` by −0.4 to +0.3.
- **FP-3** binds in none of the 15 grid-forming runs at 8 halls (0 ms at the limit), but
  the current is well above the output power the old verdict read: NuScale 50 MW S6
  carries **1.155 pu of current at 0.34 pu of power**; S7a with no fast layer 1.158 pu,
  within 4 % of the limit. At 10–11 halls, where G5 measured 1.39 pu of power, it will
  bind — that is what the ladders re-derive.
- Catalogue sample mean change +0.35 points; S7b (adequacy) unchanged, as it should be.

The BWRX-300 8-hall inverter ladder re-run with the fixes keeps the anchor: 275 MW passes
at +58.9 ± 22.0 mHz (was +58.0), 250 MW stays uncallable at −7.9 ± 24.8 (was +1.8), and
touches the current limit for 12 ms.


## 7 · Battery floor inside the transient window — shown non-binding

ANDES's grid-forming model has no energy state; the dispatch layer enforces the SoC floor
minute by minute. `fp_battery_floor.py` bounds the window from the stored records:
the energy the window could draw is at most inverter MW × window length (the whole
rating for the whole window), against (SoC at the event − floor) × MWh.

- 1,080 grid-forming runs (all 12 stores, 6–11 halls, A and B), pre-FP records:
  **0 where the window could reach the 0.05 model floor**; the tightest headroom is
  **14×** (NuScale, 50 MW / 100 MWh, 11 halls, S1, taking the lowest SoC anywhere in the
  run).
- Against a stricter 0.20 floor, 24 runs could (NuScale 50 MW / 100 MWh at 10–11 halls,
  the cases G5 already found energy-limited in the dispatch layer).
- Re-run after the re-sweep (`python fp_battery_floor.py`).

## 8 · Code changed

| File | Change |
|---|---|
| `andes_v13.py` | FP-1 constants, `upstream_z_pu`, `_oltc_settle`; FP-3 `former_model`, `former_current`, REGF1L in `add_gfm_plant` |
| `regf1l.py` | **new** — the REGF1L model and its registration |
| `smr_bess_sim_v13.py` | FP-1 dispatch transformer + rate-limited OLTC; FP-2 interpolated settle, aligned UFLS fractions; FP-4 scorer; switches |
| `v13_full_pipeline.py` | FP-3 limit-in-loop record fields; FP-4 window extremes; `ACACHE_MODEL_REV` "FP-20261017", `regf1l` in the fingerprint, `PUBLISHED_PHYSICS_FP` "1c847cb74c" (was "232108d7cd") |
| `generate_dashboard_v13.py` | the two FP-4 fields carried into the record |
| `arch_v13.py` | guard refuses any FP switch off; `run_config` stamps them |
| `c1_regf1.py`, `c2_1_former.py`, `g2_ladder.py`, `g2_fast.py` | `former_model()`; G2's current test reads converter current |
| `Track G/g4_economics.py`, `Track G/gen_trackG_dash.py` | read `g5_minima.json` like `g5_gfm` |
| `run_v13_regression.py` | new checks `upstream_z_sync`, `oltc_holds_mv`, `fs_settle_continuous`, `freq_envelope_both`, `gfm_current_limit_in_loop`; guard and leak lists extended. **Two existing checks re-based on FP-3:** `island_freq_discriminates` and `grid_forming_null` used a 150 MW former to carry the whole campus with no shed — with the limit in the loop that island collapses (correctly), so both arms now use 400 MW; both are discrimination tests (forming vs following, BusFreq vs a tripped rotor), not sizing tests. `store_integrity` accepts the pre-FP run_config stamp only under `FP_RESWEEP_PENDING=1`, which `fp_resweep.py` sets for its pre-sweep suite and drops for the suite it runs on the new stores |
| `fp_harness.py`, `fp_ladders.py`, `fp_resweep.py`, `fp_battery_floor.py` | **new** — proof harness, ladders, the re-sweep, the battery-floor bound |

Reference copies of every changed file: `*_pre_FP_reference.py`.

**17 Oct, 21:40 — OneDrive fix.** The first `fp_resweep.py` run stopped in the ladder
step (218 of 270 rungs done) on `PermissionError: [WinError 5]` renaming a ladder file:
the OneDrive client had the file open to upload it. `arch_v13.robust_replace` retries the
rename with backoff (~40 s); every atomic write uses it — run records
(`arch_v13.write_record`), cache entries (`v13_full_pipeline._atomic_write`) and the
ladder files. No physics change (fingerprint unchanged); the run resumes where it stopped.

## 9 · The re-sweep (to run on the PC)

`python fp_resweep.py` — preflight guard and REGF1L generation, regression suite, stores
moved to `full/<store>_pre_FP_20261017`, `fp_ladders.py` (the 18 inverter minima →
`Track G/g5_minima.json`), then the 25 stores, then a completeness count. Logs
`logs/fp_20261017_*.log`; resumable. Then, from the new stores: dashboards, CSVs, Track G
outputs, Conclusions statistics, plot plans, the final dashboard and the map.

## 10 · Decision-log entry

- **Decision:** adopt FP-1–FP-4 as the published physics.
- **Alternatives:** keep the placeholder impedance and the verdicts and state them as
  limitations (Rev 74); fix only FP-3.
- **Key assumptions:** transformer vkr 0.5 %; GSU 8 %Z, 1.3 MVA/MWe; OLTC ≤ 3 moves per
  minute; inverter current limit 1.2 pu with d-axis priority.
- **Why:** each moved, or could move, a verdict; the adopted design specifies the
  transformer and OLTC; the current limit is a physical behaviour, not a scoring rule.
- **Risks:** the OLTC must be in automatic control (FP-14: a held tap costs up to 2.3
  points); the REGF1L inner-loop overshoot is a model artefact bounded by reading
  current after 100 ms.
- **Revisit if:** transformer vendor data (impedance) differ from the assumptions; a manufacturer's grid-forming current-limit strategy is q-priority or
  uses virtual impedance.
