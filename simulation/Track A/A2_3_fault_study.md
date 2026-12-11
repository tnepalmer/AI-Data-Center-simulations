# A2.3 — Fault Study, Breaker Duty, and the Undervoltage Trip

**Track A · Deliverable A2, task A2.3** · **Date:** 2026-09-09 · **Status:** complete
**Model:** `Track A/a23_fault_study.py` · **Raw:** `A2_3_output.txt`, `A2_3_regression.log`
**Applies A2.2's impedances.** Closes inherited item 3. Backups `*.bak_A2_3_20260909`.

---

## Objective

Apply A2.2's real impedances, produce available fault current at every bus,
size breakers, and answer the `UV_TRIP_V_PU = 0.70` question A4.1 opened.

A2.1 computed one fault number from a series source — enough to choose a voltage
class, not enough to select breakers. Breaker duty needs the driving-point
impedance at each bus, so this uses the standard **Zbus method**: build Ybus
from the branch list plus the shunt sources, invert, read the diagonal,
I_f(k) = 1 / Z_kk.

---

## 1 · The 110 kV placeholder

`build_9bus` gives every bus `Vn = 110.0 kV`. Per-unit impedances are
voltage-independent, so the per-unit maths is unaffected — but **converting
fault MVA to fault kA is not.** Real voltages assigned for this study:

| Bus | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|
| kV | 20 | 230 | 230 | **34.5** | 34.5 | 34.5 | 0.415 | 0.415 | 0.415 |

Buses 1–3 are assumptions; bus 4–6 follow decision A2.1-a; 7–9 follow A2.2 and
**move if A2.4 selects 480 V or 800 VDC**.

---

## 2 · What the impedance correction did — and did not — move

This is the headline, and it is not what I expected going in.

| | Old placeholders | New A2.2 | |
|---|---:|---:|---|
| **MV fault duty, bus 4 (grid-parallel)** | 38.4 kA | **38.4 kA** | **unchanged** |
| **MV fault duty, bus 4 (islanded)** | 30.5 kA | **30.5 kA** | **unchanged** |
| **CCT, fault at bus 4, islanded** | >24 cycles | **>24 cycles** | **unchanged** |
| S7 peak deviation | 812.1 mHz | 822.8 mHz | +1.3 % |
| S2 peak deviation | 301.5 mHz | 293.6 mHz | −2.6 % |
| **S7 minimum bus voltage** | 0.9933 | **0.9581** | **−3.5 pts** |
| **S2 minimum bus voltage** | 0.9884 | **0.9730** | **−1.6 pts** |
| **Bus 8 voltage during a bus-6 fault** | **0.0447** | **0.8631** | **reversed** |

**MV fault duty is set by the source, not the load side.** The ×21 impedance
error had *no effect* on fault current at the MV buses, because the machine,
the utility and the inverter fleet determine it and they sit upstream of
everything A2.2 corrected. The same logic explains the unchanged CCT — a fault
at bus 4 is upstream of the corrected impedances, so the machine sees the same
network either way.

**A2.1's decision therefore survives the correction untouched**, which is worth
saying plainly: the voltage-class choice did not rest on a wrong number.

What *did* move is **voltage**, and that is the point. The old model had almost
no voltage regulation because `x` was 21× too small.

---

## 3 · Available fault current and breaker duty

Grid-parallel, new impedances:

| Bus | kV | \|Z_kk\| pu | Fault MVA | Fault kA | AIC tier | Margin |
|---|---:|---:|---:|---:|---|---:|
| 1 SMR gen | 20 | 0.2051 | 2,437 | 70.4 | — | |
| 2 substation | 230 | 0.2121 | 2,358 | 5.9 | — | |
| 3 grid tie | 230 | 0.2149 | 2,326 | 5.8 | — | |
| **4 campus MV** | **34.5** | **0.2180** | **2,293** | **38.4** | **40 kA** | **4 %** |
| 5 ESS | 34.5 | 0.2210 | 2,263 | 37.9 | 40 kA | 5 % |
| 6 cooling | 34.5 | 1.5801 | 316 | 5.3 | 16 kA | 67 % |

Islanded, bus 4 falls to **30.5 kA** → the 31.5 kA tier at **3 % margin**.

### ⚠ The 40 kA margin is too thin, and A2.1's screen was optimistic

A2.1's series-source screen predicted **34.3 kA** at bus 4. The proper Zbus
study gives **38.4 kA — 12 % higher**, against a 40 kA standard tier. **4 % of
margin is not a design.** Standard practice wants meaningful headroom above
calculated duty, and the utility contribution behind it (500 MVA) is an
assumption A2.1 already flagged as swept.

Three ways out, and this is a **decision A2 must take**:

1. **Accept 40 kA and constrain the interconnection.** Requires a binding limit
   on utility short-circuit contribution at the PCC — a negotiation with the
   serving utility, not an engineering choice we make alone.
2. **Current-limiting reactor on the incoming tie.** Standard, adds impedance
   (worse regulation and inverter stiffness), adds cost and a component.
3. **Split the campus MV bus** so no single section sees full duty. A2.1
   already calls for two main bus sections at 34.5 kV; making them
   *normally-open* rather than tied would roughly halve the duty per section.

**Option 3 is the cheapest and is already half-built into the architecture.**
Recommend it, with a bus-tie interlock scheme, and carry option 1 as the
constraint to write into the interconnection agreement.

### Bus 6 collapses from 36.7 to 5.3 kA

Correct, and a good sanity check: the cooling plant's 8 × 3000 kVA behind
1.35 pu is properly high-impedance, where the placeholder made it look like a
transmission bus.

---

## 4 · LV breaker duty — the lumped model cannot answer this

The 9-bus model puts all 88 hall transformers on one LV bus, which implies **88
LV boards bolted in parallel.** They are not — each 3000 kVA unit feeds its own
board. The lumped bus-8 number (1,422 MVA → ~2,000 kA at 415 V) is physically
meaningless and **must not be used for breaker selection.**

This is a limit of the lumped model, not a defect in it. The correct
calculation is per-transformer:

| kVA | LV | I_f bolted | +contribution | AIC class |
|---:|---:|---:|---:|---|
| 2500 | 415 V | 53.5 kA | 58.9 kA | 65 kA |
| **3000** | **415 V** | **64.2 kA** | **70.6 kA** | **85 kA** |
| 3000 | 480 V | 55.5 kA | 61.1 kA | **65 kA** |
| 3750 | 415 V | 80.3 kA | 88.3 kA | 100 kA |
| 3750 | 480 V | 69.4 kA | 76.3 kA | 85 kA |

**A2.2's selection needs 85 kA AIC class LV breakers at 415 V. The same
transformer at 480 V needs only 65 kA.** That is a direct, quantified cost and
availability argument for 480 V, and **A2.4 should have it.** At the 6.0 %Z end
of the band the 415 V case rises to ~77 kA — still 85 kA class, so the
conclusion is robust to the impedance band.

---

## 5 · `UV_TRIP_V_PU = 0.70` — a reversal, and a compliance problem

### The reversal

| Fault at | Bus 8 voltage, OLD | Bus 8 voltage, NEW | GPU trips at 0.70? |
|---|---:|---:|---|
| Bus 4 campus MV | 0.0000 | 0.0000 | yes → yes |
| **Bus 6 cooling** | **0.0447** | **0.8631** | **yes → NO** |
| Bus 8 GPU | 0.0000 | 0.0000 | yes → yes |
| Bus 2 substation | 0.0048 | 0.0048 | yes → yes |

**With the placeholder impedances, a fault at the cooling plant collapsed the
GPU bus to 0.045 pu and tripped the entire IT load. With real impedances the
GPU bus sits at 0.863 pu and rides through.**

The old model made the campus look far more electrically coupled than it is —
every load bus saw every other bus's fault. Real transformer impedance
decouples them, which is one of the things transformers are *for*. **Any v12
result in which the GPU undervoltage element fired on a fault elsewhere in the
campus was an artefact of the placeholder impedances.**

### The compliance problem stands regardless

A4.1 found that ERCOT's Large Electronic Load rule (NOGRR 282 / NPRR 1308)
requires ride-through of **0.50–0.80 pu for 0.5 s**. An **instantaneous** trip
at 0.70 pu sits inside that window. The impedance correction removes the
*spurious* trips but does not fix the *element*: a genuine fault at bus 4 or
bus 8 still collapses the GPU bus, and the element still trips with no
intentional delay.

**Recommendation:** add a definite-time delay of **≥0.5 s** to the 0.70 pu
element so it clears the ERCOT envelope, and rely on faster upstream protection
to clear real faults before it. That is the conventional coordination answer.
It is a **protection-settings change, not a model change**, and it belongs with
the wider protection-coordination work rather than being dropped in here.

---

## 6 · The `sfr_anchor` failure — the model was right, the test was wrong

Applying the impedances **failed `sfr_anchor`** at 12.6 % against a 10 %
tolerance. Investigated rather than accepted, because a validation anchor
failing is either a broken model or a broken test.

**It was the test, and there were two separate defects.**

**(a) The step is a constant-impedance shunt.** `Sh_Step` gives `P = V²·g`, but
the prediction assumed a flat 50 MW. With realistic impedance the bus sags
further and the shunt delivers less. Fixed by measuring the power actually
injected: 12.6 % → 10.3 %, and the *settle* error fell 1.8 % → 0.4 %.

