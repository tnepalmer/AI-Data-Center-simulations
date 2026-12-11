# C1 — Grid-Forming Prototype: A Qualified Yes, and a Blocker

> **⚠ PARTLY SUPERSEDED, 2026-09-11, by `C2_0_frequency_and_c1_reconciliation.md`.**
> §1 (the measurement blocker) and §2 (the null test) **stand**. §3's "not sufficient" result, the 58.75 Hz
> and 48.06 Hz settles, and the "boundary below zero GPU MW" are **withdrawn**. They came from REGF1
> power-limit integrator windup and the ±11.94 Hz `dw` limiter. The "like-for-like 2 % droop" is also
> withdrawn: REGF1's `wdrp` acts on the 500 MVA system base, so 0.02 was 0.6 % on the device. §4's
> configuration table must be re-tested. Do not quote §3–§4 numbers.

**Track C · 2026-09-11 · first Track C work of the semester · prototype, not integrated**

A5.2 established that BWRX-300 loses its only synchronous source on any scram,
and that with a grid-following storage fleet the island has nothing to set
voltage and frequency. 27 of 567 A6.0 runs diverge. C1 asks whether
grid-forming capability is the precondition for that island to exist at all.

**Answer: yes on the mechanism, no on the sizing — and the first run said
otherwise because it was reading a tripped machine's rotor speed.**

---

## 1 · The blocker, which is the most important output

`andes_v12.run_tds` reports frequency as:

```python
f_hz = _get_state_data(ss, ss.GENROU.omega).flatten() * FN
```

**The synchronous machine's rotor speed.** For every case A6.0 runs today that
is fine, because the machine is either in service or the run has already
diverged and the trace is discarded.

**It stops being fine the moment Track C succeeds.** The entire point of
grid-forming storage is to keep an island alive *after* the machine trips — and
in that island `GENROU.omega` is a disconnected flywheel coasting on its own
equations. It reports a healthy number forever.

Measured, same case, two very different islands:

| Retained GPU load | `GENROU.omega` — what `run_tds` returns | `BusFreq` at bus 8 — the actual island |
|---:|---:|---:|
| 0 MW | **59.9979 Hz** | nadir **56.94**, settle **58.75 Hz** |
| 190 MW | **59.9979 Hz** | nadir **48.06**, settle **48.06 Hz** |

**Identical to six decimals across a 190 MW swing**, while the island itself
moves 10 Hz. The devices respond correctly — `PQ_GPU` goes 0 → 190 MW, the
grid-forming unit swings −36.4 → +117.2 MW — so the model is right and only the
*measurement* is wrong. That is the worst kind, because every guard in the
suite is a results-based guard and every result looks perfect.

**This is the fifth instance of the project's recurring defect family** (A1.8's
frozen load copies, A4.0c's inert scenarios, A4.7's inert storage, A2.8-c's
bit-identical MV level, A6.0-c's anchor reference) — and the first that would
have made a *new track* wrong from its first run rather than corrupting an old
one. It was caught by the same signature as three of the others: **a number
that did not move when it had to.**

**Action, and it blocks C2:** frequency must come from a `BusFreq` device on a
load bus, not from `GENROU.omega`, in any case where the machine can trip. A
guard belongs with it — assert the reported frequency responds to a load step
with the machine out.

## 2 · The null test holds

The comparison is like-for-like: same plant-bus and tie-line topology, same
2 % droop as the REPCA1 fleet it replaces (`wdrp = 0.02` against `Ddn = 50`),
only REGF1 substituted for REGCA1 + REECA1 + REPCA1.

| Configuration | 0 MW retained | 100 MW | 190 MW |
|---|---|---|---|
| **Grid-following (null test)** | **COLLAPSE** | **COLLAPSE** | **COLLAPSE** |
| Grid-forming, slow 150 MW | holds | holds | holds |

**The null test collapses in every arm and the grid-forming island does not.**
A5.2's mechanism is confirmed: the divergence is about the *reference*, not
about the deficit. Grid-forming is **necessary**.

## 3 · But it is not sufficient, and that is the engineering result

