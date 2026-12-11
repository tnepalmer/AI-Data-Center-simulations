# A2.4 — UPS Topology, the LV Plane, and What Track C Is Actually Backing Up

**Track A · Phase 2 · 2026-09-09 · closes inherited items 4 and 5**

---

## Objective

A2.4 was scoped to pick a UPS architecture. It ended up doing something more
useful: showing that **this campus does not have the problem a UPS solves**, and
that the storage question the project has been carrying since Track C started is
a *frequency* question wearing a *ride-through* costume.

Four things had to come out of it:

| Owed to | What |
|---|---|
| Inherited item 4 | `RECTIFIER_EFF` plane — 415 VAC vs 480 VAC vs 800 VDC |
| Inherited item 5 | Power-shelf redundancy, unresolved across vendor documents |
| A2.3 | The 65 kA vs 85 kA LV interrupting-rating argument |
| A2.2 | Whether 480 V really drops the campus from 96 transformers to 80 |
| Track C | **What is the battery backing up?** |

---

## 1 · Item 5 — the vendor documents were never in conflict

This has been sitting open since A1.1 because two documents appeared to
disagree about how many of a GB300 NVL72's eight power shelves are working and
how many are redundant. NVIDIA's reference architecture gives 8 shelves at
33 kW. A Supermicro document gives "8 shelves = 132 kW", which reads as 4+4.

It resolves arithmetically:

| Config | Working capacity | vs 142 kW nominal | vs 155 kW peak |
|---|---|---|---|
| 4 + 4 | 132 kW | **fails** | **fails** |
| 5 + 3 | 165 kW | OK | OK |
| 6 + 2 | 198 kW | OK | OK |

**4+4 is arithmetically impossible for a GB300.** 132 kW of working capacity
cannot carry a 142 kW rack, let alone a 155 kW peak. So Supermicro's 132 kW is
not a shelf-capacity statement about this rack at all — **132 kW is the
published GB200 NVL72 rack rating** (HPE QuickSpecs). The two documents describe
**different racks**. There was never a conflict; there was a generation mixup.

**Resolved — 5 working + 3 redundant (N+3)**, sized on the 155 kW peak rather
than the 142 kW nominal. Installed-to-draw ratio is 1.86×.

The consequence matters more than the number: **rack-level power redundancy is
already better than 2N.** A rack survives losing three of eight shelves. No UPS
is needed for shelf failure — only for events *upstream* of the rack.

---

## 2 · The time axis — the three candidates are not substitutes

The reason this decision has felt slippery is that the three options are
routinely discussed as if they were alternatives on one axis. They are not.

| Candidate | Duration | What it actually is |
|---|---|---|
| In-rack capacitance | **33 ms** at 142 kW (30 ms at peak) | A transient **smoother**. NVIDIA's 65 J/GPU figure appears under "Measured benefits and results" and carries **no ride-through claim**. 33 ms is *derived*, not specified. |
| OCP ORv3 BBU | 240 s at 15 kW | A **source-transfer bridge** — that is the stated purpose in ORv3 BBU Shelf Spec Rev 1.1 §5.1, verbatim. |
| BESS | hours | An **energy** asset. UPS-grade behaviour is at demonstration and patent stage. |

And the ORv3 BBU fails on a dimension nobody usually checks. It is **power-
limited, not energy-limited**, at this density:

```
18 kW nominal per shelf → 8 shelves to carry a 142 kW rack
8 shelves × 2 OU        = 16 OU of a ~44 OU rack = 36 % of the rack
duration that buys      = 203 s — vastly more than needed
```

Spending 36 % of rack height to buy 203 s of a duty that needs ~1 s is not a
trade any operator makes. **The ORv3 BBU was designed for 15–18 kW racks and
does not scale to 142 kW.**

---

## 3 · The requirement is ~1 s, not minutes — and here is why

A conventional data centre sizes its UPS to bridge utility loss to **generator
start**: tens of seconds, hence the 5–30 minute centralised UPS and the 240 s
BBU. **This campus has no generator start to bridge.** Under decision A4-a the
SMR is already running, already synchronised, already carrying load.

Binding envelopes:

| Standard | Requirement |
|---|---|
| ITIC (CBEMA) rev 2000 | 0 V for 20 ms; sag to 70 % for 0.5 s; sag to 80 % for 10 s |
| ERCOT NOGRR 282 Large Electronic Load (≥ 75 MW) | **0.5 s at 0.50–0.80 pu**; 2 s at 0.80–0.90 pu |

