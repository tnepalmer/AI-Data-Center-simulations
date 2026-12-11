# A2.6 — Protection Settings Re-Check and Dispatch-Layer Network Audit

**Track A · Phase 2 · 2026-09-09 · closes the stale v13 protection conclusion**

> Numbering note: this displaces the one-line diagram to **A2.7**. It was
> promoted ahead of A2.5 because it is the last open item that could still
> change the architecture rather than a number.

---

## Objective

The v13 protection conclusion on record is **"worst voltage 0.9409 pu, nothing
faults."** It was computed before A2.3 replaced the placeholder line impedances.
A2.3 then moved bus 8 during a bus-6 fault from **0.045 pu to 0.863 pu** — a 20×
change in a protection-critical quantity — so that conclusion had to be
re-derived or withdrawn.

Re-deriving it turned into a network audit, because **the dispatch layer and the
ANDES layer are not the same network**, and the Phase-2 decisions have only
landed in one of them.

---

## Headline

**The conclusion survives. The margin does not.**

| | Governing breaker | Worst bus voltage | Margin to pickup |
|---|---|---|---|
| As built (no feeders), islanded | CB_T6 (GPU rectifier) | 0.9557 pu | +0.0557 |
| **With A2.2's real feeders, islanded** | **CB_T4 (cooling)** | **0.9241 pu** | **+0.0241** |

Nothing trips at the design load point. But the margin **falls by 57 %**, and
**the governing breaker moves from the GPU rectifier to the cooling plant.** The
protection critical path is cooling, not GPU — which is not what the project has
been assuming.

The falsification is sharper still:

| Network | First undervoltage pickup |
|---|---|
| As built | GPU = 372.1 MW — **186 % of nameplate** |
| **With feeders** | GPU = **248.4 MW — 124 % of nameplate** |

**On the as-built network the protection is effectively blind.** You have to
nearly double the campus before any breaker notices. With the real feeders in
place there is a genuine, finite 24 % headroom — a number that can be defended,
and one that a design review can argue about.

---

## 1 · Audit — the dispatch layer is not the network Phase 2 decided on

Four findings, in descending order of how much they matter.

### A2.6-1 · The two layers model different networks

ANDES has four MV feeders from the hub to each load bus (`L_Cool`, `L_Net`,
`L_GPU`, `L_BOP`). **The dispatch layer has none** — it has exactly one line,
the grid tie, and T4–T7 hang directly off b4:

```
Lines in the dispatch layer: 1
  Grid Tie Line: bus 1 -> 2
```

So A2.3's impedance work **had nowhere to land here**, and every dispatch-layer
voltage on record was computed with **zero distribution impedance** between the
hub and the load. All the drop was transformer drop. That is why the numbers
looked comfortable.

This is the fifth instance of the same failure mode this project has found — a
quantity that exists in more than one place, corrected in one of them. The
previous four were copies of the load model. This one is worse, because the two
representations are not copies: **one of them simply omits the branch**, so a
copy-consistency guard would never have caught it.

### A2.6-2 · The MV level contradicts decision A2.1

The dispatch layer is built at **13.8 kV**. A2.1 *rejected* 13.8 kV on fault duty
— 86 kA against a 63 kA ceiling — and selected **34.5 kV**. The decision was
never propagated into the dispatch network.

### A2.6-3 · T6 re-introduces the `RECTIFIER_EFF` double count

T6 is built with `vkr_percent = 3.0 %`, and the source comment says the copper
term was inflated *"to represent rectifier efficiency."* A1.1 then set
`RECTIFIER_EFF = 1.0` **precisely because the in-rack chain is already inside the
IT figure.** The correction was made in one place and not the other.

```
modelled load loss : 3.0 % × 250 MVA × (199.9/250)²  = 4.80 MW
physical for class : 0.7 %                            = 1.12 MW
phantom loss carried by every dispatch run            = 3.68 MW
                                                      = 1.54 % of facility load
```

Quantified in §4c below: correcting it moves **b8 by +0.0195 pu**, changing that
bus's margin by **53 %**. So the phantom copper is *conservative for protection*
— it depresses the very bus it is attached to — and *wrong for loss*. Fixing it
makes the protection case tighter-looking, not looser, because it confirms
**cooling** as the binding constraint. And it removes 3.68 MW from PUE and the
OPEX model.

### A2.6-4 · T6's LV is 800 V — the plane A2.4-a rejected

The dispatch layer still encodes an 800 VDC GPU plane. A2.4-a selected **480
VAC** one day ago. Low urgency (the voltage is per-unit-transparent to the
protection result), but it must not survive into the final package.

---

## 2 · The figure on record is untraceable

