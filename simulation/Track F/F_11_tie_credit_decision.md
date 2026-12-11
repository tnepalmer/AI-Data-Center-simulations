# F-11 — S7b credits the grid tie, partially, as a regional parameter

**Track F · 28 September 2026 · decision Nathan's, implemented and measured here.**
Code: `smr_bess_sim_v13.py` (`S7B_TIE_CREDIT`, `S7B_TIE_REGION`, `s7b_tie_credit`),
`f11_tie_credit.py`, `f11_rescore.py`, `f11_impact.py`, `f11_e2e_check.py`.
Records: `Track F/f11_tie_credit.json`, `Track F/f11_s7b_by_region.json`, `Track F/f11_impact.json`,
`Track F/f11_e2e_check.json`. Backup: `smr_bess_sim_v13_pre_f11_reference.py`.

Provenance classes: `measured` · `derived` · `sourced` · `assumed`.

---

## 0 · Result in one paragraph

**The reactor ranking cannot be flipped by this decision at any credit value.** Sweeping the
tie credit c from 0 to 1, NuScale's lead over Natrium falls from **7.40 to 1.06 points** and
never reaches zero (`measured`). At the published basis — **ERCOT, c = 0.9956** — it is
**1.09**. Natrium's S7b rises from **29.7 to 93.8** (mean of 27 configurations); NuScale's
stays at **100.0** (it needs no import at reduced operations); **BWRX-300's stays at 0.0**,
because its S7b island collapses in the first minutes and decision A5.3 zeroes a collapsed
island whatever the energy balance says. That last point **corrects F2-b's upper-bound table**,
which showed BWRX-300 rising to 73.4 and its mean by +7.41: that table read the raw adequacy
terms and did not apply A5.3. The correct BWRX-300 effect is **zero**.

The regional result is sharper than expected: **every steady-state (firm) service gives
c ≈ 0.996–0.998**, so the three studied regions are indistinguishable once the campus holds
firm service. **The only case where the tie is materially worth less is PJM's Interim NITS**
(c = 0.908, band 0.48–0.995) — a *transitional* service, like architecture C's islanded
interim, and on a firm-capacity basis it is worth nothing.

## 1 · What was decided

| | |
|---|---|
| **Decision** | S7b credits the grid tie in architecture A at an expected-delivery fraction c that is a **regional parameter**. Architecture B gets c = 0 by construction. |
| **Alternatives** | Zero credit, stated as a design posture (no re-run; F3's 1.0 changed to match) · full credit (c = 1). |
| **Why** | F2-b §5: the adequacy scorer took no architecture argument, so the grid-parallel architecture was scored across its most grid-dependent scenario as though it had no grid, while F3's schedule model gave the same tie full credit. Ninth instance of one decision living in two layers with opposite answers. Both ends are wrong in both studied regions (F3's own regulatory findings). |
| **Published basis** | **ERCOT, c = 0.9956 — a CHOSEN POLICY, not a model output.** The lowest-credit *steady-state* service among the studied regions, so the sweep of record carries the conservative end of what architecture A gets for its life. One constant (`S7B_TIE_REGION`) switches it. |
| **Revisit if** | the FERC paper hearing sets PJM co-location curtailment terms; site selection lands on a weak or single-circuit interconnection; ERCOT's large-load rules change when the legislature reconvenes (Jan 2027). |

## 2 · The credit, and every input's provenance

**c = 1 − u_phys − κ · h_curt / 8760** — the expected fraction of an S7b outage's import
requirement the tie delivers. **Expected-energy basis**, because the term it feeds
(`ad_unserved`) is itself expected energy.

