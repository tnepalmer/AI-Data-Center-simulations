# Version 13 — Corrected Physics

_Model generation v12 physics, consolidated and renamed to v13 on 2026-09-23; see `00_INDEX_V13.md` §6 for the rename map._


> **Architecture: GRID-PARALLEL.** Every result in this document is for the
> grid-parallel architecture — behind-the-meter with islanding capability
> (decision 2026-09-03). The off-grid / islanded comparison is **Track F** and
> is reported separately. Labelled 2026-09-24 under Track F sub-step F-lbl.

Implements the five fixes from `v11_physics_review.md`, the design-review
studies (gaps #2–#4, #6, #8, #9), and the protection-in-loop relay layer.
All claims verified empirically against ANDES 1.10.1.

## What was verified before fixing (v11 as-shipped, see v11_null_test_evidence.txt)

- Null test: disabling all storage droop (`ddn=0`) changed the S7 nadir by
  **0.0015 Hz**. The ESD1 BESS/TES fleet (380 MW nameplate) peaked at
  **6.7 / 3.4 / 0.01 MW** — electrically inert, as predicted (ANDES PVD1 `ddn`
  is over-frequency curtailment only).
- v11's "scrammed" reactor was producing ~180–190 MW at t=45 s (76% of
  pre-event load) because the governor stayed in service — the SCRAM undid
  itself through droop response.
- `kw` (synthetic inertia) exists on ANDES GENROU but appears in **no
  equation** — vestigial; Natrium's kw=0.3 never did anything.

## The five fixes (andes_v12.py)

1. **SCRAM caps TGOV1.VMAX** (system-base pu — ANDES converts governor params
   at setup) to the 30% stored-steam level. Verified: 74.9 MW at t=45 s vs
   75.6 MW target.
2. **ESD1 → REGCA1 + REECA1 + REPCA1** per storage device, each on its own
   plant bus + tie line so the REPCA1 Pline loop measures device output.
   REPCA1 `Dup` provides true under-frequency droop; gains scaled by
   Sn/BASE_MVA (ANDES's plant P loop is system-base; verified: 150 MW BESS
   injects exactly 2× the 75 MW BESS). TES carries a 3 s power-order lag +
   10%/s ramp (steam path). PMIN=-1 enables charging. No SOC state; energy
   over 70 s windows < 1% of MWh ratings (checked).
3. **Machine bases corrected**: GENROU Sn = rated_mw/0.9; TGOV1 VMAX = rated;
   R a true per-unit droop. Inertia no longer overstated 1.45–1.6×.
4. **Convergence gating**: run_tds raises TDSFailed on PF/TDS failure, early
   stop, sub-0.5 pu voltages, or non-physical frequency. No more v_min=0.0
   rows scored as results.
5. **54-run sweep re-run** (`run_v12_batch.py`, resumable; now with relay
   columns → `batch_v12_relay_results.csv`).

## Headline results (native sweep, no relays — bounding case)

| | v11 claim | v12 corrected |
|---|---|---|
| S7 verdicts | mostly PASS, 9 UFLS S1 in 189 | all 27 S7 runs trip UFLS S1 |
| Worst S7 nadir | 58.80 Hz (BWRX only) | 58.66–58.98 Hz (every SMR) |
| BESS sizing effect | none (slow), mHz (fast) | ~0.10–0.15 Hz across sweep |
| S7 reconnect | clean | infeasible without secondary control |
| S2 islanding | PASS | still PASS (~59.7 nadir) — real |

## Full 648-run dashboard (dashboard_v13_full.html)

The complete pipeline (3 SMRs × 3 fast layers × 9 manufacturer ESS
× **8 scenarios**: pandapower dispatch each minute + one ANDES window per
scenario + scoring) via `v13_full_pipeline.py` + `run_v13_full.py`, rendered
by `rebuild_dashboard_v13.py --from-runs`.

**Sweep of record: 2026-09-26, 648 runs / 81 combos / 8 scenarios**, 240 PASS /
327 DEGRADED / 81 FAIL, top configuration NuScale 4×77 + CleanSource flywheel
42.5 MW + Megapack 48u at **78.70**. The eighth scenario is the S7 split (S7a
prompt restart, S7b extended 24–72 h outage), and S7b is scored on adequacy
terms only — its score is **not comparable** to any transient-scored scenario.
See `00_INDEX_V13.md` §4.1 for the full table and §10 for what is still open.

Pipeline corrections vs v11's full dashboard:
1. **Event-window load snapshot** at the pre-event operating point
   (scram_min/island_min), not the scenario midpoint (which for S7 lands in
   the post-shed phase, understating the SCRAM and double-counting the shed).
2. **Worst-deviation envelope** mapping the fine ANDES trace onto the 60 s
   dispatch grid (pointwise sampling missed a t≈14 s nadir entirely — v11's
   dashboard traces and f_min scoring never saw the dip).
3. **Relay regeneration (current state):** all 81 S7 runs include
   protection-in-loop. S7 nadirs 58.99–59.25 Hz; the 25 MW S1 shed arrests
   every event; no S2 operation. The blind-reclose probe was removed
   (`try_reconnect=False`): reconnection is sync-check-blocked by physics,
   so all S7 runs report reconnect_blocked.

