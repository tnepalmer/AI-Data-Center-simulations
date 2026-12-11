# A2.10 — Facility Load Model (ZIP Composition)

**Track A · 2026-09-10 · decision A2.10-a · implemented, 16/16 regression, zero state leaks**

Raised by A4-c. The facility load model had never been chosen — it was ANDES's
default, and it was wrong for this load class.

---

## 1 · Objective

Decide how the AI data centre's load responds to terminal voltage in the
dynamic model, on a stated basis, and make the two simulation layers agree.

## 2 · What was wrong

```
ss.PQ.config  ->  p2p=0.0   p2i=0.0   p2z=1.0   q2q=0.0   q2i=0.0   q2z=1.0
```

**Every load in the facility was converted to constant impedance for the TDS,
by ANDES default, in every run of every sweep.** No decision was ever recorded
because none was ever made. It surfaced only while testing A4-c's premise.

Constant impedance is the behaviour of a resistor: power falls with V². An AI
data centre contains almost no such load. GPU racks and network gear sit behind
switch-mode PSUs with active PFC; the liquid-cooling plant runs on VFDs. All are
rectifier front ends, and all hold **power** as terminal voltage moves — drawing
*more* current as voltage falls. The opposite dependence.

**The two layers also disagreed.** The pandapower dispatch layer has been
constant power all along:

| Layer | Load model | |
|---|---|---|
| Dispatch (pandapower, 60 s) | `const_z_p_percent = 0`, `const_i_p_percent = 0` | **constant power** |
| ANDES (TDS) | `p2z = 1.0` | **constant impedance** |

Same facility, two models, opposite voltage dependence. This is the same
two-layer divergence family as A2.6/A2.8's feeder impedances.

## 3 · Basis

**NERC, *Dynamic Load Modeling Technical Reference Document* (Oct 2025).**
Power-electronic load is represented as **constant power down to Vd1 ≈ 0.70 pu**,
reducing linearly to zero between Vd1 and **Vd2 ≈ 0.50 pu**, at unity power
factor. The document states that constant-impedance representation
misrepresents inverter-based equipment during voltage disturbances. It also
characterises data centres as *"approximately 65–70 % power electronic or
constant power load, with most of the remainder small three-phase rooftop
air-conditioner compressor motors."*

**That 65–70 % figure does not apply to this facility**, and the difference
matters. It assumes air cooling with rooftop compressors. A1.3 establishes this
campus as direct-to-chip liquid cooled with VFD-driven pumps and adiabatic dry
coolers — the motor share is behind drives, so it is power-electronic too. Our
power-electronic fraction is materially higher than NERC's generic figure.

**NERC, *Data Center Load Modeling Technical Reference*.** Goes further and
prescribes **PERC1** — a voltage-exponent model with explicit cease and
reconnect logic — and states plainly that static ZIP models and simplified
electronic-load representations are inadequate for this load class.

**ITIC/CBEMA rev 2000.** 0.70 pu dropout knee; 1.2 pu upper limit.

## 4 · What this model can and cannot do

ANDES 1.10 has **no PERC1 and no voltage-exponent load**. It offers a ZIP mix.

So the honest implementation is the **constant-power segment of NERC's
characteristic**, valid above Vd1 = 0.70 pu, with the roll-off below 0.70 pu
carried separately — and only partially — by the existing undervoltage element
(`UV_TRIP_V_PU = 0.70`, `UV_TRIP_FRAC = 0.50`).

Those two thresholds coincide with NERC's Vd1 **by derivation, not by luck**:
both come from the ITIC dropout knee, which is also what A2.6 re-based
`UV_TRIP_T_S` against.

### Validity bound — this must travel with any result quoted from the model

> The ZIP representation is defensible **only while bus voltages stay above
> 0.70 pu.** Below that, NERC's characteristic is rolling off toward zero and a
> ZIP coefficient cannot represent it.

Measured across all 567 stored runs, minimum bus voltage after t = 10 s is
**0.9730 pu** (S4 Black Start). Every stored run sits comfortably inside the
valid region. A future scenario that drives a bus below 0.70 pu is **outside
this model's stated basis** and needs PERC1 or equivalent — not a different ZIP
coefficient.

