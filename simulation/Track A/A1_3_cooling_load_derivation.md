# A1.3 — Derivation of the Facility Cooling Electrical Load

**Track A · Deliverable A1, task A1.3**
**Date:** 2026-09-01 · **Status:** derived, pending A1.1/A1.2 rack and campus totals
**Model:** `Track A/cooling_ratio_model.py` (pure stdlib, reproduces every number below)

---

## 1. Objective

Replace four undocumented constants at the top of `smr_bess_sim_v10.py` with
derived, cited, unit-checked values:

| Constant | Current value | Provenance today |
|---|---|---|
| `COOLING_RATIO_BASE` | `0.38` | none — inherited from v10, no derivation |
| `COOLING_LAG_TAU_S` | `240.0` | none — comment says "~4 min" |
| `COOLING_MIN_MW` | `12.0` | none — comment says "pumps, fans" |
| `RECTIFIER_EFF` | `0.97` | none (handled separately in A1.1) |

These are not cosmetic. `COOLING_RATIO_BASE` is consumed at seven places in the
scenario builders (`smr_bess_sim_v10.py` lines ~1514, 1548, 1649, 1686, 1730,
1773 and in `CoolingLag.__init__`), and it propagates into:

- total facility MW → **both UFLS block sizes** (`UFLS_STAGES` in `andes_v12.py`
  are fractions of *total load*: 10% at 59.3 Hz, 15% at 58.5 Hz)
- the fast-slewing versus thermally-inertial MW split that sets every S1–S7 step
  magnitude
- the **critical-MW denominator** of the Track C3 ride-through calculation

**The finding that motivated this task:** 0.38 MW cooling per MW IT is an
air-cooled number. This facility is specified as direct-to-chip liquid cooled.
Carrying an air-cooled cooling ratio into a liquid-cooled design overstates the
slow, thermally-inertial share of facility load and therefore *flatters every
dynamic result in the v12 sweep*.

---

## 2. Scope and boundary

Cooling load is referenced to **IT power measured at the rack PDU input**, which
is how the constant is used in code (`cool = clip(gpu * COOLING_RATIO_BASE, …)`).

**Inside the IT tier, not the cooling tier:** server internal fans and in-rack
PSU losses. They are inside the rack PDU boundary and appear in `gpu`, not in
`cool`. Double-counting them is the most common error in this calculation.

**Inside the cooling tier:** CDU secondary pumps, facility water primary pumps,
heat-rejection fans, the fan wall serving the residual air-cooled heat, trim
chiller, and cooling controls/BMS/water treatment.

All IT power becomes heat. Q_IT = P_IT.

---

## 3. Assumptions

Marked by evidence class, per the project's research standard.

| # | Parameter | Value | Class |
|---|---|---|---|
| A1 | Liquid capture fraction `f_liq` | 0.85 (band 0.75–0.95) | **Engineering assumption.** NVL72-class racks cold-plate GPU/CPU/NVSwitch; DIMMs, PSU sections, NICs/optics stay on air. Vendors describe DTC as capturing "the large majority" of rack heat but publish no audited figure. |
| A2 | Coolant | 25% PG/water, ρ=1030 kg/m³, cp=3.85 kJ/kg·K | Known fact (fluid property tables) |
| A3 | Cold-plate ΔT | 10 K | **Derived and cross-validated** — see §5 |
| A4 | Secondary loop Δp | 350 kPa | Industry practice — published CDU pressure differential range 350–500 kPa |
| A5 | Facility water Δp | 400 kPa | Engineering assumption (campus header + coil + static) |
| A6 | Supply water temperature | 45 °C — **ASHRAE class W45** | Regulatory/standards reference. NVIDIA specifies 45 °C max supply for current AI racks. |
| A7 | Pump train efficiency | 0.70 × 0.93 × 0.97 = 0.632 | Industry practice |
| A8 | Dry-cooler coil face Δp | 150 Pa, fan+motor η 0.50 | Engineering assumption |
| A9 | Fan-wall Δp | 250 Pa, EC plug fan η 0.55 | Engineering assumption |
| A10 | Trim chiller | 0.45 kW/ton (0.128 kW/kW) at high LWT | Industry practice; DOE benchmarks 0.6 "good" / 0.8 "better" kW/ton at *conventional* LWT — a 45 °C leaving-water chiller has far less lift |
| A11 | Chiller duty share at design ambient | 30% of total heat | **Engineering assumption — dominates the uncertainty. See §7.** |
| A12 | Site climate | Hot-dry (Phoenix class, ASU-adjacent) | Engineering assumption — favours adiabatic assist because design wet bulb is far below design dry bulb |
| A13 | Campus zoning | ~35 MW blocks, dry-cooler field ~200 m from each CDU gallery | Engineering assumption |

