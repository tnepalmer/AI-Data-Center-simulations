# W5 Load-Input Freeze — Track A

**Effective Monday 21 September 2026 · Track A · ASU Team 22**
**Status: DECLARED — 24 September 2026, by Nathan Palmer (Track A owner).**

---

## 0 · Declaration

**The W5 load-input freeze is hereby declared.** The nine load constants (§2),
the campus structure (§3), the critical-load staircase (§4) and the scenario /
shed policy (§5) are **frozen inputs** as of **Monday 21 September 2026**.

The effective date precedes the declaration date because **no load input has
moved since 3 September** — verified against the code, not a write-up — so
there is no interval in which a frozen value could have changed unrecorded.
Declaring on the 24th does not backdate a decision; it records one that the
evidence already supports.

**What this freeze covers:** §2 nine constants · §3 campus structure · §4
critical load and shutdown integral · §5 scenarios and shed policy.

**What it does NOT cover, and which remains open:** model physics, protection
settings, scoring, and Tracks C, D, E. Also explicitly outside the freeze:

* **FAIL 2 (water, 313 acre-ft/yr)** — a siting and permitting question owned
  by Track D, not a load input. It cannot move a frozen constant. See
  `A2_INHERITED_FROM_TRACK_A1.md` and `A1_6_pue_wue_verification.md` §6.
* **A5.1-a** — island-duration integration and site restoration requirements.
  The basis was resolved 16 Sep; no frozen load value depends on it.
* The four **frozen-but-unsourced** inputs named in §7. Freezing them does not
  make them true; it makes them auditable.

**Amendment from this point is by §9 only.** A frozen input changes by a new
entry in `A_DECISION_REGISTER.md` naming the input, the reason and the
invalidated results, plus a re-run of the affected sweep. Silent edits are the
failure mode this track exists to prevent.

> **AMENDED ONCE, 24 September 2026 — `A-W5-a`.** §5 (scenarios and the shed
> policy) has been amended: S7 is replaced by S7a + S7b and the island duration
> moves 115 → 120 min. The procedure in §9 was followed in full. See §5.1 below
> and `A_DECISION_REGISTER.md` Rev 2.2. **The rest of the freeze stands
> unamended**, and S1–S6 were proved unmoved by measurement, not assertion.
>
> **AMENDED AGAIN, 25 September 2026 — `A-W5-d` and `A-W5-e`.** Two further
> amendments to §5, both landed **before** the 162-run re-sweep so it runs once.
> **`A-W5-d`** makes the TES credit horizon-aware in the adequacy layer and
> **moves no number** — the frozen 70.85 MW shed is reproduced exactly, and 360
> pre-existing adequacy fields were measured unmoved. **`A-W5-e`** moves the
> relay loop from rotor speed to island frequency and **is a re-baseline**: up to
> 108 of the 567 stored runs move by 6–50 mHz if recomputed, no UFLS stage set
> changes, and no measured score or verdict moves. See §5.2 and
> `A_DECISION_REGISTER.md` Rev 2.4. **Both await Nathan's ratification.**
>
> **AND `A-W5-f`, 25 September 2026 — DECIDED BY NATHAN.** S7b's cause branch is
> the **independent single-module** one: `post_scram_frac = 0.75`, **231 MW**.
> Its provenance is **`assumed`**, and it is an **explicit departure from §6's
> asymmetry rule** — recorded as a departure, not smoothed over. **NuScale's S7b
> goes 8.8 FAIL → 100.0 PASS**, lifting every NuScale combo's weighted average by
> **+9.12 points**; Natrium and BWRX-300 do not move. See §5.3 and Rev 2.5.
>
> **AND `A-W5-g`, 25 September 2026.** Natrium's TES deliverable energy moves
> from an **assumed 511.5 MWh** to a **sourced-derived 852.5 MWh** (155 MW ×
> 5.5 h, two independent published figures, a **lower bound**). Both a
> **capacity correction (+1.67×)** and a **provenance upgrade** — the first
> amendment here that makes an input *better sourced*. The frozen **70.85 MW**
> shed still reproduces **exactly**; **Natrium's S7b moves 43.2 FAIL → 45.0
> DEGRADED**. See §5.4 and Rev 2.6.
>
> **AND `A-W5-h` + `A-W5-i`, 25 September 2026.** `A-W5-h` gives the one tank a
> **single source of truth** across both layers — and the reconciliation is
> **free**, moving zero dispatch arrays in all eight scenarios. `A-W5-i` finds,
> from sourced decay-heat and turbine-minimum-load figures, that **decay heat is
> a heat load, not a sustained power source**: Natrium's firm floor over 24–72 h
> goes **24.15 MW → 0.0 MW**, removing 1,739 MWh of credited energy. **Natrium's
> S7b goes 45.0 DEGRADED → 32.6 FAIL.** The transient layer is untouched —
> `scram_cap` still measures 17.4 MW. See §5.5 and Rev 2.7.

