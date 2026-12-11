# A9.2 — Campus plot plans for every simulated case · Rev B · 2026-10-15

**Supersedes A9.1 Rev A** (one plan: NuScale, 8 halls, the 28 Sep basis). A9.2 draws one to-scale plot
plan for each of the **36 cases** the project has simulated: 3 reactors × 6–11 halls × architecture A
(grid-parallel) or B (islanded).

- **Artifact:** *Campus Plot Plans A9.2*, at the A9.1 link (`claude.ai/artifact/BFegNYBVGLwXPZNiCcgbWW`, Version 2).
  Pick a reactor, a size and an architecture; the table of all 36 cases selects a sheet too.
- **Offline copy:** `Final Products/SMR_BESS_Campus_Plot_Plans_A9_2_STANDALONE.html`.
- **Model:** `Track A/site_layout_cases.py` → `Track A/site_layout_cases.json`. It reads the Track G data
  block straight from `dashboard_v13_trackG_sizing.html`.
- **Page:** `Track A/a9_2_page_template.html` + `a9_2_build_page.py` → `Track A/a9_2_site_plans.html`.
- **Data basis:** the Track G records after the A-imp re-sweep (architecture A imports while grid-tied, 15 Oct). It changed the best fast layer for NuScale grid-parallel at 8, 9 and 10 halls and moved some scores; no inverter rating, parcel or finding moved.
- **In the final dashboard:** the third tab of `Final Products/SMR_BESS_Dashboard_v13_STANDALONE.html`. It opens on the explorer's reactor and architecture, and the sizing tab links to the plot plan for its selected case. Rebuild with `Current V13/build_final_dashboard.py`.
- **A9.1 reproduced:** given A9.1's own inputs the model returns its figures, 9 of 9 checks. These are
  hall block 224.0 × 103.4 m, 156 dry coolers on 200.0 × 65.8 m, 156 Megapacks on 94.0 × 74.4 m, a
  25,520 m² island, 82,244.7 m² built, 27.4 acres with circulation and an 89.0-acre EPZ parcel.
  `site_layout_model.py` (A9.1) is left as it was.

## What varies per case

| Input | Source |
|---|---|
| Load side (halls, racks, pads, heat to reject) | A9.1 hall geometry; ×halls/8 as `campus_scale.py` does. 29.66 MW facility and 24.99 MW IT per hall (A1.9). |
| Storage yard | **Track G G5**: the best-scoring grid-forming design for that reactor, size and architecture. Inverter MW, battery = 2 h × inverter, and its fast layer. Megapacks counted from the datasheet (1.927 MW / 3.854 MWh). |
| On-site generation (B only) | NuScale: black-start sets, 3 × 9.7 MW (F-bs R-bs2, 16–20 MW firm with N+1). BWRX-300 and Natrium: gas backup sized to the campus (D2), 18.8 MW engines, which also cover black start. |
| Utility tie | Drawn in A only. |
| Plant island | NuScale and BWRX-300 are derived from building envelopes (A9.1 method, ×2.2) and are **lower bounds**. Natrium uses TerraPower's Kemmerer figure, ~44 acres including a ~16-acre nuclear island (sourced). |
| EPZ radius | 300 m for all three. It is sourced for NuScale (the reference point of its approved methodology) and assumed for BWRX-300 and Natrium, both of which have site-boundary EPZ methodologies. A sensitivity at 200 / 300 / 400 m is on the page. |

**Placement rule:**
- The reactor sits at the parcel centre.
- Halls and the dry-cooler field share the north band, side by side where they fit and stacked otherwise. The field is 20 m from a hall in every case.
- The switchyard and admin building are on the west side, storage and the fast layer on the east, and on-site generation on the south.
- Every element keeps a 30 m perimeter setback and 20 m clearance from its neighbours.
- The parcel grows in 2.5 m steps until everything fits.
- The site is the larger of that square and the 2R square that holds the EPZ.

## Findings

