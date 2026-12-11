# A2.1 — Campus Distribution Voltage Trade Study

**Track A · Deliverable A2, task A2.1** · **Date:** 2026-09-08 · **Status:** complete
**Model:** `Track A/a21_mv_voltage.py` (pure stdlib, reproduces every number here)
**Raw:** `A2_1_output.txt`

---

## Objective

Select the campus medium-voltage distribution level between the main substation
and the eight per-hall unit substations, and justify it on ampacity, voltage
regulation, losses, fault duty, switchgear availability and safety.

The answer is a **Design Decision Log entry** and it constrains A2.2 (unit
substation sizing), A2.3 (fault current) and A2.5 (busway).

---

## Assumptions

| # | Parameter | Value | Class |
|---|---|---:|---|
| C1 | Campus facility | 250.0 MW nameplate / 241.9 MW derived | Derived (A1.2, A4-b) |
| C2 | Halls | 8 × 24.99 MW IT | Derived (A1.2) |
| C3 | Hall block at the unit sub | **27.05 MW** (IT + 2.06 network) | Derived — A1.4 puts the switches *in* the halls |
| C4 | Cooling plant | 21.14 MW, central CDU galleries + dry-cooler field | Derived (A1.3) |
| C5 | Peaking factor | **×1.09** | Derived (A1.2) — AI peaks *above* nameplate |
| C6 | Power factor at the MV bus | 0.98 | **Assumption** |
| C7 | Longest feeder run / average | **600 m / 350 m** | **Assumption — the largest uncertainty here.** Swept below |
| C8 | Conductor | 1000 kcmil Cu, NL-EPR, 133 % IL, duct bank, three circuits | **Assumption** |
| C9 | GSU impedance | 8 % on 400 MVA | **Assumption** → swept |
| C10 | Utility contribution at the PCC | 500 MVA | **Assumption** → swept |
| C11 | Inverter fault contribution | 300 MVA (250 MW × 1.2 pu) | **Assumption** |

**Sourced constants** (full provenance at the end): cable R/X/OD from Southwire
SPEC 46302 (15 kV) and 46702 (35 kV) — same manufacturer, conductor and
compound, differing only in voltage class. Ampacity from **NEC Table
310.60(C)(77)**. Switchgear ratings from Eaton VacClad-W design guides
DG022001EN and CA022017EN, stated conformant to IEEE C37.20.2. Machine data
from `andes_v12.SMR_PARAMS` (Natrium, 383.3 MVA, x″d = 0.23 pu — the largest
machine, hence the bounding case).

---

## Analysis

### 1 · Two pieces of received wisdom that are wrong

Worth clearing before the trade, because both would have misdirected it.

**"35 kV cable derates against 15 kV."** It does not. NEC Table 310.60(C) bands
**5001–35,000 V as a single column** — 500/750/1000 kcmil copper carry
370/440/495 A in a three-circuit duct bank at either class. Confirmed
independently against Priority Wire's 15 kV MV-105 datasheet, which lists the
same 465/565/640 A for the single-circuit case. The real cable-level penalty for
35 kV class is **reactance (+12–16 %) and diameter (+18 %)**, not ampacity.

**"Higher voltage means bigger switchgear, so 34.5 kV saves floor space."**
Backwards. A 38 kV cubicle is 42 in × 124.4 in = **36.3 ft²**; a 15 kV cubicle
is 36 in × 96.25 in = **24.1 ft²** — the 38 kV cubicle is **51 % larger**, and
the arc-resistant version adds a 48-inch exhaust clearance above that drives
electrical-room ceiling height. 34.5 kV saves space only if it eliminates enough
cubicles to overcome a 51 % per-cubicle penalty.

### 2 · Per-hall feeder — 27.05 MW unit substation, 600 m, 1000 kcmil Cu

| Nominal kV | Feeder A | Circuits | A/circuit | Loss kW | V-drop % | Switchgear class |
|---:|---:|---:|---:|---:|---:|---|
| 4.16 | 4,176 | **9** | 464 | 217.4 | 0.965 | 5 kV |
| 13.80 | 1,259 | **3** | 420 | 59.3 | 0.263 | 15 kV |
| 24.94 | 697 | 2 | 348 | 27.2 | 0.125 | 38 kV |
| **34.50** | **504** | **2** | 252 | **14.2** | **0.065** | 38 kV |