| Input | Value (band) | Provenance | Basis |
|---|---|---|---|
| u_phys — tie physical unavailability | 0.001 (0.0002–0.005) | `assumed` | a single 138 kV tie, ~9 h/yr; not taken from NERC TADS |
| κ — weather common cause | 10 (1–30) | `assumed`, sign `sourced` | South Texas Project Unit 1 tripped at 05:37 on 15 Feb 2021, four hours into ERCOT's firm load shed — so κ > 1 is evidenced; its size is not measured |
| **ERCOT** h_curt | 3.0 h/yr (2.4–3.3) | `sourced`, partial | SB 6: new large loads ≥ 75 MW interconnected after 31 Dec 2025 are curtailable **only during firm load shed**. Rotating outages four times in ERCOT's history (1989, 2006, 2011, 2021); Uri dominates (EEA3 01:20 15 Feb → normal ops 10:36 19 Feb 2021). The 1989/2006/2011 durations are not individually sourced |
| **PJM interim** h_curt | 80 h/yr (40–150) | `assumed`, anchored | FERC's Dec 2025 order: Interim NITS is non-firm and curtails **in advance of** system emergency conditions until network upgrades are in service. Anchor: PJM ran six load-management events in summer 2025. Terms are still in FERC's paper hearing |
| **PJM firm** h_curt | 0.5 h/yr (0.1–2) | `assumed`, anchored | PJM firm load shed is rare and local (Aug 2025: ~20 MW for 28 min) |
| **Other ISO** h_curt | 1.0 h/yr (0.5–4) | `assumed`, anchored | MISO and SPP shed load for a few hours in Feb 2021 |

| Region / service | c | band | firm-capacity basis |
|---|---|---|---|
| **ERCOT (published basis)** | **0.9956** | 0.9837–0.9995 | 0.9956 |
| PJM, Interim NITS | **0.9077** | **0.4813–0.9952** | **0** |
| PJM, firm NITS | 0.9984 | 0.9882–0.9998 | 0.9984 |
| Other ISO, firm | 0.9979 | 0.9813–0.9997 | 0.9979 |

Applied as `unserved_eff = (1 − c)·unserved_island` and `import_eff = (1 − c)·import_required`.
The first is **slightly pessimistic** — when the tie drops mid-outage the storage is still full —
and the direction is stated rather than hidden.

## 3 · Measured effect — sweep of record, 81 configurations

| c | NuScale best | Natrium best | BWRX-300 best | margin NuScale − Natrium |
|---|---|---|---|---|
| 0 (pre-F-11) | 78.663 | 71.263 | 60.613 | **7.400** |
| 0.4813 (PJM interim, low end) | 78.663 | 74.313 | 60.613 | 4.350 |
| 0.9077 (PJM interim) | 78.663 | 77.023 | 60.613 | 1.640 |
| **0.9956 (ERCOT — published)** | **78.663** | **77.573** | **60.613** | **1.090** |
| 1.0 (full credit) | 78.663 | 77.603 | 60.613 | 1.060 |

S7b by reactor at the published basis: NuScale 100.0 (unchanged) · **Natrium 91.4–98.0, mean
93.8** (was 26.7–34.9, mean 29.7) · BWRX-300 0.0 (unchanged, A5.3). **27 of 648 records change,
all Natrium S7b.** The top configuration — NuScale 4×77 + CleanSource flywheel 42.5 MW +
Megapack 48u — and its score are unchanged.

**Consequence for A6.0-a (settled by F4/F5):** the reactor order holds for every credit in
[0, 1]. F-11 is the tightest sensitivity the recommendation has faced — tighter than module
independence — and it still holds by **1.06 points at the limit**. That margin is now small
enough that a reviewer should be told it exists: **on a grid-parallel campus with firm service,
NuScale and Natrium are within about a point of each other**, and NuScale's lead rests on the
transient scenarios, not on S7b.

## 4 · Verification

