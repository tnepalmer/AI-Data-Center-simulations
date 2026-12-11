# Why Track C Rests on BWRX-300 × S7 — the Discriminating Case, and What It Costs

**Track C · 2026-09-17 · scope statement, written because a reviewer will ask**

> **One cell of an 81-combination × 7-scenario grid carries nearly every Track C number. That was a
> deliberate choice and it is defensible — but only as far as the choice actually reaches, which is
> narrower than the results read.**

---

## 1 · What the case is

**S7** — *"Reactor SCRAM: loss of the largest single generating unit, then reconnect."* One of seven
scenarios, and one of only two that run an ANDES transient (the other is S2, grid islanding). Per
decision **A4-b**, S7 islands the **full 250 MW campus**.

**BWRX-300** — GE Vernova's 300 MWe BWR, one of three reactors in the catalogue alongside NuScale
VOYGR 4×77 (308 MWe) and TerraPower Natrium (345 MWe + 155 MW TES).

## 2 · Why the pairing is not arbitrary — A5.2

A5.2 (10 Sep) established two things. Reactor trip and turbine trip are **interlocked** in commercial
practice; and whether the plant retains a **synchronous machine** after a scram is a **per-reactor
property**, not a common assumption:

| Reactor | State after scram | `post_scram_frac` |
|---|---|---:|
| NuScale VOYGR 4×77 | 3 of 4 modules keep running | 0.75 |
| Natrium 345 + 155 | hot salt tank keeps the turbine turning | 0.07 |
| **BWRX-300** | **turbine trips with the reactor — 0 MWe, and −7.0 MW of house load** | **0** |

> **BWRX-300 is the only one of the three that loses its sole synchronous source on any scram.**

NuScale and Natrium keep rotating inertia and a governor: the island sags, UFLS may fire, it settles.
BWRX-300 keeps nothing. Grid-**following** inverters require an existing voltage and frequency
reference; with the machine gone there is none, the TDS diverges, and the island collapses.

**Of 567 runs in the sweep, 27 are collapses — and all 27 are BWRX-300 × S7.** Nowhere else in the
grid does the island fail outright.

## 3 · Why that makes it the right case to design on

It is the **only configuration in the study where grid-forming storage is a precondition for there
being an island at all**, rather than an improvement to one that already exists. Everywhere else the
question is a matter of degree — how much nadir, how much shed. Here it is binary.

**This is what A5.2 did to C1.** The question stopped being *"does grid-forming storage help?"* and
became *"is grid-forming storage the precondition for a single-unit reactor to have an island?"*
A binary question admits a null test; a question of degree does not.

**C4's null test is built directly on it:**

> **Grid-FORMING island survives: `True`. Grid-FOLLOWING null arm survives: `False`.**

Same case, same disturbance, one variable changed. Had both arms survived, or both collapsed, the
former would be electrically inert and the result would be evidence of nothing — which is exactly
what happened when a 380 MW storage fleet was inert for five sprints, each version validated only
against the one before it.

## 4 · What narrowing to it costs — stated plainly

**Nearly every Track C number was measured in this one cell, at as-built plant gains:**

* the 212 / 275 / 300 MW inverter ladder
* the retained-load boundary curve
* the 20 ms shed-latency requirement (C2.1-b), priced at ~140 MW of inverter
* the relay stage-1 result (25 MW shed = 42.6 % of checkpoint work)

**Questions the project cannot currently answer:**

1. What does the grid-forming former do under **S2** (grid islanding, no scram)?
2. What does it do with **NuScale**, where a machine is still present — does it help, or fight the
   governor?
3. Does the 212 MW floor move at partial campus load?

**And the production sweep does not close any of them.** Today's 567-run sweep (A7.0) contains
**zero grid-forming cases** — `add_gfm_plant` is available in `andes_v12.py` but `build_9bus` does
not call it, so a case must ask for the former explicitly. Integration made the capability
**testable, not active**.

## 5 · The defensible claim, and the one to avoid

> **Defensible:** the discriminating case was chosen deliberately, because it is the only one where
> the answer is binary rather than a matter of degree, and the null test demonstrates the mechanism
> is real *in that case*.

> **Not defensible:** that the 212 MW floor, the boundary curve or the 20 ms requirement generalise
> to the other 80 combinations or the other six scenarios. They have not been shown to.

**The cheapest thing that would widen it** is a grid-forming arm on S2 for the same reactor — one
scenario, one configuration, and it separates *"the former replaces a lost machine"* from *"the
former stabilises any island."* That is a Track C follow-on, not a reopening.

## Files

`C2_int_and_C4.md` (the null test) · `C2_4_sweep_and_boundary.md` (the boundary) ·
`C3_relay_stage1_checkpoint.md` (the relay case) · A5.2 (the per-reactor scram property)
