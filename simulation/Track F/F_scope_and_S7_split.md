# Track F Scheduled, S7 Split — Decisions of 17 September 2026

**Decisions by Nathan, 17 Sep · map Rev40 · supersedes the Track F stretch-goal scoping of 3 Sep**

---

## Decision 1 — S7 splits into S7a and S7b

| | **S7a — short outage, cause known** | **S7b — long outage, cause unknown** |
|---|---|---|
| Physics | prompt restart: trip cause identified and cleared, **and** enough excess reactivity to override the xenon already building | post-trip review plus xenon decay |
| Duration | minutes to ~1–2 h. **At end-of-cycle this window is effectively zero** — boron and rod worth are spent | **24–72 h** |
| Layer | ANDES transient | adequacy / economics |
| Covered by | grid-forming inverter, then BESS energy / shed to the checkpoint floor | grid import, backup generation, or curtailment — **no BESS covers this** |

**Why it had to split.** S7 carried a single assumed island duration of **115 minutes** (A5.1-a, never
sourced). The restart timeline is **bimodal**, and 115 min falls in the gap between the two modes:

* Xe-135 peaks at **~11.3 h** after a full-power trip, worth up to ~~**~2500 pcm**~~ **(corrected 7 Oct: ~3000 pcm equilibrium, ~4000 pcm post-trip peak; GE 1.7, `sourced`, F0-d §5.6)** of negative reactivity
* back to the equilibrium-at-power level at **~20 h**
* a small fraction of pre-shutdown by **~3 days**

> **115 minutes is not a conservative choice or an optimistic one. It is a value for a plant that does not
> exist** — too long to represent a prompt restart, far too short to represent a xenon-out one.

**Originated from Nathan (17 Sep), from the operations side:** a scram means a slow startup and an
investigation into cause. A prompt restart requires the cause to be *known*; an unexplained trip is a
post-trip review by definition, and that puts you past the xenon peak before restart is on the table.

**What is still owed.** The *distribution*, not a number — sourced from open commercial literature
(NRC / INPO / EPRI, licensee event reports for trip-to-sync times). This is Track F's **F0**.

## Decision 2 — `post_scram_frac` is a property of (reactor × trip cause)

**Second finding from the same conversation, and it is the sharper one.**

The model carries one `post_scram_frac` per reactor. NuScale's **0.75** is defensible only for an
**independent single-module trip with the cause known**. NuScale modules *are* designed independent —
each NPM is "an independent nuclear steam supply system coupled to a dedicated turbine-generator
system." But around that:

* modules share the **reactor pool as common ultimate heat sink**, one Seismic Category I building,
  and unified HVAC
* NRC approved **three operators for twelve reactors in one control room**
* NuScale's own beyond-design-basis analysis models **six modules scramming simultaneously**
* and for a FOAK plant with the cause unknown, procedural conservatism may bring the others down

> **On a common-cause trip `post_scram_frac` → 0, and NuScale becomes BWRX-300** — which the sweep
> already records as a collapse with grid-following storage.

**Nobody has estimated how much of the scram probability mass sits in the favourable branch.** The model
needs a small cause table where it currently has one number sitting on the most favourable case.

## Decision 3 — Track F is promoted off the stretch list, and runs BEFORE Track D

**Why before D.** The **N+1 reactor question**. If the islanded campus needs a second reactor, that is not
a line-item adjustment to a cost model — it roughly doubles the largest single CAPEX item and drags site,
fuel, staffing and licensing with it. A cost model that cannot represent two reactors gets rewritten
rather than adjusted.

**Why it is nearly free.** Track C finished 17 Sep against a plan that ran it to W11:

| | Planned | Now |
|---|---|---|
| Track C | W2–W3, W5–W11 | **complete 17 Sep** — W5–W11 freed |
| **Track F** | *(stretch, unscheduled)* | **W5–W7** |
| D1 CAPEX | W4–W5 | **W8–W9** |
| D2 LCOE / D3 $/min | W10–W13 | **W10–W13 — unchanged** |
| W14 | Thanksgiving slack | **untouched** |

> **Trigger, stated rather than discovered in November:** if F runs past W7, D1 slips to W9–W10 and
> D2/D3's tail lands in W14, the holiday buffer. At the W9 gate, if F is not complete, **cut F2's
> islanded sweep to the three scenarios that actually change and keep the adequacy answer**, which is
> the part Track D consumes.

**Entry criterion, recorded honestly.** Track F's own 3 Sep rule was *W5 freeze held* ✓, *C2 landed* ✓,
*and the 7 h Rev C slack untouched* — **not met**; the slack is spent and the program is ~31 h over.
That criterion was written to protect Track D, which is exactly what the sequencing decision is about.
**Overridden deliberately, not stepped over.**

## What Track F actually is — and it is mostly not a re-run

**Per decision A4-a (3 Sep), the dynamic scenarios already run islanded.** A grid-parallel load step
produces **6.45 mHz** at +25, +100 *and* +200 MW — the numerical settling floor. There was nothing to
simulate, so re-running the transients "purely islanded" largely reproduces existing numbers.

**Of eight scenarios post-split, three change:**

| Scenario | Islanded |
|---|---|
| S1, S3, S5, S6 | **reproduce** |
| S2 grid islanding | **becomes meaningless** — no grid to lose |
| S4 black start | **mandatory** — no external source to bootstrap from |
| S7b | **no grid import across 24–72 h** |

**What is new is the adequacy layer.** Three of Track F's four scoped pieces are capacity and economics:
adequacy / N+1, continuous load-following duty (the 0.5 Hz collective oscillation costs 410 mHz islanded
and is invisible grid-parallel), and the economics divergence. Only black start is a transient.

**Requirement this places on D1:** reactor count, backup generation MW, interconnection MW and
curtailment hours/year are **inputs, not constants**, from the first version.

**Labelling requirement.** The existing dashboard becomes **the grid-parallel dashboard**. Every existing
artifact that currently says nothing about grid mode must start saying **grid-parallel** explicitly —
otherwise there are two sets of numbers with no way to tell which architecture produced which. That is
the same defect family this project keeps finding: an unstated assumption inherited forward.

## Consequence — A6.0-a is no longer waiting on Nathan

It is **blocked on F0**. Two independent reasons the 8.46-point S7 gap is softer than it reads, both
found after that decision was written:

1. **The S7 column was measured on grid-following storage.** Track C showed grid-forming storage changes
   S7 qualitatively. Some of what NuScale is scored for — being the frequency reference — a former now
   supplies regardless of reactor. **Nobody has run NuScale or Natrium on S7 with a former.**
2. **`post_scram_frac` is (reactor × cause)**, per Decision 2 above.

> **Hypothesis F0 tests:** if the transient survives regardless of reactor *and* the outage is covered
> regardless of reactor, then **S7 stops discriminating between reactors at all** — and the decision
> falls back to S1–S6, where Natrium wins five of six. **Stated as a hypothesis, not a result.**

## References

`DECISION_grid_mode_and_track_F.md` (3 Sep) · `A6_0a_ranking_flip.md` · `A5_2_scram_physics.md` ·
`C_discriminating_case.md` · project map Rev40
