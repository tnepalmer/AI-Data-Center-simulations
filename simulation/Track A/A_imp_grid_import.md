# A-imp — Architecture A imports while grid-tied (15 Oct 2026)

## Decision

Nathan, 15 Oct 2026: in architecture A, while grid-tied, a dispatch shortfall is covered by grid import instead of being counted as unmet load. The decision was prompted by C-1 (`C1_andes_window_fix.md`): once frequency correctly reads 60.00 Hz while the tie is closed, the dispatch layer's missing import showed up as unmet load.

## What was wrong

- The dispatch layer had **no grid import**. While grid-tied, SMR + storage below load was counted as **unmet**.
- Meanwhile the power flow already balanced it on the grid slack, and C-1 already holds frequency at 60.00 Hz there.
- Import existed only in S7b's adequacy layer.
- Before C-1, the false frequency dip shed load through the dispatch UFLS and hid part of the gap.

## The change

Switch `smr_bess_sim_v13.DISPATCH_GRID_IMPORT` (env var `DISPATCH_GRID_IMPORT`). **Default OFF pending Nathan's go-ahead to re-sweep.**

- Grid-tied means the scenario is not islanded and `CB_GRID` is closed, the same condition C-1 uses.
- While grid-tied, the shortfall is recorded as `grid_import_mw` and unmet is zero.
- **No tie rating exists anywhere in the model**, so the import is the shortfall itself. Track D bills firm service on the full facility MW.
- Architecture B is never tied and cannot move.
- The `grid_import_mw` series exists only when the switch is on, so switched-off records are byte-identical.
- `generate_dashboard_v13` carries the series into the dashboard data when it is present.
- Reference copies: `smr_bess_sim_v13_pre_A_import_reference.py`, `generate_dashboard_v13_pre_A_import_reference.py`.

## Proof on a sample (switch off vs on, against the stored records)

Combos 1, 28, 55 (one per reactor), every scenario:

| Set | Off reproduces stored | On vs off |
|---|---|---|
| 8 halls, A (`full/runs`) | 24/24 exact | 3 scores +0.1, no verdict |
| 11 halls, A (`full/runs_A_h11`) | 21/24 exact; 3 differ in `andes_relay` metadata only (below) | 2 scores move: Natrium S7a **9.6 → 28.0** (147 MW imported between scram and island), NuScale S1 +0.1 |
| 11 halls, B (`full/runs_B_h11`, control) | 21/21 exact | **0 moved**, as designed |

- BWRX-300 S7a/S7b import up to 287 MW but stay at 0: the island collapses (A5.3).
- **Minor pre-existing finding, unrelated to import.** An S2 run's `andes_relay` record has `collapsed` and `delays_s` when its transient was computed fresh, and lacks them when it came from the cache. Scores are unaffected.

## Prediction for a re-sweep

Exact apart from rounding, from the stored records. Import changes only unmet at grid-tied steps, and unmet does not feed back into the dispatch, so each record's new score is its old score plus the change in the three unmet terms (`pa_avg`, `pa_peak`, `pa_dur`), with the CB penalty and collapse rule re-applied.

The predictor matched the 48 architecture-A proof runs in 43 cases. The 5 misses are all rounding: stored scores are rounded to 0.1, and one score sits on 75.0.

| | Count |
|---|---|
| Architecture A records | 5,112 (architecture B: 3,906, cannot move) |
| Scores rising by ≥ 0.1 | **171**, none fall |
| Verdicts certain to change | **8**: 6 FAIL → DEGRADED (A, 11 halls), 2 DEGRADED → PASS (A, 9-hall grid-forming) |
| Verdicts within 0.05 of a threshold | 3 (DEGRADED → PASS, could go either way) |
| 8-hall sweep of record | effectively unchanged: 1 borderline verdict |

- By scenario: S1 57, S7a 57, S4 22, S3 20, S6 15.
- Concentrated at 10–11 halls, where the campus exceeds the reactor rating, and in the grid-forming stores.
- Largest: Natrium S7a at 10–11 halls, +17.7 to +18.4.
- On top of these, sub-0.1 MW unmet disappears in many runs. It shows as +0.1 in about 6 % of runs (3/48 in the sample).

## Regression

With `DISPATCH_GRID_IMPORT=1`: **28/28 PASS, no state leaks** (`logs/regression_v13_20261015_Aimport_on.log`). The results are identical, line for line, to the post-C-1 baseline (`logs/regression_v13_20261015_C1_resweep.log`).

## Re-sweep (15 Oct 2026, 21:08–23:02 EDT)

Nathan approved; the switch defaults ON from 15 Oct. The 13 architecture-A stores were renamed whole to `full/<store>_pre_Aimp_20261015` (nothing deleted) and re-run from empty.

- **5,112 records, 0 errors, 114 min.** Logs: `logs/sweep_aimp_20261015_*.log`.

**Outcome against the prediction:**

| | Predicted | Actual |
|---|---|---|
| Scores rising by ≥ 0.1 | 171 certain, plus a rounding-level +0.1 in some others | **491**, all up, **none fell** |
| Verdicts | 8 certain + 3 borderline | **exactly the 8**: 6 FAIL → DEGRADED (A, 11 halls), 2 DEGRADED → PASS (A, 9-hall grid-forming). None of the 3 borderline cases flipped |
| Records matching the predicted score (±0.1) and verdict | — | **5,109 / 5,112**; the 3 others are the borderline cases |

- The rounding-level moves (320) were more common than the 6 % sample estimate.
- **Grid import now recorded** across architecture-A records: 21,740 MWh, which the published model counted as unmet.

**Conclusions** (all 8,370 Track G runs):

- Verdicts 3,864 PASS / 2,047 DEGRADED / 2,459 FAIL → **3,866 / 2,051 / 2,453**.
- Zero-fail configurations **51 → 51**.
- The best design at every size is unchanged. Only 11 halls in A moves: NuScale 71.28 → 71.29.
- 8-hall sweep of record: top configuration unchanged at **75.7**.

**Rebuilt:**

- All dashboards (`*_pre_Aimp.html` kept): full, islanded, combined, `_h6` … `_h11`, each with `_STANDALONE`, and the Track G sizing page.
- Both CSVs (`*_pre_Aimp.csv`).
- `Track G/g5_rows_*`, `g5_results`, `g5_econ`, `Conclusions/conclusions_stats.json` (previous: `Track G/pre_Aimp_20261015/`).
- The record page's campus bar, with a line stating A-imp.
- `grid_import_mw` is present in every architecture-A record on the dashboards and absent from B, as designed.

**Regression after the re-sweep: 28/28 PASS, no state leaks** (`logs/regression_v13_20261015_Aimp_resweep.log`).

## Re-sweep scope (written before it ran)

The 13 architecture-A stores only: `full/runs`, `runs_A`, `runs_A_h{6,7,9,10,11}`, `runs_A_h{6..11}_gfm`. That is 5,112 records, with ANDES windows cached. Then the dashboards, CSVs, Track G rankings and Conclusions are rebuilt.

A re-sweep rather than a re-score, because the records also need the new `grid_import_mw` series.