Everything below is read from the code, not from a write-up. Source files:
`smr_bess_sim_v13.py`, `andes_base_v13.py`, `andes_v13.py`
(renamed 2026-09-23 in the V13 consolidation; contents unchanged).

---

## 1 · What a freeze means here

From 21 September the values in §2–§5 are **fixed inputs**. The production
sweep runs against them. Changing any of them after the freeze invalidates
every downstream result and requires an explicit amendment recorded in
`A_DECISION_REGISTER.md`.

What the freeze does **not** cover: model physics, protection settings,
scoring, or anything in Tracks C, D and E. Those remain open — and A2.6-c,
A2.10 and A5.2 all changed physics *after* the constants were set, without
moving a single one of them. That separation is the point.

## 2 · The nine load constants

All derived, cited and patched 3 September (A1). Every superseded value is
preserved in an in-line comment. Consolidated derivation:
`A1_LOAD_MODEL.md`.

| Constant | Frozen value | Was | Basis |
|---|---:|---:|---|
| `COOLING_RATIO_BASE` | **0.10** | 0.38 | Five-path hydraulic model, every pump sized from a heat balance. Band 0.055–0.188. **No assumption set reaches 0.38** |
| `COOLING_RATIO_PEAK` | **0.11** | 0.42 | Design ambient + full heat load. *Not referenced anywhere in the codebase — candidate for deletion* |
| `COOLING_LAG_TAU_S` | **130.0** | 240.0 | Power-weighted: 39 s secondary transport (169 m³) + 80 s primary one-way + control lags. Band 100–180 s |
| `COOLING_MIN_MW` | **1.0** | 12.0 | VFD turndown floor at IT = 0 |
| `COOLING_CRITICAL_MW` | **7.9** | *new* | 39.3 kW per MW of IT at the moment of trip. **Not the same quantity as the idle floor** — the old model used one constant for both |
| `RECTIFIER_EFF` | **1.0** | 0.97 | IT tier defined at the rack PDU, so the in-rack chain (0.897) is already inside the IT figure. 0.97 double-counted it |
| `NETWORK_BASE_MW` | **16.5** | 18.0 | 3,520 switch chassis + 608,256 transceivers, 3-tier non-blocking fabric. DSP optics basis (A1.4-b) |
| `NETWORK_GPU_FRAC` | **0.003** | 0.03 | ~11× too large. Optics draw the same power regardless of traffic; only ASICs vary, ~10 % |
| `FACILITY_BOP_MW` | **0.3** | 6.0 | ~21× too large. True lighting/security/admin over 130,648 ft². The old 6.0 stood in for distribution loss (~3.6 MW), which belongs in the line impedances |

**Seven of the eight inherited values were wrong, two by more than an order of
magnitude.** The corrected facility total is **312.2 → 237.3 MW**, and the
fast-slewing share of facility load went **66 % → 84 %** — the dynamics get
harder, not easier.

## 3 · Campus structure (A1.1, A1.2)

| | |
|---|---|
| Reference rack | **GB300 NVL72, 142 kW at the PDU** (155 kW peak) |
| Pod | 8 racks, one 1.3 MW in-row CDU — 1.136 MW |
| Hall | 22 pods = **176 racks = 24.99 MW** — one transformer, one UFLS block, one cooling loop |
| Campus | **8 halls = 1,408 racks = 199.9 MW IT = 101,376 GPUs** |
| Diversity / peaking | **1.00 / 1.09 above nameplate** — collective operations phase-lock the cluster |
| Liquid fraction | `f_liq = 0.85` direct-to-chip; 15 % residual air costed separately |
| Design PUE / WUE | **1.113 / 0.240 L/kWh** — 7 of 9 sanity checks pass |

## 4 · Critical load and the shutdown integral (A1.5)

Critical load is **a decreasing staircase, not a scalar**.

| Phase | Duration | |
|---|---|---|
| 0 — durable checkpoint | **240 s** | 46–73 % of the integral |
| 1 — orderly GPU shutdown | **120 s** | |
| 2 — thermal decay | **1200 s** | TCS/FWS pumps stay at full flow |

**Energy to a safe state: 8.3–13.2 MWh** — about 7 % of a 200 MWh fleet.
**Energy was never the binding constraint.** What binds is power in the first
seconds, and the hold decision: holding the whole fabric costs 18.4 MW
indefinitely, shedding it after the checkpoint costs 3.7 MW. **Sized on 18.4 MW,
operating strategy deliberately left open** (A1.5-a) so C3 publishes a curve
rather than a point.

## 5 · Scenarios and the shed policy

