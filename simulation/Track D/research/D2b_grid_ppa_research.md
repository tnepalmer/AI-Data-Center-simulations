# D2-b — The honest comparator: delivered $/MWh for grid supply + PPA (no on-site SMR)

**Prepared:** 1 Oct 2026 · **Gate item:** D2-b · **Feeds:** D2 (LCOE comparison), F3 time-to-power inputs
**Load basis:** 250 MW contracted peak, 95 % load factor, 138 kV-class connection.
Annual energy = 250 MW × 0.95 × 8,760 h = **2,080,500 MWh/yr** (≈ 2.08 TWh).

**Provenance classes** (same as D0): **sourced** = a figure read from the cited document this session · **derived** = arithmetic done here on sourced figures (formula shown) · **assumed** = engineering judgement, not retrieved. Secondary-source quality is marked **[SEC]** for trade press or consultant summaries, and **[SEC-weak]** where there is a single non-authoritative source.

**Access limits this session:** the egress proxy blocked direct downloads (curl) of eia.gov and potomaceconomics.com. EIA STEO tables and EIA Electric Power Monthly were **not** read directly. Their values below come through secondary reporting and are marked as such. LevelTen's full regional tables are behind a paywall, so only the headline and press-reported ISO figures are used. No exchange forward curves (ICE/CME settlement prices) could be retrieved, so "forward" values use EIA STEO forecasts as a proxy. That is a weaker basis than traded forwards.

---

## 0. Bottom line

| ISO / zone | Case G: grid supply at market (no clean claim) | Case N: grid wires + firm nuclear PPA (24/7 carbon-free, like-for-like with an SMR) | Time-to-power for a new 250 MW request |
|---|---|---|---|
| **ERCOT** (North load zone, Oncor) | **$47 – 94 /MWh** | **$88 – 144 /MWh** | **3 – 5 yr** (2 yr only at a substation with existing headroom) |
| **PJM** (Dominion zone, Virginia) | **$80 – 130 /MWh** | **$94 – 161 /MWh** | **4 – 7 yr** |
| **MISO** (South, Entergy Louisiana zone 9) | **$54 – 97 /MWh** | **$77 – 147 /MWh** | **2 – 5 yr** |

*All figures are 2025–2028 nominal dollars. These are ranges, not forecasts. Every row is a sum of the component tables in §2–§4.*

**What dominates the uncertainty.**
- **Case G:** the energy price. In ERCOT, EIA's high-demand scenario alone adds **+79 %** in 2027.
- **Case N:** the nuclear PPA price. Every published figure is an **analyst estimate**. No buyer or seller has disclosed a contract price.
- **PJM only:** capacity is **$13–21/MWh** and has cleared at the cap for three auctions running. PJM also comes up short of its reliability requirement by **6.5–6.8 GW**.

