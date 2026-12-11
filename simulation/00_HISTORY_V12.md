# Current V12 — File Index
_SMR + BESS microgrid for a 250 MW AI data center — ANDES dynamic model, corrected-physics baseline_
Reorganized 2026-08-30. **v12 is the current version.** Everything v11 and earlier is in `../archives/`.

---

## 1. Core model (import these; do not run directly)

| File | Role | Status |
|---|---|---|
| `andes_v12.py` | **CURRENT physics model.** 9-bus microgrid builder, VMAX-capped SCRAM, REGCA1+REECA1+REPCA1 storage w/ real under-frequency droop, corrected machine bases, TDS convergence gating, UFLS/UV relays in-loop. | v12 — authoritative |
| `v12_full_pipeline.py` | Full 567-run pipeline: pandapower dispatch (v10 layer) driven by per-run v12 ANDES dynamics, with `acache/` memoization. Pre-event load snapshot + worst-deviation envelope fixes live here. | v12 — authoritative |
| `andes_v10.py` | **Inherited dependency** (copied from archived `version 10`). SMR catalogue, load profiles, `extract_metrics`, `detect_events`, island/disturbance helpers. `andes_v12` imports it. Physics superseded by v12 — use only through v12. | inherited, required |
| `smr_bess_sim_v10.py` | **Inherited dependency.** Slow/fast dispatch + pandapower power flow layer used by the full pipeline. | inherited, required |
| `generate_dashboard_v10.py` | **Inherited dependency.** HTML dashboard generator driven by `v12_full_pipeline`. | inherited, required |
| `andes_v11.py` | **Inherited dependency.** Needed only by `verify_findings.py` / `make_v12_plots.py` to reproduce the v11-broken-vs-v12-fixed comparison. | inherited, evidence only |
| `cooling_model.py` | Thermal/PUE side model (v11 era, unchanged in v12). | inherited, optional |

## 2. Runnable scripts

| Script | What it produces | Output files |
|---|---|---|
| `run_v12_batch.py` | 54-case sizing sweep (3 SMRs x 9 BESS combos x {S2, S7}) | `batch_v12_results.csv`, `batch_v12_rankings.csv` |
| `run_v12_full.py` | Full 567-run sweep, resume-capable, parallel (`WORKERS`, `T_BUDGET` env vars) | `full/runs/`, `batch_v12_full_results.csv`, `batch_v12_full_rankings.csv` |
| `gen_full_dash.py` | Renders the configuration explorer from `full/runs/` (combo count now auto-discovered, was hard-coded to 63) | `full/scenario_dashboard_v12.html` |
| `run_v12_cct.py` | S8 critical-clearing-time sweep, fault at bus 4, islanded vs grid-tied | `cct_results.csv` |
| `run_v12_n1.py` | Bridge N-1: S7 SCRAM with one storage asset out at a time, relays in-loop | `n1_relay_results.csv`, `n1_results.csv` (no-relay variant) |
| `run_v12_regression.py` | **Gate for any v13 change.** 8 falsification checks (storage_null, scram_cap, sizing_sense, wscc_anchor, sfr_anchor, cb_grid_island, breaker_falsification, metric_budgets), all PASS at v12. ~4 min | console PASS/FAIL |
| `validate_sfr.py` | Validation anchor 2: closed-form ROCOF / droop settling cross-check | `validation_sfr.csv` |
| `validate_wscc9.py` | Validation anchor 1: Anderson & Fouad WSCC 9-bus benchmark (~85 deg first swing) | `validation_wscc9.txt` |
| `verify_findings.py` | Null tests proving the v11 review findings on v11 as-is | `v11_null_test_evidence.txt` |
| `make_v12_plots.py` | Figure: v11 (broken) vs v12 (fixed), Natrium S7 @150/75 | `V12_validation_natrium_s7.png`, `V12_s8_fault_cct.png` |
| `make_validation_dashboard.py` | Renders the credibility / design-cliff dashboard | `validation_dashboard_v12.html` |
| `make_v12_report.py` | Text summary of batch + targeted studies | console / report text |

**Typical order:** `run_v12_regression` → `run_v12_batch` → `run_v12_full` → `gen_full_dash` → targeted studies (`run_v12_cct`, `run_v12_n1`, `validate_*`) → `make_validation_dashboard`.

## 3. Deliverables