**S1–S7 rest on sourced parameters** (A4). The shed policy is `postscram_deficit`
(A4-c-3): shed = sustained post-scram deficit on a rated basis, crediting firm
generation only, storage deliberately not credited.

| | Shed | UFLS | Total lost |
|---|---:|---|---:|
| NuScale 4×77 | 19.0 MW | **none** | 19.0 MW |
| Natrium 345+155 | 70.8 MW | stage 1 only | 95.8 MW |
| BWRX-300 | 211.4 (clamped) | — | island collapses |

**Acceptance criterion, and why it changed:** "prevent UFLS on the binding
reactor" is *unachievable* for Natrium — its nadir asymptotes just below the
59.3 Hz pickup and 110 → 170 MW of extra shed buys **97 mHz**. The guard now
asserts: NuScale no UFLS, Natrium stage 1 never stage 2, less total load lost
than A4-c-2.

### 5.1 · AMENDMENT A-W5-a — 24 September 2026

**Status: AMENDED.** This is the first amendment to a frozen input since the
freeze was declared on 24 September, and it was made by §9, not around it.

| | |
|---|---|
| **Input changed** | The S7 scenario definition. One scenario at an assumed **115-minute** island becomes **two**: **S7a** (prompt restart, cause known, island **120 min**, ANDES transient layer) and **S7b** (extended outage, cause unknown, **24–72 h**, adequacy layer). |
| **Reason** | Decision **F-1** (17 Sep) retired the 115 min: the restart timeline is bimodal and 115 min falls in the gap between the two modes — *"a value for a plant that does not exist."* **F0-a** (24 Sep) then measured the distribution from NRC Power Reactor Status Reports — **323 scram-like outages over 495 unit-years, 2021–2025** — giving **S7a ≤ 13.3 % (a ceiling, not a measurement)** and **S7b ≥ 86.7 %**. S7a's 120 min is the binding power-ascension floor across the reactor set, 2.0 h (NuScale), `derived` from sourced vendor ramp rates. |
| **Results invalidated** | The **81 stored S7 runs** and everything computed from them: the S7 column of the A6.0/A7.0 sweep, the S7 rows of `batch_v13_full_results.csv` and `batch_v13_full_rankings.csv`, the `avg_score` and rank of all 81 combos, and the **8.46-point S7 gap** behind **A6.0-a**. |
| **NOT invalidated** | **S1–S6**, and the **S7 ANDES transient results**. Both proved by measurement — a byte-copy pre/post comparison (`f2b_prove_s1_s6.py`): S1–S6 dicts, routing, operating points and cache keys bit-identical, plus a bit-identical full dispatch run; and S7a's pre-event operating point and ANDES cache key unchanged from published S7. |
| **Re-run** | **162 runs** (S7a + S7b × 81 combos). The 486 stored S1–S6 runs are reusable on the strength of that proof. The 81 old S7 files must be **archived, not left in place** — the resume logic keys on filename and would otherwise load them as a phantom ninth scenario. |
| **Verification** | Falsification suite **22/22 PASS** on ANDES 1.10.1 + pandapower 3.5.5. `scenarios_not_inert` now reports **8/8** with **no change to its logic** — the count was always derived, never hardcoded. |
| **Carried forward — BOTH NOW CLOSED, 24 Sep** | Two risks were carried out of this amendment and **both were decided by Nathan the same day.** (1) The scram family would have gone from **1-of-7 (14.3 %)** to **2-of-8 (25 %)** of every ranking on arithmetic alone → **`A-W5-b`**: weighted mean, S1–S6 = 1.00 baseline, S7a = S7b = 0.75, family **20.0 %**. (2) **S7b scored *higher* than S7a** (58.0 vs 57.4), because it never reconnects and so never ramps back → **`A-W5-c`**: S7b is scored on **adequacy terms only**, which also removes the double-count of the transient S7a and S7b share. Measured after: **43.2 vs 57.4** (Natrium), **8.8 vs 64.2** (NuScale). Neither decision touches a frozen input — **scoring is outside this freeze** (§1) — and they are recorded in the A-W5 series only because this amendment created them. **One live item remains:** S7b's adequacy score is built on the conservative `common_cause` branch per §6's asymmetry rule, a **placeholder for F0-b** that moves NuScale's S7b between **8.8 and 100.0**. |

**Authority:** `A_DECISION_REGISTER.md` Rev 2.2, entry **A-W5-a**.
**Implementation record:** `../Track F/F2_b_s7_split_implementation.md`.

**What §5 still freezes, unamended:** the shed policy `postscram_deficit`
(A4-c-3), the shed table above, and the acceptance criterion. The amendment
changed *which scenarios exist and how long the island lasts*; it did not touch
*what is shed or why*. `shed_effective` re-verified the Natrium 70.8 MW figure
after the change.

