# A1.4 — Network / Storage Tier and Facility Balance-of-Plant

**Track A · Deliverable A1, task A1.4**
**Date:** 2026-09-02 · **Status:** derived
**Model:** `Track A/network_bop_model.py` (pure stdlib, reproduces every number below)

---

## 1. Objective

Replace the last three underived constants in the load block:

| Constant | Current | Comment in code |
|---|---|---|
| `NETWORK_BASE_MW` | 18.0 | "spine/leaf fabric + NVMe arrays" |
| `NETWORK_GPU_FRAC` | 0.03 | "slight increase during heavy GPU traffic" |
| `FACILITY_BOP_MW` | 6.0 | "lighting, security, fire suppression, offices" |

Two of the three turn out to be wrong by an order of magnitude, and the third
is wrong in a more interesting way — it is roughly the right *magnitude*
attached to the wrong *physics*.

---

## 2. Boundary (where the double-count risk lives)

A1.1 already costed everything **inside** the rack: the nine NVLink switch
trays, the 72 ConnectX-8 mezzanine boards, the BlueField-3 DPUs, in-rack NVMe.
All of that is inside the 142 kW rack figure and must not reappear here.

**This tier is the out-of-rack scale-out fabric only:** leaf/spine/core switch
chassis, every optical transceiver in the scale-out fabric, the
front-end/management network, and the storage arrays.

One judgement call: the NIC-side optical transceiver is counted **here**, not in
A1.1, because A1.1's 45 W ConnectX-8 figure is the mezzanine board without
pluggables. Stated so the two documents cannot drift into double-counting it.

---

## 3. `NETWORK_BASE_MW` — the fabric

Rail-optimized 3-tier fat tree, one 800 Gb/s scale-out port per GPU, switch
radix 144 (NVIDIA Quantum-X800 Q3400-RA, 144 × 800G over 72 OSFP cages),
non-blocking.

| | Count |
|---|---:|
| Leaf switches | 1,408 *(exactly one per rack)* |
| Spine switches | 1,408 |
| Core switches | 704 |
| **Total switches** | **3,520** |
| 800G links | 304,128 |
| **Optical transceivers** | **608,256** |

| Power | MW |
|---|---:|
| Switch chassis @ 1.5 kW (excl. optics) | 5.28 |
| **Optics @ 15 W** | **9.12** |
| Backend fabric subtotal | 14.40 |
| Front-end / management (5%) | 0.72 |
| Storage — 101 PB hot NVMe + 507 PB warm | 1.37 |
| **NETWORK TIER TOTAL** | **16.49** |

### On the switch chassis figure

Vendor "switch power" numbers are not usable as published. Quantum-X800 is
quoted at roughly 1,200–1,800 W "depending on optics and traffic" — but 144
fully populated 800G modules alone are ~2,160 W, more than the quoted total.
The published figures evidently assume partial population or copper.

**Counting optics separately is therefore the only self-consistent method,** and
the 1.5 kW chassis-only figure is an explicit assumption anchored to the ASIC
class (Quantum-3, 115.2 Tb/s) rather than to an ambiguous vendor number.

### The number worth remembering

**The optics are 55% of the tier, and they are 90 W per GPU.** In a 3-tier
800G fabric each GPU is responsible for six transceiver ends. Not the switches,
not the storage — the transceivers.

### The one real design lever in this tier

| Optics choice | Optics MW |
|---|---:|
| Standard DSP-based 800G (14–16 W) | 9.12 |
| Linear-pluggable optics, LPO (6–8 W) | 4.26 |
| **Saving** | **4.87 MW — 30% of the whole tier** |

LPO removes the retiming DSP and cuts module power roughly 40–50%. On this
campus that is nearly 5 MW, comparable to a quarter of the entire cooling
plant. It carries real reach and interoperability constraints, so it is not a
free win — but it is the single largest discretionary lever anywhere in the
load model, and it belongs in the Design Decision Log rather than being
defaulted.

**Recommend `NETWORK_BASE_MW = 16.5`** (was 18.0 — close, and honestly the least
wrong constant in the file).

---

## 4. `NETWORK_GPU_FRAC` — the tier is flatter than modelled

The code adds `gpu_mw × 0.03` of load-following network power. At GPU = 200 MW
that is **6.0 MW that rises and falls with GPU load**.

It cannot. Break the tier into its two parts:

- **Optics (9.12 MW).** Laser bias and DSP run whenever the link is up,
  independent of traffic. **Zero variation.**
- **Switch ASICs (5.28 MW).** Modestly traffic-dependent, on the order of 10%
  idle-to-full. **≈0.53 MW of variation.**