Verdicts (relay-current): 345 PASS / 193 DEGRADED / 29 FAIL.
Companion page: **`validation_dashboard_v12.html`** carries everything
outside the 63-combo grid (regression suite, anchors, S8/CCT, N-1, turbine
trip, reconnection finding).

## S8 — Three-phase fault + critical clearing time (gap #2)

`run_s8_fault()` / `find_cct()`: severe 3φ fault (xf=0.03 pu; truly bolted
faults make the algebraic system singular at fault-on per ANDES docs) at
bus 4, islanded/grid-tied, h=1/240 s. Sweep: `run_v12_cct.py` →
`cct_results.csv`, `V12_s8_fault_cct.png`.

| SMR | Islanded CCT | Grid-tied |
|---|---|---|
| Natrium | > 21 cycles (> 350 ms, sweep ceiling) | > 21 cycles |
| NuScale | 18–21 cycles (300–350 ms) | > 21 cycles |
| BWRX-300 | 18–21 cycles (300–350 ms) | > 21 cycles |

All ≥ 3× typical 3–6 cycle protection clearing. First scenario class where
Natrium's storage visibly differentiates. The GPU bus dips below the
0.85–0.88 pu rectifier floor during faults (ITIC) — see protection layer.

## Bridge N-1 contingency study (gap #3)

`run_v12_n1.py` → `n1_results.csv` (no relays) / `n1_relay_results.csv`
(relays). S7 at 150/75/155 MW with one asset offline:

- **No relays (bounding):** every single-BESS contingency escalates through
  UFLS S2; NuScale fast-out nadir 57.37 Hz approaches the 57.0 Hz
  generator-trip floor. Slow-out is worst at settle (sustained 58.35 Hz);
  fast-out worst transiently. Only Natrium TES-out stays at S1.
- **With relays:** a single 25 MW S1 shed catches every contingency, but
  NuScale fast-out bottoms at **58.515 Hz — 15 mHz above the S2 pickup**.
- Design implication: the BESS fleet has no redundancy at recommended
  sizing; protection is a load-bearing layer, not a backstop.

## Protection-in-loop (gap #4)

UFLS + GPU-undervoltage relays operate via fixed-point event coupling
(`run_with_relays`): run, detect the EARLIEST new pickup, schedule its shed,
re-run; one event per iteration (a stage-1 shed may prevent stage 2 —
causality); events latch. Settings with basis: UFLS 59.3/58.5 Hz, 6-cycle
delay, 10%/15% blocks on the GPU tier (NERC PRC-006-style); GPU UV trip
< 0.70 pu for > 20 ms (ITIC), 50% of fleet (rest behind the fast-BESS/UPS
layer). **Restoration is not simulated**: PRC-006 restoration is
operator-paced minutes-scale block re-pickup after f ≥ ~59.8 Hz holds, and
GPU compute restarts from checkpoint over ~10+ min — both outside the 70 s
horizon; sheds latch and restoration belongs to the dispatch/economics layer.
Result: sweep S7 nadirs improve 58.31–58.92 → 59.13–59.26 Hz with exactly
one 25 MW stage; S2 never operates. No-relay tables remain as the
"protection fails to operate" bounding case.

## Reconnection / synchronization (gap #5 — documented, not simulated)

Post-SCRAM the island settles 0.4–0.5 Hz low — droop holds a
deficit-proportional offset by design, indefinitely — permanently outside
IEEE 1547-class sync-check windows (ΔV ≲ 10%, Δf ≲ 0.1 Hz, Δδ ≲ 10–20°).
The scenario's t=150 min reconnect is **not achievable as modeled**;
`reconnect_blocked` flags are the evidence. v11 never surfaced this because
its broken SCRAM drifted the island back to 60 Hz. Resync requires secondary
frequency control (IEEE 2030.7 function), a grid-forming asset (v13 REGF1),
or a deliberate deep-shed-to-balance sequence — controlled
sequence-of-events studies, deliberately out of v12's autonomous-response
scope.

## Validation anchors (gap #6) — why this section exists

Through v11, every sprint was validated against the previous version of the
same model. That cannot detect a shared error, and it didn't: five sprints
sat on inert storage and a self-rescuing SCRAM. Two external anchors were
chosen to cover the two distinct failure surfaces: the
*toolchain/methodology* could mis-simulate known physics (anchor 1), or the
*parameters/wiring* of our system could disagree with theory (anchor 2).
Neither can be satisfied by self-consistency.

### Anchor 1 — Anderson & Fouad WSCC 3-machine 9-bus
(`validate_wscc9.py` → `validation_wscc9.txt`)

