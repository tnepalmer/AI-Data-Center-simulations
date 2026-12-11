# A4.0c / A4.0d — The Disturbance Path and the Over-Frequency Element

**Track A · Deliverable A4** · **Date:** 2026-09-03 · **Status:** complete, verified
**Modules:** `Current V12/andes_dyn.py`, `Current V12/andes_of.py`
**Patched:** `v12_full_pipeline.py`, `smr_bess_sim_v10.py`, `run_v12_regression.py`
**Backups:** `*.bak_A4_0c_20260903`

---

## Objective

A4.0b measured that five of seven scenarios — **405 of 567 sweep runs, 71 %** —
produced an ANDES frequency deviation of ~7 mHz, the numerical settling floor.
Their disturbances shaped the 60-second pandapower dispatch trace and were then
discarded before the transient model ran. A4's premise (re-parameterise S1–S7
from published traces) was three hours of sourcing numbers into scenarios that
had no mechanism to use them.

Nathan's direction was to fix all of it rather than the cheapest slice:

> *"no lets do it for all of the scenarios including S4. There is no reason to
> cut corners here… The ultimate goal is to simulate a Data center as close as
> possible so we can look at an efficient design."*

Two things had to be built. A **third disturbance kind**, so a scenario can say
what happens on the 40–90 s ANDES timescale; and an **over-frequency element**,
because the first thing the new path revealed was that the project's two largest
excursions are over-frequency and nothing existed that could trip on them.

---

## 1 · `andes_dyn.py` — the third disturbance path

### The defect

```python
kind = "s7" if has_scram else ("s2" if has_island else "ss")
...
else:  # "ss"
    ss = v12.build_9bus(..., extra_shunts=[], ...)
    t, f, vb = v12.run_tds(ss, tf=40.0)
```

No island, no scram, no shunt, no disturbance. **The router knew two
disturbances and five scenarios needed a third.**

### The mechanism

One shunt `Sh_Dyn` at the GPU bus (bus 8), driven by a list of events. Positive
`g` is added load; negative is load removed — the same convention as
`_apply_gpu_oscillation` and the UFLS shed. Effects are cumulative: ANDES
`Alter` with method `"="` writes an absolute value, so `expand()` carries a
running total.

| Kind | Fields | Use |
|---|---|---|
| `step` | `t`, `delta_mw` | job launch, hall trip, breaker operation |
| `ramp` | `t`, `dur_s`, `delta_mw`, `n_steps` | drain, decay, staged pickup |
| `osc` | `t`, `amp_mw`, `period_s`, `cycles` | the 0.5–1.5 Hz AI collective band |

### The timescale rule — the part that matters

**The question a scenario answers here is not "what is my load profile" but
"what is the fastest real event inside me?"**

S1 ramps 80 → 200 MW over 70 minutes. That is 0.05 MW/s — **2 MW across a 40 s
ANDES window, i.e. nothing.** Putting the ramp in `dyn_events` would be theatre:
a disturbance that exists in the code and not in the physics. S1's fast event is
the scheduler admitting a job, which takes the allocated halls from idle to full
in seconds.

This rule is written into the module docstring because it is the thing most
likely to be got wrong by whoever adds the next scenario.

### Two design decisions inside the runner

**Evaluated islanded.** Per decision A4-a, and measured: grid-parallel steps of
+25, +100 and **+200 MW all produce 6.45 mHz** — identical to no event at all,
because the infinite-bus slack absorbs them completely. Running these events
tied would reproduce exactly the inertness the module exists to remove.

**Protection in the loop.** `run_dyn` goes through `run_with_relays`, so a dyn
scenario that drives frequency below 59.3 Hz sheds load the way S7 does, rather
than reporting an unprotected nadir. This immediately mattered — S4 trips UFLS
stage 1.

### `dyn_at_min` — the operating point must match the event

Added to the pipeline's load snapshot. S4's cold-load inrush evaluated at the
scenario **midpoint** would be a +100 MW pickup onto a fully-loaded campus —
a different event from the one S4 describes. Each dyn scenario declares when in
scenario-time its event happens, and the operating point is sampled there.

### The cache trap

The ANDES result cache is keyed on `(smr, kind, sizing, loads)`. **Adding a
disturbance without extending that key returns the cached flat trace and looks
exactly like "the change had no effect"** — the same failure one layer down.
`dyn.signature(dyn_events)` is now in the key, and `check_dyn_cache_key`
asserts it.

