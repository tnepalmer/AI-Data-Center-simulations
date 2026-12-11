# A3.1 — Density Scaling: What Moves With kW/Rack, and What Doesn't

**Track A · 2026-09-11 · post-gate · model `a3_density_scaling.py`**

A3 was budgeted at 4 h, listed first on the cut list, and scoped as *"how the
split moves with kW/rack — which A1 tier ratios are density-invariant (network,
BOP) versus density-sensitive (the cooling ratio drops further as the liquid
fraction rises)."*

**Two of the three predictions in that sentence are wrong,** and the model says
so from the A1 deliverables' own numbers.

---

## 1 · The headline: the campus has 4.8 % density headroom, not 5×

Four constraints act on the 8-rack pod. They were set independently — NEC
ampacity by A2.5, a busway catalogue by A2.5, a CDU catalogue by A1.2, and a
transformer rating by A2.2 — and nobody checked them against each other.

| Constraint | Max kW/rack (peak) | GB300 peak uses |
|---|---:|---:|
| Unit substation — 3000 kVA, 2 pods | 171.0 | 91 % |
| Rack whip — 250 kcmil Cu, NEC 310.16 | 169.6 | 91 % |
| Pod busway — 2000 A, 8 racks | 166.3 | 93 % |
| **In-row CDU — 1.3 MW, 8 racks** | **162.5** | **95 %** |

**All four land within 5 % of each other**, and the binding one is **thermal,
not electrical**. The GB300 at its 155 kW peak sits at **95 % of the CDU**.

> **The architecture has about 8 kW/rack of headroom.** Not 5×, not 2× — one
> product generation, and arguably not even that: GB200 → GB300 was 132 → 142 kW
> nominal, so the next step of the same size lands *past* the CDU limit.

Convergence this tight is usually good design. Here it is coincidence — four
separate catalogue selections, none aware of the others — and coincidence is
not a margin. **It should be stated as a design constraint in the report, not
left to be rediscovered.**

## 2 · Prediction 1 was right: the network tier is density-invariant — for the wrong reason

The A3 scope note said network and BOP are density-invariant. Network is. But
the reason matters, because it exposes a latent assumption in A1.4.

**A1.4 sizes the fabric per rack** — *"Leaf switches (1 per rack), 1,408"*. The
fabric is physically sized per **endpoint**: at radix 144 split 72 down / 72 up,
one leaf serves 72 GPUs. At the reference rack those are the same number, so
nothing distinguishes them — and off the reference point they diverge completely.

Two ways a rack gets denser, and they behave oppositely:

| kW/rack | Racks | GPUs | Network MW | Network % of IT |
|---:|---:|---:|---:|---:|
| **Mechanism A — more GPUs per rack, same TDP** | | | | |
| 142 | 1,408 | 101,358 | 16.49 | 8.25 % |
| 300 | 666 | 101,358 | 16.49 | 8.25 % |
| 710 | 282 | 101,358 | 16.49 | 8.25 % |
| **Mechanism B — same 72 GPUs, higher per-GPU TDP** | | | | |
| 142 | 1,408 | 101,358 | 16.49 | 8.25 % |
| 300 | 666 | 47,976 | 7.80 | 3.90 % |
| 710 | 282 | 20,272 | 3.30 | 1.65 % |

**Mechanism A leaves the network tier exactly unchanged** — packing more GPUs
into a rack does not change how many GPUs a 200 MW campus contains.
**Mechanism B cuts it by a factor of five.**

> **kW/rack does not drive the network tier at all. W/GPU does.**
>
> The load model is parameterised on the wrong variable for this tier. It does
> not matter today, because A1.4 was built at the reference point where the two
> coincide. It matters the moment anyone reruns the campus at another density —
> which is exactly what A3 exists to enable.

**Real roadmaps do both at once**, so the honest planning statement is that the
network tier tracks **campus GPU count**, and GPU count follows per-GPU power,
not rack power. A 5× density step made entirely of higher-TDP silicon would take
the network tier from 16.5 MW to about 3.3 MW — a **13 MW** swing, comparable to
the entire cooling tier.

## 3 · Prediction 2 was wrong: the cooling ratio is *not* density-sensitive

The scope note predicted *"the cooling ratio drops further as the liquid
fraction rises."* A1.3's own sensitivity table settles it:

| f_liq | Cooling ratio |
|---:|---:|
| 0.75 | 0.0970 |
| 0.85 | **0.0950** |
| 0.95 | 0.0930 |

