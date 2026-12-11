# F-bs: can the campus black-start from fully de-energised? (7 Oct 2026)

**Closes open question F-bs**, carried from F2-b §2 (28 Sep).

**The question:** "Can the campus black-start from fully de-energised? Neither architecture has a cold black start from a dead campus; S4 starts from a warm reactor."

**Model:** `Track F/f_bs_cold_black_start.py` → `f_bs_results.json`. It is ANDES under the G5 grid-forming switch:
- REGF1 former at bus 5 / plant bus 10, step 1/240 s, island BusFreq;
- inverter peak |P| / rating against the 1.2 pu verdict.

**Set-up:**
- At t = 1 s the grid tie opens **and** the reactor machine trips. The island is then the former alone.
- The grid-following fast BESS is removed: it cannot form voltage and is not credited in a cold start.
- The seed load is **10.8 MW**: 7 MW reactor house/auxiliary load, 0.3 MW BOP, ~3.5 MW essential IT and cooling.
- Load blocks are switched onto the GPU bus from t = 10 s.

**Pass criteria (all three):**
- no dwell of 0.1 s or more below 59.3 Hz (UFLS stage 1 would operate);
- inverter peak ≤ 1.2 pu;
- every bus ≥ 0.70 pu (GPU UV element).

## 1 · Block pickup: what one inverter can pick up in one step

Former 50–275 MW × block 10–100 MW, at the record 2 % droop. 25 cases; 6 were not run because block + seed exceeds the continuous rating.

| Former (MW, inverter) | Largest passing block | Block / rating | What fails the next block up |
|---|---|---|---|
| 50 | **10 MW** | 0.20 | 25 MW: 59.02 Hz, 2.2 s below 59.3 (UFLS). Peak 0.71 pu |
| 100 | **25 MW** | 0.25 | 50 MW: 59.03 Hz, UFLS. Peak 0.61 pu |
| 150 | **50 MW** | 0.33 | 75 MW: 59.04 Hz, UFLS. Peak 0.57 pu |
| 200 | **50 MW** | 0.25 | 75 MW: 59.28 Hz, 0.48 s below (marginal). Peak 0.43 pu |
| 275 | **100 MW** | 0.36 | none tested above |

**Finding 1: frequency sets the block limit, not current.**
- No case came within 0.15 pu of the 1.2 pu current verdict.
- Every failure is the former's transient frequency dip. Under the record droop that is about **one third of the rating per block**.
- Voltage never bound: minimum 0.915 pu, at the 100 MW block.

