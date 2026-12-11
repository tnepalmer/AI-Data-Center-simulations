# Current V13 — File Index

_SMR + BESS microgrid for a 250 MW AI data center — ANDES dynamic model._

> **CODE AUDIT — 2026-11-05.** The live code computes physics fingerprint
> **`aee83053b6`** (`ACACHE_MODEL_REV` "R3-20261025") and registers **61 checks**.
> The 5 November baseline run passed **61/61, no leaks, exit 0** on ANDES 1.10.1;
> independent assertions nevertheless reproduce the four defects below.
> This dated correction supersedes the 24 October banner's fingerprint and check
> count; that historical banner is retained below. The audit reproduces four
> correctness defects in storage power-flow signs, second-window energy limits,
> second-window metrics and frequency settling. See
> **`Track R/CODE_AUDIT_20261105.md`** for execution evidence and limitations.
> Tooling fixes were adopted; physics/scoring corrections are review-only
> `*_audit_20261105_candidate.py` files and are **not published**. Existing results
> and figures have not been re-swept or changed by this audit.


> **Architecture: GRID-PARALLEL.** Every result in this document is for the
> grid-parallel architecture — behind-the-meter with islanding capability
> (decision 2026-09-03). The off-grid / islanded comparison is **Track F** and
> is reported separately. Labelled 2026-09-24 under Track F sub-step F-lbl.

> **Update 2026-10-01 — Track F is complete (11 of 11 on its gate).** Architecture B
> (permanently islanded) now has its own run store, `full/runs_B` (567), and its own
> dashboard, `dashboard_v13_islanded.html`. Decision **F-11** (28 Sep) credits the grid
> tie in architecture A's S7b at a regional expected-delivery fraction, published at
> **ERCOT, c = 0.9956** — which moves the sweep of record to **267 / 327 / 54**. The
> suite is **24 checks, 24/24**. **Read §11 first**; §4.1, §7 and §8 below are dated and
> carry supersession notes rather than rewrites.