---

## 2 · `andes_of.py` — over-frequency protection

The model had `UFLS_STAGES` (59.3 / 58.5 Hz) and a 0.70 pu GPU undervoltage
element. It had **no over-frequency element of any kind** — the only
over-frequency artefact in the codebase was a 60.5 Hz plot gridline beside a
comment saying over-frequency "only matters for surplus-gen scenarios."

It matters now, because the two largest excursions in the project turn out to be
over-frequency and both are caused by **ordinary load behaviour**, not a plant
fault.

Two devices, two standards:

| Device | Standard | Settings used |
|---|---|---|
| SMR synchronous generator | NERC **PRC-024-3** Att. 1, WECC | 61.7 Hz inst.; 61.6 / 30 s; 60.6 / 180 s |
| BESS / storage inverters | **IEEE 1547-2018** Cat. III | OF1 61.2 / 300 s; OF2 62.0 / 0.16 s |

PRC-024 is a *ride-through* standard — inside the no-trip zone the generator
must stay connected. It also forbids trip decisions on instantaneously
calculated frequency, so the module holds a **50 ms measurement window**: a
one-sample numerical spike cannot trip anything. Null-tested three ways: flat
60 Hz → no trip; sustained 61.75 Hz → TRIP; single-sample 62.5 Hz spike → no
trip.

The settings do not change when the campus islands. The relays are set for
grid-connected compliance and stay in service, so these are the thresholds the
plant actually carries into an island.

---

## 3 · Result — every scenario now simulates something

Natrium, islanded, protection in the loop, ANDES 1.10.1.

| | Scenario | Kind | Load MW | **Before (A4.0b)** | **After** | Nadir | f max | UFLS | OF trips |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| S1 | AI training surge | `dyn` | 98.3 | 7.9 mHz | **443.5 mHz** | 59.5565 | 60.005 | 0 | 0 |
| S2 | Grid islanding | `s2` | 118.7 | 300.3 | 297.4 | 59.7320 | 60.297 | 0 | 0 |
| S3 | Cooling failure | `dyn` | 174.5 | 7.0 | **217.2** | 59.9960 | 60.217 | 0 | 0 |
| S4 | Black start | `dyn` | 50.6 | 7.0 | **898.0** | 59.1020 | 60.003 | **1** | 0 |
| S5 | Inference marathon | `dyn` | 155.4 | 6.9 | **51.6** | 59.9484 | 60.040 | 0 | 0 |
| S6 | Training → inference | `dyn` | 238.0 | 7.2 | **1038.9** | 59.9950 | **61.039** | 0 | 0 |
| S7 | Partial SCRAM + reconnect | `s7` | 192.5 | 751.5 | 673.6 | 59.3264 | 60.076 | 0 | 0 |

S2 and S7 moved slightly (300.3 → 297.4; 751.5 → 673.6) because the pipeline's
load-snapshot fractions were corrected — see §5.

### Where each event came from

All magnitudes are **engineering assumptions derived from the A1.2 hall
structure**, not sourced measurements. A4.1/A4.2 replace them and A4.3 records
the provenance. The A1 campus is `pod = 8 racks → hall = 22 pods = 176 racks =
24.99 MW → campus = 8 halls = 199.9 MW IT`; the **hall is the unit of everything
that fails or is picked up as a lump** — one transformer, one UFLS block, one
cooling loop, one cold-load-pickup step.

- **S1** — synchronised job launch: 2 halls idle→full (+50 MW step), then the
  collective phase-locks them at 0.67 Hz, ±15 MW, 16 cycles.
- **S3** — hall cooling loss, modelled as the **two coupled steps** the physics
  actually has: t=10 s the hall's CDU trips and its cooling load is rejected
  (−1.75 MW); t=13 s the hall's racks trip on coolant-loss thermal protection
  (−17.5 MW). 3 s is the assumed detect-to-trip time — cold plates hold seconds
  of thermal margin at ~1.4 kW/die once flow stops.
- **S4** — cold-load pickup inrush. This one the scenario **already had**:
  Phase 3's +100 MW spike decaying with τ = 30 s is genuinely on the ANDES
  timescale. It never reached ANDES because v12's router tested only
  `scram_min` and `island_min`, so S4's `black_start` marker was silently
  dropped.
