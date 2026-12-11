# D2 — What the campus's power costs, and what the alternative costs (1 Oct 2026, corrected 14 Oct 2026)

> **Audit 14 Oct 2026** (`D_audit_20261014.md`). Every figure below is from the corrected model. What moved: BWRX-300's low capital cost now includes its own site systems ($10,300 → $14,000/kWe); NuScale's campus-dark hours are 25.6 h/yr, not 105; the SB 6 $50k/MW is a refundable security, not a fee; the nameplate column uses vendor capacity factors. **BWRX-300 is no longer the cheapest reactor; NuScale is, in both regions.**

> **15 Oct 2026 — decision A1.9 (Nathan, recorded in `Track A/A1_9_gpu_tier_rack_basis.md`) applied.** The GPU tier is the 199.9 MW rack count, so the full-campus facility load is **237.29 MW, not 249.97**, and `RECTIFIER_EFF` is 1.0. That withdraws the audit's 0.945 factor: the checkpoint is 58.7 MW on both layers and the shed is **141.2 MW**. Every figure below is from `trackd_model.py` re-run on that basis. CAPEX barely moves (it is priced on IT MW); **$/MWh rises about $11–13**, because the same fixed costs are spread over 5 % fewer MWh. Post-audit / pre-A1.9 outputs: `../archives_pre_audit_20261014/Track D/post_audit_pre_A19/`.

**Gate items D2-a, D2-b, D2-c and D2-d.**

- Model: `trackd_model.py`, with results in the workbook `trackd_model.xlsx`.
- Comparator research: `research/D2b_grid_ppa_research.md`, with every component sourced and the conversions shown.
- Ranges are P10–P90 unless stated.

**Policy inputs (chosen numbers, not results):**
- **8 % discount rate, 60-year reactor life, 30-year gas life.** This is the F1 basis. Sensitivity runs at 6 % and 10 %.
- **Campus load factor 0.80–0.95** (`assumed`).

## D2-a — the reactor's levelised cost, two ways

| Reactor | **Nameplate LCOE** (vendor capacity factor — NuScale 95 %, Natrium 90 %, BWRX-300 93 % assumed — as if every MWh were sold) | **Delivered LCOE** (over the MWh the campus actually uses, no export) | Delivered at 6 % | Delivered at 10 % |
|---|---|---|---|---|
| NuScale VOYGR-4 | $172–197 /MWh | **$232–280** | $187–225 | $279–337 |
| BWRX-300 | $179–218 | **$243–310** | $196–248 | $293–374 |
| Natrium | $175–224 | **$257–341** | $211–277 | $305–407 |

**Two things drive this table:**
- **The nameplate column matches outside estimates.** Lazard (Jul 2026) puts unsubsidised new nuclear at $175–255 /MWh.
- **NuScale is on an overnight-cost basis** ($14,000–17,000 /kWe). Its all-in $20,130 includes financing, which the 8 % capital charge already covers (review fix, 1 Oct).
- **BWRX-300 carries its own site systems** ($14,000–19,000 /kWe). The old $10,300 low end was a Darlington follow-on unit that shares C$1.6 B of site systems with unit 1; a one-unit campus cannot share them (audit, 14 Oct).
- **The delivered column is what the no-export decision (D-5) costs.** The ratio between the two columns is 1.32–1.70. It comes from the reactor's MW above 250 (D0-d §4) plus the campus load factor below 1.0. Natrium suffers most, because 345 MWe is 38 % more than the campus needs.

## D2-b — the honest comparator (research summary)

| Market | **G: grid supply at market** | **N: grid wires + firm 24/7 nuclear PPA** | Time to power, new 250 MW load |
|---|---|---|---|
| ERCOT (North / Oncor) | **$47–94 /MWh** | **$88–144** | 3–5 years (2 at a substation with spare capacity) |
| PJM (Dominion) | **$80–130** | **$94–161** | 4–7 years |
| MISO South (Entergy Louisiana) | **$54–97** | **$77–147** | 2–5 years (thin evidence) |

