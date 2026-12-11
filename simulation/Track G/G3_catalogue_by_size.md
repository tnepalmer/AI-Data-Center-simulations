# G3: the product catalogue at 6, 8 and 10 halls (5–6 Oct 2026)

**Track G, sub-step G3. Closed.** The exit was the 81-combination catalogue run at 6, 8 and 10 halls in both architectures, for the dashboard (decision G-9).

## 1 · What was run

| Store | Campus | Architecture | Runs | Errors |
|---|---|---|---|---|
| `full/runs_A_h6` | 6 halls = 187.48 MW | A, grid-parallel | 648 | 0 |
| `full/runs_B_h6` | 6 halls | B, islanded | 567 | 0 |
| `full/runs_A_h10` | 10 halls = 312.46 MW | A | 648 | 0 |
| `full/runs_B_h10` | 10 halls | B | 567 | 0 |

**8 halls is the sweep of record** (`full/runs`, `full/runs_B`). It was not re-run, because G1 proved the 8-hall model is that record.

- **Driver:** `g3_catalogue.py`, a copy of `run_v13_arch.py`. It has its own stores and refuses `CAMPUS_HALLS=8`.
- **Run stamps:** every record carries `campus_halls`, `campus_mw` and `architecture`. All four stores were checked for size, architecture and unique (combination, scenario) keys.
- **Machine time:** 73.5 + 38.5 min at 6 halls. 10 halls ran in two passes; the stores were checked complete.

**The catalogue has no grid-forming inverter.** These pages show how the existing product set behaves at each campus size. G2 has the minimum storage each size actually needs.

## 2 · Results, O-7 weighted mean of 27 combinations per reactor

| Campus | Arch | NuScale | Natrium | BWRX-300 | Spread: reactor / fast / slow ESS | PASS / DEG / FAIL |
|---|---|---|---|---|---|---|
| 6 halls | A | **77.51** | 75.76 | 57.93 | 19.58 / 1.29 / 0.51 | 406 / 122 / 120 |
| 6 halls | B | **76.20** | 67.31 | 53.96 | 22.24 / 1.43 / 0.61 | 189 / 231 / 147 |
| 8 halls (record) | A | **74.21** | 69.93 | 54.91 | 19.30 / 1.21 / 0.71 | 267 / 213 / 168 |
| 10 halls | A | **70.46** | 65.72 | 49.45 | 21.01 / 0.61 / 2.67 | 216 / 240 / 192 |
| 10 halls | B | **65.83** | 54.03 | 42.87 | 22.96 / 0.64 / 2.79 | 189 / 159 / 219 |

**Top configuration at each size:**

| Campus | A | B |
|---|---|---|
| 6 halls | NuScale + supercap + flywheel + TENER 64u, 79.5 | NuScale + flywheel + Megapack 48u, 78.5 |
| 10 halls | NuScale + flywheel + Megapack 48u, 72.1 | NuScale + flywheel + Megapack 30u, 67.7 |

## 3 · What the catalogue says

1. **The reactor order is the same at every size and in both architectures: NuScale > Natrium > BWRX-300.** The reactor spread stays at 19.6–23.0 points.
2. **A smaller campus scores higher, and the black start is where it shows.**
   - S4 stops tripping UFLS for Natrium at 6 halls (27/27 DEGRADED).
   - NuScale clears S4 in 15 of its 27 configurations at 6 halls.
   - At 8 and 10 halls, S4 trips stage 1 in every configuration.
3. **At 10 halls the training surge becomes the problem.**
   - BWRX-300 trips UFLS on S1 in all 27 configurations (S1 mean 30.4 in A, 21.5 in B).
   - NuScale trips in 3, and its S1 mean falls 73.1 → 59.6.
   - This is G1's first signal, now confirmed across the whole catalogue. It matches G2: S1, not the scram, is what sizes NuScale's inverter.
4. **At 10 halls, slow-ESS size starts to matter, but only a little.** The slow-ESS spread rises from 0.5–0.7 to **2.7–2.8 points**, and the larger Megapack fleets lead. "Capability, not capacity" weakens above the reactor rating but still holds against the reactor's ~21 points.
5. **Natrium's S7a fails at every size.** It trips stage 1 in 27/27 even at 6 halls (54 % of its rating), because the grid-following fleet cannot carry the transfer. G2 shows a 175–225 MW grid-forming inverter is what clears it.
6. **The islanding penalty grows with campus size, and Natrium carries it.**
   - Natrium loses 8.5 points at 6 halls and 11.7 points at 10 halls.
   - NuScale loses 1.3 points at 6 halls and 4.6 points at 10 halls.
   - These are as-scored means (8 scenarios in A, 7 in B), not the Common-7 figure F6 used. The Common-7 column is in each page's rankings.

## 4 · Dashboard

`gen_campus_dash.py N` renders `dashboard_v13_combined_h6.html` and `_h10.html`, each with a `_STANDALONE` copy of about 90 MB.

- **How it is built:** it uses `gen_merged_dash.build()` unchanged, pointed at the G3 stores. One addition: a campus-size bar showing each reactor's loading at that size and links to the 6-, 8- and 10-hall pages.
- **8-hall link:** goes to the existing `dashboard_v13_combined.html`.
- **One load fix:** fresh runs carry the F-11 tie credit inside `metrics`. The record of record had it stamped at the top level by `f11_rescore.py`, so the loader copies it up. This is the same fallback `generate_dashboard_v13` already applies.
- **Verified:** in headless Chromium, both pages load, the A/B switch works and there are no JavaScript errors.

## 5 · Caveats

- Natrium at 6 halls is 54 % of its rating, below G-3's ~60 % band. 6, 8 and 10 halls were chosen as common sizes across all three reactors (G-9).
- Above the rating (NuScale and BWRX-300 at 10 halls), the catalogue runs use each scenario's own dispatch. No grid-forming inverter carries the pre-trip excess, unlike G2's above-rating points.
- The S7b scores keep the A-W5-f design-basis branch, with the conservative case alongside on the dashboard, as at 8 halls.

**G4 is next:** economics at each point, using G2's minimum storage.