- **S5** — inference batch-boundary oscillation, 1.0 Hz, ±12 MW (±10 % of
  serving load, not training's ±30 %: inference is many short independent
  requests, so diversity smooths it).
- **S6** — the hard drop, 200 → 50 MW in 60 s. Modelled as the **ramp** the
  scenario describes, not a step: a step would overstate RoCoF by roughly the
  ratio of ramp time to the inertial time constant.

---

## 4 · The finding this uncovered

**S6 — an ordinary training-to-inference transition parks the island 0.97 Hz
high, permanently, and PRC-024 then trips the generator.**

| t | f |
|---:|---:|
| 9 s (pre-event) | 60.006 Hz |
| 30 s | 60.247 |
| 60 s | 60.727 |
| 80 s | 60.969 |
| **89 s → 260 s** | **60.969 (flat)** |
| peak | 61.039 |

The island has **droop control only. There is no secondary frequency
restoration in the transient domain.** A −150 MW load rejection on a 238 MW
island therefore settles at a permanent droop offset and stays there. Extending
the run to 260 s confirms the consequence:

```
>> TRIP GEN_WECC_60.6 at t=50.20s, held 209.8s >= 180.0s
```

**The SMR generator trips on PRC-024 over-frequency at t ≈ 230 s** — after a
routine workload transition, not a fault. The island then has no generation
at all.

### Stated precisely, because the honest version is narrower than the headline

The ANDES pass models **primary response only**, over 40–90 s. The pandapower
dispatch layer does re-dispatch the SMR on its 60 s grid, and a real plant has
secondary control. So the defensible claim is:

> *Primary control alone leaves the island 0.97 Hz high after S6's load
> rejection. PRC-024's 60.6 Hz / 180 s stage then trips the generator unless
> secondary control restores frequency within 180 s — and the transient model
> contains no secondary control loop to demonstrate that it does.*

That is a **requirement**, and it is one the project did not previously know it
had: *the microgrid needs secondary frequency restoration with a settling time
well inside 180 s, and the model needs to represent it.* It is a Track A2/A7
item and belongs in the design decision log.

Sanity check on the magnitude: 0.97/60 = 1.62 % for 150 MW rejected on a
~500 MVA machine base = 150/500 × 5 % droop = 1.5 %. The offset is the droop
characteristic behaving exactly as specified, not a numerical artefact.

### Secondary findings

- **S4 black start trips UFLS stage 1** (nadir 59.102 Hz, one shed event). Cold
  load pickup on a black island is the second most severe under-frequency case
  in the set after S7. Previously reported as 7.0 mHz.
- **S1's job launch reaches 59.557 Hz** — 257 mHz of margin to UFLS S1. A
  two-hall job launch is an everyday event; it should not be a quarter of the
  way to load shedding.
- **S5 is genuinely mild at 51.6 mHz.** Worth saying plainly rather than
  dressing up: the inference oscillation does not stress the plant, which is
  evidence about whether the fast layer earns its cost during *ordinary*
  operation rather than during a fault.

---

## 5 · A fourth copy of the load model

Found while wiring the load snapshot. The pipeline's fallback fractions:

```python
loads = dict(gpu_mw=_ld("gpu_mw", 0.60), cool_mw=_ld("cool_mw", 0.25),
             net_mw=_ld("net_mw", 0.08), bop_mw=max(_ld("bop_mw", 0.04), 2.0))
```

Those are the **pre-A1.3 air-cooled proportions**, and the `max(..., 2.0)` floor
silently overrode `FACILITY_BOP_MW = 0.3` by nearly 7× whenever a scenario left
its BOP array unset. Replaced with the A1 design-intent campus
(211.4 / 21.14 / 17.13 / 0.3 of 250.0 MW → 0.8456 / 0.0846 / 0.0685 / 0.0012),
floor removed. This is why S2 and S7 moved in the table above.

The running tally of the same defect:

| Found | Copy |
|---|---|
| A1.7 | the constants themselves (nine of them, 23 % out of date) |
| A1.8 | `andes_v10.LOAD_S2/S7` dicts — frozen second copy |
| A4.0 | S3's `cool[i] = 55 + osc` literal — **39 % cooling ratio**, third copy |
| A4.0c | `v12_full_pipeline` fallback fractions + 2.0 MW BOP floor — fourth copy |

S3's copy is now derived (`cool_base = clip(gpu × COOLING_RATIO_BASE, …)`) with
the oscillation preserved as a *fraction* of baseline, so the scenario's dynamic
character survives while its magnitude follows the model. Measured cooling ratio
after the fix: **0.100**, exactly `COOLING_RATIO_BASE`. Before: 0.393.

