# A1.5 — Tier Collapse and the Critical-Load Curve

**Track A · Deliverable A1, task A1.5**
**Date:** 2026-09-02 · **Status:** derived — **this is the deliverable Track C3 was blocked on**
**Model:** `Track A/tier_collapse_model.py`

---

## 1. Objective

Two things:

1. **Tier collapse.** A1.1–A1.4 produced a component-level load model. ANDES
   consumes tiers. Collapse one into the other and state each tier's *dynamic
   character*, not just its MW.
2. **The critical-load curve.** The Rev C plan asked for "critical MW" as the
   denominator of a ride-through calculation. That framing is wrong, and this
   document replaces it.

---

## 2. Tier collapse

| Tier | MW | Character | Note |
|---|---:|---|---|
| **T1** IT at the rack PDU | 199.9 | **FAST** | slews at the collective rate, 0.5–1.5 Hz, ±30% |
| **T2** Cooling | 21.6 | **SLOW**, τ = 130 s | first-order lag; floor 1.0 MW; 7.9 MW non-sheddable |
| **T3** Network + storage | 16.5 | **FLAT** | optics traffic-independent; ~0.5 MW ASIC swing |
| **T4** Facility BOP | 0.3 | **FLAT** | lighting, security, admin HVAC, exterior |
| **T5** Distribution losses | 3.6 | **FAST (instantaneous)** | I²R follows load with no lag |
| **Facility total** | **241.9** | | |

| | MW | % |
|---|---:|---:|
| Fast-slewing (T1 + T5) | 203.5 | **84.1** |
| Lagged (T2) | 21.6 | 8.9 |
| Flat (T3 + T4) | 16.8 | 6.9 |

Cooling is now referenced to **IT + network**, not GPU alone — the ~16.5 MW of
switches sit in the halls and generate heat like everything else. That was the
A1.4 open item; it is closed here.

**The fast fraction is 84.1%, against 66.0% under the original constants.**
Every step in S1–S7 is a larger fraction of the island than the v12 sweep
assumed.

### T5 — resolved: it is not a load, and the model understates it 18×

T5 is I²R and transformer load loss between the SMR bus and the rack. The ANDES
9-bus model already computes network losses from its own line impedances, so a
lumped 3.6 MW load term would double-count. Checked directly against
`andes_v12.py`:

```
LINES = [("L_Grid",3,2,0.001,0.005), ("L_SMR",1,2,0.002,0.020),
         ("L_MV",  4,...,0.001,0.008), ("L_ESS",4,5,0.001,0.004),
         ("L_Cool",4,6,0.002,0.010),   ("L_Net",4,7,0.003,0.012),
         ("L_GPU", 4,8,0.001,0.006),   ("L_BOP",4,9,0.004,0.015)]
```

`L_GPU`, `L_Cool`, `L_Net` and `L_BOP` are the campus distribution feeders from
the MV bus to each load bus, so the physics *is* already there. But on
`BASE_MVA = 500`:

| Line | r (pu) | Flow | Loss |
|---|---:|---:|---:|
| L_MV | 0.001 | 241.9 MW | 117 kW |
| L_GPU | 0.001 | 199.9 MW | 80 kW |
| L_Cool | 0.002 | 21.6 MW | 1.9 kW |
| L_Net | 0.003 | 16.5 MW | 1.6 kW |
| L_BOP | 0.004 | 0.3 MW | 0.004 kW |
| **Total modelled** | | | **0.20 MW** |

**Against 3.6 MW derived — the model understates campus distribution loss by
about 18×.** The `r` values are placeholders, not derived conductors.

**Resolution: do not add T5 as a load constant.** Losses belong in the network
where they physically occur. Instead, the line parameters must be replaced with
real transformer plus feeder impedances — and that is an **A2.2 deliverable**,
not an A1 one.

This is worth more than the 3.4 MW it recovers. The same `r` and `x` values also
set voltage regulation, fault duty, and the source impedance the GPU bus sees —
which is what the `UV_TRIP_V_PU = 0.70` undervoltage relay reacts to, and what
the v12 CCT study rests on. Carrying `L_GPU` at `r = 0.001, x = 0.006` treats a
34.5 kV → 415 V distribution path as if it were transmission line. Real
distribution is resistive (R/X well above 1) and transformer-dominated.

**A2.2 and A2.3 now own a defect that reaches further than the load model.**

---

## 3. IT load states

| State | MW at PDU | % of full |
|---|---:|---:|
| Full training | 199.9 | 100 |
| **Writing a checkpoint** | **58.7** | **29** |
| Racks de-energised (management only) | 0.31 | 0.2 |

The checkpoint state is built line-by-line from the A1.1 budget: GPUs fall to
an I/O-wait state (published measurement is that communication-phase GPU power
is "close to idle power"; taken conservatively at 15% of TDP rather than true
idle), the NVLink fabric to 50%, while **CPUs, NICs, DPUs and in-rack storage
stay at 100%** — they are what is doing the work during a checkpoint.

