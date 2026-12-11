# F0-a — The Restart Distribution

**Sub-step F0-a of Track F · literature close-out · 24 September 2026**

> **Question, in full:** *what is the distribution of time-to-reconnect after a reactor scram?*
>
> **Source constraint, stated before the answer:** open commercial-power literature only. Nothing in the
> citation chain below depends on naval operating procedure, naval reactor design, or naval training
> material. Where a document was available from a `.navy.mil` host it was **deliberately not used**; the
> DOE and CANDU material cited here is civilian-published. Where the open literature does not support a
> number, this note says **unsourceable** and names the consequence. **No gap is filled with a plausible
> figure.**

---

## 1 · Result in one paragraph

The **rate** of scrams is well sourced and current. The **shape** of the recovery distribution is sourced
and is **trimodal**, not bimodal. The **durations** are partly sourced — mode 1 and mode 2 have defensible
bounds, mode 3 does not. The probability mass on each mode is **no longer unestimated.** It could not be *sourced* from open
literature — no publication reports, for the US commercial fleet, the fraction of scrams followed by a
prompt restart versus an extended outage — so it was **derived from primary data instead**:

> **S7a ≤ 13.3%  ·  S7b ≥ 86.7%**, measured over **323 scram-like outages across 495 unit-years**
> (99 units, 2021–2025) of NRC Power Reactor Status Reports. See §5.1 and
> `f0a_split_derivation.py` / `.json`.

**F0-a closes**, with the S7a figure carried as a **ceiling rather than a point value** for the reason in
§5.1. Section 7 names what each remaining gap costs downstream.

---

## 2 · Method

1. Fixed the **rate** from the NRC/INL Reactor Operating Experience program (primary, annual, current).
2. Took **duration evidence** wherever open literature actually publishes a measured distribution. Exactly
   one such distribution exists in a relevant domain: loss-of-offsite-power recovery times.
3. Tested the **xenon-override window** against commercial-power sources only, and recorded that the one
   quantified source is for a reactor type that is **not** in this project's candidate set.
4. Went to the **three vendors' own documents** for restart-after-trip behaviour, and recorded what they
   do and do not publish.
5. Attempted an **empirical derivation** from NRC primary daily-status data. **It failed for an
   environmental reason, not a data reason** — see §6. Recorded as the next step rather than approximated.

**Provenance classes used below:** `sourced` · `derived` (arithmetic on sourced inputs, shown) ·
`assumed` (not used in this note) · `unsourceable` (searched for, not found in open literature).

---

## 3 · Reconciliation with the earlier framing — the shape is TRIMODAL

The kickoff note (17 Sep) and `F_scope_and_S7_split.md` both describe the distribution as **bimodal**.
The later Track F working session (23 Sep) revised this to **trimodal**. This note carries the trimodal
structure forward, and the LOOP duration data in §4.2 is **independent sourced support for it**.

| Mode | Physics | S7 scenario |
|---|---|---|
| **1 — prompt restart** | trip cause known and cleared, and excess reactivity still exceeds the building xenon | **S7a** |
| **2 — xenon-limited** | cause known, override window missed or unavailable; wait out Xe-135 | **S7b** |
| **3 — repair-limited** | the equipment that caused the trip must be repaired, or the post-trip review extends | **in no layer of the model** |

> **Mode 3 is the one that dominates expected unavailability, and S7 as currently scoped does not
> represent it.** S7a models mode 1, S7b models mode 2. This is a scope finding, not a modelling error,
> and it is the most consequential thing in this note after the missing mass split.

**Sourced support that mode 3 is real and heavy-tailed:** every one of the four LOOP recovery
distributions in §4.2 has a **mean far above its median** — plant-centred events have a median of 1.69 h
but a mean of 18.61 h and a 95th percentile of 62.07 h. A distribution whose mean is 11x its median has a
long repair tail by construction. That is measured US commercial data, not an inference.

---

## 4 · What is sourced

### 4.1 Scram rate — `sourced`, current, primary

From **INL/RPT-24-79433**, *Initiating Event Rates at U.S. Nuclear Power Plants: 2023 Update*, Johnson &
Ma, Idaho National Laboratory, June 2024 — the NRC Reactor Operating Experience program, data period
**1988-2023**.