> **CURRENT STATE — 2026-10-24, Track R (Refinement).** This banner supersedes every
> fingerprint and suite count further down (R-18: they were stale).
> Physics fingerprint **`5048d542bc`** (`ACACHE_MODEL_REV` "R1-20261024"); before Track R
> it was `dd80bea525` (FP2, 22 Oct, 48 checks), and `1c847cb74c` before that.
> Suite **58 checks** (ten Track R checks: `r_natrium_tank_fed`, `r_trip_like_for_like`,
> `r_reactor_headroom`, `r_fast_energy_limit`, `r_pf_honest`, `r_psu_dropout`,
> `r_s4_staged`, `r_qp_unified`, `r_site_and_signal`, plus `scram_physics_sync`'s R-1 branch).
> Track R switches (all ON = published; `arch_v13.published_config_guard` refuses
> anything else): R-1 Natrium as one 500 MW tank-fed turbine; R-2 like-for-like trips
> (NuScale loses one module); R-3 reactor headroom (10 % fast-valving band + ramp,
> `R_NO_PFR=1` is the no-response sensitivity); R-5 PSU dropout (20 ms below 0.50 pu,
> 0.5 s below 0.70 pu, whole GPU load, no UPS); R-7 S5 voltage on sampled AC solves and a
> failed AC step counted as a violation; R-8 BusFreq scoring + 500 ms ROCOF; R-9
> supercapacitor 578 Wh/cabinet and the fast plant energy-limited in ANDES; R-12 one
> Q/P table and S4 as two 50 MW blocks; R-13 site of record ERCOT.  Records are written
> with `null` for NaN (R-19).  Re-sweep: `r_resweep.py`; studies: `r_studies.py`;
> notes: `Track R/`.

**Created 2026-09-23** as a clean consolidation of `Current V12/`. Self-contained:
every module a script imports is present here, and nothing depends on `../archives/`
or on `Current V12/`.

> **Files were copied, not moved.** `Current V12/`, `Track A/` and
> `Pipelines and Planning/matlab_anchor/` are untouched. **Run `run_v13_regression.py`
> on a machine with ANDES + pandapower before archiving them** — see §8.

---

## 1. Core model — import these, do not run directly

| File | Role |
|---|---|
| `andes_v13.py` | **Current physics model.** 9-bus microgrid builder, VMAX-capped SCRAM, REGCA1+REECA1+REPCA1 storage with real under-frequency droop, corrected machine bases, TDS convergence gating, UFLS/UV relays in-loop. Carries the C2-int patch (2026-09-17). |
| `v13_full_pipeline.py` | Full 567-run pipeline: pandapower dispatch driven by per-run ANDES dynamics, `acache/` memoization, sub-second trace persistence. |
| `andes_dyn.py` / `andes_of.py` | Dynamic-event routing path and the over-frequency element. These are what make S1/S3/S4/S5/S6 simulate a real disturbance instead of running flat. |
| `andes_base_v13.py` | Base engine. SMR catalogue, load profiles, `extract_metrics`, `detect_events`, island/disturbance helpers. Reach it only through `andes_v13`. |
| `smr_bess_sim_v13.py` | Slow/fast dispatch + pandapower power-flow layer. Holds the frozen Track A load constants. |
| `generate_dashboard_v13.py` | HTML dashboard generator driven by `v13_full_pipeline`. |
| `andes_v11_reference.py` | **Evidence only — deliberately still v11.** The v11 model as shipped, kept so `verify_findings.py` and `make_v13_plots.py` can reproduce the v11-broken-vs-v13-fixed comparison. Renaming it to v13 would make that comparison meaningless. |
| `cooling_model.py` | **Legacy (R-18).** Not imported by the pipeline; models chillers the A1.3 design does not have. |

## 2. Runnable scripts

| Script | What it produces | Output |
|---|---|---|
| `run_v13_regression.py` | **Gate for any change.** **23** falsification checks (`alarm_not_trip` added by A2.6-d, 27 Sep). Last full run **2026-09-27** (cloud container, ONE process, post-A2.6-d): **23 PASS, 0 FAIL, 0 LEAK** — `logs/regression_v13_20260927_alarmfix.log`. | console + `regression_results.txt` |
| `run_v13_full.py` | Full **648-run** sweep (81 combos x 8 scenarios), resume-capable, parallel (`WORKERS`, `T_BUDGET`). Windows-safe: the driver is under `if __name__ == "__main__"` with `mp.freeze_support()`, required by the spawn start method. | `full/runs/` |
| `f5_module_independence_p.py` | **F5 estimate of `p`.** Partitions published PWR initiating-event rates by whether the originating system is dedicated or shared on NuScale, four ways, and solves the circulating-water sensitivity. Sanity checks are assertions. | console + `Track F/f5_module_independence_p.json` |
| `f4_common_cause_sensitivity.py` | **F4 assumption-sensitivity study.** Re-scores the weighted O-7 rankings with S7b on the common-cause branch and solves the NuScale/Natrium break-even. Reads the run store; re-simulates nothing. | console + `Track F/f4_common_cause_sensitivity.json` |
| `export_csvs_v13.py` | Writes both result CSVs from `full/runs/`. Imports `build_rankings()` from the dashboard generator rather than re-deriving, so CSV and HTML cannot drift. S7b's transient cells are written **empty, never 0** (O-3). | `batch_v13_full_results.csv`, `batch_v13_full_rankings.csv` |
| `gen_full_dash.py` | Renders the configuration explorer from `full/runs/` | `full/scenario_dashboard_v13.html` |
| `rebuild_dashboard_v13.py` | **Re-render without re-running ANDES.** Default recovers from `dashboard_v13_full.html`; `--from-runs` loads `full/runs/*.json` and re-scores. Also `--rescore`, `--out`, `--emit-runs`. | new dashboard HTML |
| `run_v13_batch.py` | 54-case sizing sweep (3 SMRs x 9 BESS combos x {S2, S7}) | `batch_v13_rankings.csv` |
| `run_v13_cct.py` | S8 critical-clearing-time sweep, fault at bus 4, islanded vs grid-tied | `cct_results.csv` |
| `run_v13_n1.py` | Bridge N-1: S7 SCRAM with one storage asset out at a time, relays in-loop | `n1_relay_results.csv`, `n1_results.csv` |
| `validate_wscc9.py` | Validation anchor 1 — Anderson & Fouad WSCC 9-bus benchmark (~85 deg first swing) | `validation_wscc9.txt` |
| `validate_sfr.py` | Validation anchor 2 — closed-form ROCOF / droop settling cross-check | `validation_sfr.csv` |
| `verify_findings.py` | Null tests proving the v11 review findings on v11 as-is | `v11_null_test_evidence.txt` |
| `make_v13_plots.py` | Figure: v11 (broken) vs v13 (fixed), Natrium S7 @150/75 | `V13_validation_natrium_s7.png`, `V13_s8_fault_cct.png` |
| `make_validation_dashboard.py` | Credibility / design-cliff dashboard | `validation_dashboard_v13.html` |
| `make_v13_report.py` | Rankings CSV + compact summary dashboard | `batch_v13_rankings.csv`, `dashboard_v13.html` |
| `a26_protection_recheck.py` | A2.6 protection recheck against the dispatch layer | console |
| `mkboundary.py` | C2.4 stability-boundary figure | `Track C/boundary_snippet.svg` |
| `recover_regression_results.py` | Rebuilds `regression_results.txt` from the validation dashboard | `regression_results.txt` |

**Typical order:** `run_v13_regression` → `run_v13_full` → `rebuild_dashboard_v13 --from-runs`
→ `export_csvs_v13`
→ targeted studies (`run_v13_cct`, `run_v13_n1`, `validate_*`) → `make_validation_dashboard`.

### Track probe modules (flat at root by necessity)

`c1_regf1.py`, `c2_*.py`, `c3_*.py`, `q13_step.py`.

They import each other **and** `andes_v13` / `andes_base_v13` by bare module name after
`sys.path.insert(0, dirname(__file__))`. Moving them into `Track C/` breaks every one
of those imports, so the scripts stay at the root and only their **records**
(`.md`, `.json`, `.svg`) live in the track subfolders.

## 3. Deliverables

| File | What it is |
|---|---|
| **Current artifacts, 2026-10-01** | **`project_map_Rev48.html`** · **`Track D/gate_D_RevA.html`** · **`gate_C_RevW.html`** · **`Track A/gate_A_RevQ.html`** · **`Track F/gate_F_RevU.html`**. The Rev-dated rows below are their predecessors and are kept as written. |
| **`dashboard_v13_combined.html` / `_STANDALONE.html`** | **Both architectures in one page (1 Oct 2026) — open this one.** A toggle switches between A (grid-parallel, 648 runs) and B (islanded, 567) keeping the selection; S2 is greyed out in B; a strip shows A, B and the islanding effect (B − A) for the selection; an option overlays the other architecture dashed on the plots; the rankings add the comparable **Common 7** mean and **B − A** (mean −4.77, matching F6). Built by `gen_merged_dash.py` from the two single-architecture pages, whose data lines it carries verbatim. |
| `dashboard_v13_islanded.html` / `_STANDALONE.html` | **Architecture B, 567 runs** (S2 absent — not applicable without a tie), no tie credit, rendered 2026-09-28 from `full/runs_B`. The scope limit is stated in its header: two dispatch-layer architectures sharing one islanded transient. |
| `dashboard_v13_full_STANDALONE.html` | **Send this one.** 648-run / 81-combo configuration explorer, ~48 MB, Plotly inlined — renders with no internet. Rebuilt 2026-09-26 from the current render, so it carries the S7a-vs-S7b comparability caveat. |
| `dashboard_v13_full.html` | Same content, CDN-linked Plotly (~44 MB). The working copy `rebuild_dashboard_v13.py` reads by default. |
| `validation_dashboard_v13.html` | Credibility / design-cliff story: regression suite, WSCC + SFR anchors, S8/CCT, N-1, turbine trip, reconnection finding. Regenerated 2026-09-23 — it now shows the current 22-check suite; the copy in V12 still showed the retired 8-check version. |
| `project_map_Rev42.html` | Project map, Rev 42 (2026-09-24). **Pre-dates the 26 Sep sweep** — its sweep figures are the 567-run set. |
| `gate_C_RevS.html` | Track C ride-through gate, Rev S (2026-09-24). Same caveat. |
| `Track A/gate_A_RevM.html` | Track A gate, Rev M (2026-09-24). Same caveat. |
| `Track F/gate_F_RevE.html` | Track F gate, Rev E (2026-09-24). Same caveat. |
| `Track A/A2_7_oneline.html` | One-line diagram. |
| `TRADE_STUDY_fast_layer.md` | Fast-layer decision write-up — flywheel-only 42.5 MW, plus the design-axis dominance result. |
| `README_V13.md` | Model technical narrative (what changed vs v11 and why). |
| `00_HISTORY_V12.md` | The V12-era index, kept for its change history (scoring defect, Windows filename bug, tile layout, ANDES badge bug). Its file list is superseded by this document and still uses the old names — see the map in §6. |

## 4. Results data

**Current sweep — the sweep of record:** `batch_v13_full_results.csv`,
`batch_v13_full_rankings.csv`, `full/runs/` (**648 records**, 81 combos x 8 scenarios,
with `andes_trace`). `regression_results.txt` — 22/22 PASS *(superseded: regenerated 2026-09-28 at **24/24**, and 2026-10-01 at **25/25** after A4-e)*. Both CSVs are written by
`export_csvs_v13.py`, which imports `build_rankings()` from the dashboard generator
rather than re-deriving anything, so the CSVs and the HTML cannot disagree.

> **Superseded 2026-09-28 by F-11.** `full/runs` now carries the tie credit (region
> ERCOT, c = 0.9956) on every architecture-A S7b record: verdicts **240 / 327 / 81 →
> 267 / 327 / 54** (the 27 Natrium S7b runs go FAIL → PASS); Natrium S7b mean 29.7 →
> 93.8; best by reactor 78.66 / **77.57** / 60.61; NuScale's lead over Natrium 7.40 →
> **1.09**. Nothing else moves. The pre-F-11 store is `full/runs_pre_F11_20260928`.
> Figures in §4.1 below are the 26 Sep state and are left as written.

> **Superseded 2026-10-01 by A4-e (D-4 live).** The ANDES relay loop's protection
> operations now reach the scorer. Both arms re-swept; arm A promoted to `full/runs`;
> CSVs re-exported. 114 runs per arm charged −30 (S4 ×81, Natrium S7a ×27, BWRX S1 ×6),
> raw scores unchanged. Verdicts **267 / 213 / 168**; best by reactor **74.66 / 70.57 /
> 56.61**; NuScale's lead over Natrium **1.09 → 4.09** (arm B 7.55 → 11.01). Ranking
> order unchanged. Pre-A4-e stores: `full/runs*_pre_A4e_20261001`. Record:
> `Track D/a4e/A4e_result.md`.

### 4.1 Sweep of record — 2026-09-26, 648 runs

Run on Windows 11 / Python 3.14.2 / ANDES 1.10.1 / pandapower 3.5.5, pinned
`ANDES_TSTEP_SWEEP = 1/30`. This is the first sweep to carry the S7 split, the O-7
weights and the O-3 absent-not-zeroed rule, so it **supersedes every 567-run figure
in this folder**, including those quoted in the four Rev-dated artifacts above.

| | 2026-09-17 sweep (superseded) | **2026-09-26 sweep of record** |
|---|---|---|
| runs / combos / scenarios | 567 / 81 / 7 | **648 / 81 / 8** |
| verdicts (PASS / DEGRADED / FAIL) | 213 / 327 / 27 | **240 / 327 / 81** |
| ranking mean | arithmetic over 7 | **weighted, O-7** (S1-S6 = 1.0, S7a = S7b = 0.75, total 7.50) |
| top configuration | NuScale 4x77 + CleanSource flywheel 42.5 MW + Megapack 48u, **75.9** | same configuration, **78.70** |
| best by reactor | — | NuScale **78.70** · Natrium **71.30** · BWRX-300 **60.60** |

> **Correction, 2026-10-01 — no result moved.** 78.70 / 71.30 / 60.60 are the rankings
> CSV's one-decimal values (78.7 / 71.3 / 60.6) written with a false second decimal. The
> stored weighted means are **78.66 / 71.26 / 60.61** (78.66 / 77.57 / 60.61 after F-11);
> the top configuration ties TENER 64u within 0.003. The 7.40 lead below was computed from
> the unrounded values and stands. Left as written.
| reactor-family means (n = 27 each) | — | NuScale 78.21 · Natrium 70.52 · BWRX-300 59.79 |

**Why FAIL tripled, 27 → 81.** It is entirely the new scenario, not a regression in
the old ones. S7a contributes 27 FAIL (all BWRX-300, which scores 0.0 there) and S7b
contributes 54 (all 27 BWRX-300 plus all 27 Natrium). S1-S6 verdict counts are
unchanged from the 17 Sep sweep.

**Per-scenario means, 81 combos each:**

| Scenario | Score basis | mean | min | max | Verdicts |
|---|---|---|---|---|---|
| S1 AI Training Surge | transient | 72.3 | 69.0 | 74.4 | 81 DEGRADED |
| S2 Grid Islanding | transient | 75.8 | 71.7 | 78.1 | 51 PASS / 30 DEGRADED |
| S3 Cooling Failure | transient | 82.4 | 82.0 | 82.6 | 81 PASS |
| S4 Black Start | transient | 71.0 | 70.0 | 71.7 | 81 DEGRADED |
| S5 Inference Marathon | transient | 85.9 | 84.8 | 86.5 | 81 PASS |
| S6 Training to Inference | transient | 71.3 | 66.2 | 74.9 | 81 DEGRADED |
| S7a Prompt Restart (cause known) | transient | 40.3 | 0.0 | 65.9 | 54 DEGRADED / 27 FAIL |
| S7b Extended Outage (cause unknown) | **adequacy** | 43.2 | 0.0 | 100.0 | 27 PASS / 54 FAIL |

**S7a and S7b means are NOT comparable to each other** — 40.3 and 43.2 are produced by
different term sets (decision O-3). Compare each scenario across *combos*, never S7a
against S7b. The dashboard header carries this caveat verbatim.

**S7b by reactor** (the adequacy branch, all combos, `adequacy_branch = independent`
per A-W5-f):

| Reactor | S7b score | served fraction | required import | endurance |
|---|---|---|---|---|
| NuScale 4x77 | **100.0** | 1.00 | 0 MW | not applicable — load is served for the whole window, so the term is **absent, not zero** |
| Natrium 345+155 | 26.7 – 34.9 (mean 29.7) | 0.146 | 192 MW | 52.0 – 68.0 h (TES-limited, F0-b) |
| BWRX-300 | **0.0** (raw adequacy 4.3, then A5.3 island-collapse override) | 0.007 | 178 MW | 4.1 – 15.7 h |

NuScale's 100.0 rests on the **assumed** independent-module design basis: 3 of 4
modules ride through, 231 MWe available. Its own `adequacy_score_band` carries the
conservative end — common-cause, 0 MWe, score 7.0 — a **93-point band**. That band is
the single largest assumption in the ranking and it is what a reviewer should attack
first.

**Consequence for A6.0-a.** The NuScale lead is now **7.40 points** (78.70 − 71.30).
A6.0-a's ranking-flip analysis was built on an 8.46-point S7 gap; 7.40 < 8.46, so the
flip margin it reported no longer bounds this dataset. **A6.0-a must be re-read
against the 648-run set before its conclusion is quoted.**

**Targeted studies:** `cct_results.csv`, `n1_results.csv`, `n1_relay_results.csv`,
`s7t_turbine_trip.csv`, `validation_sfr.csv`, `validation_wscc9.txt`,
`v11_null_test_evidence.txt` (deliberately still v11 — it is v11 evidence).

`V13_validation_natrium_s7.png`, `V13_s8_fault_cct.png` — figures embedded by the
validation dashboard.

### 4.2 F4 — the ranking's dependence on A-W5-f, quantified (2026-09-26)

`Track F/F4_common_cause_sensitivity.md` ·
`f4_common_cause_sensitivity.py` · `Track F/f4_common_cause_sensitivity.json`

**No re-simulation.** Module independence is an adequacy question over 24-72 h,
so S1-S6 and S7a are held fixed and only the S7b term moves. Every S7b record
already carries both ends of `adequacy_score_band` (81 of 81), so the study is a
re-scoring of the weighted O-7 mean. **S7b is exactly 0.75 / 7.50 = 10.0 % of
every ranking**, which is what makes a 100-point swing in one cell worth 10.0
points of mean.

Only NuScale's term may move — Natrium and BWRX-300 are single units, so both
ends of their band are the same number and their scores are untouched. Natrium's
71.26 is identical across all three branches, which is a useful internal check.

| Branch | NuScale best | Natrium best | BWRX best | Order | Lead |
|---|---|---|---|---|---|
| **A** independent (published) | **78.66** | 71.26 | 60.61 | NuScale > Natrium > BWRX | 7.40 |
| **B1** common cause, raw band end | 69.77 | **71.26** | 60.61 | **Natrium first** | 1.49 |
| **B2** common cause, A5.3 applied | 68.66 | **71.26** | 60.61 | **Natrium first** | 2.60 |

**The flip is complete.** On both conservative branches, ranks 1-27 are all
Natrium and the first NuScale configuration is at rank 28 — a reactor-level
result, not an artifact of which storage combination leads.

**B2 is the like-for-like branch.** The band ends are raw adequacy, taken
*before* the A5.3 island-collapse override. BWRX-300 sits at 0 MWe in S7b and
its stored score is 0.0 because A5.3 fires; a common-cause NuScale is in exactly
that state, so applying A5.3 to one and not the other would score the same
physical situation two ways. B1 is the literal reading; the two bracket the
answer.

**Break-even — the number to quote instead of a margin:**

| Against | Break-even `p` = P(module independence) | Reading |
|---|---|---|
| B1 | **0.168** | NuScale leads above ~17 % |
| B2 | **0.260** | NuScale leads above ~26 % |

**So the reactor recommendation is conditional, and the condition favours
NuScale.** One would have to believe module independence is less than roughly
one chance in four for Natrium to take the top spot — a strong claim that would
itself need evidence. Every downstream document should state the conclusion that
way rather than as a flat 7.40-point lead. Proposed as **decision F4-a**.

Verified by independent hand arithmetic on all five figures, and physics-checked:
a common-cause NuScale lands in BWRX-300's regime (raw adequacy 2.9-11.1 vs
1.7-7.4, both near-total unserved energy). The 2.9-11.1 spread across NuScale
configurations at 0 MWe is decided entirely by BESS sizing, which independently
confirms F0-b's fix — `ad_endurance` is no longer inert.