```
Implied NETWORK_GPU_FRAC = 0.53 MW / 199.9 MW = 0.0026
Constant in code                              = 0.0300      ~11x too large
```

**The code puts 6.0 MW of load-following power into a tier that can physically
move about 0.5 MW.** That matters beyond bookkeeping: it wrongly assigns 5.5 MW
to the fast-slewing category, so it has been quietly inflating the fast fraction
in the opposite direction to the cooling-ratio error.

**Recommend `NETWORK_GPU_FRAC = 0.003`.** Setting it to zero would also be
defensible; 0.003 keeps the physically real ASIC term.

---

## 5. `FACILITY_BOP_MW` — right magnitude, wrong physics

### The building

| Space | m² |
|---|---:|
| White space @ 4.0 m²/rack | 5,632 |
| Support — CDU galleries, electrical rooms, network rooms (80%) | 4,506 |
| Admin / NOC / security | 2,000 |
| **Total conditioned** | **12,138 m² (130,648 ft²)** |

### BOP as the code's own comment defines it

| Item | kW |
|---|---:|
| White-space lighting @ 0.50 W/ft² | 30.3 |
| Support-space lighting @ 0.60 W/ft² | 29.1 |
| Admin lighting @ 0.80 W/ft² | 17.2 |
| Receptacles and misc @ 0.25 W/ft² | 32.7 |
| Security, access control, cameras, BMS | 80.0 |
| Admin HVAC | 60.0 |
| Exterior lighting, gatehouse | 40.0 |
| **Total** | **289.3 kW = 0.29 MW** |

**Against a coded 6.0 MW — roughly 21× too large.**

Deliberately excluded as **standby, not steady-state**: fire pumps, emergency
lighting on inverter, elevators. They belong in a diesel/UPS sizing calculation,
not in a continuous load tier. Putting a fire pump in a steady-state constant is
how a facility model quietly acquires load that only exists during a fire.

### But 6 MW of load does exist — it is just not BOP

The obvious question is whether the original 6.0 was simply invented. Probably
not. Run the electrical distribution chain:

```
unit substation 0.993 × MV stage 0.995 × cable/busway 0.997 = 0.9851
losses on ~237 MW of throughput                             = 3.59 MW
```

**`FACILITY_BOP_MW = 6.0` was standing in — unwittingly — for electrical
distribution losses.** Those are real, they are the right order of magnitude, and
they were being carried in approximately the right total. But three things are
wrong with carrying them as flat BOP:

1. **They are load-proportional, not flat.** Transformer load losses scale with
   the square of loading; only core losses are constant. Modelled as a flat
   6 MW they never move, when in reality several MW of them follow the GPU tier
   in real time — which puts them in the *fast* category.
2. **They sit at the wrong place on the one-line.** Distribution losses occur
   between the SMR bus and the rack, so they change what the generation must
   supply, not what the hall consumes.
3. **They are an A2.2 output, not an A1 constant.** Transformer count, %Z and
   loading come out of the unit substation sizing.

**Recommend:** `FACILITY_BOP_MW = 0.3`, and add a new
`DISTRIBUTION_LOSS_FRAC` term — provisionally 0.0151 — to be replaced by the
real number when A2.2 sizes the transformers.

---

## 6. Facility reconciliation, and a correction to A1.2

| Cooling referenced to | Facility total | Margin to 250 MW |
|---|---:|---:|
| IT only (as coded) | 240.3 MW | 3.9% |
| IT + network (physically correct) | 241.9 MW | 3.2% |

### An honest correction

**A1.2 reported the facility closing on 250 MW to 0.03%. That closure used the
unverified network (24.0 MW) and BOP (6.0 MW) constants — 30.0 MW of load that
A1.4 now derives at 20.4 MW.** The closure was partly coincidence, and reporting
it as a validation overstated it. Recording that here rather than leaving the
earlier claim standing.

The derived facility at 1,408 racks is **241.9 MW against a 250 MW nameplate —
an 8.1 MW, 3.2% margin.**

**Keep the margin; do not resize the campus to consume it.** A2 has not yet
derived UPS/BBU standby losses, and A2.2 will replace the provisional
distribution-loss term. A campus designed to 100.0% of its own nameplate has
nowhere to put either. 3–4% is where this should sit at the freeze.

### One thing for A1.5

Cooling is currently referenced to GPU load alone, but the ~15 MW of switches
and storage sit in the halls and generate heat like everything else — and being
air-cooled, they load the *expensive* residual-air path rather than the liquid
loop. **Cooling should be referenced to IT + network.** Worth 1.6 MW and, more
importantly, correct.

---

## 7. Recommended patch