Note the consistency check with A1.4: a brief sub-second collective produces a
~30% facility dip, while a sustained multi-minute checkpoint goes far deeper.
Both are true — the longer the pause, the more of the stack settles toward idle.

---

## 4. The step the ride-through itself creates

**Starting an emergency checkpoint drops IT by 141.2 MW in seconds — 58% of
facility load.**

That is larger than any disturbance currently modelled in S1–S7. And it is a
**load rejection**, so it pushes frequency *up*, on an island that has just
lost generation and is carrying **latched** UFLS shed from the trip (v12
implements shed as latching negative-shunt Alters).

The sequence is therefore: trip → under-frequency → UFLS sheds 25 MW → the
cluster begins checkpointing → another 141 MW of load disappears over seconds →
the island is now massively over-generated with 25 MW of load latched off.

**C3 cannot model ride-through as a constant-load problem.** The load
trajectory is part of the disturbance, and the over-frequency excursion after
the checkpoint may be the binding constraint rather than the initial nadir.
Nothing in the v12 scenario set currently exercises this.

---

## 5. The critical-load curve

Critical load is a decreasing staircase, not a scalar.

### Fabric held up (fast restart preserved)

| Phase | Duration | IT | Cooling | Network | Total | MWh |
|---|---:|---:|---:|---:|---:|---:|
| 0 Checkpoint | 240 s | 58.7 | 14.0 | 16.5 | 90.8 | 6.06 |
| 1 GPU shutdown | 120 s | 0.3 | 3.7 | 16.5 | 21.1 | 0.70 |
| 2 Thermal decay | 1200 s | 0.3 | 1.8 | 16.5 | 19.2 | 6.40 |
| **Energy to a safe state** | | | | | | **13.2 MWh** |
| Indefinite hold rate | | | | | **18.4 MW** | |

### Fabric shed after the checkpoint

| Phase | Duration | IT | Cooling | Network | Total | MWh |
|---|---:|---:|---:|---:|---:|---:|
| 0 Checkpoint | 240 s | 58.7 | 14.0 | 16.5 | 90.8 | 6.06 |
| 1 GPU shutdown | 120 s | 0.3 | 3.7 | 16.5 | 21.1 | 0.70 |
| 2 Thermal decay | 1200 s | 0.3 | 1.8 | 2.0 | 4.5 | 1.49 |
| **Energy to a safe state** | | | | | | **8.3 MWh** |
| Indefinite hold rate | | | | | **3.7 MW** | |

Note that **cooling does not follow the IT drop.** It is still at 14.0 MW
averaged across the checkpoint phase, because τ = 130 s and there is 10.9
MWh-thermal parked in the loops that has to come out regardless. That lag is
the entire reason cooling is critical load.

---

## 6. Why this reframes C3

The Rev C framing was *ride-through time = usable MWh ÷ critical MW*. With a
200 MWh fleet against a flat 37.9 MW that produced ~5.3 hours.

**The real requirement to get the GPUs down safely is 8–13 MWh — about 7% of
that fleet.**

**Energy is not the binding constraint.** Two other things are:

1. **Power in the first seconds**, before the checkpoint drop lands. For a few
   seconds the storage fleet must carry the full 241.9 MW facility, and 84% of
   that is fast-slewing load with no thermal inertia behind it. This is a
   grid-forming *power and bandwidth* problem, which is exactly what C1/C2 are
   for.
2. **The hold decision** — 3.7 MW versus 18.4 MW indefinitely. On the 200 MWh
   fleet that is 55 hours versus 11 hours. **That is a restart-time trade, not
   a physics limit**, and it is currently nobody's decision.

### What C3 should now produce

Not "how long can the BESS hold." Three numbers:

1. **MW and bandwidth** to survive the first ~10 seconds at full facility load.
2. **8–13 MWh** to reach a safe shut-down state — small, and probably not
   sizing-relevant.
3. **The hold curve**: MWh versus hours of site-alive time, at 3.7 MW or
   18.4 MW depending on the fabric decision. This is the curve Track D prices.

The third is the one a reviewer will remember, because it converts a
reliability question into a dollar figure per hour of preserved restart
readiness.

---

## 7. Assumptions

| # | Parameter | Value | Class |
|---|---|---|---|
| C1 | Checkpoint duration | 240 s | **Industry practice** — a published 800B-parameter production run shows a median checkpoint duration of 3.6 min. Emergency checkpoint taken as the same, conservatively: a flash/local checkpoint is faster but is not durable off-node, which a site shutdown requires. |
| C2 | Checkpoint size basis | 14 bytes/parameter | Industry practice (published sizing formula) |
| C3 | GPU power in I/O wait | 15% of TDP | Engineering assumption, conservative against the published "close to idle" measurement |
| C4 | NVLink in I/O wait | 50% | Engineering assumption |
| C5 | Orderly GPU shutdown | 120 s | Engineering assumption |
| C6 | Thermal decay window | 1200 s | Engineering assumption, ≈9τ |
| C7 | Hold-state management load | 2.0 MW | Engineering assumption |