### 5.2 · AMENDMENTS A-W5-d AND A-W5-e — 25 September 2026

**Status: AMENDED, AWAITING RATIFICATION.** Two amendments, both by §9, both
landed before the re-sweep. Implementation record:
`../Track F/F2_c_prerun_fixes.md`. Authority: `A_DECISION_REGISTER.md` Rev 2.4.

#### A-W5-d — the TES credit is horizon-aware, and the shed table does not move

| | |
|---|---|
| **Input changed** | How Natrium's thermal store is credited when the S7b adequacy layer asks a **24–72 h** question. `tes_firm_equivalent_mw(E, P, T) = min(P, E/T)` — flat at the **155 MW tap** out to the tap-limited knee, falling as **1/T** beyond it. *(The store was 511.5 MWh / 3.30 h when this was written; `A-W5-g` (§5.4) replaced it with a sourced **852.5 MWh / 5.5 h**. The rule is unchanged; only its input moved.)* |
| **Reason** | **A distinction, not a correction to a number.** §5's shed table credits the 155 MW tap as **firm generation** (`250 − 24.15 − 155 = 70.85`). Over S7a's 2.0 h island that is sound. Over 24–72 h the honest horizon-averaged contribution is **21.3 / 10.7 / 7.1 MW — overstated 7.3× / 14.5× / 21.8×**. The defect was that a **stored-energy** asset was carried in the units and with the permanence of **firm generation**, and that **nothing expressed a horizon**. |
| **Results invalidated** | **NONE, measured.** 360 pre-existing adequacy fields compared across three reactors on a byte-copy pre/post arm: **zero moved**. S7b scores unchanged. `A-W5-c`'s 43.2 / 8.8 stand. |
| **What §5 still freezes** | **The shed table above is UNCHANGED and remains correct.** `_shed_deficit_mw` was not touched; the new function reproduces **70.85 MW exactly** at both 115 min and 120 min, so the frozen figure is now a *special case of a horizon-aware rule* rather than a value with no horizon. |
| **Verification** | Falsification suite **22/22 PASS**. `shed_effective` **strengthened**: the 115-min 70.8 MW assertion is unchanged and a second condition asserts the same arithmetic at 24 h gives **204.54 MW**, with the 133.69 MW difference equal to the lost credit exactly. Its first draft **failed** on a threshold the author picked; rebuilt on identities. |
| **Carried forward** | **`scram_floor_mw` is credited the same way and was deliberately not touched.** Natrium's 24.15 MW is `345 × 0.07`, decay heat at the **instant** of the trip, carried flat across 72 h — 1,739 MWh of credited energy against a tank that is 852.5 MWh even after `A-W5-g` raised it, and the term that gives Natrium `ad_endurance` 30/30 — **which `A-W5-g` then showed does not respond to storage energy at all.** It is **`post_scram_frac`'s sibling** and belongs to **F0-b**. Whatever that decision becomes, it should state whether the floor is **instantaneous or horizon-averaged**. |

#### A-W5-e — the relay loop reads the island, not the rotor

| | |
|---|---|
| **Input changed** | The signal `run_with_relays` scans for UFLS pickup: `GENROU.omega` (machine **rotor speed**) → `BusFreq` at bus 8 (**island frequency**). A real UFLS relay measures a PT on the load bus. |
| **Reason** | The signals part company when the machine is **capped by the scram but not tripped** — the rotor coasts while the island falls away. F2-a §7.2: **1750.6 mHz** and **920.6 mHz** of divergence on cases that cross UFLS **stage 1 and stage 2** on the island signal while the relay loop reported **no UFLS at all**. |
| **Results invalidated** | **This is a re-baseline. Up to 108 of the 567 stored runs** move if recomputed: **S4 × 3 reactors (81 runs)** — nadir −6 to −7 mHz, UFLS_S1 pickup **+100 ms**; **Natrium × S7 (27 runs)** — nadir **−49.5 mHz** at sweep ratings, pickups +133 / +67 ms. |
| **NOT invalidated, by measurement** | **S1, S3, S5, S6 bit-identical** (no relay fires); **S2 not on the relay path**; **NuScale × S7 bit-identical**; **BWRX-300 × S7 collapses identically**. **No UFLS stage set changed anywhere.** **No score, sub-term or verdict moved** in the four combos measured (S4 71.6 both signals, S7a 57.4 both). Decomposed in four arms: **the code change and the added BusFreq meters are both bit-identical** — all movement is the signal. |
| **Re-run** | The 162 outstanding runs, **and `acache/` must be archived.** It keys on `(reactor, kind, loads)` with **no code version**, and S7a/S7b share the retired S7 key — a surviving cache makes this fix **invisible in the sweep**, demonstrated by the **47.0 mHz** it would have hidden. |
| **Decision for Nathan** | The 486 stored S1–S6 runs remain reusable **only because the sweep resumes on filename**. The basis for reuse is now **the run store, not an unchanged model**, and the result is a **mixed-signal dataset** (S4 rotor, S7a/S7b island). **648 runs** removes that footnote for ~55 extra minutes. **A4-d** — `fs_settle`'s ±0.05 Hz step, which once flipped **30 verdicts on 0.3 mHz** — is why score-neutrality here is evidence from four combos, not proof. |
| **Not covered by this freeze** | Protection settings are outside the freeze (§1). `A-W5-e` is recorded in the A-W5 series because it invalidates results that §5's scenarios produced, not because the freeze required an amendment for a protection change. |