**(b) The step was applied behind the transformers.** `build_9bus` puts every
`extra_shunt` on bus 8, so the anchor was stepping load behind 0.133 pu — while
comparing against ΔP/2H, a formula that assumes the step is *at the machine*.
Measured, by moving the step:

| Step applied at | Error |
|---|---:|
| Bus 8 GPU (as built) | 10.3 % |
| Bus 4 campus MV | 3.4 % |
| Bus 2 substation | 3.0 % |
| **Bus 1 machine terminal** | **1.9 %** |

Monotonic with electrical distance — exactly the signature of a step reaching
the machine filtered. Stepping at bus 1 validates what the anchor exists to
validate and is immune to future network changes.

**Result: ROCOF 1.9 %, settle 0.5 % — better than the 4.6 % / 3.6 % it managed
before A2.3.** A storage-contamination hypothesis was tested and rejected first
(worth ~1 point, not 9).

### ⚠ And a fourth instance of the project's recurring defect

While falsifying the fixed anchor, it turned out **it cannot detect a wrong
inertia at all.** `rocof_pred` is computed from the same `H` it is checking, so
measured and predicted move together:

| | Result |
|---|---|
| As built, M = 10.4 | PASS (1.9 %) |
| **M +25 %** | **PASS (1.6 %)** |
| **M −20 %** | **PASS (2.4 %)** |

This was true before A2.3 — I exposed it, I did not cause it. **It is a
self-consistency check, not a validation.** It proves ANDES integrates the swing
equation correctly and that the droop gains produce the predicted settling
point. It does not validate inertia against anything external.

That is the **fourth** time this project has found a validation comparing a
model only to itself — after the v11 rebuild, the `fs_over` defect, and A1.8's
frozen load dicts.

**Partial close:** M is now pinned, so drift is caught (falsified: M ±25 % →
FAIL with a message that says why). **A real close needs Track E's MATLAB
reference ROCOF as an independent number.** Until that is wired in, **this
anchor must not be described as "validated against MATLAB"** — including in
the report, where it currently is.

---

## Decisions

### A2.3-a · Bus 7 is an artefact — resolved by proportional split

`L_GPU` and `L_Net` split the **same** hall transformer bank in proportion to
load. Both buses sit behind the same transformers, and impedance scales as
1/capacity, so allocating capacity by load gives each the correct per-unit drop.
Verified: GPU 0.400 pu × 0.133 = 5.3 %; network 0.033 pu × 1.600 = 5.3 %.
Chosen over merging bus 7 into bus 8, which would change the topology every
downstream artefact depends on.

### A2.3-b · `L_BOP` at 64 pu — kept, because it converges

A 0.3 MW load on a 500 MVA base gives a 64 pu branch. **Tested rather than
pre-emptively fudged: the power flow converges and the full regression passes.**
Kept at its physically correct value. If a future study hits conditioning
trouble, fold BOP into bus 9's neighbour — but do not do it on suspicion.

### A2.3-c · Impedances applied to `andes_v12.build_9bus`

Applied, with the measured before/after in the code comment. Justified because
the frequency results move ~1 % (the A4 findings survive) while the voltage
results were previously wrong and are now right.

---

## Project impact

- **The 567-run sweep needs re-running** for voltage and score terms. Frequency
  terms move ~1 %, so the A4 conclusions hold; `cat_volt` and any ITIC/sag
  result do not. ~1.5 h of foreground chunks.
- **v_min-based findings are now different.** The v13 protection work concluded
  "worst voltage 0.9409 pu vs a 0.90 threshold — nothing faults, correctly."
  That was computed on placeholder impedances and must be re-checked.
- **A2.4 inherits a quantified argument for 480 V:** 65 kA AIC versus 85 kA.
- **A2.5** (busway) can now size against real LV fault duty.

---

## Next engineering step

**A2.4 — UPS topology**, which now carries three inherited items (4, 5, and the
LV-plane consequences of A2.2/A2.3) plus the 415 V vs 480 V AIC argument above.
Then A2.5. The sweep re-run can be slotted whenever the machine is free.

---

## Inherited-items status after A2.3

| # | Item | Status |
|---|---|---|
| 1 | Electrical-room heat | **CLOSED** (A2.2-b, outdoor) |
| 2 | Water vs dry-only | OPEN — site / Track D |
| 3 | Line impedances 18× understated | **CLOSED** — values applied, consequences measured, two modelling decisions taken |
| 4 | `RECTIFIER_EFF` plane | OPEN — A2.4 |
| 5 | Power-shelf redundancy | OPEN — A2.4 |
| 6 | 25 MW hall as the block | **CLOSED** (A2.2) |
