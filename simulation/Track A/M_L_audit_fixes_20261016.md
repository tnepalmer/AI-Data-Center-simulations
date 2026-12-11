# Code audit Medium and Low findings: fixed 16 Oct 2026

Findings: `Claude outputs/code_audit_V13_2026-10-14.md`. This closes the audit. The Critical (C-1) was fixed on 15 Oct and the Highs on 16 Oct (`H_audit_fixes_20261016.md`); M-8 was resolved by A1.9-d.

**No published number moves.** That is proved below. The only change to stored records is the text of one score line item (M-2).

Each edited file has a reference copy named `*_pre_M_reference.py`.

| Finding | Status |
|---|---|
| M-1 UV relay examined only the first sag | **Fixed**; no stored window moves |
| M-2 "800 VDC" labels on the 480 VAC bus | **Fixed** in code, all pages and 7,821 stored line items (text only) |
| M-3 completeness narrated; errored runs dropped out of means | **Fixed**: refused, not printed |
| M-4 drivers did not guard their environment | **Fixed**: one guard in every sweep driver; records carry `run_config` |
| M-5 `generate_dashboard_v13.py` run alone used the v10 engine | **Fixed**: refuses |
| M-6 CSVs had no architecture / campus / tie columns; fixed names | **Fixed** |
| M-7 two UFLS models | **Guarded**; the reconciliation itself stays open with A4-d (a modelling decision, not a code fix) |
| L-1 … L-14 | L-2 **measured, left as published** (moving it is a re-sweep decision); L-14 partly; the rest **fixed** |

## Medium

### M-1: the GPU undervoltage element scans every sag (`andes_v13._scan_relay_events`)

- **Before:** only the first sub-0.70 pu run of samples was examined. If that run was shorter than 0.5 s, a later sustained sag never tripped.
- **Now:** UV and UFLS share one run-scanner, `_first_sustained`, which looks at every run.
- **No stored window moves.**
  - Old and new scans agree on all 3,151 cached ANDES traces: 6,302 comparisons, made both from an empty event list and from each trace's stored events.
  - Only 6 of the 2,359 converged relay-loop windows sag below 0.70 pu at all, and each sags once.
  - Earlier relay iterations are covered by causality. Each iteration's trace equals the final trace up to the next admitted event. The final trace has no sustained sag, so no earlier iteration can find one either.
  - The fresh-window proof below recomputed relay-loop windows from scratch, and they came out bit-identical to the cache.
- **Cache:** `ACACHE_MODEL_REV` is not bumped. The change is proved to alter no cached window, and a bump would only recompute identical answers.

### M-2: the GPU bus is labelled 480 VAC

- **Scorer line item:** `"  GPU bus 800VDC"` with `"v_gpu = X pu (v×800 V)"` is now `"  GPU bus 480VAC"` with `"v_gpu = X pu"`. The volts were wrong for a 480 VAC bus. The score is computed in pu and is unchanged.
- **Console report:** ×480.
- **Dashboard:** the header chip, the fast-ESS control, the one-line diagram, the load-chart legend, and the detail table (×480 V).
- **Docstrings:** the bus tables in `smr_bess_sim_v13` and `andes_base_v13` are corrected.
  - b8 is 0.48 kV, 480 VAC.
  - b4/b5 are 34.5 kV (MV_KV). That was another stale copy of the 13.8 kV label class; this is the eleventh instance.
  - The "97 % rectifier" paragraph now says no conversion is modelled (A1.9-d).
  - Comments recording that 800 VDC was *rejected* (A2.4-a) are kept.
- **Stored records, text only:**
  - The GPU-bus item was rewritten in 7,821 of the 9,018 live records (the other 1,197 are S7b, scored on adequacy, which has no voltage item).
  - Each file was changed byte-for-byte in that item only, and verified to parse to the original record with exactly that rewrite.
  - The old text of every change is in `logs/m2_line_item_manifest_20261016.json`.
  - The archived `full/runs_B_INVALID_island_min_bug_20260927` was not touched.

### M-3: incomplete grids are refused

- **`build_rankings`** refuses:
  - combos ranked on different scenario sets (a run that errored is absent, and its combo used to be ranked on 7 scenarios beside combos ranked on 8);
  - a scenario repeated within a combo;
  - a scenario tag outside `SCENARIO_WEIGHTS` (this was a printed WARNING that applied weight 1.0).