### 5.3 · DECISION A-W5-f — 25 September 2026 · the cause branch, **assumed**

**Status: DECIDED by Nathan.** Authority: `A_DECISION_REGISTER.md` Rev 2.5.
Implementation record: `../Track F/F2_c_prerun_fixes.md` §2.8.

| | |
|---|---|
| **Input changed** | `S7B_SCORING_BRANCH`, `common_cause` → **`independent`**: `post_scram_frac = 0.75`, **231 MW**, three of four NuScale modules still at power through a cause-unknown trip. |
| **Provenance** | **`assumed`.** Not `derived`, not `sourced`. Nobody established that three of four modules survive a **cause-unknown** event — that is S7b's whole premise, and no vendor document, NRC filing or operating record in this project speaks to it. Nathan chose it as a design basis: *"lets assume the NuScale modularity wins on this specific one."* The tag travels with the number, into every scored run **and every stored run record**. |
| **DEPARTURE FROM §6** | §6's asymmetry rule would take the **conservative** branch and record the optimistic one as an upside to be earned. It governed **A1.4-b** and **A1.5-b**. **Nathan is departing from it here, deliberately.** *For:* modularity is what NuScale is for, and assuming all four modules fail together evaluates a machine that is not the one being proposed; S7b is 1 of 8 scenarios and the horizon is already swept. *Against:* the error is genuinely asymmetric — if the siblings do not survive, the campus is dark for 24–72 h — and this single assumption decides whether NuScale wins or loses the scenario. |
| **Reported as a band** | The design basis scores; the conservative end is carried beside it. **NuScale 8.8 … 100.0, width 91.2 pts. Natrium 43.2 … 43.2 and BWRX-300 unchanged, width 0.0** — a common-cause trip does not repeal decay heat, so the assumption reaches NuScale and nothing else. |
| **Results invalidated** | **NuScale × S7b: 8.8 FAIL → 100.0 PASS (27 runs)**, and every NuScale combo's weighted average **+9.12 pts** (`91.2 × 0.75 / 7.50`, per `A-W5-b`). NuScale's `avg_score` lead over Natrium widens **1.3 → ≈10.4**; the top rank does **not** flip. The shift **exceeds the 8.46-point S7 gap** behind **A6.0-a**, which must therefore be re-read against the new sweep. S7a is untouched — it scores on the transient set and never read the branch. |
| **NOT invalidated** | S1–S6, bit-identical (`f2b_prove_s1_s6.py`, layers 1–3). |
| **Why this is narrower than "the floor is credited wrong"** | **231 MW and 24.15 MW differ in kind.** Three healthy modules at power are firm **and flat across 72 h** — a module at power does not decay — so F2-c §2.6's horizon objection **does not apply**; the question about them is whether they survive **at all**, a binary, which is what this assumption answers. Natrium's 24.15 MW is decay heat at the **instant** of the trip carried flat, where the objection applies in full. |
| **PENDING, interaction on the record** | Whether **Natrium's decay-heat floor** becomes horizon-averaged is a **separate, pending** decision. It is **left flat**, F2-c's **O-12** stands, and if it lands it lowers Natrium's firm floor across 24–72 h while leaving NuScale's 231 MW untouched — **widening** the gap `A-W5-f` opens, not closing it. |
| **Verification** | `shed_effective`, `metric_budgets`, `collapse_recorded`, `scenarios_not_inert`, `storage_null` — **all PASS**. |

**Note on §7's unsourced list.** `A-W5-f` adds a **fifth** item of that kind, and
it is the most consequential: **the independent-module premise is an assumption
carried as a design basis.** Unlike the other four it is *bounded and priced* —
the conservative end sits in every run record, so the cost of being wrong about
it is a known 9.12 points rather than an unknown.

### 5.4 · AMENDMENT A-W5-g — 25 September 2026 · the TES capacity is SOURCED

**Status: AMENDED, AWAITING RATIFICATION.** Authority: Rev 2.6. Implementation
record: `../Track F/F2_c_prerun_fixes.md` §2.9.