**Black-start-mode droop sensitivity** (droop on the former's own rating). The first pass of this sensitivity was inert, because `gfm_wdrp_sys` binds its droop default at import; it was patched and re-run.

| Former / block | 2 % (record) | 0.5 % | 0 % (isochronous) |
|---|---|---|---|
| 50 / 25 MW | 59.02 Hz, **FAIL** | 59.75 Hz, pass | 59.99 Hz, pass |
| 100 / 50 MW | 59.03 Hz, **FAIL** | 59.76 Hz, pass | 59.99 Hz, pass |
| 150 / 75 MW | 59.04 Hz, **FAIL** | 59.76 Hz, pass | — |
| 275 / 100 MW | 59.31 Hz, pass | 59.83 Hz, pass | — |

**Finding 2: the block limit is a control setting, not hardware.**
- In a black-start control mode (0.5 % droop or isochronous, as the sole source), every former picks up about **half its rating per block**, with nadirs above 59.75 Hz.
- The 2 % droop is right for the grid-parallel and post-scram roles it was tuned for (C2-a). It is the wrong setting when the former is the only source.

## 2 · Sequential pickup to the campus

Blocks of the largest passing size, spaced 30 s apart, at 2 % droop. The secondary loop restores frequency between blocks.

| Former | Blocks | Reaches | Time | Worst nadir | Peak | Verdict |
|---|---|---|---|---|---|---|
| 50 MW (NuScale G2 minimum) | 4 × 10 | **47.5 MW** (its rating) | 90 s | 59.60 Hz | 0.95 pu | pass |
| 100 MW | 4 × 25 | 95 MW | 90 s | 59.50 Hz | 0.94 pu | pass |
| 150 MW | 3 × 50 | 142.5 MW | 60 s | 59.34 Hz | 0.94 pu | pass |
| 200 MW | 4 × 50 | 190 MW | 90 s | 59.49 Hz | 0.94 pu | pass |
| 275 MW (BWRX-300 at 8 halls, D-1) | 3 × 100 | 250 MW | 60 s | 59.24 Hz | 0.89 pu | **FAIL**, 1.2 s below 59.3 on the second block |
| 275 MW | **4 × 75** | **250 MW, the full 8-hall campus** | 90 s | 59.42 Hz | 0.89 pu | **pass** |

**Finding 3: pickup capacity shrinks as the former loads up.**
- A 100 MW block passes from 10.8 MW but fails from 110.8 MW.
- With 75 MW blocks, BWRX-300's 275 MW inverter **black-starts the full 8-hall campus in 90 s** from storage alone.
- **NuScale's 50 MW inverter can carry at most about 48 MW**, which is 19 % of the 8-hall campus and 22 % of the 7-hall one. That was the expected result, and it is a rating limit, not a dynamic one.

## 3 · What the electromechanical model cannot see (analytic)

**Transformer inrush.** ANDES has no magnetising saturation, so this is calculated.

| Transformer (A2.8 / dispatch model) | Rating | Hard-energised first-peak inrush (`assumed` 6–10× large, 8–12× distribution) | Against the former's 1.2 pu |
|---|---|---|---|
| T3, ESS coupling | 200 MVA | 1.2–2.0 GVA | 4–6× a 275 MW former |
| T2, main step-down (and T1 GSU) | 400–450 MVA | 2.4–4.5 GVA | impossible |
| One 2.5 MVA unit substation | 2.5 MVA | 20–30 MVA | 0.4–0.6 pu of a **50 MW** former |

**Requirement: soft energisation.**
- The former ramps voltage from zero over seconds, with T3, the MV bus, T2/T1 and the unit substations already closed.
- The flux then builds without DC offset, so there is no inrush. What the former carries is magnetising current, about 0.1–0.15 % of ~1.3 GVA ≈ **1–2 MVA**, plus 34.5 kV cable charging, about 0.11 MVAr/km × ~20 km ≈ **2 MVAr**.
- **Hard-energising** the unit substations one or two at a time also works, even on NuScale's 50 MW former: 96 units in 3–8 minutes. It is the fallback if a vendor cannot ramp.
- **It is a procurement clause:** "black-start voltage-ramp energisation from 0 pu", alongside the black-start droop mode from §1.

**Rectifier and cooling inrush.**
- Power-shelf input inrush is limited to a half-cycle by design. The step blocks above are constant-impedance, which is pessimistic for frequency at a sagged voltage and neutral for current.
- Cooling pumps and fans are VFD-driven, so their starts are soft.
- The coordinated power-on of IT is S4's restart-stagger question, already recorded there.

## 4 · The question that actually decides black start: energy, and the order of events

**A campus does not black-start onto storage. It black-starts the reactor, and the reactor picks up the campus.**
- Storage cannot carry a 200–280 MW campus for hours: 475 MWh is under two hours at 250 MW.
- So the correct sequence is:
  1. the former energises the island;
  2. it carries the reactor's startup auxiliaries, plus essential cooling and controls, until synchronisation;
  3. the reactor then picks up the campus in blocks. The former's role in step 3 is the grid-parallel one it already has.
- **On that sequence, power is never the constraint:** 10–16 MW of startup load is ≤ 0.32 pu of even NuScale's 50 MW former. **Energy is the constraint.**

| Input | Value | Tag |
|---|---|---|
| Startup auxiliary load to synchronisation | **7–16 MW**: the project's 7 MW post-scram house load up to the ~16 MW at-power auxiliary load inferred in A5.2 | `assumed`/`derived` (A5.2) |
| Time from black to synchronisation | **12–72 h**: a cold-shutdown BWR/PWR startup (~12–24 h) up to F0's xenon-limited mode (24–72 h) | `assumed` (F0 for the upper band) |
| Energy to hold | **84–1,152 MWh**, central ~240 MWh (10 MW × 24 h) | `derived` |

**The trap:** the event that leaves the campus dark is usually the battery running flat. G5 found exactly this for BWRX-300 in S7a: a two-hour island with no generation empties the store at every size. **So a black start that relies on the same battery starts with an empty battery.** Black-start energy cannot come out of the ride-through budget.

| Option | Cost (`trackd_model` inputs) | Covers 72 h? |
|---|---|---|
| Reserve a black-start SOC floor in the BESS | 84–1,152 MWh × $175–241/kWh = **$15–278 M** (central ~$42–58 M) | Only at the top of the range |
| **Dedicated black-start generation** (RICE or diesel) sized to the startup auxiliaries, N+1, ~16–20 MW | 16–20 MW × $1,150–2,500/kW = **$18–50 M**, plus a few days' fuel | **Yes, for as long as fuel lasts** |
| Grid restoration (architecture A) | already in the tie | Yes, on the ERCOT restoration timeline |

## 5 · Decision F-bs (recorded)

1. **Architecture A (grid-parallel):** black start is the utility's restoration path. The campus is a load to be restored, and the former needs no black-start duty. **No change.**
2. **Architecture B, and C's island-first interim:** cold black start is **feasible on power** for every reactor, with these requirements:
   - **R-bs1 (procurement):** a black-start control mode on the grid-forming inverter, 0.5 % droop or isochronous when it is the sole source, and voltage-ramp energisation from 0 pu.
   - **R-bs2 (energy):** dedicated black-start generation sized to the reactor's startup auxiliaries (~16–20 MW with N+1). It is not a reserved BESS floor, because the reserved floor is either too small for a xenon-limited restart or costs more than the generators. **For BWRX-300 this is the same asset F1/G5 already require as backup generation**, so it is one line, not two. For NuScale and Natrium it is a new ~$18–50 M line in architecture B.
   - **R-bs3 (procedure):** reactor first, campus second, in blocks of ≤ ½ of the former's rating at black-start droop (≤ ⅓ at the record droop). The full campus is back in about 90 s after synchronisation.
3. **The claim "the islanded campus is self-sufficient" can now be made, but only with R-bs2.** Without it, a dark campus in architecture B stays dark until the grid it chose not to have comes back.

**Licensing note (not resolved here).** Whether a battery or a dedicated black-start set can be credited as the restart power source in the reactor's licensing basis is an NRC question. All three designs are passive for decay-heat removal, so this is about **restart**, not safety. It is recorded for Phase 6, not answered.

**F-bs is closed.**
