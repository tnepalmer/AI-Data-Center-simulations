# G5 results: both architectures, every SMR/ESS combination, 6–11 halls (7 Oct 2026)

> **15 Oct 2026 — pending the A1.9 re-run.** Decision A1.9 (GPU tier 199.9 MW, 8 halls = 237.29 MW, `RECTIFIER_EFF` 1.0) post-dates the figures on this page, which are on the 249.97 MW basis. The BWRX-300 ladder rows marked "audit re-run" used a 62.1 MW checkpoint that A1.9 withdraws (on the A1.9 basis, 8 halls: 275 MW passes at +58.0 ± 22.0). The whole page is in scope of the A1.9 Track G re-run — see `../Track A/A1_9_gpu_tier_rack_basis.md`.

> **15 Oct 2026, 06:30 — A1.9 re-run done. The figures below are superseded where they differ** — every Track G number on this page is on the 249.97 MW basis. The re-run results (minimum inverters, run stores, rankings, economics) are in `../Track A/A1_9_gpu_tier_rack_basis.md`, section *Track G re-run on the A1.9 basis*. Minimum inverter on the A1.9 basis: BWRX-300 200 / 250 / 275 / 300 / 350 / 300, Natrium 250 / 225 / 225 / 200 / 200 / 175, NuScale 50 at every size (6–11 halls).

**Track G, sub-step G5.** This is the full run Nathan asked for on 6 Oct (decision G-10).

- **Done:** all 8,370 records, 0 errors, analysed.
- **Analysis files:**
  - `Track G/g5_extract.py` makes one compact row per stored run.
  - `Track G/g5_analyse.py` writes `g5_results.json`.
  - Both read stored results only; nothing is re-simulated.
- **Score:** every combination score is the O-7 weighted mean the dashboards rank by. S7a and S7b are weighted at 0.75.

**Grid-forming option, at each reactor and size:** the G2 minimum inverter, with battery = 2 h × inverter, and four fast-layer choices (supercapacitor, flywheel, both, none).

| Halls | Campus MW | NuScale | BWRX-300 | Natrium |
|---|---|---|---|---|
| 6 | 187.5 | 50 | 200 | **250** (G5 ladder) |
| 7 | 218.7 | 50 | 250 | 225 |
| 8 | 249.9 | 50 | 275 | 200 |
| 9 | 281.2 | 50 | 300 | 200 |
| 10 | 312.5 | 50 | 300 | 175 |
| 11 | 343.7 | **50** (G5 ladder) | **300** (G5 ladder) | 175 |

All values are MW of inverter, not reactor rating.

**Check against earlier work:** the 6-, 8- and 10-hall catalogue numbers below reproduce G3 exactly. Examples:

- NuScale A means 77.50 / 74.21 / 70.47;
- the 6-hall tops are 79.5 (A) and 78.5 (B).

## 1 · Best configuration per reactor, architecture A (grid-parallel)

Each cell shows the best catalogue configuration, then the best grid-forming configuration. (nF) = scenarios failed.

| Halls | NuScale | BWRX-300 | Natrium | #1 overall |
|---|---|---|---|---|
| 6 | 79.5 (0F) / **81.3** (0F, flywheel) | 58.4 (3F) / 72.2 (1F) | 76.1 (1F) / **81.6** (0F, both) | Natrium + 250 MW grid-forming + both, **81.6** |
| 7 | 74.8 (1F) / **79.8** (0F, flywheel) | 57.7 (3F) / 71.5 (1F) | 71.6 (2F) / **80.6** (0F, both) | Natrium + 225 MW grid-forming + both, **80.6** |
| 8 | 74.7 (1F) / 75.5 (1F, flywheel) | 56.6 (3F) / 71.1 (1F) | 70.6 (2F) / **79.5** (0F, both) | Natrium + 200 MW grid-forming + both, **79.5** |
| 9 | 73.3 (1F) / 73.1 (1F, none) | 51.6 (4F) / 70.4 (1F) | 69.1 (2F) / **78.4** (0F, both) | Natrium + 200 MW grid-forming + both, **78.4** |
| 10 | **72.1** (1F) / 65.6 (2F) | 50.6 (4F) / 69.5 (1F) | 67.8 (2F) / **72.3** (1F, flywheel) | Natrium + 175 MW grid-forming + flywheel, **72.3** |
| 11 | **69.4** (1F) / 62.4 (2F) | 48.8 (4F) / 67.6 (1F) | 66.5 (2F) / 66.8 (2F) | NuScale + both + Megapack 48u, **69.4** |

## 2 · Best configuration per reactor, architecture B (islanded)

