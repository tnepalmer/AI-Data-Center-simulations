# D0-c — Can the post-scram shed land in ≤ 20 ms? (shed-mechanism research)

**Track D · gate item D0-c · 1 Oct 2026 · desk research only (no simulation, no bench test)**
Provenance classes: `sourced` (a number a vendor, standard or paper publishes) · `derived` (arithmetic on sourced numbers) · `assumed` (my engineering estimate; no source found). Where a vendor publishes **no number**, the table says so.

---

## 0 · The question, and one scope correction

Decision D-2 adopted a post-scram shed by direct transfer trip that must remove load **≤ 20 ms after the reactor trip signal** (C2.4: each extra 20 ms costs ~140 MW of inverter). D-2 recorded the hypothesis that MV breakers (3–5 cycles) cannot do it, so the shed must be electronic at the rack.

**Scope correction to carry forward.** In the C2.4 / C3-relay / D0-b runs, **58.7 MW is the GPU load that is *retained*** (the emergency checkpoint), not the amount shed. The 20 ms shed removes the GPU load *above* 58.7 MW, i.e. probably **well over 100 MW**; 25 MW is the size of a UFLS stage / one hall. The mechanism verdict below does not depend on the MW figure, but the actuator count and the cost do, and a throttle-only shed does not remove 100 % of a rack (see §4).

---

## 1 · Verdict

**≤ 20 ms from trip signal to load removed is plausible on paper with documented equipment, but it is not demonstrated, and the margin is somewhere between ~14 ms and zero depending on terms no vendor publishes.**

- **The actuator is not the problem.** Solid-state breakers interrupt in **< 25 µs** (ABB SACE Infinitus, 1000 VDC / 2.5 kA, commercial). Even a GPU hardware power brake acts in about **5 ms** in one published server design. The actuator uses at most a quarter of the budget.
- **The signal path is the problem.** The commercial fast load-shed controllers advertise **15–20 ms to *issue* the shed command** (GE Vernova PowerNode < 15 ms, ABB PML630 ≤ 20 ms, SEL ICLT < 20 ms to output contacts closed). The older SEL systems quote **30–50 ms excluding breaker time**. A general-purpose load-shed controller in the loop uses the whole 20 ms before anything opens. **This path fails.**
- **A pre-armed direct transfer trip can fit.** The scram is a known binary event and the shed blocks are fixed in advance, so no load-shed computation is needed. Trip contact → one protection IED → IEC 61850 GOOSE Type 1A (≤ 3 ms class) → row-level output → solid-state breaker on the 800 VDC (or 415 VAC) row feed comes to **~6 ms best case and ~20 ms worst case** (§3). Only the GOOSE class, the SSCB interrupt time, a 2 ms logic cycle and a < 5 ms contact time are `sourced`. RPS output time, SSCB command-input latency and converter input-current lag are `assumed`.
- **The hypothesis in D-2 needs one amendment.** Electronic shed does not have to be *at the rack*. It has to be **solid-state**. A row-level SSCB on the LV/800 VDC distribution meets the time, removes 100 % of the load, and needs far fewer actuators than racks. **"Power-shelf disable" has no documented fast external input:** the ORv3 PSKILL pin is a hot-swap pin, Sync_Stop is internal to the shelf, and the TOR emergency shutdown is a network command scheduled by Unix time. NVIDIA documents a GB200 shelf power-brake chain but publishes no timing for it.
- **Software capping is out by 2–3 orders of magnitude.** NVIDIA's own power service works on a **1 s** compliance window, explicitly does not establish a 50 ms result, and waits **10 s** for telemetry after a reduction.

**Recommendation for the gate:** carry D-2 as **"achievable, unproven; margin 0–14 ms"**. It is not closed until a hardware-in-the-loop test of trip input → GOOSE → SSCB opening, plus a converter-input current trace, measures the assumed terms. Breakers stay as the backup layer (60 ms MV, ~35 ms + arcing LV ACB).

---

## 2 · Mechanism table

