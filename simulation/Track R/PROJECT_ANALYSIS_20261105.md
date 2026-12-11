# Project analysis — 5 November 2026

## Assessment

This is a substantial engineering trade study with coupled electrical dynamics, dispatch, protection, adequacy, and economics. Its strongest contribution is showing where reactor capacity, response speed, campus size, and load curtailment become incompatible. The model supports conditional comparisons and identifies requirements for a future design. It does not establish that the nominal 250 MW campus can operate through every studied disturbance without interruption.

The later project conclusions are materially different from the early V13 summaries. In particular, the current catalogue's eight-hall reference has 414 PASS, 77 DEGRADED and 157 FAIL scenario results across 81 configurations. None of those catalogue configurations avoids every failed scenario: all 81 fail S7a. The full catalogue plus grid-forming options has 74 configurations with no failed scenario, all NuScale at six or seven halls, according to the current Conclusions dataset. “No failed scenario” does not mean every scenario received a PASS verdict, nor does it certify availability outside the tested scenarios.

**Review scope:** folder organization; V13 index and technical narrative; core model and pipeline implementation; regression implementation and logs; every live run-store JSON; current Conclusions, Refinement, inverter-sizing and economics records; and text from the Rev102 project map. Archives were treated as history. Research and class-deliverable folders were inventoried, but their PDFs, Word documents and presentation contents were not individually audited. Dashboard visuals were not exercised. External source claims and regulatory requirements were not independently re-verified. No physics or published result was changed, and no new sweep was run.

## What the system does

| Layer | Role and principal files |
|---|---|
| Design basis | Rack-derived GPU load, cooling and ancillary demand; the eight-hall reference is 237.29 MW facility load, despite the project's nominal 250 MW brief. `smr_bess_sim_v13.py`, `campus_scale.py`, Track A. |
| Dynamic model | Synchronous machines, governors, exciters, storage controls, energy limits, frequency and voltage protection. `andes_v13.py`, `andes_base_v13.py`, `andes_dyn.py`, `andes_of.py`, `regf1l.py`. |
| Dispatch and power flow | Minute-scale generation, charging, imports, unserved demand and sampled AC power flow. `smr_bess_sim_v13.py`. |
| Integration | Event placement, ANDES windows, feedback, trace cache, relay sidecars and fingerprints. `v13_full_pipeline.py`. |
| Architecture | A is grid-parallel and islanding-capable; B is permanently islanded. B omits S2 as inapplicable. Published transient scoring shares an islanded basis under decision A4-a; the A/B comparison is principally a dispatch/adequacy comparison. `arch_v13.py`. |
| Studies | Three reactors, three catalogue fast layers, nine slow-storage fleets, eight scenarios in A/seven in B; extended across six to eleven halls with additional grid-forming choices. Track G and Track R. |
| Decision support | Weighted scores, scenario verdicts, common-scenario architecture comparison, operator interruption estimates, capital cost and delivered cost of power. Conclusions, Track D and final HTML artifacts. |

Scenarios cover job launch, islanding, cooling failure, staged restoration, inference operation, training-to-inference transition, prompt-restart outage, and extended outage. S7b uses adequacy terms rather than the transient score terms. Score weights and verdict thresholds are chosen policies; they are not physical measurements or event probabilities.

## State verified in this review

The authoritative index's **banner says `5048d542bc`, 58 checks, 24 October**. That is what the banner currently contains, but it has been overtaken by later local evidence:

| Evidence | Observed state |
|---|---|
| Computed and declared physics fingerprint | Both `aee83053b6`; model revision `R3-20261025`. |
| Regression implementation | 61 registered checks. |
| Independent JSON inspection | 25 live stores, 9,018 records; all stamp `aee83053b6`; no parse, score-range, architecture/campus or per-combination scenario-set errors detected. |
| Existing `store_integrity` check, run now | PASS for all 9,018 records, including validated-or-collapsed status, filenames, labels and S7b tie-field consistency. |
| Existing `driver_config_guard` check, run now | PASS: accepted published defaults and rejected the tested changes to campus size, tie region, physics and major switches. |
| Unique scenario records after dropping A's control copy | 8,370; Conclusions reports 1,116 configurations. |
| Eight-hall catalogue A | 648 records: 414 PASS / 77 DEGRADED / 157 FAIL. |
| Eight-hall catalogue B | 567 records: 303 PASS / 80 DEGRADED / 184 FAIL. These raw counts use different scenario sets. |
| Installed local environment | Python 3.14.2, ANDES 1.10.1, pandapower 3.5.5, NumPy 2.4.6, pandas 2.3.3; `zstandard` package missing. |