| | |
|---|---|
| **Input changed** | Natrium's deliverable TES electrical energy in the adequacy layer. **Was** `(0.70 − 0.20) × 1100 MWh × 0.93 = 511.5 MWh` — SOC window, tank size and RTE, **all three `assumed`, none sourced** — giving 3.30 h at the tap. **Now 155 MW × 5.5 h = 852.5 MWh**, `derived` from two `sourced` figures, **5.5 h at the tap**. |
| **Sources** | Natrium is **345 MWe boosted to 500 MWe** (a 155 MW tap) and the salt store sustains the boost *"for **more than** five and a half hours when needed"* — ANS / Nuclear Newswire article-490. Corroborated **independently** by World Nuclear News: *"over five hours of energy storage."* |
| **Reason — two things at once** | A **capacity correction**: the model **understated the store by 1.67×**. And a **provenance upgrade**: `assumed` → `derived` from `sourced`, retiring three unsourced constants from the adequacy path. **This is the first amendment in this series that makes an input better sourced rather than merely different**, which is worth saying because every other one has traded a number for a number. |
| **A LOWER BOUND** | Both sources say *"more than"* / *"over"*. 5.5 h is the **floor** of the published claim, so **every Natrium adequacy figure downstream is a floor**. Carried as `is_lower_bound`. |
| **Not double-discounted** | The published 5.5 h at 155 MW **already is** the usable window from a charged tank. The old 0.20–0.70 SOC fraction is **not** applied on top. A partial-SOC case is an **explicit, separate** scaling (0.625 → 532.8 MWh = 3.44 h), labelled `assumed`. |
| **Results invalidated** | **Natrium × S7b: 43.2 FAIL → 45.0 DEGRADED (27 runs).** Entirely `ad_unserved`. Combo `avg_score` **+0.18 pts**, Natrium only. NuScale and BWRX-300 **unmoved — neither has a TES**. NuScale's lead narrows **≈10.4 → ≈10.2**; **ordering unchanged.** |
| **NOT invalidated — the shed table STILL STANDS** | `_shed_deficit_mw` untouched, and **70.85 MW reproduces EXACTLY** at 115 min and 120 min, because both sit below the now-*longer* knee. §5's shed table is unchanged. S1–S6 bit-identical. |
| **Caveat 1, open** | The published 5.5 h is a **peaking** capability measured **with the reactor running**. In S7b the reactor has scrammed and the salt loop has **no heat input**. `min(155, 852.5/T)` is defensible arithmetic, but **whether the turbine can hold 155 MW on stored heat alone is a design question neither source answers.** `assumed`. |
| **Caveat 2, open** | It presumes a **charged tank at the trip**. The adequacy layer takes SOC 1.0; the **dispatch layer still initialises at `tes_soc = 0.70`** on the assumed 1100 MWh / 0.93. **Two layers, two numbers, one tank** — named as F2-c **O-15**, not reconciled, because reconciling moves every Natrium dispatch result. |
| **Effect on the pending decay-heat decision** | **It makes O-12 harder to defend, not easier.** A **67 % increase in real storage energy moved `ad_endurance` by exactly zero** (30.0 → 30.0), because that term is set by the flat, decaying 24.15 MW floor clearing the 18.4 MW held-fabric demand — not by storage. The term's docstring calls it *"the only term in the whole sweep that tests storage energy."* It does not. |
| **Fragile verdict, flagged** | Natrium's S7b is **45.0 against a `SCORE_DEGRADED` threshold of exactly 45.0** — on the line. The sourced figure is a lower bound so the true value is above it, but per **A4-d** a verdict sitting on a threshold must not be quoted without that sentence. |
| **Verification** | `shed_effective`, `metric_budgets`, `collapse_recorded`, `scenarios_not_inert`, `storage_null` — **all PASS**; `f2b_prove_s1_s6.py` **PASS**. |

### 5.5 · AMENDMENTS A-W5-h AND A-W5-i — 25 September 2026

**Status: AMENDED, AWAITING RATIFICATION.** Authority: Rev 2.7. Implementation
record: `../Track F/F2_c_prerun_fixes.md` §2.10. Done **together**, because
fixing the tank alone would have left the sourced TES correction **invisible** —
`ad_endurance` saturated on the flat decay-heat floor and could not respond to
storage energy at all.

#### A-W5-h — one tank, one source of truth (O-15 closed)

