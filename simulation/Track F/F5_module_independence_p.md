# F5 — Estimating `p`, and closing the assumption F4 exposed

**Date:** 2026-09-26
**Closes:** the open item F4 created, and with it A6.0-a
**Script:** `f5_module_independence_p.py` -> `Track F/f5_module_independence_p.json`
**Simulation re-run:** none. This is an operating-data study.

---

## Objective

F4 showed the reactor ranking depends on decision **A-W5-f** (provenance
**assumed**): that a scram on one NuScale module leaves the other three running.
It expressed the dependence as a break-even — NuScale leads provided
**`p` > 0.168** (branch B1) or **`p` > 0.260** (branch B2) — but did not
estimate `p`. This estimates it.

**Answer: `p` = 0.920 to 0.958, conservative floor 0.920, against a break-even
of 0.260. A margin of 3.5x. A-W5-f is supported.**

---

## What `p` is, and why alpha factors are the wrong instrument

`p` = P(the other modules remain available | one module scrams)

This is **not** a component common-cause failure probability, so NUREG/CR-5485
and the alpha-factor method do not apply. Nearly all the mass sits in the
**initiating event**: either the cause lives in one module's own equipment, and
the others keep running, or it lives in a shared system or the grid, and they do
not. So

```
f = P(site-wide | scram) = SUM over cause categories of
        frequency_share(category) x coupling(category)
p = 1 - f
```

The third path — a licence or operator decision to shut the remaining modules
down — is folded into the coupling figures, because the source data is **outage**
experience, not equipment-failure experience.

**No published figure for inter-module coupling exists.** EPRI's multi-module
risk survey and NuScale's own DCA Chapter 21 both discuss the problem
qualitatively and give **no numbers**; Chapter 21 defers to "SER Section
19.1.4.9, Evaluation of Multimodule Risk" without reproducing a method. So `p`
has to be derived, exactly as F0-a derived the mass split.

---

## What NuScale modules actually share

From NuScale's own design documents. **This is the part of the study that does
the work** — the classification follows from the hardware, not from judgement.

**Dedicated per NuScale Power Module** — FSAR Ch. 10 and DCA Ch. 21:
reactor core, pressurizer, two steam generators integrated in the RPV, steel
containment, module-specific safety systems, Module Protection System, and
critically **"its own skid-mounted turbine generator and its own turbine control
system"**, its own main steam system ("no important-to-safety components in the
MSS that are shared among NPMs"), its own main condenser ("the components in the
MC are not shared among NPMs, and each NPM has an MC") and its own feedwater.

**Shared across the plant** — DCA Ch. 21, Table 21-1:
13.8 kV switchyard, EMVS and ELVS; DC power systems EDSS-C and EDNS; Plant
Protection System; Plant Control System; safety display and indication system;
**Ultimate Heat Sink**; reactor component cooling water; **circulating water
system**; site cooling water; boron addition; containment flooding and drain;
demineralized, potable and utility water; auxiliary boiler; and HVAC for the
control room, reactor building, turbine building, annex and diesel building.

**The decisive structure follows immediately.** The equipment behind most LWR
scrams — turbine, generator, turbine control, feedwater, condenser, unit
instrumentation — is **per-module**. "Module independence" is far weaker than
architectural independence, but the systems that *initiate* trips are mostly on
the independent side of the line.

**The one exception, and it is a strong one.** FSAR Ch. 10: *"up to six NuScale
NPMs share one CWS, with up to two CWS systems per plant"* and **"if a CWS were
to fail, however, it would require all six NPMs tied to that CWS to be shut down
from normal operation."** A 4-module plant is **one CWS**, so a circulating-water
failure is a 4-of-4 shutdown. That is an explicit, sourced, plant-wide shutdown
path — and it is the reason this study ends in a sensitivity rather than a point
value.

---

## Method, and a conservatism stated up front

Classify the published PWR initiating-event categories by whether the
originating system is dedicated or shared, then sum. **Every shared category is
coupled at 1.0**, which maximises `f` and minimises `p`. That is deliberately
conservative: at real dual-unit LWR sites the *measured* coupling is far below
1.0 even for shared causes — plant-centered LOOP couples at **1.0 %**,
switchyard-centered at **12.3 %**, grid-related at **37.8 %**, weather-related at
**37.1 %**. So 1.0 is an upper bound on coupling, not an estimate of it.

### A defect caught, recorded because it nearly corrupted the result

The first cut mixed periods. F0-a cites a PWR scram rate of **4.30E-1 /rcry**,
and the same report tabulates **1950 general transients over 2020.04 rcry** —
but 1950/2020.04 = **0.965**, not 0.430. The 4.30E-1 figure is a **Bayesian
gamma-distribution mean over a 2016-2020 baseline**; the 0.965 is the 1988-2021
arithmetic mean. Fleet scram rates roughly halved across the record, so both are
correct for their own period.