1. **Adding halls costs no land until the eleventh.** NuScale and BWRX-300 sit on **89.0 acres from 6 to
   10 halls**, bound by the EPZ. At 11 halls the 332 m hall block and the 200 m field no longer fit side by
   side, and the layout binds at **92.7 acres**.
2. **Natrium's published plant site sets its land: 139.9 acres at every size, 1.57× the others.**
   - Kemmerer's ~44 acres is about 7× the derived NuScale island and 10× the derived BWRX-300 island.
   - Two of the three islands are derived lower bounds. If the real NuScale or BWRX-300 site is Kemmerer-like, that reactor becomes layout-bound too and the gap closes.
   - **The cross-reactor land comparison is only as good as the island figure.**
3. **The storage yard follows the reactor, not the campus.**
   - NuScale needs 26 Megapacks (50 MW / 100 MWh) at every size.
   - BWRX-300 needs 104–182 (200–350 MW), and Natrium 91–130.
   - The largest yard is under 2 acres, so storage changes the drawing, not the land.
4. **Islanding a single-unit reactor puts a gas plant on the site.**
   - Architecture B for BWRX-300 and Natrium adds 188–338 MW of engines.
   - That is about 4.2–7.6 acres of plant, plus a gas lateral and a non-emergency air permit (D2).
   - NuScale B adds only 29.1 MW of black-start sets.
5. **The reactor rejects 1.6–4.0× the campus's heat in every case.** Condenser duty is 692 / 554 / 495 MWt
   (NuScale / BWRX-300 / Natrium) against 175–320 MWt for the campus. A9.1's point holds everywhere: on a hot-dry
   site the cooling decision is a reactor decision first.

## Every case