With the measurement corrected, the island that "survives" is not one anyone
would run:

| Retained GPU | Nadir | Settle | Verdict |
|---:|---:|---:|---|
| 0 MW (38.6 MW house load only) | 56.94 | **58.75 Hz** | below UFLS stage 2 pickup |
| 100 MW | 56.94 | **58.42 Hz** | worse |
| 190 MW | 48.06 | **48.06 Hz** | not an island in any useful sense |

Even carrying **zero GPU load** — cooling, network and BOP only, the data
centre off — the island parks at **58.75 Hz**. That is outside IEEE 1547's
continuous band and below the 59.3 Hz UFLS stage-1 pickup the whole protection
scheme is built around.

> **Grid-forming buys the island an existence, not a service.** It converts a
> numerical divergence into a running island at an unusable frequency. The
> deliverable Track C owes is the retained-load boundary, and at the current
> fleet sizing that boundary is **below zero GPU MW**.

This does not weaken A5.2's conclusion — it sharpens it. "A single-unit reactor
architecture requires grid-forming storage, or it has no island" stands. What
C1 adds is that *having* an island and *holding load in* it are two different
requirements, and only the first is answered.

## 4 · Configuration beat capacity again

| Grid-forming fleet | Rating | Result |
|---|---:|---|
| none | — | collapse |
| **slow only** | **150 MW** | **holds** |
| fast only | 75 MW | collapse |
| both | 225 MW | **collapse** |

**The largest grid-forming fleet is the one that fails.** Two parallel
grid-forming units diverged in every retained-load case, and 75 MW at the GPU
bus could not form the island alone where 150 MW at the ESS bus could.

**Recorded as an observation, not a claim.** Parallel grid-forming inverters
needing explicit power-sharing is a known topic, and a single diverged run is
not evidence of it — this could equally be initialisation. **It is exactly what
C2 was scoped to sweep**, and C2 now has a sharper question than "how much of
the fleet must be grid-forming?": *which* devices, at which buses, and does
adding a second former help or hurt?

It also rhymes with A4.5 and A6.0-a: on this system, **capability and
configuration decide outcomes and nameplate megawatts do not.**

## 5 · Scope limits, stated

* **No state of charge.** v12 has none. Everything above is *how much load the
  island can pick up*, not *for how long*. Duration is C3 and SOC is its
  prerequisite — unchanged.
* **The grid-forming tuning is undefended.** `wdrp = 0.02` was chosen to match
  the fleet droop so the comparison is not flattered; `Qdrp`, `xf` and the
  current-loop gains are ANDES defaults, and the power reference is `p0 = 0`.
  Same class of undefended inherited parameter as REPCA1's `Kpg`/`Kig`, which
  the MATLAB anchor already flagged. These need a decision entry before any
  number here is quoted as a result.
* **Prototype, deliberately not integrated.** `andes_v12.py` is under the
  19-check regression gate with W5 ten days out. C1 lives in `c1_regf1.py` and
  touches nothing. Integration is earned by C2, and §1 must land first.
* **A 0.768 pu voltage minimum** appears in every surviving run and has not been
  investigated. It sits close to the 0.70 pu UV element and inside ERCOT's
  mandatory ride-through zone.

## 6 · What C1 hands C2

1. **Fix the frequency measurement.** Blocking. Nothing in Track C means
   anything until the island's frequency is what gets reported.
2. **Sweep configuration, not just fraction** — which buses, how many formers,
   and why two is worse than one here.
3. **Add SOC**, then C3's duration question becomes askable.
4. **Open a decision on the grid-forming parameter set** before quoting any C2
   number.
5. **The retained-load boundary is the deliverable** — the curve of GPU MW held
   against frequency, and it is what Track D's $/minute-of-ride-through curve
   needs as its input.

## References

* `c1_regf1.py` — this prototype, including the null test
* `A5_2_scram_physics.md` — the failure mode this addresses
* `A6_0_sweep_sixth.md` — the 27 collapses
* `A6_0c_anchor_reference.md` — the previous instance of the same defect family
* ANDES 1.10.1 `REGF1` — droop-based grid-forming inverter
