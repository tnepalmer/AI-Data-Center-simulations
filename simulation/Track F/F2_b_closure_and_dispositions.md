# F2-b — closure: the three scenario dispositions, and what the A/B sweep can and cannot measure

**Track F · 27 September 2026.** Closes the F2-b row. Its exit criterion was
*"the islanded column of the architecture comparison exists"* — F6's arm B is
that column, 567 records. What was still owed is the part the sweep does not
supply by itself: **a stated disposition for each of the three scenarios F's
scoping said would change**, and an honest statement of what the comparison is
measuring.

Everything below is measured from `full/runs_A` (≡ the 648-run sweep of record)
and `full/runs_B`, 81 configurations each.

---

## 1 · S2 Grid Islanding — NOT APPLICABLE in arm B, by decision

Arm B holds **567 records = 7 scenarios × 81**, not 648. S2 is **absent, not
zero** — the same treatment O-3 gave S7b's transient terms, for the same reason.

| Alternative | Why rejected |
|---|---|
| Run S2 in arm B anyway | Its event is *losing a tie that does not exist*. It would be a scenario that reaches a pipeline branch and applies no disturbance — **the A4.0 inertness defect, recreated deliberately.** 405 of 567 runs once did exactly that. |
| Delete S2 from both arms | Destroys real arm-A information to buy symmetry. S2 is 51 PASS / 30 DEGRADED in arm A and is one of the two scenarios that produced the A4-d knife-edge. |
| Score it 0 in arm B | A zero is a measurement. There is nothing to measure. |

**Consequence, and it is already carried in F6:** the A/B comparison runs over
the **7 common cells at weight 6.50**, and arm A's full 8-cell mean at weight
7.50 is **not comparable with any arm B figure.** Any table that puts a 7.50
mean next to a 6.50 mean is wrong even if both numbers are right.

## 2 · S4 Black Start — F's own prediction is FALSIFIED

Track F's scoping (3 Sep, repeated in the workbench) said S4 *"becomes mandatory
and is the one genuinely new transient in the whole track."* Measured across all
81 configurations:

| S4, arm A → arm B | change |
|---|---|
| `cat_freq` | **bit-identical, 81/81** |
| `cat_power` | **bit-identical, 81/81** |
| `cat_ess` | **bit-identical, 81/81** |
| `cat_volt` | −1.4 max |
| `cat_therm` | −0.1 max, 54/81 |
| `weighted_score` | −1.5 max |

**There is no new transient.** Per decision **A4-a** the ANDES layer has never
had an `ext_grid` — the transient was already a black start into an island
before Track F existed, so removing a tie the transient layer never modelled
cannot change it.

**Named rather than smoothed over:** if a *mandatory* black start is to be a
distinct requirement, it has to be something A4-a does not already do — energising
a **fully de-energised campus**, cold, rather than picking up load in an island
that is already running. **That scenario does not exist in this model**, and F2-b
does not create it. It is an honest gap, and it is the only thing in F's scoping
that arm B failed to deliver.

This is the **fourth** prediction in this project to fail the same way:
reasoning from one regime's characteristic behaviour onto another's. The three
before it were C2.3's 55 mHz generalised onto Track A, the current-axis-versus-
frequency-axis timing, and the relay-dwell prediction in C3.

## 3 · The measured architecture effect is TWO scoring categories — and that is the headline

Across every non-scram scenario and all 81 configurations, exactly which of the
five categories move:

| Scenario | differs | max Δ | identical in 81/81 |
|---|---|---|---|
| S1 AI training surge | `cat_volt`, `cat_therm` | −6.2 / −0.6 | freq, power, ESS |
| S3 Cooling failure | `cat_volt`, `cat_therm` | −1.5 / −0.1 | freq, power, ESS |
| S4 Black start | `cat_volt`, `cat_therm` | −1.4 / −0.1 | freq, power, ESS |
| S5 Inference marathon | **nothing** | 0.0 | **all five — bit-identical** |
| S6 Training → inference | `cat_volt`, `cat_therm` | −6.6 / −0.2 | freq, power, ESS |
| S7a Prompt restart | `cat_volt` (+ the A2.6-d alarm) | −6.3 | freq, power, therm, ESS |

