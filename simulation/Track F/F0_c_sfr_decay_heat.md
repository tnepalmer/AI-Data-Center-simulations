# F0-c — SFR Decay Heat: the Curve, and the Cost of Removing It

**Closes O-18 (the decay-heat curve is an LWR curve) and O-17 (decay-heat removal is a parasitic load).**
Literature session, 25-26 Sep 2026. No model file was touched and no run was executed — a 648-run sweep was
in progress in this folder for the duration of this work.

---

## 1 · Result in one paragraph

**O-18 closes, and it closes in the direction that strengthens `A-W5-i` rather than threatening it.** An
SFR-specific decay-heat curve *was* found — peer-reviewed, three independent code systems, for a
3600 MWt sodium fast reactor — and it sits **at or slightly below** the LWR curve now implemented across
the whole 1 min – 72 h range. Separately, and more importantly, **Argonne's own SFR safety-analysis code
states that no fast-reactor extension to the ANS decay-heat standard exists and that the light-water
standard is used in its place** — so the substitution `A-W5-i` made is not a shortcut, it is what the US
reference SFR transient code does. **O-17 closes as negligible for the adequacy layer, but not for the
reason originally guessed:** Natrium has *two* residual-heat paths, and the one that is always operating
and safety-credited (**RAC**) is fully passive with no powered components, while the active path
(**IAC**, blowers plus intermediate sodium pumps) is the *normal shutdown cooling system for outages* —
convenience, not necessity. The parasitic load is therefore legitimately zero in the limit, and bounded
at **~0.15–0.5 MWe** if IAC is credited instead. **The one thing that could not be sourced is salt-loop
freeze protection for Natrium specifically**, and that gap is real: trace heating is a *design
requirement* in TerraPower's own principal design criteria, and its magnitude is unpublished.

> **The decisive number is not the 90× margin.** To reach the 125 MWe minimum stable turbine load, decay
> heat would have to be **36.2 % of rated thermal power** (304.3 MWt of 840 MWt). Decay heat never
> exceeds ~7 % even at the instant of trip, on *any* curve, for *any* reactor type. `A-W5-i` is therefore
> **structurally** safe against curve error, not merely numerically safe. No plausible — or implausible —
> revision of the decay-heat curve can overturn it.

---

## 2 · Method

Two questions, pursued separately:

1. **O-18.** Find decay heat as a fraction of rated thermal power vs time after shutdown, 1 min to 72 h,
   for a sodium fast reactor, from a citable source. Compare against the Way–Wigner / DOE-Handbook LWR
   curve pinned to 0.4 %-at-1-day that `A-W5-i` used.
2. **O-17.** Establish whether Natrium's decay-heat removal path is active or passive, and if active,
   bound its electrical demand. Separately establish whether the nitrate-salt loop requires circulation
   or freeze protection during a multi-day outage.

Search targets, in the order they paid off: ANL fast-reactor code documentation; peer-reviewed SFR
decay-heat characterisation; the NRC ADAMS record for the Natrium construction permit application and
TerraPower's docketed topical reports; ANL/NRC technical letter reports on non-LWR passive cooling; the
PFBR safety analysis report; Sandia CSP molten-salt literature. Citations were followed to the primary
document in every case — no figure below rests on trade press.

**Arithmetic basis, used throughout.** Natrium **840 MWt / 345 MWe**, hence a thermal-to-electric
conversion of **eta = 345/840 = 0.4107** — the same factor `A-W5-i` used. Minimum stable turbine load
**125 MWe** (25 % of the 500 MWe boost rating). Both are carried forward unchanged from `A-W5-i`; this
note does not re-open them.

---

## 3 · O-18 — is there an SFR decay-heat curve?

### 3.1 The governing finding — there is no fast-reactor decay-heat standard — `sourced`

Argonne's **SAS4A/SASSYS-1**, the US reference code for SFR transient and safety analysis, documents its
decay-heat model as follows (verbatim):

> "The American Nuclear Society (ANS) has published a standard for decay heat power in light water
> reactors. **For over 25 years, an extension to the standard has been planned to address fast reactor
> fuel cycles.** In the absence of any such extension, **the standard for light-water reactors is used**."

