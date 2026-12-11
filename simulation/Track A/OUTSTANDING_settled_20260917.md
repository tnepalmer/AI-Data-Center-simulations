# Outstanding Items — Three Settled, 17 September 2026

**Track A's open-decision queue · written while the seventh sweep ran · none of these moves a load input**

---

## A3-a · The density limit becomes a decision with a trigger

**Status: CLOSED.** Effort was estimated at under an hour and that was right — it is documentation, not analysis.
The analysis was done in A3.1; what was missing was the *decision*.

### The decision

> **The campus pod and CDU architecture is sized for a maximum rack peak of 162.5 kW.**
> **Trigger: if a selected rack platform exceeds 162 kW peak, the pod and CDU architecture is reopened.**

### Why it needs a trigger rather than a note

A3.1 found the campus has **4.8 % density headroom, not the 5× the scope note assumed**. Four independent
constraints land within 5 % of each other on the 8-rack pod:

| Constraint | Limit |
|---|---:|
| Unit substation | 171.0 kW/rack |
| Whip | 169.6 kW/rack |
| Busway | 166.3 kW/rack |
| **CDU (binding)** | **162.5 kW/rack peak** |

**GB300 at its 155 kW peak uses 95 % of the binding one.** Four separate catalogue selections, none aware of
the others, converging within 5 % is **convergence, not margin** — nobody designed that headroom in, and
nobody will notice when it goes.

**The step that clears it is smaller than the last one already taken.** GB200 → GB300 was +10 kW nominal.
One more step of that size exceeds 162.5 kW peak and the pod architecture no longer closes.

*Alternatives considered.* (a) Leave it in the A3.1 write-up — rejected: a finding in a document nobody
re-reads is how a 95 %-utilised constraint gets rediscovered by the next person, expensively. (b) Design
headroom in now — rejected as premature: it is a real CAPEX increase against a platform choice that has not
been made, and A3.1 shows the binding constraint is *thermal*, so the fix is a CDU change rather than a
general uprating.
*Risk:* the trigger is only useful if someone checks it when the platform changes. It belongs in the rack
selection criteria, not only in the decision log.
*Revisit:* when a rack platform is selected, or if the CDU vendor changes.

---

## A3-b · The fabric is parameterised on rack count; it is physically per GPU

**Status: CLOSED as a recorded defect with no numerical change.**

A1.4 sizes the network tier per **rack**. The physical driver is **per GPU** — optics and switch ports are
provisioned against GPU count, not against how many GPUs happen to share a chassis.

**At the current 72 GPUs/rack the two are identical, so no constant moves and no result changes.** They
diverge at any other density, which is exactly the condition A3 exists to enable.

> **Corrected basis: `NETWORK_BASE_MW` is 16.5 MW at 101,376 GPUs — a per-GPU figure — not 16.5 MW at
> 1,408 racks.** The number is unchanged; what changes is what it scales with.

**Why this is worth recording rather than fixing in code today.** The constant is frozen on Monday and the
value does not move, so editing it now would be churn against a freeze for no numerical gain. What must not
happen is someone re-running the campus at a different density and scaling the network tier by racks. That is
a **latent density assumption**, and A3.1 already found one of those pointing the wrong way (the cooling ratio,
which turned out to be density-*invariant* — span 0.004 — against a scope note that assumed it would fall).

*Action:* the per-GPU basis is stated in the A1.4 derivation and in the decision register; the code change
lands with any future density re-run, not before the freeze.

---

## The protection scope statement — drafted, after being chosen against five times

**Status: DRAFTED HERE.** It has been the one-hour prose item since week 1. It stopped being hygiene on
11 September, because **C2.1-b put a requirement inside the boundary it is supposed to define.**

### The statement

> **Protection scope — what this study models, and what it does not.**
>
> This project models protection at two distinct timescales, and the boundary between them is deliberate.
>
> **Inside the ANDES transient model, operating in cycles:** under-frequency load shedding (UFLS stage 1 at
> 59.3 Hz, stage 2 at 58.5 Hz, each with a 6-cycle security delay and a latching shed), and the GPU-bus
> under-voltage element (0.70 pu, 0.500 s, per ITIC and ERCOT NOGRR 282 / NPRR 1308). These act on the
> sub-second dynamics and are coupled to the simulation by a fixed-point iteration that admits one event per
> pass, earliest first, so an earlier shed can prevent a later stage that would otherwise have been detected.
>
> **Inside the 60-second pandapower dispatch layer:** steady-state overload and under-voltage *screening*
> only, plus an IEEE C37.2 device-49 transformer thermal replica (two time constants, τ_winding 5 min,
> τ_oil 150 min per IEC 60076-7:2018). **This layer cannot represent a breaker operating in cycles and must
> not be read as if it could.** It answers "is any element being thermally or electrically overstressed over
> minutes", not "does protection operate correctly during a fault".
>
> **Explicitly out of scope:** short-circuit current calculation to IEEE 551, time–current curve coordination,
> relay setting sheets, arc-flash incident energy, and ground-fault protection. These require impedance and
> equipment data the project does not have, and a credible study is 30–40 hours. Fault behaviour is addressed
> only through the S8 three-phase fault and critical-clearing-time study, which establishes that the islanded
> CCT of 18–21+ cycles sits at least 3× above typical 3–6 cycle clearing.
>
> **One requirement sits on the boundary and is called out because nothing in the present scheme satisfies
> it.** C2.1-b requires the post-scram load shed to land within approximately **20 ms**, as a direct transfer
> trip off the reactor trip signal. UFLS cannot do this: it picks up in 6 cycles (100 ms) and must then open a
> breaker. The scram is a *known* event at t = 0, so the island need not wait to measure its consequences.
> **Whether hall breakers or rack-level power capping can act in 20 ms is open (Q9), and it is a protection
> and controls question with a capital-cost answer: C2.4 priced 20 ms of shed latency at roughly 140 MW of
> grid-forming inverter, and at commodity C-rates that drags about 280 MWh of cells with it.**

### Why the paragraph kept getting deferred, and why it should not be again

It was hygiene while it only said what was missing. **It is now the document in which a real requirement is
either ruled in or ruled out**, and the requirement is the most expensive open question in the project. A
reviewer who asks "what protects this campus and how fast" currently has to assemble the answer from A2.6-c,
the A2.7 drawing and C2.1-b separately.

---

## Not settled today, and deliberately

**A4-d — make `fs_settle` continuous.** This is a **scoring** change. It flipped 30 verdicts on 0.3 mHz once,
and it moved nothing in A6.0 — which is luck, not evidence. **It must not land next to a sweep**: doing it now
would make the seventh sweep's dashboard stale the moment it was built. It needs its own re-sweep after.

**A4-e — reconcile the two UFLS models.** Genuine work (~3 h), and it is the **last open member of the
one-decision-two-layers family** that has produced five separate defects. Worth doing properly rather than
squeezing in.

**A6.0-a — ratify deciding the reactor on S7.** Waiting on Nathan, not on analysis.

**The revised milestone dates.** Still the cheapest open item on the project and still not ours: it needs the
team to confirm what replaced 12 Aug / 10 Oct / 4 Nov.

## Files

This note · to be folded into `A_DECISION_REGISTER.md` and the A1.4 / A2 write-ups