Design point **1 s**. The energy to hold the entire 216.4 MW IT tier for 1 s is
**60.1 kWh** — 0.03 % of Track C's slow fleet.

> **The requirement is trivial in energy. It is entirely about *where* the
> energy sits and whether it can *isolate* the load.**

---

## 4 · Option B — centralised UPS, and what a series stage costs

| Mode | Efficiency | Loss | Energy/yr | $/yr @ $60/MWh | Heat to reject |
|---|---|---|---|---|---|
| Double conversion VFI | 97.0 % | **6.69 MW** | 58.6 GWh | $3.52 M | 6.69 MW |
| Dynamic online | 98.3 % | 3.74 MW | 32.8 GWh | $1.97 M | 3.74 MW |
| Line-interactive VI | 99.0 % | 2.19 MW | 19.1 GWh | $1.15 M | 2.19 MW |
| Eco / VFD | 99.5 % | 1.09 MW | 9.5 GWh | $0.57 M | 1.09 MW |

The VFI-to-eco spread is ~5.6 MW and ~$2.9 M/yr — real money, but not
architecture-deciding on its own. The stronger objections:

1. Every watt of that loss is **also heat** the A1.3 cooling plant must reject,
   so it is paid for twice.
2. A series stage at 216 MW must itself be N+1, which means buying ~270 MW of
   UPS to protect 216 MW of load.
3. It buys a bridge the campus does not need (§3).

---

## 5 · Option C — BESS as UPS. The right objection is *topological*.

The usual argument against using the BESS as a UPS is that it is "too slow."
**That argument is wrong and a reviewer will break it in one sentence:**
grid-forming inverters respond in 1–2 ms, and IEEE 2800-2022 defines the class.
Do not use it.

The argument that holds is **series versus parallel**:

- A **UPS is in series** with the load. It *decouples* the load from the
  upstream bus — whatever happens upstream, the load sees the inverter output.
  IEC 62040-3 classifies exactly this behaviour (VFI / VI / VFD).
- A **BESS is in parallel**, at bus 5. It can only *support* bus voltage. For a
  fault between bus 5 and the rack, the BESS is on the **wrong side of the
  fault** and contributes fault current, not ride-through.

> **No standard certifies "BESS replaces UPS."** IEEE 1547 and IEEE 2800 protect
> the *grid from the DER*. They say nothing about protecting a *load from the
> grid*. That is IEC 62040-3 territory, and no BESS product is listed to it.

---

## 6 · Item 4 — the LV plane, computed rather than asserted

A2.2 recorded that 480 V would let a 3750 kVA unit substation fit and drop the
campus from 96 transformers to 80. A2.3 quoted 85 kA at 415 V and 65 kA at
480 V. **Put together, those two statements imply 480 V gives both the smaller
unit count and the cheaper breaker class. It does not, and the calculation
shows why.**

Method: LV three-phase bolted fault, transformer-limited, with the MV source
impedance taken from A2.3's bus-4 duty (38.4 kA at 34.5 kV = 2,295 MVA). %Z is
A2.2's 6.5 % assumption with the ANSI C57.12.00 ±7.5 % nameplate tolerance
applied, giving a worst case of 6.01 %.

Motor contribution at the IT unit substations is taken as **zero** — the
connected load is rack PSUs, which are non-regenerative. *Cooling unit
substations are a separate case and are not covered here.*

| Plane | kVA | LV FLA | I<sub>sc</sub> nominal | I<sub>sc</sub> worst | AIC tier | Campus units | Pods/unit |
|---|---|---|---|---|---|---|---|
| 415 V | 3000 | 4,174 A | 62.9 kA | **67.9 kA** | 85 kA | 96 | 2.00 |
| **480 V** | **3000** | **3,608 A** | **54.4 kA** | **58.7 kA** | **65 kA** | **96** | **2.00** |
| 480 V | 3750 | 4,511 A | 67.7 kA | 73.0 kA | 85 kA | 80 | 2.44 |

Two findings A2.2 did not have:

1. **480 V buys either the cheaper breaker class or the smaller unit count —
   not both.** At 3000 kVA the worst-case duty falls from 67.9 kA to 58.7 kA and
   clears the 65 kA tier. At 3750 kVA it climbs back to 73.0 kA and needs 85 kA
   again. The 80-unit option is not free.
2. **3750 kVA gives 2.44 pods per transformer** — the identical rounding
   artefact A2.2 rejected 2500 kVA for (1.69 pods/unit). The argument that killed
   2500 kVA kills 3750 kVA too.

Rough CAPEX, for honesty: 16 fewer unit substations at $250–350 k installed
saves **$4.0–5.6 M**, against a 65→85 kA uplift on 80 line-ups at $20–35 k
costing **$1.6–2.8 M**. **CAPEX favours 3750 kVA.** It is rejected anyway, on
the pod-mapping and the higher fault class — but the cost penalty of that choice
should be stated, not hidden.

### 800 VDC — and a claim that needs correcting before a reviewer does

**NVIDIA's two 800 VDC numbers have different baselines**, and they are widely
quoted as if they were one claim about one architecture:

- *"up to 5 % end-to-end efficiency"* — this is **versus in-rack 54 VDC**.
- *"45 % less copper"* — this is **versus 415 VAC**.

Readiness, both directions:

| For | Against |
|---|---|
| NVIDIA Kyber, production 2027 | ORNL (arXiv 2606.25095) documents demonstrated SSTs only at 6.6–13.2 kV and **0.35–1 MW** — two orders below a 3 MW unit substation |
| OCP Diablo 400 (±400 VDC; Meta, Microsoft, Google) | No DC-side arc-flash method in IEEE 1584-2018 |
| MV-input rectifiers exist at 3.5 MW | No listed 800 VDC LV protective-device class |

If adopted, `RECTIFIER_EFF` would move 1.000 → ~0.985, a modelled saving of
**3.25 MW** — inside the uncertainty of the loss model itself. **This is not a
freeze-gate input.** 800 VDC is rejected on readiness, not on efficiency, and
that distinction should be preserved in the report.

### Risk that was checked, and closed

The decision rests on the GB300 power shelf accepting 480 VAC. NVIDIA reference
material specifies 415 VAC, which would have reversed A2.4-a if the shelf were
415 V-only. Checked:

- **Advanced Energy**, 50 V / 33 kW / 1OU ORv3 HPR Power Shelf datasheet:
  *"346 to 480 VAC 3 phase 5 wire Wye (3ph + N + E)"*, absolute limit 0–528 V.
- **Vertiv** PowerDirect Rack 33 kW: *"it accepts 400/230 to 480/277 VAC,
  three-phase."*
- **Lenovo** GB300 NVL72 Rack Scale AI Product Guide (LP2357): *"Wide input
  voltage range of 200-277VAC (346-480 VAC WYE 5 wires)."*

415 V is **mid-range, not the ceiling**, and no source ties the 33 kW output
rating to input voltage.

**Source-quality caveat, stated plainly:** NVIDIA, HPE and Supermicro are all
*silent* on shelf input voltage, and the OCP Open Rack V3 base specification was
unreachable (HTTP 403). This conclusion rests on component-vendor datasheets
plus one integrator rack document — **not** a first-party NVIDIA or OCP
statement. Confirm at vendor engagement.

### Bonus, handed to A2.5

| Plane | Per shelf | Rack at 142 kW | Rack at 155 kW peak |
|---|---|---|---|
| 415 V | 45.9 A/ph | 198 A | 216 A |
| 480 V | 39.7 A/ph | 171 A | 186 A |

**14 % less busway and whip copper for the same kW.** A2.5 owns the sizing.

---

## 7 · The resolution — this campus never performs a source transfer

Every UPS sizing argument in §2–§5 assumes the load's **source changes**. Under
decision A4-a it does not:

| | |
|---|---|
| Normal state | Grid-parallel; SMR synchronised and carrying load |
| Islanding | The **grid-tie breaker opens**. The SMR does not start, transfer, or pick up — it was already there. |

The load's source is **continuous through the event**. What the racks see is a
frequency and voltage *transient*, not an interruption.

> **The UPS question for this campus is a ride-through question that is already
> inside the ANDES model. It is not a stored-energy sizing question.**

A2.3 measured **bus 8 at 0.863 pu** during a bus-6 fault. Against the envelopes:

- **ITIC** — the shallowest sag limit is "to 80 % for 10 s." 0.863 pu is above
  0.80 pu, so the event sits in ITIC's **no-interruption region for any
  duration**.
- **ERCOT** — the 0.5 s obligation applies over 0.50–0.80 pu. 0.863 pu is above
  that band; continuous operation is required and is achievable.
- **UV trip** setting 0.70 pu → margin **+0.163 pu**.

**The residual case** is a fault on a hall's *own* MV bus or LV bus. There, any
campus-level UPS or BESS is on the wrong side of the fault. That hall is lost —
24.99 MW, 12.5 % of campus — and the fix is **fault isolation and one-line
topology (A2.6)**, not storage. This is an accepted, documented exposure, not an
oversight.

---

## 8 · What Track C's storage is actually backing up

**Not the IT load.** Track C's BESS sits in parallel at bus 5 and cannot
decouple anything. What it backs up is **the island itself**:

1. **Frequency response** — arresting ROCOF and holding the UFLS-S1 margin.
   A4.5 showed this is a **bandwidth** problem, not a MW problem: utilisation is
   only 20–26 %, and retuning the plant controller beat adding MW by ~13×.
2. **SMR load-following** — absorbing the AI swing (A4.1: 37.5 % of GPU load in
   2 s on training) that the reactor cannot follow.
3. **Voltage support** at bus 5 and reactive margin.
4. **Energy through an SMR forced outage or refuelling** — *if* Track C is sized
   for it. That is a separate decision and this one does not make it.

> **Track C should be sized on ROCOF, swing rate and controller bandwidth. It
> should not carry a UPS autonomy requirement.** Any sizing that does is sizing
> for a duty this architecture does not impose.

This is the single most consequential sentence in A2.4 for the other tracks, and
it should be carried into the Track C scope note before W5.

---

## Design Decision Log

### A2.4-a · LV distribution plane

| | |
|---|---|
| **Decision** | **480 VAC**, 3000 kVA unit substations, **96 campus-wide** (11 working + 1 standby per hall). `RECTIFIER_EFF` stays **1.000**. |
| **Alternatives** | 415 VAC / 3000 kVA (rejected — 67.9 kA worst case forces the 85 kA class). 480 VAC / 3750 kVA / 80 units (rejected — 73.0 kA forces 85 kA back, and 2.44 pods/unit is the rounding artefact that killed 2500 kVA; **note this is the CAPEX-cheaper option by ~$2–3 M net**). 800 VDC (rejected on readiness). |
| **Key assumptions** | %Z 6.5 % nominal with ANSI C57.12.00 ±7.5 % tolerance; MV source 2,295 MVA from A2.3; zero motor contribution at IT unit substations; hall block 30.09 MVA; 5,000 A LV section ceiling. |
| **Reason selected** | Only combination that clears the 65 kA AIC tier at worst-case %Z (58.7 kA, 10 % margin) **and** preserves A2.2's 2-pods-per-transformer mapping. LV secondary 3,608 A against a 5,000 A ceiling. Cuts rack whip current 14 % versus 415 V. |
| **Risks** | (1) %Z is assumed, not from vendor test reports — it is the only input the result is sensitive to. (2) 480 V shelf input is confirmed only by component-vendor datasheets, not by NVIDIA or OCP directly. (3) Cooling unit substations have real motor contribution and are **not** covered by this fault calculation. |
| **Revisit if** | Vendor %Z lands below 6.0 %; the GB300 shelf turns out to be 415 V-only; a listed 800 VDC LV protective-device class and a ≥3 MW MV-input rectifier both appear; **or** the CAPEX case for 3750 kVA is reopened at value engineering. |

### A2.4-b · UPS topology

