# A2.6-c — Transformer Thermal Protection: Device 49 Replica

**Track A · 2026-09-10 · decision A2.6-c · implemented, 14/14 regression**

Amends A2.6. Closes the thermal half of the defect family A2.6 opened on the
undervoltage side, and clears the 18 S6 FAILs A4.9 reported as a protection
artifact.

---

## 1 · Objective

Replace the instantaneous transformer overload element with a protection model
that a relay engineer would recognise, and set its trip level against a
measurement rather than a guess.

## 2 · What was wrong

Every breaker in `BREAKER_DEFS` carried a `thermal_trip` percentage compared
**instantaneously** against transformer loading, evaluated once per `DT_S = 60 s`
dispatch step:

```python
"CB_T6": {..., "thermal_trip": 105.0, ...}
if trafo_loading > thermal_thresh:  trip
```

Three things are wrong with that, in increasing order of seriousness.

**(a) It is not device 49.** IEEE C37.2 device 49 is a *thermal replica* — it
integrates I²t against the transformer's thermal time constants. A comparator
against a fixed percentage is device 51 without a time dial, applied to a
quantity (loading) that device 51 does not act on.

**(b) At 60-second resolution an instantaneous element is not physical.** One
minute at 108.6 % is, by the IEEE C57.91 calculation in A2.2-c, a **+0.68 °C**
hot-spot excursion. What *would* justify tripping inside one 60-second sample is
4–6 pu, which per IEEE C57.109 Category II is a **through-fault**, not a load
transient — and faults live in the ANDES layer's 50/51 domain, not here.

**(c) The thresholds had no basis.** 105 / 110 / 115 / 120 % across the seven
units, varying by which load tier each happened to feed. C57.91 loading
capability is a property of the insulation system and the cooling class. It does
not care whether the secondary feeds GPUs or lighting.

The cost was measurable: **18 of 567 runs in A4.9** moved DEGRADED → FAIL on
`CB_T6_THERMAL (T6 = 108.6 % > 105.0 %)`, and those 18 trips landed 9-and-9 on
two of three fast-layer options and zero on the third, corrupting the A4.5
fast-layer axis from a true 0.26 spread to a reported 1.88.

## 3 · What replaces it

Two first-order thermal images per transformer:

```
E(k+1) = E(k) + (K² − E(k)) · Δt/τ
```

* `K` — loading in pu of nameplate
* `E` — the squared-current thermal image, pu of rated rise.
  `E = 1.0` is sustained nameplate; `E → K²` under constant loading `K`.
* Trip if **either** image exceeds `E_TRIP`. Alarm at `E = 1.0`.

The winding image catches short heavy excursions; the oil image catches long
moderate ones. Across all 567 stored runs the **winding image binds every time** —
the oil image never exceeds 0.77 — which is the expected result for disturbances
measured in minutes against a 150-minute oil constant.

| Parameter | Value | Basis |
|---|---|---|
| `THERM_TAU_W_S` | 300 s (5 min) | IEC 60076-7:2018 Table 4, τ_winding ≈ 4 min, ONAN/ONAF distribution. **Declared assumption**, rounded from 4 min |
| `THERM_TAU_O_S` | 9000 s (150 min) | IEC 60076-7:2018 Table 4, τ_oil ≈ 180 min. **Declared assumption**, rounded down |
| `THERM_K_TRIP_PU` | **1.30 pu** | Decision A2.6-c, §5 |
| `THERM_E_TRIP` | 1.69 | = 1.30² |
| `THERM_E_ALARM` | 1.00 | Sustained nameplate |

**Seeding.** The replica is seeded at `K²` on its first sample — the plant is
assumed to arrive at t = 0 in thermal steady state at whatever it is carrying.
Seeding at zero would hand every run a free thermal head start of up to
τ_oil = 150 minutes, which is the unsafe direction.