I did **not** rerun the complete 61-check dynamic suite. Rev102 and the outstanding-items note claim 61/61. The retained `r_20261025b_regression_after.log` contains 59 PASS and no FAIL/LEAK lines. The later `regression_20261026.log` contains nine PASS lines followed by a Fortran window-close abort. That file does not substantiate a completed 61/61 run. This is an evidence-retention gap, not proof that the remaining checks fail.

Machine-readable inspection evidence: `Track R/project_review_audit_20261105.json`. The adjacent Python script reproduces the base store scan and byte comparison; the JSON also contains the follow-up semantic comparison.

## Engineering conclusions supported by the current records

**Campus size and trip topology matter more than the storage brand.** Current catalogue variance attribution puts the reactor share at roughly 96–100% at six to nine halls, falling to roughly 57–71% at ten to eleven halls. Those percentages describe this model's selected design space and score definition. They do not demonstrate that storage is unimportant in other systems. Grid-forming capability, converter rating and fast response remain decisive at particular boundaries.

**NuScale offers the strongest tested continuity at smaller campus sizes, conditionally.** The Conclusions dataset's 74 configurations with no FAIL are split A-six-hall 29, A-seven-hall 8, B-six-hall 29 and B-seven-hall 8. The assumed generator inertia H = 6 s is consequential: the later sensitivity notes say tested no-failure cases shed load at 0.8 times H. Nathan explicitly retained H as a disclosed assumption with that sensitivity; this review does not reopen the decision or treat H as vendor-verified.

**The single-turbine plants expose the distinction between power response and sustained energy.** The grid-forming inverter can support an electrical island after a large trip, but it cannot replace sustained reactor output indefinitely. Natrium's published model is one tank-fed turbine, so a turbine trip removes the electric conversion path. The restart sensitivities were withdrawn because no Natrium-specific restart time was available. Battery MW, usable MWh, retained load and restoration time must remain separate requirements.

**The operator objective can disagree with the score objective.** The stored R-11 re-score selects a different reactor for best score versus fewest interruptions in six of twelve architecture/size comparisons. Its event frequencies, restoration times and application of historical trip rates are assumptions or extrapolations. The interruption results are useful sensitivity outputs, not measured SMR-campus reliability. A weighted average score must not be described as availability.

**The cost result is a conditional trade-off, not a commercial optimum.** The integrated Track D report gives the eight-hall grid-parallel ERCOT costs as NuScale $267/MWh, BWRX-300 $289/MWh and Natrium $311/MWh, with stated Monte Carlo ranges. The cheapest design it identifies with no failed scenarios is seven-hall NuScale, A/ERCOT, $302/MWh ($275–331/MWh). The report's grid alternatives are cheaper. Those are local model outputs and comparator assumptions, not independently checked market quotations. No-export policy, reactor capital cost, utilization and lost GPU time drive the interpretation. The report itself discloses mixed dollar years and independent uniform input distributions.

## Findings that affect confidence

### 1. Reproducibility documentation does not describe one consistent release

The index banner says R1/58 checks, code and every live store say R3, `regression_results.txt` still describes 27/27 in early October, and Rev102 says 61/61. `requirements.txt` requires ANDES 1.10.1 and warns against newer majors, while Rev102 and the late Track R note say the PC sweeps used ANDES 2.0.0. All 9,018 inspected records omit `run_config.andes_version`, although today's writer adds it. The local environment therefore cannot be assumed to reproduce the recorded solver environment merely because its physics fingerprint matches.

**Implication:** a reader can follow the supplied installation instructions and obtain a different solver version from the one the final map says produced the results. Preserve the existing records; recover actual environment evidence and a complete suite log, and add a dated current-state correction and a release manifest. Do not invent missing provenance or silently rewrite dated history.

### 2. The A control copy matches headline outputs but is not an exact record replica

`full/runs` and `full/runs_A` contain the same 648 filenames. Scores and verdicts match across all 648. Of these, 641 differ bytewise; elapsed runtime differs in 641, and 61 also differ in other fields. Differences include relay metadata (55), secondary windows (6), frequency arrays (9), metrics (6), and smaller numbers of trace/event fields.