| Halls | NuScale | BWRX-300 | Natrium | #1 overall |
|---|---|---|---|---|
| 6 | 78.5 (0F) / **80.4** (0F, flywheel) | 54.5 (3F) / 61.6 (2F) | 67.7 (2F) / 73.6 (1F) | NuScale + 50 MW grid-forming + flywheel, **80.4** |
| 7 | 72.8 (1F) / **78.5** (0F, flywheel) | 53.8 (3F) / 61.2 (2F) | 62.2 (3F) / 72.1 (1F) | NuScale + 50 MW grid-forming + flywheel, **78.5** |
| 8 | 71.4 (1F) / **72.2** (1F, flywheel) | 51.7 (3F) / 59.4 (2F) | 60.4 (3F) / 70.2 (1F) | NuScale + 50 MW grid-forming + flywheel, **72.2** |
| 9 | **69.5** (1F) / 69.0 (1F) | 45.8 (4F) / 58.5 (2F) | 58.1 (3F) / 67.9 (1F) | NuScale + flywheel + Megapack 38u, **69.5** |
| 10 | **67.7** (1F) / 60.0 (2F) | 44.1 (4F) / 56.4 (2F) | 55.9 (3F) / 60.5 (2F) | NuScale + flywheel + Megapack 48u, **67.7** |
| 11 | **63.6** (1F) / 54.5 (4F) | 41.9 (4F) / 54.1 (2F) | 53.8 (3F) / 54.0 (3F) | NuScale + both + Megapack 48u, **63.6** |

## 3 · Catalogue means (27 combinations per reactor), filling in 7, 9 and 11 halls

| Halls | A: NuScale | A: Natrium | A: BWRX | B: NuScale | B: Natrium | B: BWRX |
|---|---|---|---|---|---|---|
| 6 | 77.50 | 75.76 | 57.94 | 76.20 | 67.32 | 53.95 |
| 7 | 74.52 | 71.08 | 56.76 | 72.49 | 61.52 | 52.80 |
| 8 | 74.21 | 69.93 | 54.91 | 71.09 | 59.59 | 49.69 |
| 9 | 72.26 | 67.91 | 50.74 | 68.48 | 56.75 | 44.79 |
| 10 | 70.47 | 65.72 | 49.44 | 65.82 | 54.03 | 42.88 |
| 11 | **61.11** | **63.27** | 46.96 | 54.07 | 50.90 | 39.82 |

## 4 · Findings

1. **With a grid-forming inverter, Natrium leads grid-parallel (A) from 6 to 10 halls. NuScale still leads islanded (B) at every size.**
   - In A, Natrium with its minimum inverter plus both fast layers is the only configuration with **zero failed scenarios from 6 to 9 halls** (81.6 → 78.4).
   - In B, Natrium keeps failing S7b, the 24–72 h outage: 29.8 against NuScale's 100. That is the islanding penalty G3 found, and an inverter does not remove it.
   - The catalogue-only conclusion "NuScale > Natrium > BWRX-300 at every size" is therefore **true for the catalogue and for B, but not for A once a grid-forming inverter is allowed.**

2. **The G2 minimum inverter is not enough in the scenario of record. The sweep needs either a fast layer on top of it, or a larger inverter.**
   - G2 found the minimum inverter alone passes the scram (finding 1: no fast layer needed). The sweep disagrees for Natrium (6–9 halls) and NuScale (6–7 halls). With no fast layer, S7a trips UFLS stage 1 at a nadir of **59.28–59.29 Hz**, 10–20 mHz past the 59.3 Hz stage-1 setting.
   - The cause is the one the BWRX-300 path check found. The sweep's S7a takes its load snapshot from the dispatch at the scram minute, which is heavier than G2's fixed basis, and that erodes a margin G2 measured as tens of mHz.
   - **Natrium at 8 halls needs both fast layers.** The flywheel alone (28.4) and supercapacitor alone (28.5) both fail; both together give a 59.319 Hz nadir and 58.4.
   - **This revises G2 finding 1 and G4's storage costs.** G4 priced the minimum inverter with no flywheel. The scenario-of-record design is the minimum inverter plus 42.5–66.5 MW of fast layer, or a larger inverter (not yet run, see section 6).