The code offers user-supplied curves as the escape hatch, and implements the ANS standard as 23-term
exponentials per fissioning isotope (U-235, Pu-239, U-238, Pu-241) with the total weighted by each
isotope's fractional fission power.

**This reframes O-18 entirely.** The objection as written was "an LWR curve has been substituted for a
fast reactor and nobody checked whether that is safe." The answer is that **the substitution is the
documented state of practice in fast-reactor safety analysis**, made deliberately by the national
laboratory that owns the code, because the fast-reactor standard has been pending for a quarter-century
and does not exist. The project is not doing something unusual; it is doing what ANL does. This does not
make the substitution *correct* — it makes it **defensible and citable**, which is the standard this
project holds itself to.

> `unsourceable`, and now positively established as such: **there is no ANS-5.1 equivalent for fast
> reactors.** The nearest thing is the Japanese **JAERI-M 91-034** recommended values, identified in the
> ESFR literature below as "the only one applicable to fast reactors." Its tabulated values could not be
> retrieved — the OSTI and OECD-NEA hosts refuse automated retrieval from this environment (`robots.txt`
> denial; the same class of block recorded in F0-a §6). **This is the one tractable follow-up that would
> upgrade §3.2 from one curve to two.**

### 3.2 The one quantitative SFR curve found — `sourced`, with figure-read points

**Jiménez-Carrascosa, A.; García-Herranz, N.; Krepel, J.; Margulis, M.; Davies, U.; Shwageraus, E.;
Fridman, E.; Gregg, R., "Decay heat characterization for the European Sodium Fast Reactor,"
*ASME Journal of Nuclear Engineering and Radiation Science*, 8(1), 011319, 2022.
DOI 10.1115/1.4051798.**

This is the strongest source in the note: peer-reviewed, and the decay heat is computed three times over
by independent code systems and nuclear data libraries — **Serpent** (Monte Carlo, JEFF-3.1.1), **SCALE**
(KENO-VI + ORIGEN, ENDF/B-VII.1) and **WIMS-FISPIN** (deterministic, JEF-2.2) — agreeing to within 1.8 %
short-term and 3.5 % mid-term. That inter-code spread is the honest uncertainty band on the curve.

| Item | Value |
|---|---|
| Reactor | European Sodium Fast Reactor (ESFR), **3600 MWt** |
| Core | 216 inner + 288 outer fuel assemblies, two enrichment zones |
| Fuel | MOX, **~18 % Pu** both zones |
| State analysed | End of equilibrium cycle, 362-day cycle at full power |
| Time range | shutdown to 30 days |

Quoted directly: *"During the first few s, the decay heat is about **6 %** of the core thermal power and
it decreases along the cooling time. One hour after shutdown, **1.3 %** of the thermal power is still
being generated."* At 30 days, **~0.17 %**.

**The paper presents the 1-day and 3-day region graphically rather than in a table**, so those two points
are **`derived` (figure-read)** from its normalised total-decay-heat figures, and are reported as bands:

| Cooling time | ESFR decay heat, % of 3600 MWt | Provenance |
|---|---|---|
| first few s | ~6 % | `sourced` (quoted) |
| ~60 s | ~5.5 % | `derived` — figure-read |
| 3600 s (1 h) | **1.3 %** | `sourced` (quoted) |
| 10 000 s | ~0.8 % | `derived` — figure-read |
| 86 400 s (24 h) | **0.30 – 0.40 %**, midpoint 0.35 % | `derived` — figure-read |
| 259 200 s (72 h) | **0.20 – 0.25 %**, midpoint 0.22 % | `derived` — figure-read |
| 30 d | ~0.17 % | `sourced` (quoted) |

**The physical mechanism behind the shape, which matters for the 72 h point.** The paper attributes
short-term decay heat (<10 s) to 675 fission products with half-lives under an hour — I-134, Tc-104,
Cs-138, La-140, I-132, I-135 — and the multi-day region to Rh-106, Pr-144, Zr-95, Ru-103, Nb-95. Crucially
it reports that the **actinide share rises from 7 % at shutdown to 20 % at 30 days, with Np-239 the
critical contributor from 10 s to 2 days.** That is the reason the SFR curve is *flatter in the tail* than
the LWR curve: the fission-product term is slightly smaller, but the actinide term — Np-239 from U-238
capture, which the task framing supposed absent — is *present and growing*. A fast-spectrum core with a
depleted-uranium matrix still breeds Np-239.