| Check | Result |
|---|---|
| **Off-path proof** — re-score every stored S7b record (`full/runs`, `runs_A`, `runs_B`) at region `none`; require bit-equality on weighted score, verdict, band and every adequacy term | **243 records × 13 fields, 0 mismatches** (`measured`). Also proves S7b's score is a pure function of the stored record — A2.6-d §8's constraint applies to the *transient* scorer only |
| **End-to-end** — run S7b through the real pipeline (arm A, ERCOT) for one configuration per reactor and compare with the re-scored record | **3/3 equal** (NuScale 100.0, BWRX-300 0.0, Natrium 94.7) |
| **Derivation guard** — `f11_tie_credit.py` asserts the scorer's constants equal its output | PASS |
| **Baseline reproduction** — c = 0 reproduces the published 78.663 / 71.263 / 60.613 and the 7.40 margin | PASS |
| **Regression suite** | see the F-int closure note |

The pre-F-11 stores are kept: `full/runs_pre_F11_20260928`, `full/runs_A_pre_F11_20260928`.

## 5 · F3 aligned — the time-to-power model's 1.0 is retired

F3 set grid-tied availability to 1.0 to favour the grid-tied comparator. It now takes the same c.
Grid-tied dark hours = reactor-outage hours × (1 − c) (`derived`):

| Reactor (islanded dark h/yr) | ERCOT | PJM interim | PJM firm / other ISO |
|---|---|---|---|
| NuScale VOYGR-4 (105) | 0.5 | 9.7 | 0.2 |
| BWRX-300 / Natrium (465) | 2.0 | 42.9 | 0.7–1.0 |

> **Corrected 14 Oct 2026 (Track D audit).** NuScale's islanded figure is **25.6 h/yr, not 105**: 105 is the per-unit scram figure, and F5 later showed only 4.2–8 % of scrams are site-wide (0.067–0.128 campus-dark events/yr × 262.5 h). On that basis NuScale's row is **0.1 / 2.4 / 0.04**, and its 10-month PJM interim costs **21 − 2 = 19 dark hours**, not 88 − 8 = 80. The single-unit row is unchanged. C's case in PJM gets stronger, not weaker.

**F3's conclusion is unchanged** — the schedule saving is 0–1 months in every cell; that result
is about the clocks, not availability. **Architecture C's interim penalty shrinks slightly**: in
PJM, where an architecture-A campus would itself sit on Interim NITS for years, NuScale's
10-month islanded interim costs **88 − 8 = 80 dark hours** against the grid-tied comparator,
not 88. **This strengthens C**, in the one region where C was argued hardest.

## 6 · What this does not establish

1. **κ is not measured.** Its sign is evidenced; its size is a choice. At κ = 30 ERCOT's credit
   is still 0.984 and the order still holds.
2. **PJM's interim terms are not yet set** — FERC's paper hearing on the co-location services was
   still open in the sources consulted. The 80 h/yr is an anchored assumption.
3. **Expected energy is not firmness.** A reliability planner counting capacity would give a
   non-firm service zero. That is the "firm-capacity basis" column, and for PJM interim it
   returns the pre-F-11 figures exactly.
4. **Mode 3 (repair-limited outages, days to weeks) is still in no layer** — unchanged caveat.

## 7 · Sources

- Baker Botts, *Texas Senate Bill 6: Understanding the Impacts to Large Loads and Co-located
  Generation* (Jul 2025) — curtailment only during firm load shed for new large loads.
- FERC, *Fact Sheet: FERC Directs Nation's Largest Grid Operator to Create New Rules…* (Dec 2025);
  K&L Gates, *FERC Orders PJM to Reform Tariff for Co-Located Generation and Load* (Jan 2026) —
  Interim NITS and Non-Firm Contract Demand curtailment terms.
- ERCOT, *ERCOT's use of Energy Emergency Alerts* (one-pager) — rotating outages 1989, 2006, 2011.
- UT Austin Energy Institute, *The Timeline and Events of the February 2021 Texas Electric Grid
  Blackouts* (Jul 2021) — EEA3 and load-shed timestamps.
- Atomic Insights, *South Texas Project Unit 1 tripped at 0537 on Feb 15, 2021*.
- PJM Inside Lines, *2025 in Review* — six load-management events in summer 2025; the Aug 2025
  ~20 MW / 28 min load-shed directive.