| Load point | State | Total | v_min | b8 |
|---|---|---|---|---|
| A1 campus | grid-parallel | 238.34 MW | 0.9666 | 0.9666 |
| A1 campus | islanded | 238.34 MW | 0.9557 | 0.9557 |
| S7 post-A4-b | grid-parallel | 249.97 MW | 0.9646 | 0.9646 |
| S7 post-A4-b | islanded | 249.97 MW | 0.9530 | 0.9530 |

**0.9409 pu does not fall out of either load point on the as-built network.** It
should be treated as *untraceable*, not as *reproduced* — which is its own
argument for re-deriving it rather than patching it. It must not be quoted again
without a stated load point and network state.

---

## 3 · The re-check

Method: A2.2's cable impedances are **feeder-only** — derived from Southwire SPEC
46702 and the 40 m / 8 µΩ-per-m busway, not feeder-plus-transformer — so they can
be added in series ahead of the transformers without double counting. An
intermediate bus per branch carries the cable; the transformer HV terminal
re-homes to it.

Z_base at 13.8 kV on 500 MVA = 0.38088 Ω.

| Branch | r (pu) | x (pu) | r (Ω) | x (Ω) |
|---|---|---|---|---|
| b4→b6 | 0.19610 | 1.34970 | 0.0747 | 0.5141 |
| b4→b7 | 0.22887 | 1.60049 | 0.0872 | 0.6096 |
| b4→b8 | 0.01942 | 0.13307 | 0.0074 | 0.0507 |
| b4→b9 | 9.19700 | 64.35590 | 3.5030 | 24.5119 |

### Islanded, design load, with feeders

| CB | Bus | V (pu) | Pickup | Margin | Trafo % | Thermal |
|---|---|---|---|---|---|---|
| CB_T1 | b1 | 1.0000 | 0.90 | +0.1000 | 63.9 | 110 |
| CB_T2 | b4 | 0.9761 | 0.90 | +0.0761 | 63.8 | 110 |
| CB_T3 | b5 | 0.9761 | 0.88 | +0.0961 | 0.1 | 115 |
| **CB_T4** | **b6** | **0.9241** | **0.90** | **+0.0241** | 26.1 | 110 |
| CB_T5 | b7 | 0.9535 | 0.88 | +0.0735 | 43.5 | 115 |
| CB_T6 | b8 | 0.9368 | 0.90 | +0.0368 | 85.4 | 105 |
| CB_T7 | b9 | 0.9541 | 0.85 | +0.1041 | 2.3 | 120 |

Two secondary observations worth carrying forward:

- **CB_T6's thermal margin is tighter than its voltage margin.** T6 sits at
  85.4 % against a 105 % pickup. At +23 % load it trips on *thermal*, not
  undervoltage — a different failure mode from the one the sweep was looking for.
- **b3 returns NaN when islanded.** The bus is *isolated*, not depressed. The
  first version of this screen folded that NaN into the margin calculation and
  reported a nonsense "tightest margin." Excluded explicitly; noted because the
  same trap will appear in any islanded post-processing.

---

## 4 · Settings review — and a compliance finding

ERCOT NOGRR 282 / NPRR 1308, Large Electronic Load, binding at ≥ 75 MW:

| Voltage | Obligation |
|---|---|
| 0.90 – 1.10 pu | **Continuous operation. No trip permitted.** |
| 0.80 – 0.90 pu | Ride through 2 s minimum |
| 0.50 – 0.80 pu | Ride through 0.5 s minimum |

Every undervoltage element as currently written:

| CB | Pickup | Delay | Obligation at that voltage |
|---|---|---|---|
| CB_GRID | 0.90 | **none** | Inside the continuous band — must not trip at all |
| CB_T1 | 0.90 | **none** | Inside the continuous band — must not trip at all |
| CB_T2 | 0.90 | **none** | Inside the continuous band — must not trip at all |
| CB_T3 | 0.88 | **none** | Must ride through 2.0 s |
| CB_T4 | 0.90 | **none** | Inside the continuous band — must not trip at all |
| CB_T5 | 0.88 | **none** | Must ride through 2.0 s |
| CB_T6 | 0.90 | **none** | Inside the continuous band — must not trip at all |
| CB_T7 | 0.85 | **none** | Must ride through 2.0 s |

### A2.6-5 · As written, the settings are non-compliant — but the code is not

**Every undervoltage element is instantaneous, and five of them pick up at
0.90 pu, the exact edge of ERCOT's continuous-operation band.** A relay that
trips the instant voltage crosses 0.90 pu disconnects a Large Electronic Load at
precisely the point the standard requires it to stay connected.