| # | Mechanism | Response time | Acts on | Source URL | Source date | Provenance |
|---|---|---|---|---|---|---|
| R1 | GPU HW power brake (generic PCIe **PWRBRK#** pin, server PSU-alarm driven) | "whole frequency reduction operation … within **5 ms**" (vs ~50 ms via OS); power falls to ~**1/4** | GPU core clock / power (throttle, job survives) | https://patents.google.com/patent/US20230035371A1/en | 2023 (pub.) | sourced (one OEM server patent, **not NVIDIA GB200**) |
| R2 | NVIDIA GPU "HW Power Brake Slowdown" (external brake assertion, e.g. by PSU) | **no timing published**; clocks cut "by a factor of 2 or more" | GPU core clocks | https://docs.nvidia.com/deploy/archive/R550/nvml-api/group__nvmlClocksEventReasons.html | 2024-03-12 | sourced (behaviour); timing: **none** |
| R3 | GB200 NVL72 power-shelf **power-brake chain** (RJ45 daisy-chain between the 8 shelves) | **no timing published**; no external-input spec published | rack (all trays) | https://docs.nvidia.com/dgx-superpod/reference-architecture-scalable-infrastructure-gb200/latest/dgx-superpod-components.html | undated (current RA) | sourced (existence only) |
| R4 | Software power cap (NVIDIA DPS / Redfish / NVML) | compliance window **1 s**; "DPS does not establish a 50 ms measurement-compliance result"; default telemetry wait after a reduction **10 s** | GPU power limit | https://docs.nvidia.com/datacenter/dps/versions/latest/guides/concepts/power-compliance.html | undated (2026 docs) | sourced. **Seconds, not ms** |
| R5 | GB200 power smoothing (min power floor, ramp-down rate, stop delay) | floor up to **90 % TDP**; ramp rate set in W/s | GPU (deliberately *slows* ramp-down) | https://arxiv.org/html/2508.14318v1 | 2025-08 | sourced. **Works against a shed** (§4) |
| R6 | GB300 NVL72 power smoothing + shelf energy storage | **65 J/GPU**; floor, idle time and ramp-down rate configurable, **no ms figures** | shelf input power (decouples grid from GPU) | https://developer.nvidia.com/blog/how-new-gb300-nvl72-features-provide-steady-power-for-ai/ | 2025-07-28 | sourced; timing **none** |
| R7 | ORv3 HPR v2 PSU **PSKILL** pin | "Quick shut down Output", **no max delay specified**; a hot-swap short pin, grounded on the shelf board | PSU DC output (hard drop, job lost) | https://www.opencompute.org/documents/open-rack-v3-hpr-v2-12kw-psu-module-spec-v1-0-0-pdf | 2026-06-12 (Rev 1.0.0) | sourced; timing **none**; not an external control input |
| R8 | ORv3 HPR v2 **Sync_Stop** (shelf-internal bus) | 10 ms negative pulse (window 5–20 ms), then latch-off; triggered by busbar over-temperature or a **TOR emergency-shutdown command executed at a scheduled Power_Off_Unix_Time** | all PSUs on the shelf (hard drop, latched) | same as R7 | 2026-06-12 | sourced; the TOR command path is a **network command, untimed** |
| R9 | ORv3 BBU takeover on AC loss | AC_Loss asserted after **4–5 ms** validation; BBU output in range **within 5 ms**; PSU hold-up **20 ms** at 100 % load | rack rides on battery (grid-side load removed, GPU keeps running) | https://www.opencompute.org/documents/open-rack-v3-hpr-v2-72kw-power-shelf-spec-v1-0-0-pdf | 2026-06-12 | sourced. **Only if a BBU is fitted.** No GB200 reference doc shows one |
| R10 | Vertiv PowerDirect 3000 33 kW shelf (GB200/GB300) | **no enable/inhibit or turn-off timing published**; control via Modbus/Redfish | shelf | https://www.vertiv.com/4a7752/globalassets/shared/vertiv-powerdirect-3000_datasheet_global-english_dc-0060.pdf | 2026-09 | sourced; timing **none** |
| S1 | IEC 61850-5 GOOSE Type 1A trip, transfer class TT6 | **≤ 3 ms** (TT5 10 ms, TT4 20 ms) | message transfer IED→IED | https://selinc.com/api/download/104201 | 2014-03 | sourced (secondary summary of IEC 61850-5) |
| S2 | Measured GOOSE relay-to-relay | **≤ 4 ms** (SLIs), **≤ 5 ms** (protective relays); event → mitigation application < 14 ms | message | same as S1 | 2014-03 | sourced (SEL measurements) |
| S3 | SEL MIRRORED BITS (serial relay-to-relay) | **1 ms** at 38.4 kbaud; SELOGIC update 4–5 ms | hardwire-equivalent bits | https://selinc.com/api/download/3036 | undated (legacy SEL-2100) | sourced |
| S4 | SEL relay output contacts (standard / high-current) | pickup **< 5 ms** | trip circuit | https://selinc.com/api/download/2846 | undated | sourced |
| S5 | GE Vernova **PowerNode** fast load shed (GOOSE) | "trigger load shedding in **less than 15 ms**" from detected loss of infeed; 128 groups, "1000's" of loads | shed command | https://www.gevernova.com/grid-solutions/sites/default/files/2025-09/PowerNode-Load-Shedding-Brochure-EN-33203-Hybrid-202504-R002.pdf | 2025-09-03 | sourced (excludes actuation) |
| S6 | ABB PML630 / ReliaGrid load shedding | "guaranteed … command generation time of up to **20 ms** from disturbance detection" | shed command | https://new.abb.com/medium-voltage/packaging-and-solutions/digital-systems/solution-center-products/power-management-cpms/load-shedding-controller-pml630 | product page (PML630 "not active since 2024") | sourced (excludes actuation) |
| S7 | SEL ICLT contingency load shed | event detection → trip contacts closed **< 20 ms** "for most systems" | trip contacts | https://selinc.com/api/download/blt3bc6306033977b9b/?lang=en-us&download=new | 2013 | sourced (excludes breaker) |
| S8 | SEL POWERMAX (UCSD microgrid) | logic every **2 ms**; round trip **< 40 ms** | shed command | https://selinc.com/api/download/112981 | 2016-06-23 | sourced |
| S9 | SEL integrated PMS (Red Dog mine) | round trip **30–50 ms** *excluding* breaker | shed command | https://selinc.com/api/download/135487/ | 2021-10 | sourced |
| S10 | Reactor-protection-system trip output → isolated contact/fiber to non-safety IED | **no source found**; assumed 2–5 ms | signal origin | — | — | **assumed** |
| B1 | MV vacuum breaker, ABB VD4 36/40.5 kV | opening ≤ **45 ms**, arcing ≤ 15 ms, total break ≤ **60 ms** (at rated supply; ≤ 75–105 ms at minimum supply) | MV feeder | https://library.e.abb.com/public/e31258fd962145d2b85f0a6da6b51302/MA_VD4-36-40-5%20kV(EN)-_1VCD601314.pdf | 2014 | sourced |
| B2 | IEEE C37.04 rated interrupting time | 5 cycles (83 ms) preferred; 3-cycle (50 ms) designs common | MV breaker class | https://electrical-engineering-portal.com/rating-definitions-applied-to-medium-voltage-circuit-breaker | undated | sourced (secondary) |
| B3 | LV air circuit breaker, ABB Emax 2, shunt opening release YO | opening time **35 ms**, plus arcing | LV unit-sub main/feeder | https://resources.ipd.com.au/Flipbook/Sace_Emax_2_Catalogue/files/basic-html/page110.html | undated catalogue | sourced (arcing not given) |
| B4 | ABB Is-limiter (pyrotechnic current limiter, to 40.5 kV) | 5–10 ms current flow, **triggers only on i and di/dt, no external command**, single-shot inserts | MV fault current | https://library.e.abb.com/public/d06f1243f60c44318a1494a28b4cd637/Is-limiter_EN.pdf | undated | sourced. **Not usable for a commanded shed** |
| B5 | ABB **SACE Infinitus** SSCB, 1000 VDC, 800–2500 A | breaking **< 25 µs** (brochure); "about 20–50 µs" (ABB news) | LV DC feeder (800 VDC row) | https://www.abb.com/global/en/company/innovation/news/one-of-a-kind ; https://cdn-static.bizzabo.com/bizzabo.users.files/166875/677853/26905689/109.261%20SACE%20Infinitus_SACE%20Infinitus%20Interactive%20Brochure_Final.pdf | 2022-10-17 / undated | sourced. **Remote-open input latency: none published** |
| B6 | Atom Power digital (SiC) breaker, UL 489, LV AC | "cuts it off in **10 µs**" | LV AC branch/feeder | https://spectrum.ieee.org/atom-power-is-launching-the-era-of-digital-circuit-breakers | ~2019 | sourced (press interview) |
| B7 | MV solid-state breaker (15–35 kV AC) | **no commercial product found**; ORNL thyristor SSCB 1.4 kV DC < 50 µs, "isn't ready for commercial use" | — | https://techstrong.it/?p=92499 | 2025-09-02 | sourced (absence) |

---

## 3 · End-to-end latency budget

t = 0 is the reactor trip signal. "Load removed" means current stops at the converter input on the campus bus that the grid-forming inverter sees.

### Path B (best candidate): pre-armed DTT → GOOSE → row-level SSCB

| Term | Best | Worst | Basis |
|---|---:|---:|---|
| 1. RPS trip → isolated output to DTT IED input (incl. input debounce) | 2 ms | 5 ms | **assumed** (no RPS interface source) |
| 2. DTT IED logic (fixed shed table, no computation) | 1 ms | 4 ms | 2 ms logic cycle `sourced` (S8); range **assumed** |
| 3. GOOSE Type 1A publish → row I/O subscriber | 3 ms | 5 ms | ≤ 3 ms class `sourced` (S1); ≤ 5 ms measured `sourced` (S2) |
| 4. Row I/O output → SSCB trip input | 0.1 ms | 5 ms | contact < 5 ms `sourced` (S4); solid-state output ~0.1 ms **assumed** |
| 5. SSCB command-input processing | 0.1 ms | 1 ms | **assumed** (ABB gives no remote-open latency) |
| 6. SSCB interruption | 0.025 ms | 0.05 ms | `sourced` (B5) |
| **Total** | **≈ 6 ms** | **≈ 20 ms** | `derived` |
| **Margin to 20 ms** | **≈ +14 ms** | **≈ 0 ms** | `derived` |

Removing the electromechanical contact from term 4 (solid-state output, or GOOSE straight into an SSCB controller) puts the worst case near **15 ms (+5 ms)**. That is the design move with the largest payoff.

### Path A: same signal chain → rack GPU power brake (throttle, jobs survive)

Terms 1–4 as above (≈ 6–19 ms), then:
- rack brake-input fan-out to the 8 shelves: **no NVIDIA number** (R3)
- GPU brake response ≈ **5 ms** (R1, a non-NVIDIA design)
- shelf input-power response: **no number**, and fights the power-smoothing floor and ramp limiter (R5/R6)

**Total ≈ 11 to > 25 ms. It removes only ~50–75 % of the braked racks' power (`derived` from "clocks ÷ ≥ 2" and "~1/4 power").** Not a closed path.

### Path C: commercial fast load-shed controller → breakers

Controller **15–20 ms to command** (S5–S7), plus actuation. With an MV breaker that is ≈ 75–80 ms; with an LV ACB ≈ 50–55 ms + arcing; with an SSCB ≈ 15–21 ms (`derived`). **Fails, or lands on the line even with an SSCB.** It only works if the controller's detection stage is bypassed by a pre-armed trip.

---

## 4 · Risks and caveats

1. **Converter input lag (largest unquantified term).** "Load removed" at the inverter terminals is not the same as GPU power falling. Power drops at the AC/DC (PFC) or 800 VDC front end only as fast as its control loop lets it, and the bulk capacitance carries the load in the meantime. No vendor publishes an input-current response to a brake. An upstream SSCB avoids this (it cuts input current directly). Any throttle path inherits it. **Needs a measured trace.**
2. **Power smoothing works against a shed.** GB200's minimum power floor (up to 90 % TDP) and the ramp-down limiters on GB200/GB300 exist to *stop* fast power drops. The shed must override or bypass them. A throttle-based shed on smoothing-enabled racks may never fall below the floor.
3. **Hard drop vs throttle.** An SSCB or PSU kill drops the rack abruptly: jobs are lost, and NVLink domains spanning the block crash. That is acceptable for load D-2 already gives up (non-checkpoint), but **the shed blocks must align with NVL72/job boundaries** so no checkpoint-writing rack sits on a shed feeder. A throttle keeps state but removes only part of the power.
4. **The BBU changes the meaning of the shed.** If ORv3 BBUs are fitted (R9), opening the rack's AC/DC input removes grid-side load in µs *while the GPUs keep running on battery*. That could make the whole fleet checkpoint-capable. It needs a BBU (not in the NVIDIA GB200 reference) and a battery duration I have not verified.
5. **Load rejection overvoltage.** Removing >100 MW in microseconds is a large load rejection on an inverter-formed island: voltage overshoot and DC-link overvoltage on the grid-forming inverter. C2.3 studied voltage on a 33 ms step. **A µs step needs its own check.**
6. **Dependability / security.** A single DTT into many SSCBs is a common-mode point: a spurious trip sheds >100 MW. Use redundant GOOSE (PRP/HSR) and 2-of-2 or 2-of-3 trip-signal voting. Voting costs about one logic cycle.
7. **Nuclear interface.** Taking a signal out of the reactor protection system needs qualified isolation (safety to non-safety). Its latency is unsourced (term 1). The turbine-trip / generator-breaker contact may be easier to license as the trigger.
8. **SSCB maturity at scale.** Infinitus is commercial at 1000 VDC / 2.5 kA (≈ 2 MW per device at 800 VDC, `derived`). Shedding ~150 MW therefore needs ~75 devices, or ~13 per 25 MW block (`derived`). No MV AC SSCB is commercial (B7).

---

## 5 · Cost indicators

| Item | Indicator | Source | Class |
|---|---|---|---|
| LV digital/SSCB breaker vs mechanical | "**2 to 5 times** as much as a mechanical breaker" (Atom Power CEO, ~2019) | https://spectrum.ieee.org/atom-power-is-launching-the-era-of-digital-circuit-breakers | sourced (dated, vendor claim) |
| ABB SACE Infinitus unit price | **none found** | — | — |
| Fast load-shed controller systems (GE PowerNode, ABB, SEL POWERMAX) | **none found**; brochures say "cost-effective" with no figures | S5, S6, S8 | — |
| SSCB $/kW (DOE/ARPA-E, IEEE IAM 2023 techno-economic paper) | **no figures in accessible text**; ARPA-E BREAKERS target is ≤ 500 µs, ≥ 99.97 % efficiency, with no cost target shown | https://www.energy.gov/sites/default/files/2024-05/2024%20DOE%20DCCB%20Workshopz_%20Kizilyalli%20Enslin%20and%20Johan%20Enslin.pdf | — |

For D1 CAPEX, treat the shed system as **budgetary quote required** and do not invent a number.

---

## 6 · What would close D0-c

1. **Vendor RFIs (numbers that are not published):** ABB Infinitus remote-open input latency; NVIDIA/OEM GB200/GB300 shelf power-brake input spec and timing, plus input-current response; Vertiv/Delta shelf inhibit timing; RPS-vendor (GEH BWRX-300) isolated trip-output timing.
2. **HIL bench:** a contact input → GOOSE (one switch hop) → SSCB opening, timestamped. This measures terms 2–6 directly.
3. **Model check:** a µs 100+ MW load rejection on the grid-forming inverter (voltage / DC-link).

---

### Sources consulted with no usable timing figure
- HPE GB200 NVL72 QuickSpecs (2026-09-08 v6): 6–8 × 33 kW shelves, per-shelf PMC, **EDPp ≈ 192 kW (1.5× TDP)**, no brake timing — https://www.hpe.com/us/en/collaterals/collateral.a50009224enw.html
- NVIDIA DGX GB200 user guide (hardware) — https://docs.nvidia.com/dgx/dgxgb200-user-guide/hardware.html
- NVIDIA 800 VDC ecosystem blog (2025): rack swings 30 %→100 % "and back again in milliseconds"; no shed mechanism — https://developer.nvidia.com/blog/building-the-800-vdc-ecosystem-for-efficient-scalable-ai-factories
- Graphcore C600 PWRBRK (clock to 550 MHz, 185 W → < 100 W; no timing) — https://docs.graphcore.ai/projects/c600-power-thermal-control/en/latest/pwrbrk-function.html
- OCP ORv3 HVDC-LVDC 100 kW shelf (±400 VDC in, 2026-02-20): no shutdown timing — https://www.opencompute.org/documents/orv3-hvdc-lvdc-100kw-power-shelf-spec-1-0-0-pdf
- PCIe CEM spec PWRBRK# timing: **could not access** (download hosts blocked). The CEM requirement is unverified here.
- IEC 61850-5 performance-class P1 (10 ms) value: **not verified** from a source in this session. Only TT6 = 3 ms is sourced.