- `dashboard_v12_full.html` — 567-run / 81-combo configuration explorer (38 MB; share the `_STANDALONE` copy — the CDN-linked one renders no plots offline)
- `validation_dashboard_v12.html` — credibility / design-cliff story: regression suite, WSCC + SFR anchors, S8/CCT, N-1, turbine trip, reconnection finding. Targeted studies stay OUT of the full dashboard by design.
- `project_map_v12.html` — project map (refreshed 2026-08-31; now carries a **Status & next** tab with track state vs the Rev C program plan)
- `TRADE_STUDY_fast_layer.md` — fast-layer decision write-up; recommendation flywheel-only 42.5 MW, plus the design-axis dominance result
- `README_V12.md` — v12 technical narrative (what changed vs v11 and why)

## 4. Results data
`batch_v12_*.csv`, `cct_results.csv`, `n1_*.csv`, `s7t_turbine_trip.csv`, `validation_*.csv/.txt`, `v11_null_test_evidence.txt`.

## 5. Changing a dashboard WITHOUT re-running the simulation

Both dashboards are self-contained: `generate_dashboard_v10.generate_html()` inlines the entire
result set as JS consts (`runs`, `combos`, `scenarios`, `rankings`, `summary`, `*Options`).
The simulation output is therefore recoverable from the HTML itself.

| Kind of change | Re-simulate? | How |
|---|---|---|
| Styling, layout, labels, plot config, JS behaviour, new derived chart from data already recorded | **No — seconds** | edit `generate_dashboard_v10.generate_html()`, then `python rebuild_dashboard_v12.py` |
| Scoring / rankings / summary formula | **No** | edit `build_rankings` / `build_summary`, then `python rebuild_dashboard_v12.py --rescore` |
| Validation dashboard (regression table, anchors, CCT, N-1, turbine trip) | **No** | edit `make_validation_dashboard.py`, rerun it — it reads only CSV/PNG/TXT |
| New plotted signal that was never recorded, new scenario, new sizing point, new SMR, changed relay settings, any physics change | **Yes** | `run_v12_full.py` (then `gen_full_dash.py`) |

Rule of thumb: if the number you want to show is already inside `runs[...]` (180-point series for
load, GPU/cooling/BOP/SMR/ESS power, frequency, bus voltages, line loading, ESS SoC per bank, plus
breaker status, transformer loading and the 16-metric scoring dict), it is a re-render, not a re-run.

Round-trip is verified byte-exact: re-rendering reproduced the embedded data blocks identically
(only difference = the 7 version placeholders substituted, -112 bytes).

| Helper | Role |
|---|---|
| `rebuild_dashboard_v12.py` | Re-renders the full dashboard with no simulation. Default recovers data from `dashboard_v12_full.html`; `--from-runs` loads `full/runs/*.json` and re-scores (use after a backfill); `--rescore`, `--out`, `--emit-runs`. Also applies `FAST_RENAME` and substitutes the version placeholder. |
| `recover_regression_results.py` | One-off: rebuilt `regression_results.txt` from the validation dashboard (the console capture was never saved). Going forward: `python run_v12_regression.py \| tee regression_results.txt`. |

## 6. Notes from the reorg (2026-08-30)
- `version 10/` and `v11_complete/` moved to `../archives/`. The four modules v12 imports from them were **copied into this folder** so it is self-contained. The legacy `sys.path` entries pointing at `../version 10` and `../v11_complete` are now dead but harmless — the local copies resolve first.
- `v12_full_pipeline.py` referenced an unbound name `HERE` (pre-existing bug, would raise `NameError` on import). Fixed with `HERE = _HERE_`; original saved as `v12_full_pipeline.py.bak`.
- ANDES / pandapower are not installed in the desktop sandbox, so simulation scripts were import-checked only. The two dashboard re-renders WERE executed there successfully (they need neither).
- Fixed: the shipped `dashboard_v12_full.html` displayed a literal `{DASHBOARD_VERSION}` in 7 places (browser tab title, H1, footer, exported CSV filenames) — `generate_dashboard_v10.py` puts that placeholder in a non-f-string block. `rebuild_dashboard_v12.py` substitutes `v12` after render; the inherited v10 module is left untouched.
- Fixed: `make_validation_dashboard.py` crashed on a missing `regression_results.txt`; recovered and re-rendered.
- `full/runs/*.json` (441 files) regenerated from the dashboard, so `gen_full_dash.py` works again.