| | |
|---|---|
| **Decision** | **No centralised UPS. No rack BBU. Ride-through only**, engineered to the ITIC / ERCOT envelopes and verified in the ANDES model. |
| **Alternatives** | Centralised UPS (rejected — 6.69 MW loss and equal heat at VFI, must itself be N+1 at 216 MW, and bridges a transfer that never happens). Rack ORv3 BBU (rejected — power-limited: 16 OU of a 44 OU rack to buy 203 s of a ~1 s duty). BESS-as-UPS (rejected — parallel topology cannot decouple the load; no IEC 62040-3 listing exists). |
| **Key assumptions** | A4-a grid-parallel-with-islanding is the normal state; in-rack capacitance 33 ms is *derived* from 65 J/GPU, not specified by NVIDIA; ERCOT NOGRR 282 binds at ≥ 75 MW. |
| **Reason selected** | The campus performs **no source transfer** — islanding opens a breaker on an already-synchronised machine. The load's source is continuous, so the exposure is a transient, and A2.3 measured that transient at 0.863 pu, inside every applicable envelope with +0.163 pu of UV-trip margin. |
| **Risks** | (1) 33 ms is derived, and NVIDIA makes no ride-through claim — if the real figure is materially lower the fault-clearing time budget tightens. (2) A failed island (SMR trip coincident with grid loss) is a *different* event this decision does not cover — it is a UFLS/load-shed case, owned by A4. (3) Hall-local MV or LV faults lose that hall; accepted and handed to A2.6. |
| **Revisit if** | A4 finds a credible disturbance driving bus 8 below 0.80 pu for more than 0.5 s; NVIDIA publishes an actual hold-up specification; or the architecture moves away from grid-parallel islanding. |

### A2.4-c · Power-shelf redundancy (item 5)

| | |
|---|---|
| **Decision** | **5 working + 3 redundant (N+3)** of 8 × 33 kW shelves, sized on the 155 kW peak. |
| **Alternatives** | 4+4 (**arithmetically impossible** — 132 kW cannot carry a 142 kW rack). 6+2 (valid but over-conservative; N+2 buys nothing over N+3 and is simply a relabelling of the same 8 shelves). |
| **Key assumptions** | 142 kW nominal / 155 kW peak per GB300 NVL72; 33 kW per shelf; Supermicro's 132 kW figure is the GB200 rack rating. |
| **Reason selected** | Arithmetic forces it. The apparent vendor conflict was a **GB200-versus-GB300 mixup**, not a disagreement. |
| **Risks** | If the peak figure moves above 165 kW, the config drops to 6+2. |
| **Revisit if** | GB300 peak rack draw is revised upward, or shelf rating changes with a future revision. |

---

## Inherited-items status after A2.4

| # | Item | Owner | Status |
|---|---|---|---|
| 1 | Electrical-room heat, indoor vs outdoor | A2.2 | **CLOSED** — outdoor (A2.2-b) |
| 2 | Water availability vs dry-only | Site / Track D | OPEN — not A2's |
| 3 | Line impedances 18× understated | A2.2 → A2.3 | **CLOSED** — values produced and applied |
| 4 | `RECTIFIER_EFF` plane | A2.4 | **CLOSED** — 480 VAC, `RECTIFIER_EFF` = 1.000 (A2.4-a) |
| 5 | Power-shelf redundancy topology | A2.4 | **CLOSED** — 5+3, N+3 (A2.4-c) |
| 6 | 25 MW hall as the substation block | A2.2 | **CLOSED** — confirmed |

**All A2-owned inherited items are now closed.** Only item 2 remains, and it
belongs to site selection and Track D.

---

## Project impact

- **A2.2 is amended**, not overturned: same 3000 kVA unit substation, same 96
  units, same 2-pods-per-transformer mapping — but at **480 V**, and the 80-unit
  option A2.2 flagged as attractive is now explicitly costed and rejected.
- **A2.3 is confirmed and sharpened**: the 85 kA figure was right for 415 V; the
  65 kA figure is right for 480 V, but only at 3000 kVA.
- **`RECTIFIER_EFF` = 1.0 is now a closed decision** rather than a placeholder,
  and the code comment in `smr_bess_sim_v10.py` records why.
- **No model change is required** — the LV plane does not appear in the per-unit
  ANDES model, so the 567-run sweep is unaffected by A2.4.
- **Track C's scope note needs updating** with §8 before W5. This is the item
  most likely to be missed.
- **A2.5 inherits** the 480 V rack currents (171 A nominal / 186 A peak).

## Next engineering step

**A2.5 — busway and feeder ampacity**, now with a settled LV plane and the rack
currents above. After that, the outstanding pre-freeze items are the 567-run
sweep re-run for the voltage and score terms (A2.3's impedances moved them; the
frequency terms move ~1 %, so A4's conclusions hold), and the bus-4 AIC
question — 38.4 kA against a 40 kA tier is only 4 % margin, with a normally-open
bus split as the recommended fix.