**A defect in the study's own first cut is recorded in the note**, because it
moved a number: substituting the band end for *every* reactor undid A5.3 on
BWRX-300 and lifted it 60.61 -> 61.04, for reasons that were bookkeeping rather
than physics. The `branch_applies()` guard prevents it.

### 4.3 F5 — `p` estimated, and A-W5-f closed (2026-09-26)

`Track F/F5_module_independence_p.md` · `f5_module_independence_p.py` ·
`Track F/f5_module_independence_p.json`

F4 left one question: **how likely is module independence actually?** F5 answers
it from operating data. **No published inter-module coupling figure exists** —
EPRI's multi-module survey and NuScale's DCA Chapter 21 both treat it
qualitatively — so `p` is derived, as F0-a derived the mass split.

`p` is **not** a component CCF probability, so alpha factors are the wrong
instrument. Nearly all the mass is in the initiating event: the cause either
lives in one module's own equipment or in a shared system.

**What decides it is the hardware.** Each NPM has *"its own skid-mounted turbine
generator and its own turbine control system"*, its own main steam system, main
condenser and feedwater (FSAR Ch. 10) — so the equipment behind most LWR scrams
is **per-module**. Shared per DCA Table 21-1: the 13.8 kV switchyard, EMVS/ELVS,
DC systems EDSS-C and EDNS, Plant Protection System, Plant Control System,
Ultimate Heat Sink, reactor component cooling water, circulating water, boron
addition, containment flooding and drain, and control-room HVAC.

**The one explicit plant-wide shutdown path:** *"up to six NuScale NPMs share one
CWS"* and *"if a CWS were to fail, it would require all six NPMs tied to that CWS
to be shut down from normal operation."* A 4-module plant is one CWS.

| Basis (PWR initiating events, INL/RPT-22-68129) | `f` | `p` |
|---|---|---|
| 1988-2021, rate | 0.0416 | 0.958 |
| 1988-2021, count | 0.0557 | 0.944 |
| 2012-2021, rate | 0.0547 | 0.945 |
| 2012-2021, count | 0.0796 | **0.920** |

**`p` = 0.920-0.958; floor 0.920 against a 0.260 break-even — 3.5x margin.**
Every shared category is coupled at **1.0**, which maximises `f`: the measured
LWR coupling is 1.0 % (plant-centered LOOP) to 37.8 % (grid-related), so 1.0 is
an upper bound, not an estimate.

**Cross-checked on two independent datasets.** The same arithmetic gives an
existing LWR site **1.31 %** site-wide; ORNL/TM-2014/533 counts **12 dual-unit
trips 1987-1995**, ~1/yr industry-wide, ~**1.2 %**. NuScale's 8.0 % is **6.1x**
the LWR rate — the shared-system penalty is real, quantified, and not large
enough to matter.

**Sensitivity on the unsourceable term.** CWS-originated trips sit inside general
transients (90.5 % of the recent total). With `phi` their share:
`p(phi) = 0.9204 - 0.9048 phi`. The ranking flips only if **`phi` > 0.73** — 73 %
of every general transient traced to circulating water.

**Duration conditioning, bounded.** S7b is conditioned on a 24-72 h outage, and
weather-related LOOP has a 40.98 h mean recovery against 3.5-4.5 h elsewhere, so
site-wide causes are over-represented in the long band. Worst case — all
shared-cause events reach it, module-cause events at F0-a's measured 86.7 % —
gives `p` = **0.909**, still 3.5x the break-even. For `f` to reach the flip
threshold it would need to be **9.3x** the estimate.

**A period-mixing defect in the study's own first cut is recorded in the note.**
F0-a's 4.30E-1 /rcry is a 2016-2020 Bayesian baseline mean, not 1950/2020.04 =
0.965 (the 1988-2021 arithmetic mean). Worse, the script's sanity check *printed*
that 1.0832 was "inside" the 0.43-0.56 band. A check that narrates is not a
check; it is now an `assert`, and the assertion is what caught the mismatch.

**Proposed decision F5-a:** A-W5-f retained and upgraded **`assumed` ->
`derived`**. F4-a's conditional recommendation stands and its condition is now met
with evidence.

## 5. Folder layout

```
Current V13/
  *.py                 all live modules and scripts, flat (bare-name imports)
  *.csv *.txt *.png    current results + validation-dashboard inputs
  dashboard_v13_full.html / _STANDALONE.html
  validation_dashboard_v13.html, project_map_Rev42.html, gate_C_RevS.html
  full/
    runs/              648 run records, architecture A, the sweep of record
                       (F-11 applied 2026-09-28) — needed for --from-runs
    runs_A/            648, the arm-A control from F6 (F-11 applied)
    runs_B/            567, architecture B — permanently islanded (re-run 28 Sep)
    runs_pre_F11_20260928/, runs_A_pre_F11_20260928/,
    runs_B_pre_A2_6_d_stored_20260927/   kept as evidence, not live
    runs_v13_567_windows_safe.zip
    plotly-2.35.2.min.js   the exact build the dashboard targets (2.35.2)
  Track A/             A1-A6 derivation memos, model outputs, regression logs,
                       decision register, W5 freeze memo, one-line, Q13, A5.1a study
  Track C/             C1-C4 notes and every c2_*/c3_* .json result record
  Track F/             every F note, the gate revisions, f11_*.json,
                       F_11_tie_credit_decision.md, F_int_closure_20260928.md
  matlab_anchor/       Track E MATLAB/Octave SFR anchor (3/3 PASS)
  logs/                regression and sweep logs
```

## 6. Rename map (2026-09-23)

| Was | Is now |
|---|---|
| `andes_v12.py` | `andes_v13.py` |
| `andes_v10.py` | `andes_base_v13.py` |
| `andes_v11.py` | `andes_v11_reference.py` *(stays v11 on purpose)* |
| `smr_bess_sim_v10.py` | `smr_bess_sim_v13.py` |
| `generate_dashboard_v10.py` | `generate_dashboard_v13.py` |
| `v12_full_pipeline.py` | `v13_full_pipeline.py` |
| `run_v12_{batch,cct,full,n1,regression}.py` | `run_v13_{…}.py` |
| `make_v12_plots.py`, `make_v12_report.py` | `make_v13_plots.py`, `make_v13_report.py` |
| `rebuild_dashboard_v12.py` | `rebuild_dashboard_v13.py` |
| `batch_v12_*.csv` | `batch_v13_*.csv` |
| `dashboard_v12_full*.html` | `dashboard_v13_full*.html` |
| `validation_dashboard_v12.html` | `validation_dashboard_v13.html` |
| `V12_*.png` | `V13_*.png` |
| `README_V12.md` | `README_V13.md` |
| `00_INDEX_V12.md` | `00_HISTORY_V12.md` |
| `full/runs_v12_567_windows_safe.zip` | `full/runs_v13_567_windows_safe.zip` |

263 references were rewritten across 60 files (root + `Track A/*.py`).

**Not renamed, on purpose:**

- `andes_v11_reference.py` and `v11_null_test_evidence.txt` — v11 evidence.
- `batch_v12_results.csv` where it appears in a dated NOTE comment — that archived
  pre-relay sweep really is named `batch_v12_results.csv`.
- The `Track A/`, `Track C/`, `Track F/` **notes** (`.md`, `.json`). They are dated
  engineering records describing what was run against `andes_v12.py` on a given day.
  Use the table above when reading them. Their **`.py` scripts** were updated, because
  a script that names a module that no longer exists is simply broken.
- The **local aliases** inside the code (`import andes_v13 as v12`,
  `import andes_base_v13 as v10`). Those are shorthand for the model generation each
  module descends from, they appear ~230 times mixed into technical prose, and they
  are invisible outside the source. Renaming them is a safe follow-up **after** the
  regression suite has been run on a machine with ANDES.

## 7. Provenance — read before quoting the dashboard

**Superseded again 2026-09-28 (F-6 / F-int).** Both dashboards were re-rendered by a
generator that now **reads the architecture from the run records** and refuses a store
that mixes them: `dashboard_v13_full*.html` is **architecture A, 648 runs, F-11 applied**,
and states its tie credit; `dashboard_v13_islanded*.html` is **architecture B, 567 runs**.
`validation_dashboard_v13.html` was re-rendered against the 24-check suite — its
hard-coded "5 / 5 PASS" header is now derived from the rows. The dashboard one-line's
**13.8 kV labels on buses 4/5 were wrong** (34.5 kV since A2.1-a) and are fixed — a label,
no number moved. The text below is the 26 Sep account.