> **Correction to a premise in the O-18 framing.** The task described the SFR case as having "no
> significant U-238 capture chain the same way." The ESFR data contradicts that: Np-239 is named as the
> critical decay-heat contributor from 10 s to 2 days — i.e. across most of the window that matters here.
> The U-238 capture chain is not absent in an SFR; it is a leading term.

### 3.3 Independent engineering cross-check — DHR system sizing across the SFR fleet — `sourced`

A decay-heat removal system's rated capacity is a hard lower bound on the designer's own decay-heat
estimate at the time that system must carry the core alone. From **ANL/NSE-21/3**, Lisowski et al., *An
Overview of Non-LWR Vessel Cooling Systems for Passive Decay Heat Removal*, Argonne National Laboratory,
May 2021 (NRC ADAMS ML21139A048):

| Reactor | System | Capacity, % of rated thermal |
|---|---|---|
| **PRISM** (GE-Hitachi, 840 MWt / 311 MWe) | RVACS | **0.7 %** |
| SAFR | RVACS | 0.6 % |
| Phénix | RVACS (water variant) | 0.4 % (0.7 % variant) |
| CLEAR-I | RVACS | 0.2 % |

And from the **PFBR Preliminary Safety Analysis Report** (Indira Gandhi Centre for Atomic Research,
1250 MWt / 500 MWe): four safety-grade loops at **~8 MWt each at 803 K hot pool**, i.e. **~32 MWt total
= 2.56 % of rated thermal**, with natural circulation on both the sodium and air sides.

**Read against the curve, these are consistent.** A 0.7 %-capacity RVACS on an 840 MWt PRISM is 5.9 MWt —
which the ESFR curve passes through somewhere between 1 h (1.3 %) and 24 h (0.35 %). PRISM's design
therefore implies decay heat below 0.7 % within hours, exactly as both curves say. Nothing in the fleet
sizing record suggests SFR decay heat is *larger* than the LWR curve predicts; the capacities are, if
anything, tighter than an LWR-based designer would choose.

### 3.4 The "LWR curve" is already not a U-235 curve — `sourced`

One further reason the substitution is milder than it looks. **NRC Information Notice 96-39** (5 July 1996,
Office of Nuclear Reactor Regulation, *sensitivity of decay heat estimates using the ANS 5.1 standard*)
records a real vendor decay-heat input with the fractional fission-product power attributed as
**0.487 from U-235, 0.443 from Pu-239, 0.069 from U-238**.

**A high-burnup LWR core already gets ~44 % of its fissions from Pu-239.** The LWR decay-heat curve is
thus not a pure-U-235 curve being misapplied to a plutonium core — it is already a roughly half-Pu-239
curve. The isotopic gap between "LWR curve" and "SFR curve" is materially narrower than the O-18 framing
assumed, which is precisely why §3.2 finds the two curves within a few tenths of a percent of each other.

That same notice carries a useful warning in the other direction: option choices *within* ANS 5.1 moved a
2-hour decay-heat estimate from **20.70 to 26.13 MWt** — a **26 % spread** from modelling options alone,
on one fixed reactor. **Any decay-heat figure this project quotes should be understood to carry an
uncertainty of order ±25 %, independent of the LWR-vs-SFR question.** That is larger than the LWR/SFR
difference found here.

---

## 4 · The comparison — LWR curve as implemented vs SFR curve

Natrium 840 MWt, eta = 0.4107, minimum stable turbine load 125 MWe.

| Time after trip | LWR % (implemented) | LWR MWt | LWR MWe-equiv | SFR % (ESFR) | SFR MWt | SFR MWe-equiv | Delta MWe | Direction |
|---|---|---|---|---|---|---|---|---|
| instant of trip | 7.0 % | 58.80 | **24.15** | — | — | — | — | (the value `A-W5-i` removed) |
| **1 min** | 6.5 % | 54.60 | 22.43 | ~5.5 % | 46.20 | **18.98** | **−3.45** | SFR **lower** — LWR conservative |
| **1 h** | 1.5 % | 12.60 | 5.17 | **1.3 %** | 10.92 | **4.48** | **−0.69** | SFR **lower** — LWR conservative |
| **24 h** | 0.4 % | 3.36 | **1.38** | ~0.35 % | 2.94 | **1.21** | **−0.17** | SFR **lower** — LWR conservative |
| **72 h** | 0.2 % | 1.68 | 0.69 | ~0.22 % | 1.85 | **0.76** | **+0.07** | SFR **marginally higher** |