**The weakest of these is C1**, and it is also the one the answer is most
sensitive to — Phase 0 is 46–73% of the total energy. If the design intent is a
flash checkpoint to node-local NVMe followed by an asynchronous flush, Phase 0
collapses to tens of seconds and the energy requirement roughly halves. That is
a real architectural choice about the storage tier and it belongs in the log.

---

## 8. Design Decision Log entries

**Decision A1.5-a — RESOLVED 2026-09-03 (Nathan).** Size the storage fleet on
the **held-fabric hold rate of 18.4 MW**; leave the operating strategy
uncommitted.
*Alternatives:* size on the shed-fabric rate of 3.7 MW (8.3 MWh to a safe state,
55 h on a 200 MWh fleet) — rejected as a design basis.
*Reason:* designing for the higher number and operating at the lower one is
safe; the reverse leaves the fleet short. The conservatism is also nearly free
for the shutdown case — 13.2 versus 8.3 MWh is 2.5 % of a 200 MWh fleet — while
being decisive for the hold-alive case, 11 h versus 55 h. Keeping both operating
modes live is what lets C3 publish an MWh-versus-hours curve instead of a single
point.
*Counter-consideration recorded:* "conservative" points in opposite directions
here. 18.4 MW is conservative for **sizing**, but shedding the fabric is
arguably conservative for **restart risk** — a shed fabric is a bet that 608,256
transceivers relink cleanly on the way back up.
*Risk:* the decision does not truly bind until the site-alive duration
requirement exists. That requirement is still unwritten.
*Revisit if:* a required hold duration is set, or Track D shows the marginal
MWh priced above the restart-time value it buys.

**PREREQUISITE THIS EXPOSES.** "Ride through and shut down" and "ride through
and resume" are different products with different price tags, and the project
has never stated which one it is building. **That requirement should be settled
before C3 runs**, because it determines whether the fabric decision is worth
2.5 % of the fleet or 5x of it.

**Decision A1.5-b — OPEN.** Durable off-node checkpoint (240 s) versus flash
local checkpoint plus asynchronous flush (tens of seconds).
*Impact:* roughly halves the energy to a safe state.
*Risk:* a local checkpoint is only useful if the nodes come back; for a site
shutdown of uncertain duration it may not be.

**Decision A1.5-c.** Cooling is referenced to IT + network, not GPU alone.
*Reason:* switches are in the halls and are air-cooled, loading the expensive
residual-air path.
*Impact:* +1.6 MW.

---

## 9. Open items

1. **Line impedances are placeholders** → A2.2 derives real transformer and
   feeder values; A2.3 inherits them for fault duty and the GPU-bus source
   impedance. `DISTRIBUTION_LOSS_FRAC` is **not** patched into the load
   constants — see §2.
2. **A1.5-a fabric hold decision** — before C3.
3. **A1.5-b checkpoint architecture** — before C3.
4. **The over-frequency excursion after the checkpoint drop is unmodelled.**
   S1–S7 contains no scenario that exercises a 141 MW load rejection onto an
   island with latched UFLS. C3 needs one, and it may be the binding case.
5. Cooling's two-lag split (fast pumps/fans, slow plant) is still deferred from
   A1.3 — it matters more now that Phase 0 dominates the energy integral.

---

**A1 status:** A1.1–A1.5 complete. A1.6 (PUE check, 1.5 h), A1.7 (doc + patch,
1 h), A1.8 (regression delta, 2 h) remain.

---

## Sources

- VAST Data, *Optimizing Checkpoint Bandwidth for LLM Training* — 14 bytes of checkpoint per parameter; 405B-parameter model ≈ 5.67 TB; production global checkpoint bandwidth 50–200 GB/s; an 800B-parameter run with a 40-minute interval, **median checkpoint duration 3.6 minutes**, ~9% training overlap; only one data-parallel replica is written, so bandwidth scales sublinearly with cluster size.
- *Power Stabilization for AI Training Datacenters*, arXiv:2508.14318 — compute-phase GPU power close to TDP, communication-phase power "close to the idle power"; aggregate datacenter oscillation of tens of MW; variation from once per second to once every tens of seconds; 10.5% energy overhead for a 90% power-floor smoothing scheme.
- *Wide-Area Power System Oscillations from Large-Scale AI Workloads*, arXiv:2508.16457 — 30% demand reduction during synchronization phases, 0.5–1.5 Hz dominant training band.
- Prior Track A deliverables: `A1_1_A1_2_rack_and_campus.md`, `A1_3_cooling_load_derivation.md`, `A1_4_network_and_bop.md`.