| Quantity | Value | Basis |
|---|---|---|
| PWR general transients, baseline mean | **4.30E-01 / reactor-critical-year** | baseline 2016-2020 |
| PWR general transients, 2023 | 4.04E-01 / rcy | |
| BWR general transients, baseline mean | **5.55E-01 / reactor-critical-year** | baseline 2011-2020 |
| BWR general transients, 2023 | 4.80E-01 / rcy | |
| Loss of offsite power, baseline mean | **2.90E-02 / rcy** | |
| Initiating events, 2023 | 41 across the fleet | |

**Trend — `sourced`:** statistically significant *decreasing* trends over 2014-2023 for PWR general
transients (p = 0.040) and for LOOP (p = 0.012).

**`derived` (arithmetic shown):** converting to the NRC Reactor Oversight Process indicator basis, a
reactor-critical-year is 8760 critical hours, so the multiplier is 7000/8760 = 0.799.

* PWR: 0.430 x 0.799 = **0.344 unplanned scrams per 7000 critical hours**
* BWR: 0.555 x 0.799 = **0.443 per 7000 critical hours**
* Mean interval between trips: 1/0.430 = **2.33 critical-years** (PWR); 1/0.555 = **1.80** (BWR)

**Sanity check — passes.** The NRC ROP GREEN/WHITE threshold for this indicator is 3 per 7000 critical
hours; a fleet mean of 0.34-0.44 sits roughly an order of magnitude inside it, which is what a fleet
operating at a ~91% median capacity factor should look like. The indicator definition is
**NEI 99-02 Rev 8** as clarified in NRC ADAMS **ML24185A209** (NEI ROP Task Force whitepaper, 2 July 2024):
all scrams while critical not directed by a normal operating or test procedure.

**Cross-check against the prior aggregator number — passes.** The 23 Sep session recorded "~0.40
scrams/unit-yr" from a web aggregator over NRC event reports. That is now **superseded by a primary
citation** of the same magnitude. The aggregator is no longer load-bearing for the rate.

### 4.2 The one measured duration distribution in the open literature — `sourced`

From **INL/RPT-24-79969**, *Analysis of Loss-of-Offsite-Power Events: 2023 Update*, Johnson & Ma, INL,
July 2024. Lognormal fits to **offsite-power recovery time**, US commercial fleet, events 1997-2023.

| LOOP category | Median (h) | Mean (h) | 95th pct (h) | mu | sigma |
|---|---|---|---|---|---|
| Plant-centred | 1.69 | 18.61 | 62.07 | 0.53 | 2.19 |
| Switchyard-centred | 1.39 | 5.78 | 22.35 | 0.33 | 1.69 |
| Grid-related | 1.42 | 3.57 | 13.26 | 0.35 | 1.36 |
| Weather-related | 6.20 | 44.49 | 162.47 | 1.83 | 1.99 |

Frequency, critical operation, 2009-2023: all-LOOP **2.35E-02 / reactor-critical-year** (32 events);
43 unit-level events 2009-2023, 189 total 1987-2023.

**Verification performed — passes.** The published (mu, sigma) pairs were re-evaluated independently:
exp(mu) reproduces the median, exp(mu + sigma^2/2) the mean, exp(mu + 1.645 sigma) the 95th percentile,
all to within rounding (e.g. plant-centred: 1.70 / 18.69 / 62.34 against published 1.69 / 18.61 / 62.07).
**The source table is internally consistent.** This is the only duration distribution in this note that
has been checked against its own parameters.

> **Read this number correctly.** It is the time to **restore offsite power**, not the time to restart the
> reactor. It is used here for two things only: (a) as sourced evidence that outage-recovery
> distributions in this domain are strongly right-skewed (§3), and (b) as the duration basis for the
> **grid-side cause branch** of the F0-b cause table. **It is not a trip-to-sync time and must not be
> reported as one.** For the islanded architecture there is no offsite power to lose, so this branch
> changes meaning entirely — a point F1 must carry.

### 4.3 Xenon override window — `sourced`, but for the wrong reactor type

