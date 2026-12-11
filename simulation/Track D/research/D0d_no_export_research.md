# D0-d — No-export (import-only) grid tie: protection practice and regulatory treatment

**Prepared:** 1 Oct 2026 · **Question owner:** D-5 (campus never exports; device 32 at the 138 kV POI)
**Scope:** device 32 practice · ERCOT (SB 6, PUCT rules, Batch Zero / WLPUN, NOGRR282, UFLS) · PJM / FERC co-location (EL25-49) · what a sudden import on reactor trip does to the grid.

**Provenance classes used on every claim**

| Tag | Meaning |
|---|---|
| **[REG]** | Sourced regulatory or standard text (order, rule, tariff, operating guide, NERC alert) — quoted or read directly |
| **[SEC]** | Sourced secondary (law firm alert, trade press, consultant summary, ERCOT explainer) — may lag or paraphrase the rule |
| **[SEC-weak]** | Single non-authoritative secondary source; treat as unconfirmed |
| **[ASSUME]** | Engineering assumption or general professional knowledge not retrieved this session |
| **[DERIVED]** | Calculation or recommendation made here from the above |

Access limits this session: ercot.com `.doc/.docx` files could not be parsed and direct download of ercot.com and capitol.texas.gov was blocked by the egress policy, so ERCOT Nodal Operating Guide text and the SB 6 enrolled text were **not** read directly. Those items are marked accordingly.

---

## 0. Bottom line for D-5

1. **The FERC note needs a correction.** FERC did say PJM's behind-the-meter generation (BTMG) rules are "no longer just and reasonable", in **EL25-49-000, 193 FERC ¶ 61,217, issued 18 Dec 2025**. But the finding is narrower than "behind-the-meter netting" in general: it covers **PJM's tariff BTMG netting rules**, because loads with BTMG are not fully accounted for in resource-adequacy planning. It is not a nationwide rule, and it does not apply in ERCOT. **The D-5 rationale also needs fixing:** a no-export tie does **not** get around that finding. A campus that imports only during reactor outages is exactly the co-located load the order addresses: the grid is its backup, and the order is designed to make that backup service priced and planned. See §3–4.
2. **ERCOT UFLS delay.** The legacy ERCOT Operating Guides (1 Nov 2008) require UFLS relays to have "a time delay of **no more than 30 cycles** (or 0.5 seconds for relays that do not count cycles)" and a total clearing time of ≤ 40 cycles. The same phrase appears in ERCOT's Nodal-era NOGRR records (2018, 2021) according to the search index, but the current NOG §2.6.1 text was **not read directly**. It is a **maximum**, not a minimum, so the D-6 envelope of 6–30 cycles is consistent with it. See §2.6.
3. **A non-exporting generator is still studied as a generator** in both markets. ERCOT's new WLPUN requires generator model data at registration and base-case inclusion under Planning Guide §6.9. PJM requires an interconnection request that states the level of Interconnection Service, which can be below nameplate. So **D-5's revisit condition is partly triggered**: the generator is studied for stability and short circuit. What it avoids is deliverability or export capacity.
4. **For the import to be firm, the full ~250 MW must be firm withdrawal.** That means PJM NITS or Firm Contract Demand at about 250 MW, or an ERCOT withdrawal limit of about 250 MW. A lower firm amount (PJM Non-Firm Contract Demand, or an ERCOT withdrawal limit below the load) leaves the campus exposed to curtailment while the reactor is down. That exposure is a D1 decision, not a protection detail.
5. **Recommended device-32 scheme** (§1.4, [DERIVED]):
   - **Control layer:** the plant controller holds an import setpoint of 10 MW using the BESS.
   - **32U minimum-import alarm and runback:** below 3 MW for 2 s.
   - **32R reverse-power trip of the POI breaker:** export above 1.5 MW for 2.0 s, blocked while POI voltage is outside 0.90–1.10 pu.
   - **High-set 32R:** export above 15 MW for 0.25 s.
   - **What trips:** the tie, which islands the campus. The reactor does not trip.

---

## 1. Device 32 practice for non-export / minimum-import schemes

### 1.1 Codified settings (distribution-scale DER — the only place settings are written into rules)

