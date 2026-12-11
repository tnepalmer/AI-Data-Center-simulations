# F4 — Does the reactor ranking survive its own largest assumption?

**Date:** 2026-09-26
**Dataset:** the 648-run sweep of record (81 combos x 8 scenarios), unmodified
**Script:** `f4_common_cause_sensitivity.py` -> `Track F/f4_common_cause_sensitivity.json`
**Simulation re-run:** none. See *Method* for why none is needed.

---

## Objective

The 648-run sweep ranks **NuScale 4x77 first at 78.66**, ahead of Natrium at
71.26 — a 7.40-point lead. Essentially all of that lead comes from one cell:
NuScale scores **100.0 on S7b** (the 24-72 h extended outage) while Natrium
scores 26.7-34.9 and BWRX-300 scores 0.0.

NuScale's 100.0 rests on decision **A-W5-f**, whose provenance class is
**assumed** — not sourced, not derived, not measured. A-W5-f holds that a scram
on one NuScale module leaves the other three running, so **3 x 77 = 231 MWe**
remains available and the campus is served outright.

The opposing hypothesis is **common cause**: whatever tripped one module trips
all four, leaving **0 MWe**. NuScale's own `adequacy_score_band` already carries
both ends, and the spread is **97.1 points**.

So the question this study exists to answer is not "is A-W5-f true" — that is a
reliability-data question, addressed at the end — but:

> **Does the ranking depend on A-W5-f, and if so, how strongly must one believe
> it for the ranking to hold?**

A point margin cannot answer that. A break-even can.

---

## Assumptions

1. Module independence is an **adequacy** question over 24-72 h, not a
   transient one. No frequency, voltage or thermal trace depends on it, so
   **S1-S6 and S7a are held fixed** and only the S7b term moves.
2. The stored `adequacy_score_band` ends are correct as computed. This study
   re-scores; it does not re-derive the adequacy calculation.
3. The O-7 weights are unchanged: S1-S6 = 1.0, S7a = S7b = 0.75, total 7.50.
   **S7b is therefore exactly 0.75 / 7.50 = 10.0 % of every ranking**, which is
   what makes a 100-point swing in one cell worth 10.0 points of mean.
4. `p` is treated as a **decision variable, not an estimate**. Nothing here
   claims a value for it.

---

## Method — and why no re-simulation is required

Every S7b record carries `adequacy_score_band` with both
`independent_231mw` and `common_cause_0mw`. All **81 of 81** records have it.
The sensitivity is therefore a **re-scoring** of the weighted O-7 mean with the
other end of the band substituted for the S7b term.

**Only NuScale's term may move.** Natrium and BWRX-300 are single units: a scram
takes the whole reactor whichever branch you believe, so both ends of their band
are the same number.

| Reactor | independent | common cause | band width |
|---|---|---|---|
| NuScale 4x77 | 100.0 | **2.9 – 11.1** | **97.1 pts** |
| Natrium 345+155 | 26.7 – 34.9 | 26.7 – 34.9 | 0 (degenerate) |
| BWRX-300 | 1.7 – 7.4 | 1.7 – 7.4 | 0 (degenerate) |

> **A defect caught in the first cut of this script, recorded because it changed
> a number.** The first version substituted `common_cause_0mw` for *every*
> reactor. Because the band ends are **raw adequacy, taken before the A5.3
> island-collapse override**, that silently undid A5.3 on BWRX-300 and lifted it
> from 60.61 to 61.04 — a change produced by bookkeeping, not physics. The
> `branch_applies()` guard now restricts substitution to reactors whose band is
> non-degenerate. Runs the branch does not apply to keep their **published**
> score, override included.

Three branches are reported, because the conservative end can be read two ways
and the difference is not cosmetic:

| Branch | S7b term for NuScale | Rationale |
|---|---|---|
| **A** | published (100.0) | the sweep as it stands |
| **B1** | `common_cause_0mw` (2.9-11.1) | the raw band end exactly as stored |
| **B2** | **0.0** | A5.3 applied consistently — see below |

**Why B2 exists.** The band's own note states both ends are raw adequacy,
*before* the A5.3 island-collapse override. BWRX-300 is a single unit at 0 MWe
in S7b: its raw adequacy is 1.7-7.4, but its stored score is **0.0**, because
A5.3 fires. A common-cause NuScale is in exactly that state — 0 MWe against a
250 MW campus. Applying A5.3 to BWRX and not to NuScale would score the same
physical situation two different ways. **B2 is the like-for-like treatment; B1
is the literal one.** Both are reported and they bracket the answer.

---

## Analysis

### The ranking flips, and it flips completely

| | Top combo | NuScale best | Natrium best | BWRX best | Order | Lead |
|---|---|---|---|---|---|---|
| **A** independent | NuScale + flywheel + Megapack 48u | **78.66** | 71.26 | 60.61 | NuScale > Natrium > BWRX | 7.40 |
| **B1** common cause, raw | Natrium + SC+flywheel + Megapack 48u | 69.77 | **71.26** | 60.61 | **Natrium > NuScale > BWRX** | 1.49 |
| **B2** common cause, A5.3 applied | Natrium + SC+flywheel + Megapack 48u | 68.66 | **71.26** | 60.61 | **Natrium > NuScale > BWRX** | 2.60 |

**It is not a near-miss at the top of the table.** On both conservative
branches, **ranks 1 through 27 are all Natrium** and the first NuScale
configuration appears at **rank 28**. Complete separation by reactor family —
so this is a reactor-level result, not an artifact of which storage combination
happens to lead.

Natrium's 71.26 is **identical across all three branches**, as it must be: its
band is degenerate, so nothing in this study touches it. That invariance is a
useful internal check on the re-scoring.