**The mitigating fact, which has to be stated because it changes the verdict:**
the dispatch layer steps at `DT_S = 60 s`. A voltage the model sees at 0.88 pu
has *by construction* been there for a full minute. What the code actually
implements is **"undervoltage sustained ≥ 60 s"** — far *more* permissive than a
real instantaneous element, and well beyond ERCOT's 2 s obligation.

> **The behaviour is defensible. The description is not.** These must never be
> written up as instantaneous undervoltage trips, and the settings table that
> goes into the final package must carry the delay explicitly.

### Required settings — IEEE C37.2 device 27, definite time

| Element | Pickup | Delay | Basis |
|---|---|---|---|
| 27-1 | 0.90 pu | 2.20 s | ERCOT 2 s at 0.80–0.90 pu, plus margin |
| 27-2 | 0.80 pu | 0.60 s | ERCOT 0.5 s at 0.50–0.80 pu, plus margin |
| 27-3 | 0.50 pu | 0.10 s | Below the ride-through floor |

### A2.6-6 · The ANDES undervoltage element is on the wrong row of the ITIC curve

The GPU-bus element already *has* a definite-time delay — `UV_TRIP_T_S = 0.020`,
commented "ITIC: > 20 ms below threshold." The mechanism was never missing. The
**basis** is wrong:

- **ITIC's 20 ms row applies to a complete 0 V dropout.**
- At **0.70 pu** the governing rows are ITIC *"sag to 70 %, 0.5 s"* and ERCOT
  NOGRR 282 *"0.50–0.80 pu, ride through 0.5 s minimum."*

So the element was set **25× too fast for its own stated basis**, and as written
it violated the Large Electronic Load ride-through obligation that binds this
site at ≥ 75 MW. Corrected to **0.500 s**.

This is the one setting change that touches the sub-second model, so it is the
one that can move A4's results — and it moves them in the safe direction, by
making the model *less* likely to trip. Anything that passed before still
passes; what can change is a run that previously **shed** and now does not.

---

## Design Decision Log

### A2.6-a · The v13 protection conclusion

| | |
|---|---|
| **Decision** | **Withdraw "worst voltage 0.9409 pu, nothing faults" and replace it with "worst voltage 0.9241 pu at bus 6, governing breaker CB_T4, margin +0.0241 pu, first pickup at 124 % of GPU nameplate."** Always quoted with load point and island state. |
| **Alternatives** | Keep the standing figure (rejected — untraceable to any load point on the as-built network). Re-run only the ANDES layer (rejected — the missing feeders are in the *dispatch* layer, which is where the CB elements live). |
| **Key assumptions** | A2.2 feeder impedances are cable-only and stack in series with the transformers; design load GPU 199.9 + network 16.5 + cooling 21.64 + BOP 0.30 = 238.34 MW; islanded is the binding state. |
| **Reason selected** | The conclusion is qualitatively unchanged — nothing faults — but the margin more than halves and the governing breaker changes. Reporting the old number would misstate both. |
| **Risks** | (1) The dispatch layer is still at 13.8 kV, contradicting A2.1; the *per-unit* result is insensitive but the absolute currents are not. (2) CB_T6's thermal margin (85.4 % of a 105 % pickup) is tighter than its voltage margin and was not the focus of this screen. |
| **Revisit if** | The dispatch network is rebuilt at 34.5 kV; cooling load fraction moves; A2.5 changes the busway impedance. |

### A2.6-b · Undervoltage element settings

| | |
|---|---|
| **Decision** | **Three-element definite-time device 27 per breaker: 0.90 pu / 2.20 s, 0.80 pu / 0.60 s, 0.50 pu / 0.10 s.** The ANDES GPU-bus element's existing delay is re-based from 20 ms to **0.500 s** on its 0.70 pu pickup. |
| **Alternatives** | Keep instantaneous elements (rejected — non-compliant with ERCOT NOGRR 282 as written, whatever the 60 s timestep incidentally does). Single-element with one delay (rejected — cannot satisfy two different obligations in two different voltage bands). |
| **Key assumptions** | ERCOT NOGRR 282 / NPRR 1308 binds this site at ≥ 75 MW (established in A4.1); margins of 0.2 s and 0.1 s above the standard's floor. |
| **Reason selected** | Matches the obligation band-for-band and makes the model's actual behaviour explicit rather than accidental. |
| **Risks** | The ANDES delay change touches the sub-second model. It moves results in the safe direction (less tripping), but the sweep must be re-run to quantify it. |
| **Revisit if** | ERCOT revises the LEL ride-through envelope, or the site lands outside ERCOT. |

---

## Corrections owed to the model

Listed in priority order. **None of these is a load input, so none of them blocks
the W5 freeze** — but two of them change numbers that appear in the report.