## 7. Backfill of combos 64–81 (2026-08-30)

The dashboard shipped with **63 of 81 combos**. The missing 18 were exactly
*Natrium × {flywheel, supercapacitor+flywheel} × all 9 slow-ESS* — combos 64–81, i.e. the
tail of the enumeration order, so the relays-in-loop sweep was simply truncated, and
`gen_full_dash.py` had `range(63)` hard-coded to make it load.

`batch_v12_full_results.csv` (567 rows) could NOT fill the gap: it carries 11 summary columns
and no time series, and its S7 physics is the superseded pre-relay model (its S7 nadirs run
58.31–58.92 Hz vs 58.99–59.25 Hz with relays in-loop). Mixing it in would have put 18 combos on
old physics beside 63 on new.

The 126 missing runs were therefore re-run on the current pipeline (ANDES 1.10.1, pandapower).
Reproducibility was checked first by re-running combo 63: load, bus voltage and line loading
matched the stored records to 4 decimals, S2 and S7 frequency matched exactly, and scores
agreed within 0.1 on a 100-point scale.

Result: **567 runs / 81 combos, 344 PASS / 194 DEGRADED / 29 FAIL.** Backfilled S7 nadirs
59.090–59.182 Hz, inside the existing band. Zero run errors.

**Engineering finding this exposed:** at the top of the table the fast layer is score-neutral —
Natrium + Megapack scores 80.7 with supercapacitor-only (24 MW) and 80.7 with flywheel-only
(42.5 MW), while running *both* (66.5 MW) scores slightly lower at 80.5. The previous dashboard
could not show this because every Natrium flywheel combo was missing. Worth a trade-study
paragraph: the fast layer appears sized past the point of diminishing return.

## 8. Fast-ESS labels
Abbreviations replaced with the actual hardware (2026-08-30):

| was | now | what it is |
|---|---|---|
| SC only | Skeleton SkelGrid supercapacitor 24 MW | Skeleton SkelGrid 2.0, 8 cabinets × 3 MW / 0.578 MWh, <1 ms, 97% RTE |
| HD only | Active Power CleanSource flywheel 42.5 MW | Active Power CleanSource HD flywheel UPS, 9 groups × 7 units × 0.675 MW, 50 ms, 98% RTE |
| SC+HD | Supercapacitor + flywheel 66.5 MW | both of the above |

`FAST_LABELS` in `generate_dashboard_v10.py` drives all future runs; `FAST_RENAME` in
`rebuild_dashboard_v12.py` rewrites the strings already baked into stored records.

## 9. One-line diagram + rankings fixes (2026-08-30)

All four are render-layer changes in `generate_dashboard_v10.py`, applied with
`python rebuild_dashboard_v12.py --from-runs`. No simulation was re-run.

1. **Rankings header** — `Rankings — all 63 combos` was hard-coded. Now a
   `#rankCount` span filled from `rankings.length`; reads 81 and follows the data.
2. **b1 SMR ↔ b2 substation** — the SMR feeder was drawn `x2="460"` while b2's right
   edge is at `x=398`, leaving a 62 px gap. Extended to 398 and given an id
   (`d-line-T1b`) so it recolours with CB_T1. Also moved the SMR MW readout clear of
   the CB_T1 box, which it had been overlapping.
3. **Breaker state indication** — each CB now gets an open-contact slash and a pulsing
   red halo (`@keyframes cbPulse`), plus a one-shot flash (`cb-flash`) on the step where
   it opens. Built by `installDiagramOverlays()` from the existing rect geometry, so the
   SVG template stays hand-editable.
4. **Downstream de-energization** — `energizedBuses()` walks the network from the live
   sources each timestep. A bus stays lit if ANY path reaches it, so the second-source
   cases show correctly: SMR behind CB_T1 feeding b2 with the grid tie open, slow ESS
   back-feeding b4 through T3, fast ESS holding b8 directly. Dead buses get a dashed
   overlay + DE-ENERGIZED label and their feeder goes grey-dashed.

### Data gap this exposed — read before trusting the CB animation
Across all 567 stored runs, **no breaker ever opens**: every `breaker_status` array is
all-closed, `cb_events` is empty, `cb_tripped` is False. The overcurrent/undervoltage trip
logic in `smr_bess_sim_v10.py` (BREAKER_DEFS, v_trip / thermal_trip) has never fired.

