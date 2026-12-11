# Open-items audit, 7 Oct 2026: everything the Open questions tab never listed

**Why this exists.** The close-out earlier on 7 Oct (`OPEN_closeout_20261007.md`) took the map's Open questions tab from 14 rows to 2. Auditing the track records afterwards found that the tab had only ever indexed *some* of the open items. **About 30 more** sat in track records and never reached the map:
- Track A's decision register;
- the open-item lists in F2-a, F2-b and F2-c;
- `00_INDEX_V13.md` §10;
- **five Track D decisions that were Nathan's**, written out on 1 Oct and never decided.

So "14 → 2" undercounted what was open. This record lists every one of those items with its disposition, and is the basis for the corrected count on map Rev 61.

**How each item was disposed of:**
- **closed by later work:** cited;
- **closed today:** the work done is described below;
- **decided:** Nathan's answer, 7 Oct;
- **open:** owner named;
- **caveat:** a limitation that is stated, bounded and carried, not a question.

## 1 · Nathan's decisions, 7 Oct

| Item | Decision | Consequence |
|---|---|---|
| **D-5 rewrite + battery ramp addendum** (D0-d) | **Adopted.** | No-export still needs firm import service of about 250 MW: in PJM NITS / FCD / NFCD under EL25-49, in ERCOT a WLPUN withdrawal limit. On a reactor trip with the tie closed, the battery carries the load and ramps grid import up at **≤ 25–50 MW/min**, which needs 10–21 MWh. That energy is already inside every storage fleet the project sizes. |
| **D-2 amendment** (D0-c): 20 ms shed by solid-state breakers on the row feeds, not at the rack | **Not adopted as written.** | D-2 stands as originally worded. **This matters for Q9 (§3).** |
| **A2.3-d**: 2 × 200 MVA main transformers at ≥ 12 %Z, normally-open MV split | **Not adopted as written.** | A2.3-d stays open, now with the corrected analysis in §4. |
| **Cost basis** (D-q5) | **Model each reactor on its published life cycle.** | Done (§5). Every vendor design life is **60 years**, so the reactor CRF does not move. Vendor capacity factors now set the nameplate LCOE. Natrium's "up to 80 years" is carried as a sensitivity. |
| **S6 transition frequency** (D-q6) | **Hourly.** | The T6 loss-of-life term becomes a cost line: insulation life 20.5 → 17.3 years, **+$0.06–0.17 M/yr, about +$0.03–0.09/MWh** (an upper bound). |
| **Commercial claim** (D-q2) | **Deferred to Phase 11.** | Stays open, owned by the commercialisation assessment. |

## 2 · Closed by later work (no action, citation only)

| Item (where it was carried) | Closed by |
|---|---|
| F2-b O-2: the 24 h lower bound on S7b is unsourced | F0-a and F0-d sourced the restart distribution and the xenon window. The horizon is swept 24–72 h, not chosen. |
| F2-b O-4: mode-3 outages in no layer | F-m3 (7 Oct) |
| F2-b O-7b: +9.12 points on every NuScale combo | F4/F5 replaced the point margin with a break-even and met it (27 Sep) |
| F2-c O-13: FIX 3's score-neutrality measured on 4 combos | The 26 Sep sweep of record ran all 81 combos on post-F2-c code |
| F2-c O-14: leak detector not run | F2-b O-8 closed 27 Sep (23/23, 0 LEAK, one process) |
| **F2-c O-16**: Natrium S7b at exactly 45.0, on the DEGRADED line | A-W5-i moved it to **32.6**, clearly FAIL in B. F-11 gives 93.8 in A. Nothing sits on a threshold. |
| F2-a §10 items 1–8 (relay signal, reconnect artefact, relays not actuated, one inverter rating, one partial-load point, S4 with a former, former credit in shed, Natrium with a former) | F2-c FIX 3 (BusFreq relays), A4-e (relays charged), G2/G5 (ladders at 6–11 halls, all three reactors, S4 with a former), F-12 (no former credit) |
| Track C: `Qdrp` base, stage-1-during-checkpoint case | C2-a Rev C (`gfm_qdrp_sys`); C3 relay case |
| Track A register open list: the sixth sweep, A5.1-a, A5.1-c, A4-e | Done / F0 / C2.4 + D-1 + D-2 + G5 / A4-e reconciliation |
| A2.2 #5: power-shelf redundancy topology | A2.4 (5 + 3 shelves) |
| F4-a, F5-a "proposed, for Nathan" | Settled 27 Sep (A-W5-f upgraded `assumed` → `derived`) |
| D-q1: reactor headroom | G-8 (load-follow) and G4 (fill the reactor); the size itself is G-q4 |
| `00_INDEX` §10 #1–4 and #8 (regression re-run, F-11, the 567-run artefacts, `p`, A4-f) | Closed there; A4-f by D-4 |
| G4's "policy choice for Nathan" (10 halls above rating) | Part of G-q4 |