| # | Fix | Effect | Priority |
|---|---|---|---|
| 1 | Add the four MV feeders to the dispatch network | Worst voltage 0.9557 → 0.9241 pu; governing CB moves T6 → T4; trip threshold 186 % → 124 % | **High — changes reported results** |
| 2 | `UV_TRIP_T_S` 0.020 → 0.500 s (wrong ITIC row, not a missing delay) | Sub-second model; safe direction | **High — ERCOT compliance** |
| 3 | T6 `vkr_percent` 3.0 → 0.7 | Removes 3.68 MW of phantom loss from PUE and OPEX | **Medium — changes reported PUE** |
| 4 | Dispatch MV 13.8 → 34.5 kV per A2.1 | Per-unit result insensitive; absolute currents wrong | Medium |
| 5 | T6 LV 800 V → 480 V per A2.4-a | Cosmetic in per-unit; must not survive to the package | Low |

---

## Project impact

- **A4's conclusions are unaffected.** Nothing here touches frequency, ROCOF, or
  the bandwidth-versus-MW finding. The corrections are voltage-plane and loss.
- **The sweep re-run now has a second reason to happen**: not just A2.3's
  impedances, but corrections 1–3 above. Do them before the re-run, not after,
  so it only has to happen once.
- **PUE and the OPEX model move** once correction 3 lands — 3.68 MW is 1.54 % of
  facility load.
- **A2.7 (one-line) inherits** the settings table in §4, which is exactly the
  content a one-line's protection annotation needs.

## Next engineering step

**Apply corrections 1–3, re-run the regression, then A2.5.** Correction 1 is the
one that changes a reported result, and it should not be carried into the freeze
package undone. A2.5 (busway and feeder ampacity) is unblocked either way and
still has the 480 V rack currents waiting for it.


---

## Applied — 2026-09-09

All five corrections are in the code. Regression: **12/12 pass** (was 11).

| # | Applied | Where |
|---|---|---|
| 1 | Four MV feeders + `MV_FEEDERS` constant | `smr_bess_sim_v10.py` |
| 2 | `UV_TRIP_T_S` 0.020 → 0.500 s | `andes_v12.py` |
| 3 | T6 `vkr_percent` 3.0 → 0.7 | `smr_bess_sim_v10.py` |
| 4 | Dispatch MV stays 13.8 kV — **deferred** | see below |
| 5 | T6 LV 0.80 → 0.48 kV *and* b8 `vn_kv` 0.80 → 0.48 kV | `smr_bess_sim_v10.py` |

Verified at the design load point, islanded: b4 0.9761 · **b6 0.9241** · b7 0.9536
· b8 0.9563 · b9 0.9542 — matching the A2.6 predictions exactly.

**Correction 4 is deliberately deferred.** Moving the dispatch layer to 34.5 kV
means re-rating T1/T2 and every downstream transformer's HV side, which is a
larger change than the rest combined and cannot be validated by the existing
guards. The per-unit protection result is insensitive to it. It belongs with
A2.7's one-line, not here — but it must not reach the final package undone.

### Correction 5 bit during the work, which is why it is now guarded

Moving T6's LV to 480 V while leaving bus b8 at 800 V creates an off-nominal tap
ratio of 0.6. The power flow **converged** and reported b8 at **0.5824 pu** — a
plausible-looking, completely wrong answer that would have read as a voltage
collapse. Both values must move together.

### New regression guard — `feeder_sync`

Asserts (a) every ANDES 4→N branch exists in `MV_FEEDERS` with matching r/x,
(b) each declared feeder is actually **built** in the network, and (c) every
transformer's `vn_lv_kv` equals its LV bus's `vn_kv`.

Check (b) exists because of the shape of this bug: the branch was **absent**, not
wrong, so a pure value-comparison guard would have passed vacuously. Falsified
against three separate mutations — a corrupted impedance, a declared-but-unbuilt
feeder, and a re-broken T6 tap — and it caught all three.

**It also caught two real drifts on the clean tree**, which is the point of
writing it:

1. **`L_ESS` (4→5) is still a placeholder.** A2.2 derived cable impedances for
   the four *load* feeders only; the ESS coupling run was never derived and still
   carries the original v10 values (r = 0.001, x = 0.004 pu). It is now listed in
   `MV_FEEDERS` rather than whitelisted out, so the placeholder stays visible
   instead of hiding in an exemption. **Owed to A2.5 / Track C.**
2. **`L_Net` had drifted in the fifth decimal** — the A2.2 write-up quotes
   0.22887 / 1.60049, the applied ANDES value is 0.22891 / 1.59947. Immaterial
   numerically; material as evidence that transcribed constants drift. ANDES is
   now the declared authority.