Worse, CB_GRID stayed closed *during islanding*: `_apply_pf` opens the pandapower grid
switch (`net.switch.closed = not is_islanded`) but that was never written back into the
recorded `breaker_status`, so the stored data contradicted the network being solved.

Two fixes applied:
- **Source**: `smr_bess_sim_v10.py` now overlays `CB_GRID = closed and not is_islanded`
  on the per-step snapshot, so future runs record it. A trip-opened CB_GRID still wins.
- **Renderer**: `cbStates()` derives CB_GRID from the recorded `island_min` /
  `reconnect_min` whenever the stored trace never opens — equivalent information, so
  today's dashboard is correct with no re-run. **Recorded openings always take priority.**

With current data the only breaker that ever moves is the grid tie (S2, S7), and no bus
ever goes dark, because the SMR is always still producing when the tie opens — physically
correct for these scenarios. The de-energization logic was therefore verified by forcing
CB_T2 + CB_T4 open in the browser: b6 Cooling went DE-ENERGIZED as expected, while b4 stayed
live on the ESS back-feed and b8 on the fast ESS — the second-source rule firing correctly.

**Still open for v13:** the per-breaker trip logic has never actually tripped in 567 runs.
Either the dispatch layer never drives a bus below `v_trip` / a transformer past
`thermal_trip`, or the arming logic is suppressing it. Worth a deliberate falsification
test (force a bus low, confirm the breaker opens and the event lands in `cb_events`) before
claiming protection coordination is modelled at the dispatch layer.

## 10. v13 protection work — items 2 and 4 (2026-08-30)

Scoped against the Rev C program plan (168 h of ~175 allocated, 7 h slack). Items 1 and 3
from the v13 protection proposal — the report scope statement and the ITIC/SEMI F47 sag
probe — were NOT done today; item 3 is a W9-gate decision once traces exist.

### Item 2 — sub-second ANDES trace persistence  (`v12_full_pipeline.py`)
`_decimate_trace()` keeps 300 points of the real TDS trace (t, frequency, all 9 bus
voltages) on every run, stored as `run["andes_trace"]`.

*Peak-preserving decimation*: each output bin keeps the sample furthest from nominal
(60 Hz / 1.0 pu), independently per series, so **nadir and sag DEPTH are exact**. What is
approximated is **duration** — resolved only to the bin width (~0.2 s at 300 points over a
70 s window, native step 1/60 s). Adequate to flag an ITIC / SEMI F47 excursion and
conservative about its length; it cannot resolve a 20 ms notch. Say so before quoting
durations from it.

Cost: ~28 KB/run on disk (64 → 92 KB). `generate_html` trims the embed to frequency, the
GPU bus and the worst bus (~8 KB/run), so the page grows ~4.5 MB, not ~16 MB.

**This must land before the Track C production sweep at W5.** The traces only populate on
runs executed after this change; doing it afterwards costs a full re-run instead of nothing.
The 567 runs currently on disk have no traces, and the panel hides itself for them.

New dashboard panel *Sub-second transient — ANDES window*, on a real seconds axis. This
retires the positional bug where the nadir rendered at minute 0: verified on a re-run of
combo 70 S7, nadir **59.090 Hz at t = 13.1 s**, 3.1 s after the SCRAM at t = 10 s — the
enveloped 60-s series had exactly three distinct values and put that nadir in bin 0.

First evidence on the sag question, one run only: worst bus voltage anywhere in the
transient is **0.9923 pu**, GPU bus 0.9933 pu — far above the ~0.9 pu region where ITIC /
SEMI F47 becomes a concern. If that holds across the W5 sweep, the sag question closes with
a paragraph rather than a study.

### Item 4 — two regression checks  (`run_v12_regression.py`, now 7 checks, all PASS)
| check | asserts |
|---|---|
| `cb_grid_island` | CB_GRID recorded OPEN > 95% of the island window and CLOSED > 95% before it. Guards today's propagation fix. Result: 100% / 100%. |
| `breaker_falsification` | Forcing b6 to 0.80 pu (CB_T4 v_trip = 0.90) opens CB_T4 **and** lands the event in `cb_events`. Result: both True. |