**The old key name is not reused.** `thermal_trip` (percent) is gone; anything
still reading it now raises `KeyError` rather than silently interpreting `110.0`
as a per-unit trip level. A regression assertion checks it has not come back.

## 4 · The measurement

The replica was run over the `t_loading` series of **all 567 stored A4.9 runs**.

| Transformer | Winding peak E | Oil peak E | Equivalent sustained | Worst run |
|---|---|---|---|---|
| **T6 GPU** | **1.053** | 0.767 | **102.6 %** | 46 · S7 |
| T2 substation | 0.916 | 0.616 | 95.7 % | 30 · S7 |
| T1 SMR step-up | 0.903 | 0.657 | 95.0 % | 30 · S7 |
| T4 cooling | 0.805 | 0.357 | 89.7 % | 28 · S7 |
| T3 ESS | 0.799 | 0.381 | 89.4 % | 39 · S7 |
| T7 BOP | 0.451 | 0.441 | 67.1 % | 30 · S7 |
| T5 network | 0.196 | 0.193 | 44.2 % | 30 · S7 |

**Campus worst case: E = 1.053 on the T6 winding image — 102.6 % equivalent
sustained loading.**

Two findings fall out of this that were not visible before:

**The worst thermal case is S7, not S6.** Every row above is an S7 run. The S6
spike that produced all 18 FAILs reaches **E = 0.9457** — it does not trip, and
it does not even *alarm*. The replica correctly rates a 60-second excursion as
less significant than S7's sustained post-SCRAM loading, which is the entire
point of having a time characteristic.

**S7 also reaches a higher instantaneous peak than S6** (111.3 % vs 108.6 %),
and the old instantaneous element never caught it — because in S7 the
pre-existing `CB_T6` trip logic was reached only after other events had already
shed load. The instantaneous element was not merely over-sensitive; it was
over-sensitive *and* aimed at the wrong scenario.

## 5 · Decision A2.6-c — trip level

**Selected: 1.30 pu (E_trip = 1.69).**

| Candidate | E_trip | Margin over measured worst (1.053) | Standing |
|---|---|---|---|
| 1.1 pu | 1.21 | 1.15× | Rejected — too thin to survive a load-input revision |
| **1.3 pu** | **1.69** | **1.61×** | **Selected** |
| 1.5 pu | 2.25 | 2.14× | Rejected — see below |
| 1.8 pu | 3.24 | 3.08× | Rejected — C57.91 short-time emergency, not a protective setting |

**Why not 1.5 pu**, which was the initial recommendation before the measurement:
1.5 pu is IEC 60076-7 Table 3's *normal cyclic loading* limit for distribution
units. Setting a protective element **at** a normal-loading limit means the
element never acts inside the loading envelope the transformer is rated to
accept — protection that is guaranteed not to operate is decoration. 1.3 pu sits
*inside* that envelope, so it is a genuinely conservative protective setting
rather than a restatement of the nameplate.

**Why not 1.1 pu**: A1.4-b (LPO vs DSP optics, ±4.87 MW) and A1.5-b are still
open load inputs. A 15 % margin does not survive either of them moving.

**Where 1.3 pu sits against the standards** — comfortably inside every emergency
loading category, which is the correct place for a protective setting to sit:

| Reference | Category | Level |
|---|---|---|
| IEC 60076-7:2018 Table 3 | Normal cyclic | 1.5 pu |
| IEC 60076-7:2018 Table 3 | Long-time emergency | 1.8 pu |
| IEC 60076-7:2018 Table 3 | Short-time emergency | 2.0 pu |
| IEEE C57.91 | Planned beyond nameplate | 130 °C hot-spot |
| IEEE C57.91 | Long-time emergency | 140 °C hot-spot |
| **A2.6-c setting** | **Protective trip** | **1.30 pu** |

### Behaviour at the setting