### The decision-relevant number: the break-even

Let `p` = the probability weight placed on module independence:

```
S7b_NuScale(p) = p * independent + (1 - p) * common_cause
```

Solving for the NuScale/Natrium tie:

| Against | Break-even `p` | Reading |
|---|---|---|
| **B1** | **0.168** | NuScale leads if module independence is more than ~**17 %** likely |
| **B2** | **0.260** | NuScale leads if module independence is more than ~**26 %** likely |

**So the honest statement of the result is a conditional, and it favours
NuScale.** The ranking does depend on A-W5-f — but the bar A-W5-f has to clear
is low. One would have to believe module independence is **less than roughly
one chance in four** for Natrium to take the top spot. For an integral PWR
design whose whole selling point is module independence, and where the modules
sit in a shared pool with shared I&C and shared support systems, a figure
*below* 26 % is a strong claim that would itself need evidence.

**This replaces A6.0-a's framing, not just its number.** A6.0-a expressed the
question as an 8.46-point S7 flip margin. A point margin is the wrong
instrument: it cannot say how much belief the conclusion consumes. The
break-even can, and it is the number to carry forward.

---

## Verification

Every figure reproduces by hand. S7b's share of the mean is
`0.75 / 7.50 = 0.1000` exactly.

| Check | By hand | Script | |
|---|---|---|---|
| Top NuScale combo, branch A | `589.975 / 7.50 = 78.6633` | 78.66 | matches; published CSV 78.7 at 1 dp |
| B2 = A minus a zeroed 100.0 term | `78.66 - 0.10 x 100 = 68.66` | 68.66 | exact |
| B1, combo's raw end 11.1 | `78.66 - 0.10 x (100 - 11.1) = 69.77` | 69.77 | exact |
| Break-even vs B2 | `(71.26 - 68.66) / 10.0 = 0.2600` | 0.2592 | agrees; residual is which combo leads at the tie |
| Break-even vs B1 | `(71.26 - 69.77) / 8.89 = 0.1676` | 0.1667 | as above |

**Physics sanity check.** A common-cause NuScale should land in BWRX-300's
regime, and it does: raw adequacy **2.9-11.1** against BWRX's **1.7-7.4**, both
near-total unserved energy. NuScale edges BWRX on 308 vs 300 MWe nameplate and
a different house load. Nothing anomalous.

**A second-order confirmation.** The 2.9-11.1 spread across NuScale
configurations at 0 MWe is decided entirely by **BESS sizing** — with the
reactor contributing nothing, storage is the only thing serving the residual.
That is exactly the behaviour F0-b's fix was supposed to restore, and it
confirms `ad_endurance` is no longer inert.

---

## What this does and does not settle

**Settled.** The ranking's dependence on A-W5-f is now quantified rather than
flagged. The conclusion "NuScale leads" is defensible, but it must be stated as
**conditional on module independence being more likely than ~1 in 4**, and the
project should state it that way in every downstream document.

**Not settled, and now the highest-value open item.** `p` itself. Estimating it
means asking what NuScale modules actually share: the reactor pool, the control
room and operating staff, I&C and the safety-related DC system, CVCS and
makeup, the ultimate heat sink, and offsite/onsite AC. **Common-cause failure
analysis of shared systems is standard PRA work**, and NRC's NuScale design
certification documentation, the FSAR common-cause sections, and NUREG/CR
common-cause parameter estimates are the places to go. A defensible `p`, even
as a range, would convert the project's headline result from conditional to
supported — and it is worth more than any further refinement of the transient
model.

**Watch for the correlated failure mode that this study does not model at all:**
a common-cause event that takes all four modules is also likely to be the kind
of event that disables the systems the adequacy calculation assumes are
available. B2 is conservative on generation; it is not conservative on
everything.

---

## Portfolio Deliverable

This is a clean **assumption-sensitivity / break-even study** on a design
selection, and it is the kind of thing that reads well in an interview because
it demonstrates the instinct to attack one's own result:

- identifies the single assumption carrying a conclusion
- quantifies its span (97.1 points on one term, 10.0 % of the ranking)
- re-scores without re-simulating, and says why that is valid
- catches and records a defect in its own first implementation that moved a
  number by bookkeeping rather than physics
- reports a break-even rather than an endpoint, because the endpoint is not a
  forecast
- verifies every figure by independent hand arithmetic
- names the reliability-engineering work that would close it, and the failure
  mode it still does not model

Presentable as a one-page trade-study exhibit with the three-branch table and
the break-even line.

---

## Decision Log entry

**Decision F4-a (proposed, for Nathan):** the reactor recommendation is stated
as **conditional** — NuScale 4x77 leads on the 648-run sweep, and that lead
holds provided module independence carries more than ~26 % weight (the stricter
of the two break-evens). Below that, Natrium leads and the separation is
complete.

- **Alternatives considered:** (a) keep the flat 7.40-point lead and footnote
  the assumption; (b) adopt the conservative branch as the base case and rank
  Natrium first; (c) state the conditional with its break-even.
- **Key assumption:** A-W5-f, provenance **assumed**.
- **Why (c):** (a) overstates what the data supports — a 7.40-point lead that
  vanishes on one assumption is not a 7.40-point lead. (b) understates it —
  it silently asserts `p < 0.26` with no more evidence than (a) had for
  `p = 1`. (c) is the only one of the three that is honest about what is known.
- **Risk:** a conditional recommendation is harder to present than a winner.
  Mitigated by the break-even being a single quotable number.
- **Revisit when:** a defensible `p` exists from common-cause failure data, or
  if the S7b weight changes (the break-even scales with it).