One sampled S2 difference is extra fast-energy/protection metadata. One sampled S1 differs in `f_max_hz` by 0.0002 Hz and in its minute frequency array by at most about 0.000299 Hz. These examples are small; this review has not established a global maximum or a cause for every difference.

**Implication:** “same scores and verdicts” is supported. “Bit-for-bit identical control stores” is not supported by the present files. Classify the remaining differences before using the control as an exact reproducibility claim.

### 3. The 20 ms load-shed mechanism remains a hardware requirement

Rev102 still says the device is with a vendor, and the RFI requests timing and achievable power reduction. The inverter-sizing argument depends on that response. The October RFI also still quotes the earlier roughly 152.7 MW shed basis, while A1.9 adopted 141.2 MW; any future vendor correspondence should use a dated update with the current load basis.

**Implication:** the simulation establishes behavior given the stipulated shed; it does not establish that the rack or feeder implementation delivers it. Keep latency and depth explicit beside the inverter requirement.

### 4. Architecture A's favorable results have a bounded interpretation

The dispatch import rule has no explicit tie-rating constraint in the documented implementation, while S7b credits expected grid delivery by region. Published transient scoring remains islanded, and the final map excludes unplanned islanding at substantial import/export and fault-triggered separation.

**Implication:** the study does not establish a utility-approved, capacity-limited interconnection or performance through a heavily loaded tie opening. The adopted scope is coherent if these limits accompany the conclusions; it would be misleading to extend the results to all utility-loss events.

### 5. Validation demonstrates selected model behavior, with remaining deployment limits

The falsification tests, published WSCC benchmark, closed-form SFR comparison, and separate MATLAB/Octave implementation are meaningful strengths. The regression text correctly distinguishes the SFR self-consistency calculation from external validation. None supplies vendor-specific generator inertia, a verified rack brake, or an EMT validation of inverter/protection behavior. Life safety, nuclear siting, electrical N-1 and unplanned islanding are explicitly outside the adopted scope. These are boundaries on applicability, not newly assigned project tasks.

### 6. The folder preserves evidence well but makes current status difficult to locate

The live/historical division and preserved pre-change copies are valuable. Repeated maps, dashboards, transfer material, backups and obsolete descriptions inside live files increase the chance of quoting an old result. The latest shareable entry points are the ALL_SIZES dashboard and Rev102 map in `Latest Dashboard and Project Map (2026-11-01)`. A dated release manifest could identify their inputs, hashes, physics, solver and validation evidence without moving the flat Python modules. Missing local `zstandard` also limits reproducible rebuilds of compressed artifacts until installed. Version control remains explicitly deferred by Nathan; this analysis does not change that decision.

## Practical disposition

For presentation, use the current conditional conclusion: **smaller NuScale campuses have the strongest tested continuity; larger campuses trade robustness for utilization; a single-turbine outage needs an explicit energy/curtailment strategy; and the modeled commercial case for on-site nuclear is not lower electricity price.** Pair that statement with the H assumption, 20 ms shed requirement, architecture labels and studied scope.

For reproducibility, the most useful next action is to assemble the release evidence: correct the current-state pointers with dated supersession notes, identify the actual solver environment of the final sweep, retain a complete 61-check run, and characterize the A control differences. These are recommendations from this review; no original files, accepted engineering decisions or published figures were edited.

## Evidence locations

- `00_INDEX_V13.md`; `README_V13.md`; top-level `README_PROJECT_LAYOUT.md`.
- `v13_full_pipeline.py` (`PUBLISHED_PHYSICS_FP`, `physics_fingerprint`, cache and relay handling).
- `arch_v13.py` (architecture scope, published configuration guard, atomic record writer).
- `run_v13_regression.py`; `regression_results.txt`; `logs/r_20261025b_regression_after.log`; `logs/regression_20261026.log`.
- `Conclusions/conclusions_stats.json`; `Track R/R_outstanding_20261026.md`; `Track R/R_rescore_20261026.md`; `r_rescore.py`.
- `Track G/g5_minima.json`; `Track D/D_int_report_section.md`; `Track D/D2b_vendor_RFI_rack_brake.md`.
- `Track A/project_map_Rev102.html`; the final standalone Rev102 map and ALL_SIZES dashboard.