| | |
|---|---|
| **Input changed** | The Natrium **dispatch** integrator's TES constants. `TES_CAPACITY_MWH` was an independently assumed **1100.0 MWh** while the adequacy layer read the sourced **852.5 MWh** — one tank, two representations. |
| **Now** | Both layers derive from **one** sourced base. Adequacy takes deliverable **energy** (852.5 MWh); dispatch takes the **tank size that yields it**, `852.5 / ((1 − 0.20) × 0.93)` = **1145.83 MWh**. Reserve and RTE stay `assumed` but are now assumptions about the tank's **shape**, not its **size**. |
| **Magnitude — a measured NULL** | Tank +4.17 %, and **zero result arrays and zero score terms move in all eight scenarios**. **Why:** inside the 180-minute window the TES is **power**-limited at 155 MW, not energy-limited, so the integrator never touches the reserve floor or the ceiling. Expected to move every Natrium dispatch result; it does not, and the reason is measured. |
| **Results invalidated** | **None.** The 486 stored S1–S6 runs stay valid; S1–S6 bit-identical. |
| **Still assumed** | The dispatch layer's **SOC at trip, 0.70**, against an adequacy layer taking the full published window. Now visible in one named constant instead of implied by two. |

#### A-W5-i — decay heat is a heat load, not a power source (O-12 closed)

| | |
|---|---|
| **Input changed** | The adequacy layer's **sustained-horizon** credit for a `decay_heat` floor: **24.15 MW → 0.0 MW** over 24–72 h. **1,738.8 MWh of credited electrical energy removed.** |
| **Reason (a)** | **Decay heat decays.** 0.07 is the value at the *instant* of trip. Sourced: DOE Fundamentals Handbook (~7 % at shutdown, ~2 % at 1 h, 1 % at 1 day) and a decay-heat overview citing Way–Wigner 1948 (6.5 % / ~1.5 % / **0.4 % at 1 day** / 0.2 % at 1 week). Implemented as Way–Wigner **t^−0.2 pinned to the sourced 0.4 % one-day anchor**. At **840 MWt**: **3.36 MWt at 24 h**. |
| **Reason (b) — decisive** | **It cannot be converted to electricity at all.** Steam-turbine **minimum stable load ≈ 25 % of rating** (POWER Magazine). Natrium's turbine is **500 MWe** → **125 MWe minimum**. Decay heat at 24 h = **1.38 MWe** at 41 % efficiency — **~90× below minimum load**, and it never reaches minimum load even at the instant of trip (24.2 MWe = 4.8 % of 500 MWe). **Not an optimistic credit — the wrong physical claim.** Decay heat is heat to be **rejected**, not converted. |
| **Provenance, named** | Both decay-heat sources are **LWR** references; **no SFR-specific curve was found**, so the substitution is `assumed`. **The conclusion does not rest on it** — the margin is ~90×. |
| **Results invalidated** | **Natrium × S7b: 45.0 DEGRADED → 32.6 FAIL (27 runs)** — a second verdict transition, opposite to `A-W5-g`'s. `ad_unserved` 11.2 → 6.2, `ad_import` 3.8 → 0.0, `ad_endurance` 30.0 → 26.4. Combo `avg_score` **−1.24 pts**, Natrium only — **more than reversing `A-W5-g`'s +0.18** (net −1.06). NuScale's lead **widens ≈10.2 → ≈11.4**. **Ordering unchanged.** NuScale is unaffected: its floor is **module availability**, firm *and* flat. |
| **THE TRANSIENT LAYER IS UNTOUCHED** | `DECAY_HEAT_FRAC = 0.07` and the ANDES scram cap stand. **`scram_cap` still measures 17.4 MW against its 17.6 MW target.** Over the first ~60 s the turbine delivers from **stored steam and the salt path** — real energy, and why `turbine_survives_scram=True` is right for this plant. **Short horizon = stored energy; long horizon from decay heat = nothing.** One constant was making both claims at once. |
| **The test that justifies doing both at once** | **`ad_endurance` now responds to storage energy; before it could not.** Sweeping the TES: **PRE** 0.5×/1×/2× → 30.0 / 30.0 / 30.0 (`endurance_h` = `None`). **POST** 0.5×/1×/1.5×/2× → **16.8 / 26.4 / 30.0 / 30.0**. |
| **§5's shed table still stands** | `shed_effective` reproduces **70.85 MW at 115 and 120 min** on the **instantaneous** floor, because over 2 h that output is real. The guard's 24 h line now uses horizon-valid credits for **both** terms and asserts the extra shed decomposes exactly into **119.48 MW of lost TES credit + 24.15 MW of decay-heat floor**. |
| **Still open** | Decay heat is not merely worth zero, it is a **parasitic load** — the removal path's pump/blower power is **absent, not invented** (F2-c **O-17**), so the result stays optimistic by that unquantified amount. |
| **Verification** | `shed_effective`, `scram_cap`, `metric_budgets`, `collapse_recorded`, `scenarios_not_inert`, `storage_null` — **all PASS**; `f2b_prove_s1_s6.py` **PASS**. |