---

## 4. Method

Every pump and fan is sized from a heat balance, not a rule of thumb.

```
Flow from the heat balance      V̇ = Q / (ρ · cp · ΔT)         [m³/s]
Hydraulic power                 P_hyd = V̇ · Δp                [W]
Electrical power                P_el  = P_hyd / (η_p·η_m·η_vfd)
```

Five paths, evaluated per MW of IT load:

1. **TCS** — CDU secondary pumps. Carry only `f_liq · Q_IT`.
2. **AIR** — fan wall / rear-door HX. Carries `(1 − f_liq) · Q_IT`.
3. **FWS** — facility water primary pumps. Carry **all** the heat, *plus the
   upstream pump and fan work*, since that work also lands in the water.
4. **HR** — adiabatic dry-cooler fans. Reject everything the FWS carries plus
   the FWS pump work.
5. **AUX** — controls, valves, BMS, water treatment, adiabatic spray pumps.

Cascading the parasitic work forward (3 and 4) is what keeps the model
self-consistent; omitting it understates the answer by roughly 2%.

---

## 5. Validation of the cold-plate ΔT

The 10 K assumption is not free-floating. Lenovo publishes a flow/temperature
table for the GB300 NVL72: at 45 °C supply the rack takes **177 L/min**.

```
Q_liq = 142 kW × 0.85            = 120.7 kW
ṁ     = (177/60/1000) × 1030     = 3.04 kg/s
ΔT    = 120,700 / (3.04 × 3850)  = 10.3 K
```

**10.3 K against an assumed 10 K — agrees.** The published vendor flow table and
the assumed heat split are mutually consistent, which also gives independent
support to `f_liq ≈ 0.85`.

---

## 6. Results

### Case A — chillerless (adiabatic dry cooler, W45 warm water)

| Path | kW per MW IT | % of IT |
|---|---|---|
| TCS pumps | 11.88 | 1.19 |
| Residual air fans | 4.91 | 0.49 |
| FWS pumps | 15.49 | 1.55 |
| Dry-cooler fans | 22.31 | 2.23 |
| Trim chiller | 0.00 | 0.00 |
| Aux / BMS / controls | 0.80 | 0.08 |
| **Total** | **55.4** | **5.54** |

**Ratio = 0.055**

### Case B — design day, 30% of heat through trim chiller  ← **recommended**

| Path | kW per MW IT | % of IT |
|---|---|---|
| TCS pumps | 11.88 | 1.19 |
| Residual air fans | 4.91 | 0.49 |
| FWS pumps | 15.49 | 1.55 |
| Dry-cooler fans | 22.31 | 2.23 |
| **Trim chiller** | **39.64** | **3.96** |
| Aux / BMS / controls | 0.80 | 0.08 |
| **Total** | **95.0** | **9.50** |

**Ratio = 0.095 → adopt 0.10**

### Case C — full mechanical cooling (bounding)

**Ratio = 0.188**

Case C is the *upper* bound and it is still **half** the current constant.
There is no combination of defensible assumptions in this model that reaches
0.38. That value cannot be recovered for a liquid-cooled facility.

---

## 7. Sensitivity — what dominates the uncertainty