3. **NuScale's 50 MW inverter stops working above the reactor rating (10–11 halls).**
   - At 10 halls the 100 MWh battery reaches its 20 % SOC floor in S1 and S7a: 34 MWh unserved in S7a, which fails.
   - At 11 halls the inverter also reaches **1.39 pu** in S7a. That is a `GFM_OVERCURRENT` hard operation; the G5 ladder measured 1.12 pu on its fixed basis. In B, S1 and S6 fail as well (4 fails).
   - The catalogue's 187 MW / 749 MWh Megapack carries the above-rating excess, so above the rating the catalogue beats the minimum inverter by 6–9 points.
   - **Above its rating, NuScale's storage is an energy problem, not a transient one.** G2's 2 h × inverter energy floor is too small there.

4. **BWRX-300 gains the most from the inverter and still cannot pass.** It gains 11–19 points in A and 7–12 in B; S4 black start and S1 pass at every size. But S7a fails everywhere:
   - the single unit islands for 120 minutes with no generation;
   - the battery (2 h × inverter) reaches its floor;
   - the dispatch sheds 200–320 MWh, with UFLS stages 1 and 2.

   In B, S7b fails too. The inverter fixes the transient; it cannot fix a 2-hour island with no generation. BWRX-300 stays last at every size in both architectures.

5. **Black start (S4) sets the useful campus size for NuScale.**
   - Catalogue: NuScale clears S4 only at 6 halls (15 of 27 configurations). From 7 halls up, S4 trips stage 1 in all 27.
   - With the 50 MW inverter and a fast layer, S4 passes at 6 and 7 halls but not at 8 or above.
   - That makes **7 halls (219 MW, 71 % of rating) the largest NuScale campus with zero failed scenarios** in either architecture.

6. **11 halls is past every reactor's useful range.**
   - **Catalogue A mean:** Natrium (63.27) passes NuScale (61.11) for the first time. NuScale fails S1 in 24 of 27 configurations and S7a in 16.
   - **Best scores:** the best configuration at 11 halls scores 69.4 in A and 63.6 in B, the lowest of any size.

7. **The fast layer still barely moves the catalogue, but it decides pass/fail once an inverter is present.** Within the grid-forming option, the four fast-layer choices differ by up to **52 points on S7a** (Natrium at 8 halls: 28.4 against 58.4). That is the difference between a stage-1 trip and none.

## 5 · What this does to open questions

- **G-q4, the campus size to carry into the design.** It now has a measured answer per reactor and architecture:
  - **NuScale: 7 halls** (zero fails in A and B; 79.8 in A / 78.5 in B with the 50 MW inverter and a flywheel).
  - **Natrium, A: 6–9 halls** with zero fails (78.4–81.6). Natrium at 9 halls is the largest zero-fail campus of any reactor: 281 MW, 81 % of its 345 MWe.
  - **At the 8-hall record size, NuScale fails S4 in every configuration**, with or without the inverter. Natrium passes all eight in A only with the inverter plus both fast layers.
  - This is for Nathan to decide; see the questions in the chat.
- **G4 economics.** The G4 points assumed the minimum inverter with no fast layer. Two corrections are needed:
  - add the 42.5–66.5 MW fast layer for the zero-fail designs;
  - for NuScale at 10–11 halls, add the energy needed above the rating.
- **G2 finding 1 ("no fast layer needed")** holds only on G2's fixed load basis. It is revised to: *needed in the scenario of record for Natrium (6–9 halls) and NuScale (6–7 halls)*.

## 6 · What was not run

- **Inverters larger than the G2 minimum.** Every grid-forming run used the minimum for its point. Whether a larger inverter with no fast layer beats "minimum + flywheel" (finding 2), and how much energy NuScale needs above its rating (finding 3), are not answered by this run.
- **The run that would answer it:** the grid-forming option at 1.25× and 1.5× the minimum, plus an energy-sized battery for NuScale at 10–11 halls. That is 3 reactors × 4 fast choices × 15 scenarios × 6 sizes per inverter step, about 1,080 runs per step at ~1.4 runs/min, so about 13 h per step on 2 cores.

## 7 · Files

| File | What |
|---|---|
| `full/runs_{A,B}_h{7,9,11}` | catalogue at 7, 9, 11 halls (3,645 runs) |
| `full/runs_{A,B}_h{6..11}_gfm` | grid-forming option (1,080 runs) |
| `Track G/g5_ladder_{a,b}.json`, `g5_fast_{a,b}.json`, `g5_minima.json` | the three new minima |
| `Track G/g5_rows_device.json`, `g5_rows_cloud.json` | compact rows, all 8,370 runs |
| `Track G/g5_results.json` | rankings, best per reactor, fail matrix |
| `andes_v13.py`, `v13_full_pipeline.py`, `run_v13_regression.py`, `g5_gfm.py` | grid-forming switch, regression check 27 and the driver (see `G5_full_run_plan.md`) |