The second one settles the open question from section 9: the screening logic **fires
correctly when its thresholds are crossed**. Combined with the margin analysis, "no breaker
trips in 567 runs" is now demonstrably correct behaviour rather than an inert code path —
which is a defensible thing to say in a design review, and was not before.

Both skip cleanly (reported PASS/SKIPPED) where pandapower is unavailable, so the suite
still runs on a machine without it.

## 11. Full sweep regenerated with traces (2026-08-30)

All 567 runs re-executed on the current code (ANDES 1.10.1 + pandapower, cloud container,
2 workers, ~65 min, **zero errors**). This replaced a mixed dataset — 441 records
reconstructed from the June dashboard HTML plus 126 from the afternoon's backfill — with one
internally consistent set from a single environment and code version.

| | before | after |
|---|---|---|
| runs / combos | 567 / 81 (mixed provenance) | 567 / 81 (one sweep) |
| verdicts | 344 P / 194 D / 29 F | **343 P / 195 D / 29 F** |
| sub-second traces | 0 | **567 / 567** |
| CB_GRID recorded open | 0 runs (derived at render time) | **162 runs** = 81 S2 + 81 S7 |
| run records on disk | ~36 MB | 52.5 MB |
| dashboard | 33.2 MB | 38.0 MB |

One run moved PASS → DEGRADED, consistent with the ≤0.1 reproducibility delta measured on
combo 63 (S2 and S7 reproduce exactly; the non-dynamic scenarios drift in the 4th decimal).

The CB_GRID row is the sim fix landing end-to-end: the island window is now **recorded**
rather than derived, so `cbStates()` in the renderer no longer falls back — the derivation
stays only as a guard for older records.

Verified in headless Chromium against the built file: rankings header reads 81, 567/567 runs
carry an embedded trace, the transient panel renders, and on run 1 S7 the nadir sits at
**58.998 Hz at t = 14.47 s** — the value the old 60-second series parked at "minute 0".

### The result that matters — the sag question is effectively closed
Across all 567 runs, the worst bus voltage at any instant of any transient is **0.9888 pu**,
and **zero runs** take any bus below 0.90 pu. ITIC and SEMI F47 are concerned with sags well
below that. On this evidence the GPU rectifier ride-through question resolves to a paragraph
citing these numbers rather than the study proposed as v13 item 3 — worth confirming against
the standards' actual curves, but the margin is not close.

Caveat to state alongside it: depth is exact under peak-preserving decimation, **duration is
resolved only to ~0.2 s**. The conclusion rests on depth, which is the part the method
preserves exactly, so it holds.

## 12. Windows filename bug in the run store (2026-08-30)

Symptom: extracting the run-records zip on Windows failed with **0x80070057 (E_INVALIDARG)**.

Cause: scenario short names contain a colon — `"S1: AI Training Surge"` — and the filename
builder in `run_v12_full.py` sanitised only `/` and space:

```python
f"{combo_id:03d}__{sc_name}.json".replace("/", "-").replace(" ", "_")
```

which yields `001__S1:_AI_Training_Surge.json`. Windows forbids `\ / : * ? " < > |` in
filenames, so:

- a **zip** containing those names is rejected outright — that is the 0x80070057;
- **native Windows Python** does not error on `open("a:b.json","w")` — it silently creates
  an NTFS *alternate data stream* named `b.json` on a file called `a`, so the run appears to
  save and then cannot be found;
- **WSL / OneDrive** store the colon as **U+F03A**, a private-use codepoint that displays as
  ":" but is not one, so `os.path.isfile()` on the constructed name misses.

In every case the resume check `if os.path.isfile(_fp(combo_id, sc_name))` never matches, so
a resumed sweep silently re-runs work it already did. This is very likely why `full/runs`
never existed in the June `version 12` folder at all.

Fixed:
- `run_v12_full.py` gains `safe_run_name()`, stripping all nine Windows-illegal characters
  (`/` → `-`, the rest removed) and trimming trailing dots/spaces. Verified it reproduces the
  on-disk names exactly for all 7 scenarios, so resume now matches.
- `gen_full_dash.py` no longer reconstructs filenames at all — it globs `full/runs/*.json`.
  That was the same code that had `range(63)` hard-coded, so this removes both failure modes
  at once.
- All 567 existing records renamed in place. The Windows-side directory is now 567 files,
  52.5 MB, **all-ASCII and fully legal** — no colons, no private-use codepoints.

