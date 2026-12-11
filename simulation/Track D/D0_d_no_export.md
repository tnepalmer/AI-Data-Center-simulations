# D0-d — The no-export grid connection, worked through (1 Oct 2026)

**Gate item D0-d (decision D-5).** Research: `research/D0d_no_export_research.md`. Every claim there carries a URL, a date and a class: [REG] regulatory text · [SEC] secondary · [ASSUME] · [DERIVED]. The cost figures here come from `trackd_model.py`.

## 1 · The enforcement device: relay settings (`derived`, to be agreed with the transmission owner)

| Layer | Function | Setting | Action |
|---|---|---|---|
| Control | The plant controller holds an **import setpoint**, using the battery as the actuator | **+10 MW import** (≈ 4 % of load), ±3 MW deadband | none: this is control, not protection |
| 32U / 32F | Minimum import | import **< 3 MW for 2.0 s** | alarm + runback (battery charges, reactor sets back). **No trip** |
| 32R stage 1 | Reverse power | export **> 1.5 MW for 2.0 s**, **blocked while POI voltage is outside 0.90–1.10 pu** | open the tie breaker. The campus islands; **the reactor does not trip** |
| 32R stage 2 | High-set reverse power | export **> 15 MW for 0.25 s**, no voltage block | open the tie breaker |

**Basis for the settings:**
- The only codified settings found are distribution-level rules (Illinois 466.75, PG&E Rule 21): **0.1 % of transformer rating** reverse-power pickup, **5 %** minimum import, delay **≤ 2 s**.
- At 138 kV with ~300 MVA, 0.1 % (0.3 MW) is at or below what protection-class CTs can resolve. Hence 1.5 MW.
- **Voltage supervision is required, not optional.** During a grid fault the campus load falls with V² while reactor output stays momentarily constant, so power at the tie can briefly reverse. ERCOT's new ride-through rule (NOGRR282, effective 1 Aug 2026) requires the campus to ride through exactly those dips. An unsupervised reverse-power element would trip the tie, and that would itself be a 250 MW load-loss event.
- **Still to check:** run the S8 fault case and S7a with POI active power traced, and set the stage-2 pickup and delay at twice the largest transient export seen.

## 2 · What D-5's rationale got wrong, and what it actually buys

**Correction (sourced).**
- **What FERC said.** The "no longer just and reasonable" finding is in **EL25-49-000, 193 FERC ¶ 61,217 (18 Dec 2025), paragraph 5**. It was sustained on rehearing on 18 Jun 2026 (EL25-49-002). It covers **PJM's behind-the-meter-generation rules only**. It is not a general FERC rule, and it does not apply in ERCOT.
- **Non-export does not get around it.** A campus that relies on the grid as backup during reactor outages is exactly the load the order targets. The order creates new services for that load: Interim Non-Firm, Firm Contract Demand and Non-Firm Contract Demand.

**Replacement text for D-5:**
> Non-export keeps the campus out of generator deliverability and export rules. Its backup import still needs transmission service: in PJM, NITS / FCD / NFCD under EL25-49; in ERCOT, a WLPUN withdrawal limit. **Firm backup of 250 MW costs firm service of about 250 MW.**

**What non-export does buy:**
- no export capacity rights;
- no deliverability study;
- a smaller network-upgrade exposure.

**What it does not buy:**
- **The generator is still studied as a generator.** ERCOT's WLPUN (PGRR145, approved by the PUCT 18 Jun 2026) needs generator model data and inclusion in the planning base case. PJM needs an interconnection request, which can be below nameplate and processed on an accelerated basis (FERC, 16 Apr 2026). **D-5's revisit condition is partly triggered.**
- **Firmness is not free.** Firm import of 250 MW costs **$0–17 M/yr in ERCOT** (zero if the 4CP intervals are avoided, up to $68.55/kW-yr if billed on the withdrawal limit). In PJM it costs **$49–74 M/yr** (NITS plus capacity at the auction cap). The model carries it as the `firm_service` line.

**Compliance checks:**
- **ERCOT UFLS delay** (closes D-6's open item): the 2008 ERCOT Operating Guides set relay delay **≤ 30 cycles** and total clearing **≤ 40 cycles**. Later Nodal-era records appear to carry the same wording; the current §2.6.1 text was not read. That is a **maximum with no minimum**, so the 6-cycle design basis complies.
- **NOGRR282 applies to this campus.** It is not exempt, because it was not energised or studied by 14 Nov 2025. Its continuous frequency band (58.8–61.2 Hz) contains the 59.3 Hz UFLS pickup. That supports running the campus UFLS in an **islanded-only setting group**.

## 3 · What a reactor trip with the tie closed does to the grid (`derived`)

**To the grid, a reactor trip with the tie closed looks like a 250 MW generator trip at the campus bus.**

- **Frequency is not the issue.** 250 MW ÷ ERCOT's 455 MW/0.1 Hz frequency-response obligation ≈ **0.055 Hz**; in the Eastern Interconnection about 0.027 Hz.
- **The binding issues are local voltage and thermal capacity.** The estimated voltage step is about 3.6 % at an assumed 3,000 MVA short-circuit level. N-1 thermal capacity for 250 MW of import needs two 138 kV paths.
- **Proposed D-5 addendum.** On a reactor trip, **the battery carries the load and ramps the import up at ≤ 25–50 MW/min**. That needs only **10–21 MWh** of energy and removes the voltage step. It also anticipates the ramp-rate limits that NERC's Level 3 alert on computational load (4 May 2026) asks planners to set.

## 4 · The reactor's headroom — the D0-d exit question

Under no-export, capacity above the 250 MW campus earns nothing. Cost of the reactor's fixed charges (capital at 8 % over 60 years, plus fixed O&M) carried by the MW above 250 (`derived`, P10–P90):

| Reactor | Headroom | Cost of headroom | What the headroom does |
|---|---|---|---|
| NuScale VOYGR-4 | 58 MW | **$77–88 M/yr** | It is the reason a module outage leaves the campus only **19 MW short** (one hall) instead of 77 MW. It cannot be removed: a 3-module plant (231 MWe) cannot carry the campus. |
| BWRX-300 | 50 MW | **$54–81 M/yr** | Nothing. A single unit is 0 or 300. |
| Natrium | 95 MW | **$109–145 M/yr** | Nothing at a constant load. Its 500 MWe salt-storage boost earns nothing either without export. |

**The three options:**
- **Load-follow.** The reactor runs at the campus load. It is technically routine for these designs, but you pay for the headroom above.
- **Absorb in storage.** **Rejected.** Without export, stored energy has nowhere to go; the battery fills and stops.
- **Grow the campus toward the reactor.** For NuScale, about +1.8 halls (~22,800 more GPUs). The extra GPUs are worth about **$390–450 M/yr** at the $2.25/GPU-h long-commitment price (load factor 0.875 to full use, `derived`). That is about 4.4–5.8× the headroom cost. But it needs **$1.6–3.0 B more CAPEX** (IT $0.9–2.1 B plus facility $0.67–0.90 B). And a module outage then leaves the campus 77 MW short, not 19 MW.

**Recommendation, written out in full for Nathan.** For this project, **load-follow** and carry the headroom cost explicitly. Track A's 250 MW campus is frozen, and growing it would reopen the load model and every sweep. For a real commercial project the numbers favour **growing the campus toward the reactor**, provided the customer accepts a larger shortfall during module outages. Logged as a revisit condition, not as the design.

The headroom cost is part of the gap between D2-a's nameplate and delivered LCOE columns. That gap also contains the campus load factor (below 1.0) and the difference in capacity-factor basis.