| Variable | Range tested | Resulting ratio | Span |
|---|---|---|---|
| **Chiller duty share** | 0 → 1.0 | 0.055 → 0.135 | **0.079** |
| Dry-cooler coil Δp | 100 → 250 Pa | 0.088 → 0.110 | 0.022 |
| FWS loop Δp | 300 → 600 kPa | 0.091 → 0.103 | 0.012 |
| TCS loop Δp | 250 → 500 kPa | 0.091 → 0.100 | 0.009 |
| Fan-wall Δp | 150 → 400 Pa | 0.093 → 0.098 | 0.005 |
| Liquid capture `f_liq` | 0.75 → 0.95 | 0.097 → 0.093 | 0.004 |

**Two things worth noticing.**

First, `f_liq` — the assumption that felt most uncertain going in — barely
matters. Moving heat between the liquid path and the air path swaps one modest
parasitic for another. Do not spend hours refining it.

Second, the chiller duty share dominates everything, and it is **not really an
uncertainty — it is a design decision.** Commit to W45 warm-water operation with
adiabatic-assist dry coolers and the chiller nearly disappears; specify a
conventional W27 chilled-water plant and the ratio roughly doubles. That belongs
in the Design Decision Log, not in an error bar.

---

## 8. Time constant `COOLING_LAG_TAU_S`

The current 240 s has no derivation. The physical lag has three separable parts.

**Secondary loop (TCS).** 1,538 racks at 130 kW. Loop inventory ≈ 60 L/rack
(cold plates, manifolds, hoses) + 400 L/CDU at 8 racks per 1.3 MW in-row CDU
= **169 m³**. Flow at 200 MW × 0.85 = 4,285 L/s.

```
τ_transport = 169,200 / 4,285 = 39 s     (+ ~20 s CDU ΔT control loop → 59 s)
```

**Primary loop (FWS).** Zoned campus, headers at 2.5 m/s, 200 m one way.
Inventory **785 m³**, flow 4.90 m³/s → 160 s round trip. Dry-cooler fans are
controlled on return-water temperature *at the cooler*, so they see the one-way
delay: 80 s + ~60 s plant control ≈ **140 s**.

**Air path.** Fan wall responds on air return temperature: **~30 s**.

Power-weighted across the five paths:

```
τ = Σ(Pᵢ·τᵢ) / ΣPᵢ = 124 s
```

**Recommend `COOLING_LAG_TAU_S = 130` (band 100–180 s).** The current 240 s is
roughly 2× too slow, which — like the ratio — has been making the load look more
thermally inertial than it is.

**Modelling note worth acting on:** a single exponential is a compromise here.
The cooling tier genuinely has a fast sub-tier (TCS pumps and air fans, τ ≈ 30–60 s,
≈ 18 kW/MW) and a slow sub-tier (FWS pumps, dry-cooler fans, chiller, τ ≈ 140 s,
≈ 78 kW/MW). If A1.5 has the budget, split `CoolingLag` into two first-order
lags. If not, 130 s is the defensible single value.

---

## 9. Minimum cooling `COOLING_MIN_MW`

Two different floors are being conflated by the single current constant, and
Track C3 needs them separated.

**Idle floor** — IT at zero, plant energised, VFDs at turndown limits (pumps 40%,
fans 30%, cubic affinity law de-rated for motor/VFD efficiency loss at low speed):

> **0.8 MW** at the 200 MW design campus. The current constant of 12 MW is
> ~15× too high and represents an air-cooled plant that cannot turn down.

**Non-sheddable floor — the number C3 actually needs.** Cooling load does **not**
collapse when GPUs are shed. Cold plates have only seconds of thermal margin, and
the loops hold real stored energy:

```
E_stored = V·ρ·cp·ΔT   secondary 169 m³ + primary 785 m³ at ΔT = 10 K
         = 10.9 MWh-thermal
```

That heat must be pumped out after a GPU trip. Pumps stay at full flow while
fans throttle:

```
TCS + FWS + 0.5·HR + AUX = 39.3 kW per MW_IT  →  7.9 MW at design
```

