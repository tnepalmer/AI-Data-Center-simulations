# Track A — Decision Register

**Rev 2.7 · 2026-09-25 · the single authority for decision labelling**

Rev 2.7 closes **O-15** (`A-W5-h`: one tank, one source of truth — and the
reconciliation turns out to be **free**, zero dispatch arrays moved in all eight
scenarios) and **O-12** (`A-W5-i`: **decay heat is a heat load, not a sustained
power source** — sourced, and it removes Natrium's firm floor entirely over
24–72 h). **Natrium's S7b goes 45.0 → 32.6**, and `ad_endurance` **now responds
to storage energy**, which it demonstrably did not before.

Rev 2.6 adds **A-W5-g**: Natrium's TES deliverable energy moves from an
**assumed** 511.5 MWh to a **derived-from-sourced** **852.5 MWh** (155 MW ×
5.5 h, two independent published figures). It is both a **capacity correction**
(+1.67×) and a **provenance upgrade**, and it is the first amendment in this
series that makes an input *better sourced* rather than merely different. The
frozen 70.85 MW shed still reproduces exactly; **Natrium's S7b moves 43.2 FAIL →
45.0 DEGRADED**.

Rev 2.5 adds **A-W5-f**: Nathan closes **O-1** by choosing the independent
single-module branch for S7b — `post_scram_frac = 0.75`, 231 MW. Its provenance
is **`assumed`**, and it is an explicit **departure from freeze memo §6's
asymmetry rule**, recorded as one. It moves NuScale's S7b from **8.8 FAIL to
100.0 PASS**.

Rev 2.4 adds **A-W5-d** (the TES credit becomes horizon-aware) and **A-W5-e**
(the relay loop reads island frequency, not rotor speed), both landed before the
162-run re-sweep so that it runs once rather than three times. A-W5-d touches the
same §5 of the freeze that A-W5-a amended and **moves no number**; A-W5-e is a
**re-baseline**, and the results it invalidates are named in its entry rather
than discovered in the sweep. See
[F2-c pre-run fixes](../Track%20F/F2_c_prerun_fixes.md).

Rev 2.3 ratifies **A-W5-a** and adds **A-W5-b** (scenario weights) and
**A-W5-c** (S7b scoring basis), both decided by Nathan on 24 Sep. Note that b
and c change **scoring**, which the W5 freeze explicitly does *not* cover
(memo §1). They are recorded in the A-W5 series for traceability — they exist
only because A-W5-a split S7 — **not** because the freeze required an
amendment for them.

Rev 2.2 added **A-W5-a**, the first amendment to a frozen input since the W5
freeze was declared. It amends the freeze rather than working around it, by the
procedure in freeze memo §9. See
[F2-b implementation](../Track%20F/F2_b_s7_split_implementation.md).

Rev 2.1 updated A5.1-a only: Nathan selected separate utility-unavailable and
healthy-utility operating cases. The duration basis is resolved; simulation
integration and site restoration requirements remain open. See
[A5.1-a study](A5_1a_island_duration.md).

The Track A Freeze Gate is the labelling authority. This file makes the
convention explicit and lists every decision under it, so that ad-hoc labels
stop appearing.

---

## The convention

| Thing | Form | Example |
|---|---|---|
| **Task** | `A<phase>.<n>` | `A2.4`, `A4.7` |
| **Decision** | `<task>-<letter>` | `A2.4-a`, `A4.7-a` |
| **Cross-phase decision** (belongs to a phase, not one task) | `A<phase>-<letter>` | `A4-a`, `A4-b` |
| **Inherited item** | `FAIL <n>` · `REQ <n>` · numbered finding | `REQ 1` |
| **Document** | `A<phase>_<n>_<slug>.md`, or `A<phase>_<n><letter>_<slug>.md` for an amendment | `A2_4_ups_topology.md`, `A2_2c_transformer_bank.md` |

**An amendment carries the letter of the task it amends, not a new task
number.** New *work* gets a task number; new *conclusions about old work* get a
letter on that old task. Getting this wrong is what produced the A2.9/A2.10
mislabel that this register exists to prevent.

---

## Decisions on record

### Track-level