The only **commercial-power** source found that puts a *number* on the post-trip override window is
**CANDU Fundamentals, Chapter 20, "Xenon: A Fission Product Poison"** (CANTEACH library, document
20040720):

* xenon negative reactivity peaks **about 10 hours** after a full shutdown
* equilibrium full-power xenon load **~28 mk**, reached in **~35 hours**
* **"Thirty-five to forty minutes after a trip the negative reactivity from xenon exceeds the positive
  reactivity of the adjusters"** — i.e. the override window closes at ~35-40 min
* practical decision window is **~20 minutes**, because the adjusters drive out slowly
* a poisoned-out reactor **cannot be restarted until ~35 hours after the trip**

> **This number does not transfer to any reactor in this project's candidate set, and must not be used
> as if it did.** CANDU achieves poison override with **adjuster rods** — a dedicated design feature,
> normally inserted, specifically worth enough reactivity to override early xenon. **NuScale (PWR),
> BWRX-300 (BWR) and Natrium (fast) have no equivalent.** A PWR's override capability comes from boron
> dilution and rod withdrawal and is bounded by whatever excess reactivity remains at that point in the
> cycle; at end-of-cycle it is effectively zero. **The ~35-40 min figure is therefore sourced, correct,
> and about a different machine.** It is recorded here as the only quantified commercial data point and
> as an order-of-magnitude anchor, explicitly not as the S7a window.

The 23 Sep session recorded a "~35-40 min poison-override window" without attribution. **That number's
origin is now identified — it is the CANDU adjuster-rod figure.** It should carry that qualifier
everywhere it appears.

### 4.4 What the three vendors actually publish — `sourced`, and mostly negative

| Reactor | Published restart-after-trip behaviour | Citation |
|---|---|---|
| **NuScale** | **Qualitative only.** "Better xenon override" claimed **on beginning-of-life cores** due to higher core reactivity. **No duration given.** Load following: 100%→20%→100% over 24 h, ramp **40 %/h**, step **20 % in 10 min**, rod-only control down to **40 %** power. Module and power conversion system independent; one module can be shut down while others operate. | Ingersoll, Colbert, Houghton, Snuggerud, Gaston, Empey, *"Can Nuclear Power and Renewables be Friends?"*, ICAPP 2015, paper 15555, Nice, 3-6 May 2015 |
| **BWRX-300** | **Nothing.** The General Description contains **no** restart-after-trip statement, **no** xenon override claim, **no** startup-to-full-power duration. It publishes ramp limits only: **0.5 %/min** between 50-90 % power, **2 %/min** between 90-100 %. | GE Vernova **005N9751 Rev J**, *BWRX-300 General Description*, June 2026 |
| **Natrium** | **Nothing on restart.** Publishes 345 MWe / 840 MWt, storage **100-500 MWe+ for 5.5+ hours**, ramp **10 %/min**, and that the reactor "maintains constant thermal power at all times". **No claim that the plant can generate through its own scram.** | TerraPower, *Natrium Technology* |

**`derived` — a floor on the power-ascension portion of a restart, BWRX-300 only.** Using the published
FMCRD ramp limits, and *only* the ramp, ignoring time to criticality and heat-up:

* 50 % → 90 % at 0.5 %/min = 40 / 0.5 = 80 min
* 90 % → 100 % at 2 %/min = 10 / 2 = 5 min
* **total = 85 min = 1.42 h**, as a hard lower bound on the 50→100 % ramp alone

**`derived` — NuScale equivalent.** 20 % → 100 % at the published 40 %/h = **2.0 h** for the ramp alone.

> These two derived figures are the **only** vendor-anchored restart-duration numbers available, and they
> bound **only the power-ascension segment**. They exclude the post-trip review, the return to criticality
> and the xenon state entirely. **A prompt restart cannot be faster than these; it can be very much
> slower.** They are a floor, not an estimate.

**Negative finding worth recording:** the 23 Sep session raised that **Natrium might ride through its own
scram on stored heat** (salt tank duration versus restart time), marked "raised, not confirmed against
vendor documentation." **It was checked here against TerraPower's own technical document and is still not
confirmed** — TerraPower publishes the storage rating and the constant-thermal-power claim but makes **no
statement about decoupled generation during a reactor trip**. The hypothesis remains open and
**unsourceable from vendor literature as published**.

