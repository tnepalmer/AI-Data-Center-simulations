# D1 — CAPEX: unit costs, the model, architecture C's interim, and what dominates (1 Oct 2026, corrected 14 Oct 2026)

> **Audit 14 Oct 2026** (`D_audit_20261014.md`). Corrected here: BWRX-300's low capital cost (site systems), the SB 6 charge (security, not a fee), architecture C's interim (scram hours only), and NuScale's campus-dark hours (25.6 h/yr, not 105). **BWRX-300 is no longer the cheapest CAPEX; architecture C is now cheaper than A in PJM for all three reactors.**

> **15 Oct 2026 — decision A1.9 (Nathan, recorded in `Track A/A1_9_gpu_tier_rack_basis.md`) applied.** The GPU tier is the 199.9 MW rack count, so the full-campus facility load is **237.29 MW, not 249.97**, and `RECTIFIER_EFF` is 1.0. That withdraws the audit's 0.945 factor: the checkpoint is 58.7 MW on both layers and the shed is **141.2 MW**. Every figure below is from `trackd_model.py` re-run on that basis. CAPEX barely moves (it is priced on IT MW); **$/MWh rises about $11–13**, because the same fixed costs are spread over 5 % fewer MWh. Post-audit / pre-A1.9 outputs: `../archives_pre_audit_20261014/Track D/post_audit_pre_A19/`.

**Gate items D1-a, D1-b, D1-c and D1-d.**

| File | What it is |
|---|---|
| `trackd_model.py` | the model |
| `trackd_export.py` | builds the outputs below |
| `trackd_model.xlsx` | workbook, 15 sheets |
| `trackd_results.json` | raw results |
| `D1a_unit_cost_database.csv` | 124 rows: 79 sourced, 41 derived, 4 assumed |
| `research/D1a_costs_*.md` | URLs, dates and the arithmetic behind every row |

## How to read the ranges

- **P10–P90:** Monte Carlo over 4,000 draws, with every input independent and uniform across its low–high range. The independent and uniform shapes are **assumptions**.
- **Stack-low / stack-high:** every input set to its low (or high) end at once. **This is not a guaranteed envelope:** some inputs lower cost at their high end (load factor), and some outputs are differences (the net cost of C). So stack ranges can fall *inside* P10–P90. Quote P10–P90.
- **Mid:** every input at its midpoint.
- **Dollars:** mixed source years, mostly 2024–2026 nominal, **not escalated to a common year**. The research notes explain why: CPI understates power-equipment inflation (EIA raised simple-cycle turbine costs about 40 % in AEO2026).
- **IT equipment is excluded** from every total and shown separately.

## D1-a — the unit-cost database: what matters in it

| Line | Range used | Class | Note |
|---|---|---|---|
| NuScale VOYGR | $14,000–17,000 /kWe, overnight | assumed | The cancelled Utah plant's $20,130 /kWe (= $9.3 B / 462 MWe) **includes financing**. Charging that at an 8 % capital recovery factor would count financing twice, so the model uses the overnight band (review fix, 1 Oct). **No post-2023 NuScale cost is public.** |
| BWRX-300 | $14,000–19,000 /kWe | derived | **OPG Darlington, verified:** C$20.9 B for 4 units; unit 1 C$7.7 B, of which C$1.6 B is shared site systems. Later units are about **43 % cheaper** per unit, because the shared systems are paid once. **This campus has one unit, so it pays its own site systems:** low = follow-on unit C$4.4 B + C$1.6 B = C$6.0 B ÷ 300 MWe × FX 0.70. (Audit, 14 Oct: the old low of $10,300 used the follow-on unit without its site. If site systems scale with unit count the low would be ~$11,200; that is a sensitivity, not the basis.) |
| Natrium | $11,600–17,400 /kWe | derived / assumed | $4 B ÷ 345 MWe, plus a +50 % first-of-a-kind (FOAK) allowance. |
| Grid-forming inverter (PCS) | $176–288 /kW + $0–100 /kW grid-forming premium | sourced | |
| Battery DC block | $175–241 /kWh | derived | US tariffs push this toward the high end. |
| Flywheel | $392–600 /kW | derived / sourced | |
| Data-center build, excl. IT and land | $15–20 M /MW IT | sourced (secondary) | AI-optimised liquid-cooled build. |
| 138 kV substation | $14.4–25.8 M | sourced | |
| SB 6 (ERCOT) | $100 k study fee + $50 k/MW **security** | sourced | PUCT 58481, adopted 18 Sep 2026: the $50 k/MW is refundable security (20 % back at energisation, the rest on billing milestones), so only its carrying cost (1–4 years at 8 %) is a cost. It was charged as a $12.5 M fee before the audit. |
| Network upgrades | PJM $86–296 /kW; ERCOT $0–120 /kW (assumed) | derived / assumed | |
| Solid-state shed system | $2–18 M | **assumed placeholder** | Needs vendor quotes. |

## D1-b — CAPEX, architecture A (grid-tied), IT excluded

| Reactor | ERCOT total, P10–P90 | $ /MW of IT | $ /rack | $ /GPU |
|---|---|---|---|---|
| **NuScale VOYGR-4** | **$8.0–9.1 B** (mid 8.5) | $40–45 M | $5.7–6.4 M | **$79–90 k** |
| BWRX-300 | $8.0–9.4 B (mid 8.7) | $40–47 M | $5.7–6.7 M | $79–93 k |
| Natrium | $7.9–9.6 B (mid 8.8) | $39–48 M | $5.6–6.8 M | $78–95 k |

