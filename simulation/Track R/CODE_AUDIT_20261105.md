# V13 code and execution audit — 5 November 2026

## Verdict

**The published model executes, but it is not yet correct enough to certify.** Independent assertions reproduce four material implementation defects. A passing historical regression suite does not cover them. Corrected candidates pass the new focused tests, but have not been promoted to the published physics or used to regenerate the results.

This audit inspected the core dynamic/dispatch/scoring path, architecture and sweep drivers, cache handling, regression coverage, and supporting economics interfaces. It parsed the non-reference root Python modules plus 64 top-level Python modules in the track, Conclusions and MATLAB-anchor folders. Parsing checks syntax, not all possible runtime paths. It did not execute every historical study, rebuild dashboards, run the full 9,018-case sweep, validate vendor data, or audit the final HTML visually.

## Confirmed findings

### [P1] Storage discharge has the wrong sign in pandapower

**Location:** `smr_bess_sim_v13.py:1750`, `validate_powerflow_v6`.

The caller defines positive slow/fast ESS MW as discharge. Both are negated before assignment to `net.sgen.p_mw`. The installed pandapower API explicitly models sgen with positive generation, so discharge becomes additional demand and charging becomes generation. This reverses the electrical effect on voltages, equipment loading and slack power, even while dispatch arithmetic uses the correct discharge convention.

**Actual AC-solver reproduction:** fixed generation 150 MW and facility load 120.3 MW:

| Action | Published grid MW | Corrected candidate grid MW |
|---|---:|---:|
| No battery power | -28.5954 | -28.5954 |
| Slow battery discharges 25 MW | -3.5031 | -53.6476 |
| Fast battery discharges 25 MW | -3.3298 | -53.7975 |
| Slow battery charges 25 MW | -53.6476 | -3.5031 |

Negative grid MW is export. A discharging battery should increase export in this operating point; the published implementation reduces it. This is an electrical sign defect, not a scoring preference. The candidate removes the two negations. The zero-storage path is identical to the pre-change reference.

### [P1] S1's second transient silently loses the fast-storage energy limit

**Location:** `v13_full_pipeline.py:593` and `:707`.

The first `_run_andes` call is configured with `FAST_BESS_USABLE_MWH`. Its `finally` block clears that setting. The second-window branch restores the grid-forming rating but never restores the energy setting. Consequently, `_attach_fast_energy_limit` sees `None` and does not install its energy-limiting callback for the second window.

**Reproduction:** an instrumented production `run_scenario` call with deterministic replacement traces records the setting at each window: **[0.1079764726533831 MWh, None]**. The candidate produces a finite limit for both windows and clears the setting afterward.

**Limit of the candidate:** it preserves the current event-initial energy assumption. It does not establish that the second event really begins at that SoC; reconstructing fast-storage energy at each event is a further physical consistency question. The test verifies the missing-limit wiring, not a new physical trajectory.

### [P1] Second-window frequency/protection metrics are omitted

**Location:** `v13_full_pipeline.py:750` and the final result update.

The second window is merged into the coarse envelope and its min/max envelope fields, but final `andes_nadir_hz`, `andes_nadir_rocof`, `andes_f_max_hz`, over-frequency scanning and the successful-window count still come from the first window only. In particular, a second-window over-frequency event can be absent from protection metrics and operator summaries. This does **not** mean every frequency score ignores the second window: the separate envelope fields already carry extrema into parts of scoring.

**Reproduction:** first trace peaks at 60 Hz; the second holds 62 Hz long enough for the existing scanner to detect events. Published output reports **60 Hz and zero OF events**. The candidate reports **62 Hz and three scanner events**, aggregates the worst ROCOF/nadir, and counts both successful windows.

**Stored-data check:** all 81 S1 records in the eight-hall architecture-A catalogue have a second-window maximum. In 48 it exceeds `metrics.andes_f_max_hz`. The stored extrema alone do not establish how many protection trips were missed; duration must be checked on the full traces. The single-window candidate path matches its pre-change reference exactly in the tested arrays and reported fields.

### [P2] Settling time credits a temporary return to the band

**Location:** `smr_bess_sim_v13.py:4687`, `score_result_weighted`.

The comment defines settling as returning within ±0.05 Hz and staying there. The implementation stops at the first in-band sample after the worst deviation, regardless of later excursions. `FS_SETTLE_CONTINUOUS` interpolates that first crossing but does not enforce sustained settling.

**Reproduction:** a nadir at minute 2, brief recovery, another excursion at minutes 6–9 and sustained recovery afterward produces **0.95 minutes** published versus **7.75 minutes** for the candidate's last-exit calculation.

An offline application of the sustained-settling calculation differs from stored `settle_min` in **225 of 648** eight-hall A catalogue records. This is diagnostic only: S7b uses a different score basis, collapsed runs may be overridden, and no claim is made that 225 scores or verdicts change. A scenario with separate disturbances also raises a policy question about reporting per-event settling rather than one whole-scenario value. The candidate implements the existing documented whole-scenario definition.

## Tooling faults fixed in the live code

These changes do not alter dynamic equations, dispatch, scores, stored records or published figures. Pre-change `*_pre_audit_20261105_reference.py` copies are retained at the V13 root.