Voltage drop is a non-issue at every candidate above 4.16 kV — even at 13.8 kV
it is 0.26 %, far inside any reasonable regulation budget. **Voltage drop does
not decide this study**, which is worth saying because it is the argument
usually reached for first.

### 3 · Campus MV feeder losses

Eight hall feeders plus the cooling plant, 350 m load-weighted average:

| Nominal kV | MV loss kW | % of campus | MWh/yr | $/yr at $50/MWh | Circuits |
|---:|---:|---:|---:|---:|---:|
| 4.16 | 1,114.1 | 0.461 % | 9,760 | $488,000 | 79 |
| 13.80 | 308.3 | 0.127 % | 2,700 | $135,000 | 26 |
| 24.94 | 136.7 | 0.057 % | 1,198 | $60,000 | 18 |
| **34.50** | **76.5** | **0.032 %** | **670** | **$34,000** | **17** |

34.5 kV over 13.8 kV saves **232 kW / 2,030 MWh/yr / ≈$101,000 a year** and
**9 fewer circuits**. Real, but it is 0.1 % of campus load — **an operating-cost
argument, not a design constraint.**

*Consistency check against A1:* these MV cable losses (76.5 kW at 34.5 kV) are a
small share of A1's derived **3.6 MW** total distribution loss, which is
dominated by transformers and the LV busway. The two figures are consistent —
A1's 3.6 MW is the whole chain, not the MV cable alone.

**Note the scaling law**, because published claims differ by 2.5× depending on
which one they use: at constant per-circuit current density you add circuits in
proportion to current, so loss scales as **1/V**, giving 34.5/13.8 = 2.5×. At
*equal installed copper* it scales as **1/V²**, giving 6.25×. The table above
uses the 1/V framing, which is what an engineer actually builds.

### 4 · Fault duty — this is what decides the study

Three-phase symmetrical short-circuit MVA at the campus MV bus, machine
subtransient plus GSU in parallel with the utility and the inverter fleet:

- **Grid-parallel: 2,050 MVA** · **Islanded: 1,550 MVA**

Against the maximum **standard** switchgear ratings — 15 kV metal-clad tops out
at **63 kA**, 38 kV metal-clad at **40 kA**:

| Nominal kV | Bus A | Bus limit | Buses needed | I_sc kA | Standard tier | Verdict |
|---:|---:|---:|---:|---:|---:|---|
| 4.16 | 38,591 | 4,000 | 10 | 284.5 | none | **infeasible** |
| 13.80 | 11,633 | 4,000 | 3 | **85.8** | **none** | **exceeds max standard rating** |
| 24.94 | 6,437 | 3,000 | 3 | 47.5 | none | **exceeds max standard rating** |
| **34.50** | **4,653** | 3,000 | **2** | **34.3** | **40 kA** | **OK** |

**A 345 MW synchronous machine on a 13.8 kV campus bus produces 85.8 kA of
available fault current against a 63 kA ceiling.** That is not a preference
between two workable options — it is a constraint that eliminates one of them.

#### Does that survive the assumptions?

| GSU %Z | Utility MVA | SC MVA | 13.8 kV | vs 63 kA | 34.5 kV | vs 40 kA |
|---:|---:|---:|---:|---|---:|---|
| 6 | 0 | 1,633 | 68.3 | OVER | 27.3 | OK |
| 6 | 500 | 2,133 | 89.2 | OVER | 35.7 | OK |
| 6 | 1,500 | 3,133 | 131.1 | OVER | 52.4 | OVER |
| 8 | 0 | 1,550 | 64.8 | OVER | 25.9 | OK |
| **8** | **500** | **2,050** | **85.8** | **OVER** | **34.3** | **OK** |
| 8 | 1,500 | 3,050 | 127.6 | OVER | 51.0 | OVER |
| 12 | 0 | 1,411 | 59.0 | OK | 23.6 | OK |
| 12 | 500 | 1,911 | 80.0 | OVER | 32.0 | OK |
| 12 | 1,500 | 2,911 | 121.8 | OVER | 48.7 | OVER |
| 20 | 0 | 1,209 | 50.6 | OK | 20.2 | OK |
| 20 | 500 | 1,709 | 71.5 | OVER | 28.6 | OK |
| 20 | 1,500 | 2,709 | 113.3 | OVER | 45.3 | OVER |