**Open for A4.2:** S3's stated mechanism — "CRAC/CRAH compressor cycling" — is
itself an air-cooled artefact. The A1.3 plant is direct-to-chip liquid with
adiabatic dry coolers; it has no CRAH fleet to cycle. Magnitude is fixed; the
*mechanism* still needs re-parameterising to CDU/pump or dry-cooler-bank failure.

---

## 6 · Verification

Three new regression checks, each **falsified before being trusted** — the guard
was shown to fail on the broken code, then pass on the fixed code.

| Check | Falsification | Result |
|---|---|---|
| `load_model_sync` (extended to copies 3 and 4) | restore S3's `cool[i] = 55` | `FAIL … frozen copy #3` ✓ |
| " | revert pipeline fractions to 0.60/0.25/0.08/0.04 | `FAIL largest drift 61.40 MW` ✓ |
| `scenarios_not_inert` | strip S6's `dyn_events` | `FAIL 6/7 … S6 routes to the flat 'ss' branch` ✓ |
| `dyn_cache_key` | delete `dyn.signature` from the key | `FAIL … would return the cached FLAT trace` ✓ |

`dyn_cache_key` needed hardening on the first attempt: its regex `key\s*=\s*\((.*?)\)`
stopped early on the nested `int(round(...))` parentheses, so it **passed on a
key that had lost the signature**. Replaced with a literal slice between the
assignment and the `_run_andes` call. Worth recording — a guard that cannot fail
is worse than no guard, because it is believed.

Also null-tested: flat run with no island and no event → **5.41 mHz**, against
226–290 mHz for the same system with a ±25 MW event. Ratio ≈ 50:1.

---

## 7 · Corrections owed, now discharged or scheduled

From A4.0b's closing list:

1. ~~Drop or re-scope the all-567 design-axis statistic (14.2 / 2.8 / 0.27).~~
   **Still owed** — but the reason has changed. It was diluted by 405 inert
   runs; those runs are no longer inert, so the statistic must be
   **recomputed**, not merely dropped. Requires the sweep re-run.
2. ~~Stop describing S1/S4/S5/S6 as dynamic scenarios.~~ **Discharged** —
   they now are dynamic scenarios. The report, map and dashboards need updating
   to the *new* description rather than a disclaimer.
3. **A4.0b's own diagnosis needs correcting.** It attributes the 71 % inertness
   solely to the missing pipeline branch. A4.0c showed the cause is two-layered:
   the missing branch **and** the fact that grid-parallel load steps are flat by
   physics. Fixing only the branch, while leaving the scenarios grid-tied,
   would have changed nothing.

---

## 8 · Next engineering step

1. **One clean 567-run sweep** on the wired pipeline. Every cached ANDES result
   is now stale — the cache key changed, so this is a full re-simulation, not an
   incremental one. Recompute the design-axis statistics from it.
2. **A4.1 sourcing** (2 h) — Chen et al. ref [4], LBNL 2024, Meta Llama-3 power
   study, MLPerf, Uptime. Replaces every magnitude in §3.
3. **A4.2 re-parameterise** S1–S7, including S3's mechanism and
   `LOAD_S7.gpu_mw` 160 → 211.4 (full-campus island).
4. **A4.3 provenance table** — scenario × parameter × value × source × class
   (fact / assumption / estimate / calculation).
5. **New A2 item:** secondary frequency restoration. The S6 result makes this a
   requirement, not an enhancement.

---

## Sources

- NERC **PRC-024-3**, Attachment 1 — generator frequency ride-through, WECC and
  ERCOT boundaries; prohibition on instantaneous-frequency trip decisions.
- **IEEE 1547-2018**, Category III — OF1/OF2, UF1/UF2 inverter settings.
- `../Track A/A1_LOAD_MODEL.md` Rev 1.0 — pod/hall/campus structure, cooling
  ratio, network and BOP tiers, design-intent 250 MW campus.
- `DECISION_grid_mode_and_track_F.md` — decision A4-a, and the grid-parallel
  6.45 mHz measurements.
- `A4_0b_scenario_audit.md` — the 405/567 measurement this work responds to.
- All frequency results measured in this session: ANDES 1.10.1, natrium,
  islanded, protection in the loop, cloud container.