## 6 · The last two freeze-critical decisions, and why neither moved anything

| Decision | Basis selected | Constant | Moved? |
|---|---|---|---|
| **A1.4-b** optics | DSP, not LPO | `NETWORK_BASE_MW = 16.5` | **No** |
| **A1.5-b** checkpoint | Durable off-node, 240 s | C1 = 240 s | **No** |

Both went the same way for the same reason: **where the error is asymmetric —
headroom on one side, an unrecoverable shortfall on the other — the design
basis takes the conservative value and the optimistic one is recorded as an
upside to be earned, not assumed.** LPO is a real ~5 MW opportunity; it is an
operating-cost upside, not a capacity assumption.

## 7 · Assumptions that are frozen but not sourced

**Freezing a value does not make it true.** Four inputs are carried on our own
inference and are named here so a reviewer finds them without digging:

1. **BWRX-300 post-scram house load, 7.0 MWe** (A5.2-a). No vendor
   station-service figure exists. ~16 MWe at power is *inferable* from a
   316/300 gross-net gap that **neither source labels**. Band 5–10.
2. **The three A4.1 parameters** with no primary source.
   *Note 25 Sep (`A-W5-g`): a fourth unsourced cluster — Natrium's TES SOC
   window, tank size and RTE — has been **retired from the adequacy path** and
   replaced by two published figures. It survives in the **dispatch**
   integrator, which is F2-c O-15.*
3. **The 30 % chiller duty share** (A1.3-a) — an assumption, not a bin-hours
   calculation, and it dominates the cooling-ratio sensitivity.
   *Note added 25 Sep (`A-W5-d`): a fourth item of the same kind has been made
   explicit rather than added — the **decay-heat floor** `scram_floor_mw` is an
   instantaneous ANS-5.1 fraction credited flat across 72 h. It is not a new
   unsourced input; it is a sourced input **used outside the horizon it was
   derived for**, which is the class this amendment exists to name.*
4. **The 115-minute island duration** (A5.1-a, basis clarified 16 Sep).
   **SUPERSEDED 24 Sep by amendment A-W5-a (§5.1)** — replaced by S7a's
   `derived` 120 min and S7b's 24–72 h range. One of the four unsourced
   inputs is therefore retired; **three remain.** Note that S7b's 24 h lower
   bound is itself unsourced (F0-a §5.2), so this trades one unsourced point
   value for a *swept range* with an unsourced bound — an improvement, not a
   resolution.
   A reference stress assumption, not a sourced restoration requirement.
   Nathan selected separate utility-unavailable and healthy-utility cases;
   the latter credits an open tie only after a permitted, synchronized
   reclose. Timing integration and site requirements remain open. The old
   dispatch interval is 115 min islanded / 120 min after the reactor trip.
   See `A5_1a_island_duration.md`; no frozen load value changed.

## 8 · Evidence the freeze is safe to declare

| | |
|---|---|
| Sweeps run | **7** (A7.0, 17 Sep, is the current one) |
| A6.0 result | 567/567, **213 / 327 / 27**, zero errors |
| A7.0 result (17 Sep) | 567/567, **213 / 327 / 27** — reproduces A6.0 verdict-for-verdict |
| Scenario deltas S1–S6 vs A5.0 | **exactly +0.00** |
| Verdict transitions | **zero** |
| Falsification suite | **22/22, zero state leaks** — re-verified 23 Sep against ANDES 1.10.1 + pandapower 3.5.5 (`../logs/regression_v13_20260923.log`) |
| Load inputs moved since 3 Sep | **none** |

A7.0 re-running the full 567 and landing on the same 213 / 327 / 27 is a
reproduction, not a new result — which is what a freeze wants as its last piece
of evidence. **A7.0 still has no write-up, which A6.0-b requires; that is an
open reporting item, not an open load question.**

S1–S6 moving by exactly zero across a sweep that corrected scram physics is the
strongest available evidence that the corrections went where they were aimed —
and that they did not touch the load model.

## 9 · Amendment procedure

A frozen input changes only by: a new entry in `A_DECISION_REGISTER.md` naming
the input, the reason, and the downstream results invalidated; a re-run of the
affected sweep; and a note in the next sweep report. **Silent edits to a frozen
constant are the failure mode this whole track exists to prevent.**

## References

* `A1_LOAD_MODEL.md` Rev 1.0 — the nine constants
* `A1_4b_A1_5b_freeze_decisions.md` — the last two decisions
* `A4_c_scram_shed_worst_case.md` — the shed policy
* `A5_2_scram_physics.md` — the corrections that did not move a load input
* `A6_0_sweep_sixth.md` + `A6_0a_ranking_flip.md` — the sweep the freeze rests on
* `A_DECISION_REGISTER.md` Rev 2.0 — every decision and every withdrawn claim