The most-published transient-stability case in existence (Anderson & Fouad,
*Power System Control and Stability*, Ch. 2 example). ANDES's bundled WSCC
static case + the textbook classical machine data (H = 23.64/6.4/3.01 s on
100 MVA, x′d = 0.0608/0.1198/0.1813), reproducing the textbook event — 3φ
fault at bus 7 cleared after 5 cycles by tripping line 5-7 — with the SAME
integration settings, fault application, and stability logic as the v12 S8
study. Chosen because it exercises our exact CCT methodology end-to-end.
Result: stable (textbook: stable); gen-2 first swing **83.4° vs ~85°
published** (≈2%), peak 0.45 s post-fault; CCT bracket 0.133–0.167 s,
consistent with the ~0.16 s commonly reported.

### Anchor 2 — closed-form frequency-response cross-check
(`validate_sfr.py` → `validation_sfr.csv`)

Targets our system's parameters — exactly where v11 failed (the v11 review
diagnosed the self-rescuing SCRAM by hand-computing the droop equilibrium).
Each SMR's islanded microgrid receives a pure +50 MW load step and is
compared with closed forms: initial ROCOF = ΔP·f₀/(2H) on the machine base
(tests FIX-3 — v11's 500 MVA base error would read ~45% low) and the
droop-equilibrium settling frequency from governor + damping + storage gains
(tests FIX-2 — v11's inert ESD1 would be ~2.5× off). Results: ROCOF within
4.2–6.8%; ideal-droop settle within 7–13%, closing to **4.2–5.3%** when the
one known omission — the ±0.036 Hz IEEE 1547 deadband — is added. The
residual's structure is itself evidence: explained by a specific documented
feature, not unknown error.

## TES reactor-side assumptions + turbine-trip bounding case (gap #8)

**Declared assumption:** S7 assumes the turbine-generator survives the
reactor trip. This does heavy lifting: (a) the 30% stored steam flows
through that turbine; (b) Natrium's TES discharges through the *same*
turbine (the salt loop has no generator); (c) TES is represented as an
equivalent injection at the SMR bus with a 3 s steam lag rather than shaft
power — electrically equivalent at this fidelity (230 MW combined < turbine
rating) but stated; (d) sustained steam-cycle operation needs powered
feedwater/condensate house loads, not modeled. Natrium's ranking advantage
is conditional on "reactor trips, turbine rides through."

**Bounding run** (`run_s7_turbine_trip` → `s7t_turbine_trip.csv`): turbine
trips WITH the reactor. All three SMRs: **islanded → collapse** (no
synchronous source remains; grid-following storage cannot form a grid,
regardless of MW/MWh); grid-tied → rides through. S7 outcomes bracketed:
turbine survives → managed 25 MW shed; turbine doesn't → total blackout
unless a grid-forming asset exists. Strongest motivation for v13 item #1.

## Falsification regression suite (gap #9)

`run_v12_regression.py` — run after ANY model change. Each check encodes a
failure mode that actually occurred and survived "new vs old" validation:

| Check | Guards against | Current result |
|---|---|---|
| `storage_null` | v11's inert ESD1 | nadir moves 7.85 Hz when droop zeroed (need > 0.3) |
| `scram_cap` | self-rescuing governor | mech @45 s 74.9 vs 75.6 MW target (±10) |
| `sizing_sense` | sizing-blind heatmap | doubling fast BESS moves nadir 0.070 Hz (> 0.05) |
| `wscc_anchor` | broken methodology | textbook stable, swing 83.4° (75–95) |
| `sfr_anchor` | wrong bases/wiring | ROCOF 4.2%, settle 4.2% (< 10%) |

Usage: `python run_v12_regression.py` (~3 min) or `--check <name>`.
Exit code = failures. Operating rule: **never validate a model only against
its previous version — every knob gets a null test, every result an
external or analytical anchor.**

## v13 roadmap (deferred by design review, June 2026)

1. **Grid-forming slow BESS (REGF1)** — survive full SCRAM / turbine trip,
   real black start, island frequency restoration.
2. **Resynchronization sequences** — sync-check supervision + IEEE
   2030.7-style controlled resync (requires #1 or secondary control).
3. **Economic layer** — prices the 25 MW shed × restoration time, the N-1
   redundancy question, and TES value. Assumption-forward workbook.

## Files

- `andes_v12.py` — corrected simulation module (+S8, S7T, relays)
- `verify_findings.py` + `v11_null_test_evidence.txt` — v11 null tests
- `run_v12_batch.py` → `batch_v12_relay_results.csv` (54-run sweep, relays);
  `batch_v12_results.csv` (pre-relay bounding case)
- `run_v12_n1.py` → `n1_relay_results.csv` / `n1_results.csv`
- `run_v12_cct.py` → `cct_results.csv`; `V12_s8_fault_cct.png`
- `validate_wscc9.py` / `validate_sfr.py` → `validation_wscc9.txt` /
  `validation_sfr.csv`
- `run_v12_regression.py` — falsification gate (5 checks)
- `v12_full_pipeline.py` + `run_v12_full.py` + `gen_full_dash.py` →
  `dashboard_v12_full.html`; `batch_v12_full_results.csv` / `_rankings.csv`
- `make_validation_dashboard.py` → `validation_dashboard_v12.html`
- `make_v12_plots.py` → `V12_validation_natrium_s7.png`
- Requires `pip install andes pandapower`; `../version 10/` or local
  v10 modules on path.
