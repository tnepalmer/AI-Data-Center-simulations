# Design Decision — Grid Mode · and Track F (stretch)

**Date:** 2026-09-03 · **Decided by:** Nathan
**Arises from:** A4.0b/A4.0c — the discovery that grid-parallel load events produce
no frequency excursion, which forced the question of what the campus's normal
operating state actually is.

---

## DECISION A4-a — Grid-parallel with islanding capability

**The campus is behind-the-meter, synchronised to the utility in normal
operation, and islands on loss of grid.** It is not an off-grid facility.

### Alternatives considered
- **Intentionally off-grid.** A real design in this space — several SMR + AI
  proposals go grid-isolated to escape interconnection queues entirely.
  Rejected as the *base* case; retained as **Track F** below.
- **Weak-grid / finite short-circuit strength.** More realistic than an infinite
  bus, and it would make grid-parallel load events non-trivial. Deferred as
  future work — see Risks.

### Why
Behind-the-meter conventionally means grid-parallel; the 9-bus already models
it that way, with a tie at bus 3 that opens in S2/S7 (the scenario text already
calls it "BTM opens t=20 min"). It also keeps the interconnection as the answer
to reactor refuelling and forced outages, which a 30-day SMR outage otherwise
makes very awkward for a 24/7 load.

### Consequence for the scenario set
**Dynamic scenarios are evaluated islanded**, because grid-parallel is where the
risk is not. Measured 2026-09-03, natrium, 171 MW campus:

| Case | Peak frequency deviation |
|---|---:|
| Grid-parallel, +25 MW step | 6.45 mHz |
| Grid-parallel, +100 MW step | 6.45 mHz |
| Grid-parallel, +200 MW step | **6.45 mHz** |
| Islanded, +25 MW step | 226.00 mHz |
| Islanded, −25 MW rejection | 292.69 mHz |

6.45 mHz is the numerical settling floor — identical with no event at all. The
interconnection absorbs load events completely.

**This becomes a cited paragraph in the report, backed by these runs rather
than asserted:** *"With the tie closed, load events up to 200 MW produce no
measurable frequency excursion — the interconnection absorbs them. All dynamic
scenarios are therefore evaluated islanded, the condition the microgrid exists
to survive."*

### Risks
1. **The infinite-bus slack is optimistic.** A real interconnection has finite
   short-circuit strength, and a 250 MW campus is a large fraction of a typical
   substation. On a weak grid, load steps *would* move local frequency and
   voltage even tied. Standard practice, defensible, but flag it in limitations.
2. Grid-parallel operation is asserted to be dynamically uninteresting on the
   strength of an infinite bus. If risk 1 is ever addressed, revisit.

### Revisit if
Site selection lands somewhere with a genuinely weak interconnection; or the
interconnection queue makes grid-parallel commercially unavailable, which
promotes Track F from stretch goal to base case.

---

## TRACK F — Off-grid variant (STRETCH GOAL)

**Purpose:** build the same campus with no utility interconnection and compare
the two side by side. Not on the critical path; not to be started before the W5
freeze, and not at the expense of A2, A4, C or D.

### The question it answers
Grid-parallel and off-grid are not the same design with one switch flipped.
They differ in what the generation has to cover:

| | Grid-parallel (base) | Off-grid (Track F) |
|---|---|---|
| Normal frequency control | Interconnection | **SMR + BESS, continuously** |
| Load-following duty | Grid absorbs it | **Falls entirely on the plant** |
| 0.5–1.5 Hz collective oscillation | Invisible | **A permanent operating condition** |
| Reactor refuelling / forced outage | Import from grid | **Redundant generation or shutdown** |
| Sizing driver | Ride-through duration | **Everyday load following + availability** |
| Interconnection cost & queue | Real, and slow | **Zero** |

### Why it is worth doing
It converts a design assumption into a comparison, which is exactly what a
design review asks for. "We built it both ways and here is what each costs" is a
materially stronger result than "we assumed grid-parallel." It also directly
addresses the commercial driver behind most SMR + AI proposals — escaping the
interconnection queue — which Track D can price.

### What makes it cheap
Almost everything is reusable: the entire A1 load model, the 9-bus topology,
the scenario set, the sweep machinery, the scoring, the dashboards. The tie is
already a modelled element that opens.

### What makes it expensive — the genuinely new work
1. **Adequacy and availability analysis.** With no grid, reactor refuelling
   (weeks) and forced outages must be covered by redundant generation. This is
   an N+1 reactor question, or a very large backup generation question, and it
   is the core of Track F rather than an afterthought.
2. **Continuous load-following duty.** The measured 0.5 Hz oscillation costs
   410 mHz islanded. Grid-parallel that is a non-event; off-grid it happens all
   day, every day, and it drives BESS cycling, degradation and sizing.
3. **Black start with no utility.** S4 stops being a convenience and becomes
   mandatory — there is no external source to bootstrap from.
4. **Economics diverge sharply.** No interconnection cost or queue, against
   redundant generation and a much larger storage fleet.

### Rough effort
**12–18 h**, dominated by items 1 and 2. Feasible only if the semester stays
ahead of pace and A2/A4/C/D are clear.

### Entry criterion
Do not start Track F until the W5 load-input freeze has held, Track C's C2 has
landed, and the 7 h Rev C slack is still untouched. Same discipline as the
Track B un-pause trigger.

### Portfolio note
A two-architecture comparison with quantified trade-offs is the single most
interview-legible artefact this project could produce. If time allows only one
stretch item, this is the one.