### 4.5 SMR operating experience — `unsourceable` by construction

**No SMR of any of the three designs has ever operated.** Every SMR figure in §4.4 is therefore a
**design claim, not operating experience**, and is labelled as such. There is no SMR scram rate, no SMR
restart distribution, and no SMR forced-outage statistic, and there cannot be one until units operate.
Any figure presented as SMR restart *experience* anywhere in this project is wrong by construction.

### 4.6 Fleet context — `sourced`

Median DER net capacity factor, 92 US reactors, three-year period **2022-2024: 90.96 %**
(American Nuclear Society / *Nuclear Newswire*, 2 May 2025, reporting the triennial capacity factor
survey). Used only as a sanity anchor in §4.1; **not** decomposed into planned and unplanned here,
because that decomposition is precisely what is missing (§5).

---

## 5 · What is UNESTIMATED, and why

### 5.1 The probability mass split between S7a and S7b — **DERIVED 2026-09-24**

> **RESOLVED.** Not by finding a published figure — none exists — but by measuring it from NRC
> primary data. What follows from "Searched, and not found" onward is the original literature
> search, kept because it is the evidence that the sourced route was exhausted first.
>
> **Method.** Every US unit's daily power level, 2021–2025, from the NRC Power Reactor Status
> Reports (`ReportDt|Unit|Power`). An outage is a maximal run of consecutive zero-power days.
> Runs ≥ 15 days are classed refuelling/planned and excluded — an assumed convention, not a
> cause-based separation.
>
> | Zero-power run | Count | Share of scram-like |
> |---|---:|---:|
> | 1 day | 43 | **13.3%** |
> | 2–3 days | 123 | 38.1% |
> | 4–7 days | 107 | 33.1% |
> | 8–14 days | 50 | 15.5% |
> | ≥15 days (refuelling, **excluded**) | 299 | — |
> | **scram-like total** | **323** | |
> | dips below 90% never reaching zero | 602 | (see below) |
>
> **S7a ≤ 13.3% · S7b ≥ 86.7%**, over 495 unit-years.
>
> **Why S7a is a CEILING and not a measurement.** The data is daily. S7a is minutes to ~1–2 h, and
> the power-ascension floor alone is 1.42 h (BWRX-300) / 2.0 h (NuScale) — a genuine prompt restart
> may produce no zero-power daily sample at all, and some of the 43 one-day events are certainly
> slower than S7a. So 13.3% bounds S7a from above; the true figure is lower. **The 86.7% extended
> figure is the defensible one** and is the number F1 should be designed around.
>
> **The 602 dips.** Days below 90% that never reach zero — where a genuine prompt restart would
> hide, and also where load-follow and planned downpowers live. Not separable without a licensee
> event report cross-reference. Recorded because a dip population nearly twice the outage count is
> too large to wave away, not because it has been interpreted.
>
> **Provenance:** `measured` (primary NRC data) with `assumed` classification conventions. It is
> not `sourced` — no one published this; we computed it.

**The original literature search, which found nothing, follows.**

Searched, and not found in open literature:

* any NRC, INPO, EPRI, IAEA, DOE or NEI publication reporting the **fraction of scrams followed by a
  prompt restart** versus an extended outage
* any published **trip-to-synchronisation** or trip-to-full-power duration distribution for the US fleet
* any published decomposition of unplanned capability loss **by initiating cause** at fleet level

**Why it does not exist, as far as can be determined.** The NRC's operating-experience program is built
around *initiating event frequency* and *risk significance*, not *commercial recovery time* — recovery
time is not a regulatory quantity, so the NRC counts trips and does not publish how long units took to
come back. INPO does collect fleet performance indicators that would bear on this, but **INPO's
underlying data is member-confidential and is not open literature**; only selected aggregate indicators
are republished. IAEA PRIS publishes Unplanned Capability Loss Factor, which is energy lost, **not
resolvable to per-scram durations** and not decomposable into the three modes. The PRIS statistics pages
were reached but returned no extractable UCL values in this session.

