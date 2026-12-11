# C2.0: Island Frequency Measurement, and Why C1's "Not Sufficient" Was a Controller Artefact

**Track C · 2026-09-11 · C2.0 · supersedes C1 §3 and decision C1-b**

C1 left two things for C2.0. One was a blocker: frequency was read from a tripped machine. The other was a
steady state that did not close: the grid-forming unit was *charging* at 36 MW while the island sat
1.25 Hz below nominal. Both are resolved here. Resolving the second withdraws C1's headline.

> **C1 said grid-forming is necessary but not sufficient, and that the retained-load boundary is below
> zero GPU MW. The "necessary" half stands. The "not sufficient" half was produced by three properties of
> the REGF1 model as configured. None of them is a capacity limit, and one of them is a per-unit base
> error that flattered the result.**

---

## 1 · The measurement fix and its guard

`c2_freq.run_island()` runs the same sequence as `andes_v12.run_tds`: power flow, `TDS.init`, the A4.7
charging unblock, D1 secondary control, then the run. It adds a `BusFreq` on the GPU bus (bus 8) and
another on the ESS bus (bus 5), and reports the island's own frequency. It also returns the REGF1
internals that decide where the island settles.

**`andes_v12.py` is not touched.** Every case A6.0 runs has the machine in service or diverged, so
switching the signal there would move numbers before the W5 freeze for no gain. Integration is earned by C2.

**Guard: `check_island_freq_responds`.** The case is a machine-out, grid-formed island with a 25 MW step
(one hall) on bus 8 at t = 25 s.

| Signal | Response to the step | Required |
|---|---:|---|
| `BusFreq` bus 8 (new) | **0.102 Hz** | > 0.02 Hz |
| `GENROU.omega` (old) | **7 × 10⁻¹⁵ Hz** | < 0.02 Hz |

**PASS.** The guard requires *both* conditions, so it is shown to discriminate, not merely to pass. If the
old signal ever came back, the check would fail.

C1's settled values reproduce to four decimals: 58.7538 Hz, −36.42 MW, 48.0634 Hz, 117.19 MW. The 0 MW
nadir does not: 57.67 Hz here against 56.94 in C1. A nadir is sensitive to the meter's filter and placement,
and C1's meter settings were not recorded. **Quote settled values from this document, and nadirs only with
the meter stated.**

## 2 · Where 58.75 Hz came from: power-limit integrator windup

ANDES REGF1's frequency law (`regf1.py`, `REGF1Primary`) is

    dw = w0 · wdrp · (PIplim_y − Psen_y),     limited to [dwmin, dwmax] = [−75, +75] rad/s

`PIplim` is a PI controller on `Psig − Psen`, where `Psig` is `Psen` clamped to `[Pmin, Pmax]`. Within
limits its input is zero, so its integrator holds whatever value it was left at. That makes the frequency
reference a **memory of the last overload**.

During the scram, the former delivers **253.4 MW** against a 150 MW rating (see §4). `Psig` clamps, the
error goes negative, and the integrator (`KIplim = 30`) winds down. When the shed lands, nothing unwinds it.

| 0 MW retained | as built | `KIplim = 0` (diagnostic) |
|---|---:|---:|
| `PIplim_xi` at end | **−1.111 pu** | 0 |
| settled frequency | **58.754 Hz** | **59.914 Hz** |
| GFM output | −36.4 MW (charging) | +35.9 MW |

Arithmetic check: 0.02 × (−1.111 + 0.073) × 60 = **−1.246 Hz**, which matches the reported `dw` exactly.

**The steady state closes.** At 58.75 Hz, the grid-following fast BESS (2 % droop, 75 MW) is driven to
full output. That exceeds the island's load (38.6 MW of cooling, network and BOP, plus up to 7 MW of BWRX-300 station service), so the
former absorbs the surplus. The charging is real behaviour at a frequency set by a wound integrator. It is
not a measurement error.

`KIplim = 0` is **a diagnostic, not a fix**. It disables REGF1's power limiting entirely.

## 3 · Where 48.06 Hz came from: the frequency limiter

The limit is 60 − 75/2π = **48.063 Hz**. The 190 MW case ends with `dw` exactly at `dwmin` (flag
`dw_at_limit = True`) and `PIplim_xi` at −15.2 pu. The island was never "settling" at 48 Hz. The former
was **pinned against a software limit** that is 12 Hz wide by default. With the integrator removed, the same
case holds at **59.19 Hz**.

## 4 · Two model defects that make any C1 number unquotable

**(a) The droop was on the wrong base. This withdraws decision C1-b.** REGF1's power parameters
(`Pmax`, `Pmin`) are converted to the 500 MVA system base at setup: `Pmax` reads back 0.30. `wdrp`
multiplies a system-base error. The fleet it replaced is explicitly scaled to the *device* base
(`ddn_sys = 50 × 150/500`, andes_v12.py:180). Verified numerically: 35.87 MW gives 0.0861 Hz, which is
0.02 × (35.87/500) × 60.