Bands on the two figure-read points, carried explicitly:

| Time | SFR band, % | MWt | MWe-equiv | vs LWR point |
|---|---|---|---|---|
| 24 h | 0.30 – 0.40 % | 2.52 – 3.36 | **1.03 – 1.38** | LWR 1.38 sits at the **top** of the band |
| 72 h | 0.20 – 0.25 % | 1.68 – 2.10 | **0.69 – 0.86** | LWR 0.69 sits at the **bottom** of the band |

**The honest reading, including the part that is not convenient.** The substitution is **conservative at
1 min, 1 h and 24 h** — the LWR curve over-predicts decay heat by 3.45, 0.69 and 0.17 MWe-equivalent
respectively. It is **mildly anti-conservative at 72 h**, under-predicting by ~0.07 MWe-equivalent
(0.17 MWe at the top of the band). **The direction of error is therefore not uniform**, and any claim that
the LWR substitution is "conservative" must be stated for the sub-24 h window only. The mechanism is the
one identified in §3.2: the SFR tail is flatter because the actinide fraction grows.

Magnitude of the worst anti-conservatism: **0.17 MWe against a 250 MW campus** — 0.07 % of load, and
0.14 % of the 125 MWe threshold it is being compared to. It is not a material quantity anywhere in this
project.

---

## 5 · Does the `A-W5-i` conclusion survive?

**Yes — and the survival does not depend on which curve is used, or on the accuracy of either.**

The `A-W5-i` claim is that post-scram decay heat cannot be credited as a sustained electrical source
because it is ~90× below the minimum stable turbine load. Substituting the SFR curve:

| Curve | Decay heat at 24 h | Margin to 125 MWe |
|---|---|---|
| LWR (implemented) | 1.38 MWe-equiv | **90.6× below** |
| SFR (ESFR) | 1.21 MWe-equiv | **103.5× below** |

The SFR curve makes the conclusion **stronger**, widening the margin from 90.6× to 103.5×.

**The structural argument, which is the one to put in a design review.** Invert the question: what decay
heat *would* be needed to reach minimum stable turbine load?

```
required thermal power  = 125 MWe / 0.4107        = 304.3 MWt
as a fraction of rating = 304.3 / 840             = 0.3623  =  36.2 % of rated thermal power
```

**36.2 % of rated thermal power.** Decay heat at the *instant of trip* is ~7 % on every curve for every
reactor type — a factor of 5.2 short — and falls monotonically from there. **There is no decay-heat curve,
sourced or invented, LWR or fast-spectrum, that reaches minimum stable turbine load at any time after
shutdown.** The conclusion is immune to curve error by roughly two orders of magnitude, against a
literature spread (§3.4) of ±25 %.

> **`A-W5-i` stands, and O-18 is no longer a caveat on it.** The `0.0 MW` sustained credit is correct on
> the SFR curve, on the LWR curve, and on any curve bounded by the physics of fission-product decay.
> Quantitative decay-heat *magnitudes* quoted from the model remain LWR-curve values and should be
> labelled as such — §4 now gives the SFR correction for the four canonical times if a figure needs it.

---

## 6 · O-17 — the decay-heat removal parasitic load

### 6.1 What Natrium actually uses — `sourced`, primary, two independent documents

**TerraPower topical report NAT-9390 Rev. 0, *Design Basis Accident Methodology for In-Vessel Events
without Radiological Release*, 22 July 2024 (NRC ADAMS ML24206A102)** describes two residual-heat paths:

**Reactor Air Cooling (RAC)** — verbatim: *"removes decay heat using natural circulation of air around the
exterior of the Guard Vessel"*; it *"does not have any dampers"*; and — the sentence that closes O-17 —
**"The RAC is always operating and requires no power, people, or control action to perform its
function."**

**Intermediate Air Cooling (IAC)** — *"Forced flow heat removal via IAC serves as the normal shutdown
cooling system for outages"*, two trains, one per primary heat exchanger. Active operation uses **"air
blowers and the Intermediate Sodium Pumps (ISPs)."** It *"can also operate in a passive flow mode"*,
initiated by a **fail-open electromagnetic damper** — i.e. loss of power *opens* the damper and the train
reverts to natural circulation. Failure direction is toward cooling.