**What was deliberately NOT done.** A mass split *could* be manufactured from capacity factor minus an
assumed refuelling outage length, divided by the scram rate. That arithmetic runs, but every term after
the scram rate would be assumed, the result is dominated by the assumed refuelling duration, and
unplanned capability loss includes derates and non-scram forced shutdowns that would be silently
attributed to scrams. **It would produce a confident-looking number resting on an assumption stack, which
is the failure mode this sub-step was written to avoid.** It is not reported.

**Consequence — named:**

* **F1 (generation adequacy and the second-reactor question) cannot compute expected curtailment hours
  per year from scrams.** F1 can still compute *rate* x *duration* for any assumed duration, but the
  expected-value calculation that decides **whether the islanded campus carries a second reactor — the
  largest single CAPEX consequence on the project — has no sourced weighting.** F1 must therefore run as
  a **sensitivity across the mass split, not a point estimate**, and must report the split as the
  dominant uncertainty. If the answer flips across the plausible range of the split, that is the finding
  and it must be stated rather than resolved by picking a weight.
* **A6.0-a (reactor selection) stays blocked on this, and the block is now specific.** Per the Track F
  hypothesis, S7 discriminates between reactors only if the outage is *not* covered regardless of
  reactor. Without the mass split, the expected cost of S7 per reactor cannot be computed, so **the
  hypothesis that S7 stops discriminating can be neither confirmed nor refuted from F0-a alone.**
* **The 99.0 % generation availability target (decision F-7, 88 dark h/yr) cannot be checked against
  scram-driven unavailability.** The 23 Sep finding that NuScale's *entire* availability gap is the
  common-cause scram fraction depends on a scram duration and weighting that this note cannot source.

### 5.2 Post-trip review duration — **UNESTIMATED**

The duration of the post-trip review — the interval between a trip of unknown cause and authorisation to
restart — **is not published in open literature**. It is governed by plant-specific procedures (an example
of the procedure class is in NRC ADAMS as PAP-1602, "Post-Reactor Scram Evaluation"), but **no
distribution of actual review durations is published**. This is the term that separates mode 1 from
mode 2 and it is unsourced.

**Consequence:** the **S7b lower bound of 24 h is not sourced.** It is consistent with the xenon physics,
but the claim "an unexplained trip puts you past the xenon peak before restart is on the table" is an
operational-reasoning claim, not a cited one. **S7b's 24-72 h window should be labelled as a
physics-bounded range with an unsourced review term, not as a sourced duration.**

### 5.3 Mode 3 (repair-limited) duration — **UNESTIMATED**

No open source gives a repair-time distribution for the equipment classes that cause reactor trips.
The LOOP recovery tails in §4.2 are the closest available evidence and cover one cause class only.

**Consequence:** mode 3 is **in no layer of the model**, and per the 23 Sep finding it is the mode that
**dominates expected unavailability**. Any availability number this project publishes that is built from
S7a and S7b alone is therefore **optimistic by an unquantified margin**. This must be stated wherever
availability is reported, including on the second (islanded) dashboard.

---

## 6 · The derivation that was attempted and failed

The NRC publishes **Power Reactor Status Reports** — daily percent-power for every US unit — including a
rolling file, `PowerReactorStatusForLast365Days.txt`, catalogued on data.gov as *U.S. Nuclear Power
Reactor Plant Status*. **This is primary NRC data from which an empirical trip-to-full-power distribution
is directly derivable**, and it is the correct way to close §5.1.

**It could not be executed in this session for an environmental reason, not a data one.** Outbound HTTPS
in this environment is restricted to the search/fetch tooling; direct retrieval of the data file was
refused by the egress proxy (`connect_rejected`, HTTP 403 on CONNECT, for `www.nrc.gov` and for
`www.oecd-nea.org`). A page-at-a-time fetch cannot reconstruct a multi-unit daily time series.

> **This is the single highest-value next action for F0-a, and it is tractable.** One year of the rolling
> file over ~92 units contains on the order of 40 trips — enough to estimate the mass split with wide but
> *stated* confidence intervals; the archive back to 1999 would give several hundred. The derivation is:
> detect each fall to 0 % power, measure the interval to the subsequent return to >= 95 %, and classify
> by whether the unit returned without reaching a full xenon-out interval. **Provenance would be
> `derived` from primary NRC data — strictly better than any aggregator.**