`pq2z` is left at ANDES's default of 1. It converts to constant impedance only
when a bus leaves the PQ voltage limits — exactly where the constant-power
segment stops being valid anyway. It is a convergence guard, not a load-model
choice.

## 5 · Per-tier composition, and why one number is enough

ANDES's `PQ.config` is **model-wide, not per-device**, so one setting governs
every tier. That is acceptable here, and the arithmetic says why:

| Tier | S7 load | Share | Interface | Character |
|---|---|---|---|---|
| GPU | 211.4 MW | 84.6 % | switch-mode PSU, active PFC | constant power |
| Network | 17.13 MW | 6.9 % | switch-mode PSU | constant power |
| Cooling | 21.14 MW | 8.5 % | VFD (rectifier front end) | constant power |
| Facility BOP | 0.3 MW | **0.12 %** | mixed — LED drivers, receptacles | mixed |

**99.88 % of the island is power-electronic interfaced.** The only tier with
genuinely mixed character is 0.3 MW. A per-tier ZIP mix would differ from a
uniform one below the noise floor of every other assumption in this model, so
the model-wide setting is not a compromise here — it is the right resolution.

## 6 · Decision A2.10-a

**Selected: `LOAD_ZIP_P = (1.0, 0.0, 0.0)`, `LOAD_ZIP_Q = (1.0, 0.0, 0.0)` —
100 % constant power, both axes.**

| Alternative | Standing |
|---|---|
| Constant impedance (ANDES default) | **Rejected.** Contradicted by NERC; contradicts our own dispatch layer; wrong physics for rectifier load |
| Constant current | **Rejected.** No physical basis for this load class; an interpolation, not a model |
| NERC 65–70 % const-P + motor remainder | **Rejected for this facility.** That composition assumes rooftop compressors; ours are VFD-driven, hence also power-electronic |
| PERC1 / voltage-exponent | **Correct, and unavailable.** Not in ANDES 1.10. Recorded as the model's known ceiling |
| **100 % constant power** | **Selected**, with the > 0.70 pu validity bound stated |

**Revisit if:** a scenario drives any bus below 0.70 pu; the cooling
architecture changes to across-the-line motors; or the model moves to a
platform with PERC1.

## 7 · Measured impact

S7 SCRAM, relays off, no shed — the only thing varying is the load model:

| SMR | const-Z (old) | const-I | **const-P (A2.10)** | Δ nadir |
|---|---|---|---|---|
| NuScale | 58.7988 | — | **58.9614** | +0.163 |
| BWRX-300 | 59.1084 | — | **59.2135** | +0.105 |
| Natrium | 58.7466 | — | **58.8741** | +0.128 |

Isolated, single-machine, no shed: **Z 57.4008 ≤ I 57.5075 ≤ P 57.6135**,
spread **+0.2127 Hz**. ROCOF improves from −0.529 to −0.482 Hz/s on BWRX-300.

**The direction is not the naive one.** "Constant impedance is optimistic
because load sheds itself under sag" does not hold here: during these events
bus 8 sits slightly *above* 1.0 pu, so constant-impedance load runs *heavier*
than nominal, not lighter. The sign of the error follows the sign of the
voltage excursion. Anyone reading a nadir off this model needs to know that.

Magnitude is ~100–200 mHz on a 0.9–1.3 Hz excursion — **10–20 %**. Not enough to
overturn A4's rankings, easily enough to matter for a PRC-024 margin.

## 8 · Two defects found while implementing this

### (a) The eighth silent no-op — const-I shed

The `_apply_load_shed` helper written for A4-c an hour earlier split the shed
by `p2z` → shunt, `1 − p2z` → PQ, on the stated grounds that constant-current
load "has no clean ANDES handle" and differs from constant power "by under 3 %."
**Both halves were wrong.** Caught because a const-I run produced a nadir *worse
than both* const-Z and const-P — not physically possible.

| model | no-shed | shunt-shed | pq-shed |
|---|---|---|---|
| const-Z | 57.4008 | 59.1085 | **57.4003 — no-op** |
| const-I | 57.5075 | 59.1810 | **57.5071 — no-op** |
| const-P | 57.6135 | 59.2432 | 59.2135 |

`Ppf` is dead for **both** const-Z and const-I — ANDES freezes each into its
conversion at TDS init. The old split sent 100 % of a const-I shed into a dead
path. Not a 3 % error: a total no-op.