A Windows-safe archive of the run store now lives at `full/runs_v12_567_windows_safe.zip`
(567 entries, 10.3 MB, CRC-verified). Entry names were checked against the full Windows rule
set — illegal characters, non-ASCII, reserved device names (CON/PRN/AUX/NUL/COM1-9/LPT1-9)
and path length — all clean. It is a portable snapshot only; `full/runs/` is the live store.
The copy delivered before this fix carries the colon names and will never extract on Windows;
discard it.

## 13. Tile layout: Category balance retired (2026-08-30)

Nathan's call — the radar chart carried no decision value. Removed `#radarPlot` and deleted
`renderRadar()` entirely, and moved the sub-second transient into that slot beside the ESS
state-of-charge plot, so the plot area is now four consistent two-up rows:

| row | left | right |
|---|---|---|
| 1 | Generation and demand balance | Facility load breakdown |
| 2 | Frequency | Power quality |
| 3 | ESS state of charge | **Sub-second transient — ANDES window** |

The transient tile is now structurally identical to the others: bare `panel plot`, Plotly
carries the title, no extra section header. Its legend sits below the axes (baseLayout floats
legends at y=1.02, which landed on the title), the secondary voltage axis gets 62 px of right
margin so its labels are not clipped, and the inner plot is 340 px so the tile measures the
same 400 px as its neighbour — verified in-browser: both tiles 400 px tall on the same row.

When a record has no trace the tile stays in place with a short "no sub-second trace on this
record" message rather than vanishing, so the grid never goes lopsided.

## 14. Shareable copy + the ANDES badge bug (2026-08-30)

### `dashboard_v12_full_STANDALONE.html` — 42.5 MB, send this one
`dashboard_v12_full.html` loads plotly.js from a CDN, so on a reviewer's machine with no
internet (or a corporate network that blocks jsdelivr) **every plot silently fails to draw** —
the page loads, the tables and one-line diagram work, and the charts are simply absent. The
standalone copy inlines plotly.js **2.35.2**, the exact version the code targets, taken from
the `plotly==5.24.1` Python package rather than fetched blind.

Verified with every non-`file://` request aborted in headless Chromium: Plotly 2.35.2 present,
all six plots drawn, one-line diagram drawn, heatmap drawn (it is HTML/CSS, not Plotly), 81
ranking rows, **no JS errors**. The only outbound request the page still attempts is the
Google Fonts stylesheet, which fails to a system sans stack with no layout damage.

`full/dashboard_v12_STANDALONE.zip` (10.4 MB) is the same file zipped, for email.
Regenerate the standalone after any dashboard rebuild — it is a copy, not a live view.

### Bug this surfaced: every run claimed "ANDES: droop fallback"
`renderAndesBadge()` and the detail table read `metrics.andes_validated`, but nothing ever
wrote it there. `v12_frequency_pass` sets `andes_validated` on the **sim result**, while the
score dict is built separately by `score_result_weighted()` — so the key was absent on all 567
records and the badge always took the else-branch. The dashboard has been telling every viewer
that the results came from the droop fallback rather than ANDES, and the detail table said
"ANDES validated: No", on runs ANDES demonstrably drove.

Fixed at the source (`collect_run_data` now copies the flag into the score dict) and derived
for the existing records at render time (`rebuild_dashboard_v12.py` — the trace is written only
on the TDS success path, so its presence *is* the flag). Now reads **ANDES: VALIDATED** with
567/567 validated.

This one mattered: a reviewer seeing "droop fallback" would reasonably conclude the transient
physics was never used, which is the opposite of the truth and undercuts the whole v12 story.

## 15. CSV provenance cleaned + fast-layer trade study (2026-08-30)

### Batch CSVs now agree with the dashboard
`batch_v12_full_results.csv` / `_rankings.csv` were June pre-relay artefacts reading
350 PASS / 188 DEGRADED / 29 FAIL while the dashboard showed 343 / 195 / 29 — two datasets,
similar names, one folder. Both regenerated from the current 567 run records; they now match
the dashboard exactly (81 combos, 343/195/29).