**13.8 kV is over the ceiling in 10 of 12 combinations**, and clears only when
the GSU impedance is 12 % or higher *and* the campus is islanded with zero
utility contribution — which is not the design case, because A4-a made the base
case **grid-parallel**. 34.5 kV clears in 8 of 12 and fails only against a very
strong (1,500 MVA) interconnection.

**Thresholds:** 13.8 kV needs SC ≤ **1,506 MVA**; 34.5 kV needs SC ≤ **2,390 MVA**.

#### The honest qualification

13.8 kV is not *impossible* — it is achievable with **current-limiting reactors,
a split bus, or high-impedance transformers.** All three are standard practice.
All three add series impedance, which worsens the voltage regulation and the
inverter stiffness this campus already cares about, and all three add cost and
components. The finding is that **13.8 kV at 250 MW with a 345 MW machine
requires deliberate fault-current mitigation, and 34.5 kV does not.**

### 5 · Arc flash — the strongest argument *against* the recommendation

**IEEE 1584-2018's validated range is 208 V to 15 kV.** 13.8 kV is inside it;
34.5 kV is not. Choosing 34.5 kV means:

- **No validated incident-energy model.** The Lee method is what remains, and
  IEEE 1584-2018 removed the language that previously referenced theoretical
  methods above 15 kV. It is what is left, not what is recommended, and it is
  acknowledged as very conservative at MV.
- **No NFPA 70E PPE table method** — that tops out at 15 kV. Every task needs an
  engineered incident-energy study.
- Conservative results drive higher PPE categories, which in practice drive you
  to arc-resistant gear plus remote racking plus remote operation.

This is a real, standards-based cost of the recommendation and it should be
stated in the design review rather than discovered there. It is also the reason
the recommendation below carries a mitigation.

---

## Alternatives and trade-offs

| | 4.16 kV | 13.8 kV | 24.94 kV | **34.5 kV** |
|---|---|---|---|---|
| Feeder circuits (campus) | 79 | 26 | 18 | **17** |
| MV losses | 1,114 kW | 308 kW | 137 kW | **77 kW** |
| Worst V-drop | 0.97 % | 0.26 % | 0.13 % | **0.065 %** |
| Fault duty vs standard gear | 284 kA — no | **86 kA — no** | 47 kA — no | **34 kA — yes** |
| Main buses needed | 10 | 3 | 3 | **2** |
| Switchgear ceiling | 4000 A / 63 kA | 4000 A / 63 kA | 2500 A / 40 kA | 2500 A / 40 kA |
| Cubicle footprint | 24.1 ft² | **24.1 ft²** | 36.3 ft² | 36.3 ft² |
| IEEE 1584 arc-flash model | **inside** | **inside** | outside | **outside** |
| Cable OD (1000 kcmil) | 1.91 in | **1.91 in** | 2.25 in | 2.25 in |
| Forward-compatible with MV→800 VDC | no | partial | partial | **yes** |

---

## Recommendation

**Adopt 34.5 kV for campus MV distribution.**

The deciding argument is **fault duty, not losses.** The loss and voltage-drop
advantages of 34.5 kV are real but small — ~$101k/yr and 0.2 percentage points
of regulation, neither of which would justify the change on its own. What
decides it is that **13.8 kV puts 86 kA on a bus whose best standard gear is
rated 63 kA**, and that this holds across almost the whole plausible range of
GSU and interconnection assumptions. 34.5 kV sits inside standard 38 kV
metal-clad ratings with the SMR, the utility and the inverter fleet all
contributing.

Two secondary reasons, both worth stating:

- **17 circuits versus 26**, and two main buses versus three. Fewer things to
  build, terminate, protect and maintain.
- **Forward compatibility.** NVIDIA's 800 VDC whitepaper describes MV→800 VDC
  direct conversion from *35 kV*, and Heron Power's SST blueprint is
  34.5 kV→800 VDC at 4.2 MW. If A2.4 goes toward MV-direct conversion, 34.5 kV
  is the voltage that architecture assumes. **Treat this as a tiebreaker, not a
  driver** — the ORNL survey documents demonstrated SSTs only at 6.6–13.2 kV and
  0.35–1 MW, so a 34.5 kV / 4.2 MW SST is beyond what is in the peer-reviewed
  record. Technically signalled, not commercially deployable.

### Mandatory mitigation, carried with the recommendation

Because 34.5 kV falls outside IEEE 1584-2018:

1. **Arc-resistant switchgear to IEEE C37.20.7 Type 2** at the MV level, with
   remote racking and remote operation. Budget the 48-inch exhaust clearance
   into electrical-room height at A2.2.
2. **An engineered incident-energy study** for every MV task, using the Lee
   method with its conservatism stated. No reliance on the NFPA 70E PPE tables.
3. **Keep the LV plane inside IEEE 1584.** Whatever A2.4 selects — 415 VAC or
   800 VDC — the LV work that technicians do daily stays inside the validated
   model. The 34.5 kV exposure is confined to a small number of switching
   operations by qualified staff.

### What would overturn this

- A utility interconnection stronger than **~1,500 MVA** at the PCC pushes even
  34.5 kV past 40 kA and forces current-limiting measures anyway — at which
  point the fault-duty argument weakens and the arc-flash argument for 13.8 kV
  gets a second hearing.
- A2.2 selecting a much smaller unit-substation block (say 12 MW, as Heron's
  blueprint assumes) would cut per-feeder current and make 13.8 kV comfortable
  on ampacity — but **not** on bus fault duty, which is set by the source, not
  the block size.
- A2.4 selecting facility-level 800 VDC rectification with a genuinely available
  MV-direct product would change the LV plane and should trigger a re-run of
  this model rather than an assumption that the answer holds.

---

## Project impact

- **A2.2** — unit substations are 34.5 kV primary. Standard padmount/unit-sub
  primaries are 15 kV-class (12470Y, 13200GrdY, 13800Y); 34.5 kV primary is a
  higher-BIL, longer-lead-time, ~10–20 % more expensive transformer. Confirm
  availability and lead time before this is locked. Electrical-room height must
  carry the 38 kV arc-resistant exhaust clearance, which also bears on
  **inherited item 1** (indoor vs outdoor — outdoor pads make the clearance and
  the 3.6 MW of electrical-room heat both go away).
- **A2.3** — the fault-duty numbers here are a **sizing screen, not a study**.
  A2.3 owns the real sequence-network analysis, and it needs the real feeder and
  transformer impedances from A2.2. Inherited item 3 (impedances 18×
  understated) blocks it.
- **A2.5** — busway sizing follows the unit-sub secondary, which A2.4 sets.
- **The ANDES model** currently runs every bus at 110 kV as a placeholder. With
  34.5 kV selected, A2.2/A2.3 supply real per-unit impedances and the 9-bus
  model should be re-based. That closes inherited item 3.

---

## Next engineering step

**A2.2 — unit substation sizing**, and it carries two of the six inherited
items. Specifically: confirm 34.5 kV primary transformer availability and lead
time; make the indoor/outdoor decision (item 1); and produce real transformer
and feeder impedances so A2.3 can replace this screen with a study (item 3).

---

## Design Decision Log — A2.1-a

| | |
|---|---|
| **Decision** | Campus MV distribution at **34.5 kV**, per-hall unit substations, two main bus sections. |
| **Alternatives** | 4.16 kV (rejected — 284 kA, 79 circuits, absurd at this scale). 13.8 kV (rejected — **86 kA against a 63 kA ceiling**). 24.94 kV (rejected — 47.5 kA against a 40 kA ceiling; no better than 34.5 kV on any axis). |
| **Key assumptions** | Natrium 383.3 MVA at x″d = 0.23; GSU 8 % on 400 MVA; utility 500 MVA at the PCC; 600 m longest feeder; 27.05 MW hall block; PF 0.98. |
| **Reason selected** | Fault duty. 13.8 kV exceeds the maximum standard 15 kV metal-clad rating in 10 of 12 assumption combinations, including every grid-parallel case — and grid-parallel is the base case per A4-a. 34.5 kV sits inside standard 38 kV ratings. Losses (−232 kW), circuits (17 vs 26) and buses (2 vs 3) all favour it secondarily. |
| **Risks** | (1) 34.5 kV is **outside IEEE 1584-2018**, so no validated arc-flash model and no NFPA 70E PPE table method — mitigated by arc-resistant gear, remote operation, and keeping the LV plane inside the model. (2) 38 kV cubicles are 51 % larger in floor area and need 48 in of exhaust clearance. (3) 34.5 kV primary transformers cost ~10–20 % more and have longer lead times. (4) The fault-duty figure is a screen on assumed impedances, not a study. |
| **Revisit if** | The utility interconnection at the PCC exceeds ~1,500 MVA; A2.3's real study moves SC MVA materially; A2.4 adopts a facility-level MV-direct 800 VDC product; or A2.2 selects a materially different block size. |