Worse, the script's own sanity check **printed that 1.0832 /rcry was "inside"
the 0.43-0.56 band**, which is false. A check that narrates instead of asserting
is not a check. It is now an `assert`, and it is what caught the period mismatch:

```
assert lo <= tot_rec <= hi     # 0.5439 /rcry, 2012-2021  -> PASSES
assert not (lo <= tot_all <= hi)  # 1.0832 /rcry, 1988-2021 -> correctly outside
```

Both periods are now carried, and the recent one — the right basis for a plant
being designed today — is what the result quotes.

---

## Analysis

### The initiating-event mix

Per reactor critical year, PWR, INL/RPT-22-68129:

| Category | 1988-2021 | 2012-2021 | For NuScale |
|---|---|---|---|
| general transients | 0.9653 | 0.4921 | **module** — own TG, turbine control, MSS, condenser, feedwater |
| loss of main feedwater | 0.0717 | 0.0220 | **module** — dedicated per NPM |
| loss of offsite power | 0.0299 | 0.0242 | **shared** — 13.8 kV switchyard, EMVS, ELVS |
| loss of instrument air | 0.0089 | 0.0000 | **shared** — station/support air (assumed) |
| loss of vital AC bus | 0.0056 | 0.0055 | **shared** — EMVS / ELVS |
| stuck-open relief valve | 0.0010 | 0.0000 | **module** — inside one NPM |
| loss of vital DC bus | 0.0007 | 0.0000 | **shared** — EDSS-C, EDNS |
| **total** | **1.0832** | **0.5439** | |

**The 2012-2021 total of 0.5439 /rcry falls inside the sourced 0.43-0.56 band**,
which is the assertion that confirms the category set is not missing a large
family.

### `f` and `p`, four ways

The rcry denominators are not equal across categories within a period (593.37 vs
907.69 for 2012-2021), and forming a share from rates with unequal exposures is
only exact when the exposures match. So the study is run **four ways** — rate-
and count-based, on each period — and the result is quoted only because all four
agree:

| Basis | `f` | `p` |
|---|---|---|
| 1988-2021, rate | 0.0416 | 0.958 |
| 1988-2021, count | 0.0557 | 0.944 |
| 2012-2021, rate | 0.0547 | 0.945 |
| 2012-2021, count | 0.0796 | **0.920** |

**`p` = 0.920 to 0.958, a spread of 3.8 points.** The denominator wrinkle does
not move the conclusion. **0.920 is the conservative floor.**

### Cross-check against real dual-unit sites — two independent datasets

Running the same arithmetic for an existing LWR site gives a site-wide fraction
of **1.31 %**. Independently, ORNL/TM-2014/533 counts **12 simultaneous
dual-unit trips from a related cause over 1987-1995**, about one per year
industry-wide, against ~110 units at roughly 1 scram/rcry — **~1.2 %**. Two
datasets, different eras, different methods, same answer.

**NuScale's 8.0 % is 6.1x the LWR site-wide rate.** The shared-system penalty is
real and it is quantified. It is simply not large enough to matter here.

### The unquantified path, solved as a sensitivity

CWS-originated trips are not broken out; they sit inside general transients,
which are **90.5 %** of the recent total. Let `phi` be the share of general
transients originating in the shared CWS:

```
f(phi) = 0.0796 + 0.9048 x phi
p(phi) = 0.9204 - 0.9048 x phi
```

| `phi` | `f` | `p` | Verdict |
|---|---|---|---|
| 0.00 | 0.080 | 0.920 | NuScale leads |
| 0.10 | 0.170 | 0.830 | NuScale leads |
| 0.25 | 0.306 | 0.694 | NuScale leads |
| 0.50 | 0.532 | 0.468 | NuScale leads |
| **0.73** | **0.740** | **0.260** | **B2 break-even** |
| 0.83 | 0.832 | 0.168 | B1 break-even |
| 1.00 | 0.984 | 0.016 | both flip |

**The ranking flips only if `phi` > 0.73** — if **73 % of every general transient**
traced back to the shared circulating water system. Loss of condenser vacuum is
a recognised initiator, but general transients at LWRs are dominated by turbine
and generator trips, feedwater and level control, control-rod and instrumentation
faults and operator-initiated trips. Nothing in the operating record puts
circulating water anywhere near three quarters of them.

### The one refinement that moves the answer adversely, bounded

