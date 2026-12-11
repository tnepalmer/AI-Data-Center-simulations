# A4-c — The Hardcoded 60 MW SCRAM Shed

**Track A · 2026-09-10 · worst-case analysis, implementation, and one withdrawn claim**

Rev B. Rev A's §5 was wrong and is withdrawn — see §5 below. Implementation of
(b) sizing and (c) application landed; 15/15 regression.

---

## 1 · What the shed was

Two places in `andes_v12.py` applied an identical hardcoded block:

```python
ss.add("Alter", dict(idx="GPU_Shed", model="Shunt", dev="Sh_GPU",
                     src="g", method="=", amount=round(-60.0/BASE_MVA, 5), t=...))
```

60 MW as a literal in two places, with no relationship to load, to generation,
or to the deficit it was supposed to close. In physical terms:

| | |
|---|---|
| 60 MW at 142 kW/rack | **422 racks** |
| = | **30,422 GPUs** of 101,376 |
| = | **30.0 % of the fleet**, one step, 10+ min checkpoint restart |

## 2 · Worst case #1 — the shed is far too small (the binding one)

Post-SCRAM the turbine is capped at `DECAY_HEAT_FRACTION = 0.30` of pre-event
output.

| Case | Load | shed/load | Deficit | **shed / deficit** |
|---|---|---|---|---|
| S7 at 300 MW (phase-2) | 300.0 | 20.0 % | 210.0 | **28.6 %** |
| **S7 design intent** | **250.0** | **24.0 %** | **175.0** | **34.3 %** |
| S7, decay 20 % | 250.0 | 24.0 % | 200.0 | 30.0 % |
| S7 at 193.3 MW | 193.3 | 31.0 % | 135.3 | 44.3 % |
| **S7T — turbine trips too** | **250.0** | **24.0 %** | **250.0** | **24.0 %** |

**Worst case: S7T at 250 MW — the shed covers 24.0 % of the deficit.** The
island has lost its only synchronous source and the response is to remove 60 MW
and leave 190 MW on grid-following storage.

**No over-shed case exists.** It would require campus load below 85.7 MW at
30 % decay heat. Measured across all 81 S7 runs, post-shed peak frequency is
60.056 Hz at worst. A4-c is one-sided: the shed is only ever too small.

### The measured shed-vs-nadir curve

S7, 250 MW island, `design="improved"`, shed varied in isolation:

| shed MW | BWRX-300 | Natrium |
|---|---|---|
| 0 | 57.4008 | 57.0249 |
| 20 | 58.1851 | 57.7224 |
| 40 | 58.7453 | 58.3093 |
| **60** | **59.1085** | **58.7467** |
| 80 | 59.3035 | 59.0703 |
| 100 | 59.4413 | 59.2612 |

Concave — ~39 mHz/MW at the origin falling to ~9.5 mHz/MW by 80 MW. Reading
UFLS stage 1 (59.3 Hz) off it: clearing it preemptively needs **~80 MW on
BWRX-300, ~104 MW on Natrium**, and 110–135 MW with useful margin. So against a
"never let UFLS pick up" target the literal under-sheds by **33–125 %**, and
that is the mechanism behind A4.9's 81/81 UFLS S1 result.

## 3 · Worst case #2 — the shed was unconditional

`run_s7_turbine_trip(islanded=False)` applied the full 60 MW with the 138 kV tie
closed and healthy. Nothing tested whether an island existed, whether frequency
had fallen, or whether the deficit was real. 30 % of the fleet dropped against a
grid that was going to serve it — a revenue event with zero reliability benefit.

**Fixed.** All policies return 0.0 MW when `islanded=False`, asserted by guard.

## 4 · Worst case #3 (Rev A) — **WITHDRAWN**

> Rev A claimed: *"The loads are `PQ` — constant power. The shed is a `Shunt` —
> constant impedance. The relief delivered is 60·V² while the load being
> relieved is voltage-independent."*

**The premise was false.** Measured:

```
ss.PQ.config  ->  p2p=0.0   p2i=0.0   p2z=1.0   q2q=0.0   q2i=0.0   q2z=1.0
```