## 3 · Q9 depends on the D-2 amendment

Q9 was closed this morning as "yes, on paper". **That answer *is* the row-feed solid-state path.** With D-2 as originally worded (an electronic shed at the rack), D0-c found **no** documented path that closes 20 ms:
- software GPU power capping works on a 1 s window;
- "power-shelf disable" has no documented fast input;
- rack power-brake timing is unknown and would need a vendor answer.

So D-2 is adopted (1 Oct), but the hardware that meets it is not yet chosen. **Recorded as open, D-2-b: "which device delivers the 20 ms shed?"** The candidates:
- adopt the row-feed SSCB (D0-c's path);
- obtain rack power-brake latency from the vendor;
- buy latency back with inverter. That costs about 140 MW per extra 20 ms (C2.4), roughly $1.2–2.7 M per millisecond.

A2.6-c and the morning close-out were corrected in place to say this.

## 4 · A2.3-d: the 4 % margin was an artefact of an underived impedance

`Track A/a23d_bus4_aic.py` → `a23d_bus4_aic.json`. It reproduces A2.3 exactly: 38.4 kA tied, 30.5 kA islanded.

**What was wrong.** A2.1's screen and A2.3's Zbus both carry the 138/34.5 kV main transformer as `L_MV`, x = 0.008 pu on 500 MVA. That value was never derived; A2.3's own code says "main transformer — unchanged". A real 400 MVA of main transformation at 8–12 %Z is **0.10–0.15 pu, 12–19× larger**. This is the same defect class as A2.3's own L_GPU ×21. The GSU (`L_SMR`, 0.020) is also below A2.1's own 8 %Z on machine MVA (0.104–0.120).

| Utility SC (MVA) | Record model | 1 × 400 MVA, 8 %Z | 1 × 400 MVA, 12 %Z | 2 × 200 MVA, 12 %Z, **split** |
|---|---|---|---|---|
| 500 (the A2.1/A2.3 assumption) | **38.4** | 27.6 | 25.1 | **17.2** |
| 1,500 | 53.5 | 35.4 | 31.0 | 20.3 |
| 2,000 | 60.8 | 38.6 | 33.3 | 21.3 |
| 5,000 | 101.1 | 51.6 | 41.9 | 24.8 |
| 10,000 | 157.3 | 62.4 | 48.2 | 27.0 |

All values are kA symmetrical at bus 4. The inverter fleet is 1.2 × 300 MW.

**Two findings:**
1. **The real exposure is the utility short-circuit level, not the 4 % margin.** 500 MVA is weak for a 138 kV bus; 2–10 GVA is common. On the record model the campus would be over the 40 kA ceiling at any realistic utility strength.
2. **Main-transformer impedance is the design lever, and it works.** With a derived main transformer the tied bus stays inside 40 kA up to about 2 GVA at 8 %Z, and up to about 4 GVA at 12 %Z. The split arrangement stays under **31.5 kA up to 10 GVA**.

**Nathan did not adopt the 2 × 200 MVA / 12 %Z / split spec as written, so A2.3-d stays open.** The question is now better posed: *what main-transformer impedance and bus arrangement, against what utility short-circuit level?* It needs the utility's short-circuit figure at the PCC, which is an interconnection-study input.

## 5 · Cost basis on the reactors' own life cycles (Nathan, 7 Oct)

**Vendor data** (`sourced`):

| | NuScale VOYGR (US460 NPM) | GE Vernova BWRX-300 | TerraPower Natrium |
|---|---|---|---|
| Design life | **60 yr** | **60 yr** | **60 yr** (survey); TerraPower: "up to 80 years" |
| Fuel cycle | 18–21 months | 12–24 months | 18–24 months |
| Refuelling outage | 10 days per module | not published | not published |
| Capacity factor | > 95 % | not published | > 90 % |
| Unit output | 77 MWe gross, 250 MWt per module | ~316 MWe gross, 870 MWt | 345 MWe, 840 MWt |

**In `trackd_model.py`** (pre-change copy `Track D/pre_reactor_basis_trackd_model.py`):
- `REACTORS` carries `life_yr`, `life_alt_yr`, `cycle_months`, `refuel_outage_d`, `cf_vendor` and a source string;
- `reactor_life()` replaces the single policy life, selectable as vendor / policy / alt;
- the nameplate LCOE uses the vendor capacity factor where one is published, 0.93 otherwise.

**What moved:**
- **Delivered LCOE and all-in cost: nothing**, because every vendor life equals the 60-year policy basis.
- Nameplate LCOE: NuScale 188.0 → **184.4**, Natrium 194.6 → **200.0** $/MWh (mid); BWRX-300 unchanged.
- Natrium at 80 years: all-in −$1.6/MWh.

**The refuelling hours already carried are consistent with the vendor cycles:**
- NuScale's 641 h/yr of staggered refuelling is 4 × 10 d per 18 months; it is 548 h at 21 months.
- The single units' 360 h/yr is 15 d/yr, inside 12–24-month cycles with 15–30-day outages. The outage duration is still `assumed`, because neither vendor publishes one.

**The S6 hourly term (§1):** `t6_loss_of_life`, the change in capital recovery on the hall-transformer bank (96 units × $76–218 k installed). At mid inputs: **+$0.11 M/yr, +$0.06/MWh**.

**G4/G5 economics re-run on the new model:** every all-in figure moves by **+$0.03–0.08/MWh**. No ranking or recommendation moves.

## 6 · Closed today with work

| Item | Result |
|---|---|
| **F2-c O-10**: `andes_base_v13.run_tds` broken on ANDES 1.10.1 (`get_timeseries`), so the standalone ANDES pass fell back to droop silently | **Fixed** (backup `Track A/pre_O10_andes_base_v13.py`). It now reads `dae.ts.get_data`. A standalone `run_scenario` (Natrium S2) validates 120/120 steps. **The production pipeline was never affected:** it replaces `andes_frequency_pass` before import. Suite re-run 27/27, every line identical (`logs_regression_20261007b_O10.log`). |
| **F2-c O-11**: `shed_effective` pins storage ratings the sweep sweeps; Natrium × S7 crosses UFLS stage 2 at sweep ratings | **Answered by measurement.** The frozen A4-c-3 criterion (stage 1 only) holds at the module defaults and **fails in 9 of 27** grid-following Natrium S7a runs. Since D-4 / A4-e each such run is charged and FAILs, so the violation is priced, not hidden. With the G2-minimum grid-forming inverter plus both fast layers (G5), Natrium S7a passes at 6–9 halls. The guard is kept as a module-default check and is recorded as not testing the sweep. |
| **F2-c O-17 / §10 #7**: Natrium decay-heat-removal and salt trace-heating load, "unsourceable" | **Bounded, `derived`.** The cold tank holds about 154 MWh of sensible heat above the salt's freezing point (≈ 7,400 t of salt × 1.5 kJ/kg·K × 50 K). Tank loss is 0.2–0.4 MWt (≈ 2,800 m² at U 0.3–0.5 W/m²K, ΔT ≈ 270 K). So the tanks take **weeks**, not hours, to approach freezing, and a 24–72 h outage needs no tank heaters. What remains is pipe heat-trace on stagnant salt and sodium lines: 20–50 W/m × 2–5 km = **0.04–0.25 MW**. A **0.1–1 MW** band is carried against S7b deficits of hundreds of MW, **under 0.5 %**. The decay-heat removal path's own auxiliary load stays `assumed`, because Natrium's published material describes passive features without a figure. |
| F2-c O-18: an LWR decay-heat curve on an SFR | **Accepted caveat.** The conclusion has a ~90× margin to turbine minimum load. |
| **§10 #9: the xenon "~2500 pcm"** | **Corrected** in `F_scope_and_S7_split.md`, `F_TRACK_KICKOFF.md` and the map: ~3000 pcm equilibrium, ~4000 pcm post-trip peak (GE 1.7, `sourced`, F0-d). No result used the number. |
| **A2.5-c**: busway resistance 8 µΩ/m unsourced | **Sourced: Delta BL-series copper busway, 2000 A: 17.9 µΩ/m at 20 °C, 22.5 at 85 °C.** That is **2.2–2.8× the assumption**, outside A2.5-a's 6–12 revisit band. Busway loss 0.376 → **0.84–1.06 MW** (+0.47–0.68 MW), about $0.45–0.56 M/yr, PUE +0.002–0.003. **A2.5-a's decision holds**: ampacity sets the busway size, not loss. Voltage drop stays under 0.5 %. The model constant is not changed (W5 freeze; distribution losses are carried in the network impedances). This is a single-vendor figure. |
| **A2.5-b + upstream impedances**: `L_ESS` placeholder; the same check covers `L_SMR` and `L_MV` (§4) | **Closed (§7):** 24 runs, 0 verdict changes, ≤ 0.6 points, ≤ 20 mHz. |
| **A8**: IEEE 519 Tables 3–4 entered from recall | **Verified** against published reproductions (§ A8 record). Every value matches. |
| **F-int**: PJM co-location terms in FERC paper hearing; re-verify before quoting F-11's PJM-interim figure | **Re-verified.** FERC's **18 Jun 2026** order accepted PJM's three-service structure (NITS with an interim service, Firm Contract Demand, Non-Firm Contract Demand) and the 50 MW threshold. It required changes, including non-firm availability every day. **Rates come from compliance filings**, so F-11's PJM-interim credit stays a sensitivity, not a quote. Architecture A's basis region is ERCOT and is unaffected. |

## 7 · A2.5-b: do the underived upstream impedances move any result?

The dispatch layer (pandapower) carries the real T1 GSU and T2 main transformers. **The ANDES 9-bus carries placeholders on the same three branches.** This is the one-decision-two-layers family again.

`Track A/a25b_upstream_z_sens.py` runs G5 grid-forming points (architecture A, 8 halls; NuScale + flywheel, BWRX-300 and Natrium + both fast layers; S1, S2, S4, S7a) with the record impedances and with derived ones, each in an empty ANDES cache:
- `L_SMR` 8 %Z on machine MVA;
- `L_MV` 2 × 200 MVA at 12 %Z;
- `L_ESS` skid transformers at 6 %Z on 1.1 × fleet MW.

The record arm must reproduce the stored G5 scores.

**Result: 24 runs, 0 errors.**
- **The record arm reproduces the stored G5 scores 12/12.**
- **The derived arm moves no verdict in 12/12.**
- Score change is −0.6 to +0.1. Frequency nadir moves by at most 20 mHz (NuScale S7a, −20.1 mHz; every other case ≤ 8 mHz). Inverter peak moves by at most +0.04 pu (NuScale S7a 0.871 → 0.910, still inside 1.2).
- Relay operations are identical: NuScale S4 trips UFLS stage 1 in both arms, and nothing else trips.

| Point | Record | Derived |
|---|---|---|
| NuScale + flywheel, S1 / S2 / S4 / S7a | 77.2 / 78.2 / 40.3 FAIL / 66.2 | 77.2 / 77.7 / 40.3 FAIL / 65.6 |
| BWRX-300 + both, S1 / S2 / S4 / S7a | 73.9 / 78.5 / 74.5 / 0.0 FAIL | 74.0 / 78.2 / 74.5 / 0.0 FAIL |
| Natrium + both, S1 / S2 / S4 / S7a | 75.8 / 80.5 / 75.5 / 58.4 | 75.8 / 80.2 / 75.5 / 58.4 |

**A2.5-b is closed:** the placeholders do not move any result.
- **Frequency and the inverter's job are set by inertia, droop and the shed, not by series reactance upstream of the MV bus.**
- **Two limits on the check:**
  - The voltage *score* comes from the dispatch layer, which already carries the real transformers. ANDES bus-voltage minima were not compared.
  - The check covers 12 points of 1,080 grid-forming runs, and none from the grid-following catalogue.
- The ANDES values are **kept** for reproducibility of the published runs. They are recorded as placeholders whose effect has now been measured to be below what the scores resolve.

## 8 · Still open after this audit

| ID | The question, in full | Owner |
|---|---|---|
| **G-q4** | Which campus size goes into the design? | Nathan |
| **A4-d** | Make `fs_settle` continuous. It needs its own re-sweep, which also lands A4-e's (0.10, 0.25) alignment and F2-c O-9's relay/frequency meter re-baseline. | Re-sweep, not requested |
| **D-2-b** (new) | Which device delivers D-2's 20 ms shed, now that the row-feed amendment is not adopted? (§3) | Nathan |
| **A2.3-d** | What main-transformer impedance and MV bus arrangement keep the campus bus inside standard switchgear, against what utility short-circuit level? (§4) | Nathan + interconnection study |
| **D-q2** | The project's commercial claim | Phase 11 |
| G5-§6 | *Optional study:* the grid-forming option at 1.25× and 1.5× the G2 minimum, to test "bigger inverter, no flywheel" and NuScale's energy above its rating. About 13 h of compute per step. Bears on G-q4. | Optional |

**Caveats carried, not questions:**
- F2-b O-5: NuScale and Natrium station service are absent (see §9).
- F2-b O-6: adequacy is evaluated from a fresh fleet.
- F2-c O-9: the relay and frequency columns come from different meters (folds into A4-d).
- A5.2-a: BWRX-300's house load rests on a gross/net pairing.
- Track C: REGF1 has no current limit, so 1.2 pu is a verdict, not a control.
- The map's share pin is behind the live version, and only Nathan can move it.

## 9 · One caveat that touches G-q4: NuScale's 77 MWe is gross

NuScale's own module specification gives **77 MWe gross**, with no net figure. The project carries 308 MWe (4 × 77) as if it were net, and 231 MWe as what is left with one module out.
- If NuScale's station service is like the BWRX-300 inference (≈ 5 % of gross, A5.2), net is about **293 MWe**, and **about 219–222 MWe** with one module out.
- **The 7-hall campus draws 218.7 MW.** So "self-redundant at ≤ 7 halls", the property that makes NuScale's module outages free and its 7-hall design zero-fail, **sits on the line** rather than inside it.

This does not move a published figure; every number is on the carried 308/231 basis. It belongs in front of anyone weighing G-q4's NuScale 7-hall option. A vendor net-output figure closes it.