| Source | Function | Pickup | Delay | Class |
|---|---|---|---|---|
| Illinois 83 Ill. Adm. Code 466.75 (limited/non-export DER) | Reverse power **32R** | "0.1 % (export) of the service transformer's nominal base nameplate rating" | "maximum 2.0 second time delay" | [REG] https://www.law.cornell.edu/regulations/illinois/Ill-Admin-Code-tit-83-SS-466.75 (retrieved 1 Oct 2026) |
| same | Minimum power **32F** (minimum import) | "5% (import) of the generating unit's total nameplate capacity" | max 2.0 s | [REG] same |
| same | Directional power 32 (limited export) | the Export Capacity value | max 2.0 s | [REG] same |
| BATRIES toolkit Ch. III (IREC/EPRI et al., 2022), model language adopted in several states | 32R / 32F / Relative DER rating / Power Control System | 32R 0.1 % of transformer; 32F 5 % of DER nameplate; relative rating: DER ≤ 50 % of verified minimum host load | 2.0 s max for relays; certified PCS: open-loop response ≤ 30 s | [SEC] https://energystorageinterconnection.org/wp-content/uploads/2022/03/BATRIES-TOOLKIT-Chapter-III.pdf |
| PG&E Distribution Interconnection Handbook §3.11, Table 3-2 Note 6 (Rule 21 non-export) | 32R | "0.1% of the transformer rating" (picks up on transformer magnetizing current) | "maximum time delay of 2 seconds" | [REG] (utility tariff document) https://www.pge.com/assets/pge/docs/about/doing-business-with-pge/distribution-interconnection-handbook.pdf |
| same | Under-power (minimum import) | "5% of the customer's minimum import power … for each phase" | ≤ 2 s | [REG] same |
| PG&E **Transmission** Interconnection Handbook G2.17 (parallel-only generators, rev. 10 Jul 2025) | Three sensitive single-phase 32R (e.g., Basler BE1-32R) with dedicated transformer, as an alternative to ground relays | pickup on transformer magnetizing current | "not to exceed 0.5 second" | [REG] https://www.pge.com/assets/pge/docs/about/doing-business-with-pge/g2.pdf |