**Recommend `COOLING_MIN_MW = 1.0`** for the idle clamp (it is nearly inert at
normal loads anyway — with ratio 0.10 and GPU 80–200 MW, cooling runs 8–20 MW and
never touches the clamp), and carry **7.9 MW as a separate `COOLING_CRITICAL_MW`**
into the C3 critical-tier definition. These are different physical quantities and
should stop sharing one constant.

---

## 10. Downstream impact at GPU = 200 MW

| Quantity | Old (0.38) | New (0.10) | Change |
|---|---|---|---|
| Cooling MW | 76.0 | 19.0 | −75% |
| Facility total MW | 312.2 | 255.2 | −57.0 MW |
| Fast-slewing MW | 206.2 | 206.2 | unchanged |
| **Fast fraction of facility load** | **0.660** | **0.808** | **+15 pts** |
| PUE (design point, IT = compute + network) | 1.356 | **1.109** | — |
| UFLS S1 block (10% of total) | 31.2 MW | 25.5 MW | −5.7 MW |
| UFLS S2 block (15% of total) | 46.8 MW | 38.3 MW | −8.5 MW |
| C3 critical-support MW (no GPUs) | 106.0 | 37.9 | −64% |
| → hours on 200 MWh | 1.9 h | 5.3 h | **2.8×** |

**Sanity check on PUE.** 1.109 sits inside the published band for direct-to-chip
liquid-cooled facilities (1.05–1.15; LLNL El Capitan 1.08, Azure HBv4 1.11) and
matches the DOE "better" benchmark of 1.1. The old constant produced 1.356, which
is an *air-cooled* PUE — independent confirmation that 0.38 was the wrong number
for this design. Note the denominator must be **total IT** (compute + network),
not GPU alone; using GPU alone gives 1.276 and is a common mis-statement.

---

## 11. Two consequences that are not good news

**1. The dynamics get harder, not easier.** The fast-slewing share of facility
load rises from 66% to 81%. A liquid-cooled facility has almost no thermal
flywheel — nearly all of its load can move in seconds. Every S1–S7 step is a
larger fraction of the island, and the corrected constant makes the frequency
excursions the v12 sweep already found *worse*, not better. The 340/198/29
verdict split and the 58.99–59.25 Hz S7 nadirs must be expected to move
adversely.

**2. The UFLS blocks shrink while the disturbance grows.** Both stages are
percentages of total facility load, and total load drops 57 MW. Stage 1 sheds
25.5 MW instead of 31.2 MW against a *larger* fast-slewing disturbance. The v12
finding that "a single 25 MW S1 shed arrests everything" was established under
the old constants and **cannot be assumed to survive**. The NuScale fast-out
margin to UFLS S2 was already only 15 mHz.

Both of these need to be checked by `run_v12_regression.py` before the W5 freeze,
not after.

---

## 12. Recommendation

```python
# --- Cooling load model. Derived in Track A/A1_3_cooling_load_derivation.md ---
# Liquid-cooled (direct-to-chip) facility, ASHRAE W45 warm-water operation,
# adiabatic dry coolers with trim chiller at design ambient.
COOLING_RATIO_BASE   = 0.10    # was 0.38 (air-cooled value, undocumented).
                               # Derived: 0.095 design-day. Band 0.055-0.188.
COOLING_LAG_TAU_S    = 130.0   # was 240.0 (undocumented). Power-weighted from
                               # 39 s secondary + 80 s primary transport
                               # + control lags. Band 100-180 s.
COOLING_MIN_MW       = 1.0     # was 12.0 (air-cooled plant that cannot turn
                               # down). VFD turndown floor, IT = 0.
COOLING_CRITICAL_MW  = 7.9     # NEW. Non-sheddable cooling after a GPU trip:
                               # 10.9 MWh-thermal parked in the loops must be
                               # removed; cold plates have seconds of margin.
                               # Feeds the Track C3 critical-tier denominator.
```

Keep the old values in the comment for traceability, as above.

---

## 13. Design Decision Log entry