**Superseded 2026-09-26.** `dashboard_v13_full*.html`, `batch_v13_full_*.csv` and the
**648** records in `full/runs/` are now the output of the **2026-09-26 sweep, run under
v13 itself** — not the 17 Sep v12-era data this section used to describe. The renders
carry a `v13` label and now earn it: the label and the data agree for the first time.

What the 26 Sep sweep changed, relative to the data every Rev-dated artifact in this
folder quotes:

1. **S7 was split** into S7a (prompt restart, cause known) and S7b (extended 24-72 h
   outage, cause unknown) — F2-b. 7 scenarios became 8, 567 runs became 648.
2. **O-7 weights** — the ranking mean is weighted, not arithmetic. S1-S6 = 1.0,
   S7a = S7b = 0.75, total 7.50, so the scram family is 20 % of every ranking rather
   than the 25 % that splitting S7 would have handed it on arithmetic alone.
3. **O-3, absent not zeroed** — S7b is scored on adequacy terms and omits the transient
   categories entirely. `_category_averages()` takes each category mean over the runs
   that actually carry the term and records the denominator in `n_category_scored`.
4. **F0-b, the Natrium TES is finite.** `ad_endurance` was previously decided by a flat
   decay-heat constant and was inert. It is now storage-limited: Natrium endures
   52-68 h, not 72.

**The previous provenance caveat is retired, and a new one replaces it:** the four
Rev-dated HTML artifacts (`project_map_Rev42`, `gate_C_RevS`, `gate_A_RevM`,
`gate_F_RevE`) were all written on 2026-09-24 and quote the 567-run figures throughout.
Those statements were accurate when rendered, so they are **not** being edited in place
— §4.1 is the current dataset, and the next revision of each artifact is what carries
the new numbers. Until then, quote §4.1, not the gates.

## 8. Verification status