**⇒ The islanding penalty this sweep measures is the loss of grid VOLTAGE
SUPPORT, plus a trace of transformer thermal. It is not a frequency result at
all.** That is consistent across 6 scenarios and 486 paired runs, and it is a
much sharper statement than "−2.31 points".

It also explains the transformer alarm A2.6-d turned up: the same lost voltage
support is what holds T6 above nameplate long enough for the winding image to
integrate past E = 1.00.

## 4 · SCOPE LIMIT — this must travel with every A/B figure

**The transient layer never had a grid tie, in either arm.** A4-a made every
dynamic scenario islanded because grid-parallel load steps are flat by physics
(6.45 mHz at +25, +100 *and* +200 MW — the numerical settling floor). So:

> **The A/B sweep compares two DISPATCH-LAYER architectures that share one
> islanded transient. It cannot, and does not, measure the transient-frequency
> consequence of islanding.**

F-lbl's label *"architecture A, islanded transient"* is therefore not a caveat
on the tiles — **it is the definition of what was run.** A reviewer who reads
the A/B comparison as a transient study will be wrong, and the label is what
stops that.

**What would measure it:** an arm-A transient with an `ext_grid` present, which
A4-a deliberately does not build because it is the flat case. That is a defensible
scope limit, not a defect — but it has to be stated, because the track's own
framing ("what happens when there is no tie") invites the stronger reading.

---

## 5 · S7b — the finding: the one scenario where the tie matters most is scored as if it never existed

`evaluate_s7b_adequacy(smr, ess_objs, horizons_h, held_fabric_mw,
full_campus_mw, reduced_ops_facility_mw, scram_floor_is_module_availability)`
**takes no architecture argument, and no grid argument.** Its two scored terms:

* `ad_import` = 30 × max(0, 1 − required_import / demand) — it penalises the
  **requirement** for import, regardless of whether a tie exists to supply it.
* `ad_unserved` = 40 × served fraction, where served counts **firm generation
  plus storage only**.

So the S7b score is a pure function of (reactor × demand × horizon). **Δ between
the arms is +0.00 in all 81 configurations — and that is not evidence that S7b is
architecture-independent. It is evidence that only ONE architecture is
modelled**, and it is the islanded one.

**Read the consequence carefully: arm A — the grid-parallel architecture — is
scored across its single most grid-dependent scenario, a 24–72 hour reactor
outage, as though it had no grid.**

### The sensitivity, as an upper bound

Credit the tie fully in architecture A — import available, unserved zero,
`ad_endurance` unchanged (it is a held-fabric storage term and does not depend on
the tie):

| Reactor | `ad_endurance` | S7b now | S7b if the tie is credited |
|---|---|---|---|
| NuScale 4×77 | 30.0 | **100.0** | 100.0 — *needs no import at reduced ops; genuinely architecture-invariant* |
| Natrium 345+155 | 24.0 | 29.7 | **94.0** |
| BWRX-300 | 3.4 | 0.0 | **73.4** |

Propagated through the published 8-scenario weighted mean (S7b weight 0.75 of
7.50 = 10.0 %), best configuration per reactor:

| Reactor | mean now | mean if the tie is credited | Δ |
|---|---|---|---|
| NuScale 4×77 | **78.66** | **78.66** | +0.00 |
| Natrium 345+155 | 71.26 | **77.61** | **+6.35** |
| BWRX-300 | 60.61 | **68.02** | **+7.41** |

**A6.0-a survives — the order does not flip — but its margin collapses from
7.40 points to 1.05.**

That is a **tighter sensitivity than anything F4 or F5 examined.** F4 replaced
A6.0-a's point margin with a break-even on module independence and F5 met it with
a 3.5× margin; this axis is untouched by both, and it rests on an assumption the
project has **never written down**.

### And the two layers disagree about the same tie

| Layer | What it assumes about the grid tie |
|---|---|
| The sweep, S7b adequacy | **Zero credit.** Import is a penalty whether or not a tie exists. |
| F3's time-to-power model | **Full credit** — grid-tied availability is set to **1.0**, deliberately, to favour the grid-tied comparator. |