Corroborated independently by the **US NRC Advisory Committee on Reactor Safeguards, *Report on the Safety
Aspects of the Construction Permit Application for a TerraPower Natrium Reactor at the Kemmerer Power
Station*, 16 November 2025 (ADAMS ML25311A150)**, which describes IAC as providing *"means that are active
or passive"* and RAC as providing *"passive means of removing decay heat"*, both relying on *"natural
circulation of sodium coolant and air"*, and states that the design **"does not credit electrical power or
operator intervention to achieve a safe shutdown."**

And anticipated in advance by **ANL/NSE-21/3** (§3.3), which recorded that Natrium's detailed plans were
not public but that *"it is anticipated that the base decay heat removal will be similar to the GE-PRISM
RVACS"* — a passive, no-moving-parts, natural-circulation air path requiring *"no operator action or
external power."* That anticipation is now confirmed by the vendor's own docketed document.

### 6.2 Verdict on O-17 — `sourced`: the safety-credited path is passive

**The adequacy layer's omission of a decay-heat-removal parasitic load is defensible, because the path
that is always operating and safety-credited draws no electrical power at all.** RAC is not a standby
system that must be started; it is a permanent thermal short-circuit from the guard vessel to atmosphere
that cannot be switched off. In an islanded or grid-loss scenario — exactly what S7 models — decay heat
reaches the ultimate heat sink with **zero** electrical demand.

This is a *stronger* closure than "negligible." O-17 hypothesised that removal costs pump and blower power
during the modelled outage. It does not have to.

### 6.3 If IAC is credited instead — `derived` bound

IAC is the *preferred* outage path because it cools faster, and a real operator would run it. Its load is
not published. Bounding it from the heat it must move — first-principles fan work, stated as a bound and
not a figure:

```
Air mass flow to reject Q at delta-T:   m = Q / (cp * dT),  cp = 1.005 kJ/kg-K
Volumetric flow at ~1.15 kg/m3:         V = m / rho
Blower shaft power:                     P = V * dp / eta_fan

At 24 h, Q = 2.94 MWt (SFR curve, §4):
  dT = 40 K -> m =  73 kg/s, V =  64 m3/s -> P = 147 kW @ 1.5 kPa, 294 kW @ 3.0 kPa  (eta = 0.65)
  dT = 25 K -> m = 117 kg/s, V = 102 m3/s -> P = 235 kW @ 1.5 kPa, 470 kW @ 3.0 kPa

At 1 h, Q = 10.92 MWt:
  dT = 40 K -> P = 545 kW @ 1.5 kPa, 1090 kW @ 3.0 kPa
  dT = 25 K -> P = 872 kW @ 1.5 kPa, 1744 kW @ 3.0 kPa
```

Add the intermediate sodium pumps. At decay-heat flow these run far below rated duty; fan/pump affinity
puts shaft power at the cube of flow fraction, so an ISP at ~5 % of rated flow draws a small fraction of
rated power — but electromagnetic pumps have poor part-load efficiency and a practical floor, so the term
is not dismissible by affinity alone. **It is unpublished for Natrium.**

> **Bound carried forward: IAC air-side blower duty is of order 0.15–0.5 MWe at 24 h and 0.5–1.7 MWe at
> 1 h, two trains, plus an unquantified ISP term.** Provenance `derived` from a sourced decay-heat load
> and assumed fan parameters (delta-T 25–40 K, static 1.5–3.0 kPa, efficiency 0.65) — **`assumed`
> conventions, not vendor data.** Against a 250 MW campus this is 0.06–0.2 % of load. **It does not need
> to enter the adequacy layer, because §6.2 establishes it is not required at all.** If it is ever
> credited, it must be entered as a load, never as a reason to raise the decay-heat credit.

### 6.4 The salt loop and freeze protection — `unsourceable` for Natrium, and this is the real gap

This is the half of O-17 that **does not close.**

What is established:

- **The salt loop is not safety-related.** From **TerraPower topical report NATD-LIC-RPRT-0002 Rev. 1,
  *Principal Design Criteria for the Natrium Advanced Reactor*, 10 April 2024 (ADAMS ML24101A362)**: heat
  crosses sodium-salt heat exchangers into the molten salt loop that *"carries heat off the nuclear island
  to the energy island"*, and the safety case rests on nuclear-island barriers. Salt freezing is an
  **economic and availability** failure mode, not a nuclear-safety one — which is also why it is *less*
  documented, not more.
- **Freeze protection is an explicit design requirement.** Same document, **PDC 72**: *"Heating systems
  shall be provided for safety-significant systems and components that contain or could be required to
  contain sodium,"* with controls maintaining *"temperature distribution and rate of change of
  temperature ... within design limits."* Sodium freezes at 98 degC; nitrate salts at **>200 degC** per
  **Ho, C. K. & Ambrosini, A., "Thermal Energy Storage Technologies," Ch. 12, Sandia National
  Laboratories Energy Storage Handbook**, which states plainly that molten salt *"requires expensive trace
  heating to maintain all components at temperatures well above the freezing point,"* and that *"if the
  salt freezes, flow can be blocked, and thawing must occur before operation can begin."*
- **Plant ratings, for context:** 338 MWe steady state, up to 500 MWe for limited durations
  (NATD-LIC-RPRT-0002).

What could not be established, after direct search of TerraPower's public material and its docketed
topical reports:

1. **The electrical rating of Natrium's trace-heating and freeze-protection system.** Not published.
2. **Whether the salt loop requires forced circulation during a multi-day outage**, or can be held static
   and hot. Not published.
3. **Tank and piping heat-loss rates for the Natrium tank pair**, from which a make-up duty could be
   derived. Not published. TerraPower's public storage material gives no salt type, tank temperatures,
   inventory or MWh rating; it states only *"10 times more storage capacity than the biggest lithium ion
   battery storage project"* and a 150 %-of-nominal boost. The CSP literature was searched as a proxy and
   the accessible freeze-recovery paper reports quantities (cable lengths, recovery times of 100–300 days
   from a full-field freeze) that **do not transfer** to a two-tank nuclear-coupled system and would be
   misleading if imported. **No proxy number is carried.**

> **Consequence, stated rather than filled.** There is a **non-zero, unquantified** electrical load
> associated with keeping sodium and salt above freezing, it is a **continuous** load that does not
> decay with the decay-heat curve, and it is **larger during an outage than at power** because the heat
> source that normally keeps the loop hot has been removed. **Its direction of error on the adequacy
> layer is the same as everything else in this note: results are optimistic by this amount.** It is
> almost certainly small against 250 MW — trace heating is a hundreds-of-kW class load on industrial
> salt systems, not a tens-of-MW class load — but **that is a judgement, not a sourced figure, and it is
> not entered into any model on the strength of this note.**
>
> **One mitigating observation, offered as engineering judgement and not as a result:** decay heat is
> itself a multi-MWt heat source for days after trip, and the IAC path already moves it through the
> intermediate sodium circuit. A design that routes decay heat toward freeze protection rather than
> rejecting all of it to atmosphere would cover much of the salt make-up duty thermally, with no
> electrical load. **Whether Natrium does this is unpublished.** It is a good question to put to
> TerraPower, and a legitimate item for the project's own design work under Track F.

---

## 7 · Exit assessment

| Item | State | Basis |
|---|---|---|
| **O-18** | **CLOSED.** An SFR curve exists and is at or below the LWR curve over 1 min – 24 h, marginally above at 72 h by 0.07 MWe-equiv. `A-W5-i` survives on either curve, and survives structurally: reaching minimum turbine load needs 36.2 % of rated thermal power against a ~7 % physical ceiling. | ESFR paper `sourced` (1 h, 30 d) + `derived` figure-read (1 min, 24 h, 72 h); ANL SAS4A statement `sourced`; fleet DHR sizing `sourced` |
| **O-18 residual** | **No fast-reactor decay-heat standard exists** — positively established, not merely unfound. JAERI-M 91-034 identified as the only FBR-applicable standard; its values not retrieved (host blocks automated retrieval). | `unsourceable`, with the reason named |
| **O-17 (removal path)** | **CLOSED as negligible — zero, not small.** RAC is always operating, passive, no dampers, and requires no power, people or control action. ACRS records that the design credits no electrical power for safe shutdown. | NAT-9390 `sourced`; ACRS report `sourced`; ANL/NSE-21/3 `sourced` |
| **O-17 (active path, if credited)** | **BOUNDED.** IAC = blowers + intermediate sodium pumps, the normal outage cooling system. Air-side duty ~0.15–0.5 MWe at 24 h; ISP term unquantified. Not required, so not entered. | `derived` from sourced heat load + `assumed` fan parameters |
| **O-17 (salt freeze protection)** | **OPEN — `unsourceable` for Natrium.** Trace heating is a stated design requirement (PDC 72) with no published rating. Continuous, non-decaying, larger during outage. Adequacy results optimistic by an unquantified amount. | PDC 72 `sourced`; magnitude not published |