| Case | Result |
|---|---|
| 1.086 pu for 60 s, from nameplate steady state | E = 1.036 — no trip, no alarm |
| The actual S6 trace (peak 108.6 %) | E = 0.946 — no trip, no alarm |
| **1.30 pu sustained indefinitely** | **E → 1.690 asymptotically. Never trips** |
| 1.50 pu sustained | Trips at **4.0 min** |
| Campus measured worst (S7, T6) | E = 1.053 — 1.61× margin |

The 1.30 pu row is the useful one to hold onto: the trip level *is* the
asymptote at the trip current, so the element permits 1.3 pu forever and acts on
anything above it, with a delay that shortens as the overload deepens. That is
what device 49 is supposed to do.

## 6 · Falsification

`thermal_replica` in `run_v12_regression.py`, **four assertions, falsified in
both directions**. This project has now had six guards defeated by testing only
one direction or anchoring on their own arithmetic, so:

1. `thermal_trip` is absent from `BREAKER_DEFS` — if the instantaneous element
   returns, every other assertion is measuring the wrong thing.
2. **Negative** — 1.086 pu × 60 s must not trip. `E = 1.0359`.
3. **Negative, tightest available** — 1.30 pu sustained 24 h must never trip.
   The trip level *is* the asymptote, so a sign error or an off-by-one in the
   recurrence shows up here and nowhere else. `E = 1.6900`, no trip.
4. **Positive** — 1.50 pu sustained must trip in 3–5 min. Trips at **4.0 min**.
5. **Positive, end-to-end** — T6 forced to 1.60 pu through the powerflow result;
   `CB_T6` must actually open and reach `cb_events`. Both True.

Every assertion drives the shipping `Microgrid._advance_thermal_replicas`, not a
re-implementation of the recurrence inside the guard. A guard that re-derives
the maths only proves it agrees with itself.

**The guard was itself falsified.** With `τ_w` collapsed to `Δt` (degenerate to
instantaneous) it FAILS; with `E_trip` raised to 100 (element effectively off)
it FAILS. Both were confirmed by running them.

## 7 · Verification against the case that caused this

S6 / BWRX-300, re-run under the new element:

```
peak T6 loading:  108.6 %
cb_tripped:       False
cb_events:        (none)
```

The 18 FAILs are cleared at the source, and the run does not even alarm.

## 8 · Project impact

* **A4.9's 18 S6 FAILs are protection artifacts and are now removed.** Expected
  verdict shift on re-run: 45 FAIL → 27, i.e. back to the pre-A2.8 count.
* **A4.5's fast-layer axis** should read ≈ 0.26 on the all-567 column, not 1.88.
  The excluding-S6 column becomes unnecessary.
* **PASS count should stay at 243** — the 18 were DEGRADED before the artifact,
  not PASS.
* **Requires the fifth 567-run sweep.** Combined with A2.9, which is separately
  stale-making.
* **No load input moves. The W5 freeze is unaffected.**

## 9 · Still open — the protection scope statement

The dispatch layer at `DT_S = 60 s` models **loading** protection: device 49
(now correct) and device 27 (A2.6-b). It cannot model **fault** protection —
devices 50/51 act in cycles, three orders of magnitude below this layer's
resolution. Fault protection belongs to the ANDES layer.

That boundary is now enforced in code by the removal of the instantaneous
element, but it is **not yet written down**, and it has been deferred four
times. It should be a short section in the A2 protection narrative before the
final package.

## References

* IEEE C37.2 — Standard Electrical Power System Device Function Numbers (device 49)
* IEEE C57.91 — Guide for Loading Mineral-Oil-Immersed Transformers
* IEEE C57.109 — Guide for Liquid-Immersed Transformer Through-Fault-Current Duration
* IEC 60076-7:2018 — Loading guide for oil-immersed power transformers, Tables 3 and 4
* `A2_2c_transformer_bank.md` — the +0.68 °C computation
* `A2_6_protection_recheck.md` — the undervoltage half of the same defect family
* `A4_9_sweep_final.md` §3 — the 18 FAILs
