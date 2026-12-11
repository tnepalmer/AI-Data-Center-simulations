# FAIL 2: site water. Adiabatic or dry-only? (7 Oct 2026)

**Closes open question FAIL 2** (layer 7, "outside the electrical design").

**The question:** A1.6 found the campus consumes **313 acre-ft/yr** (386,513 m³, WUE 0.240 L/kWh_IT) with adiabatic-assisted dry coolers. A priced dry-only option eliminates that water for **+7.3 MW** (design PUE 1.113 → 1.146) and **+54,030 MWh/yr**. Which is the design basis, and is the water a blocker?

A1.6 priced avoided water at $50/MWh, i.e. **$6.99/m³**. That used grid power. On this campus the marginal MWh comes from the reactor's own headroom (load-follow, G-8), so it is re-priced below.

## 1 · What dry-only costs

| Marginal energy source | $/MWh | Dry-only $/yr | Implied $/m³ of avoided water | Basis |
|---|---|---|---|---|
| Reactor headroom, LEU (NuScale, BWRX-300) | 12.2–15.4 (fuel + VOM) | **$0.66–0.83 M** | **$1.71–2.15** | `sourced` INL 2024 via `trackd_model` |
| Reactor headroom, HALEU (Natrium) | 21.2–39.3 | $1.15–2.12 M | $2.96–5.49 | `derived` (trackd_model) |
| Grid import, ERCOT (A1.6's basis) | 37–65 | $2.0–3.5 M | $5.17–9.09 | `sourced/assumed` D2-b |

**Plus a power-system cost that A1.6 flagged and never priced:**
- the +7.3 MW raises the island load the reactor and storage carry;
- it adds about **+8 MW of grid-forming inverter** where the inverter is sized on the transfer (BWRX-300, 1.1 × campus MW), at $176–388/kW → **$1.4–3.1 M one-off**;
- it raises the non-sheddable cooling floor in the C3 critical-load curve.

At 8 halls the 7.3 MW fits inside every reactor's headroom (NuScale 58 MW, BWRX-300 50 MW, Natrium 95 MW). **At the G5 above-rating sizes there is no headroom:** it becomes imported energy (A) or shed GPU time (B).

## 2 · What the water costs

| Source | $/m³ | Campus water bill |
|---|---|---|
| Texas municipal industrial tariff (Freeport, eff. 1 Oct 2025: $2.23–3.45 per 1,000 gal) | **0.59–0.91** | **$0.23–0.35 M/yr** |

Sourced: City of Freeport, TX, Industrial Water Rates. This is a single-utility example, not a statewide figure.

## 3 · Decision FAIL 2 (recorded)

**Design basis: adiabatic-assisted dry coolers (WUE 0.24 L/kWh). The dry-only option is retained and is exercised by the site, not by the design.**
- On price, adiabatic wins by **2–6×** on reactor headroom, and by up to 15× against grid power.
- In absolute terms both are **$0.2–3.5 M/yr** against an all-in cost of power above $500 M/yr. **Under 0.5 % either way.** The water decision does not move the economics.
- **What decides it is availability, not price.** Texas projects a 4.8 million acre-ft water shortage, and data-centre demand there could reach 29–161 billion gallons a year by 2030 (HARC, Jan 2026). In a basin where a water right cannot be had at any price, dry-only is exercised. It costs about +$1–3 M/yr plus about $1.4–3.1 M of inverter.
- **Siting criterion added:** a firm supply of **313 acre-ft/yr** (adiabatic), or the dry-only option.

## 4 · The water question that actually matters is the reactor's condenser

This was carried since 4 Sep in project memory, and is now on the record. **A wet-cooled 250 MWe reactor consumes about 5.5 M m³/yr, ~14× the campus** (about 2.5 L/kWh at a 34–36 % thermal efficiency, `assumed` from published bands). The public argument about data-centre water is aimed at the smaller term.

- **Dry condenser cooling** for the reactor costs about +50 % on the heat-rejection plant and 1–1.2 % of output to fans (`assumed`, published bands).
- It also derates on hot days by **2–5 % (5–12 MWe)**, exactly when the campus chiller duty peaks. That is an **adverse ~20 MW swing**, comparable to one UFLS stage.
- This is a reactor-island and site decision (Phase 6). It is recorded as a **siting criterion and a hot-day reserve-margin input**, not as a campus cooling question.
- **Natrium's higher-temperature cycle is a water advantage** that nothing in the project credits yet. It needs a sourced thermal-efficiency figure before it is claimed.

## 5 · Status

**FAIL 2 is closed:** design basis chosen, option priced, siting criterion written.

**Not done, deliberately** (outside electrical engineering, per the 4 Sep scoping): water chemistry, ZLD, hydrology, permitting law.

**Sources:**
- [City of Freeport, TX: Industrial Water Rates](https://fbgtx.org/673/Industrial-Water-Rates)
- [HARC: Thirsty data, the hidden water and energy costs of Texas' data center boom (Jan 2026)](https://harcresearch.org/news/thirsty-data-the-hidden-water-and-energy-costs-of-texas-data-center-boom/)
- Project: `Track A/A1_6_pue_wue_verification.md`, `Track D/trackd_model.py`, `Track A/A1_3_cooling_load_derivation.md`