```python
# --- Network / storage tier. Derived in Track A/A1_4_network_and_bop.md ------
# Out-of-rack scale-out fabric ONLY: 3,520 switch chassis + 608,256 optical
# transceivers + front-end + storage. In-rack NVLink, NICs and DPUs are
# already inside the rack PDU figure - do not add them here.
NETWORK_BASE_MW   = 16.5    # was 18.0 (undocumented). Optics are 55 % of this
                            # tier at 90 W/GPU; LPO optics would save 4.9 MW.
NETWORK_GPU_FRAC  = 0.003   # was 0.03 - ~11x too large. Optics do not vary
                            # with traffic at all; only switch ASICs do, by
                            # ~10 %, which is 0.5 MW not 6.0 MW.
FACILITY_BOP_MW   = 0.3     # was 6.0 - ~21x too large for "lighting, security,
                            # fire suppression, offices". Fire pumps and
                            # emergency lighting are STANDBY and excluded.
DISTRIBUTION_LOSS_FRAC = 0.0151   # NEW. What the old 6.0 MW was really standing
                            # in for. Provisional; A2.2 replaces it after
                            # transformer sizing. LOAD-PROPORTIONAL, applied
                            # between the SMR bus and the rack.
```

---

## 8. Design Decision Log entries

**Decision A1.4-a.** Fabric is a 3-tier non-blocking rail-optimized fat tree at
radix 144.
*Alternatives:* 2-tier (caps at 10,368 GPUs — insufficient); 3-tier with 2:1
taper at the top tier (saves ~350 switches and ~2 MW, at the cost of
cross-pod bandwidth for large-model training).
*Reason:* frontier training is bandwidth-bound across the full cluster; a taper
at the top tier is where collective performance degrades.
*Risk:* the taper option is the obvious cost reduction and will be raised by
anyone reviewing the CAPEX; the argument against it is a performance claim this
project has not measured.
*Revisit if:* Track D shows the fabric CAPEX dominating, or the workload
assumption moves toward inference.

**Decision A1.4-b — OPEN, do not default.** Standard DSP optics versus LPO.
*Impact:* **4.87 MW**, 30% of the network tier, ~2% of facility load.
*Reason to defer:* LPO reach and interoperability constraints are real and this
project has not scoped them.
*Action:* this is the largest single discretionary lever in the load model and
must be an explicit decision before the freeze, not an inherited default.

**Decision A1.4-c.** Split the old `FACILITY_BOP_MW` into true BOP (0.3 MW,
flat) and distribution losses (load-proportional, A2.2-owned).
*Reason:* the two have different magnitudes, different dynamics and different
locations on the one-line.
*Risk:* the provisional 1.51% loss figure is a placeholder; if A2.2 lands
materially higher the facility margin shrinks.

---

## 9. Open items

1. **Storage sizing is the weakest assumption in this document** (1 PB hot per
   1,000 GPUs). It survives only because storage is 8% of the tier — a 2× error
   moves the facility by 1.4 MW. Not worth more hours; worth saying out loud.
2. **Switch chassis power (1.5 kW)** is an assumption forced by ambiguous vendor
   data. If a clean optics-excluded figure appears, use it.
3. **`DISTRIBUTION_LOSS_FRAC` is provisional** → A2.2.
4. **Cooling should reference IT + network** → A1.5.
5. **LPO decision** → before the freeze.

**A1 is now fully derived.** Every constant in the load block has a derivation,
a citation or an explicit assumption class. A1.5 (tier collapse and the critical
load curve) is next, then A1.6 PUE check, A1.7 patch, A1.8 regression delta.

---

## Sources

- NVIDIA, *Quantum-X800 Q3400/Q3200 XDR InfiniBand Switch Systems User Manual* — Q3400-RA 144 × 800 Gb/s over 72 OSFP cages, 115.2 Tb/s, 4U, 8 PSUs; Q3200-RA 72 ports, 57.6 Tb/s.
- NVIDIA, *Quantum-X800 InfiniBand platform* — radix and topology basis.
- AscentOptics, *OSFP Power Consumption by Data Rate* — 800G OSFP DR8 14–16 W typical / 18 W max; 800G LPO 6–8 W typical; LPO reduces module power ~40–50% by removing the retiming DSP.
- FiberMall, *NVIDIA InfiniBand Switches: Quantum-2, Quantum-X800* — Quantum-2 ~800–1,200 W, Quantum-X800 ~1,200–1,800 W "depending on optics and traffic" (cited here as evidence that published figures are optics-population-ambiguous, not as a usable chassis number).
- U.S. DOE, *Best Practices Guide for Energy-Efficient Data Center Design* — facility benchmark context.
- ASHRAE/IES 90.1 lighting power density tables — office and computer-room LPD classes used as the upper bound on the lighting assumptions.