- **`export_csvs_v13`** refuses an incomplete grid (this was a printed NOTE).
- **`generate_dashboard_v13.run_all`** raises after the batch if any run errored. It used to rank what was left.
- **Sweep drivers** (`run_v13_full`, `run_v13_arch`, `g3_catalogue`, `g5_gfm`) count errors and exit 1 if there were any. `run_v13_full` used to exit 0 and printed no count.

### M-4: the drivers guard their environment

`arch_v13.published_config_guard` runs at import in each of the four drivers, in the parent and in every worker. It refuses to run under any of these:

- the wrong campus size: `run_v13_full`/`run_v13_arch` need 8 halls, and `g3_catalogue` needs anything but 8;
- pandapower or ANDES missing;
- `S7B_TIE_REGION` other than ERCOT;
- `A4E=0`;
- the pre-C-1 or pre-A-imp switches;
- `ACACHE_LOAD_DECIMALS` other than 0;
- `TRACE_NPTS` other than 300;
- a physics fingerprint other than the published one.

`run_v13_full` also refuses `ARCHITECTURE=B`.

Every record these drivers write now carries `run_config` (fingerprint, campus size, tie region, the switches). Existing records do not carry it. `store_integrity` checks their conditions from their contents instead, and the field arrives with the next re-sweep.

Records are written atomically (temp file + `os.replace`). A worker killed mid-write used to leave a truncated JSON that resume counted as done.

### M-5: the dashboard generator cannot run on the v10 engine

`generate_dashboard_v13.main()` imports the v13 pipeline first. It refuses to run the batch unless `andes_frequency_pass` is the v12 pass.

### M-6: the CSVs state their conditions

- **Results CSV:** `architecture`, `campus_halls` and `s7b_tie_region` are appended. The legacy columns keep their order.
- **Rankings CSV:** `architecture` and `campus_halls` are appended.
- **One file, one condition:** a file holds one architecture and one campus size, or nothing is written.
- **Names follow the store:**
  - `full/runs` still writes `batch_v13_full_*.csv`;
  - `--runs full/runs_B` writes `batch_v13_runs_B_*.csv`, so it can no longer overwrite the sweep-of-record CSVs.

### M-7: the two UFLS models are guarded, not reconciled

**The models:**
- ANDES sheds 10 % then a further 15 % of total load, on the bus-8 island frequency.
- Dispatch sheds 7 %/14 % of the GPU tier, on the droop frequency.

**Already documented:** the two models are recorded as A4-e reconciliation / A4-f open.

**Unifying them changes results.** It is taken with A4-d as planned and is not an audit fix.

**What is fixed:** the new check `ufls_pickup_sync` asserts that:
- the 59.3/58.5 Hz pickups are equal in all four places;
- the scorer and the dashboard chart read those constants (L-5);
- both shed sizes are at their published values, so a change to either model is caught.

## Low