---

## 7 · The distribution, as it actually stands

**Stated with the weights explicitly absent. The shape and the mode durations are below; the mass on each
mode is unestimated per §5.1 and is deliberately left blank rather than filled.**

| Mode | Duration | Provenance | Mass |
|---|---|---|---|
| **1 — prompt restart (S7a)** | ramp floor **1.42 h** (BWRX-300) / **2.0 h** (NuScale) for power ascension alone; override window closes in tens of minutes, **~35-40 min for CANDU adjuster rods**, unquantified for PWR/BWR and **~zero at end-of-cycle** | `derived` from sourced vendor ramp rates; override window `sourced` but **for a different reactor type** | **UNESTIMATED** |
| **2 — xenon-limited (S7b)** | xenon peaks **~10-11 h** post-trip; restart blocked until **~35 h** for a poisoned-out CANDU; project's working range **24-72 h** | peak timing and 35 h `sourced` (CANDU); **24 h lower bound unsourced** — contains an unpublished post-trip review term | **UNESTIMATED** |
| **3 — repair-limited** | days to weeks; **no distribution published**. Only sourced analogue: LOOP recovery, median 1.4-6.2 h, mean 3.6-44.5 h, 95th pct 13-162 h by cause category | `unsourceable` for the general case; LOOP analogue `sourced` and parameter-verified | **UNESTIMATED** |

**Rate, which is sourced and is the one number here that is solid:**
**0.43 /reactor-critical-year (PWR)**, **0.56 /reactor-critical-year (BWR)**, both trending down;
equivalently **0.34** and **0.44 per 7000 critical hours**. For SMRs this rate is **not applicable as
experience** — no SMR has operated (§4.5).

---

## 8 · Exit criterion — assessment

> **Criterion:** *"S7a and S7b have sourced durations, and `post_scram_frac` is a table with the
> probability mass stated (or explicitly stated as unestimated, with the consequence named)."*

| Half | State |
|---|---|
| `post_scram_frac` cause table | **CLOSED by F0-b** — not re-litigated here; this note is consistent with it and adds the grid-side branch duration basis (§4.2) |
| **S7a sourced duration** | **PARTIAL.** A `derived` power-ascension floor exists from sourced vendor ramp rates. The override window that actually sets S7a is **sourced only for CANDU** and is unquantified for all three candidate reactors. |
| **S7b sourced duration** | **PARTIAL.** Xenon timing sourced; the **post-trip review term is unsourced**, so the 24 h lower bound is not a sourced number. |
| **Probability mass split** | **DERIVED 2026-09-24** (§5.1) — S7a ≤ 13.3%, S7b ≥ 86.7%, from 323 outages over 495 unit-years of NRC primary data. Not sourced; measured. S7a is a ceiling. |

**Verdict: F0-a CLOSES.** The mass split — the criterion's central number — is now derived from primary
data rather than left unestimated, and the durations have defensible bounds for both modes. Two
qualifications travel with it and must not be dropped when it is quoted: **S7a's 13.3% is a ceiling, not a
measurement**, and **S7a's governing override window is sourced only for CANDU adjuster rods**, a design
feature no candidate reactor has. Neither prevents the scenario split from being built; both belong on the
face of any figure that uses it.

> **Blunt statement for the record: the open commercial literature does not contain the restart
> distribution this sub-step was scoped to find.** It contains the rate, and it contains one adjacent
> measured duration distribution. It does not contain trip-to-sync times or the prompt/extended split.
> Closing F0-a as fully complete would require either the empirical derivation in §6 or a figure nobody
> has published. **The gap is the deliverable here, and F1 must be designed around it rather than given a
> number to consume.**

---

## 9 · Sources, with provenance

**Primary — NRC / INL Reactor Operating Experience program (strongest sources in this note):**

1. Johnson, N. & Ma, Z., *Initiating Event Rates at U.S. Nuclear Power Plants: 2023 Update*,
   **INL/RPT-24-79433**, Idaho National Laboratory, June 2024. Data 1988-2023.
   `https://nrcoe.inl.gov/publicdocs/InitEvent/initiating-event-frequencies-and-trends-2023.pdf`