- **PJM is about $0.05 B higher in every row.** Its network upgrades cost more, though its rural land near an existing nuclear plant also costs more.
- **Stack-low to stack-high for NuScale:** $7.4–9.7 B.
- **NuScale is now the lowest mid in both regions.** Before the audit BWRX-300 was, at $8.2 B, only because its low end left out the site systems.

**Where the NuScale mid ($8.5 B) goes:**

| Line | $ M | Share |
|---|---:|---:|
| Reactor | 4,774 | 56 % |
| Data-center facility | 3,498 | 41 % |
| Battery energy | 99 | — |
| Inverter (PCS) | 78 | — |
| 138 kV tie (incl. SB 6) | 49 | — |
| Flywheel | 21 | — |
| Shed system | 9 | — |
| Land (89 acres, rural Texas) | 1 | — |

**Everything Tracks C and F designed is about 3 % of the total:** inverter, battery, flywheel, fast shed and tie together, $256 M.

**IT for scale (not in the totals):** 1,408 NVL72 racks cost **$3.9–4.8 B (GB200) or $7.0–9.2 B (GB300)**. The power plant and building cost about as much as the GPUs they serve.

**Conservative by construction.** The data-center benchmark includes conventional UPS and diesel gensets that this design replaces with the flywheel, battery and reactor. No credit is taken, because no source splits them out.

**A finding about the scope of earlier work.** Track C's 275 MW inverter (D-1) is **$48–107 M**, about 1 % of CAPEX. (Re-checked 15 Oct on the A1.9 basis — 237.29 MW island, 58.7 MW checkpoint on a 199.9 MW GPU bus: **275 MW passes at +58.0 mHz against ±22.0**; 250 MW is uncallable at +1.8 ± 24.8; 300 MW +108.5. The audit's interim +24.9 mHz figure was on the withdrawn 0.945 basis.) The decision between 250 and 275 MW was worth $4–10 M (25 MW × $176–388 /kW). The live CAPEX questions are the reactor's $/kWe, which no vendor publishes, and the AI-building benchmark.

## D1-c — architecture C, the island-first interim

C has A's end state, so the nominal CAPEX is identical. **C pays for the 138 kV tie later and pays no firm service until it arrives. In return it carries the islanded dark hours through the interim.**

| Case | Tie paid later (present value) | Firm service not paid | GPU time lost in the interim | **Net cost of C vs A** |
|---|---:|---:|---:|---:|
| **F1 point: NuScale, PJM, 10 months, $2.25 /GPU-h** | $4.9 M | $45.1 M | $4.1 M (**19 dark h**: site-wide scrams only) | **−$45.9 M: C is cheaper** |
| BWRX-300 or Natrium, same terms | $4.9 M | $45.1 M | $17.0 M (79 dark h: scrams only, no refuelling falls in the interim) | **−$33.0 M: C is cheaper** |
| NuScale, PJM, 0–24 months, all inputs ranged (P10–P90) | | | | **−$82.9 M to −$9.1 M** |
| NuScale, ERCOT, 0–24 months (P10–P90) | | | | −$4.9 M to +$16.2 M |
| BWRX-300 or Natrium, PJM (P10–P90) | | | | −$36.5 M to +$30.5 M |
| BWRX-300 or Natrium, ERCOT (P10–P90) | | | | +$7.4 M to +$112.1 M |

**Corrected 14 Oct.** The single units were charged 465 dark h/yr through the interim, which includes 360 h of refuelling that cannot fall inside it (first refuelling is 18–24 months after criticality). NuScale was charged the per-unit 105 h/yr instead of its site-wide 25.6 h/yr. Before the fix the table read −$35.7 M (NuScale) and **+$22.3 M** (single units).

**Reading.** C pays off in PJM because firm transmission and capacity there cost $195–295 /kW-yr. In ERCOT that charge can be close to zero: C is roughly break-even with NuScale and costs money with a single-unit reactor. **C in PJM now pays for every reactor at the F1 point, and for NuScale across its whole P10–P90 range.** NuScale is still the strongest pairing for C; it is no longer the only one.

**Assumption to check.** In PJM, architecture A would sit on Interim NITS during these months. The model charges Interim NITS like firm service. If Interim NITS turns out cheaper, C's advantage shrinks.

## D1-d — what dominates the uncertainty

![CAPEX tornado](trackd_tornado_capex.png)

Swings for NuScale, A, ERCOT, each input moved across its range with the others at mid:

| Input | Swing in total CAPEX |
|---|---|
| **Data-center build $/MW** | **$1.0 B** ($8.0–9.0 B) |
| **Reactor $/kWe** | **$0.92 B** ($8.1–9.0 B) |
| Battery energy (MWh) | $0.11 B |
| Battery $/kWh, PCS $/kW, network upgrades, grid-forming premium | about $0.03 B each |

On the all-in $/MWh (tornado in the workbook and `trackd_tornado_allin.png`), the order is: **campus load factor** ($257–302), then **reactor $/kWe** ($257–298), then reactor fixed O&M ($269–286). The overnight-basis correction narrowed the reactor's range enough that the building now swings CAPEX as much as the reactor does.

**Two of the three expected candidates did not dominate:**
- **Battery $/kWh:** about $0.03 B of swing.
- **The value of lost GPU time:** it is not even in the top 12 for architecture A, because the tie catches nearly every reactor outage (0.5 dark h/yr for NuScale in ERCOT). **It dominates only when islanded** (D2-d).

## Revisit conditions

- A published post-2023 NuScale cost, or any VOYGR-4 quote.
- Vendor quotes for the 34.5 kV unit substations and the shed system. Both are currently placeholders or single-source.
- Any change that moves the data-center benchmark: rack platform, liquid-cooling scope, or site.
