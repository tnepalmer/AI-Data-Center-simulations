# Track G — Campus sized as a fraction of reactor output: scope, decisions and prediction

**Opened 5 Oct 2026 by Nathan.** This chat is the Track G chat (standing rule: one chat per track).
Live checklist: Track G gate (artifact, Rev A) · map tab: Track G (project map Rev 51).
Provenance classes: `measured` · `derived` · `sourced` · `assumed` · **policy** (a chosen number, not a model output).

---

## 1 · The question

> **For each reactor, if the campus is sized as a fraction of what the reactor can deliver, what is the
> minimum energy storage — grid-forming inverter MW, battery MWh and fast-layer MW — that passes the
> current criteria, and which fraction gives the lowest cost per MWh actually served?**

Every result to date sizes storage against **one fixed 250 MW campus**, so each reactor is tested at a
different fraction of its own output (NuScale 81 %, BWRX-300 83 %, Natrium 72 %). The storage need is
driven by the **ratio** of load to generation, not by absolute megawatts:

- **Inverter rating** follows the post-scram deficit — campus load minus the generation still running.
- **Fast layer** follows AI load swings (∝ campus) against the reactor's ramp capability (∝ reactor rating).
- **Headroom** below 100 % is spinning margin the reactor contributes; at 100 % storage carries every up-swing.

Track G sweeps that ratio. **The 250 MW results are untouched** — Track G is additive, and its 8-hall
point is the existing campus, which is the anchor every Track G layer must reproduce.

## 2 · Decisions taken 5 Oct 2026 (Nathan)

| ID | Decision | Why | Revisit if |
|---|---|---|---|
| **G-1** | Open Track G. Keep every 250 MW result of record as is. | The 250 MW sweep, Track C, Track F and Track D stand; Track G answers a different question. | — |
| **G-2** | Size storage for **both architectures**, A (grid-parallel) and B (permanently islanded). | In A, storage only bridges to grid import; in B it carries the island alone. The difference is the **islanding storage premium**. | — |
| **G-3** | Sweep in **whole halls, about 60–100 %** of reactor output. | Every point is a buildable campus. A hall is **31.25 MW of facility load** (249.97 MW / 8; 24.99 MW of it GPU nameplate). | a non-hall campus unit is adopted |
| **G-4** | **Current pass criteria** — the same tests the 250 MW work used (§4). | Results stay comparable with the sweep of record and with D-1. | Nathan sets a stricter criterion |
| **G-5** | **This chat is the Track G chat.** | Standing rule. | — |

**Correction, stated rather than buried.** The first answer in this chat called a hall "25 MW". That is the
GPU nameplate per hall; the facility load per hall is **31.25 MW**. The cost table in that answer was
computed at 31.25 MW per hall, so no number in it moves — only the wording was wrong.

## 3 · Sweep points (`derived` from published reactor ratings, which are never adjusted)

Campus peak = halls × 31.25 MW. Fraction = campus peak ÷ reactor MWe.

| Reactor (MWe) | Halls → campus MW (fraction) |
|---|---|
| **NuScale VOYGR-4** (308) | 6 → 187.5 (61 %) · 7 → 218.7 (71 %) · **8 → 250.0 (81 %)** · 9 → 281.2 (91 %) · *10 → 312.5 (101 %)* |
| **BWRX-300** (300) | 6 → 187.5 (63 %) · 7 → 218.7 (73 %) · **8 → 250.0 (83 %)** · 9 → 281.2 (94 %) · *10 → 312.5 (104 %)* |
| **Natrium** (345) | 7 → 218.7 (63 %) · **8 → 250.0 (72 %)** · 9 → 281.2 (82 %) · 10 → 312.5 (91 %) · 11 → 343.7 (100 %) |

**Bold** = the existing campus (anchor). *Italic* = peak above the reactor rating — run in both architectures (G-7).
That is **13 points** inside 60–100 % plus the two above-rating points — **15 per architecture, 30 in all** (G-7).

## 4 · The pass criteria, written out (G-4)

1. **Inverter MW** — after a scram, the checkpoint holds: island frequency stays above the 59.3 Hz UFLS
   pickup by more than the measured ripple (the C2.4 test behind D-1: +50 mHz against ±22 mHz), with the
   ≤ 20 ms post-scram shed (D-2) and the 6-cycle stage-1 delay (D-6). The NuScale scram is the
   **single-module trip** the sweep already uses (`post_scram_frac` 0.75), which F5 puts at 92–96 % of trips;
   the plant-wide trip is reported as the bound, not sized to (G-6).
2. **Battery MWh** — architecture B: the C3 ride-through test (critical tier held through the
   checkpoint-and-shutdown window). Architecture A: bridge to grid import at the D-5 addendum ramp of
   25–50 MW/min.
3. **Fast layer MW** — S1 (training surge) and S6 (training → inference) with **no UFLS stage-1 operation**,
   which A4-e now charges 30 points.
4. Every other scenario keeps the verdict rules of the sweep of record.

## 5 · Sub-steps and exit criteria (hours are **budgets**, not measurements)