**What this tells us.** The typical numbers are a **0.1 % of transformer rating export pickup**, a **5 % minimum-import pickup**, and a **≤ 2 s delay** (≤ 0.5 s in PG&E's transmission parallel-only option). These come from DER and distribution practice. No ISO, FERC or NERC rule found this session sets device-32 values for a **100+ MW transmission-connected non-exporter**. At that scale the settings are agreed case by case with the TSP or TO in the interconnection agreement. [SEC]/[ASSUME]

### 1.2 Standards landscape

| Standard | Relevance to this campus | Class |
|---|---|---|
| **IEEE 1547-2018** (+ 1547a-2020) | Its scope is DER on distribution and sub-transmission. Its non-export / limited-export provisions and the **UL 1741 PCS Certification Requirement Decision (2019)** are the basis of the state rules above. For a 300 MWe synchronous SMR at 138 kV it is a **reference only, not binding**. | [SEC] BATRIES Ch. III/VIII; scope [ASSUME] |
| **IEEE 2800-2022** | Covers transmission-connected **inverter-based** resources. It applies to the BESS if that is registered as a resource, not to the SMR. | [ASSUME] |
| **IEEE C37.95** (utility–consumer interconnection relaying) | The guide that actually covers consumer-owned generation at a utility interface: reverse-power, transfer trip, and islanding detection. **Most relevant IEEE guide for the POI 32.** | [ASSUME] (not retrieved) |
| **IEEE C37.102** (AC generator protection) | Covers the generator's **own anti-motoring 32**, which typically picks up at a few percent of rating with seconds of delay and sequential tripping on steam units. This is a separate function from the POI 32 and must not be confused with it. | [ASSUME] |
| **IEEE C37.106** (abnormal-frequency protection for generating plants) / **NERC PRC-024** | Covers the generator's frequency and voltage protection. A non-exporting generator that runs in parallel and is registered (ERCOT WLPUN, PJM interconnection) is still expected to meet PRC-024 ride-through. | [ASSUME] |
| **IEEE C37.117** / **NERC PRC-006** | UFLS: see §2.6 and project doc D-6. | project D-6 |

### 1.3 Why the DER settings cannot be copied directly to 250 MW at 138 kV [DERIVED]

* **Sensitivity.** 0.1 % of a ~300 MVA POI transformer is 0.3 MW. At 138 kV with protection-class CTs sized for full import, about 0.1 % of rating is near or below the reliable resolution of a directional power element. A pickup of **~0.5 % (1–2 MW)** is realistic unless metering-class CTs feed the relay. Confirm with the relay vendor (e.g., SEL-451/700G power-element accuracy) and the CT class.
* **Faults look like export.** During a grid fault (0.2–0.8 pu), campus load power falls roughly with V² while the SMR's mechanical power is momentarily constant. **POI active power can briefly reverse** even though nothing is wrong. NOGRR282 requires the load to ride through 0.80–0.90 pu for 2.0 s and to recover to 90 % of pre-disturbance consumption within 1 s (§2.5). A 32R with a short delay would therefore trip the tie during exactly the events the campus is required to ride through. **The 32R must be voltage-supervised, or its delay must exceed the ride-through window.**
* **Fast load drops.** AI training load can drop 30–50 % in well under a second (project A1 load model). If the margin is held only by the reactor, a 100 MW load drop with a 10 MW import margin becomes ~90 MW of export within cycles, because the SMR cannot run back in < 2 s. **The BESS must be the actuator that holds the import margin**: it absorbs the step by charging (the C2/C3 grid-forming former). The relay is the backstop.

### 1.4 Recommended device-32 scheme for this campus [DERIVED / ASSUME — to be agreed with the TSP]

| Layer | Function | Setting | Basis |
|---|---|---|---|
| Control (not protection) | Plant controller POI import setpoint, actuated by the BESS | **P_set = +10 MW import** (≈4 % of 250 MW), deadband ±3 MW; SMR follows slowly (≈ MW/min) | Must exceed the worst sub-second load drop the BESS cannot absorb within one controller cycle plus metering error. 10 MW ≈ 4 % of load sits between the 5 % 32F convention and the cost of importing. [DERIVED] |
| **32U / 32F** minimum import | Alarm plus automatic runback (BESS charge → SMR setback). **Does not trip.** | import < **3 MW** for **2.0 s** | Gives the control layer a chance to recover before protection acts. 2 s mirrors the codified maximum. [DERIVED] |
| **32R stage 1** reverse power | **Trip the POI breaker** (52-POI). The campus islands on SMR + BESS. **The reactor does not trip.** | export > **1.5 MW** (≈0.5 % of a 300 MVA bank) for **2.0 s** definite time, **blocked while V_POI < 0.90 pu or > 1.10 pu** (ride-through window) | 2.0 s is the codified maximum (IL 466.75, PG&E Rule 21). Voltage supervision stops the stage operating during the NOGRR282 ride-through band. Pickup is set by realistic 138 kV CT/relay sensitivity. [DERIVED] |
| **32R stage 2** high-set | Trip the POI breaker | export > **15 MW** for **0.25 s**, no voltage block | Catches gross control failure, e.g., load rejection with the BESS full. 0.25 s is below PG&E's 0.5 s transmission figure. The 15 MW pickup sits above fault-transient reversals, but **verify this in ANDES S8 fault runs**. [DERIVED] |
| Generator anti-motoring 32 (C37.102) | At the SMR GSU, separate from the POI | per turbine vendor | Not part of D-5 |

**Why trip the tie and not the reactor.** In DER practice the generator trips. Here the campus is designed to island (grid-mode decision 2026-09-03), and tripping a reactor costs a scram and a restart. Opening the POI costs only the import backup until resynchronisation. Caveat [ASSUME]: if the 138 kV tie is credited as the plant's **offsite power** source in its NRC licensing basis, every 32R trip is a loss of offsite power to that plant. For the passive designs (NuScale, BWRX-300, Natrium) offsite power is not safety-related, but this still needs a licensing check.

**Recommended ANDES check (next step).** Run S8 (3-phase fault at the POI, project fault study) and S7a/S7b with the POI active power traced. Measure the largest transient export and its duration. The 32R stage-2 pickup and delay are set above that, with a 2× margin.

---

## 2. ERCOT

### 2.1 Texas SB 6 (89th Leg., 2025)

| Claim | Class / source |
|---|---|
| Signed **20 Jun 2025** (ERCOT) / **21 Jun 2025** (McGuireWoods), effective on signature. The two sources disagree on the date; ERCOT is the more authoritative. | [SEC] https://www.ercot.com/files/docs/2026/06/01/ERCOT-Trending-Topic-Grid-Reliability-Data-Centers-Net-Metering-Arrangements.pdf ; https://www.mcguirewoods.com/client-resources/alerts/2025/7/texas-senate-bill-6-significantly-expands-regulatory-oversight-over-large-loads-in-ercot/ |
| **PURA §39.169**: new large loads (≥ 75 MW) in a **net metering arrangement** with an **existing** generation resource (registered before 1 Sep 2025) need an ERCOT study and PUCT approval. The PUCT has 60 days after the ERCOT study, and the arrangement is approved automatically if it does not act. **New** co-located generation is **not** covered by §39.169. | [SEC] Baker Botts, Jul 2025 https://www.bakerbotts.com/thought-leadership/publications/2025/july/texas-senate-bill-6-understanding-the-impacts-to-large-loads-and-co-located-generation |
| **PURA §37.0561**: a large load must **disclose on-site backup generation**. Where on-site generation can serve **≥ 50 % of demand and is not capable of grid export**, ERCOT may direct its deployment (or curtail the load), but only before or during grid emergencies and after market services are exhausted. | [SEC] Baker Botts; McGuireWoods |
| **PURA §39.170**: new ≥ 75 MW loads interconnected after **31 Dec 2025** are subject to utility curtailment protocols during **firm load shed**. | [SEC] Baker Botts. Statute text not read. |

**Relevance [DERIVED].** Our campus is **new** generation with a **new** load, so §39.169 (existing-generation net metering) does **not** apply. **§37.0561 does apply**: the SMR serves more than 100 % of demand and, by D-5, cannot export. The statutory consequence is mild, because ERCOT's emergency directive would be "run on your own generation", which is the campus's normal state anyway. **§39.170 matters more:** the campus's import can be curtailed during firm load shed. A reactor outage that coincides with an ERCOT EEA therefore leaves the campus on BESS and load shedding.

### 2.2 PUCT implementing rules

| Rule | Status | Class / source |
|---|---|---|
| **16 TAC §25.205** (Project **58479**): net metering arrangements involving a ≥ 75 MW large load co-located with an **existing** generation resource. ERCOT study within 120 days; PUCT decision within 60 days; TSPs/DSPs may object within 10 days. A generator that provided **dispatchable capacity** must keep providing it, by curtailing the load or adjusting output when ERCOT anticipates **EEA1 (reserves < 2,500 MW)**. | Adopted; published in Tex. Reg. 10 Apr 2026 | [REG] https://www.sos.state.tx.us/texreg/archive/April102026/Adopted%20Rules/16.ECONOMIC%20REGULATION.html |
| Approved arrangements so far: Armstrong Co. (265 MW DC + 265.5 MW wind) and Freestone Co. (1,099 MW gas + 760 MW DC), with 3 pending. Condition: the load reduces or switches to backup, and the plant returns full output to the grid **within 30 minutes** of an ERCOT instruction. | as of May 2026 | [SEC] ERCOT Trending Topic, 1 Jun 2026 (URL above) |
| **16 TAC §25.194** (Project **58481**): large-load interconnection standards for ≥ 75 MW. $100k study fee; security of $50k/MW; site control; **disclosure of on-site generation able to run in parallel with ERCOT**; co-location with a generation resource is addressed. | Proposed Mar 2026 (DLA Piper, 30 Mar 2026). Reported **adopted 18 Sep 2026, effective 8 Oct 2026** | [SEC] https://www.dlapiper.com/en-us/insights/publications/2026/03/texas-proposes-new-interconnection-standards-for-large-electric-loads ; adoption [SEC-weak] https://colocationscout.com/news-texas-puc-large-load-interconnection-rule.html. **Verify on PUCT Interchange 58481.** |
| Projects 58480 (forecasting) and 58482 (demand reduction) | in progress as of Dec 2025 | [SEC] https://www.ashurstperkinscoie.com/en/insights/sb-6-implementation-shaping-data-center-future-in-texas/ |

### 2.3 ERCOT Planning Guide §9 / Batch Zero / **WLPUN**, the construct that fits D-5

| Claim | Class / source |
|---|---|
| Large Load interconnection follows **Planning Guide §9**. **PGRR145** (Batch Zero) and NPRR1325 were adopted by the ERCOT Board on **2 Jun 2026** and approved by the PUCT on **18 Jun 2026**. Submissions were due 10 Jul 2026; classifications 7 Aug 2026; allocations spring 2027; final plan fall 2027. | [SEC] ERCOT Trending Topic 18 Jun 2026 https://www.ercot.com/files/docs/2026/06/18/Trending-Topics-ERCOT-s-New-Batch-Connection-Process-for-Large-Electricity-Users-v2.pdf ; https://www.ercot.com/services/rq/large-load-integration |
| **Withdrawal-Limited Private Use Network (WLPUN)**: for large loads that build on-site generation. PGRR145 §6.6.2.1(2): "With the new or increased Load, the MW Withdrawal at the Point of Interconnection (POI) shall not exceed the established MW Withdrawal limit." The limit is recorded in Resource Registration (§3.10.7.3.1). | [REG] PGRR145 TAC Report, 13 May 2026 (copy hosted at enr.com) https://www.enr.com/ext/resources/2026/05/15/145PGRR-93-TAC-Report-051326.pdf |
| §6.6.2.1(1): "The Resource Entity for a generator in a WLPUN **shall include model data for the generator** and the Large Load … during the Resource Registration process". The generator must meet the Planning Guide §6.9 base-case inclusion requirements. | [REG] same; [SEC] Luminary Strategies 5 May 2026 https://luminarystrategies.substack.com/p/cracking-ercots-co-location-code |
| Withdrawal limits are set by grid stability, not by generator size. The load gets an "allocated load" value that is "a conditional, study-based quantity rather than a firm transmission right". **Over-withdrawal is corrected through QSE instructions with ≤ 1 minute response.** | [SEC] Luminary Strategies |

**Does a non-exporting generator need GINR / Generation Resource registration?** Under WLPUN the generator is **registered with model data and goes into the base case**, so it is studied (stability, short circuit) as a generator. [REG] Whether a full GINR (Planning Guide §5) is also required for a never-exporting PUN generator was **not confirmed** this session. ERCOT's long-standing practice requires generation ≥ 10 MW in a PUN to register (PUN net generation declarations, Protocols §22 Attachment L). [ASSUME, based on the Protocol §22 forms surfaced in search, not read]. **Treat GINR as likely required.**

**What WLPUN means for D-5 [DERIVED].** WLPUN is ERCOT's version of a contract-demand limit, and it is a cap on **import**. **D-5 needs a withdrawal limit of about 250 MW**, i.e., the whole campus, or else it accepts that on a reactor trip it must reduce to the withdrawal limit **within 1 minute** (by shedding halls or carrying the gap on the BESS). Co-location does not reduce the campus's firm transmission need unless the campus accepts that curtailment.

### 2.4 Private Use Network (PUN)

ERCOT's long-standing construct for industrial sites with on-site generation. Net settlement is at the POI, and PUN generation is registered. The Dec 2025 market notice W-A120325-01 ("PUN output capacity changes") and the RFI M-A092424-01 show ERCOT tightening PUN registration of output capacity. [SEC-weak] (titles only, from search; not read) https://www.ercot.com/services/comm/mkt_notices/W-A120325-01

### 2.5 NOGRR282: Large Electronic Load ride-through (now binding)

| Claim | Class / source |
|---|---|
| Approved by the PUCT **9 Jul 2026**, **effective 1 Aug 2026**. Adds NOG §2.6.4 (frequency ride-through) and §2.14 (voltage ride-through). Applies to **Large Electronic Loads**: ≥ 75 MW with ≥ 50 % power-electronic computational demand (definition in NPRR1308). | [REG] (ERCOT issue page) https://www.ercot.com/mktrules/issues/NOGRR282 ; [SEC] https://mgrid.org/2026/07/21/texas-regulators-order-data-centers-to-ride-through-grid-faults-with-compliance-costs-up-to-1-million-per-mw/ |
| Exempt if, by **14 Nov 2025**, the site had ERCOT energization approval or a completed LLIS with a TDSP letter. **Our campus is not exempt.** | [SEC] Keentel, 9 Jun 2026 https://keentelengineering.com/ercot-ride-through-requirements |
| Voltage: continuous 0.90–1.10 pu; 0.80–0.90 for 2.0 s; 0.50–0.80 for 0.5 s; 0.20–0.50 for 0.25 s; < 0.20 for 0.15 s; 1.10–1.20 for 2.0 s. After recovery above 0.90 pu, the load must restore **≥ 90 % of pre-disturbance consumption within 1 s**. Current ≤ 125 % of maximum normal. | [SEC] Keentel (June 2026, **pre-final**; the PUCT-approved text was not read) |
| Frequency: continuous 58.8–61.2 Hz; 57.0–58.8 Hz and 61.2–61.8 Hz for 299 s. Consumption must stay within 10 % of pre-disturbance during frequency events. | [SEC] Keentel (pre-final) |
| Motivation: 26 Large Electronic Load ride-through events since 2023 (loads tripping on voltage dips). | [REG] ERCOT Board item 6.2, Dec 2025 https://www.ercot.com/files/docs/2025/12/01/6.2-NOGRR282-Large-Electronic-Load-Ride-Through-Requirements-and-NPRR1308.pdf |

**Open item [DERIVED].** The NOGRR282 "continuous 58.8–61.2 Hz" band includes the **59.3 Hz UFLS stage-1** pickup. UFLS is a TO-armed obligation and is presumably carved out of the ride-through requirement, but this was not confirmed. If the campus's own UFLS (D-6, islanded) runs while **grid-parallel**, it could breach NOGRR282. That supports the D0-b idea of an **islanded-only UFLS setting group**.

### 2.6 ERCOT UFLS time delay (NOG §2.6.1)

| Claim | Class / source |
|---|---|
| Stages: **59.3 Hz → 5 %, 58.9 Hz → 10 %, 58.5 Hz → 10 %** of load (25 % cumulative). | [REG] ERCOT Operating Guides, 1 Nov 2008 https://www.ercot.com/files/docs/2008/10/30/November_1__2008_Operating_Guides.pdf |
| "The frequency measuring relays shall have a **time delay of no more than 30 cycles (or 0.5 seconds** for relays that do not count cycles)." "Total time from the time when frequency first reaches one of the values … to the time Load is interrupted should be **no more than 40 cycles**, including all relay and breaker operating times." Separately, UF relays on transmission facilities at ≤ 58.0 Hz need ≥ 2.0 s delay. | [REG] same, **2008 legacy (zonal) guide** |
| The phrase "time delay of no more than 30 cycles" appears in Nodal-era ERCOT NOGRR records (178NOGRR 2018; **233NOGRR TAC Report, 29 Nov 2021**). This suggests the requirement carried into the Nodal Operating Guide §2.6.1. | [SEC] search-index match only; the .doc files were not readable https://www.ercot.com/files/docs/2021/12/01/233NOGRR-08_TAC_Report_112921.doc |

**Answer for D-6 [DERIVED].** ERCOT sets a **maximum** intentional delay of 30 cycles (0.5 s) and a total clearing time of ≤ 40 cycles. It sets **no minimum**. The D-6 envelope of 6–30 cycles complies, and the D0-b design basis of 6 cycles is well inside it. Breaker time leaves about 10 cycles: a 30-cycle relay plus a 3–5-cycle breaker plus measurement time still fits within 40. **Still to do:** read the current NOG §2.6.1 directly; it needs a browser or a manual download.

---

## 3. PJM / FERC co-location (EL25-49)

| Date | Action | Class / source |
|---|---|---|
| 1 Nov 2024 | FERC rejected the amended Susquehanna ISA, which would have raised co-located load at the Talen/Amazon "Cumulus" campus from **300 to 480 MW**. Rehearing denied Apr 2025; appealed to the 5th Cir. May 2025. **Jun 2025**: Talen/Amazon restructured to a **front-of-the-meter 1,920 MW PPA through 2042**, which Talen said removes the need for FERC approval. Docket **ER24-2172** [ASSUME, from memory; verify]. | [SEC] https://www.theregister.com/2025/06/12/amazon_talen_nuclear_deal/ ; https://www.foley.com/insights/publications/2024/11/ferc-rejecting-co-location-nuclear-facility-data-center/ |
| **18 Dec 2025** | **193 FERC ¶ 61,217**, Dockets **EL25-49-000/-001, EL25-20-000, AD24-11-000**. P 3: "PJM's Tariff is unjust and unreasonable because it does not contain provisions addressing with sufficient clarity or consistency the rates, terms, and conditions of service that apply to generators serving Co-Located Load." P 5: the "Behind the Meter Generation (BTMG) rules in PJM's Tariff are **no longer just and reasonable** because loads with BTMG are not fully accounted for in resource adequacy planning." | [REG] https://www.gravel2gavel.com/files/2025/12/E-1-EL25-49-000.pdf |
| same | Directed **three new transmission services**: (i) **Interim Non-Firm** service, only for customers seeking NITS while upgrades are built; (ii) **Firm Contract Demand (FCD)**; (iii) **Non-Firm Contract Demand (NFCD)**. Both contract-demand services are for loads "willing and able to limit their energy withdrawals", with a protection scheme enforcing the MW limit (Akerman). A customer with zero withdrawals takes service "at 0 MW" (Morgan Lewis). Regulation and black-start charges are on **gross** demand (Nixon Peabody). | [REG]+[SEC] Morgan Lewis https://www.morganlewis.com/pubs/2025/12/ferc-directs-co-location-reforms-in-pjm ; Akerman https://www.akerman.com/en/perspectives/ferc-directs-pjm-to-establish-new-rules-and-guidelines-for-co-located-load-and-behind-the-meter-generation.html ; Nixon Peabody 7 Jan 2026 https://www.nixonpeabody.com/insights/articles/2026/01/07/fercs-pjm-co-located-load-order-offers-policy-indications |
| same | BTMG: PJM to propose a **materiality threshold** and a **3-year transition**, with grandfathering. | [SEC] Nixon Peabody; Day Pitney https://www.daypitney.com/alert-federal-energy-regulatory-commission-orders-major-pjm-tariff-reforms-for-co-located-load-and-behind-the-meter-generation |
| same | Co-location is defined as load "physically connected to the facilities of an existing or planned Customer Facility on the Interconnection Customer's side of the Point of Interconnection". The alternative to taking service is to operate **fully islanded** from PJM. | [SEC] VNF https://www.vnf.com/getpdf.aspx?show=8888 ; Morgan Lewis |
| 19 Jan / 16 Feb 2026 | PJM's compliance filings: interconnection clarifications, then the co-location terms and rate briefs. | [SEC] Day Pitney |
| **16 Apr 2026** | **ER26-1088-000**: FERC accepted PJM's clarifications that new generators serving co-located load may request **Interconnection Service below nameplate**, **Provisional** and **Surplus Interconnection Service**, and **accelerated** processing. It **rejected** PJM's use of "Point of Change in Ownership" in the definition. Further compliance due **18 May 2026**. | [REG] https://www.ferc.gov/sites/default/files/2026-04/ER26-1088-000.pdf ; [SEC] Troutman https://www.troutmanenergyreport.com/2026/04/ferc-orders-further-compliance-filing-in-pjm-co-location-proceedings/ |
| **18 Jun 2026** | **EL25-49-002**, rehearing and compliance order: FERC sustained the Dec 2025 findings. It extended to BTMG loads the right to alternatives to NITS, **accepted PJM's Feb 2026 compliance in part**, and set rates and terms for Interim NITS, FCD and NFCD as just and reasonable. BTMG materiality thresholds must be **load-based**, not generator-nameplate-based. Further compliance filing due in about 60 days (≈ **17 Aug 2026**). Citation reported as 195 FERC ¶ 61,209. | [SEC] Troutman, Jun 2026 https://www.troutmanenergyreport.com/2026/06/ferc-addresses-arguments-on-rehearing-and-requires-additional-pjm-tariff-revisions-to-accommodate-co-located-load/ ; citation and deadline [SEC-weak] https://pranava0x0.github.io/FERC-Orders-June-2026/dockets/el25-49-002-pjm/ |
| As of 1 Oct 2026 | Status of the ~Aug 2026 PJM compliance filing and any FERC order on it: **not found**. Treat the PJM tariff language as **not yet final**. | — |

**Does a non-exporting generator in PJM need a generator interconnection request?** Yes, if it runs in parallel with PJM transmission. The co-location definition is tied to the Interconnection Customer's POI. The Apr 2026 order assumes new co-located generators come in through interconnection requests that "state the level of requested Interconnection Service", which **can be below nameplate** (potentially near 0 MW of injection rights) and can be **accelerated** when no network upgrades are needed. [REG]/[SEC] The generator is still studied for short circuit and stability. A low injection level mainly shrinks deliverability and upgrade exposure. **Queue implication [DERIVED]:** a low-injection request with no upgrades is the fastest path, but it is still a queue position. Surplus Interconnection Service at an existing plant's POI is faster still, but needs an existing host plant, which a greenfield SMR does not have.

---

## 4. Correction to the project's FERC note

**Note as written (D-5):** "A non-export arrangement sidesteps the behind-the-meter netting FERC found no longer just and reasonable (Dec 2025)."

**Verified wording.** FERC, 18 Dec 2025, **EL25-49-000, 193 FERC ¶ 61,217, P 5**: PJM's "Behind the Meter Generation (BTMG) rules in PJM's Tariff are no longer just and reasonable because loads with BTMG are not fully accounted for in resource adequacy planning." [REG] Sustained on rehearing **18 Jun 2026 (EL25-49-002)**. [SEC]

**Corrections:**
1. **Scope.** The finding is about **PJM's** tariff BTMG netting rules, not a general FERC finding on behind-the-meter netting. It does not reach ERCOT, which is outside FERC rate jurisdiction for this; ERCOT's equivalents are SB 6 and WLPUN.
2. **Logic.** Being non-export does **not** sidestep the finding. The order's target is a load that nets on-site generation while **relying on the grid as backup** without paying for firm service. That describes an import-only campus during reactor outages. Under the new framework the campus would take **NITS or FCD (~250 MW) for firm backup**, or **NFCD and accept curtailment**. Gross-demand charges for regulation and black start apply either way. **Suggested replacement text:** "Non-export keeps the campus out of generator deliverability and export rules. Its backup import still needs transmission service (PJM: NITS, FCD or NFCD per EL25-49; ERCOT: a WLPUN withdrawal limit). Firm backup of 250 MW costs firm service of about 250 MW."

---

## 5. Frequency response and loss-of-load treatment of a non-exporter

| Claim | Class / source |
|---|---|
| **NERC Level 3 Alert "Computational Load"**, issued **4 May 2026** (acknowledge by 11 May; report by 3 Aug 2026). Essential actions: TPs/PCs must model computational load (PERC1 or equivalent) and specify **maximum ramp rates (MW/min) for increases and decreases**. Model **on-site generation if the facility runs in parallel**. Study the limits on aggregate loss or reduction of computational load. Commissioning tests. Ensure no non-consequential loss of firm load for normally cleared faults. Install dynamic fault recorders. Set up operator communications. | [REG] https://www.nerc.com/globalassets/programs/bpsa/alerts/level-3-computational-load-alert.pdf |
| NERC proposes new registered functions, **Computational Load Owner / Operator**. Registry criteria posted 1 Apr 2026; revised thresholds out for comment 19 Aug–18 Sep 2026. "There are no specific voltage ride-through Reliability Standards for large loads" (yet). On co-located loads: when generation is removed, "Essential Reliability Services it provided need to be supplemented elsewhere." | [REG] NERC Large Loads FAQ (Aug 2026) https://www.nerc.com/globalassets/initiatives/large-loads-action-plan/large-loads-faqs.pdf |
| NERC incident review (8 Jan 2025): on **10 Jul 2024**, about **1,500 MW** of data-center load in the Eastern Interconnection transferred to backup after six faults in 82 s (V 0.25–0.40 pu). Voltage rose and frequency was not a concern. | [SEC] https://www.publicpower.org/periodical/article/nerc-incident-review-examines-risks-challenges-tied-integration-large-loads |
| ERCOT NOGRR282 (§2.5) governs load **loss** on voltage dips. **No ERCOT or PJM rule found this session sets a ramp-up limit on the import transition when on-site generation trips.** WLPUN instead caps import (over-withdrawal corrected within 1 minute). | [REG]/[SEC] as above |
| BAL-003 Interconnection Frequency Response Obligation, OY2025: **ERCOT −455 MW/0.1 Hz; Eastern −923 MW/0.1 Hz**. | [REG] https://nerc.com/comm/OC/RS%20Landing%20Page%20DL/Frequency%20Response%20Standard%20Resources/OY2025_FRO_Allocation_and_MinFBS_Final.pdf |
| ERCOT's resource-loss design contingency is **2,750 MW** (two largest units). | [ASSUME], well-established figure, not retrieved this session |

---

## 6. What the sudden import on reactor trip means for the grid [DERIVED unless tagged]

**To the grid, a reactor trip with the tie closed is a 250 MW generator trip at the campus bus.** Before the trip the grid sees about +10 MW of import. Within cycles after it, it sees ~250 MW, minus whatever the BESS picks up. The ISO never had the SMR in its unit commitment, so this "generator loss" is not covered by any resource's contingency reserve unless the study puts it there.

1. **System frequency is minor.**
   - ERCOT: Δf_settling ≈ 250 MW ÷ 455 MW/0.1 Hz ≈ **0.055 Hz** at the IFRO minimum. Actual ERCOT response is usually stronger, so the real figure is smaller. 250 MW is about **9 %** of ERCOT's 2,750 MW design contingency.
   - Eastern Interconnection (PJM): about 0.027 Hz.
   - Neither approaches UFLS (59.3 Hz). Frequency is not the binding grid-side issue at 250 MW. It would become one for a multi-campus fleet of co-located plants with common-cause trips, which is a NERC Level 3 concern.
2. **Local voltage and thermal limits are the binding issue.**
   - Assumptions [ASSUME]: S_sc at the POI = 3,000 MVA, X/R = 10, campus pf 0.95 (Q ≈ 82 Mvar).
   - ΔV ≈ Q/S_sc + (P/S_sc)/(X/R) = 2.7 % + 0.8 % ≈ **3.6 % step sag**. That is at or above typical 3 % step-change planning criteria, and the transmission study must clear it.
   - A 250 MW import on a single 138 kV path also needs **N-1 thermal capacity of about 250–300 MVA**. That rating is plausible for one 138 kV line (typically 200–400 MVA), but it needs two paths for N-1.
   - **This is the real study scope of a no-export interconnection.** It is identical to studying a 250 MW load.
3. **Firmness is a design decision.**
   - If the 250 MW import must be **firm** (D-5's purpose), the campus takes firm service for the full load: PJM NITS/FCD 250 MW, or ERCOT withdrawal limit about 250 MW. Co-location then saves energy cost but **not transmission build or charges**.
   - If it takes **non-firm** service (NFCD, or a lower WLPUN limit), a reactor trip during a grid emergency means **curtailment to the limit within about 1 minute**. ERCOT §39.170 firm-load-shed curtailment applies too. The BESS and campus load shedding must cover the gap.
4. **Recommended design requirement: the BESS turns the step into a ramp.**
   - The grid-forming BESS (275 MW former, D-1) carries the full load at the instant of the scram. It then ramps the import up at a controlled rate R instead of handing the grid a step.
   - BESS energy for the ramp is E = ½·P·(P/R). At 50 MW/min: E = ½ × 250 × 5/60 ≈ **10.4 MWh**. At 25 MW/min: ≈ **20.8 MWh**. Both are well inside the project's BESS energy.
   - Doing this anticipates the NERC Level 3 ramp-rate specification and removes the voltage step in point 2.
   - **Proposed D-5 addendum:** "On reactor trip, POI import ramps at ≤ 25–50 MW/min, carried by the BESS. The ramp rate is to be set with the TSP." [DERIVED]
5. **The reverse event, losing the tie while importing**, looks to the grid like a ~250 MW **load loss**, the July 2024 type of event. It happens when the 32R or another relay trips the tie, or when the grid faults during a reactor outage. Ride-through (NOGRR282) applies to the campus as a Large Electronic Load. A 32R that is not voltage-supervised would itself be a source of this load loss (§1.3).

---

## 7. Open items

1. Read current **ERCOT NOG §2.6.1** (UFLS delay) and the **PUCT-approved NOGRR282** text directly. Both need a browser or manual download from ercot.com.
2. Confirm whether **GINR** (Planning Guide §5) is required in addition to WLPUN registration for a never-exporting PUN generator.
3. Find the status of **PJM's ~Aug 2026 compliance filing** and any FERC order on it.
4. Verify the **16 TAC §25.194** adoption date (18 Sep 2026, single weak source) on PUCT Interchange project 58481.
5. Run **ANDES S8 / S7a with POI P traced** to set the 32R stage-2 pickup and delay (§1.4).
6. Licensing check: is the 138 kV tie credited as offsite power for the chosen SMR? If so, every 32R trip is a loss-of-offsite-power event.