**Ninth instance of one decision living in two layers**, and the first in the
architecture dimension. Neither layer is wrong on its own; together they are
incoherent, and the incoherence flatters architecture B in the sweep and
architecture A in the schedule model.

### Proposed decision — F-11: does S7b credit the grid tie, and at what availability?

**This is a commercial and regulatory input, not a model output** — the same
class as F-7's 99 % availability target, and Nathan's to set. Three positions,
and F3's own evidence says the truth is not at either end:

1. **Full credit (1.0).** Architecture A has an interconnection; importing during
   a reactor outage is what it is for. Gives the table above.
2. **Zero credit** — the status quo. Defensible only as *"we do not rely on the
   tie"*, which is a real engineering posture but should then be **stated as a
   design decision**, not left as an unexamined default, and F3's 1.0 must change
   to match.
3. **Partial credit, and this is the interesting one.** F3 already found that
   grid-tied availability of 1.0 is **optimistic in both studied regions**:
   ERCOT **SB 6 makes curtailment MANDATORY for loads ≥ 75 MW during firm load
   shed**, and PJM's interim co-located service is **interruptible** with
   replacement rates still unset after FERC found BTM netting "no longer just and
   reasonable". **So the tie's S7b credit is a regional parameter**, which is
   exactly the architecture × region axis decision F-9 opened.

**⚠ Unlike A2.6-d, this one MOVES PUBLISHED FIGURES.** Crediting the tie changes
arm A — the sweep of record — and therefore the headline ranking margin, the
dashboards and every gate. It must be decided before it is implemented, and it
needs a re-run rather than a re-score (see `A2_6_d_alarm_not_a_trip.md` §8).

---

## 6 · F-int status

| Item | State |
|---|---|
| Suite green on the current code | **DONE** — 23 PASS, 0 FAIL, 0 LEAK, one contiguous in-process run, `logs/regression_v13_20260927_alarmfix.log`. Closes F2-b's own **O-8** (*"the state-leak detector has not been run against this change"*). |
| No published figure moved without being named | **DONE** — F6's amendment names the two that moved (−4.61 → −2.31, and the withdrawn 81-FAIL count), and A2.6-d records that zero sweep-of-record runs are affected. |
| Every artifact carrying an F result states its grid mode | **PARTIAL.** The four gates and the map are published at Rev R / N / T / 43. **The v13 dashboards are still unlabelled** — they are the largest F-lbl item and they become *the grid-parallel dashboards* under decision F-6. Needs Nathan's machine. |
| Arm B's own dashboard | **NOT BUILT.** F-6 requires a second, islanded dashboard. `gen_full_dash.py` renders from a run store, so it is one command against `full/runs_B` — but the arm-B scores in that store still carry the A2.6-d alarm penalty, so **render it after the arm-B re-run, not before.** |

## 7 · What F2-b leaves open

| # | Item | Why |
|---|---|---|
| **F-11** | Does S7b credit the grid tie, and at what regional availability? | §5. Moves published figures. Nathan's decision. |
| **The cold black start does not exist** | §2. A mandatory black start from a de-energised campus is not in the model, in either arm. | Would be a genuinely new transient; F predicted one and there is none. |
| **Arm B's stored scores carry the A2.6-d penalty** | Corrected figures are exact (`ws + 30`, 54 runs) but the store is not. | Needs an arm-B re-run before the islanded dashboard is rendered. |
| ~~**O-8**~~ | **CLOSED** — leak detector run across all 23 checks in one process. | |
| **O-2, O-4, O-5, O-6** | Unchanged provenance caveats from F2-b Rev B. | O-4 in particular: mode 3 (repair-limited, days to weeks) is in **no layer**, so every availability figure built from S7a + S7b is optimistic by an unquantified margin. |

## 8 · Portfolio note

The reportable result here is not the −2.31. It is the **decomposition**: a
two-architecture comparison across 486 paired runs where the answer turns out to
be *"two of five scoring categories move, both voltage, and the transient layer
was never able to see the difference at all"* — plus the discovery that the
scenario where the architectures differ most was scored by a function that
cannot tell them apart. **Finding the limit of your own instrument is a better
result than the number the instrument produced**, and it is the kind of thing a
design reviewer will test first.
