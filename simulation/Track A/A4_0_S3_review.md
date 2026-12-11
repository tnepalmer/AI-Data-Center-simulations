# A4.0 — Does S3 Still Test Anything?

**Track A · Deliverable A4, pre-check before A4.2**
**Date:** 2026-09-03 · **Status:** analysis complete, **decision required**
**Model:** `Track A/s3_check.py`

Run before A4.2 because if S3 no longer creates a meaningful disturbance,
"re-parameterize S3" is the wrong task — the right one is "replace it."

**Answer: no, and for two independent reasons.** Its numbers are stale *and*
its failure mode does not exist in this facility.

---

## 1. S3's cooling is a third hardcoded copy of the load model

```python
cool[i] = 55 + osc + np.random.normal(0, 3)   # smr_bess_sim_v10, ~line 1620
```

55 MW at GPU = 140 MW implies a ratio of **0.393** — that is
`COOLING_RATIO_BASE = 0.38` plus noise. **Derived from the old constant once,
then frozen as a literal array.**

So the load model has lived in **three** places:

| Copy | Status |
|---|---|
| Constants in `smr_bess_sim_v10.py` | patched A1.7 |
| `LOAD_S2`/`LOAD_S7` dicts in `andes_v10.py` | patched A1.8 |
| **S3's literal cooling array** | **still stale** |

**A1.8's `load_model_sync` check does not cover the scenario builders.** It
compares the constants to the `andes_v10` dicts and nothing else. This is the
same defect for the third time, and the guard has a gap.

Correct value at GPU = 140 MW is **14.0 MW**, not 55.

---

## 2. The disturbance shrinks 3.9× and S3 becomes the weakest scenario

| | As written | Corrected |
|---|---:|---:|
| Cooling baseline | 55.0 MW | 14.0 MW |
| Oscillation amplitude | ±35.0 MW | ±8.9 MW |
| Cooling swings between | 20–90 MW | 15.0–22.9 MW |
| Facility total | 227.5 MW | 171.2 MW |
| **Swing as % of facility** | **15.4%** | **5.2%** |

Against the rest of the set:

| Scenario | Disturbance |
|---|---:|
| S1 training surge | 120 MW step |
| S2 islanding | ±30 MW |
| **S3 corrected** | **±8.9 MW** |

---

## 3. The failure mode is obsolete

S3's docstring: *"CRAC/CRAH compressor cycling causes cooling bus
oscillations."*

**That is an air-cooled failure mode.** This facility is direct-to-chip liquid
with adiabatic dry coolers and a trim chiller — there are no CRAC/CRAH units to
cycle. The real cooling failure modes are:

| Mode | Scope |
|---|---:|
| CDU pump trip | one pod, 1.1 MW |
| Hall cooling loss | one hall, 25.0 MW |
| Primary loop / FWS loss | campus, 199.9 MW |

**None of them oscillate.** They are step losses of *flow*. And critically —
**the electrical consequence is small while the thermal one is immediate.**
Losing a hall's cooling removes only 2.5 MW of pump and fan load. The problem
is not the electrical disturbance; it is that 25 MW of GPUs are now cooking.

---

## 4. Quantifying "seconds of thermal margin"

A1.3 and A1.5 both asserted that liquid-cooled racks carry only seconds of
margin. That is now a number.

```
Cold-plate heat capacity, per GPU
  0.50 kg Cu  × 400 J/kg·K   = 200 J/K
  0.10 kg coolant × 3850     = 385 J/K
                        C    = 585 J/K

Temperature rise at 1400 W with no flow:  dT/dt = 1400 / 585 = 2.39 K/s
  45 °C → 90 °C  throttle     19 s
  45 °C → 105 °C shutdown     25 s
```

**≈19 seconds from loss of flow to thermal throttle.** Cold-plate mass is an
assumption, but a bounded one — doubling it still gives under 40 s.

---

## 5. Recommendation: repurpose S3, don't rescale it

A liquid-plant cooling failure is a **forced load rejection on a thermal
deadline**:

```
t = 0     hall loses cooling flow     electrical change: −2.5 MW (trivial)
t ≈ 19 s  25 MW of GPU must trip      or the hardware is damaged
          → a 25 MW LOAD REJECTION, driving frequency UP
```

**That is the same direction as the checkpoint load-rejection case** — the one
parked outside the sweep on 2026-09-03 to avoid +81 runs.

**S3 can carry that dynamic inside the sweep at zero extra run cost**, because
S3 already runs in all 81 combos. The scenario set currently has no
over-frequency load-rejection case at all; repurposing S3 gets one for free and
retires a scenario that no longer models anything real.

Proposed S3:

- **S3a (in-sweep):** one hall loses cooling flow at t = 10 min; 25 MW of GPU
  trips on thermal protection ≈19 s later. Note the shed magnitude lands
  almost exactly on the UFLS S1 block (23.7 MW) — the island sees a
  shed-sized load rejection it did not command.
- **S3b (bounding, targeted study):** primary-loop loss → the full 199.9 MW IT
  tier on the same 19 s clock.

### The alternative, for the record

Keep S3 as an oscillation and just rescale the baseline 55 → 14 MW. Cheaper —
about 20 minutes — and it preserves cross-version comparability with the v10/v11
results. But it leaves a scenario that models compressor cycling in a plant with
no compressors, and it is the scenario a reviewer is most likely to ask about
once they know the design is liquid-cooled.

---

## 6. What this adds to A4's scope

1. **Fix the third copy** — S3's cooling must come from the constants, not a
   literal. ~30 min.
2. **Extend `load_model_sync`** to cover the scenario builders, not just the
   `andes_v10` dicts. The guard has a hole and this is the third instance of the
   same defect. ~30 min.
3. **Decide S3's identity** — repurpose or rescale. Blocks A4.2.

Items 1 and 2 are freeze-critical regardless of the S3 decision.

---

## Sources

- A1.3 `A1_3_cooling_load_derivation.md` — cooling ratio 0.10, W45 supply at 45 °C, liquid architecture.
- A1.5 `A1_5_tiers_and_critical_load.md` — "cold plates have seconds of thermal margin", now quantified at ≈19 s.
- A1.8 `A1_8_regression_delta.md` — the first two copies of the load model and the `load_model_sync` guard.
- `smr_bess_sim_v10.scenario_3_cooling_failure()`, lines ~1606–1643.