The 54-case sizing sweep had the same split: `batch_v12_results.csv` was the pre-relay run and
`batch_v12_relay_results.csv` the relays-in-loop one, **and `make_v12_report.py` /
`make_v12_plots.py` were both still reading the stale pre-relay file.** Repointed to the relay
CSV (a column superset, so every field they read resolves), re-ran the report generator, and
archived the pre-relay pair to `archives/superseded_june_prerelay/`.

*Note:* the June `batch_v12_full_*.csv` were overwritten in place rather than archived first.
They were superseded pre-relay summaries whose underlying run records no longer exist, so the
loss is historical only — but archive before overwriting next time.

### `TRADE_STUDY_fast_layer.md` — and a scoring defect it exposed
Written as a paste-ready report section. Headline: **flywheel-only (42.5 MW)**; do not deploy
both technologies.

Writing it surfaced **an unclamped scoring term** (see also the `fs-over-scoring-defect` note):

```python
fs_over = 4.0 * max(0.0, (60.3 - f_max_hz) / 0.3)   # budget 4.0, never capped
```

Runs whose frequency stays below nominal score above full marks — up to **14.6** against a
4-point allowance — on exactly the **81 S7 runs**, inflating them mean **+7.2** / max **+10.6**.
Because better fast-layer support recovers *closer* to nominal, improving the response
*reduces* the bonus: adding the flywheel to the supercapacitor improves the nadir in **27 of 27**
paired cases (+0.139 Hz) while losing score in **27 of 27** (−1.24).

**Left unfixed deliberately** — capping it moves **64 of 81** combos in the ranking, so it is
Nathan's call, not a silent patch. The fix is one `min(4.0, ...)` plus
`rebuild_dashboard_v12.py --from-runs --rescore`; no re-simulation.

Third finding, independent of the defect: across the dynamic scenarios the score spread is
**SMR 34.7 pts** vs slow ESS 2.7 vs fast layer 0.7. Reactor selection dominates roughly 50:1.

## 16. Scoring defect fixed, full sweep re-run (2026-08-31)

`fs_over` and three sibling terms were of the form `w*(x-a)/b` — floored at zero, never capped
at their budget. Only `fs_over` was actively triggered: 4-point budget, **14.6 observed**, on
exactly the 81 S7 runs where an islanded microgrid never recovers to 60 Hz. Because better
support recovers *closer* to nominal, the inflated term rewarded the weaker configuration and
inverted the fast-layer ranking.

Fixed by clamping all four (`fs_under`, `fs_over`, `vq_ac`, `vq_gpu`) with `min(1.0, ...)`.
`fs_under`, `vq_ac` and `vq_gpu` were latent — same defect shape, inputs that happen not to
reach the trigger region. Intent and weights unchanged, so v10/v11 comparability survives.

**Why it hid for three versions:** `cat_freq` peaked at 24.9 of 25 and no `weighted_score` ever
exceeded 100. Category totals are not a sufficient check — only a per-sub-metric test catches it.

New regression check **`metric_budgets`** (suite now 8, all PASS) asserts all 24 scoring terms
stay within budget. It scans the run store when present, else runs one islanded S7 case. It was
confirmed to **FAIL against the pre-fix store** (`fs_over 14.6>4`) before the re-run — a check
that cannot fail on the bug it was written for is worthless.

Rather than patch the stored scores arithmetically, **all 567 runs were re-run under the
corrected scorer** (~80 min, zero errors), so every number is produced by the fixed code.

| | before | after |
|---|---|---|
| verdicts | 343 P / 195 D / 29 F | **340 P / 198 D / 29 F** |
| `fs_over` max | 14.6 (81 runs over budget) | **4.0 (zero over budget)** |
| top combo | Natrium + flywheel + Megapack 38u/48u, 80.7 | **Natrium + flywheel + Megapack 48u, 80.0** |
| fast layer (S2+S7) | supercap 62.27 / flywheel 62.40 / both 61.72 | **58.89 / 59.24 / 58.97** |

Paired S7, supercapacitor → both: nadir +0.139 Hz (27/27) and score **+0.00**, versus −1.24
before. The inversion is gone; the recommendation (flywheel-only) is unchanged but now rests on
a scorer that agrees with the physics.

Regenerated from the corrected runs: dashboard, `batch_v12_full_*.csv`, the standalone copy and
its zip, and `full/runs_v12_567_windows_safe.zip` (the previous snapshot held pre-fix data).
`TRADE_STUDY_fast_layer.md` rewritten around the corrected numbers.