**For the SMR comparison (the reason D2-b exists):**
1. **The comparator the SMR must beat on cost alone is Case G**, about **$47–130 /MWh** depending on ISO. **The comparator on attributes (firm and carbon-free) is Case N**, about **$77–161 /MWh**. Lazard v19 (Jul 2026) puts unsubsidized new nuclear at **$175–255 /MWh**. That is above the top of every Case N range. *(This only places the numbers side by side. D2 has to do the actual LCOE comparison on the project's own CAPEX from D1.)*
2. **The grid case is not "free and immediate."** Every ISO has a **2–7 year** queue for a 250 MW load. ERCOT's Batch Zero has been paused since **3 Aug 2026**. PJM's capacity shortfall means new loads are being offered **non-firm / "connect-and-manage"** service. Grid supply has its own lead time and its own firmness risk. Model time-to-power separately from $/MWh (§5).
3. **The ranges are consistent with the F3 interconnect inputs** (ERCOT 55 mo, other ISO 66 mo, PJM 84 mo). ERCOT 55 mo ≈ 4.6 yr sits inside 3–5 yr. PJM 84 mo = 7 yr is at the top of the 4–7 yr range. MISO 66 mo = 5.5 yr is **slightly above** the 2–5 yr range found here for MISO South. **F3's "other ISO" value may be conservative for MISO South.** Flagged; this is not a correction, because the MISO evidence is thinner (§5.3).

---

## 1. Method and conversion conventions

**Delivered cost** = energy + capacity (where a market exists) + transmission + ancillary/uplift/ISO admin + supplier or utility margin and risk premium + distribution/customer charges at transmission voltage + annualized load-funded interconnection.

**Case G (grid at market):** physical supply priced at the wholesale market, either through a retail supplier or as a bundled-tariff equivalent. **Case N (firm nuclear PPA):** a front-of-meter, 24/7 nuclear PPA replaces the energy and capacity lines. The wires, ancillary and interconnection lines stay. A renewable VPPA overlay is in §6; it is *not* a firm supply.

**Unit conversions (derived):**
- Demand-based charges ($/kW-yr) → $/MWh: `rate × 1000 / (8760 × 0.95)`. This assumes the billing determinant (4CP, 1CP NSPL, PLC) ≈ the 250 MW contracted peak. **Assumed.** A flat AI load at 95 % LF sits near its peak in every coincident-peak hour.
  - $68.55/kW-yr → **$8.24/MWh**
  - $40.74/kW-yr → **$4.90/MWh**
- Capacity ($/MW-day) → $/MWh: `P × 365 / (8760 × 0.95) × k`. Here **k = 0.94–1.10** is the combined scaling from peak load to the UCAP obligation (forecast pool requirement × zonal scaling factor). **k is assumed.** The 2027/28–2028/29 FPR values were not retrieved.
  - $329.17 → **$14.44/MWh** at k = 1
- Interconnection capex → $/MWh: capital recovery factor at 8 %/20 yr = **0.1019** (assumed financing terms). Formula: `capex × 0.1019 / 2,080,500`.
  - $25 M → **$1.22/MWh**
  - $100 M → **$4.90/MWh**

---

## 2. ERCOT (North load zone / Oncor service territory)

### 2.1 Case G — grid supply at market

| Component | $/MWh low | $/MWh high | Basis / conversion | Source | Date | Provenance |
|---|---|---|---|---|---|---|
| Energy | 37 | 65 | **Low** = 2025 North load-zone real-time average **$36.73** (2024: $35.77). The 2025 ERCOT-wide all-in price (energy + AS + uplift) was **$38**. **Mid-reference:** EIA Feb-2026 STEO baseline for ERCOT North in 2027 is **$47.39**. **High** = $65, a judgement that allows forward premium and summer scarcity growth. EIA's 2027 high-demand case is **+78.9 % ≈ $85**, a stress value not included in the range. | Potomac Economics, *2025 State of the Market Report for ERCOT* — https://www.potomaceconomics.com/wp-content/uploads/2026/06/2025-State-of-the-Market-Report-for-ERCOT.pdf ; EIA via Utility Dive [SEC] — https://www.utilitydive.com/news/data-center-demand-spike-could-drive-79-ercot-price-hike-in-2027-eia/814804/ ; EIA TIE — https://eia.gov/todayinenergy/detail.php?id=67344 | IMM Jun 2026 (2025 data); EIA 12 Mar 2026 | low **sourced**; high **assumed**; stress **sourced** [SEC] |
| Ancillary services + uplift + ERCOT admin | 2 | 4 | 2025: AS **$0.39** + uplift **$1.38** + ORDC adder $0.02 = **$1.79**. The ERCOT admin fee (~$0.5) and a buffer for AS-cost reversion bring the low to $2. AS was several times higher before 2024; the high allows for that. | Potomac Economics 2025 SOM (above) | Jun 2026 | **sourced** (2025 values) + **assumed** buffer |
| Capacity | 0 | 0 | ERCOT is energy-only. Scarcity value is carried in energy prices through the ORDC, so it is not double-counted here. | — | — | structural |
| Retail/QSE margin, shaping, fixed-price risk premium | 2 | 8 | Premium a retail supplier charges to fix price for a flat 250 MW block. Not retrieved. | — | — | **assumed** |
| Transmission (4CP) | 4.9 | 10 | **Low:** Oncor TCRF **$40,742.58/MW-yr** → $4.90. **Base:** ERCOT postage-stamp wholesale rate **$68.55/kW-yr** (2025; +121 % since 2013) → **$8.24**. **High:** $10, allowing for TCOS growth from the Permian 765 kV build (assumed). A load that avoids all four 4CP intervals could cut this to ≈ 0, but SB 6 and PUCT Project 58484 are reviewing 4CP allocation. | NRG comments, PUCT Project 58484 — https://www.nrg.com/assets/documents/energy-policy/nrg-comments-on-transmission-cost-recovery-puct-staff-rfc-1-090925.pdf ; Texas Commercial Plans [SEC-weak] — https://texascommercialplans.com/daily-market-news/texas-4cp-season-2026-peak-hours-setting-2027-transmission-charges/ | Sep 2025; 13 Jul 2026 | **sourced** rates → **derived** $/MWh; high **assumed** |
| TDSP customer / metering at transmission voltage | 0 | 1 | Small fixed charges spread over 2.08 TWh. | — | — | **assumed** |
| Load-funded interconnection + SB 6 fees | 1.2 | 5.5 | SB 6 / PUC Project 58481 fee **$50,000/MW** (= $12.5 M for 250 MW → $0.61/MWh annualized), plus security of $50,000/MW (20 % refundable). Facilities: substation and line, $25–100 M → $1.22–4.90. | ERCOT Senate B&C update — https://www.ercot.com/files/docs/2026/04/01/ERCOT_LargeLoad_Update_April2026_B-C_-Hearing.pdf | 1 Apr 2026 | fee **sourced**; facilities capex **assumed** → **derived** |

**Sum, Case G:** low = 37 + 2 + 2 + 0 + 4.9 + 0 + 1.2 = **$47.1/MWh**. High = 65 + 4 + 8 + 0 + 10 + 1 + 5.5 = **$93.5/MWh**. **→ $47–94/MWh.**
*With the EIA stress energy price ($85) instead of $65, the high becomes **$113.5/MWh**.*

**Cross-check:** EIA Texas average industrial retail price, YTD through Jun 2026 = **6.65 ¢/kWh = $66.5/MWh**. Source: EPM Table 5.6.B as reported by Data Center Scope [SEC], https://datacenterscope.com/power/electricity-cost-by-state/ (4 Sep 2026). It falls inside the range. ✓

### 2.2 Case N — grid wires + firm nuclear PPA

| Component | $/MWh low | $/MWh high | Basis | Source | Date | Provenance |
|---|---|---|---|---|---|---|
| Nuclear PPA (energy + attributes) | 80 | 115 | **No ERCOT nuclear PPA price has been disclosed.** Vistra–Amazon Comanche Peak: 1.2 GW, 20 yr, start 2027, price undisclosed. Proxy = the range from deals in other markets: Constellation's own front-of-meter guidance of **$80–88**, up to the Crane estimate of **$110–115** (Jefferies). Applying a PJM/MISO price range to ERCOT is an assumption. | Utility Dive (Comanche Peak) — https://www.utilitydive.com/news/vistra-texas-data-center-pause-comanche-amazon-earnings/827434/ ; Utility Dive (Constellation guidance) — https://www.utilitydive.com/news/meta-constellation-ppa-could-be-first-of-many-deals-for-existing-reactors/750567/ ; Investing.com (Jefferies, Crane) — https://investing.com/news/stock-market-news/microsoft-may-pay-constellation-premium-in-three-mile-island-power-agreement-jefferies-says-3628908 | 10 Aug 2026; 12 Jun 2025; 23 Sep 2024 | **sourced** [SEC] analyst estimates; ERCOT applicability **assumed** |
| Basis / shape / outage replacement | 0 | 5 | Generator-node vs load-zone price spread, plus replacement energy during refuelling. | — | — | **assumed** |
| AS + uplift + admin | 2 | 4 | as Case G | as above | | sourced + assumed |
| QSE / scheduling fee | 0 | 3 | | — | — | **assumed** |
| Transmission (4CP) | 4.9 | 10 | as Case G | as above | | derived |
| TDSP customer | 0 | 1 | as Case G | | | assumed |
| Interconnection + SB 6 fees | 1.2 | 5.5 | as Case G | as above | | derived |

**Sum, Case N:** low = 80 + 0 + 2 + 0 + 4.9 + 0 + 1.2 = **$88.1**. High = 115 + 5 + 4 + 3 + 10 + 1 + 5.5 = **$143.5**. **→ $88–144/MWh.**

**ERCOT regulatory notes that affect the comparator but are not priced above:**
- SB 6 makes curtailment of grid-tied loads ≥ 75 MW mandatory in emergencies. Grid supply in ERCOT is therefore **not fully firm** (carried from Track F findings, 17 Sep 2026).
- The Governor's 3 Aug 2026 audit exempts campuses with their own on-site power (Track F).

---

## 3. PJM (Dominion zone, Virginia)

Dominion is a **bundled** utility. A 250 MW data center there would take service under the new **GS-5** class, not buy directly at PJM prices. The table below builds a **market-equivalent** cost from PJM components and then checks it against the bundled retail level. GS-5 per-kWh rates were **not** found in any retrieved source.

### 3.1 Case G — grid supply (market-equivalent)

| Component | $/MWh low | $/MWh high | Basis / conversion | Source | Date | Provenance |
|---|---|---|---|---|---|---|
| Energy | 50 | 68 | **Low:** 2025 PJM load-weighted average LMP **$50.73** (energy component of total price $49.28; 2024 was $33.74). **Mid:** Dominion's estimate of current PJM spot **6.28 ¢/kWh = $62.8**. **High:** EIA Feb-2026 STEO puts PJM's 2027 high-demand case at **+$2.60 (= +4 %)**, which implies a baseline of ≈ **$65**. The high is $68. **No Dominion-zone 2025 average LMP was retrieved.** | Monitoring Analytics, *2025 State of the Market Report for PJM* — https://www.pjm.com/-/media/DotCom/committees-groups/committees/mc/2026/20260424-special/2025-annual-state-of-the-market-report-for-pjm.pdf ; Virginia Business [SEC] — https://virginiabusiness.com/virginia-data-center-growth-drives-dominion-fuel-costs/ ; EIA TIE — https://eia.gov/todayinenergy/detail.php?id=67344 | Mar/Apr 2026; 11 Aug 2026; 12 Mar 2026 | low **sourced**; $65 **derived** (2.60/0.04); high **assumed** |
| Capacity | 13.4 | 21 | BRA RTO clearing prices: 2025/26 **$269.92** (DOM LDA separated at **$444.26**); 2026/27 **$329.17**; 2027/28 **$333.44** (DOM = RTO, no LDA adder, 6,516.6 MW short of the reliability requirement, 14.4 % IRM vs 20 % target); 2028/29 **$325** (at cap, 6,831 MW short, first RTO-wide shortfall). **Low:** $325 × 365/(8760 × 0.95) = $14.25, × k 0.94 = **$13.4**. **High:** DOM separation like 2025/26 ($444.26 → $19.5 at k = 1, $21.4 at k = 1.10) or backstop-procurement cost allocated to new large loads → **$21**. | PJM 2027/28 BRA report — https://www.pjm.com/-/media/DotCom/markets-ops/rpm/rpm-auction-info/2027-2028/2027-2028-bra-report.pdf ; PJM 2028/29 release — https://www.pjm.com/-/media/DotCom/about-pjm/newsroom/2026-releases/20260714-pjm-capacity-auction-procures-138318-mw-of-generation-resources.pdf ; Enel (2025/26 zonal) [SEC] — https://www.enelnorthamerica.com/insights/blogs/pjm-2025-2026-BRA-results ; Calpine (2026/27) [SEC] — https://calpinesolutions.com/2025/12/18/ | Jul 2024 – Jul 2026 | prices **sourced**; $/MWh **derived**; k and backstop **assumed** |
| Transmission (NITS + RTEP/TEC) | 9.2 | 16 | **Low:** DOM NITS **$75,876.81 + $541.18 (underground) = $76,418/MW-yr** (eff. 1 Jun 2025) → **$9.18**. **High:** PJM-wide 2025 transmission service charges averaged **$15.73** across all load. RTEP/TEC charges, the June 2026 rate update and direct assignment of transmission costs to data centers (SCC order) push toward that figure. | PJM NITS rates — https://www.pjm.com/-/media/DotCom/markets-ops/settlements/network-integration-trans-service-june-2025.pdf ; IMM 2025 SOM (above) | 1 Jun 2025; Mar 2026 | **sourced** → **derived**; high bounded by sourced average |
| Ancillary + PJM admin + other | 4 | 6 | 2025 PJM total-price components: ancillary **$1.10** + admin **$0.67** + other **$2.81** = **$4.58**. | IMM 2025 SOM | Mar 2026 | **sourced** + buffer **assumed** |
| Supplier / utility margin, risk premium | 2 | 8 | | — | — | **assumed** |
| Distribution / customer charges at transmission voltage | 0 | 2 | | — | — | **assumed** |
| Load-funded interconnection + GS-5 collateral carrying cost | 1.2 | 8.5 | Facilities $25–100 M → $1.22–4.90. Dominion's average substation cost was **$25 M** (2023). **GS-5 collateral** is reported as **$1.5 M/MW** → $375 M for 250 MW. Carrying it as a letter of credit at 1–2 %/yr costs **$1.8–3.6/MWh**. The collateral figure comes from a single secondary source and has **not** been checked against SCC order PUR-2025-00058. | Data Center Frontier [SEC] — https://www.datacenterfrontier.com/energy/article/33013010/dominion-virginias-data-center-cluster-could-double-in-size ; Forbes [SEC-weak] — https://www.forbes.com/sites/daraabasiita/2026/06/09/virginia-now-makes-data-centers-post-15-million-a-megawatt/ | 2023; 9 Jun 2026 | **derived** from sourced + **assumed** |

**Sum, Case G:** low = 50 + 13.4 + 9.2 + 4 + 2 + 0 + 1.2 = **$79.8**. High = 68 + 21 + 16 + 6 + 8 + 2 + 8.5 = **$129.5**. **→ $80–130/MWh.**

**Cross-checks:**
- PJM IMM total wholesale cost 2025 = **$82.67/MWh**: energy 49.28, capacity 13.09, transmission 15.73, ancillary 1.10, admin 0.67, other 2.81. This is a load-average with no retail margin or distribution. Capacity in 2025 reflected half a year at $28.92 and half at $269.92. With 2026/27 onward at the ~$329 cap, the same build gives roughly **$90+**. This is consistent with the lower-middle of the range. ✓
- EIA Virginia average industrial price, YTD Jun 2026 = **10.08 ¢/kWh = $100.8/MWh**. Pennsylvania = **10.91 ¢**. Both via Data Center Scope [SEC] from EPM Table 5.6.B. Both sit inside the range. ✓
- One consultant page gives "**$70–100/MWh**" all-in for new NoVa facilities (gpuleaseindex.com, Mar 2026, [SEC-weak]). The same page computes capacity at "$33/MWh" for a 100 MW facility, which is arithmetically wrong (correct ≈ $14.4). Treat that page as unreliable.

**Pennsylvania variant (not summed):** PPL zone NITS is **$108,778/MW-yr → $13.07/MWh**, about $4 above DOM. Pennsylvania has retail choice, so Case G is closer to a literal market purchase there.

**Dominion GS-5 terms that affect risk, not the $/MWh average** (sourced, SCC final order 25 Nov 2025, effective **1 Jan 2027**):
- Threshold: ≥ 25 MW (and ≥ 75 % LF per Inside Climate News).
- Minimum bill: **85 %** of contracted T&D demand and **60 %** of generation demand.
- Contract term: **14 years**.
- At 95 % LF the minimum bill does not bind in normal operation. It *does* bind if the SMR alternative is later added behind the meter: the T&D minimum continues regardless.
- Sources: AAF — https://www.americanactionforum.org/insight/virginias-new-data-center-electricity-rate-class/ (8 Jan 2026); Inside Climate News — https://insideclimatenews.org/news/07012026/virginia-regulators-approve-new-dominion-rates/

### 3.2 Case N — grid wires + firm nuclear PPA

| Component | $/MWh low | $/MWh high | Basis | Source | Date | Provenance |
|---|---|---|---|---|---|---|
| Nuclear PPA (energy + capacity + attributes) | 80 | 115 | **Talen–Amazon (Susquehanna):** up to 1,920 MW, 17 yr to 2042, **$18 B** notional, "up to **$1.4 B** annual revenue at full capacity", covers **energy and capacity**, 2 %/yr escalator from 2028. Implied: $1.4 B / (1,920 MW × 8,760 h × CF). CF 1.00 → **$83.2**; 0.95 → **$87.6**; 0.90 → **$92.5**. **Constellation guidance** for front-of-meter deals: **$80–88**. **Crane (Microsoft):** Morgan Stanley **$98**, Jefferies **$110–115**. | POWER Magazine — https://www.powermag.com/talen-amazon-launch-18b-nuclear-ppa-a-grid-connected-ipp-model-for-the-data-center-era/ ; Utility Dive — https://www.utilitydive.com/news/meta-constellation-ppa-could-be-first-of-many-deals-for-existing-reactors/750567/ ; Investing.com — (Crane URL in §2.2) | Jun 2025; 12 Jun 2025; 23 Sep 2024 | Talen $/MWh **derived**; others **sourced** [SEC] analyst estimates |
| Basis / shape / outage replacement | 0 | 5 | | — | — | **assumed** |
| Residual capacity exposure | 0 | 5 | The PPA's capacity may not match the obligation exactly (k, FPR). Backstop-procurement cost allocation is unknown. | — | — | **assumed** |
| Transmission (NITS + TEC) | 9.2 | 16 | as Case G | | | derived |
| Ancillary + admin + other | 4 | 6 | as Case G | | | sourced |
| Supplier fee | 0 | 3 | | — | — | **assumed** |
| Distribution / customer | 0 | 2 | | — | — | **assumed** |
| Interconnection + collateral | 1.2 | 8.5 | as Case G | | | derived |

**Sum, Case N:** low = 80 + 0 + 0 + 9.2 + 4 + 0 + 0 + 1.2 = **$94.4**. High = 115 + 5 + 5 + 16 + 6 + 3 + 2 + 8.5 = **$160.5**. **→ $94–161/MWh.**

---

## 4. MISO (South — Entergy Louisiana, LRZ 9)

**Why MISO.**
- **MISO South is where hyperscale AI campuses are being built right now.** Meta Hyperion in Richland Parish, LA is served by Entergy under a **20-year ESA**, with **~7.5 GW of new CCGT**, **2.5 GW** of solar/wind/storage/uprates and **240 mi of 500 kV**. Source: Pelican Institute [SEC] — https://pelicanpolicy.org/energy/entergys-new-mega-deal/
- **MISO has a real nuclear-to-data-center PPA with an analyst price.** Meta–Clinton, in MISO Zone 4, is estimated at **≈ $70/MWh** (Jefferies).
- **It is a third market design.** MISO uses a seasonal capacity auction, and its southern utilities are vertically integrated. ERCOT is energy-only; PJM has a forward capacity market.

**Why not the others.**
- **SPP:** cheap wind energy, but less large-load evidence was retrievable.
- **CAISO:** high-priced and not a credible siting market for a 250 MW AI campus.

### 4.1 Case G — grid supply (market-equivalent)

| Component | $/MWh low | $/MWh high | Basis / conversion | Source | Date | Provenance |
|---|---|---|---|---|---|---|
| Energy | 40 | 58 | MISO 2025 all-in price ≈ **$53** (+67 % y/y). Of that, energy is **≈ $47**. That component was read from a figure through a summarizer, so **verify** it. Ancillary + uplift were only **$0.07**. EIA STEO 2027 baseline average across hubs other than ERCOT is **$48**. **No Louisiana Hub annual average was retrieved.** The range is set around these. | Potomac Economics, *2025 MISO SOM* (MISO BOD Markets Committee, 1 Jul 2026) — https://cdn.misoenergy.org/20260701%20Markets%20Committee%20of%20the%20BOD%20Item%2004%20State%20of%20the%20Market%20Report765607.pdf ; EIA TIE — https://eia.gov/todayinenergy/detail.php?id=67344 | Jul 2026; Mar 2026 | all-in **sourced**; energy split **sourced (verify)**; range **assumed** |
| Capacity (PRA-equivalent) | 5.1 | 10.5 | 2026/27 PRA annualized: Zone 9 **$123.12**, Zones 8/10 **$116.06**, Zones 1–7 **$126.19** /MW-day. Summer Z9 was **$412.10**. 2025/26 annualized: **$212–217**. Derived at k = 0.94–1.10: $116 → **$4.8–5.6**; $217 → **$9.0–10.5**. | Enel [SEC] — https://www.enelnorthamerica.com/insights/blogs/miso-2026-2027-capacity-auction-results ; Utility Dive — https://www.utilitydive.com/news/miso-capacity-auction-nerc/818797/ | 15 May 2026; 29 Apr 2026 | **sourced** → **derived** |
| Transmission (Sched. 9 + Sched. 26/26A) | 5.2 | 12 | Entergy Louisiana Schedule 9 was **$3.60/kW-month in 2021** ($43.2/kW-yr → **$5.19**). MISO zonal rates rose ~18 %/yr then. MCR projected Ameren Illinois at $9.78/kW-mo by 2026 (→ $14.1). **The 2026 ELL rate was not retrieved.** The high allows ~+80 % escalation plus $1–3 of MTEP/MVP regional charges. | MCR Group — https://www.mcr-group.com/wp-content/uploads/2024/07/MCR-paper_MISO-Transmission-Rates-in-Joint-Zones_digital.pdf | Jul 2024 (2021 rates) | low **sourced (stale)** → **derived**; high **assumed** |
| Ancillary / uplift / MISO admin | 0.5 | 2 | 2025 AS + uplift **$0.07** plus MISO admin. | IMM 2025 SOM | Jul 2026 | sourced + **assumed** |
| Utility margin / non-fuel cost recovery | 2 | 8 | Bundled-utility return on the incremental rate base built to serve the load. | — | — | **assumed** |
| Distribution / customer | 0 | 2 | | — | — | **assumed** |
| Load-funded interconnection | 1.2 | 4.9 | $25–100 M facilities, annualized. | — | — | **assumed** → derived |

**Sum, Case G:** low = 40 + 5.1 + 5.2 + 0.5 + 2 + 0 + 1.2 = **$54.0**. High = 58 + 10.5 + 12 + 2 + 8 + 2 + 4.9 = **$97.4**. **→ $54–97/MWh.**

**Cross-checks:**
- EIA Louisiana average industrial price, YTD Jun 2026 = **6.75 ¢/kWh = $67.5/MWh**; Mississippi = **7.66 ¢**. Both via Data Center Scope [SEC]. Inside the range. ✓
- **Important caveat for MISO South:** a new 250 MW load at Entergy is served under a bespoke ESA, priced at the **incremental** cost of dedicated new generation (the Meta model), not at the PRA. Replacing energy + capacity with Lazard v19's unsubsidized CCGT LCOE of **$51–129/MWh** (Jul 2026) gives an **incremental-cost bound of ≈ $60–158/MWh**. Arithmetic: 51 + 5.2 + 0.5 + 2 + 0 + 1.2 = 59.9; 129 + 12 + 2 + 8 + 2 + 4.9 = 157.9. **The market-equivalent range is the honest *average-cost* comparator. The new-build range is the honest *marginal-cost* comparator.** D2 should state which one it uses. Lazard source: Utility Dive — https://www.utilitydive.com/news/renewables-remain-cheapest-lcoe-rising-lazard/825443/ (16 Jul 2026).

### 4.2 Case N — grid wires + firm nuclear PPA

| Component | $/MWh low | $/MWh high | Basis | Source | Date | Provenance |
|---|---|---|---|---|---|---|
| Nuclear PPA | 70 | 115 | Meta–Clinton (MISO Z4), Jefferies **≈ $70**. High = Crane estimate. | Utility Dive (12 Jun 2025), Investing.com (23 Sep 2024) | | **sourced** [SEC] estimates |
| Basis / shape / outage replacement | 0 | 5 | **A Zone 4 PPA serving a Zone 9 load carries cross-zone basis risk.** It could exceed $5 in constrained hours. | — | — | **assumed** |
| Residual capacity exposure | 0 | 3 | | — | — | **assumed** |
| Transmission | 5.2 | 12 | as Case G | | | derived / assumed |
| AS / uplift / admin | 0.5 | 2 | as Case G | | | sourced + assumed |
| Supplier / utility fee | 0 | 3 | | — | — | **assumed** |
| Distribution / customer | 0 | 2 | | — | — | **assumed** |
| Interconnection | 1.2 | 4.9 | as Case G | | | derived |

**Sum, Case N:** low = 70 + 0 + 0 + 5.2 + 0.5 + 0 + 0 + 1.2 = **$76.9**. High = 115 + 5 + 3 + 12 + 2 + 3 + 2 + 4.9 = **$146.9**. **→ $77–147/MWh.**

---

## 5. Queue / time-to-power penalty

Measured as years from a new 250 MW firm-service request (filed ~Q4 2026) to energization.

### 5.1 ERCOT — 3 to 5 years (2 at best)

**Sourced:**
- The large-load queue was **~410 GW** on 26 Mar 2026, ~87 % data centers (ERCOT Senate B&C, 1 Apr 2026). It reached **474 GW** by Aug 2026, ~90 % data centers (Utility Dive, 5 Aug 2026 — https://www.utilitydive.com/news/texas-hits-pause-data-center-interconnections/827046/).
- The Governor's directive of **3 Aug 2026** paused **Batch Zero** classification and study. ERCOT missed the 7 Aug classification date and filed a Good Cause Exception on 10 Aug. The Batch Zero study deadline is **9 Apr 2027**, and verification is expected to take "several months". Only **6** projects are targeted for Q1 2027 and **17** for Q2 2027 (Baker Botts, Aug 2026 — https://www.bakerbotts.com/thought-leadership/publications/2026/august/texas-large-load-interconnection-update---ercot-batch-zero-pause-and-verification-process).
- BNEF estimates **49.8 GW** of data-center load delayed and **$8–15 B** of exposure, with the pause possibly running into the 2027 legislative session (POWER, 6 Aug 2026 — https://www.powermag.com/texas-audit-could-delay-49-8-gw-of-data-center-load-cost-projects-up-to-15-billion-bnef-warns/).
- Vistra's co-located Amazon load at Comanche Peak expects to energize in **2027–28** (Utility Dive, 10 Aug 2026).

**Derived:** a request entering the next batch after Batch Zero is studied in 2027–28, then needs 1–2 years of construction. That gives energization around **2029–31**: **3–5 yr**. 2 yr is plausible only at an existing substation with headroom (assumed).

**F3 used 55 mo (4.6 yr). That is consistent.**

### 5.2 PJM / Dominion — 4 to 7 years

**Sourced:**
- Dominion stated in Aug 2024 that loads **> 100 MW** face **4–7 yr**, up from 3–4 (Energy Connects / Bloomberg — https://www.energyconnects.com/news/utilities/2024/august/data-centers-face-seven-year-wait-for-dominion-power-hookups/).
- The 2026 JLL Global Data Center Outlook gives **7 yr** for a 100 MW connection in NoVa (as reported by ConstructionOwners [SEC] — https://www.constructionowners.com/insights/how-long-it-actually-takes-to-power-a-data-center-in-2026-a-u-s-market-by-market-reality-check).
- Dominion has **53+ GW** of data-center capacity in contracting stages, **~12 GW** under ESAs, and added +5 GW since end-2025 (Q2 2026 call, MarketBeat [SEC] — https://www.marketbeat.com/instant-alerts/dominion-energy-q2-earnings-call-highlights-2026-07-31/).
- PJM is **6.8 GW short** for 2028/29. It plans a **backstop procurement** and a **"connect-and-manage" (non-firm) framework** for large loads (PJM, 14 Jul 2026; Utility Dive, 15 Jul 2026 — https://www.utilitydive.com/news/pjm-capacity-auction-price-cap-reserve-shortfall-grows/825282/).

**Implication:** faster connection in PJM is likely to come as **non-firm** service. That does not meet a 99 %-availability campus as a sole supply.

**F3 used 84 mo (7 yr), the top of the range.**

### 5.3 MISO South — 2 to 5 years (thin evidence)

**Sourced:**
- MISO's ERAS fast-track generation projects with completed agreements are expected online in **2027–28**. Entergy accounts for ~9 GW of ~28 GW, about 70 % of it for data centers (Utility Dive, 29 May 2026 — https://www.utilitydive.com/news/entergy-gas-fired-miso-fast-track-interconnection-eras/821460/).
- The MISO IMM says "some of these large loads may need to be served on a **non-firm basis**" (2025 SOM).

**Not found:** a published request-to-energization duration for an Entergy large load. The 2–5 yr range is **assumed**, anchored on the ERAS timeline and the scale of Entergy's build-out.

**F3's 66 mo for "other ISO" is above this range.** That is not a correction, because the evidence here is thin.

### 5.4 How to use this in D2

- **Do not convert the queue into $/MWh by default.** It is a **schedule** variable. Its cost is the margin lost on compute that is not yet energized, which D3 ($/minute) prices.
- **The penalty that matters is relative:** grid lead time minus SMR lead time. Track F3 found the nuclear path is about **83–100 months** against these interconnect durations, giving **0–1 months** of earlier full output. **The queue does not favour the SMR on speed.** It favours architecture **C (island first)** on *regulatory certainty* only (Track F findings, 17 Sep 2026).

---

## 6. Renewable VPPA overlay (Case G + solar/wind VPPA) — not a firm supply

A virtual PPA is a financial contract for difference. Physical supply is still Case G.

**Net cost per MWh of load** = coverage × (PPA price − market value captured at the project node).

**Sourced PPA prices (LevelTen):**
- **Q4 2025 solar P25 by ISO:** ERCOT **$49.00**, MISO **$64.95**, PJM **$81.03**, CAISO $62.00 (pv magazine USA, 30 Jan 2026 — https://pv-magazine-usa.com/2026/01/30/uncertainty-looms-as-solar-ppa-prices-climb-for-second-straight-quarter/).
- **Q2 2026 continental, market-averaged:** solar **$61.40**, wind **$83.79**. P25: solar **$52.65**, wind **$61.19**. Solar −4.8 % q/q, wind +5.5 % q/q (pv magazine USA, 27 Jul 2026 — https://pv-magazine-usa.com/2026/07/27/solar-ppa-prices-dip-in-q2-while-wind-climbs-as-july-4-tax-credit-deadline-looms-reports-levelten/; LevelTen, 21 Jul 2026 — https://www.leveltenenergy.com/post/levelten-north-american-ppa-price-index-q2-2026).
- Q1 2026 averages: solar $64.49, wind $79.40, the highest since LevelTen began indexing in 2018 (Utility Dive, 17 Apr 2026).
- **Regional wind P25 for 2026 was not retrieved.**

**Assumed:** solar capture 60–90 % of the ATC price.

**Derived, ERCOT example at 100 % annual-volume coverage:**
- Capture = 0.6–0.9 × $37–65 = $22–58.
- Net = $49 − capture = **−$9 to +$27/MWh of load**.

**Implication:** a VPPA overlay changes the delivered cost by an amount that may be **of either sign**. It provides **annual-matched**, not 24/7, clean attributes. **It is not a like-for-like comparator for an SMR.** Case N is.

---

## 7. Open items / what would tighten these ranges

1. **Traded forwards** (ICE ERCOT North ATC, PJM West/DOM Zone ATC, MISO LA Hub, Cal-27/28) to replace the STEO proxy and the assumed highs. Needs an exchange data source not reachable this session.
2. **EIA STEO and EPM tables read directly.** eia.gov was blocked to direct download this session.
3. **Dominion GS-5 tariff sheets** (energy and demand charges, Rider T1), and **verification of the $1.5 M/MW collateral** against SCC PUR-2025-00058.
4. **The 2026 Entergy Louisiana Schedule 9 rate.** The value used dates from 2021.
5. **PJM FPR / zonal scaling factor** for 2027/28 and 2028/29, to replace k = 0.94–1.10.
6. **Any disclosed nuclear PPA price.** All of them are currently analyst estimates. This is the largest single uncertainty in Case N.
7. **Retail fixed-price risk premium** for a 250 MW flat block. Currently assumed $2–8. A broker quote would settle it.