**Span 0.004 across the entire plausible range** — against `CHILLER_FRACTION`'s
span of **0.079**, twenty times larger.

The ratio is set by how much heat goes through a chiller and by pump and fan
pressure drops. Every one of those is a **per-MW-of-heat** term. Density changes
W/m², not W, and the plant is sized on W.

> **The cooling ratio is density-invariant to within 0.004.** The prediction was
> wrong in the direction that would have flattered a high-density design —
> "denser is cheaper to cool" is not true here, and A1.3 already contained the
> evidence.

What *is* density-sensitive is the **CDU count and the stranded capacity in it**
(§5), which is a capital cost, not a load ratio.

## 4 · The 800 VDC question, which A2.4 half-answered already

| kW/rack | 480 VAC 3-ph | ×1.25 | 415 VAC 3-ph | 800 VDC | ×1.25 | Rack connection |
|---:|---:|---:|---:|---:|---:|---|
| 142 | 186 | 233 | 216 | 194 | 242 | 250 kcmil whip |
| 200 | 263 | 328 | 304 | 273 | 341 | 2× parallel whip |
| 400 | 525 | 656 | 607 | 546 | 682 | 4× parallel / busbar |
| 710 | 932 | 1,165 | 1,078 | 969 | 1,211 | **bolted busbar only** |
| 1000 | 1,313 | 1,641 | 1,519 | 1,364 | 1,706 | **bolted busbar only** |

**480 VAC three-phase moves 831 W per amp; 800 VDC moves 800.** The AC plane
carries *more* power per amp. Every DC advantage here is **conductor count**
(2 instead of 3), not current.

| Comparison | Conductor metal saved |
|---|---:|
| 800 VDC vs **415** VAC 3-ph | 40 % — close to the ~45 % vendor claim |
| 800 VDC vs **480** VAC 3-ph | **31 %** |

> **A2.4-a's 480 V selection already banked 14 % of the 800 VDC benefit**, and
> A2.5 measured exactly that. The vendor's headline is quoted against the
> international 415 V plane. On this campus the remaining prize is 31 %, not 45 %,
> and it should be argued on conductor count and rectifier-stage removal rather
> than on amps.

**Note the column that does not save the architecture:** at 710 kW/rack the DC
current is 969 A against the AC 932 A. **800 VDC does not rescue the rack whip** —
at 5× density the rack connection becomes a bolted busbar on either plane, and
the rack stops being a pluggable unit. That is a maintainability and
commissioning change, not an electrical one.

## 5 · Prediction 3: BOP is density-sensitive and irrelevant

BOP tracks conditioned floor area (4.0 m²/rack), so it falls with density:
0.290 MW at 142 kW/rack, 0.058 MW at 710. **A 0.23 MW swing on a 235 MW
facility — 0.1 %.** It is density-sensitive and not worth modelling as such.

## 6 · Assumptions and limits

* **Fixed 199.9 MW IT campus.** Every comparison holds campus IT power constant
  and varies how it is packaged. A density study at fixed *rack count* would say
  something different and is not what A3 was asked.
* **The peak factor 1.09 is held constant with density.** A1.2 derived it from
  published GB300 behaviour; there is no basis for assuming it holds at 700 kW.
  If collective-operation phase-locking gets worse with scale — and A4.1 says the
  oscillation band is wider than the project assumed — the peak factor grows and
  every breakpoint in §1 moves *down*.
* **`WHIP_AMPACITY = 255 A`** is NEC 310.16 75 °C for 250 kcmil Cu. A2.5 used
  233 A as the requirement; ambient derating and conduit fill are not applied
  here, so §1's whip breakpoint is an upper bound.
* **Fault withstand is not checked**, only ampacity — the same limit A2.5 records
  against itself.
* **Nothing here re-runs the dynamic model.** These are sizing relationships.
  A density change also moves inertia-less load fraction and cold-load pickup,
  and neither is in scope.

## References

* `a3_density_scaling.py` — the model; `A3_model_output.txt` — its output
* `A1_1_A1_2_rack_and_campus.md`, `A1_3_cooling_load_derivation.md`,
  `A1_4_network_and_bop.md` — every input
* `A2_2_unit_substation.md`, `A2_5_busway_ampacity.md` — the electrical plane
* `A3_2_survives_5x.md` — the architecture verdict