---

## Sources

**Cable** — Southwire SPEC 46302 (1/C Cu, 15 kV, 220 mil NL-EPR, 133 % IL) and
SPEC 46702 (same, 35 kV, 420 mil): R identical at 0.019 Ω/kft for 1000 kcmil,
X 0.034 (15 kV) vs 0.038 (35 kV) Ω/kft, duct ampacity identical.
Prysmian EmPowr Link 15–35 kV for OD (1.905 in vs 2.245 in at 1000 kcmil).
Priority Wire 15 kV MV-105 as an independent ampacity cross-check.

**Ampacity** — NEC Table 310.60(C)(77), 2017 ed., three single conductors per
duct, Detail 2 (three circuits): 370/440/495 A for 500/750/1000 kcmil Cu at
90 °C in the 5001–35,000 V column. *Obtained via a secondary reproduction
(CalcWare); verify against NFPA 70 before the final package.*

**Switchgear** — Eaton VacClad-W design guides DG022001EN (5–15 kV: 4000 A,
25/40/50/63 kA, 95 kV BIL, 36 × 96.25 in) and CA022017EN (38 kV: 1200/2000/2500 A
breaker, 3000 A main bus, 16/21/25/31.5/40 kA, 150 kV BIL, 42 × 124.36 in),
stated conformant to IEEE C37.20.2. Arc-resistant variants CA022007EN /
DG022006EN, IEEE C37.20.7 Type 2/2B, 0.5 s. *Manufacturer guides, not the
standards themselves — ANSI C37.06 and IEEE C37.20.2 are paywalled and should be
pulled through the ASU IEEE Xplore subscription before the final package.*

**Arc flash** — IEEE 1584-2018 scope (208 V–15 kV) per IEEE SA; the removal of
above-15 kV guidance and the PPE-table ceiling per Jim Phillips, *NFPA 70E and
Arc-Flash Calculations Above 15 kV* (Brainfiller, 2026-02-03). NFPA 70E
Art. 130.5 does not mandate a method, only that the assessment be performed.

**MV-direct architecture** — NVIDIA, *800 VDC Architecture for Next-Generation
AI Infrastructure* (35 kV→800 VDC, five 3.5 MW MV rectifiers, Fig. 11 p.16);
Heron Power, *A Blueprint for 800 VDC* (34.5 kV→800 VDC SST, 4.2 MW, four per
12 MW hall block); ORNL, Lee et al., *Toward Next-Generation AI Data Centers*,
arXiv 2606.25095 (demonstrated SSTs at 6.6–13.2 kV, 0.35–1 MW — the gap that
makes 34.5 kV SSTs a forward bet rather than a present option).

**Machine and campus** — `andes_v12.SMR_PARAMS`, `GENROU_DEFAULTS`;
`Track A/A1_LOAD_MODEL.md` Rev 1.0.

### A note on one figure the research flagged

A literature search could not independently source the **142 kW/rack** figure
and found 130 kW+ as the nearest published value. That is a search artefact, not
a gap: A1.1 derives 142 kW line by line and cross-checks it against **HPE
QuickSpecs (142 kW GB300 nominal, 155 kW peak)** and NVIDIA's NVL72 reference
architecture. The A1.1 provenance stands; recorded here so the question is not
re-opened later.

### What is NOT sourced — cost

**No credible published cost dataset exists** for 15 kV vs 38 kV metal-clad
switchgear, installed MV cable by voltage class, or transformer $/kVA by primary
voltage. A systematic search returned only distributor and contractor blog
figures. **This trade study therefore makes no quantitative cost claim**, and
the recommendation does not rest on one. The single quantified voltage-class
premium found anywhere — ~10–20 % for higher-BIL transformers — is a lone
unverified vendor assertion and is carried only as a risk note.

**To close this properly:** request budgetary quotes from Eaton, Siemens or ABB
(students can usually obtain these), or chase the **MISO 2024 Transmission Cost
Estimation Guide**, which is a genuinely citable primary cost source and may
cover distribution-class equipment. Lead time may matter more than price at this
point in the market — 40–80 weeks is being quoted for MV switchgear.
