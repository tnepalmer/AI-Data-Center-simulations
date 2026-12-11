# F-m3: what repair-limited outages cost the campus (7 Oct 2026)

**Closes open question F-m3**, carried from F0-a (28 Sep).
- **Question:** "What do repair-limited outages — days to weeks — cost the campus? The third restart mode is in no layer of the model, so every availability figure is optimistic by an unquantified margin."
- **Model:** `Track F/f_m3_repair_outages.py` → `f_m3_results.json`. It prices the gap with the Track D model, unmodified (through `g4_economics.evaluate`).

## 1 · How big the gap is

The economics carry scram outages as **105 h/yr per unit**: 0.40 outages per unit-year × ~11 days to full power (F1). Three independent estimates of the real forced-outage burden for a US LWR unit:

| Estimate | h / unit-yr | Basis |
|---|---|---|
| NRC Power Reactor Status Reports 2021–25, zero-power runs shorter than 15 days | **≥ 72** | `measured` (F0-a histogram: 43 × 1 d, 123 × 2–3 d, 107 × 4–7 d, 50 × 8–14 d over 495 unit-years). **A lower bound:** forced outages of 15 days or more were excluded together with refuelling |
| Fleet statistics: 50 forced-outage days per unit over 5 years | **240** | `sourced` (NukeWorker, an aggregator over NRC data, Oct 2026). Secondary source |
| Fleet capacity factor 91.4 % minus refuelling (30.4 d every 18–24 months) | **266–388** | `derived` from the same source |

**The carried 105 h/yr understates the forced-outage burden by 135–285 h/yr** (central 200). In the measured histogram:
- 4–14 day outages are 49 % of events and **76 % of outage hours**;
- so mode 3 dominates expected unavailability, as F0-a said.

**Caveat, applying to all three reactors:** these are large-LWR fleet statistics. None of the three SMRs has operating history. Vendors project better, and that is not evidence.

## 2 · How each reactor sees it

- **BWRX-300 and Natrium (single unit):** every added hour is campus-dark when islanded, or imported when grid-parallel.
- **NuScale VOYGR-4:**
  - a module-local repair leaves **231 MWe**;
  - only the common-cause share (F5: 4.2–8 %) goes dark;
  - added partial hours = 4 modules × Δ × (1 − f);
  - the campus is short only while it draws more than 231 MW.
- **At 7 halls (219 MW), a NuScale module outage costs nothing.** The modularity becomes redundancy (F0's "self-redundant at ≤ 231 MW").

## 3 · What it costs: all-in $/MWh, mid (carried → with mode 3, Δ 135–285 h)

| Design | A grid-parallel, ERCOT | B islanded |
|---|---|---|
| NuScale, 8 halls, record storage | 277.5 → **277.6** | 279.7 → **284.0** (282.6–285.9) |
| BWRX-300, 8 halls, record storage | 287.2 → **288.3** | 442.4 → **513.1** (490.1–543.2) |
| Natrium, 8 halls, record storage | 309.2 → **310.0** | 464.4 → **534.8** (511.9–564.7) |
| NuScale, 7 halls (G5 zero-fail) | 301.0 → **301.1** | 303.0 → **307.3** (305.9–309.1) |
| Natrium, 9 halls (G5 zero-fail) | 276.9 → **277.7** | 432.3 → **502.7** (479.8–532.6) |

*Re-run 15 Oct 2026 on the corrected Track D model (audit: BWRX-300 site systems; NuScale campus-dark hours 25.6 h/yr, not 105; SB 6 security) and on decision A1.9 (8 halls = 237.29 MW, not 249.97 — which is why every $/MWh is ~$12 higher than the 7 Oct table). Previous table in `../archives_pre_audit_20261014/F_m3_repair_outages.md`.*

## 4 · What it means

1. **Grid-parallel, mode 3 is nearly free.** It costs +$0–1/MWh, because the tie carries the outage at energy price (F-11 c = 0.9956 at ERCOT). This is the strongest quantitative argument yet for keeping the tie (architecture A, F-10).
2. **Islanded, it costs single-unit reactors +$47–101/MWh (+10–23 %).** It costs NuScale only +$3–6, because a module repair does not take the campus dark.
   - **Permanent islanding (B) is now worse for BWRX-300 and Natrium than F1 priced.**
   - It **widens NuScale's islanded lead** from about $163 to about **$229/MWh** over BWRX-300 at 8 halls (mid).
3. **No ranking or decision moves.**
   - The architecture C interim (island-first) is still scram-driven only, because the first refuelling falls 18–24 months after criticality. Mode 3 adds about Δ × interim fraction of a year, so a 10-month interim adds ~110–240 dark hours for a single unit.
   - G-q4's two candidates are unaffected in A: +$0.1–0.8/MWh.
4. **The availability figures on the map are optimistic by a known amount, not an unknown one.** F-7's 99 % target (88 dark h/yr):
   - single units: islanded **600–750 dark h/yr**, against the carried 465;
   - NuScale: about **34–43 dark h/yr** at the common-cause share. **It passes 99 % islanded** with 45–54 h to spare. (Before the 14 Oct audit this read 111–128 h and "still fails": F1's 105 h/yr was the per-unit scram figure, carried as NuScale's campus figure after F5 had shown only 4.2–8 % of scrams are site-wide.)

## 5 · Status

**F-m3 is closed.** The gap is quantified, with a sourced range, and priced. `trackd_model`'s carried figures are kept as the record. The mode-3 add-on is published beside them as a sensitivity, not merged, because its central source is an aggregator.

**To make it a carried figure:** derive the ≥ 15-day forced outages from the same NRC status-report series, by cause, using LER cross-reference. Recorded as a refinement, not an open question.