**Current, 2026-09-28: 24 checks, 24 PASS / 0 FAIL / 0 LEAK, one contiguous process**,
Linux, ANDES 1.10.1 / pandapower 3.5.5, `logs/regression_v13_20260928_f11.log`. The 24th
check is **`tie_credit_arch`** (F-11): architecture B gets c = 0 in every region, region
`none` gives 0, the credit is not inert, and every stored S7b record carries the region
the scorer is set to. **Falsified** against the pre-F-11 store ("store disagrees with
scorer: 81 arm-A records"). The account below is the 27 Sep state.

**PASS four times, on three independent platforms** — and the **fourth** run is
the one to quote, because it is the only one that post-dates the F2-c relay
change, the F6 architecture edits, the 648-run sweep **and decision A2.6-d**,
which took the suite from 22 checks to **23**.

| | **Linux re-run, post-A2.6-d** |
|---|---|
| Date | **2026-09-27** |
| Platform | Linux (cloud container) |
| andes / pandapower | 1.10.1 / 3.5.5 |
| How it ran | **all 23 in ONE process**, leak detector live across all 23 |
| Code under test | **post-F2-c, post-F6, post-A2.6-d** |
| Result | **23 PASS, 0 FAIL, 0 LEAK** |
| Log | `logs/regression_v13_20260927_alarmfix.log` |

**One caveat on it, stated rather than buried:** with no run store present in that
container `metric_budgets` fell back to its weaker mode — *one fresh S7 run*
instead of the 648-record assertion. The store-wide budget check was run
separately on 27 Sep over **1,863 records across all three stores** and passed,
and **A2.6-d changes no metric term** — only `weighted_score` and `verdict` — so
the two together cover it. **A full-store `metric_budgets` on Windows is still
the cleaner evidence.**

The three earlier runs, for the record:

| | Linux run | Windows run | **Linux re-run** |
|---|---|---|---|
| Date | 2026-09-23 | 2026-09-24 | **2026-09-27** |
| Platform | Linux (sandbox VM) | Windows 11, native | **Linux (cloud container)** |
| Python | 3.10.12 | 3.14.2 | **3.11.15** |
| andes / pandapower | 1.10.1 / 3.5.5 | 1.10.1 / 3.5.5 | **1.10.1 / 3.5.5** |
| numpy / scipy | 2.2.6 / 1.15.3 | 2.4.6 / 1.16.3 | **2.4.4 / 1.16.3** |
| How it ran | checks 1-14 one process, 15-22 individually (180 s cap) | all 22 in ONE process | **all 22 in ONE process** |
| Code under test | pre-F2-c | pre-F2-c | **post-F2-c, post-F6** |
| Result | 22/22 PASS | 22/22 PASS, 0 FAIL, 0 LEAK | **22/22 PASS, 0 FAIL** |

*(These three ran the 22-check suite. The 27 Sep post-A2.6-d run above is the 23-check one.)*

### The 2026-09-27 run — what it clears

It is the first suite run on the code as it stands. Both earlier runs pre-date
**F2-c** (the relay signal moved from `GENROU.omega` to `island_freq` at
`RELAY_BUS`) and **F6** (the architecture parameter). Ordering confirmed by
timestamps: `logs/regression_v13_20260924_windows.log` is 24 Sep **20:03**;
`andes_v13_pre_f2c.py` — the pre-F2-c backup — is 24 Sep **20:59**, so F2-c
landed 56 minutes *after* the last recorded suite run.

**`metric_budgets` was extended beyond what the suite itself does.** With no run
store present the check falls back to one fresh S7 run, which is what the cloud
run exercised. The run-store path was then executed separately against **all
three stores — 648 + 648 + 567 = 1,863 runs — with all 28 budgeted terms present
and every one within budget.**

**The F6 edits are inert here by construction, not just by measurement.** Both
touch points read `scenario.get("arch_islanded_always", False)`; no regression
scenario sets that key, so each expression reduces to its original form. The arm A
control proves the same thing empirically over 648 runs.

Log: `logs/regression_v13_20260923.log` and `logs/regression_v13_20260924_windows.log`.

**The Windows run is what closes this.** It was a single process with the
suite-level state-leak detector live across all twenty-two checks, so the ordering
concern behind the old 14+8 caveat — that a check passing alone can fail in-suite,
as `load_model_zip` once did — no longer applies. No leak was reported.

### Cross-platform agreement — the part worth quoting in a review

The two runs are not the same environment repeated. They differ in operating
system, Python minor version, and every compiled numeric library. Comparing every
figure both runs print:

| Check | 2026-09-17/23 | 2026-09-24 Windows | 2026-09-27 Linux |
|---|---|---|---|
| `wscc_anchor` gen-2 first swing | 83.4 deg | 83.4 deg | 83.4 deg |
| `sfr_anchor` ROCOF / settle error | 0.7% / 1.9% | 0.7% / 1.9% | 0.7% |
| `storage_null` nadir with / without droop | 57.953 / 47.332 Hz | 57.953 / 47.332 Hz | 57.953 / 47.332 Hz |
| `storage_bidirectional` f_max | 61.0712 Hz | 61.0712 Hz | 61.0712 Hz |
| `scram_cap` mech power @45 s | 17.4 MW | 17.4 MW | 17.4 MW |
| `load_model_zip` Z / I / P nadirs | 55.1512 / 55.2390 / 55.3238 | 55.1512 / 55.2390 / 55.3238 | 55.1512 / 55.2390 / 55.3238 |
| `collapse_recorded` natrium score | 57.3 | 57.3 | 57.3 |
| `shed_effective` A4-c-3 natrium nadir | 58.6632 Hz | 58.6632 Hz | **58.6278 Hz** |
| `shed_effective` A4-c-3 nuscale nadir | 59.6635 Hz | **59.6634 Hz** | 59.6635 Hz |
| `metric_budgets` | 567 runs, 24 terms in budget | 567 runs, 24 terms in budget |

*(`metric_budgets` asserts over whatever is in `full/runs/`. Both regression runs above
pre-date the 26 Sep sweep, so both saw 567 records; re-running the suite now would
assert over 648. The check has not been re-run since the sweep — see §10.)*

**Two figures move, and each has a different and known cause.**

The **nuscale** nadir differs by **0.1 mHz** on Windows only — both Linux runs give
59.6635 and Windows gives 59.6634. Floating-point accumulation across BLAS and
numpy builds, four orders of magnitude inside the 59.3 Hz UFLS pickup the check
asserts about.

The **natrium** nadir moves **58.6632 -> 58.6278 Hz, −35.4 mHz**, which is 350x the
nuscale drift and is *not* floating point. It is **F2-c**: the relay signal moved
from `GENROU.omega` to `island_freq` at `RELAY_BUS`, a change recorded as moving
**108 traces by 6-50 mHz while moving no scores**. 35.4 mHz sits inside that band,
the timestamps put F2-c after the last recorded run, and the check still passes on
its own criterion. **Attributed, not dismissed** — but it means the 23/24 Sep
figures are pre-F2-c and the 27 Sep column is the current one.

That is a reproducibility claim worth making in a design review: **the model's
conclusions do not depend on the machine it runs on.**

### Everything else verified

- All 80 `.py` files compile; import graph resolves.
- No residual references to any old module or artifact name in live code.
- `make_validation_dashboard.py` and `Track A/a51a_duration_study.py` run end-to-end.
- 567/567 run records at the time of the 23-24 Sep verification; **648/648** in the
  current store, `andes_trace` present, no Windows-unsafe filenames.

`Current V12/` can now be archived.

## 9. Left behind in `Current V12/`

- Every `*.bak*`, `*.prev`, `*.prefix` (23 files).
- `gate_C_RevA` … `gate_C_RevQ`; `project_map_Rev39`, `Rev40`, `project_map_v12.html` + its four backups.
- `dashboard_v12.html` (2026-08-30 subset run), the stale 2026-08-31 dashboards,
  `dashboard_v12_full_A6_0.zip`, `dashboard_v12_full_STANDALONE.zip`.
- `__pycache__/`, empty `acache/`.
- From `Track A/`: the 24 project-map revisions, 3 gate revisions, one `.bak`, and the
  older 2026-09-09 `a26_protection_recheck.py` (the 2026-09-10 copy is here instead).

## 10. Open after the 2026-09-26 sweep

Ordered by what a reviewer would hit first.

| # | Item | Why it is open |
|---|---|---|
| 1 | ~~Regression suite not re-run since the sweep~~ **CLOSED 27 Sep** | Re-run twice on 27 Sep — once on the sweep code (22/22) and once after A2.6-d (**23 PASS, 0 FAIL, 0 LEAK**, one process). **Residual:** in that container `metric_budgets` ran its one-fresh-S7 fallback, so the 648-record assertion is covered only by the separate store-wide budget pass. See §8. |
| 2 | ~~**F-11 — does S7b credit the grid tie?**~~ **DECIDED 28 Sep (Nathan): partial, per region** — see §11. *Original entry, as written:* | `evaluate_s7b_adequacy` takes **no architecture and no grid argument**: `ad_import` penalises the *requirement* for import whether or not a tie exists to supply it, and `ad_unserved` counts only firm generation plus storage. So **arm A — the grid-parallel architecture — is scored across its single most grid-dependent scenario, a 24–72 h reactor outage, as though it had no grid**, and the +0.00 A/B delta is evidence that only one architecture is modelled rather than that S7b is architecture-independent. **Sensitivity, crediting the tie fully in arch A: Natrium's S7b 29.7 → 94.0, BWRX 0.0 → 73.4; best-combo means NuScale 78.66 (unchanged), Natrium 71.26 → 77.61, BWRX 60.61 → 68.02. A6.0-a survives but its margin collapses from 7.40 points to 1.05** — a tighter sensitivity than anything F4 or F5 examined. And the two layers disagree: the sweep gives the tie **zero** credit, F3's time-to-power model gives it **1.0**. **This one MOVES PUBLISHED FIGURES and needs a re-run**, so it is a decision before it is work. `claude/F2_b_closure_and_dispositions.md` §5. |
| 2b | **A6.0-a is superseded, and SETTLED** | Its ranking-flip margin was an 8.46-point S7 gap; the measured lead is 7.40. F4 replaced the instrument with a **break-even** (§4.2) and F5 then **met it with evidence** (§4.3): module independence carries ~0.92 against a 0.26 threshold. A6.0-a's open question is closed; its arithmetic is superseded and should not be quoted. |
| 3 | ~~Four Rev-dated artifacts quote 567-run figures~~ **PUBLISHED 27 Sep** | `project_map_Rev43`, `gate_C_RevT`, `gate_A_RevN`, `gate_F_RevR` are live, each verified as a superset of the page it replaced. **Two residuals: the shares are still version-PINNED**, so a reader sees the old revision until Nathan moves the pin; and all four carry F6's **−4.61** islanding penalty, superseded within the hour by A2.6-d to **−2.31**. Not re-published for that alone — see `claude/F6_gate_publish_tracker.md`. |
| 4 | ~~Estimate `p`~~ **CLOSED by F5, 26 Sep** | `p` = **0.920-0.958**, conservative floor 0.920, against F4's 0.260 break-even — a **3.5x margin**. A-W5-f upgraded `assumed` -> `derived`. See §4.3. Residual: `phi`, the share of general transients originating in the shared circulating water system, is unsourceable; the bound shows it would have to exceed 0.73 to matter. |
| 5 | **O-11** | Natrium x S7 crosses UFLS stage 2 at sweep ratings, against a frozen stage-1-only criterion. |
| 6 | **O-16** | Natrium 45.0 to 32.6 threshold unresolved. |
| 7 | **Salt / sodium trace heating** | Load figure still unsourced. Provenance class `unsourceable` until a primary figure is found. |
| 8 | **A4-f — proposed, not decided** | `UFLS_S1` also sets `cb_tripped`, so a stage-1 shed costs the 30-point `CB_PENALTY` on top of what the unserved and frequency terms already charge — while **A4-c-3 deliberately accepts stage 1 on Natrium** as the shed policy. 54 runs in each arm. Take it with **A4-d**; both need a re-score, and scoring is **not** a pure function of the stored record (ten fields absent, `cat_ess`'s 15 points among them), so today that means a re-run. `claude/A2_6_d_alarm_not_a_trip.md` §8. |
| 9 | **Xenon "~2500 pcm"** | Should be replaced. Published equilibrium worths are 2800 and 3000 pcm; the GE transient figure is 4000 pcm. The number in the notes matches none of them. |

## 11. Track F closed — F-11, F-12, arm B, both dashboards (2026-09-28)

Records: `Track F/F_11_tie_credit_decision.md`, `Track F/F_int_closure_20260928.md`,
`Track F/f11_tie_credit.json`, `f11_s7b_by_region.json`, `f11_impact.json`,
`f6_arch_compare_20260928.json`, `armB_rerun_check.json`.

| Item | Result |
|---|---|
| **F-11** | Architecture A's S7b credits the tie at **c = 1 − u_phys − κ·h_curt/8760**, a **regional parameter** (`S7B_TIE_REGION`, default ERCOT). ERCOT **0.9956**, PJM-interim 0.9077, PJM-firm 0.9984, other ISO 0.9979 — `derived` on **assumed** κ and u_phys. **c is a chosen basis region, not a model output.** Architecture B: c = 0. Region `none` reproduces the pre-F-11 scorer bit-for-bit (243 records × 13 fields, 0 mismatches). |
| What moved | Verdicts 240/327/81 → **267/327/54**; Natrium S7b 29.7 → 93.8; NuScale's lead over Natrium 7.40 → **1.09** (never below 1.06 at any c — the reactor order cannot flip). BWRX-300 does not move: A5.3 zeroes a collapsed island whatever the energy balance. |
| **F-12** | The grid-forming inverter is **not** credited in `_shed_deficit_mw` — stored energy, not firm generation. Off by default; nothing moves. |
| Arm B re-run | 567/567, 0 errors. Prediction written first — exactly the 54 alarm-only S7a runs move, each by exactly +30.0 — **held**. |
| A/B comparison | Islanding penalty **−4.77** over 81 configurations = −2.31 voltage support + −2.47 S7b import. Per reactor: NuScale −2.80, **Natrium −9.01**, BWRX-300 −2.47. Reactor order NuScale > Natrium > BWRX-300 in both arms. |
| Suite | **24/24**, new check `tie_credit_arch`. |
| Tenth layer-disagreement instance | Dashboard one-line labelled buses 4/5 at 13.8 kV; fixed in the generator. |
| Still open (not Track F's) | Repair-limited outages (mode 3) in no layer; no cold black start from a dead campus; A4-f / A4-d; C2.1-a / C2.1-b; the S6 transition frequency (Track D); re-verify PJM co-location terms before quoting PJM-interim. |

## 12. Track D opened (2026-10-01)

Six input decisions by Nathan — 275 MW inverter (D-1), ≤ 20 ms direct transfer trip (D-2), lost energy priced as GPU time at ~$900–4,250/MWh (D-3), the CB penalty on every protection operation (D-4), a no-export grid connection (D-5), UFLS timing inside the NERC/IEEE envelope (D-6). Record: `Track D/D0_decisions_20261001.md`. Gate with time allocation and a working-session log: `Track D/gate_D_RevA.html` (14 sub-steps, 46 h budget over W6–W11).

**D0-b (1 Oct).** 250 MW holds the checkpoint with no shed only if the stage-1 delay is ≥ 13.5 cycles. Nathan chose to design to the worst case (6 cycles): **D-1 stays 275 MW**, D-6 design basis 6 cycles. `Track D/D0_b_ufls_delay.md`.

**A4-e (1 Oct) — D-4 live.** The relay events the ANDES loop already computed (6-cycle UFLS, bus-8 island signal) were discarded before scoring; they are now hard `cb_events`. Prediction held (one BWRX S1 run fewer than predicted: a 0.1 mHz dip shorter than 100 ms). New regression check `relay_events_charged`. S4 (black start) now FAILs for every configuration: the +100 MW mass power-on trips UFLS stage 1 everywhere. `Track D/a4e/A4e_result.md`.

**D0-c to D3 (1 Oct) — Track D 13 of 14.**

Five research notes are in `Track D/research/`, sourced and dated, with provenance on every claim. The economics model is `Track D/trackd_model.py`; `trackd_export.py` builds `trackd_model.xlsx` and the figures from it. It was independently reviewed, and six fixes were applied before publishing.

Results:
- **D0-c — the 20 ms shed is achievable but unproven.** The margin is 0–14 ms, using a solid-state breaker on the row feed.
- **D0-d — the D-5 FERC rationale was corrected.** Firm backup service costs $0–17 M/yr in ERCOT and $49–74 M/yr in PJM. The ERCOT under-frequency relay delay limit was found: ≤ 30 cycles.
- **D1 — CAPEX.** NuScale, architecture A, IT excluded: $8.0–9.1 B (P10–P90).
- **D2 — cost of power.** All-in power is $243–291/MWh. The grid supplies it for $47–94, and grid plus a nuclear PPA for $88–144. **On cost alone the on-site reactor loses.**
- **D3 — ride-through.** Sell a ladder of MW tiers, not a price per minute.

Six decisions are open for Nathan; they are listed at the end of `Track D/D0_decisions_20261001.md`.

Notes: `Track D/D0_c_shed_mechanism.md`, `D0_d_no_export.md`, `D1_capex.md`, `D2_cost_of_power.md`, `D3_ride_through_cost.md`. Database: `Track D/D1a_unit_cost_database.csv`. Track D gate Rev C; project map Rev 50.

## 13. Track G opened (2026-10-05)

**Storage sized to the reactor.** Nathan kept every 250 MW result of record and opened Track G to size the campus as a fraction of each reactor's output (whole halls of 31.25 MW facility load, ~60-100 %), in both architectures, and solve for the minimum grid-forming inverter MW, battery MWh and fast-layer MW that pass the current criteria. Decisions G-1 to G-5; prediction written before any run (NuScale's post-scram deficit is zero at <= 7 halls, so a cliff between 7 and 8 halls; BWRX-300 linear; Natrium in between). Scoping found 35 lines in four modules carrying a 250 MW-specific value - G1 makes campus size a parameter and must reproduce the sweep of record at 8 halls (`campus_scale_identity`). Record: `Track G/G0_scope_and_decisions.md`. Gate: `Track G/gate_G_RevA.html`. Project map Rev 51 (Track G workbench tab).

**Dashboard display change (2026-10-05, Nathan).** All seven MW readouts on the dashboard one-line (SMR, b5 ESS, b6 cooling, b7 network, b8 GPU, b9 BOP, fast layer) now show hundredths (`toFixed(2)`) instead of whole MW, so BOP reads 0.30 MW rather than rounding to 0. Edited in place in `generate_dashboard_v13.py` and all six rendered dashboards (full, islanded, combined, each with its standalone twin) plus the standalone zip. Display only - no data, score or run record changed. BOP is genuinely 0.3 MW (A1.4-c); distribution losses (~3.6 MW) are carried in the network impedances, not on the BOP bus.

**G1 closed (2026-10-05).** Campus size is a parameter: `campus_scale.py` (`CAMPUS_HALLS`, default 8) applied at four boundaries - scenario MW, runtime tier derivations, per-hall banks/feeders/ANDES branches, campus-referenced scoring constants - with the cache key tagged off the basis. 8 halls is the published model: 21/21 pandapower tables and 624/624 ANDES parameters equal the pre-G1 code; 24/24 fresh-ANDES runs (3 reactors x 8 scenarios) identical to pre-G1 and to the sweep of record. Suite **26/26, 0 LEAK**, one process (cloud, 24-record store - see caveat) with new check `campus_scale_identity`, falsified four ways. Record: `Track G/G1_campus_parameter.md`. Two items handed to G2: the A4-c-3 shed changes mechanism across the NuScale threshold, and above-rating points need storage before the trip.

**S7b display fix (2026-10-05, Nathan).** The dashboards only knew the five transient categories, so S7b (scored on adequacy, O-3) showed dashes and "not scored" beside its score. A self-contained `S7b ADEQUACY DISPLAY` JS block now wraps `renderCategoryCards`, `renderSubMetrics`, `renderScoreBreakdown`, `renderDetailText` and (combined page) `renderArchDiff`: when `score_basis == 'adequacy'` they show energy served /40, required import /30, endurance /30, and the conservative case (`adequacy_score_band.common_cause_0mw`, 0 if collapsed) beside the design-basis score; the heatmap gains `adq_design` / `adq_cons` views computed in the page from the run records. Inserted before `// Init` in `generate_dashboard_v13.py` (backup `generate_dashboard_v13_pre_s7bdisp.py`) and in all six rendered dashboards; zip rebuilt. Display only - no score, verdict or run record changed. Verified in headless Chromium (combined + full standalone, no JS errors). Project map Rev 54 (artifact Version 65) adds a "The 8 scenarios" tab.

**G2 closed (2026-10-05).** Decision G-9 (Nathan): size ladders, not a bisection solver. 277 runs (`g2_ladder.py` 225, `g2_fast.py` 52) plus `g2_energy.py`. Anchor reproduced to the decimal (BWRX-300 8 halls: 250 MW uncallable -13.1 mHz vs +/-25.1; 275 MW +50.0). Minimum grid-forming INVERTER (not reactor): BWRX-300 200/250/275/300/300 MW at 6-10 halls; Natrium 225/200/200/175/175 at 7-11 (falls as the deficit shed grows); NuScale 50 MW flat at 6-10 (needed for S1, not the scram, at 8-10). No flywheel needed at any point once a former is installed (supersedes the 42.5 MW flywheel recommendation for grid-forming designs); a 25 MW former collapses where 0 MW does not. Battery energy set by the 0.5 C floor everywhere (100-600 MWh vs duties <= 30 MWh). Record: `Track G/G2_size_ladders.md`; results `Track G/g2_*.json`. Project map Rev 55 (artifact Version 66), Track G gate Rev D. G3 next: the catalogue at 6/8/10 halls, both architectures, for the dashboard.

**G3 closed (2026-10-06).** The 81-combination catalogue at 6 and 10 halls in both architectures: `g3_catalogue.py` -> `full/runs_A_h6` (648), `runs_B_h6` (567), `runs_A_h10` (648), `runs_B_h10` (567); 2,430 runs, 0 errors, each record stamped `campus_halls`/`campus_mw`/`architecture`. 8 halls stays the sweep of record. Reactor order NuScale > Natrium > BWRX-300 at every size and arm (A means 77.5/75.8/57.9 at 6 halls, 74.2/69.9/54.9 at 8, 70.5/65.7/49.5 at 10). At 10 halls BWRX-300 trips UFLS on S1 in 27/27 and NuScale's S1 mean falls 73.1 -> 59.6; slow-ESS spread rises 0.7 -> 2.7. Dashboards: `dashboard_v13_combined_h6.html`, `_h10.html` (+ `_STANDALONE`), built by `gen_campus_dash.py N` (gen_merged_dash unchanged); every combined page, including the 8-hall one (bar added in place; pre-edit copies `*_pre_G3bar.html`), carries a campus-size bar linking 6 / 8 / 10 halls. Display only on the 8-hall page. Record: `Track G/G3_catalogue_by_size.md`. Project map Rev 56 (artifact Version 67), Track G gate Rev E. G4 next.

**G4 and G-int closed - Track G complete (2026-10-06).** `Track G/g4_economics.py` re-runs `Track D/trackd_model.py` (unmodified) at all 15 campus sizes with G2's minimum storage (no flywheel, battery = 2 h x inverter); anchor exact (record configuration $243-291/MWh, mid 265.09). The cheapest campus fills the reactor for every reactor in both architectures: each hall cuts all-in cost $20-44/MWh in A. NuScale A/ERCOT P10-P90: $232-278 at 8 halls, $208-249 at 9, $190-227 at 10 (above rating). G2's storage alone saves NuScale ~$12/MWh. Filled, the reactor still costs 1.3-2.6x grid + nuclear PPA. Recommended (Nathan to decide, open question G-q4): NuScale 9 halls, 50 MW grid-forming inverter, no flywheel. Report section `Track G/G_report_section.md`; suite 26/26, 0 LEAK (`Track G/logs/regression_v13_20261006_gint.log`). Correction: G2's NuScale 9-10 hall note named the 61.2 Hz inverter OF1 pickup; the threshold crossed is the 60.6 Hz PRC-024 generator boundary (fixed in G2_size_ladders.md). Project map Rev 57 (artifact Version 68), Track G gate Rev F.

**Track G sizing dashboard (2026-10-06, Nathan: "a page of its own").** `dashboard_v13_trackG_sizing.html` (59 kB, self-contained, works offline), built by `Track G/gen_trackG_dash.py` from `Track G/trackG_dash_template.html` and the stored G2/G4 results only (`g2_ladder.json`, `g2_fast.json`, `g2_energy.json`, `g4_results.json`) - nothing re-simulated. Pick a reactor, a campus size and a cost basis (A ERCOT / B islanded): minimum inverter, battery MWh, fast layer, cost and storage CAPEX tiles; the inverter-rating ladder for that point (margin vs ripple, pass/uncallable/fail/collapse); minimum inverter vs campus size for all three reactors; all-in $/MWh vs campus size with P10-P90 bands; the fast-layer runs; energy duties; a table of all 15 points. Links to the 6/8/10-hall catalogue dashboards; every combined dashboard's campus bar now links back to it (added in place; `gen_campus_dash.py` updated to match). Regenerated on this machine: data identical to the cloud build.

**G5 - the full run (2026-10-06/07, decision G-10, Nathan: "a full run of both architectures, all iterations of SMR/ESS, all iterations of campus size").** 4,725 new runs, **8,370 records in all, 0 errors**: the 81-combination catalogue at 7, 9 and 11 halls (`g3_catalogue.py` -> `full/runs_{A,B}_h{7,9,11}`), and the grid-forming option at every size 6-11 (`g5_gfm.py` -> `full/runs_{A,B}_h{N}_gfm`, combos 82-93 = 3 reactors x {supercap, flywheel, both, none} with that reactor's G2 minimum inverter, battery 2 h x inverter). Three new inverter ladders: NuScale 11 halls 50 MW, BWRX-300 11 halls 300 MW (current-limited), Natrium 6 halls 250 MW (`Track G/g5_ladder_*.json`, `g5_fast_*.json`, `g5_minima.json`). New switch `andes_v13.GFM_SLOW_DEFAULT_MW` (None by default = published model; when set: REGF1 former replaces the slow plant, 1/240 s step, island BusFreq, 20 ms shed, 58.7 MW x K checkpoint retain, `GFM_OVERCURRENT` hard event above 1.2 pu); pipeline sets/clears it from the ESS `gfm` flag. Guarded by the 27th check `gfm_option_switch`; suite **27/27, 0 LEAK** (`Track G/logs/g5_regression.log`). Pre-G5 code in `Track G/pre_G5_backup/`. Stores were built in the cloud and copied here as zips (`full/_g5_zips/`, kept as a backup; safe to delete).
Findings (`Track G/G5_results.md`, ranked by `Track G/g5_analyse.py` from compact rows made by `g5_extract.py`): with a grid-forming inverter **Natrium leads grid-parallel at 6-10 halls** and is the only zero-fail design at 6-9 (78.4-81.6, inverter + both fast layers); **NuScale leads islanded at every size**, and its largest zero-fail campus is **7 halls** (S4 fails from 8 halls with any storage); **the G2 minimum needs a fast layer in the scenario of record** (S7a trips stage 1 by 10-20 mHz without one) - G2 finding 1 revised; NuScale's 100 MWh runs out above its rating; BWRX-300 S7a fails everywhere. The 6/8/10-hall catalogue reproduces G3 exactly. Economics of the G5 designs: `Track G/g5_economics.py` -> `g5_econ.json` (trackd_model unmodified; supercap priced at the flywheel $/kW, stated).
Dashboards: `dashboard_v13_combined_h6.html` ... `_h11.html` (+ `_STANDALONE`), `gen_campus_dash.py N` for N = 6..11 - catalogue + grid-forming combos, a 6-11 size switch on every page, a notice for combinations that were not run. 8 halls: `dashboard_v13_combined_h8.html` (record + grid-forming); the record page `dashboard_v13_combined.html` is unchanged apart from its campus bar (pre-edit copies `*_pre_G5bar.html`). `dashboard_v13_trackG_sizing.html` gains the G5 points and a scenario-of-record table (pre-G5 generator/template in `Track G/pre_G5_backup/`). Project map Rev 59 (artifact Version 70), Track G gate Rev G. Open: G-q4, the campus size - Nathan's.

## 14. Open questions closed (2026-10-07)

Nathan: "look at all of the open questions tab and close any that are outstanding". The work was done for every row except A4-d's re-sweep. G-q4 is left open ("leave it open for now"). Every report date (12 Aug, 10 Oct, 4 Nov) is assumed met: the written report and the academic portion are the team's, outside this project, and this project's deliverable is the dashboard. **The project map's Open questions tab went from 14 rows to 2.** Index: `Track A/OPEN_closeout_20261007.md`.

| Row | Answer | Record |
|---|---|---|
| Q9 | Yes: transfer trip -> GOOSE -> solid-state breaker at the row feed, ~6-20 ms (D0-c). Vendor RFIs and a HIL bench test are carried as verification. | `Track D/D0_c_shed_mechanism.md` |
| A2.6-c | Protection scope statement filed: three timescales and the out-of-scope list. | `Track A/A2_6c_protection_scope_statement.md` |
| A4-e | Dispatch-layer UFLS fractions made a named tunable, `smr_bess_sim_v13.UFLS_DISPATCH_SHED = (0.07, 0.14)`, with identical default behaviour (backup `Track G/pre_G5_backup/smr_bess_sim_v13_pre_A4e_recon.py`). 29 stratified re-runs at (0.10, 0.25): 0 verdict changes. Align with the A4-d re-sweep. | `Track A/A4e_ufls_reconciliation.md`, `a4e_recon_test.py`, `a4e_recon/` |
| A8, A8-a, A8-b | Harmonic study (`a8_harmonics.py` -> `a8_results.json`, `a8_scan.png`). The PCC fails IEEE 519 only with coherent summation (h11/h13) and passes with IEC diversity. A Dyn1/Dyn11 split halves TDD. 480 V resonance at 1.23-2.75 kHz. F_HL 1.29-2.58. Response: shelf iTHD <= 5 % clause, Dyn1/Dyn11 split, grid-forming active damping, a reserved 6-15 MVA active-filter position (~$1-4 M), measurement on hall 1. IEEE 519 Tables 3 and 4 were entered from recall; verify against the standard. | `Track A/A8_harmonic_study.md` |
| A5.1-a / b / c | (a) Retired by F0. (b) The same 62.5 MW loss on all three reactors (`a51b_controlled_loss.py`): nadirs 59.415 / 59.507 / 59.348 Hz (NuScale / BWRX-300 / Natrium), so BWRX-300 is best. (c) C2.4 + D-1 + D-2 + G5. | `Track A/OPEN_closeout_20261007.md` |
| A6.0-c | `validate_sfr.py` now runs on the wrapper's switch (`SEC_ENABLED = False`): settle error -1.9 to -2.4 % deadband-corrected (it read 102.9 %), ROCOF 1.7-2.4 %. `matlab_anchor/gen_ref_trace.py` repaired (module names, path, `andes_ref/`). Octave 3/3 PASS. Suite **27/27** (`Track A/logs_regression_20261007.log`; previous results file kept as `Track A/pre_A6_0c_regression_results_20261001.txt`). `validation_dashboard_v13.html` rebuilt on this machine. | `Track A/A6_0c_anchor_rebuild.md` |
| F-m3 | The carried 105 h/yr understates forced outage by 135-285 h/yr. Cost: +$0-1/MWh grid-parallel, +$45-95/MWh islanded single units, +$3-6 NuScale. Published as a sensitivity, not merged. | `Track F/F_m3_repair_outages.md`, `f_m3_repair_outages.py` |
| F-bs | Cold black start from a dead campus (`f_bs_cold_black_start.py`, ANDES under the G5 switch, 41 runs). The block limit is frequency, not current: ~1/3 of the inverter rating at 2 % droop, ~1/2 at 0.5 % or isochronous. A 275 MW inverter restores 250 MW in 4 x 75 MW blocks over 90 s; NuScale's 50 MW tops out at ~48 MW. Energy decides it: reactor first, with ~16-20 MW of dedicated black-start generation in architecture B (~$18-50 M; already counted for BWRX-300). Inrush needs soft energisation. | `Track F/F_bs_cold_black_start.md` |
| FAIL 2 | Adiabatic is the design basis, with dry-only as a site option. Either costs < 0.5 % of the cost of power. The reactor condenser (~14x the campus water) is recorded as a siting criterion. | `Track D/FAIL2_water_option.md` |
| MS | Closed by Nathan's instruction. | - |

**Still open:** G-q4 (Nathan), A4-d (needs its own re-sweep). Project map **Rev 60** (artifact Version 72, local `project_map_Rev60.html`). Track G gate **Rev H** (`Track G/gate_G_RevH.html`), which adds F-m3 and F-bs as inputs to G-q4. The 250 MW sweep of record is unchanged.

## 15. Open-items audit and Nathan's Track D decisions (2026-10-07, later)

**Correction to section 14.** Its "14 open -> 2" counted only the rows on the map's Open questions tab. An audit of the track records found about 30 open items that tab never listed, including five Track D decisions that were Nathan's (1 Oct). Every one now has a disposition: `Track A/OPEN_audit_20261007.md`. **Open now: 5:** G-q4, D-2-b (new) and A2.3-d (Nathan); A4-d (re-sweep); D-q2, the commercial claim (Phase 11). Project map **Rev 61** (artifact Version 73, local `project_map_Rev61.html`), with a new layer 10 on the Open questions tab.

- **Nathan decided (7 Oct):**
  - D-5 rewrite + battery ramp addendum: adopted.
  - D-2 row-feed amendment: not adopted as written. The device that delivers the 20 ms shed is now open item **D-2-b**, and Q9's "yes" depends on it.
  - A2.3-d 2 x 200 MVA / 12 %Z / split spec: not adopted as written (stays open).
  - Cost basis: each reactor's published life. All three are 60 yr, so nothing moves. Vendor CF now sets the nameplate LCOE. Natrium 80 yr is a sensitivity.
  - S6: hourly. New `t6_loss_of_life` line, +$0.03-0.09/MWh.
  - Commercial claim: deferred to Phase 11.
  - Recorded in `Track D/D0_decisions_20261001.md` and `Track D/D2_cost_of_power.md`.
- **Code:**
  - `andes_base_v13.run_tds` fixed (F2-c O-10; backup `Track A/pre_O10_andes_base_v13.py`). Suite 27/27, every line identical (`Track A/logs_regression_20261007b_O10.log`). Production was never affected.
  - `Track D/trackd_model.py` gains per-reactor life/cycle/CF and the T6 term (backup `pre_reactor_basis_trackd_model.py`). Outputs and the xlsx regenerated; previous set in `Track D/pre_reactor_basis_outputs/`.
  - `Track G/g4_economics.py` and `g5_economics.py` re-run, and `dashboard_v13_trackG_sizing.html` regenerated (+$0.03-0.08/MWh; previous copies in `Track G/pre_G5_backup/*_pre_reactor_basis*`).
- **Studies:**
  - `Track A/a23d_bus4_aic.py`: A2.3's 4 % margin came from an underived main-transformer impedance. The real exposure is the utility short-circuit level.
  - `Track A/a25b_upstream_z_sens.py`: deriving L_SMR / L_MV / L_ESS moves no verdict in 24 ANDES runs (<= 0.6 points, <= 20 mHz). A2.5-b closed.
  - A2.5-c sourced: busway 17.9-22.5 uOhm/m, 2.2-2.8x the assumption, +0.5-0.7 MW loss; the decision holds.
  - O-11 answered; O-17 bounded (0.1-1 MW).
  - Xenon corrected in `Track F/F_scope_and_S7_split.md` and `F_TRACK_KICKOFF.md`.
  - IEEE 519 tables verified.
  - PJM co-location re-verified (FERC 18 Jun 2026).
  - A2.6-c and `OPEN_closeout_20261007.md` corrected where they stated the D-2 amendment as adopted.
- **New caveat on G-q4:** NuScale's 77 MWe/module is gross. One-module-out net output (~219-222 MWe at ~5 % station service) is level with the 7-hall campus (218.7 MW).

## 16. Conclusions tab and Nathan's three answers (2026-10-13)

- **New: `Conclusions/conclusions_stats.py` → `conclusions_stats.json`.** Reads the stored G5 compact rows only (`Track G/g5_rows_device.json` + `g5_rows_cloud.json`, 8,370 runs, 1,116 configurations); nothing re-simulated. Feeds the project map's new **Conclusions** tab: reactor explains 97.7–99.8 % of catalogue score variance at 6–10 halls (slow ESS 6–10 % at 11 halls); 47 of 1,116 configurations pass every scenario, 36 of them NuScale at 6 halls, and all 9 above 6 halls carry a grid-forming inverter; the 8-hall record recounted at 267 / 213 / 168.
- **G-q4 closed (Nathan):** "I want all of the scenarios to be run, I don't want to choose just one." No single size goes into the design; all sizes 6–11, every reactor and both architectures stay on the dashboard. Not yet run: the grid-forming inverter at 1.25× / 1.5× its minimum (G5 §6).
- **D-2-b (Nathan): get the rack power-brake latency from a vendor.** No published latency exists; published depth suggests a brake removes about half of a rack's power. Request: `Track D/D2b_vendor_RFI_rack_brake.md`. Open until a vendor answers.
- **A2.3-d worst case computed:** `Track A/a23d_worst_case.py` → `a23d_worst_case.json`, record `Track A/A2_3d_worst_case.md`. Infinite utility bus, −7.5 % Z, inverter 1.5 pu, X/R 40: only a split bus with ≥ 0.30 pu per section fits 40 kA gear; 2 × 200 MVA / 15 %Z / split = 32.8 kA. Adoption is Nathan's.
- Project map **Rev 62** (artifact Version 74, local `project_map_Rev62.html`). **Open now: 4** — D-2-b (vendor), A2.3-d (Nathan), A4-d (re-sweep), D-q2 (Phase 11).

## 17. A1.9 — GPU tier on the rack count (2026-10-14)

Nathan's decision: the GPU tier is the **199.9 MW** rack count, not the 211.4 MW
nameplate fill. Scenarios cap GPU at 199.9 MW (chosen policy), the full-campus
facility load is derived at **237.29 MW** (`CAMPUS_FACILITY_FULL_MW`), the A4-c-3
Natrium shed moves 70.85 → **58.14 MW**, and `RECTIFIER_EFF` stays 1.0 (the 14 Oct
0.945 checkpoint factor is withdrawn). Regression 27/27 before and after. **Stored
S1/S6/S7a/S7b runs are stale until re-swept.** Record: `Track A/A1_9_gpu_tier_rack_basis.md`.

**A1.9 re-sweep (2026-10-14, later).** S1/S6/S7a/S7b re-run in `full/runs`, `runs_A`, `runs_B` (972 runs, 0 errors; pre-change stores `full/*_pre_A1_9_20261014`). Arm A control 648/648 equal. Architecture A verdicts 267/213/168 → **278/202/168** (PASS/DEGRADED/FAIL); B unchanged. Reactor order unchanged. `dashboard_v13_full`, `_islanded`, `_combined` (+ `_STANDALONE`) and both CSVs rebuilt (previous `*_pre_A1_9.*`). Suite 27/27. **Track G (6–11-hall pages, G2/G4/G5, Conclusions) is still on the old basis** and is scheduled for re-run.

**A1.9 Track G re-run (2026-10-15, 02:15–06:30).** G2 inverter and fast-layer ladders re-run on the A1.9 basis (320 runs). Minimum grid-forming inverter, 6–11 halls: BWRX-300 200/250/275/300/**350**/300, Natrium 250/225/**225**/200/**200**/175, NuScale 50 flat. No flywheel needed at any minimum. D-1 at 8 halls: 275 MW passes +58.0 ± 22.0 mHz. Catalogue (3,240 runs) and grid-forming (716 runs) stores re-swept, 0 errors. Over all 8,370 runs: verdicts 3,476/2,432/2,462; zero-fail configurations 47 → **51** (new: A, 10 halls, Natrium + 200 MW grid-forming, 77.9). G4 all-in up ~4–6 %. NuScale is still the cheapest reactor. Rebuilt: `dashboard_v13_combined_h6`…`_h11` (+ `_STANDALONE`), `dashboard_v13_trackG_sizing.html`, `Conclusions/conclusions_stats.json`. Suite 27/27. Record: `Track A/A1_9_gpu_tier_rack_basis.md`.

**C-1 fixed — the ANDES frequency window (2026-10-15, code audit Critical).** The transient had been pasted at minute 0 of every scenario and its last value held for the whole run. Decision C1-a (Nathan): the window sits at the event minute; outside it, 60.00 Hz while grid-tied and ANDES's secondary restoration while islanded. Switch `ANDES_WINDOW_AT_EVENT` (default on; 0 = published pre-C1 behaviour). Proved on 24 runs in A and 21 in B first. All 25 stores re-swept: 9,018 records, 0 errors (pre-C1 stores `full/*_pre_C1_20261015`). 6,122 scores moved (5,678 up), 461 verdicts (452 DEGRADED → PASS). Best design at every size unchanged; zero-fail configurations 51. All dashboards, CSVs, Track G outputs and Conclusions rebuilt (previous `*_pre_C1*`). Suite 28/28 with new check `c1_freq_placement`. Exposed, open for Nathan: architecture A's dispatch has no grid import, so a grid-tied shortfall above the reactor rating counts as unmet. Record: `Track A/C1_andes_window_fix.md`.

**A-imp — architecture A imports while grid-tied (2026-10-15).** Nathan's decision, prompted by C-1: a grid-tied dispatch shortfall is grid import (`grid_import_mw`), not unmet load. Switch `DISPATCH_GRID_IMPORT` (default on; 0 = published accounting). No tie rating exists in the model, so import equals the shortfall; architecture B cannot move. The 13 architecture A stores were re-swept (5,112 records, 0 errors; previous `full/*_pre_Aimp_20261015`). 491 scores rose, none fell, and 8 verdicts changed, exactly as predicted offline (5,109/5,112 matched). Zero-fail configurations 51; best design at every size unchanged; 8-hall top 75.7. 21,740 MWh is now recorded as import rather than unmet. Dashboards, CSVs, Track G outputs and Conclusions rebuilt (previous `*_pre_Aimp*`). Suite 28/28. Record: `Track A/A_imp_grid_import.md`.

**Code audit High findings H-1, H-3, H-4, H-5 fixed (2026-10-16).**
- H-1: an ANDES fault now fails the run instead of being scored on the droop placeholder, and cache files are written atomically (a corrupt one is a quarantined miss).
- H-3: a physics fingerprint (98 ANDES-side constants) is in the cache key off the published state.
- H-4: one shared run-file name rule; `--emit-runs` can no longer write into a run store.
- H-5: records carry architecture, campus size and S7b tie fields at the top level, and readers refuse a missing architecture or mixed tie regions. 2,817 live records were stamped add-only (manifest `logs/h5_stamp_manifest_20261016.json`).
- Grid import is absent, not zero, in architecture B.
- No published number moves: a 45-run proof reproduced the stored records except the new fields, with 0 cache misses.
- Suite **30/30** with new checks `store_integrity` and `cache_fingerprint`. (Earlier §17 suite totals corrected: 27, then 28 checks.)
- Record: `Track A/H_audit_fixes_20261016.md`.

**Code audit Medium and Low findings fixed; the audit is closed (2026-10-16).**
- M-1: the GPU undervoltage relay scans every sag, not just the first. No stored window moves: 6,302/6,302 scans over every cached trace are identical.
- M-2: the GPU bus reads 480 VAC everywhere (code, all 18 pages, the final dashboard). In 7,821 stored records the score line item's text was changed, text only (manifest `logs/m2_line_item_manifest_20261016.json`).
- M-3: unequal scenario sets, unknown scenario tags and incomplete grids are refused, and drivers exit 1 on errors.
- M-4: one environment guard in every sweep driver; new records carry `run_config`; record writes are atomic.
- M-5: the dashboard generator refuses the v10 engine.
- M-6: the CSVs carry architecture, campus and tie-region columns, and their names follow the store.
- M-7: the UFLS pickups are asserted equal in four places and both shed sizes pinned. Reconciling the two models stays open with A4-d.
- Lows: all fixed except L-2 and part of L-14.
  - L-2 (whole-MW cache key) was measured and left as published: on 45 runs recomputed at 0.1 MW keys, 0 scores moved.
  - L-14: `_conv` was unified; the reference copies stay at the root.
- Physics fingerprint is now `232108d7cd`, because a dead constant was removed. The old value is reproduced exactly from today's constants, and every cache key is the same.
- **No published number moves.** 69 runs re-run match the stored records with cached windows, and match again with every ANDES window recomputed, those 60 windows bit-identical to the cache.
- Pages rebuilt (previous `*_pre_M*`). The H-5 stamps reach the 8-hall pages for the first time.
- Suite **36/36, no leaks**, six new checks; the widened leak detector found and fixed a cache-path leak in `collapse_recorded`.
- Record: `Track A/M_L_audit_fixes_20261016.md`.

## 18. Final processes — the verdict-changing limitations fixed (2026-10-17)

**Code changed and validated; the re-sweep is ready to run. Until it has run, every stored result is on the pre-FP physics (`232108d7cd`).**
- FP-1: the main transformer at its adopted rating (2 × 200 MVA, 15 %Z, x 0.187 pu, was the 0.008 placeholder) with its OLTC (±16 × 0.625 %, at most 3 moves per 60 s dispatch step — an assumed setting), and a GSU per reactor (8 %Z), in both layers. Switch `UPSTREAM_Z_DERIVED`.
- FP-2: `fs_settle` continuous (closes A4-d); the dispatch UFLS shed aligned with ANDES, 10 / 25 % (A4-e). Switches `FS_SETTLE_CONTINUOUS`, `UFLS_DISPATCH_ALIGNED`.
- FP-3: the grid-forming current limit inside the simulation — new model REGF1L (`regf1l.py`), 1.2 pu on converter current, d-axis priority. Switch `GFM_ILIM_IN_LOOP`. G2's current test now reads current.
- FP-4 (found in validation): f_min / f_max also read the ANDES window's own extremes; the per-minute envelope kept only one signed value. Switch `FREQ_ENVELOPE_BOTH`.
- All switches at 0 reproduce the stored records (34 runs). A 39-run sample with the fixes: 3 verdicts move; FP-4 is the largest mover (S1). Battery floor inside the window shown non-binding (`fp_battery_floor.py`, 1,080 runs, ≥ 14× headroom).
- Physics fingerprint **`1c847cb74c`** (`ACACHE_MODEL_REV` "FP-20261017"). Suite **41/41** (five new checks; `island_freq_discriminates` and `grid_forming_null` re-based to 400 MW formers; `store_integrity` accepts the pre-FP stamp only under `FP_RESWEEP_PENDING=1`).
- **To run:** `python fp_resweep.py` (guard, suite, stores → `full/*_pre_FP_20261017`, `fp_ladders.py` → `Track G/g5_minima.json`, 25 stores / 9,018 runs, count, suite again). New scripts: `fp_harness.py`, `fp_ladders.py`, `fp_resweep.py`, `fp_battery_floor.py`.
- Reference copies `*_pre_FP_reference.py` (and in `Track G/`); previous index `Track A/00_INDEX_V13_pre_FP_20261017.md`.
- Record: `Track A/FP_final_processes_20261017.md`. The open limitations are the Final processes workbench on the project map (Rev 75).

## 19. Shareable all-sizes dashboard (2026-10-19)

`build_shareable_dashboard.py` -> `../Final Products/SMR_BESS_Dashboard_v13_ALL_SIZES_STANDALONE.html` (9.8 MB, offline).
One file for the team: the configuration explorer at every campus size (6-11 halls, switch with the size chips; reactor,
architecture, storage and scenario carry across), the Track G page renamed **Data center campus size**, and the plot plans.
Each `dashboard_v13_combined_h{N}.html` (~95 MB) is packed with zstd long-distance matching to 0.7-1.5 MB and unpacked one
size at a time in the browser (`full/fzstd-0.1.1.umd.js`, MIT); the build checks every payload byte-exact (SHA-256) and that
each frame records its decompressed size (without it the browser decoder takes ~24 s per size instead of ~1 s).
Packed payloads cache in `_build_shareable/`. Needs `pip install zstandard` or the `zstd` tool. Built from the 17 Oct
dashboards (before the final-processes re-sweep) -- re-run after the FP-6 rebuild. Supersedes
`Final Products/SMR_BESS_Dashboard_v13_STANDALONE.html` (8 halls only; other sizes were dead links when shared).