**How solid these numbers are:**
- **No nuclear PPA price has ever been disclosed.** Every Case N figure is an analyst estimate or derived from public deal terms:
  - Talen–Amazon implies **$83–93**.
  - Constellation guides **$80–88**.
  - Crane is estimated at **$98–115**.
- **The comparator includes its own large-load costs:** the 4CP / NITS transmission charges, PJM capacity at the auction cap ($13–21 /MWh), the SB 6 fee, and the Dominion GS-5 collateral.

## The result the whole track was built to produce

| Architecture A, energy only | ERCOT | PJM |
|---|---|---|
| NuScale all-in campus power | **$253–304 /MWh** (mid 277) | $281–336 |
| BWRX-300 | $255–321 (mid 286) | $283–352 |
| Natrium | $268–349 (mid 308) | $297–380 |

**"All-in" means:**
- the reactor's capital, O&M and fuel;
- battery capital, O&M and capacity-fade replacement;
- flywheel and shed system;
- the tie, plus firm backup service and the energy imported during outages.

**Where the money goes.** Reactor capital is $212 of NuScale's $277 mid (ERCOT). Battery, flywheel and shed come to about **$16 /MWh**; with the grid-tie lines (tie, firm service, imports) it is **$23 /MWh** in ERCOT and **$52 /MWh** in PJM, where firm service is expensive.

**On cost alone, the on-site reactor loses to every comparator: by 2.2–7.4× against grid supply, and by 1.7–4.0× against a firm nuclear PPA.** Basis, stated once: the full P10–P90 envelope, all three reactors, each region against its own comparator (lowest on-site P10 ÷ highest comparator, to highest on-site P90 ÷ lowest comparator). The earlier 2.1–6.2× / 1.4–3.4× mixed mid and P10 ends (audit, 14 Oct).

- **The premium over a nuclear PPA:** NuScale in ERCOT costs **$198–393 M/yr** more than Case N, on 1.8 TWh a year.
- **The same premium per GPU-hour** (427 GPU-h per MWh). *Basis:* 427 is all 101,376 GPUs on the 237.29 MW full-campus load (D-3 used 405 on 250 MW); at the 0.80–0.95 average load the true figure is 450–534, so these per-GPU-hour costs are 5–25 % high, i.e. conservative:

| Supply | Power cost per GPU-hour |
|---|---|
| On-site reactor | **$0.59–0.89** |
| Grid at market | $0.11–0.30 |
| Nuclear PPA | $0.18–0.38 |

- **Against the price of GPU time** ($2.25–10.50 per GPU-hour), the premium over a nuclear PPA is **$0.21–0.71 per GPU-hour, 2–32 % of what a GPU-hour sells for**.

**Why build one anyway — the case the project now has to make, stated plainly:**
- **It is not cost.** The reactor costs more at every point.
- **It is not time to power.** Track F's F3 found the schedule saving is 0–1 months in every market.
- **It is not firmness.** Firm grid service with an import-only tie gives NuScale 0.04–0.1 dark hours a year (D2-d).

**What remains:**
- **Carbon-free supply that does not compete with the grid for queue position or for existing nuclear plants.** Case N buys power from reactors that already exist; there are not enough of them.
- **A hedge against PJM's capacity shortfall** (6.5–6.8 GW short of its reliability requirement) **and ERCOT's large-load curtailment rules.**
- **The FOAK-to-fleet cost path.** OPG's −43 % from unit 1 to units 2–4 says the economics are a fleet question.

**Nathan's call:** whether the project's commercial claim is "cheapest power" (refuted here), "firm clean power without the queue", or "the second-of-a-kind fleet". The CAPEX and the costs here stand under any of the three.

## D2-c — operating-cost terms the model owed