| | Fix |
|---|---|
| L-1 | `arch_v13.NOT_APPLICABLE` is keyed on the scenario tag (`"S2"`) through `smr_bess_sim_v13.scenario_tag`. The docstring now says `reconnect_min` is left in arm-B S7a and suppressed by `detect_events`. |
| L-2 | **Measured, left as published** (below). Switch `ACACHE_LOAD_DECIMALS` (default 0 = published whole-MW key). |
| L-3 | `GFM_OVERCURRENT` is charged at the time of the peak (`GFM_LAST["t_peak_s"]`), not `t[0]`. No stored record has the event. |
| L-4 | Deleted `andes_v13.TES_RATED_MWH = 1000` (dead; contradicted the sourced 852.5 MWh). Commented that `SLOW/FAST_BESS_RATED_MWH` are not read by the physics. `DASHBOARD_VERSION` is now "v13" (only the console banner read it). `full_campus_mw` was already fixed by A1.9. |
| L-5 | The scorer reads `FREQ_UFLS_S1` and the new `FREQ_SCORE_*` bounds. The spans are literal 0.7/0.3 and asserted against the thresholds, so the arithmetic is bit-identical (60.0 − 59.3 is 0.7000000000000028). The dashboard's frequency chart draws its threshold lines from the model's constants. |
| L-6 | `GFM_LAST` is cleared at the start of every computed window. |
| L-7 | `_unblock_reeca1_charging` no longer swallows exceptions. |
| L-8 | The output directory no longer switches silently to `/mnt/user-data/outputs`. Set `V13_OUTPUT_DIR` to redirect it. |
| L-9 | The six profile builders draw from their own `RandomState(seed)`, not the global generator. Profiles are bit-identical to the reference copy in either call order, even with the global state disturbed between calls. |
| L-10 | `f2a_prove_offpath.py` imports the byte copy at `Track F/andes_v13_pre_f2a_reference.py`. It differs from `andes_v13.py.bak_F2a_20260924` in two comment paths only. Re-run today: **PASS** (384 argument combinations identical; layer 2 bit-identical; `logs/f2a_prove_offpath_20261016_L10.log`). |
| L-11 | `_smr_key` raises on an unrecognised reactor instead of returning Natrium. |
| L-12 | The relay delay test's ±1-step resolution (33 ms at the sweep step) is stated at `_first_sustained`. |
| L-13 | The detail table has a Protection row. On S7b it reads "relay trip in the shared S7 transient: not scored (adequacy basis, no CB penalty, O-3)", so a trip beside a PASS is explained (210 of the 1,197 live S7b records). |
| L-14 | **Fixed:** `_conv` now lives once, in `arch_v13` (it was in five drivers; `safe_run_name` was unified by H-4). **Left as is:** the reference copies stay at the root, because the rule-2 proofs import them by bare name. The unused imports in `generate_dashboard_v13` are its re-export surface, which other modules read as `dash.<name>`. |

### Physics fingerprint

- **The change:** deleting `TES_RATED_MWH` changes the fingerprint's input. At the same time, `andes_dyn.QUIET` (a logging flag) was excluded.
- **No physics changed:** adding `TES_RATED_MWH` back to today's items reproduces the old fingerprint `bcaa7b26e1` exactly.
- **New value:** `PUBLISHED_PHYSICS_FP` is now `232108d7cd` (95 constants). The H note's "98" counted `ACACHE_MODEL_REV`; the true count then was 97.
- **Cache:** every cache key is unchanged.

### L-2: load rounding in the cache key (measured, not changed)

The window key rounds the four pre-event loads to whole MW. So two runs whose loads differ by less than 0.5 MW share one window, and which run computes it depends on the parallel schedule.

**Measurement.** 45 runs were re-run with every ANDES window recomputed on its own loads to 0.1 MW (`ACACHE_LOAD_DECIMALS=1`, private temp caches, published cache untouched):
- 8 halls A: 24 runs;
- 11 halls B: 21 runs.

The keys did change; a window key sampled from the 11-hall run was `bwrx300_s7_117_24_274.9_27.5_23.5_0.4_none_h11`. The 8-hall run used the same setting, but its keys were not logged.

| Set | Runs | Scores moved ≥ 0.1 | Verdicts changed | Largest f_min change |
|---|---|---|---|---|
| 8 halls A | 24 | 0 | 0 | below stored precision |
| 11 halls B | 21 | 0 | 0 | below stored precision |

**Result:** the rounding is immaterial at published precision. The fresh-window proof shows the whole-MW recomputation is bit-identical to the cache, so this measures the rounding alone.

**Decision:** the key is left as published. Removing it means recomputing every window and re-sweeping 9,018 records, for no visible change.

Logs: `logs/l2_load_rounding_measure_20261016_h8A.log`, `_h11B.log`.

## Proof: no published number moves

| Proof | Result |
|---|---|
| Record re-runs, cached ANDES windows | **69/69 identical** to the stored record. The only differences are the new `run_config` and the M-2 line-item text, which matches the stored record exactly after the rewrite. Sets: 8 halls A (24), 11 halls B (21), 8-hall grid-forming A (24). |
| Record re-runs, every ANDES window recomputed in a private cache | **69/69 identical**. The 60 recomputed windows are **bit-identical** to the published cache, including relay-loop, REECA1 and grid-forming windows, so M-1, L-3, L-6, L-7 and L-9 executed (`logs/m_proof_fresh_20261016.log`). |
| M-1 scan, every cached trace | 6,302/6,302 identical |
| L-9 builders | 8 builders × 2 orders: 0 differing fields |
| Fingerprint | old value reproduced exactly from today's items plus the deleted constant |
| F2-a off-path proof (L-10) | PASS |

