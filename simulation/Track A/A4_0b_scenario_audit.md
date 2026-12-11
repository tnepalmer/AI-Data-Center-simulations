# A4.0b — Scenario Audit: What Does the ANDES Pass Actually Simulate?

**Track A · Deliverable A4, scope-setting audit**
**Date:** 2026-09-03 · **Status:** complete, **A4's scope needs re-deciding**
**Script:** `Track A/scenario_audit.py` · **Raw:** `Track A/A4_0b_audit_output.txt`

Run because the S3 check found that S3 routes to a pipeline branch which applies
no disturbance. This checks all seven scenarios the same way — by measuring,
not by reading.

> **CORRECTION (2026-09-03, A4.0c).** This document diagnoses the 71 % inertness
> as *solely* the missing pipeline branch. That is half the cause. A4.0c
> measured that **grid-parallel load steps are flat by physics** — +25, +100 and
> +200 MW all produce 6.45 mHz, the numerical settling floor, because the
> infinite-bus slack absorbs them completely. Adding the disturbance branch
> while leaving the scenarios grid-tied would have changed nothing. The fix
> required both the branch *and* decision A4-a (dynamic scenarios evaluated
> islanded).
>
> The recommendation below — **option B** — was also overruled by Nathan in
> favour of **option A for all seven scenarios including S4**, on the grounds
> that the semester was ahead of pace and the goal is maximum simulation
> fidelity. A was delivered. See `A4_0c_disturbance_path.md` for the result:
> all seven scenarios now produce a real transient, and the work surfaced a
> design defect (no secondary frequency restoration) that option B would not
> have reached.

---

## The result

| | Scenario | Markers | Kind | Dispatch range | **ANDES deviation** | |
|---|---|---|---|---:|---:|---|
| S1 | AI training surge | none | `ss` | 149.5 MW | **7.9 mHz** | **INERT** |
| S2 | Grid islanding | `island_min` | `s2` | 93.5 MW | 300.3 mHz | real |
| S3 | Cooling failure | none | `ss` | 67.1 MW | **7.0 mHz** | **INERT** |
| S4 | Black start | `black_start` | `ss` | 181.5 MW | **7.0 mHz** | **INERT** |
| S5 | Inference marathon | none | `ss` | 77.9 MW | **6.9 mHz** | **INERT** |
| S6 | Training → inference | none | `ss` | 183.4 MW | **7.2 mHz** | **INERT** |
| S7 | Partial SCRAM + reconnect | `scram_min`, `island_min`, `reconnect_min` | `s7` | 57.2 MW | 751.5 mHz | real |

**Five of seven scenarios — 405 of 567 runs, 71% of the sweep — have an ANDES
pass in which nothing happens.** The ~7 mHz is numerical settling, identical
across all five regardless of what the scenario is supposed to be doing.

---

## Why

`v12_full_pipeline.v12_frequency_pass` selects the run type with:

```python
kind = "s7" if has_scram else ("s2" if has_island else "ss")
```

and `_run_andes`'s `ss` branch is:

```python
ss = v12.build_9bus(..., extra_shunts=[], ...)
t, f, vb = v12.run_tds(ss, tf=40.0)
```

No island, no scram, no shunt, no disturbance. A 40-second flat run at the
operating point. **The pipeline knows how to inject exactly two disturbances,
and five scenarios need a third.**

### Three aggravating details

**1. The load-step detector is decorative.** `detect_events()` correctly finds
dispatch steps ≥ 50 MW and writes them to `res["andes_events"]` —
**and `v12_frequency_pass` never reads them.** Only S4 (101.3 MW step) and S6
(166.0 MW step) cross the threshold, and both are ignored.

**2. Even the v10 path would ignore them.** `_build_event_window`'s handler:

```python
elif event_type in ("load_step", "black_start"):
    ss = build_9bus(...)
    tf = EVENT_WINDOW_S
```

No disturbance applied there either. This is inherited, not introduced by v12.

**3. S4 carries a `black_start` marker that v12's router does not check.** v10
had a `black_start` event type; v12's `kind` selection tests only `scram_min`
and `island_min`, so the marker is silently dropped.

**The worst single case: S6 steps 166 MW on the dispatch grid — the largest
step anywhere in the scenario set — and its transient pass reports 7.2 mHz.**

---

## What this means for A4