S7b is conditioned on an **extended** outage (24-72 h), not merely on a trip.
Mean LOOP recovery is 3.53-4.53 h for the plant-centered, switchyard and grid
categories but **40.98 h for weather-related** — and weather is also a
high-coupling category. So site-wide causes are over-represented in the
long-duration band, and a duration-conditioned `f` must be **higher**.

Bound it instead of hand-waving. Assume the worst: every shared-cause event
reaches the 24-72 h band, while module-cause events reach it at the **86.7 %**
F0-a measured from NRC Power Reactor Status Reports.

```
f_extended = 0.0796 / (0.0796 + 0.9204 x 0.867) = 0.0908
p_extended = 0.909
```

**The refinement costs 1.1 points and leaves `p` at 3.5x the break-even.** For
`f` to reach the flip threshold of 0.74 it would have to be **9.3x** the
enumerated figure, and no available category supplies that.

---

## Result

| | |
|---|---|
| `p`, enumerated categories | **0.920 - 0.958** |
| `p`, conservative floor | **0.920** |
| `p`, duration-conditioned bound | **0.909** |
| Break-even (F4 branch B2) | 0.260 |
| **Margin** | **3.5x** |
| `phi` required to flip | 0.73 |
| `f` required to flip, as a multiple of the estimate | 9.3x |

**A-W5-f is supported for the purpose F4 uses it for.** The NuScale lead in the
648-run sweep is not an artifact of an unexamined assumption. It should still be
**stated with its condition** — the condition is now met with evidence rather
than asserted.

Provenance: **derived** from sourced primary data. `phi` is **unsourceable** and
carried as a sensitivity rather than assigned a value.

---

## What this does not establish

1. **`p` is not a PRA result.** It is an initiating-event partition from fleet
   LWR operating data mapped onto NuScale's shared-system inventory. A real
   multi-module PRA could produce a different number, and NuScale's SER
   Section 19.1.4.9 is where that would live — not obtained here.
2. **Correlated capability loss is not modelled.** A common-cause event that
   takes all four modules is also likely to disable systems the adequacy
   calculation assumes are available. F4's branch B2 is conservative on
   generation, not on everything.
3. **`phi` remains unmeasured.** Closing it needs an LER-level cause breakdown
   of general transients, which is a licensee-event-report study, not a rate
   table. The bound above makes it a low priority: `phi` would have to be
   implausibly large to matter.
4. **The classification of loss of instrument air as shared is assumed** —
   Chapter 21's list covers utility water and plant support systems without
   naming station air explicitly. It is 0 events in 2012-2021 and 0.8 % of the
   long record, so it cannot carry the result either way.

---

## Portfolio Deliverable

A quantified assumption-closure study, and the natural companion piece to F4:

- takes a conclusion that rested on an assumption and closes it with **operating
  data**, not judgement
- derives the coupling from the **hardware** — what is dedicated, what is shared,
  quoted from the vendor's own FSAR and DCA
- finds the one explicit plant-wide shutdown path in the design (shared CWS) and
  handles it as a sensitivity instead of hiding it
- states its conservatism in the direction that could hurt the conclusion
- **cross-checks against two independent datasets from different eras** and gets
  the same answer
- catches and documents a period-mixing defect in its own first cut, and
  converts a sanity check that narrated into one that asserts
- bounds the one refinement that moves the answer adversely
- names precisely what it does not establish

Presentable as a two-page exhibit: the shared/dedicated table, the four-way `p`
table, the `phi` sensitivity, and the break-even comparison.

---

## Decision Log entry

**Decision F5-a (proposed, for Nathan):** A-W5-f is **retained and upgraded from
`assumed` to `derived`**, with `p` = 0.920 (conservative floor) and the stated
basis above. F4-a's conditional recommendation stands, and its condition is now
**met with evidence**: NuScale 4x77 leads the 648-run sweep, and the module
independence the lead depends on carries ~0.92 against a 0.26 break-even.

- **Alternatives considered:** (a) leave A-W5-f as `assumed` and keep the
  recommendation conditional-but-unsupported; (b) commission a full multi-module
  PRA before relying on it; (c) derive `p` from operating data and upgrade the
  provenance class.
- **Why (c):** (a) leaves the project's headline result resting on an
  unexamined assumption when the data to examine it is public. (b) is
  out of scope for a senior design project and unnecessary — the margin is 3.5x,
  so a more precise `p` cannot change the decision.
- **Risk:** the fleet-LWR cause mix may not transfer to an integral PWR with a
  shared CWS. Mitigated by the `phi` sensitivity, which prices exactly that
  concern and shows it would have to be implausibly large.
- **Revisit when:** NuScale's multi-module PRA or SER 19.1.4.9 becomes
  available; if the S7b weight changes, since the break-even scales with it; or
  if the design moves to 6 modules on one CWS or two CWS trains, which changes
  the coupling.