| Term | Result | Basis |
|---|---|---|
| **Transformer (T6) loss of life** | A training→inference (S6) transition raises the yearly ageing rate by **weekly 0.1 % · daily 0.8 % · hourly 18.5 %**. Insulation life (180,000 h normal) goes **20.5 → 20.4 years (daily) → 17.3 years (hourly)** | **Upper bound.** Steady-state hot spot 115 °C at 110 % load, so relative ageing V = 7.2 (IEC 60076-7). The ONAN parameters are `assumed` typical distribution-transformer values. A 1.8-minute event never reaches the 150-minute top-oil steady state. **Negligible unless S6 is hourly.** ~~The S6 frequency is still Nathan's to set.~~ **Set to HOURLY by Nathan, 7 Oct:** now a cost line in `trackd_model` (`t6_loss_of_life`), +$0.06-0.17 M/yr, +$0.03-0.09/MWh. |
| **Battery fade (augmentation)** | **$0.8–2.8 M/yr** | 1–2.5 %/yr capacity fade (`sourced`) × installed MWh × DC block $/kWh |
| **Gas backup** (single-unit reactors only, when islanded) | Fuel **$1.9–6.2 M/yr** at 465 h/yr (stack range: every input at one end). **Permit:** 377–465 run-hours exceeds the ~100 h/yr allowed to emergency engines, so this is a permitted non-emergency unit (F1). | Permit cost not priced: needs an air-permitting consultant |

**Does gas backup pay for a single-unit reactor run islanded?** Yes, by about **4–8×**:

| Single-unit reactor, islanded | $/yr |
|---|---|
| Dark hours without gas | $146–456 M |
| Gas backup, all-in (sized to the 237.29 MW campus) | $35–59 M |

Even at the $2.25 /GPU-h long-commitment price, $106 M of lost GPU time beats $50 M of gas. **This confirms D-3's "gas pays".** With the grid tie (architecture A) the tie does the job instead, and gas is not needed.

## D2-d — the cost of lost GPU time (ERCOT)

| Reactor | Architecture A (grid-tied) | Islanded (architecture B, or C during its interim) |
|---|---|---|
| NuScale | **$0.04–0.11 M/yr** (0.1 dark h) | **$8–25 M/yr**: 25.6 dark h (site-wide scrams only — a module scram leaves 231 MWe). Staggered refuelling would shed a hall only if the campus drew more than 231 MW, i.e. a load factor above 0.97 on the 237.29 MW campus, so inside the 0.80–0.95 range it never does |
| BWRX-300 / Natrium | **$0.6–2.0 M/yr** (2.0 dark h) | **$146–456 M/yr** (465 dark h) |

**Rollback and restart are small next to dark hours.**
- Per campus-dark event, rollback (half a checkpoint interval of the whole cluster) costs **$0.06–2.1 M**.
- Events are rare: 0.07–0.13 a year for NuScale, 0.40 for a single unit.
- So the checkpoint product saves **$0.004–0.85 M/yr** islanded, and almost nothing when grid-tied.

**This is the key input to D3.** The ride-through product is worth paying for only on an islanded campus, and only at the high end of GPU price and checkpoint interval.


**7 Oct 2026 update (Nathan: model each reactor on its own published life cycle).** The vendor design life is 60 years for all three reactors, so delivered LCOE and all-in cost do not move. The nameplate LCOE now uses each vendor's stated capacity factor where one is published: NuScale >95 %, so 188.0 -> 184.4 $/MWh mid; Natrium >90 %, so 194.6 -> 200.0; BWRX-300 publishes no figure, so 0.93 is kept. Natrium's "up to 80 years" is a sensitivity at -$1.6/MWh all-in. With the S6 term added, all-in cost moves +$0.03-0.08/MWh. The outputs (`trackd_results.json`, `trackd_model.xlsx`, figures) were regenerated; the previous set is in `pre_reactor_basis_outputs/`. Record: `Track A/OPEN_audit_20261007.md` section 5.

**14 Oct 2026 audit.** All tables above regenerated from the corrected `trackd_model.py`; the previous set is in `../archives_pre_audit_20261014/Track D/`. Record: `D_audit_20261014.md`.