| Label | Decision | Status |
|---|---|---|
| **A-W5** | **W5 load-input freeze DECLARED.** The nine load constants, campus structure, critical-load staircase and scenario/shed policy are frozen inputs effective Mon 21 Sep 2026. Effective date precedes the declaration because no load input moved after 3 Sep. Evidence: 7 sweeps, A7.0 reproducing A6.0 verdict-for-verdict at 213/327/27, falsification suite 22/22 re-verified 23 Sep on ANDES 1.10.1. Explicitly NOT frozen: model physics, protection, scoring, Tracks C/D/E, FAIL 2 (water — Track D's), A5.1-a integration, and the four unsourced inputs in the memo §7. Amendment by memo §9 only | **Declared 24 Sep · Nathan Palmer** |
| **A-W5-a** | **AMENDMENT to the W5 freeze, §5 (scenarios and shed policy): S7 is replaced by S7a + S7b, and the island duration moves 115 → 120 min.** *Input changed:* the S7 scenario definition — one scenario at an assumed 115-minute island becomes two, S7a (prompt restart, island 120 min) and S7b (extended outage, 24–72 h, adequacy layer). *Reason:* decision F-1 (17 Sep) retired the 115 min as "a value for a plant that does not exist"; F0-a (24 Sep) measured the restart distribution from NRC Power Reactor Status Reports (323 outages / 495 unit-years) and supplied the replacement durations — S7a's 120 min is the binding power-ascension floor across the reactor set (`derived`), S7b's 24–72 h is physics-bounded with an **unsourced** 24 h lower bound. *Results invalidated:* **the 81 stored `S7: Partial SCRAM+Reconnect` runs** and every figure computed from them — the S7 column of the A6.0/A7.0 sweep, the S7 rows of `batch_v13_full_results.csv` and `batch_v13_full_rankings.csv`, the combo `avg_score` and rank of all 81 combos (S7 was 1 of 7 terms in an unweighted mean), and the 8.46-point S7 gap underlying **A6.0-a**, which was already blocked on F0. *NOT invalidated, by measurement not assertion:* **S1–S6** (bit-identical dicts, routing, cache keys and a full dispatch run across a pre/post byte-copy comparison — `f2b_prove_s1_s6.py`) and **the S7 ANDES transient results** (S7a's pre-event operating point and cache key are unchanged, so the nadir/ROCOF/voltage figures stand). *Re-run required:* 162 runs (S7a + S7b × 81 combos); the 486 S1–S6 runs are reusable on the strength of that proof. *Risk carried forward:* the scram family now holds 2 of 8 ranking slots where it held 1 of 7, which can move a ranking arithmetically rather than physically — see F2-b open item O-7 | **Amended 24 Sep · RATIFIED 24 Sep · Nathan Palmer** — the two carried-forward risks are closed by **A-W5-b** (weights) and **A-W5-c** (S7b scoring basis) |
| **A-W5-b** | **Scenario ranking weights — S1–S6 = 1.00 (baseline), S7a = 0.75, S7b = 0.75.** Total 7.50; the scram family carries **1.50 / 7.50 = 20.0 %**, against **14.3 %** pre-split and the **25 %** a naive 2-of-8 unweighted mean would have taken. *Nathan's reasoning, recorded because the numbers do not carry it:* **the two scrams test genuinely different failure modes, so neither should be halved into insignificance; but two scenarios replacing one should not double the family's influence either.** *Problem solved:* `avg_score` was a plain unweighted mean (`generate_dashboard_v13.build_rankings`), so the split alone would have raised one failure family's influence by 75 % on arithmetic rather than physics, and a reactor ranking could have flipped on that. *Implementation:* `SCENARIO_WEIGHTS` in `smr_bess_sim_v13.py` — **one copy**, imported by both ranking producers. `make_v13_report.py` computed its own `sum(sc)/len(sc)` and now imports the same function, failing loudly rather than falling back to an unweighted mean; its dataset predates the split, so its legacy `s2`/`s7` tags take the 1.0 baseline and it prints that its rankings are not comparable with the post-split dashboard. Unknown tags take the baseline and are **reported**, not silently weighted | **Closed 24 Sep · Nathan Palmer** |
| **A-W5-c** | **S7b is scored on ADEQUACY terms only** — unserved energy (40), required import/backup generation (30), endurance at the A1.5 held-fabric posture (30). It is **not** scored on the frequency/voltage/thermal terms it shares with S7a, and not on a reconnect it never performs. *Two defects fixed together:* (1) **the inversion** — S7b scored **58.0** against S7a's **57.4** on identical hardware, because it never reconnects and so never ramps back, and every differing term moved in its favour; measured after the change, **43.2 vs 57.4** (Natrium) and **8.8 vs 64.2** (NuScale). (2) **the double-count** — S7a and S7b share a transient by construction (same trip, same ANDES cache entry), so under A-W5-b's 0.75/0.75 that shared physics would have carried **1.5×** its pre-split weight while the genuinely new adequacy information carried only 0.75; scoring the shared transient **once**, under S7a, is what makes the weighting defensible. *Conventions held:* transient terms are **omitted from S7b's metrics dict, not zeroed** — a zero reads as "scored badly on frequency" when the truth is "not scored on frequency"; `score_basis` (`transient` / `adequacy`) is carried on every run so the two can never be silently compared. *New scoring terms received budgets the day they were created* (`ad_unserved` 40, `ad_import` 30, `ad_endurance` 30, `cat_adequacy` 100 in `METRIC_BUDGETS`) — a **strengthening** of `metric_budgets`, stated plainly; no existing budget changed. **OPEN AND CONSEQUENTIAL:** the score is built on the **conservative `common_cause`** branch per freeze memo §6's asymmetry rule, with the optimistic branch carried as `weighted_score_optimistic`. **That one constant moves NuScale's S7b from 8.8 to 100.0** and leaves Natrium and BWRX-300 unchanged. It is a **placeholder for F0-b**, not a finding, and Nathan has not reviewed it | **Closed 24 Sep · Nathan Palmer** · *branch choice pending F0-b* |
| **A-W5-d** | **AMENDMENT to the W5 freeze, §5: the TES credit in the adequacy layer is now HORIZON-AWARE.** **→ ITS INPUT WAS SUPERSEDED THE SAME DAY BY `A-W5-g`: every capacity figure in this entry (511.5 MWh, the 3.30 h knee, 21.3 / 10.7 / 7.1 MW, 7.3× / 14.5× / 21.8×) is the ASSUMED capacity this entry was written against. The current sourced figures are 852.5 MWh, a 5.5 h knee, 35.5 / 17.8 / 11.8 MW and 4.4× / 8.7× / 13.1×. The RULE this entry establishes is unchanged; only its input moved.** *Input changed:* how Natrium's 511.5 MWh thermal store is credited when S7b's adequacy layer asks a 24–72 h question. A new function `tes_firm_equivalent_mw(E, P_tap, T) = min(P_tap, E/T)` replaces an unexpressed horizon; the credit is flat at the **155 MW tap out to the 3.30 h tap-limited knee** and falls as **1/T** beyond it. *Reason:* **this is a distinction, not a correction to a number.** A **stored-energy** asset was carried in the same units, and with the same permanence, as **firm generation**, and nothing in the policy expressed a horizon — so the 155 MW credit that is sound over S7a's 2.0 h island reads identically at 72 h, where the honest horizon-averaged contribution is **21.3 / 10.7 / 7.1 MW at 24 / 48 / 72 h — overstated by 7.3× / 14.5× / 21.8×**. *What was found on the way, and it re-frames the defect:* the adequacy layer was **already** accounting the TES as energy (`E_store = E_bess + tes_mwh`) while the transient shed policy credited it as 155 MW of firm MW — two locally-correct accountings in two layers with **no function connecting them and no horizon on either**. Both are now connected and the identity between them is **computed on every run** (`accounting_views_agree_all_horizons`), not asserted. *Results invalidated:* **NONE — measured, not claimed.** A byte-copy pre/post comparison over all three reactors comparied **360 pre-existing adequacy fields: zero moved, zero missing**, and S7b's score is unchanged (Natrium 42.5, NuScale 8.7, BWRX-300 5.6 on both arms). `A-W5-c`'s 43.2 / 8.8 figures stand. **`_shed_deficit_mw` in `andes_v13.py` is untouched**, so S7a, the transient layer and freeze memo §5's shed table are untouched: the frozen **70.85 MW** is reproduced *exactly* at both 115 min and 120 min as the new function's value below the knee. *Guard change, stated plainly:* `shed_effective` gains a horizon condition. It is a **strengthening** — the 115-minute 70.8 MW assertion is unchanged and a second condition is added that the same arithmetic at 24 h must **not** return 70.8 MW. Its first draft **FAILED** on a `> 3.0 × 70.8` threshold against a measured 204.54 MW (2.89×): the model was right and the threshold was a picked number, so every condition was rebuilt as an identity on derived quantities. *Re-run required:* none for correctness; the 162 S7b runs will carry the new horizon fields. **OPEN AND CONSEQUENTIAL:** `scram_floor_mw` is credited **exactly the way the TES was** — Natrium's 24.15 MW is `345 × 0.07`, an ANS-5.1 decay-heat fraction evaluated **at the instant of the trip**, carried flat across 72 h (1,739 MWh of credited energy, more than the 511.5 MWh tank) and it is what gives Natrium `ad_endurance` 30/30. Same defect class, larger term, **deliberately not touched**: it is `post_scram_frac`'s sibling and belongs to F0-b / O-1. Fixing one and not the other is an inconsistency and is recorded as one (F2-c O-12). Whatever `post_scram_frac` becomes, **the decision should state whether the floor is instantaneous or horizon-averaged**, because the adequacy layer now distinguishes those and the shed policy still does not | **Amended 25 Sep · Claude (Track F) · AWAITING NATHAN'S RATIFICATION** |
| **A-W5-e** | **AMENDMENT to the W5 freeze, §5: the relay loop scans ISLAND frequency (BusFreq at bus 8), not machine rotor speed.** *Input changed:* the signal `run_with_relays` scans for UFLS and GPU-undervoltage pickup. It read `GENROU.omega` — the synchronous machine's **rotor speed**. A real UFLS relay measures a PT on the load bus. *Reason:* the two part company exactly when the machine is **capped by the scram but not tripped** — the rotor decouples and coasts on its own equations while the island falls away underneath it. F2-a §7.2 measured **1750.6 mHz** (A0 gfm) and **920.6 mHz** (A3 gfm) of divergence, on cases that cross UFLS stage 1 **and stage 2** on the island signal and where **the relay loop reported no UFLS at all**. C2-int fixed `island_freq`; this function was one layer downstream still reading the rotor — the fourth appearance of *one decision landing in one layer and not the other*. *The fallback decision, which is the substance of this entry:* `island_freq` falls back to `GENROU.omega` when no meter exists. **The relay path refuses that fallback** — it raises `RelaySignalUnavailable` rather than degrading — **and, so that the refusal is structural rather than a promise, `run_with_relays` adds the BusFreq meters itself**, before `setup()`, on the system its builder returns. A silent fallback would have produced a relay loop that *looks* wired to the island and, in the published configuration (which builds no meters), still reads the rotor: an inert path with a correct-looking name, which is the failure mode `island_freq_discriminates` exists to catch. *Results invalidated — THIS IS A RE-BASELINE:* **up to 108 of the 567 stored runs** would move if recomputed — **S4's 81 runs** (all three reactors: nadir −6 to −7 mHz, UFLS_S1 pickup **+100 ms**) and **S7's 27 Natrium runs** (nadir **−49.5 mHz** at sweep ratings, pickups +133 / +67 ms). **S1, S3, S5 and S6 are bit-identical** (no relay fires, so the signal never enters the loop); **S2 is not on the relay path at all**; **NuScale × S7 is bit-identical**; **BWRX-300 × S7 collapses identically**. *NOT invalidated, by measurement:* **no UFLS stage set changed in any measured case**, and **no score, sub-term or verdict moved** — S4 Natrium/SC/MegapackMD scores **71.6 DEGRADED** on both signals with all five frequency sub-terms identical, and S7a scores **57.4 DEGRADED** on both. **This partly refutes F2-a §7.2's own claim** that the 567 published runs are unaffected: the published *traces* move, the published *scores* do not. *Decomposed, not lumped:* four arms separate the **code change (bit-identical)**, the **added BusFreq meters (bit-identical — instrumentation perturbs nothing)** and the **signal (all of the movement)**. *Re-run required:* the 162 outstanding runs, **plus `acache/` must be archived** — it keys on `(reactor, kind, loads)` with **no code version**, and S7a/S7b share the retired S7's key, so a surviving cache makes this fix **invisible in the sweep**; demonstrated by the **47.0 mHz** the cache would have hidden. *Open, and it is Nathan's:* the 486 stored S1–S6 runs are reusable only because the sweep resumes on filename — **the basis for reuse is now the run store, not an unchanged model**, and the result is a **mixed-signal dataset** (S4 on the rotor, S7a/S7b on the island). Re-running all **648** removes that footnote for ~55 extra minutes. **A4-d is the reason this is not purely cosmetic:** `fs_settle` is a step function at ±0.05 Hz that once flipped **30 verdicts on 0.3 mHz**, and this shift is 6–50 mHz, so score-neutrality is **evidence from four combos of eighty-one, not proof** | **Amended 25 Sep · Claude (Track F) · AWAITING NATHAN'S RATIFICATION** |
| **A-W5-f** | **S7b's cause branch is DECIDED: the independent single-module branch, `post_scram_frac = 0.75` (231 MW, 3 of 4 modules at power). PROVENANCE: `assumed`.** Closes **O-1** — *by assumption, not by evidence.* *Input changed:* `S7B_SCORING_BRANCH`, `common_cause` → `independent`. *Nathan's words:* **"lets assume the NuScale modularity wins on this specific one."** *Provenance, and this matters more than the number:* **`assumed` — NOT `derived`, NOT `sourced`.** Nobody has established that three of four modules keep running through a **cause-unknown** event; that is the whole of S7b's premise, and no vendor document, NRC filing or operating record in this project supports or refutes it. Nathan chose it as a design basis. The tag travels with the number: in the constant's own comment block, in `adequacy_branch_provenance` and `design_basis_provenance` on **every scored run and every stored run record**, and in every write-up that quotes the figure. *DEPARTURE FROM FREEZE MEMO §6, recorded as a departure:* §6's rule is *"where the error is asymmetric — headroom on one side, an unrecoverable shortfall on the other — the design basis takes the conservative value and the optimistic one is recorded as an upside to be earned, not assumed."* Nathan applied that rule to **A1.4-b** (DSP optics over LPO) and **A1.5-b** (durable checkpoint, 240 s). **He is departing from it here.** Both sides, as he gave them: **for** — modularity is the thing NuScale is *for*, and a four-module plant evaluated on the assumption that all four fail together has been evaluated as a single-unit plant, which is not the machine; S7b is one scenario of eight and the horizon is already swept, so the assumption is bounded. **Against** — the error is genuinely asymmetric: if three modules do not survive, the campus is dark for 24–72 h, and this one assumption decides whether NuScale wins or loses the scenario. *Both branches reported as a BAND:* the design basis scores; the conservative end is carried beside it as `adequacy_score_band` / `adequacy_score_conservative`, so the width of the assumption is visible in the record and a reviewer who pushes on it finds the conservative number **already present rather than absent**. Costs nothing structurally — the horizon was already swept. *Field naming, deliberately changed:* the design basis is now the optimistic branch, so the old `weighted_score_optimistic` would have held the **conservative** number under an optimistic name. The band is therefore keyed by **branch name**, and `weighted_score_optimistic` is computed from the band rather than from "whichever branch is not the design basis". A misnamed field is worse than an absent one. *Results invalidated:* **NuScale's S7b score and verdict — 8.8 FAIL → 100.0 PASS (27 runs)** — and, arithmetically, **every NuScale combo's weighted average rises by +9.12 points** (`+91.2 × 0.75 / 7.50`, per `A-W5-b`). Natrium (43.2 FAIL) and BWRX-300 (0.0 FAIL, A5.3 collapse override) **do not move at all — band width 0.0** — because a common-cause trip does not repeal decay heat. S7a is untouched: it scores on the transient term set and never read the branch. **Ranking effect:** NuScale already led on `avg_score` (best 75.9 vs Natrium 74.6, a 1.3-point lead), so **the top rank does not flip — the lead widens to ≈10.4 points.** The shift is larger than the **8.46-point S7 gap** behind **A6.0-a**, so any conclusion resting on that gap must be re-read. *NOT invalidated:* S1–S6, bit-identical across all three F2-c/A-W5 amendments (`f2b_prove_s1_s6.py`, layers 1–3). *The distinction that makes this assumption narrower than "the floor is credited wrong":* **NuScale's 231 MW and Natrium's 24.15 MW differ in kind.** Three healthy modules at power are firm **and** genuinely flat across 72 h — a module at power does not decay — so F2-c §2.6's horizon objection **does not apply** to the module credit; the open question about it is whether the siblings survive **at all**, which is exactly what this assumption answers. Natrium's 24.15 MW is an ANS-5.1 fraction taken at the **instant** of the trip and carried flat, so the objection applies there **in full**. A-W5-f assumes a **binary**, not that a decaying source is constant. *PENDING, and its interaction is already on the record:* whether Natrium's decay-heat floor becomes horizon-averaged is Nathan's **separate** decision. It is **left flat**, F2-c's **O-12** inconsistency note **stands**, and if that decision lands it lowers Natrium's firm floor across 24–72 h while leaving NuScale's 231 MW untouched — so it would **widen** the gap A-W5-f opens, not close it. *Verification:* `shed_effective`, `metric_budgets`, `collapse_recorded`, `scenarios_not_inert`, `storage_null` — **all PASS** | **Decided 25 Sep · Nathan Palmer** · *provenance `assumed`; departs from freeze memo §6 by intent* |
| **A-W5-g** | **AMENDMENT to the W5 freeze, §5: Natrium's TES deliverable energy is now SOURCED — 852.5 MWh, not an assumed 511.5 MWh.** *Input changed:* the deliverable TES electrical energy the S7b adequacy layer credits. **Was** `(0.70 − 0.20) × 1100 MWh × 0.93 = 511.5 MWh` — *three* class constants (SOC window, tank size, round-trip efficiency), **every one of them `assumed` with no source**, giving 3.30 h at the 155 MW tap. **Now** `155 MW × 5.5 h = 852.5 MWh`, **`derived` from two `sourced` figures**: Natrium is 345 MWe nominal boosted to 500 MWe (a 155 MW tap), and the molten-salt store sustains that boost *"for more than five and a half hours when needed"* — [ANS / Nuclear Newswire article-490](https://www.ans.org/news/article-490/terrapowers-natrium-pairs-a-sodium-fast-reactor-with-heat-storage/), corroborated independently by [World Nuclear News](https://world-nuclear-news.org/Articles/TerraPower,-GEH-introduce-Natrium) (*"over five hours of energy storage"*). *Reason — it is TWO things at once and both should be said:* a **capacity correction** (the model understated the store by **1.67×**) **and a PROVENANCE UPGRADE** (`assumed` → `derived` from `sourced`). This is the **first amendment in the A-W5 series that makes an input better-sourced rather than merely different**, and it retires three unsourced constants from the adequacy path. *It is a LOWER BOUND:* both sources say *"more than"* / *"over"*, so 5.5 h is the floor of the published claim and **every Natrium adequacy figure downstream is a floor** — flagged in the result as `is_lower_bound`. *Not double-discounted:* the published 5.5 h at 155 MW **already is** the usable window from a charged tank, so the old 0.20–0.70 SOC fraction is **not** applied on top; a partial-SOC case is kept as an **explicit, separately reported scaling** (`tes_partial_soc_case`: 0.625 of the window = 532.8 MWh = 3.44 h), never folded into the headline. *Effect:* `tes_firm_equivalent_mw` becomes **35.5 / 17.8 / 11.8 MW at 24 / 48 / 72 h** against 21.3 / 10.7 / 7.1; the tap-limited knee moves **3.30 h → 5.5 h**; the nameplate overstatement factor falls from 7.3× / 14.5× / 21.8× to **4.4× / 8.7× / 13.1×**; Natrium's full-campus storage endurance 3.66 h → **5.17 h**. *Results invalidated:* **Natrium's S7b score and verdict — 43.2 FAIL → 45.0 DEGRADED (27 runs).** The gain is **entirely `ad_unserved`** (8.9 → 10.6 at a fixed demand); `ad_import` and `ad_endurance` **do not move at all**. Combo `avg_score` +1.8 × 0.75 / 7.50 = **+0.18 pts** on Natrium combos only. **NuScale and BWRX-300 are unmoved — neither has a TES.** *Ordering:* **unchanged.** NuScale's lead narrows from ≈10.4 to **≈10.2 points** — a 1.7 % dent in a lead that `A-W5-f` opened by 9.12 points. *NOT invalidated:* the **transient layer and S7a**. `_shed_deficit_mw` is untouched and the frozen **70.85 MW reproduces EXACTLY** at both 115 min and 120 min, because both sit below the (now longer) knee — verified by `shed_effective`. S1–S6 bit-identical. *Guard change:* `shed_effective` no longer **recomputes** the deliverable energy from the class constants — that copy would have gone on testing the superseded 511.5 MWh while the model used 852.5. It now calls `tes_deliverable_mwh()`, the single definition. Avoiding **frozen copy #7**. *TWO CAVEATS, recorded not buried:* (1) **the published 5.5 h is a PEAKING capability measured with the reactor RUNNING.** In S7b the reactor has scrammed and the salt loop has no heat input. The stored energy is what it is and the tap bounds the power, so `min(155, 852.5/T)` is defensible arithmetic — but **whether the turbine can hold 155 MW on stored heat alone, with no reactor input, is a design question NEITHER SOURCE ANSWERS.** An `assumed` step between a sourced figure and the use made of it. (2) **It presumes a charged tank at the moment of the trip.** The adequacy layer now takes the full published window (SOC 1.0); **the dispatch layer still initialises Natrium at `tes_soc = 0.70` against the assumed 1100 MWh / 0.93 RTE.** Two layers, two numbers, one tank — the project's recurring defect class, opened deliberately here rather than hidden. Reconciling the dispatch integrator would move every Natrium dispatch result and is **not** done: **F2-c O-15.** *What this does to O-12, and it is worse not better:* **a 67 % increase in real storage energy moved `ad_endurance` by exactly ZERO.** That term's own docstring calls it *"the only term in the whole sweep that tests storage energy"*, and it is in fact decided entirely by the **flat, decaying** 24.15 MW decay-heat floor exceeding the 18.4 MW held-fabric demand. **O-12 is now visibly less defensible, not more.** *Fragile verdict, flagged:* Natrium's S7b lands at **45.0 against a `SCORE_DEGRADED` threshold of exactly 45.0** — on the line. Because the sourced figure is a lower bound the true value is above it, so the verdict is *at least* DEGRADED; but given **A4-d**'s history of step-function scoring flipping 30 verdicts on 0.3 mHz, a verdict sitting exactly on a threshold should not be quoted without this sentence. *Verification:* `shed_effective`, `metric_budgets`, `collapse_recorded`, `scenarios_not_inert`, `storage_null` — **all PASS**; `f2b_prove_s1_s6.py` **PASS** | **Amended 25 Sep · Claude (Track F) · AWAITING NATHAN'S RATIFICATION** |
| **A-W5-h** | **O-15 CLOSED: one physical tank, one source of truth — and the reconciliation is FREE.** *Input changed:* the Natrium dispatch integrator's TES constants. `TES_CAPACITY_MWH` was an independent assumed **1100.0 MWh** while, after `A-W5-g`, the adequacy layer read a **sourced 852.5 MWh** — one tank, two representations, the frozen-copy class this project has paid for six times and nearly a seventh in `shed_effective`. **Now both layers read the single sourced base `TES_DELIVERABLE_MWH = 155 MW × 5.5 h`.** *The two layers legitimately need different quantities, and the code now says which is which:* **adequacy** needs *deliverable electrical energy over a horizon* and takes the base directly; **dispatch** needs an *instantaneous SOC-tracked tank* and therefore takes the size that **yields** that energy across the usable SOC band — `CAP = 852.5 / ((1 − 0.20) × 0.93) = 1145.83 MWh`. `TES_SOC_RESERVE` and `TES_RTE` remain `assumed` (no source found) but are now assumptions about the tank's **shape**, not its **size**; the size is sourced. Round-tripping the algebra returns **852.5 MWh exactly**, which `shed_effective` asserts. *Magnitude, measured — and it is a NULL RESULT with a reason:* the tank grows **1100.0 → 1145.83 MWh, +4.17 %**, and across **all eight scenarios** on Natrium/MegapackMD/SC it moves **zero result arrays and zero score terms**. Not one. **Why:** within the 180-minute dispatch window the binding TES constraint is `TES_MAX_MW = 155 MW` — **power, not energy** — so the integrator never reaches either the reserve floor or the capacity ceiling and a 4 % larger tank changes nothing. This was expected to move every Natrium dispatch result and does not; the reason is measured, not assumed. *Results invalidated:* **none.** The 486 stored S1–S6 runs remain valid and S1–S6 are bit-identical. *Still `assumed` after this:* the dispatch layer's **SOC at trip (0.70)**, named as `TES_DISPATCH_SOC_AT_TRIP_ASSUMED`, against an adequacy layer that takes the full published window. That asymmetry is now **visible in one place** instead of implied by two constants | **Amended 25 Sep · Claude (Track F) · AWAITING NATHAN'S RATIFICATION** |
| **A-W5-i** | **O-12 CLOSED: decay heat is a HEAT LOAD, not a sustained power source. Natrium's sustained firm floor goes 24.15 MW → 0.0 MW over 24–72 h.** *Input changed:* the adequacy layer's **sustained-horizon** credit for a floor whose kind is `decay_heat`. **The transient / ANDES layer and `DECAY_HEAT_FRAC = 0.07` are UNTOUCHED** — `scram_cap` still measures **17.4 MW against its 17.6 MW target**, verified. *Two independent reasons, the second decisive:* **(a) decay heat decays.** 0.07 is the value at the **instant** of trip. Sourced anchors, two references in agreement: [DOE Fundamentals Handbook (Heat Transfer)](https://engineeringlibrary.org/reference/heat-transfer-decay-heat-doe-handbook) — ~7 % at shutdown, *"about 2 % within the first hour"*, *"1 % within the first day"*; and [decay-heat overview citing Way–Wigner (1948)](https://en.wikipedia.org/wiki/Decay_heat) — 6.5 % at shutdown, ~1.5 % at 1 h, ***"after a day … 0.4 %"***, *"after a week … only 0.2 %"*. Implemented as the **Way–Wigner t^−0.2 power law pinned to the sourced 0.4 % one-day anchor**, not an invented exponential. At Natrium's **840 MWt** ([SMR database](https://smr.nucnet.org/reactor/natrium-reactor): 840 MWt / 345 MWe) that is **3.36 MWt at 24 h**, 2.93 at 48 h, 2.70 at 72 h — against 58.8 MWt at the instant of trip. **(b) AND IT CANNOT BE CONVERTED TO ELECTRICITY AT ALL.** A steam turbine has a **minimum stable load**, typically **25 % of rated full load** ([POWER Magazine, *Managing Minimum Load*](https://www.powermag.com/managing-minimum-load/): *"the typical 25 % rated full-load limits"*). Natrium's turbine is rated **500 MWe** boosted, so minimum stable load is **125 MWe**. Decay heat at 24 h is **1.38 MWe** if convertible at 41 % thermal efficiency — **a ratio of 0.011, about 90× below minimum load.** And it **never** reaches minimum load: even at the instant of trip, 7 % of 840 MWt = 58.8 MWt = 24.2 MWe = **4.8 %** of a 500 MWe turbine. **So the old credit was not merely optimistic — it was the wrong physical claim.** Decay heat is heat the plant must **reject**, through the decay-heat removal path; it is not a source of net electrical output. *Provenance, named:* both decay-heat sources are **LWR references**. **No SFR-specific curve was found**, and sodium fast reactors differ in decay-heat fraction and time constant, so applying an LWR curve to an SFR is an **`assumed` substitution**. **The conclusion does not rest on it:** the margin to minimum load is ~90×, not a few percent. Sanity, against anchors not used for the fit: 168 h → 0.0027 vs a sourced 0.002 (**35 % high, i.e. generous to the plant**); 1 h → 0.0076 vs a sourced 0.015–0.02 (**2× low**, stated plainly, and outside every adequacy horizon). *Results invalidated:* **Natrium × S7b, 45.0 DEGRADED → 32.6 FAIL (27 runs)** — a second verdict transition, in the opposite direction to `A-W5-g`'s. `ad_unserved` 11.2 → **6.2**, `ad_import` 3.8 → **0.0**, `ad_endurance` 30.0 → **26.4**. **1,738.8 MWh of credited electrical energy removed.** Combo `avg_score` **−1.24 pts** on Natrium combos (`−12.4 × 0.75 / 7.50`); NuScale and BWRX-300 **unmoved** — NuScale's floor is **module availability**, which is firm *and* flat and to which none of this applies, and BWRX-300's floor was already 0.0. **This more than reverses `A-W5-g`'s +0.18**: the net of the two is **−1.06 pts** on Natrium. *Ordering:* unchanged; NuScale's lead **widens ≈10.2 → ≈11.4 pts**. *THE TEST THAT MATTERS, and it is why O-12 and O-15 had to be done together:* **`ad_endurance` now responds to storage energy, and before this it did not.** Measured by sweeping the TES figure: **PRE — 0.5× / 1× / 2× all give `ad_endurance` 30.0** with `endurance_h` = `None`, because the flat 24.15 MW floor exceeded the 18.4 MW held-fabric demand and the term saturated regardless of storage. **POST — 0.5× / 1× / 1.5× / 2× give 16.8 / 26.4 / 30.0 / 30.0**, endurance 40.3 / 63.5 / 86.6 / 109.8 h. The term's own docstring calls it *"the only term in the whole sweep that tests storage energy."* **It now does.** *Guard strengthened:* `shed_effective`'s 24 h line used the horizon-averaged TES credit **with the instantaneous floor** — half-fixed. It now uses horizon-valid credits for both, and asserts that the extra shed **decomposes exactly** into **119.48 MW of lost TES credit + 24.15 MW of decay-heat floor = 143.63 MW**. The 115/120-minute case still uses the **instantaneous** floor and still reproduces **70.85 MW**, because over 2 h that output is real — it comes from **stored steam and the salt path**, not from decay heat. *The two layers are not in conflict:* short-horizon output is **stored energy**, long-horizon output from decay heat is **nothing**. One constant had been making both claims at once. *STILL OPEN:* decay heat is not merely worth zero, it is a **parasitic load** — the removal path costs pump and blower power the adequacy layer does not model. No sourced figure was found for Natrium, so it is reported **ABSENT rather than invented**, and the adequacy result remains optimistic by that unquantified amount (**F2-c O-17**). *Verification:* `shed_effective`, `scram_cap`, `metric_budgets`, `collapse_recorded`, `scenarios_not_inert`, `storage_null` — **all PASS**; `f2b_prove_s1_s6.py` **PASS** | **Amended 25 Sep · Claude (Track F) · AWAITING NATHAN'S RATIFICATION** |

### Phase A1 — load decomposition

| Label | Decision | Status |
|---|---|---|
| **A1.4-b** | **Network optics — DSP basis.** `NETWORK_BASE_MW = 16.5` stands; LPO/LRO recorded as a 4.87 MW upside, not a capacity assumption | **Closed 10 Sep** |
| **A1.5-b** | **Emergency checkpoint — durable off-node, C1 = 240 s.** Tiered checkpointing adopted operationally but does not shorten the emergency path | **Closed 10 Sep** |

### Phase A2 — MV/LV distribution

| Label | Decision | Status |
|---|---|---|
| A2.1-a | Distribution voltage — **34.5 kV**, decided on fault duty (13.8 kV gives 86 kA against a 63 kA ceiling) | Closed 8 Sep |
| A2.2-a | Unit substation rating and count — **3000 kVA, 11+1 per hall, 96 campus-wide**, 2 pods per transformer | Closed 8 Sep |
| A2.2-b | Indoor versus outdoor — **outdoor pads** | Closed 8 Sep |
| **A2.2-c** | **The bank is not overloaded** — the 108.6 % was a tier-allocation artifact; real per-hall loading is 95.3 % at S6 peak | **Closed 10 Sep** |
| **A2.2-d** | **Hot standby** — all 12 units share; removes the sustained N-1 case at 104.8 % | **Closed 10 Sep** |
| A2.3-a | Bus 7 is an artefact — resolved by proportional split | Closed 9 Sep |
| A2.3-b | `L_BOP` at 64 pu — kept, because it converges | Closed 9 Sep · *superseded in the dispatch layer by A2.8-a* |
| A2.3-c | Impedances applied to `andes_v12.build_9bus` | Closed 9 Sep |
| **A2.3-d** | **Bus-4 AIC** — **ADOPTED 15 Oct (Nathan): 2 × 200 MVA at 15 %Z, normally-open split, 32.8 kA worst case (infinite utility bus) in 40 kA gear.** Requires an interlocked main-tie-main (tied = 66–78 kA); no N-1 transformer capacity; OLTC. Record `A2_3d_worst_case.md` | **Closed 15 Oct** — re-posed 7 Oct (the 4 % margin came from an underived impedance); worst case computed 13 Oct |
| A2.4-a | LV distribution plane — **480 VAC**, `RECTIFIER_EFF` stays 1.000 | Closed 9 Sep |
| A2.4-b | UPS topology — **none**; ride-through only | Closed 9 Sep |
| A2.4-c | Power-shelf redundancy — **5+3 (N+3)** | Closed 9 Sep |
| A2.5-a | Busway configuration — **two 2000 A runs per unit substation** | Closed 9 Sep |
| **A2.5-b** | **`L_ESS` placeholder** — r = 0.001 / x = 0.004 never derived; derive or accept | **CLOSED 7 Oct** — derived L_SMR/L_MV/L_ESS move no verdict in 24 ANDES runs; values kept for reproducibility (`OPEN_audit_20261007.md` §7) |
| **A2.5-c** | **Busway resistance** — 8 µΩ/m unsourced; every A2.5 loss figure scales linearly with it | **CLOSED 7 Oct** — sourced 17.9 (20 °C) / 22.5 (85 °C) µΩ/m at 2000 A; loss 0.84–1.06 MW; A2.5-a decision holds (`OPEN_audit_20261007.md` §6) |
| A2.6-a | The v13 protection conclusion — withdrawn and re-derived | Closed 9 Sep |
| A2.6-b | Undervoltage element settings — three-element definite-time device 27 | Closed 9 Sep |
| **A2.6-c** | **Device 49 thermal replica** — two images, τ_w 5 min / τ_o 150 min, trip at **1.30 pu (E 1.69)**, alarm at E 1.00. Replaces the instantaneous % pickup | **Closed 10 Sep** |
| **A2.6-d** | **A device-49 ALARM is not a breaker trip and must not carry `CB_PENALTY`.** `_log` set `cb_tripped` for every event, so the alarm A2.6-c introduced to REPLACE a spurious instantaneous trip carried the same −30 in the scorer. *Why it hid:* grid-parallel operation never produces an alarm-only run — 0 of 648 in the sweep of record — so the alarm always rode along on a UFLS penalty that was owed anyway; Track F's islanded arm produced the first, **108 of 567, 54 of which lost a verdict.** *Fix:* a `hard` flag on every event, `hard_cb_trip()` deriving it from `cb_events` so stored records re-score, and the scorer reading that instead of the raw flag. *Guard:* `alarm_not_trip`, suite 22 → **23**, falsified against the pre-fix code. **No published figure moves.** Alternatives rejected: silence the alarm (it is REAL — islanded T6 holds above nameplate long enough to integrate past E = 1.00 where grid-parallel does not), and lower the penalty for alarms (an alarm's consequence is already priced by the `tc_*` thermal terms). *Risk:* the pre-`hard` fallback keys on stage-name prefixes, pinned by the guard. *Revisit if:* an element appears that is neither an alarm nor a breaker operation | **Closed 27 Sep** |
| A2.8-a | Dispatch-layer network correction — cable-only feeders, transformers re-rated | Closed 9 Sep |
| A2.8-b | Frozen copy #5 — S4 phase-0 `bop[i]` uses the constant | Closed 9 Sep |
| **A2.8-c** | **Campus MV unified at 34.5 kV** across both layers via one `MV_KV` constant. Verified bit-identical — the layer is per-unit and the round trip cancelled | **Closed 10 Sep** |
| **A2.9-a** | **Secondary frequency restoration** — integral bias on the SMR speed reference, `TGOV1` → `TGOV1N` | **Closed 10 Sep** |
| **A2.10-a** | **Facility load model — 100 % constant power**, both axes, valid above 0.70 pu. ANDES's `p2z = 1` default had made every load constant impedance while the dispatch layer was constant power | **Closed 10 Sep** |

### Phase A4 — scenarios and dynamics

| Label | Decision | Status |
|---|---|---|
| A4-a | Grid-parallel with islanding is the normal state | Closed |
| A4-b | S7 islands the full 250 MW campus | Closed 7 Sep |
| **A4-c** | **Shed application** — every shed routes through both the shunt and PQ paths by ZIP mix. Bit-identical under the shipped config. *Rev A's constant-power premise was wrong and is withdrawn* | **Closed 10 Sep** |
| **A4-c-2** | **Shed magnitude — 110 MW fixed.** *Superseded by A4-c-3: it was sized against a double-counted Natrium TES and a BWRX-300 credited 21 MW it cannot produce* | **Superseded 10 Sep** |
| **A4-c-3** | **Shed = sustained post-scram deficit**, firm generation only, storage deliberately not credited. NuScale 19.0 MW, Natrium 70.8 MW, BWRX-300 clamped | **Closed 10 Sep** |
| A4.6 | Do not score `andes_of_trips` — the element is scanned, not actuated | Closed 9 Sep |
| A4.7-a | REECA1 active-current lower limit — `Ipmin = −Imax` | Closed 9 Sep |
| **A4-d** | **`fs_settle` is a step function at ±0.05 Hz** — flipped 30 verdicts on a 0.3 mHz difference. Make it continuous | **OPEN · scoring only** |
| **A4-e** | **The two layers' UFLS models disagree** — the dispatch layer re-arms and re-fires within a run while its own frequency sits above the pickup. Pre-existing | **CLOSED 7 Oct** (`A4e_ufls_reconciliation.md`) |

### Phase A5 — sweep and failure analysis

| Label | Decision | Status |
|---|---|---|
| **A5.1** | **BWRX-300 fails S7 for a real reason** — generation granularity, not nameplate, decides islanded N-1. *Rev A called S7 "not a controlled comparison"; withdrawn — S7 gives each plant its own true N-1* | **Closed 10 Sep** |
| **A5.2** | **Scram physics** — turbine trips with the reactor; decay heat goes to the Isolation Condenser System, not the generator; the plant becomes house load. Per-reactor `turbine_survives_scram` in both layers | **Closed 10 Sep** |
| **A5.2-a** | **BWRX-300 house load = 7 MWe**, band 5–10. Derived and bounded from a 316/300 gross-net gap that **neither source labels** — the pairing is our inference | **Closed 10 Sep · weak source** |
| **A5.3** | **Island collapse is a first-class outcome** — flagged, reasoned, and forced to FAIL at score 0. It previously shared `andes_validated=False` with a skipped run and was read by nothing in scoring | **Closed 10 Sep** |
| **A5.1-a** | **Evaluate both utility states separately** — S7-U unavailable, S7-H healthy. 115 min is a reference stress assumption, not a sourced restoration requirement. Old dispatch is 115 min islanded but 120 min after trip; transient event order differs. Shutdown/hold energy sensitivity recorded in `A5_1a_island_duration.md` | **Basis resolved 16 Sep · integration/site requirements OPEN** |
| **A5.1-b** | **S8 controlled generation-loss scenario** — optional decomposition, not a correction | **OPEN · optional** |
| **A5.1-c** | **If BWRX-300 stays a candidate**, which mitigation becomes a requirement. A5.2 points at grid-forming storage rather than storage energy | **CLOSED 7 Oct** — C2.4 + D-1 + D-2 + G5 (`OPEN_closeout_20261007.md`) |

### Inherited items

| Item | Owner | Status |
|---|---|---|
| FAIL 1 · Electrical-room heat | A2.2 | Closed — A2.2-b |
| FAIL 2 · Water demand | **Site / Track D** | **OPEN — the only non-Track-A item** |
| REQ 1 · Secondary frequency restoration | A2 | **Closed 10 Sep — A2.9-a** |
| REQ 2 · `UV_TRIP_V_PU` vs ERCOT | A2.3 → A2.6 | Closed — A2.6-b |
| Finding 1 · Line impedances 18× understated | A2.2 → A2.3 | Closed |
| Finding 2 · `RECTIFIER_EFF` plane | A2.4 | Closed — A2.4-a |
| Finding 3 · Power-shelf redundancy | A2.4 | Closed — A2.4-c |
| Finding 4 · 25 MW hall as the block | A2.2 | Closed — A2.2-a |

---

## Retired ad-hoc labels

These appeared in conversation and in two documents before this register existed.
They are **not** valid and must not be used again.

| Retired | Correct label |
|---|---|
| D1 | A2.9-a |
| D2 | A2.2-c (and A2.2-d) |
| D3 | A1.4-b |
| D4 | A1.5-b |
| D5 | A2.6-c |
| D6 | A2.3-d |
| D7 | A4-c |
| D8 | A2.8-c |
| D9 | A2.5-b |
| D10 | A2.5-c |
| A2.9 *(transformer bank)* | A2.2-c / A2.2-d — it was an amendment, not a task |
| A2.10 *(secondary restoration)* | A2.9 — it *was* a new task, just misnumbered |

---

## Open, in priority order

> **Superseded 7 Oct 2026.** The current open list is `Track A/OPEN_audit_20261007.md` §8 and the project map (Rev 61). The list below is left as written.

**Every freeze-critical decision is closed, and no load input moved.** The W5
gate can be declared on the constants now in the model.

1. **The sixth 567-run sweep** — A5.2 made the fifth stale. Nothing else blocks it.
2. **A5.1-a** — two-case basis selected 16 Sep. Implement shared event timing
   and explicit grid/reclose states before claiming an earliest reclose or a
   revised reactor ranking. 115 min remains a sensitivity assumption. The
   production blocked flag is assigned without a reclose test, and dispatch
   closes on schedule independently; see `A5_1a_island_duration.md` §6.
3. **A5.1-c** — grid-forming storage as a *requirement* for a single-unit
   reactor. This is the finding with the most reach: it moves Track C1's REGF1
   prototype from optional to a precondition.
4. ~~**A2.3-d**~~ **CLOSED 15 Oct** — 2 × 200 MVA at 15 %Z, normally-open split, 32.8 kA
   worst case (`A2_3d_worst_case.md`).
5. **A4-d**, **A4-e** — scoring and model hygiene. Real, but they move no
   design decision. **A4-d is promoted in practical importance by `A-W5-e`:**
   `fs_settle`'s ±0.05 Hz step is what makes a 6–50 mHz relay-signal
   re-baseline capable of flipping a verdict in a combo nobody measured.
5a-0. ~~**F2-c O-15**~~ **CLOSED 25 Sep — `A-W5-h`.** One sourced base, both
   layers. The reconciliation moved **zero** dispatch arrays: inside the
   180-minute window the TES is **power**-limited at 155 MW, not energy-limited,
   so a 4.17 % larger tank changes nothing. ~~**O-12**~~ **CLOSED — `A-W5-i`:**
   decay heat is a heat load, not a sustained power source. **What remains is
   F2-c O-17** — the decay-heat *removal* path's own auxiliary load, absent
   rather than invented.
5a. **O-1 is CLOSED BY ASSUMPTION** (`A-W5-f`), not by evidence. What remains
   open is the assumption itself: if the independent-module premise is ever
   tested and fails, NuScale's S7b returns to 8.8 and its ranking lead loses
   9.12 points. The conservative end is carried in every run record so that
   test costs nothing to run.
5b. **F2-c O-9 … O-14** — the relay column and the frequency column now come
   from different meters (O-9); `andes_base_v13.run_tds` is broken on ANDES
   1.10.1 and falls back to droop (O-10); `shed_effective` pins the storage
   ratings the sweep sweeps, and Natrium × S7 crosses UFLS **stage 2** at
   sweep ratings, pre-fix and post-fix alike, against a frozen criterion that
   says stage 1 only (O-11); the decay-heat floor is still credited flat
   across 72 h (O-12, `post_scram_frac`'s sibling).
6. **A2.5-b**, **A2.5-c** — model fidelity, defensible either way.
7. **A5.2-a** — BWRX-300 house load rests on an unstated gross/net pairing.
   Belongs with A4.1's three no-primary-source parameters.
8. **FAIL 2** — water. Track D's, not ours.

---

## Withdrawn claims

Recorded rather than quietly dropped, because a register that only lists
conclusions that survived is a register nobody can audit.

| Claim | Where | Why withdrawn |
|---|---|---|
| 115 min is a justified restoration requirement; an earlier reconnect alone resolves the BWRX failure | A5.1 R4 / subsequent summaries | No site restoration basis found; grid-unavailable and healthy-grid cases must be separated. A late reclose cannot repair an initial island collapse. A5.1-a, 16 Sep |
| A2.2's impedances are cable-only | A2.6 | They are 99.2–100 % transformer — every one was double-counted. A2.8 |
| The `UV_TRIP_T_S` element "has no delay" | A2.6 | It had 20 ms. The defect was that 20 ms is ITIC's **0 V dropout** row, not the 0.70 pu sag row |
| 45 S4 failures are a lumped-`L_BOP` artifact | A4.8 | A double-counted transformer plus frozen copy #5. Neither proposed fix would have worked |
| "More fast MW is actively worse" | A4.8 | An artifact of the same double count |
| The GPU bank runs 8.6 % over nameplate | A4.9 | A tier-allocation artifact. Real per-hall loading is 95.3 %. A2.2-c |
| Loads are constant power against a constant-impedance shunt | A4-c Rev A | The model was constant impedance on **both** sides. Premise inferred from the device type instead of the config |
| The shed and UFLS are substitutes, so don't raise the shed | A4-c Rev A | Compared 110 MW against the wrong baseline **and** assumed only stage 1 fires. Both stages fire |
| S7 is "not a controlled comparison" | A5.1 Rev A | S7 gives each plant its own true N-1. The asymmetry is the comparison |
| A fixed 110 MW shed | A4-c-2 | Sized against a double-counted TES and a 21 MW credit that does not exist |
| Natrium's decay-heat floor supplies 24.15 MW of firm generation across 24–72 h | A5.2 Fix 1 / A4-c-3 / F2-b §4 | **Withdrawn, `A-W5-i`.** Decay heat falls to **0.4 % of thermal (3.36 MWt) by 24 h**, and at 41 % efficiency that is **1.4 MWe against a 125 MWe turbine minimum stable load** — ~90× below it, and it never reaches minimum load even at the instant of trip. Decay heat is heat to be **rejected**, not converted. **Sustained credit 0.0 MW; 1,738.8 MWh of credited energy removed.** The *instantaneous* 7 % figure and the transient layer stand |
| Natrium's TES holds 511.5 MWh deliverable (3.30 h at the tap) | A5.2 / F2-b §4 / F2-c §2.4 | **Withdrawn, `A-W5-g`.** It was `(0.70 − 0.20) × 1100 × 0.93` on **three assumed constants with no source**. Two independent published figures give **155 MW × 5.5 h = 852.5 MWh**, a lower bound — the model understated the store by **1.67×** |
| The relay-signal defect "is an exposure F2 creates, **not a defect in the 567 published runs**" | F2-a §7.2 | **Partly withdrawn, `A-W5-e`.** True of UFLS *outcomes* and of the exposing grid-forming cases, which have no published number. False of the runs themselves: **S4 (81 runs) and Natrium × S7 (27 runs) move by 6–50 mHz** with UFLS pickups ~100 ms later if recomputed. No score moved in the four combos measured |