## Regression

**36/36 PASS, no state leaks, exit 0** (`logs/regression_v13_20261016_ML_fixes.log`, finished 17 Oct 00:05). The total is the 30 existing checks plus the six below.

**A leak the widened detector found.** The first full run (`…_leak_found.log`) also passed 36/36, but exited 1 with one `[LEAK]`. That leak was pre-existing:
- `collapse_recorded` pointed `v13_full_pipeline.ACACHE` at its temp cache and never put it back, so every check after it ran on an empty cache.
- Results were unaffected (the windows were recomputed), but that is exactly the silent state carry-over the detector exists for.
- It now restores the path in `finally`. The re-run is clean.

An earlier run was cut off at 14:56 when the session ended, after 7 checks (`…_interrupted.log`).

New checks:

- `uv_relay_all_sags` (M-1, L-12): synthetic traces. A short sag then a sustained one trips on the second; a sustained first sag trips on the first; short sags never trip; UFLS is unchanged.
- `gpu_bus_label_sync` (M-2): b8 is 0.48 kV, and no code or page text says 800 VDC or ×800.
- `rankings_complete` (M-3, M-6): a missing scenario, an unknown tag, an incomplete grid and a mixed-architecture store are refused. A non-record store exports under its own name, with the conditions columns.
- `driver_config_guard` (M-4, M-5): the published config is accepted. These are refused:
  - 10 halls;
  - 8 halls on a scaled driver;
  - PJM-interim;
  - `A4E=0`;
  - a moved physics constant;
  - the dashboard batch without the v13 pass.
- `ufls_pickup_sync` (M-7, L-5)
- `audit_low_guards` (L-1, L-3/L-6, L-7, L-9, L-11)

Extended checks:

- `store_integrity` also asserts no "800" GPU-bus line item, and checks `run_config` where present.
- The suite's leak detector now also snapshots the dispatch and pipeline switches: `S7B_TIE_REGION`, `UFLS_DISPATCH_SHED`, `CB_PENALTY`, `A4E`, `ACACHE` and others. This was gap 10 in the audit's suite section.

## Rebuilt

From the stored records only. Every published page and CSV was kept first as `*_pre_M`.

**Rebuilt:**
- `dashboard_v13_full`, `_islanded`, `_combined` and `_combined_h6` … `_h11`, each with `_STANDALONE` (18 pages);
- `batch_v13_full_results.csv` and `batch_v13_full_rankings.csv`;
- the customer-facing `Final Products/SMR_BESS_Dashboard_v13_STANDALONE.html`. Its builder, `build_final_dashboard.py`, was first shown to reproduce the published file byte for byte from the pre-M inputs. It was then re-run on the rebuilt 8-hall page; it now has 0 "800 VDC" and the Protection row.

The campus bar on the two 8-hall combined pages was restored as at A-imp. The rebuild was interrupted at 14:56 with h6 done, and resumed at 23:50 (`logs/rebuild_M_20261016_part1.log`, `_part2.log`).

**Checked against the backups** (`logs/m_pagecheck_20261016.log`):
- Each page differs only in the same 26 template lines: the five 480 VAC labels, the Protection row and its function, and one chart comment.
- The frequency chart's threshold lines do not appear in the diff, so the constants render the same numbers (L-5).
- Every embedded data constant is identical, except that the runs carry the H-5 top-level stamps added to the stores earlier on 16 Oct. This is the first rebuild since, so the stamps now reach the 8-hall pages: 3,888 architecture labels, 4,860 campus sizes, 648 S7b tie credits. The 6–11-hall pages' data is unchanged, because those stores carried the fields from the start.
- **No value in any record changed.**
- **CSVs:** all 37 (results) and 21 (rankings) old columns are identical, and the conditions columns are appended: A, 8 halls, ERCOT on S7b rows.

## Still open

- **M-7 reconciliation of the two UFLS models:** with A4-d.
- **L-2:** the whole-MW cache key, if the measured effect is ever to be removed (a full recompute and re-sweep).
- **A pre-existing metadata inconsistency, not from the audit.** An `andes_relay` record carries `collapsed`/`delays_s` when its window was computed fresh, and lacks them when it came from an older cache sidecar. Scores are unaffected.