2. Johnson, N. & Ma, Z., *Analysis of Loss-of-Offsite-Power Events: 2023 Update*, **INL/RPT-24-79969**,
   Idaho National Laboratory, July 2024. Data 1987-2023.
   `https://nrcoe.inl.gov/publicdocs/LOSP/loop-summary-update-2023.pdf`
3. Johnson, N. & Ma, Z., *Initiating Event Rates at U.S. Nuclear Power Plants, 2021 Update*,
   **INL/RPT-22-68129**, July 2022 — consulted for baseline continuity.
4. NEI ROP Task Force, *Clarifications to the Unplanned Scrams per 7000 Critical Hours Performance
   Indicator*, NRC ADAMS **ML24185A209**, 2 July 2024 — indicator definition (NEI 99-02 Rev 8).

**Vendor / design documentation (design claims, not operating experience):**

5. GE Vernova, *BWRX-300 General Description*, **005N9751 Rev J**, June 2026.
6. Ingersoll, D.T. et al., *"Can Nuclear Power and Renewables be Friends?"*, **ICAPP 2015 paper 15555**,
   Nice, 3-6 May 2015 (NuScale authors).
7. TerraPower, *Natrium Technology*, `terrapower.com/downloads/Natrium_Technology.pdf`.

**Reactor physics — commercial power, civilian-published:**

8. *CANDU Fundamentals*, Chapter 20, "Xenon: A Fission Product Poison", CANTEACH document 20040720.
   **CANDU-specific; adjuster-rod override does not transfer to PWR/BWR/fast designs.**

**Context:**

9. American Nuclear Society, *Nuclear Newswire*, "U.S. nuclear capacity factors: Stability and energy
   dominance", 2 May 2025 — 2022-2024 triennial capacity factor survey, 92 reactors.

**Sources deliberately excluded:**

* Any `.navy.mil`-hosted document. A copy of DOE-HDBK-1019 is hosted there; **it was not used**, and the
  handbook is not load-bearing anywhere in this note.
* **NukeWorker scram dashboard** — a web aggregator over NRC event reports, the origin of the previously
  recorded "774 scrams since 2011, ~11 days mean to full power, ~0.40 scrams/unit-yr". **Weak source.**
  Its rate figure is now superseded by citation 1. **Its ~11-day mean duration is NOT adopted** — it is
  unverifiable against a published method, and adopting it would import exactly the kind of unsourced
  figure this sub-step exists to refuse. Recorded here only so the number's origin is traceable if it
  appears elsewhere in the project.
* OECD/NEA *Technical and Economic Aspects of Load Following with Nuclear Power Plants* — relevant and
  intended for use, but `www.oecd-nea.org` was unreachable from this environment (proxy denial). **Not
  cited because it was not read.** Worth retrieving when network access permits.

---

## 10 · Next engineering step

1. ~~Execute the §6 derivation from NRC Power Reactor Status Report data.~~ **DONE 2026-09-24** —
   see §5.1. Ran on Nathan's machine; the sandbox proxy refuses nrc.gov and the fetch tool truncates a
   ~34,000-row file, so it could not be run from the session.
1b. **Build S7a and S7b into the scenario set** and re-sweep (8 scenarios × 81 combos = 648 runs).
   Until that happens every S7 result on the dashboard rests on the retired 115-minute duration.
2. **Retrieve the OECD/NEA load-following report** and re-test the PWR xenon-override window against it —
   the CANDU-only status of §4.3 is the weakest link in the S7a duration.
3. **F1 must be built as a sensitivity over the mass split**, not given a point value, and must report the
   split as its dominant uncertainty (§5.1).
4. **Add mode 3 to the scenario set or explicitly bound it out in writing.** Today it is in neither S7a
   nor S7b and is silently absent from every availability number.
5. Re-label the "~35-40 min override window" wherever it appears in project artifacts as
   **CANDU adjuster-rod-specific**.

---

*Provenance classes: `sourced` = published figure with citation · `derived` = arithmetic on sourced
inputs, shown in full · `assumed` = not used in this note · `unsourceable` = searched in open literature
and not found. No figure in this note is an estimate presented as a fact.*