A4's premise is *"re-parameterize S1–S7 from published traces so the scenarios
are defensible."* For five of seven, **the parameters cannot reach the dynamic
model.** Ramp rates, oscillation depths and step magnitudes shape the
60-second pandapower dispatch trace and are then discarded before ANDES runs.

A4.2 as written is three hours of sourcing numbers into scenarios that have no
mechanism to use them. **The sourcing is still worth doing — the dispatch layer
and the report both consume those numbers — but it will not move a single
frequency result until the pipeline can inject the disturbance.**

This is the third instance in three days of the same failure shape: a
correction that cannot reach the thing it is meant to correct.

| Found | Defect |
|---|---|
| A1.8 | Constants patched; `andes_v10` load dicts were a frozen second copy |
| A4.0 | S3's cooling was a frozen third copy |
| A4.0b | **Five scenarios' disturbances never reach the transient model at all** |

---

## What it does *not* invalidate

Worth stating precisely, because the temptation is to over-claim.

**The fast-layer trade study is safe.** Its headline — score spread SMR ≈35 pts
vs slow ESS ≈3 vs fast layer 0.35, "reactor selection dominates roughly fifty
to one" — was computed **across the dynamic scenarios (S2 + S7)**, which are the
two that actually simulate something. That conclusion stands.

**But the all-567 figure in the same study is diluted.** The reported
mean-score spread of 14.2 / 2.8 / 0.27 across all runs includes 405 runs where
no storage device could have influenced anything, because there was nothing to
respond to. That number understates every storage axis by construction and
should be dropped or re-scoped to the dynamic subset before it reaches the
report.

> **CORRECTION (A4.0c):** those 405 runs are no longer inert, so the statistic
> must be **recomputed** from a fresh sweep rather than dropped or re-scoped.
> Every cached ANDES result is stale — the cache key gained the dyn signature —
> so this is a full re-simulation.

**S2 and S7 results are unaffected.** Every headline finding the project rests
on — all S7 runs trip UFLS S1, the single 25 MW shed, the turbine-trip collapse,
the S8/CCT margins, the N-1 study — comes from the two live scenarios or from
targeted studies that call `run_s7_scram`/`run_s2_islanding` directly.

---

## The options

### A — Build a general load-event path (~3–4 h), then re-parameterize (~6 h)
Add a third disturbance kind covering ramp, step and rejection; wire
`reject_min`/`reject_mw`/`ramp_*` fields into the scenario dicts and the router.
All seven scenarios become live. **A4 roughly doubles, ~10 h.**

Freeze-critical hours go 17 → ~21 against roughly 30 available in 18 days.
Feasible, with no slack left for A2.

### B — Fix S3 only (~3 h), document the rest
Add the disturbance path, use it for the hall-loss rejection, fix the stale
copies, and record S1/S4/S5/S6 as a known limitation in the report. Gets one
real load-driven scenario — the over-frequency rejection the set currently
lacks entirely — and keeps A4 near its 6 h budget.

### C — Relabel and move on (~1 h)
Add nothing. Rename S1/S3/S4/S5/S6 as **dispatch and energy-balance studies**
rather than dynamic scenarios, state plainly that the sweep contains 162
dynamic runs and 405 steady-state ones, and correct the all-567 statistics.

Cheapest and fully honest — but it concedes that the 567-run "configuration
explorer" is largely a dispatch study, and it leaves the scenario set with no
load-driven dynamic case at all.

---

## Recommendation

**B, with C's relabelling included.**

The disturbance path has to exist for *any* of this to be worth sourcing, and
S3 is the cheapest place to prove it works — it also delivers the
over-frequency load-rejection case the set has never had, at no extra run cost.
Doing that while *also* being straight in the report about what the other four
scenarios are is more defensible than quietly upgrading everything at the cost
of A2.

A is the right answer if the schedule had room. It does not, and A2 has not
started.

**Whichever is chosen, two corrections are needed regardless:**

1. Drop or re-scope the all-567 design-axis statistic.
2. Stop describing S1/S4/S5/S6 as dynamic scenarios anywhere in the report,
   the map, or the dashboards.

---

## Sources

- `v12_full_pipeline.py` — `v12_frequency_pass` (kind selection), `_run_andes` (the `ss` branch).
- `andes_v10.py` — `detect_events`, `_build_event_window`, `LOAD_STEP_THRESHOLD_MW = 50.0`.
- `smr_bess_sim_v10.py` — the seven scenario builders.
- Measured by `Track A/scenario_audit.py`, natrium, ANDES 1.10.1, cloud container.