| ID | Sub-step | Exit | Budget |
|---|---|---|---|
| **G0** | Scope, decisions, prediction (this note) | Note, gate and map tab published; prediction written **before** any run | 1 h |
| **G1** | **Make campus size a parameter** in every layer | `n_halls` threads through `andes_base_v13` (`LOAD_S7`), `andes_v13` (shed curve, UFLS blocks, shed arithmetic), `smr_bess_sim_v13` (scenario clip limits, S3 hall, S7 shed, pandapower loads and ESS limits, the 220 MVA unit-sub bank scaled by parallel count so impedances stay proportional), `v13_full_pipeline`, `trackd_model`. **`n_halls = 8` reproduces the sweep of record exactly** — new regression check `campus_scale_identity`, suite 25 → 26. | 6 h |
| **G2** | **The minimum-storage solver** | Bisection per quantity, ordered inverter → fast layer → MWh, then one re-check pass for coupling. **Falsification anchor: BWRX-300, 8 halls, architecture B returns 275 MW within one bisection step** (D-1). | 5 h |
| **G3** | **Run the sizing** | Both architectures × all points. Table of inverter MW, MWh and fast-layer MW per point, each also as a fraction of reactor MWe; every record carries architecture and provenance. | 4 h |
| **G4** | **Economics at each point** | `trackd_model` re-run with **G3's storage sizes** (not linear scaling): all-in $/MWh served and lost GPU time vs fraction; the lowest-cost fraction per reactor and architecture. | 3 h |
| **G-int** | **Integration** | Map, gate and a report section; regression suite green; answers Track D's open decision on the reactor's spare capacity with numbers. | 2 h |
| | | **Total budget** | **21 h** |

**Found while scoping G1 (`measured`, grep, 5 Oct):** 35 lines across four modules carry a 250 MW-specific
value — `LOAD_S7 = 211.4 / 21.14 / 17.13 / 0.3`, scenario clips at 250 MW, `_S7_GPU_SHED_MW`, the
pandapower ±200 / ±100 MW ESS limits and 160 MW GPU load, the 220 MVA bank, and the shed arithmetic in
comments that the code mirrors. This is the defect family the project has paid for six times: **one
decision landing in one layer and not another.** G1 finds every one of them, and the identity check is
what proves it did.

## 6 · Prediction — written before any run (`derived`, not measured)

Post-scram generation deficit = campus load − generation still running:

- **NuScale:** three modules remain, **231 MW** → deficit = max(0, campus − 231).
- **Natrium:** **172.5 MW** remains (17.5 MW + the 155 MW salt-storage turbine, `andes_v13` shed arithmetic) → campus − 172.5.
- **BWRX-300:** nothing remains → deficit = whole campus.

| Halls (campus MW) | NuScale deficit | BWRX-300 deficit | Natrium deficit |
|---|---|---|---|
| 6 (187.5) | **0** | 187.5 | — |
| 7 (218.7) | **0** | 218.7 | 46.2 |
| 8 (250.0) | 19.0 | 250.0 | 77.5 |
| 9 (281.2) | 50.2 | 281.2 | 108.7 |
| 10 (312.5) | 81.5 | 312.5 | 140.0 |
| 11 (343.7) | — | — | 171.2 |

**Predictions, each falsifiable by G3:**

1. **NuScale has a cliff between 7 and 8 halls.** At ≤ 7 halls (≤ 71 %) the single-module scram leaves no
   deficit, so the S7a inverter requirement collapses and **the governing scenario switches to S1/S6**. Above
   it, the requirement grows about 1 MW of deficit per MW of campus.
2. **BWRX-300 scales linearly with campus**, about 1.1 × campus MW of inverter (the D-1 ratio, 275 / 250),
   at every point. No cliff.
3. **Natrium sits between them**, linear in campus − 172.5, so its inverter need is set by the salt-storage
   turbine staying online.
4. **Architecture B needs more MWh than A at every point; inverter MW is close in both**, because the
   transient is islanded in both (decision A4-a) and the tie only changes the energy horizon.
5. **The lowest-cost fraction is not the same for the three reactors** — for the single units, near the top
   of the range; for NuScale, at 7 or 9 halls depending on how much the cliff saves in storage against the
   refuelling shortfall the extra hall causes.

## 7 · Decided 5 Oct 2026 (second set, Nathan) — formerly the open questions

| ID | Decision | Why (Nathan's reasoning) | Consequence |
|---|---|---|---|
| **G-6** | **NuScale storage is sized to the single-module trip.** | That is what the S7a / S7b split exists for: the short, cause-known scram is the transient case; the extended, cause-unknown outage is the adequacy case. | The plant-wide trip is reported as a bound, not sized to. The predicted 7-to-8-hall cliff stays in play. |
| **G-7** | **The two above-rating points run in both architectures** — NuScale 10 halls (101 %), BWRX-300 10 halls (104 %). | Shows how the ESS operates in each high-stress scenario when the campus peak exceeds the reactor. | Sweep is **15 points per architecture**. In architecture B those points can only be met at peak from storage, so they are where the battery's energy (not just its power) is exercised; in A the tie carries the excess. |
| **G-8** | **The reactor load-follows at campus load.** | Confirms Track D's recommendation (D0-d §4). | Every point has headroom = reactor MWe − campus load, available as up-ramp. Closes the operating-mode half of Track D's open headroom decision; whether to grow the campus is what Track G now answers with numbers. |

All three open questions are closed. Nothing in Track G waits on a decision; **G1 is next.**

## 8 · What Track G reuses

The 9-bus model, the A1 per-rack load model (which scales by hall), the scenario set, the sweep harness,
scoring, the A4-e relay charging, the C2.4 checkpoint test, the C3 ride-through test and the Track D
economics model. Pinned constants stay pinned: `ANDES_TSTEP_SWEEP = 1/30`, `ANDES_TSTEP_GRIDFORMED = 1/240`.