| Reactor | Halls | Arch | Parcel ac | Binds | Built ac | Inverter MW / MWh | Megapacks | Fast layer | On-site gen MW |
|---|---|---|---|---|---|---|---|---|---|
| NuScale | 6 | A | 89.0 | EPZ | 16.9 | 50 / 100 | 26 | flywheel | – |
| NuScale | 6 | B | 89.0 | EPZ | 17.5 | 50 / 100 | 26 | flywheel | 29.1 |
| NuScale | 7 | A | 89.0 | EPZ | 18.6 | 50 / 100 | 26 | flywheel | – |
| NuScale | 7 | B | 89.0 | EPZ | 19.2 | 50 / 100 | 26 | flywheel | 29.1 |
| NuScale | 8 | A | 89.0 | EPZ | 18.9 | 50 / 100 | 26 | flywheel | – |
| NuScale | 8 | B | 89.0 | EPZ | 19.6 | 50 / 100 | 26 | flywheel + supercap | 29.1 |
| NuScale | 9 | A | 89.0 | EPZ | 20.5 | 50 / 100 | 26 | none | – |
| NuScale | 9 | B | 89.0 | EPZ | 21.3 | 50 / 100 | 26 | flywheel + supercap | 29.1 |
| NuScale | 10 | A | 89.0 | EPZ | 21.1 | 50 / 100 | 26 | none | – |
| NuScale | 10 | B | 89.0 | EPZ | 22.0 | 50 / 100 | 26 | flywheel + supercap | 29.1 |
| NuScale | 11 | A | 92.7 | layout | 22.8 | 50 / 100 | 26 | none | – |
| NuScale | 11 | B | 92.7 | layout | 23.5 | 50 / 100 | 26 | none | 29.1 |
| BWRX-300 | 6 | A | 89.0 | EPZ | 15.9 | 200 / 400 | 104 | flywheel | – |
| BWRX-300 | 6 | B | 89.0 | EPZ | 20.1 | 200 / 400 | 104 | flywheel | 188.0 |
| BWRX-300 | 7 | A | 89.0 | EPZ | 17.9 | 250 / 500 | 130 | flywheel | – |
| BWRX-300 | 7 | B | 89.0 | EPZ | 22.9 | 250 / 500 | 130 | flywheel | 225.6 |
| BWRX-300 | 8 | A | 89.0 | EPZ | 18.4 | 275 / 550 | 143 | flywheel | – |
| BWRX-300 | 8 | B | 89.0 | EPZ | 23.7 | 275 / 550 | 143 | none | 244.4 |
| BWRX-300 | 9 | A | 89.0 | EPZ | 20.2 | 300 / 600 | 156 | flywheel | – |
| BWRX-300 | 9 | B | 89.0 | EPZ | 26.5 | 300 / 600 | 156 | flywheel | 282.0 |
| BWRX-300 | 10 | A | 89.0 | EPZ | 21.2 | 350 / 700 | 182 | flywheel | – |
| BWRX-300 | 10 | B | 89.0 | EPZ | 27.9 | 350 / 700 | 182 | flywheel | 300.8 |
| BWRX-300 | 11 | A | 92.7 | layout | 22.6 | 300 / 600 | 156 | flywheel | – |
| BWRX-300 | 11 | B | 92.7 | layout | 30.1 | 300 / 600 | 156 | flywheel | 338.4 |
| Natrium | 6 | A | 139.9 | layout | 55.7 | 250 / 500 | 130 | flywheel | – |
| Natrium | 6 | B | 139.9 | layout | 59.8 | 250 / 500 | 130 | flywheel | 188.0 |
| Natrium | 7 | A | 139.9 | layout | 57.3 | 225 / 450 | 117 | flywheel + supercap | – |
| Natrium | 7 | B | 139.9 | layout | 62.3 | 225 / 450 | 117 | flywheel + supercap | 225.6 |
| Natrium | 8 | A | 139.9 | layout | 57.6 | 225 / 450 | 117 | flywheel + supercap | – |
| Natrium | 8 | B | 139.9 | layout | 63.1 | 225 / 450 | 117 | flywheel + supercap | 244.4 |
| Natrium | 9 | A | 139.9 | layout | 59.2 | 200 / 400 | 104 | flywheel + supercap | – |
| Natrium | 9 | B | 139.9 | layout | 65.5 | 200 / 400 | 104 | flywheel + supercap | 282.0 |
| Natrium | 10 | A | 139.9 | layout | 59.8 | 200 / 400 | 104 | flywheel | – |
| Natrium | 10 | B | 139.9 | layout | 66.5 | 200 / 400 | 104 | flywheel | 300.8 |
| Natrium | 11 | A | 139.9 | layout | 61.4 | 175 / 350 | 91 | flywheel | – |
| Natrium | 11 | B | 139.9 | layout | 69.0 | 175 / 350 | 91 | flywheel | 338.4 |

Sweep scores and failed scenarios for each design are on the page. Most of these designs still fail at
least one scenario, and the drawing does not change that.

## Assumptions most worth attacking

- **NuScale and BWRX-300 island footprints** (derived, likely low).
- **The EPZ radius for BWRX-300 and Natrium** (assumed 300 m).
- **Gas plant density**, 90 m²/MW for a RICE plant (order of magnitude).
- **The 20 m clearance** between elements.
- **Gas backup sizing:** it is drawn at N units as D2 prices it, with no spare.

## Carried forward

- **Megapack per-unit figures.** `smr_bess_sim_v13.py` still carries Megapack 2XL at 3.9 MW / 15.6 MWh per
  unit against the datasheet's 1.927 MW / 3.854 MWh. Fleet totals drive the simulation, so no result moves,
  but the catalogue's unit counts are wrong. These drawings count from the datasheet.
- **A1.3's 200 m pipe run.** It is 20 m here, so facility-water pump head stays overstated.

## Scope

These are plot plans: no grading, stormwater, foundations, fire-water loop, structural or geotechnical work, and
no siting analysis beyond the EPZ standoff. The gas plant's pipeline route, metering and permit are not drawn.

**Portfolio Deliverable.** A parameterised layout model with a regression check against the earlier
drawing is the kind of thing an EPC or developer interview can probe line by line. So are 36 to-scale sheets
tied to the simulation's own storage results, and the finding that land is a licensing output until the plant
footprint is published.