**Fixed:** only the `p2p` share may use the PQ handle; `p2i + p2z` goes to the
shunt, which acts under every mix. The residual approximation (the const-I share
applied as constant impedance, ~5 % error on that share at ≥ 0.95 pu) is
declared, and is currently exact because the shipped config has `p2i = 0`.

**The guard was extended from two ZIP corners to three.** Testing only const-Z
and const-P is what let this through.

### (b) Four regression checks were leaking state

`load_model_zip` passed alone and **failed in the suite with its nadir ordering
inverted**. Cause: any call to `sim.run_scenario(...)` pushes the chosen ESS and
fast-layer nameplates into `andes_v12`'s module globals and does not restore
them. Four checks did it — `storage_bidirectional`, `cb_grid_island`,
`breaker_falsification`, `thermal_replica` — leaking **SLOW 150.0 → 148.2 MW**
and **FAST 75.0 → 24.0 MW** into every check that ran afterwards. A 51 MW change
in fast storage moves every nadir by ~0.3 Hz.

**Eight checks have been reporting numbers taken against a storage fleet that is
not the design fleet.** All still passed — their thresholds were loose enough to
absorb it — but their reported figures were not comparable run-to-run, which is
most of what a regression log is for.

**Fixed at the single point of control:** `_sim_mod()` now wraps
`sim.run_scenario` once with a `pinned_storage()` context manager, so a new call
site cannot forget it. Wrapping the five existing call sites individually would
have worked today and been forgotten by the sixth.

**Backstop added:** the suite now snapshots every upper-case v12 tunable around
each check, restores it, and reports `[LEAK]` with a non-zero exit if anything
moved. It found (b)'s three additional checks within one run of being written.

## 9 · Falsification

`load_model_zip`, three assertions:

```
post-TDS.init p2p/p2i/p2z = (1.0, 0.0, 0.0)  (declared (1.0, 0.0, 0.0))
differs from ANDES default (0,0,1): True
nadir Z=57.4008 <= I=57.5075 <= P=57.6135  (spread +0.2127 Hz)
```

1. **Survives init.** The config is read back off a *fully initialised* system —
   `setup()`, `PFlow.run()`, `TDS.init()` — because ANDES recomputes conversions
   at init. That is the trap that ate `Ipmin` and `paux0`. A setting that does
   not survive would leave every run on const-Z while the source says otherwise.
2. **Actually chosen.** The composition must differ from ANDES's default, or
   A2.10 decided nothing.
3. **Monotonic and material.** Under a generation deficit the nadir must order
   Z ≤ I ≤ P, and the spread must exceed 0.05 Hz. This is the assertion that
   found §8(a) — a non-monotonic result means something is not responding to the
   setting.

## 10 · Project impact

* **Every ANDES-layer result moves** by ~100–200 mHz. A4's rankings are not
  expected to change; the S7 nadir margins improve slightly.
* **The two layers now agree** on load character for the first time.
* **The fifth sweep is now mandatory** — A2.9, A2.6-c and A2.10 are all
  stale-making. A4-c is not (it was landed bit-identical).
* **No load input moves. The W5 freeze is unaffected.**
* **New known ceiling recorded:** this model cannot represent load behaviour
  below 0.70 pu. That is a PERC1-class capability and a platform limitation, not
  a tuning gap.

## References

* NERC, *Dynamic Load Modeling Technical Reference Document*, Oct 2025 —
  https://www.nerc.com/globalassets/our-work/technical-reference-documents/20251012_trd_dynamic_load_modeling.pdf
* NERC, *Data Center Load Modeling Technical Reference* (PERC1) —
  https://www.nysrc.org/wp-content/uploads/2026/06/NYSRC-LLWG-5-Att.-4-NERC-Data-Center-Load-Modeling-Technical-Reference-1.pdf
* NERC Large Loads Action Plan FAQs —
  https://www.nerc.com/globalassets/initiatives/large-loads-action-plan/large-loads-faqs.pdf
* ITIC (CBEMA) Curve, rev 2000
* `A4_c_scram_shed_worst_case.md` — where this was found
* `A2_6_protection_recheck.md` — the 0.70 pu ITIC knee, same derivation
* `A1_3_cooling_load_derivation.md` — liquid-cooled, VFD-driven basis