**Decision.** Adopt ASHRAE W45 warm-water direct-to-chip cooling with adiabatic
dry coolers and a limited trim chiller; set `COOLING_RATIO_BASE = 0.10`.

**Alternatives considered.** (a) Conventional W27 chilled-water plant with
mechanical cooling — ratio ≈ 0.19, roughly doubles cooling CAPEX and OPEX and
adds a large motor load to the island. (b) Chillerless adiabatic-only — ratio
0.055, but no margin on the hottest design hours at a Phoenix-class site.
(c) Retain 0.38 — not defensible for a liquid-cooled facility under any
assumption set tested.

**Key assumptions.** `f_liq` = 0.85; 45 °C supply; 30% chiller duty share at
design ambient; hot-dry site with a low design wet bulb.

**Reason selected.** W45 operation is what current AI rack vendors specify, it
puts the heat-rejection approach temperature where a dry cooler can work for
most of the year, and a hot-*dry* site makes adiabatic assist unusually
effective. The chiller is trim, not baseload.

**Risks.** (1) The 30% chiller duty share is an assumption, not a bin-hours
calculation, and it dominates the sensitivity. (2) Adiabatic assist trades
electricity for water — WUE has not yet been computed and the site is
water-constrained. (3) If a future rack generation drops below 45 °C supply
tolerance, the whole architecture changes.

**Conditions that would cause revisit.** A real weather bin-hours analysis for
the chosen site; any site selection away from a hot-dry climate; a WUE
constraint that forces dry-only operation; a rack platform requiring W32 or
colder supply.

---

## 14. Open items this creates

1. **Bin-hours analysis** to replace assumption A11 with a computed chiller duty
   share. ~3 h, and it is the only remaining item that meaningfully moves the
   number.
2. **WUE calculation** for adiabatic assist — not yet done, and the site is
   water-constrained. Feeds Track D.
3. **Split `CoolingLag` into two first-order lags** (fast pumps/fans, slow
   plant) if A1.5 has budget.
4. **Re-run `run_v12_regression.py`** with the new constants and record the
   deltas, per §11. **Do this before the W5 freeze.**
5. `RECTIFIER_EFF`, `NETWORK_BASE_MW`, `NETWORK_GPU_FRAC`, `FACILITY_BOP_MW`
   remain underived — A1.1 and A1.4.

---

## Sources

- ASHRAE, *Emergence and Expansion of Liquid Cooling in Mainstream Data Centers* (white paper) — W-class supply temperatures (W17/W27/W32/W40/W45), liquid-cooled PUE < 1.1, SuperMUC-NG partial cooling PUE < 0.07, server fan power 10–20% of server power in dense air-cooled systems.
- U.S. DOE, *Best Practices Guide for Energy-Efficient Data Center Design*, rev. July 2024 — chilled-water plant 1.1 / 0.8 / 0.6 kW/ton, fan power 1.25 / 0.75 / 0.50 W/cfm, PUE 1.6 / 1.4 / 1.1 benchmarks.
- NVIDIA, *Hotter Than a Hot Tub: The 45 °C Breakthrough* — 45 °C max supply / ~55 °C return, dry-cooler-based chillerless operation, ~4% cooling energy per 1 °C of chiller temperature increase.
- Lenovo GB300 NVL72 coolant flow/pressure table (via Pantheon, *GB200 & GB300 NVL72 Power and Cooling Requirements*) — 177 L/min at 45 °C, 2.3–18.4 psi rack pressure drop; HPE 1.3 MW in-row CDU per 8 racks; 120 kW GB200 / 142 kW GB300 rack nominal.
- Introl, *Direct-to-Chip Cooling: PUE Below 1.2* — DTC PUE 1.05–1.15, El Capitan 1.08, Azure HBv4 1.11, CDU 200–750 kW, CDU pressure differential 350–500 kPa, 0.5–1.0 L/min per GPU.
- Vertiv CoolChip CDU product data — 4 °C liquid-to-liquid approach, 121–2300 kW unit capacities.