1. **Unknown regression check names falsely passed.** `python run_v13_regression.py --check=definitely_not_a_check` previously ran no checks and exited 0. The runner now uses argparse choices and exits 2 for an unknown name or malformed option.
2. **Resume trusted file existence.** `run_v13_full.py` and `run_v13_arch.py` previously counted any existing file as complete, including corrupt JSON or a result from another configuration. They now call `arch_v13.resume_record_exists`, which checks strict JSON, identity, architecture, campus, configuration, finite score, verdict and validated-or-collapsed evidence. Invalid files are preserved and cause a clear error. Historical missing solver-version stamps are explicitly not invented or certified by this check.
3. **Partial budget stops returned success.** Both drivers now exit 2 if the budget expires before all expected results are written; genuine errors remain exit 1, and completed sweeps exit 0. Resume-capable callers must interpret exit 2 as incomplete work and resume, rather than publish a partial sweep.

Seven tooling tests cover corrupted/nonfinite/stale records, valid historical records, unknown checks, successful resume equivalence and partial budget stops. On the completed A stores, old and new successful-resume output is identical, with no workers launched. Separate production CLI smoke runs also reported A **648/648 complete** and B **567/567 complete**, without re-running cases.

## Execution evidence

The full baseline suite completed in one contiguous process: **61 PASS, 0 FAIL, 0 LEAK, exit 0**, using local ANDES 1.10.1. It began before the tooling-only edits, so it tests the published physics/scoring and the original runner. The new tooling has its separate tests. The production end-to-end replays reproduced all three selected stored scores exactly: combination 1/S3 **83.4**, 28/S2 **75.0**, and 55/S6 **77.8**. These replays use cached dynamic windows; the suite also runs fresh dynamic mechanism checks, but this is not a fresh recomputation of the entire sweep.

| Check | Result / retained evidence |
|---|---|
| Full original falsification suite | **61/61 PASS, no leaks, exit 0**; `logs/audit_20261105_regression_baseline.log`. The independent failures below demonstrate gaps in its coverage. |
| Independent correctness tests against published model | **7 run, 4 fail, 3 pass**; `logs/audit_20261105_correctness_baseline.log`. The failures are the four findings above. |
| Same tests against isolated corrected functions | **7/7 pass**; `logs/audit_20261105_correctness_candidate.log`. Includes zero-storage and single-window off-path comparisons. |
| Live tooling tests | **7/7 pass**; `logs/audit_20261105_tooling.log`. |
| Production resume CLI, A and B | Exit 0, all expected existing results accepted; `logs/audit_20261105_full_resume.log`, `logs/audit_20261105_B_resume.log`. |
| Strict resume compatibility across every live store | **9,018/9,018 accepted in 25 stores**, with all published switches checked; `logs/audit_20261105_resume_all.log`. |
| Additional track-module syntax | **64 parsed, no syntax errors**; `Track R/audit_20261105_track_syntax.json`. Root syntax coverage is recorded in the correctness-test logs. |
| Economics arithmetic smoke | **36 cases pass** finite/nonnegative cost, delivered-energy bounds and grid-tie dark-hours assertions across three reactors, two architectures, two regions and low/mid/high input bases; `Track R/audit_20261105_economics_smoke.json`. This does not validate cost inputs or the Monte Carlo assumptions. |
| Published core source preserved | Both core model files match their pre-audit references byte-for-byte; `Track R/audit_20261105_physics_preserved.json`. |
| Stored-result integrity | Earlier same-session audit checked **9,018 records in 25 stores**, all on `aee83053b6`, with no detected integrity failures; `Track R/project_review_audit_20261105.json`. Integrity does not establish physical correctness. |
| Local environment | Python 3.14.2; ANDES 1.10.1; pandapower 3.5.5; NumPy 2.4.6; pandas 2.3.3. `zstandard` is not installed. |

The initial sandboxed dynamic run could not write ANDES-generated model code under the user profile. After execution approval, the full suite was restarted with that access. That setup failure is distinct from the model defects. The final map's claim that the sweeps used ANDES 2.0.0 remains a provenance discrepancy: existing live records omit the solver-version stamp, so this local 1.10.1 run is not proof of full cross-version equivalence.

## Candidate artifacts and promotion requirements

- `Track R/audit_20261105_candidate.patch`: review-only corrections to the four model defects.
- `smr_bess_sim_v13_audit_20261105_candidate.py` and `v13_full_pipeline_audit_20261105_candidate.py`: generated corrected source, **not imported by the production drivers**.
- `prepare_audit_candidate_20261105.py`: reproduces those candidates from the live source.
- `audit_v13_correctness.py`: executes assertions on the published model; add `--candidate` to load only the corrected functions into that isolated test process. The test traces replace `_run_andes`, so candidate tests do not compute or publish new dynamic windows.
- `audit_v13_tooling.py`: tests the adopted tooling fixes.
- `Track R/audit_20261105_stored_impact.json`: offline settling and second-window diagnostics.

**Do not apply the candidate patch and trust warm caches or existing figures.** The second-window energy fix changes computed dynamics and needs an explicit model revision/fingerprint update and fresh affected windows. The storage sign fix changes dispatch-layer power flow and protection. The metric/settling fixes change scoring and reporting. Promotion requires the full falsification suite on the candidate, representative fresh-window comparisons, affected-store re-sweeps/re-scores, named changed figures and rebuilt dashboards/CSVs/Conclusions. No ranking or verdict-change count has been established by this audit.

The current production model and published outputs therefore retain the four documented defects. This audit delivers reproducible failures and tested candidate corrections; it does not label the published release as correct.

The retained source/log hashes, installed dependency versions and machine-checked suite totals are in `Track R/audit_20261105_manifest.json`.