**Both items close as scoped. One new open item is created and must not be lost:** salt/sodium freeze
protection as an un-modelled continuous parasitic load. It replaces O-17's original (and incorrect)
concern about pump and blower power, which §6.2 disposes of.

---

## 8 · Sources, with provenance

| # | Source | Used for | Class |
|---|---|---|---|
| 1 | **Argonne National Laboratory, SAS4A/SASSYS-1 documentation, §4.4 Decay Heat** (ANL/NSE-SAS). https://sas-doc.nse.anl.gov/latest/Part02/Ch04/decay-heat.html | No ANS fast-reactor extension exists; LWR standard used in SFR safety analysis; 23-term per-isotope formulation | `sourced` — primary, verbatim |
| 2 | **Jiménez-Carrascosa et al., "Decay heat characterization for the European Sodium Fast Reactor," ASME J. Nucl. Eng. Radiat. Sci. 8(1):011319, 2022,** DOI 10.1115/1.4051798 (open copy: hzdr.de/publications/PublDoc-17140.pdf) | The SFR decay-heat curve; 6 % early, 1.3 % at 1 h, 0.17 % at 30 d; actinide and Np-239 mechanism; three-code cross-validation | `sourced` (quoted points) / `derived` (figure-read points) — **best source in this note** |
| 3 | **TerraPower NAT-9390 Rev. 0, "Design Basis Accident Methodology for In-Vessel Events without Radiological Release," 22 Jul 2024,** NRC ADAMS ML24206A102 | RAC always operating, no power/people/control action; IAC = blowers + ISPs, normal outage cooling; fail-open EM damper | `sourced` — primary vendor, docketed. **Vendor design claim, not operating experience** |
| 4 | **US NRC ACRS, "Report on the Safety Aspects of the Construction Permit Application for a TerraPower Natrium Reactor at the Kemmerer Power Station," 16 Nov 2025,** ADAMS ML25311A150 | IAC active-or-passive, RAC passive; design credits no electrical power or operator action for safe shutdown; open validation items | `sourced` — primary regulator |
| 5 | **Lisowski et al., ANL/NSE-21/3, "An Overview of Non-LWR Vessel Cooling Systems for Passive Decay Heat Removal," ANL, May 2021,** ADAMS ML21139A048 | RVACS/DRACS mechanisms; fleet DHR capacities (PRISM 0.7 %, SAFR 0.6 %, Phénix 0.4–0.7 %, CLEAR-I 0.2 %); no AC/DC power needed; Natrium expected PRISM-like | `sourced` — primary national lab |
| 6 | **TerraPower NATD-LIC-RPRT-0002 Rev. 1, "Principal Design Criteria for the Natrium Advanced Reactor," 10 Apr 2024,** ADAMS ML24101A362 | PDC 72 heating systems requirement; PDC 34 residual heat removal; nuclear/energy island split; salt loop non-safety; 338 MWe steady / 500 MWe boost | `sourced` — primary vendor, docketed |
| 7 | **US NRC Information Notice 96-39, "Sensitivity of decay heat estimates using the ANS 5.1 standard," 5 Jul 1996** | LWR fission split already 0.487 U-235 / 0.443 Pu-239 / 0.069 U-238; ±26 % option-driven spread at 2 h | `sourced` — primary regulator |
| 8 | **PFBR Preliminary Safety Analysis Report, Ch. 1, IGCAR** (fissilematerials.org/library/igcar04.pdf) | 1250 MWt/500 MWe; SGDHR 4 loops x ~8 MWt natural circulation both sides; pony motors 4 h in SBO | `sourced` — primary, different design lineage |
| 9 | **Ho, C. K. & Ambrosini, A., "Thermal Energy Storage Technologies," Ch. 12, Sandia National Laboratories Energy Storage Handbook** | Nitrate salts freeze >200 degC; trace heating required on all components; freeze blocks flow | `sourced` — DOE lab, generic not Natrium |
| 10 | **Way–Wigner / DOE Fundamentals Handbook LWR curve** (as already cited in F2-c §2.10) | The implemented curve being tested | `sourced` — carried from `A-W5-i`, unchanged |