ANDES converts every `PQ` to **constant impedance** for the TDS by default, and
this project never chose otherwise. The shunt shed and the load model already
agreed. Rev A's §5, its ≤5.3 % error table, and the 72 % pre-A2.8 figure are all
withdrawn — they measured a mismatch that does not exist.

The error was mine: I inferred the load model from the `PQ` device type instead
of reading the config that governs it.

### What testing the premise actually found, which is worse

Under `p2z = 1` the load has become a fixed admittance by the time the TDS runs,
so `Ppf` and `p0` are no longer in the dynamic equations:

| load model | shunt shed | PQ (`Ppf`/`p0`) shed |
|---|---|---|
| **`p2z=1` (shipped)** | works, **+0.6185 Hz** | **SILENT NO-OP, −0.0007 Hz** |
| `p2p=1` (constant power) | works, +0.5680 Hz | works, +0.5561 Hz |

ANDES logs `<Alter GPU_Shed>: set PQ.PQ_GPU.Ppf.v=0.3028 at t=10.2` in **both**
rows. **Implementing (c) as originally specified would have shipped a shed that
announces itself in the log and does nothing.** That is the **seventh** silent
no-op in this project — after `Ipmin`, `paux0`, and the four A4.6 storage
handles — and the only reason it was caught is that the mechanism was tested
before it was trusted.

## 5 · The real finding underneath — the load model itself

**The entire AI data centre is modelled as constant impedance, by ANDES default,
never as a decision.** That is wrong for this facility: GPU racks, network gear
and VFD-driven pumps all sit behind rectifiers and are very nearly **constant
power**.

Measured cost, S7 base design, nadir:

| Load model | Nadir | ROCOF |
|---|---|---|
| `p2z=1` constant impedance (shipped) | 58.7279 | −0.529 |
| `p2p=1` constant power | 58.8255 | −0.465 |

**~100 mHz, and the sign is not uniform** — during these events bus 8 sits
slightly *above* 1.0 pu, so constant-impedance load runs *heavier* than nominal,
not lighter. The naive "const-Z is optimistic" intuition does not hold here;
the direction depends on the sign of the voltage excursion.

This is **not** A4-c. It affects all 567 runs, every voltage result, and
possibly convergence. **Raised as a new open decision, A2.10 — facility load
model (ZIP composition).** Not settled here.

## 6 · What was implemented

### (c) — ZIP-aware shed application ✅

`_apply_load_shed()` applies every shed through **both** paths, weighted by the
configured mix: the `p2z` share to the shunt, the remainder to the PQ. Applied
to the SCRAM shed, the S7T shed, and **all UFLS stages** (`_schedule_relay_events`,
which carries a running total so a stage-2 pickup cannot silently restore
stage 1).

Under the shipped `p2z=1` this is **bit-identical** to the old shunt-only code —
asserted, not assumed: `legacy equivalence: 58.716924 vs 58.716924, |d| = 0.00e+00`.
So (c) lands without moving a single stored result, and stops being a no-op the
moment A2.10 changes the load model.

### (b) — sizing: implemented as a declared policy, **not** as deficit-matching ⚠️

Deficit-matching needs a credit factor for storage — how much of the fleet's
nameplate is actually delivered at the nadir. **There is no defensible constant.**
Measured peak storage output against a 225 MW nameplate on S7:

| SMR | Delivered | Fraction |
|---|---|---|
| NuScale | 25.7 – 25.8 MW | **11 %** |
| Natrium | 75.0 MW | 33 % |
| BWRX-300 | 112.0 – 197.6 MW | **50 – 88 %** |

An **8× spread across the designs the sweep exists to compare.** At the credit
of 0.80 I first tried, the formula returns a shed of **0.0 MW** for an island
that measurably falls to 57.40 Hz without one. I have not tuned the constant
until the guard went green — that is how the artifacts this project has spent
five sprints removing got in.

So `SHED_POLICY` is explicit, with three implemented options:

| Policy | Rule | At design intent |
|---|---|---|
| **`"proportional"` (default)** | `0.24 × L`, clamped to GPU tier | **60.0 MW** |
| `"deficit"` | `1.05 × (L − P_decay − 0.80 × P_storage)` | 0.0 MW ← unusable as calibrated |
| `"fixed"` | the historical literal | 60.0 MW |

The default **reproduces the historical 60 MW exactly at 250 MW**, so adopting
it does not move any stored result. What it fixes is the three things that were
actually wrong with a literal: it now **scales with load**, it is **zero when
grid-tied**, and it is **clamped to the GPU tier** as a hard physical bound.

### Why the magnitude was deliberately not raised

The preemptive shed and UFLS are **substitutes, and UFLS is the cheaper one.**
Stage 1 sheds 10 % of facility load — 25 MW — and all 81 S7 runs survive it.
Shedding ~110 MW preemptively to avoid a 25 MW UFLS block spends **85 MW of
additional compute — roughly 600 racks, 43,000 GPUs** — to avoid 25 MW, and both
paths carry the same 10+ minute checkpoint-restart penalty. On the economics as
they stand that trade is backwards.

**That is a design decision, not a modelling detail, and it is left open as
A4-c-2.** The defect in `60.0` was never primarily its magnitude — it was that
it was a literal.

## 7 · Falsification

`shed_effective`, six assertions, all passing and all non-vacuous:

```
scales with load: 60.0 MW at 250 -> 30.0 MW at 125
policy='proportional' gives 60.0 MW at design intent (need 60.0 +- 1.0)
deficit policy responds to storage: 158.5 -> 124.9 MW on 30->70 MW nameplate
grid-tied shed = 0.0 MW (need 0.0)
p2z=1 const-Z: nadir 57.4008 -> 59.1085 (+1.7077 Hz)
p2p=1 const-P: nadir 57.6135 -> 59.2135 (+1.6000 Hz)
legacy equivalence: 59.108467 vs 59.108467 (|d|=0.00e+00, need < 1e-6)
```

The two nadir rows are the no-op trap: **a shed must move the frequency under
every load model the ZIP config can be set to**, not merely appear in the event
log. The deficit-policy row was rewritten after the first version compared
`0.0 <= 0.0` — vacuously true, and it would have passed on a policy that ignored
storage entirely. Storage is now set low enough that both sides are non-zero,
and the guard checks that.

**Two incidental findings from writing the guard:**

* **`design` is not a clean shed switch.** `andes_v12.py` line 206 also swaps
  the governor time constant (`T3_impr` vs `T3_orig`) on the same flag. A
  `base`-vs-`improved` comparison measures a governor change *and* a shed
  together. Every "improved design" result in this project carries both, and
  they have never been separated. Worth a note in A4's narrative.
* **The regression had order-dependent state.** The nadirs reported here moved
  0.31 Hz between an isolated run and a full one, despite every check restoring
  its globals in a `finally`. `shed_effective` now pins what it depends on, and
  is byte-identical in both. The underlying leak is unlocated.

## 8 · Project impact

* **No stored result moves.** (c) is bit-identical; (b)'s default reproduces
  60 MW at design intent. **The fifth sweep is not made staler by this work.**
* **No load input moves. The W5 freeze is unaffected.**
* Two new open decisions: **A2.10** (facility load model / ZIP composition) and
  **A4-c-2** (shed magnitude vs UFLS trade).
* The S7T collapse verdict is unlikely to change — 24 % → even a large shed
  leaves an island with no synchronous source.

## References

* `andes_v12.py` — `_shed_deficit_mw`, `_apply_load_shed`, `_schedule_relay_events`
* `run_v12_regression.py` — `check_shed_effective`
* `A4_9_sweep_final.md` §5 — the 81/81 UFLS S1 headline
* `A1_2_rack_density.md` — 142 kW/rack, 1,408 racks, 72 GPU/rack
* NERC PRC-006 — UFLS scheme design
* ANDES `PQ` model documentation — `p2p`/`p2i`/`p2z` TDS conversion