> C1's `wdrp = 0.02` is **0.6 % droop on the 150 MW device, 3.3× stiffer than the 2 % fleet.** This is
> exactly the flattering comparison C1-b was written to prevent, and it happened through a per-unit base.
> It is the same family as v11's Sn = 500 MVA inertia error.

Like-for-like is `wdrp = 0.02 × 500/150 = 0.0667`.

**(b) REGF1 has no current limit.** The former delivered **253 MW from a 150 MW device (169 %)** in every
case. `Pmax` only drives the frequency-lowering limit loop, and nothing caps current. Real grid-forming
inverters current-limit at roughly 1.0–1.2 pu and then *lose* their voltage-source behaviour. That is the
hard problem in grid-forming islands, and the prototype cannot see it.

## 5 · What the island looks like once the artefacts are named

BWRX-300 S7 scram, slow BESS as REGF1 at **like-for-like droop (0.0667)**, BusFreq at bus 8, 40 s.

| Retained GPU | as built, settle | `KIplim = 0`, settle | `KIplim = 0`, nadir | GFM end |
|---:|---:|---:|---:|---:|
| 0 MW | 56.37 Hz | **59.78 Hz** | 54.91 Hz | 27.5 MW |
| 100 MW | 54.97 Hz | **59.25 Hz** | 54.91 Hz | 94.3 MW |
| 190 MW | 48.06 (limiter) | **58.72 Hz** | 54.79 Hz | 151.7 MW |

Three readings, in order of importance:

1. **The binding constraint is the first 200 ms, not the settled state.** The nadir is 54.9 Hz whatever
   is retained, because the scram removes 250 MW at t = 10.0 s and the shed lands at 10.2 s. With honest
   droop, the transient alone would trip every UFLS stage and every IEEE 1547 inverter. The stiff C1 droop
   hid this: at 0.6 % the same case bottoms at 57.7–58.5 Hz.
2. **The settled boundary is a capacity boundary, and it sits well above zero.** Without windup, the
   island crosses the 59.3 Hz UFLS pickup **just below 100 MW of retained GPU load** (59.25 Hz at 100), and the former reaches its 150 MW
   rating near 190 MW. That is an existence proof of the shape. It is not a number. (§4b: no current
   limit.)
3. **Every row is still unquotable** until the former has a current limit and a power limiter that does
   not wind up. The table shows which way the answer moves. It does not give the answer.

## 6 · What this hands C2.1

C2.1 was scoped as "defend the parameters, check stability". It is now sharper:

1. **`wdrp` on the device base.** Adopt 0.0667 for a like-for-like 2 %, or justify another value on the
   device base. Record it as C2-a.
2. **Current limiting.** Either a REGF1 variant with a current limit, or an explicit external limiter.
   Without it, the first 200 ms, which is the binding constraint, is modelled as a 169 % overload.
3. **Anti-windup on `PIplim`**, or a reset on limit exit. Otherwise every island inherits the memory of its
   worst instant.
4. **Secondary restoration for the former.** D1's loop acts on `TGOV1N` only, and it reads
   `GENROU.omega`. In a machine-out island it does nothing, and it would read the wrong signal if it did.
5. **Shed timing.** The pre-shed 200 ms sets the nadir. How fast can a real shed land, and should the
   former trip GPU halls itself?
6. The **A4.5 REPCA1 retune** stability study, as planned.

## 7 · Status of C1's claims

| C1 claim | Status |
|---|---|
| Frequency must come from BusFreq, not `GENROU.omega` | **Fixed** in Track C code; guard passes and discriminates |
| Grid-following null test collapses in every arm | **Stands.** It does not depend on the former's tuning |
| Grid-forming is *necessary* | **Stands** |
| Grid-forming is *not sufficient*; island at 58.75 Hz with 0 GPU MW | **Withdrawn.** Integrator windup |
| 190 MW retained settles at 48.06 Hz | **Withdrawn.** Frequency limiter |
| Retained-load boundary is below zero GPU MW | **Withdrawn.** Just under 100 MW (settled, against 59.3 Hz) once windup is removed; unquotable until current limit |
| C1-b: null test is like-for-like at 2 % droop | **Withdrawn.** The former was at 0.6 % on its own base |
| Slow-only holds, fast-only and both collapse | **Re-test in C2.2.** Measured under the wrong droop |

**The sixth instance of the project's defect family, and a new sub-type.** The earlier instances were a
number that did not move when it should have. This one is a number that moved for the wrong reason: a
settled frequency set by controller memory and a software limit, read as a physical boundary.

## Files

* `c2_freq.py`: `run_island()`, `summarize()`, guard `check_island_freq_responds()`
* `c2_windup_test.py`: the `KIplim = 0` diagnostic (per-device parameter patching)
* `c2_rerun.py`: like-for-like droop re-run plus the guard
* `r40.json`, `windup.json`, `rerun.json`: raw outputs