**Not retrievable from this environment, and named so the gap is auditable:** OECD-NEA *Decay Heat in
Fast Power Reactors* (NEACRP-A-1981-0466), the IAEA-IWGFR specialists' meeting on evaluation of decay
heat, OSTI-hosted JAERI reports including the JAERI-M 91-034 recommended values, and the ASME/T&F
full-text of source 2. All refused automated retrieval (`robots.txt` denial or 402/403), the same class of
environmental block recorded in **F0-a §6** — not an absence of literature. **A human with library access
can close the JAERI-M 91-034 gap in one sitting.**

---

## 9 · What remains unsourced, and the consequence of each

| Gap | Class | Consequence |
|---|---|---|
| **Natrium-specific decay-heat curve** | `unsourceable` | None material. No decay-heat curve of any kind can reach minimum turbine load (§5). The ESFR curve is a 3600 MWt MOX SFR, not an 840 MWt Natrium core with its own burnup and fuel form; using it is a **cross-design substitution**, better than a cross-*spectrum* one but still a substitution. Any Natrium decay-heat number quoted is an SFR-class estimate, never a Natrium figure. |
| **JAERI-M 91-034 tabulated FBR values** | `unsourceable` (host-blocked) | The SFR curve rests on **one** peer-reviewed study. A second independent standard would convert §3.2 from a single source to a corroborated range. Does not affect `A-W5-i`. |
| **24 h and 72 h SFR points are figure-read** | `derived` | ±0.05 percentage-point reading error = ±0.17 MWe-equiv. Immaterial at a 103× margin; **material if anyone ever quotes these as sourced figures.** They are not sourced. |
| **Natrium salt/sodium trace-heating electrical rating** | `unsourceable` | **The live gap.** A continuous, non-decaying parasitic load, largest exactly during a multi-day outage, absent from the adequacy layer. Direction: results **optimistic**. Magnitude judged small (hundreds of kW class) but not sourced. |
| **Whether the salt loop needs forced circulation when shut down** | `unsourceable` | If it does, add a pump load to the item above. If it does not, the item is trace heating alone. Unresolved. |
| **IAC intermediate sodium pump power at decay-heat flow** | `unsourceable` | Only matters if IAC is credited, which §6.2 shows is unnecessary. Bounded above by full-flow ISP rating, itself unpublished. |
| **All Natrium figures are vendor design claims** | stated | **No SMR has operated.** Sources 3, 4 and 6 are docketed design claims and a regulator's review of them — not operating experience. RAC's "requires no power, people, or control action" is a design assertion the ACRS has flagged for further validation (natural-circulation flow models, vessel-gap heat transfer, air-passage blockage). Consistent with F0-a §4.5. |

---

## 10 · Next engineering step

1. **Nothing in the model changes.** `DECAY_HEAT_FRAC = 0.07`, the ANDES `scram_cap`, and the `0.0 MW`
   sustained credit from `A-W5-i` all stand. O-18 is removed as a caveat on `A-W5-i` rather than acted on.
2. **Retire O-18 and the removal-path half of O-17** in the outstanding-items table, citing this note.
3. **Open a replacement item — freeze-protection parasitic load** (salt and sodium trace heating, and
   possible salt circulation, during a multi-day outage). Unquantified, continuous, optimistic direction.
   It should appear wherever adequacy results are reported, alongside the F0-a §5.3 mode-3 caveat.
4. **If a decay-heat magnitude is ever published from this project**, quote the §4 table with its
   provenance column, not a single number — and carry the ±25 % ANS-option spread from §3.4.
5. **Optional, high value, one sitting:** retrieve JAERI-M 91-034 through a university library to
   corroborate §3.2 with a second independent fast-reactor source.
