# A2.2-c / A2.2-d — The GPU Transformer Bank at 108.6 %

**Track A · 2026-09-10 · amends A2.2 · resolves the A4.9 finding**

> Labelling: this is an *amendment* to A2.2's sizing work, not a new A2
> task, so its decisions carry A2.2 letters. See `A_DECISION_REGISTER.md`.

---

## The finding dissolves — it is a tier-allocation artifact

A4.9 reported `CB_T6_THERMAL (T6 = 108.6 % > 105.0 %)` in 18 S6 runs and framed
it as "the GPU bank runs 8.6 % over nameplate."

**It does not.** The 9-bus model splits the transformer bank by **tier** — T4
cooling, T5 network, T6 GPU, T7 BOP. A2.2's actual architecture splits it by
**geography**: one 3000 kVA unit substation per 2 pods, serving mixed load,
11 working + 1 standby per hall, 96 campus-wide. There is no "GPU transformer."

On the real architecture, at the S6 peak of 246.6 MW (PF 0.98 → 251.6 MVA)
against 88 working × 3000 kVA = 264 MVA:

| Case | Loading |
|---|---|
| **S6 peak, working units** | **95.3 %** |
| S6 peak, standby sharing | 87.4 % |
| **N-1, standby not in service** | **104.8 %** |
| N-1, standby in service | 95.3 % |

**Nothing exceeds nameplate in normal operation.** The 108.6 % is what you get
when you allocate a geographic bank to a tier and then load that tier at its own
peak — the tiers do not peak together, which is the whole reason the real
architecture mixes them behind one transformer.

---

## And even if it were real, it would not matter

C57.91 is paywalled; the numbers below are from secondary reproductions and are
marked as such. Two sources disagree on the top-oil limit (105 vs 110 °C), so
verify before the final package.

**Loading categories** (secondary — WPRC/ERLPhase 2010, reproducing the power
transformer table):

| Loading type | Hot-spot | Top-oil | Max loading |
|---|---|---|---|
| Normal life expectancy | 120 °C | 110 °C | 200 % |
| Planned beyond nameplate | 130 °C | 110 °C | 200 % |
| Long-time emergency | 140 °C | 110 °C | 200 % |
| Short-time emergency | 180 °C | 110 °C | 200 % |

IEC 60076-7:2018 Table 3 permits **1.5 pu normal cyclic / 2.0 pu short-time
emergency** for distribution-class units. **1.086 pu is inside the *continuous*
column of every table found.**

**Thermal time constants** (IEC 60076-7:2018 Table 4, small/distribution):
winding **τ_w ≈ 4 min**, oil **τ_o ≈ 180 min**. A 60-second event is 0.25 τ_w
and 0.006 τ_o.

**Computed excursion** for 1.086 pu held 60 s (C57.91 exponential forms,
Δθ_TO,R = 55 K, Δθ_H,R = 25 K, R = 5, n = m = 0.8):

```
ultimate top-oil rise   +6.5 °C     reached after 60 s: +0.04 °C
ultimate hot-spot rise  +3.5 °C     reached after 60 s: +0.64 °C
net hot-spot excursion at 60 s:     +0.68 °C
```

**+0.7 °C.** At 6–8 °C per halving of insulation life, applied for one minute,
this is unmeasurable. What *would* matter at 60 s is roughly **4–6 pu** — and
that is governed by the C57.109 through-fault damage curve, not the loading
guide. A 3000 kVA three-phase unit is Category II, whose 60-second point is
~6× FLA. The event is off by a factor of five.

---

## The real defect is the protection setting

`BREAKER_DEFS` gives T6 `thermal_trip = 105.0` with **no time characteristic**.
That is not how transformer thermal protection works.

IEEE C37.2 **device 49** is a thermal replica that *integrates*. Schneider's
Sepam 49RMS uses "a thermal model with 2 time constants for the winding; a
thermal model with 1 time constant for the oil," time-constant setting range
1–600 min, and short overloads "don't necessarily trigger trips if integrated
thermal capacity remains below thresholds." With τ_w = 4–5 min, **a 60-second
excursion at 1.086 pu cannot move a correctly-set device 49.**

> **An element that trips on this is configured as an overcurrent relay wearing
> a thermal label.** Same defect family as A2.6-5 found on the undervoltage
> side, where five elements picked up instantaneously at 0.90 pu.

---

## Decision A2.2-c · The bank is not overloaded

| | |
|---|---|
| **Decision** | **No overload exists. No equipment change.** The 108.6 % is a tier-allocation artifact of the 9-bus abstraction; the real per-hall bank peaks at **95.3 %**. Accept ANSI C57.91 short-time loading as the stated basis for any transient above nameplate. |
| **Alternatives** | Add a unit per hall (rejected — there is nothing to fix; it would also only bring N-1 from 104.8 % to 95.3 %, which the standby already does). Re-rate the bank (rejected, same reason). |
| **Key assumptions** | S6 peak 246.6 MW at PF 0.98; A2.2's 3000 kVA / 11+1 per hall; C57.91 values from secondary sources. |
| **Reason selected** | The arithmetic on the real architecture never exceeds nameplate, and the transient that triggered the finding is +0.7 °C of hot-spot. |
| **Risks** | (1) C57.91 numbers are secondary. (2) The 9-bus tier split will keep producing artifacts like this wherever tier peaks are read as equipment loading — worth a standing note. |
| **Revisit if** | The architecture moves away from mixed-load per-hall transformers, or S6's peak rises above ~260 MW. |

### A2.2-d · The standby question, raised and answered

A2.2 specified 11 working + 1 standby without saying whether the standby is
**hot** (all 12 sharing) or **cold** (11 loaded, 1 idle). It matters:

- **Hot:** 87.4 % at S6 peak, and units sit nearer the ~50 % efficiency point
  DOE 10 CFR 431.196 defines the standard at. Loss of one unit is a step to
  95.3 %, held for seconds.
- **Cold:** 95.3 % normally, no-load loss on the idle unit avoided. Loss of one
  unit is a step to **104.8 % held for the energisation/transfer time** —
  minutes to hours, which is where the C57.91 tables actually begin to bind.

**Decision: hot standby**, all 12 sharing. 104.8 % for hours is inside
long-time emergency so neither choice is unsafe, but hot standby removes the
sustained case entirely and puts the units nearer their efficiency peak.

**No standard was found prescribing hot vs cold for distribution banks** —
IEEE 3006 series and IEEE 493 are silent. This is engineering judgement, and it
is recorded as such.

---

## Corrections owed

- **A4.9 §3** — "the GPU bank runs 8.6 % over nameplate at S6's training peak,
  A2.2 owes a decision" is **withdrawn**. A2.2 owed nothing; the 9-bus tier
  split produced the number.
- **`BREAKER_DEFS`** thermal elements need a device-49 time characteristic, and
  until they have one the 18 S6 failures should not be reported as failures.
