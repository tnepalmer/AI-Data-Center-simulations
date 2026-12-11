# F0-d — The Xenon Override Window

**Sub-step F0-d of Track F · literature close-out · 26 September 2026**

> **Question, in full:** *how long after a scram can each candidate reactor still override the building
> Xe-135 and restart promptly — i.e. what actually sets the duration of S7a?*
>
> **Why this note exists.** F0-a §4.3 recorded that the only commercial-power source putting a *number* on
> the post-trip override window is **CANDU Fundamentals ch.20** (~35-40 min), and that CANDU achieves
> override with **adjuster rods**, a design feature **none** of NuScale, BWRX-300 or Natrium has. F0-a
> named this "the weakest source in the whole note" and F0-a §10 item 2 owed two things: **retrieve the
> OECD/NEA load-following report**, and re-test the PWR/BWR override question against it.
>
> **Source constraint, stated before the answer.** Open commercial-power and academic literature only.
> **Nothing in the citation chain below depends on naval reactor design or naval operating procedure.**
> DOE-HDBK-1019/2-93 is cited **from a civilian host** (CED Engineering) and is a DOE contractor-operator
> training handbook, not a naval document; the `.navy.mil`-hosted copy was again **not used**. Where the
> literature does not support a number this note says **unsourceable** and names the consequence.

---

## 1 · Result in one paragraph

**The fast-spectrum hypothesis HOLDS, and it is now quantified rather than asserted.** Evaluated nuclear
data (JENDL-4.0) gives the Xe-135 capture cross-section as **2.778 x 10^6 b at thermal (0.0253 eV)** but
only **3.842 x 10^-3 b averaged over a fission spectrum** — a factor of **7.2 x 10^8** — and two
independent institutional sources (an IAEA/ICTP fast-reactor physics lecture, and an **ANL presentation
delivered to the NRC**) state explicitly that fast-spectrum systems have no xenon poisoning effect, giving
the same mechanism. **For Natrium the xenon override window is not a constraint at all: it does not
exist.** For the two thermal reactors the outcome is different from what F0-a hoped for: the override
window's **duration is not merely unsourced, it is not the kind of quantity the literature publishes.**
Four independent commercial sources (Westinghouse via NRC, GE via NRC, DOE, and CANDU) all state the
override *condition* — whether remaining positive reactivity exceeds the building xenon — and only CANDU
publishes a *time*, because only CANDU has a fixed-worth device to compare against. The
**OECD/NEA report was retrieved** and does not contain an override window either; what it does contain is
a **quantified burnup dependence** (French PWR-900 Mode A ramp capability degrading **10x**, from
2 %Pr/min to 0.2 %Pr/min, after 80 % of the fuel cycle) which **sources the direction** of F0-a's
end-of-cycle claim while **demoting its magnitude**: no source says the window is zero at EOC, two say it
*may* be.

**Consequence for the project, stated up front:** the **S7a/S7b mass split is now reactor-dependent in
mechanism**, and the NRC-derived 13.3 % / 86.7 % **cannot be transferred to Natrium as a physics
statement** — but, for the reason in §7, **it also cannot be replaced with a more favourable number**,
because the fleet split was never set by xenon in the first place. This **helps Natrium, in one specific
and bounded way**, and §8 says how far.

---

## 2 · Method

1. Went to **evaluated nuclear data** for sigma_gamma(E) of Xe-135 rather than to any textbook assertion,
   so the hypothesis would be tested against the primary quantity that drives it.
2. Looked for **explicit statements** in fast-reactor literature (IAEA, ANL, vendor dockets, operating
   records of EBR-II/FFTF) rather than inferring absence of a constraint from absence of discussion —
   and recorded the difference between the two (§4.2).
3. Retrieved the **OECD/NEA load-following report** owed by F0-a §10 item 2 and tested the PWR/BWR
   override question against it directly.
4. Went to **reactor-type-specific commercial training material hosted by the NRC** — the Westinghouse
   Technology Systems Manual for PWRs and the GE Systems Technology Manual for BWRs — on the reasoning
   that if any open document states a commercial override window, it is these.
5. Went to the **Natrium NRC construction-permit docket** for the reactivity figures that would let the
   window be *derived* rather than sourced.
6. Cross-checked the xenon **peak timing** and **equilibrium worth** across every source found, as an
   internal consistency test, and reported the one project figure that fails it (§5.6).

**Provenance classes:** `sourced` (published figure with citation) · `derived` (arithmetic on sourced
inputs, shown in full) · `assumed` (a stated convention) · `unsourceable` (searched in open literature,
not found).

---

## 3 · The physics: Xe-135 capture cross-section versus neutron energy — `sourced`

### 3.1 Evaluated data

From the **JAEA Nuclear Data Center cross-section table for 54-Xe-135, JENDL-4.0 at 300 K**. All values as
printed by the source; the unit column is the source's own.

| Quantity | (n,gamma) MT 102 | (n,total) MT 1 | (n,elastic) MT 2 |
|---|---|---|---|
| **0.0253 eV (thermal)** | **2.778 Mb** | 3.110 Mb | 332.2 kb |
| Maxwellian average (300 K) | 3.219 Mb | 3.701 Mb | 481.1 kb |
| g-factor | 1.159 | 1.190 | 1.448 |
| Resonance integral | 7.914 kb | — | — |
| **Fission spectrum average** | **3.842 mb** | 5.915 b | 4.747 b |
| **14 MeV** | **889.0 microbarn** | 4.907 b | 2.845 b |

> Note the units change three times down the capture column: **megabarns at thermal, millibarns averaged
> over a fission spectrum, microbarns at 14 MeV.** That is the whole finding in one column.

### 3.2 `derived` — the ratios, arithmetic shown

* thermal / fission-spectrum-average = 2.778e6 / 3.842e-3 = **7.23 x 10^8**
* Maxwellian (300 K) / fission-spectrum-average = 3.219e6 / 3.842e-3 = **8.38 x 10^8**
* thermal / 14 MeV = 2.778e6 / 8.89e-4 = **3.13 x 10^9**
* resonance integral / fission-spectrum-average = 7.914e3 / 3.842e-3 = **2.06 x 10^6**

**A second `derived` result, and the sharper one — in a fast field Xe-135 is a scatterer, not an
absorber.** Capture as a fraction of the total cross-section:

* at thermal: 2.778 / 3.110 = **89.3 %** of every interaction is a capture
* fission-spectrum average: 3.842e-3 / 5.915 = **0.065 %**
* at 14 MeV: 889e-6 / 4.907 = **0.018 %**

**Sanity check — passes, and it is the right check.** For xenon to impose the same reactivity penalty in a
fission-spectrum-averaged flux as it does thermally, the Xe-135 *atom density* would have to be ~7 x 10^8
times higher. Xenon's fission yield is a few per cent; there is no mechanism by which its concentration
could rise by eight orders of magnitude. **The penalty is not reduced in a fast spectrum, it is
eliminated**, and that conclusion is robust to any plausible error in the exact cross-section value.

### 3.3 What is NOT sourced here — `unsourceable`, and it does not matter

**The Xe-135 capture cross-section at ~100-200 keV — the energy range where an SFR core spectrum actually
peaks — could not be sourced as a point value.** The JAEA table publishes thermal, a 300 K Maxwellian
average, a resonance integral, a fission-spectrum average and 14 MeV, and no intermediate points.
Point-wise ENDF/JENDL retrieval was attempted and **failed for an environmental reason, not a data one**:
both `wwwndc.jaea.go.jp` and `www-nds.iaea.org` returned HTTP 000 (connection refused by the egress
proxy) from **both** the sandbox and Nathan's machine, so the raw evaluation file could not be pulled and
group-averaged. The primary measurement paper — **Bernstein et al., "Neutron Cross Section of Xenon-135 as
a Function of Energy", Phys. Rev. 102, 823 (1956)** — was identified but is paywalled (HTTP 403 at APS,
robots-disallowed at ADS) and in any case covers the thermal/resonance region, not the fast range.

**Consequence, named and small.** A fission spectrum (mean ~2 MeV) is *harder* than an SFR core spectrum
(median commonly characterised as ~0.1-0.2 MeV — **`assumed`**, a standard characterisation, not sourced
here). Since capture rises as energy falls, the true SFR-spectrum-averaged value is **above 3.842 mb and
far below the resonance region**, i.e. somewhere in a range spanning perhaps two orders of magnitude.
**The sign and the order of the conclusion are unaffected**: even a value 1000x the fission-spectrum
average would still be ~10^5-10^6 times below thermal. **This gap would only matter if the project ever
needed to compute a small-but-nonzero xenon worth for Natrium. It does not** — it needs to know whether
the override window gates a prompt restart, and it does not.

---

## 4 · Does the fast-spectrum hypothesis hold? — **YES**

### 4.1 Two explicit institutional statements, with the same mechanism

**(a) IAEA/ICTP fast-reactor physics lecture — `sourced`.** P. Puthiyavinayagam, *Fast Reactor Core
Design, Module 2: Core Neutronics*, IAEA/ICTP School on Physics and Technology of Fast Reactor Systems,
IGCAR Kalpakkam, 9-20 November 2009, section 2.5 (Reactivity Effects):

> "There is no large fission product poison effect (like xenon poison) in a fast reactor, due to their low
> absorption cross sections at high neutron energy."

**This is the hypothesis, stated by a fast-reactor designer, with the cross-section mechanism attached.**
It is not an assertion the project has to take on trust, because §3 supplies the cross-sections
independently.

**(b) ANL, presented to the NRC — `sourced`.** T. Sofu, *Fast Reactor Safety*, Argonne National
Laboratory, **Fast Reactor Technology Training delivered to the U.S. Nuclear Regulatory Commission**,
27 March 2019 (NRC ADAMS ML19149A618):

> "fast neutron spectrum systems do not have Xenon burnout power changes"

The context is transient overpower analysis rather than restart, so this source states the **absence of
the effect**, not the absence of a restart constraint. **That distinction is kept deliberately** — see
§4.3. Its value is that it is an ANL statement made to the US regulator, i.e. about as far from a vendor
marketing claim as this subject gets.

**(c) Corroborating but weak — recorded so its status is traceable.** `lmfbr.com` (a technical blog,
11 October 2021) states "Since core neutron energy is maintained high, there is no xenon or samarium
poisoning of the reactor as is the case with thermal spectrum reactors" and that fission-product average
cross-section is "about 75 barns in a thermal reactor... orders of magnitude lower in a fast reactor."
**Consistent with (a) and (b) and with §3, and load-bearing for nothing.** It is a blog; it is cited only
so that if this phrasing turns up elsewhere in the project its origin is known.

### 4.2 The documented silence — what it does and does not establish

**Three fast-reactor documents that would be expected to raise a xenon restart constraint if one existed
do not mention xenon at all.** Each was searched for it specifically:

| Document | Xenon mentioned? | Restart-after-trip mentioned? |
|---|---|---|
| **TerraPower, *Core Nuclear and Thermal Hydraulic Design Technical Report*, TP-LIC-RPT-0011 Rev 0, 27 Mar 2024** (NRC construction-permit docket, ADAMS ML24088A085) | **No** | **No.** Confirms 840 MWt and a fast spectrum; the burnup reactivity swing and control rod worths are **withheld as proprietary** — redacted `[[ ]](a)(4)` in tables 8-6 / 8-8 and §8.1.10 |
| **GE Hitachi, *Demonstration Sodium-Cooled Fast Reactor GE-PRISM*, 003N4516 Rev 2, March 2016** (INL ART library) | **No** | **No.** Publishes load-following instead: "can instantaneously respond to changes in grid load demand including up to a 10% step change in power"; "automatically controlled for daily load following at a maximum rate of 2% per minute for changes up to 10% of rated power"; "No direct operator control actions are required for a PRISM reactor to load follow" |
| **Wootan, Omberg & Grandy, *Lessons Learned from Fast Flux Test Facility Experience*, PNNL, IAEA FR17 conference, 26-29 June 2017** | **No** | **Partially** — "The actual number of Normal Reactor Startup and Reactor Scram transients was much lower than specified in the design (~10% of the design allowance)" |

**What the silence establishes: nothing, on its own.** These documents also omit many things — the PRISM
document omits restart entirely, the Natrium document's reactivity figures are redacted rather than
absent, and an operating-experience paper not mentioning xenon is exactly what you would expect whether or
not xenon mattered. **Absence of discussion is not evidence of absence of a constraint**, and if this note
rested on the silence it would be the same failure mode F0-a was written to refuse.

**What makes it evidence here:** the silence is **explained** by §4.1 and §3. Two sources that *do*
address fast-spectrum reactor physics directly state the effect is absent, and the evaluated cross-section
data supplies the reason. **Silence plus a stated mechanism plus primary nuclear data is a confirmed
finding; silence alone would have been `unsourceable`.** That is the whole difference, and it is worth
being explicit about because the same three documents' silence about restart *duration* remains
`unsourceable` — see §9.

**One genuinely useful item from the FFTF record**, which is the only *operating* SFR datum in this note:
scram frequency came in at about **10 % of the design allowance**. It says nothing about restart duration
and must not be read as a scram rate for Natrium (F0-a §4.5 — no SMR has operated; FFTF was a 400 MWt
test reactor, not a commercial plant), but it is at least consistent with an SFR not being trip-prone.

### 4.3 What the hypothesis does NOT establish — read this before quoting §4.1

**"No xenon override window" is not "prompt restart."** Removing xenon removes **one** gate on S7a. The
others are untouched and, per F0-a, unsourced:

* the **post-trip review** — the interval between a trip of unknown cause and authorisation to restart.
  F0-a §5.2 records this as unpublished, and it is **spectrum-independent**. For a FOAK plant it is
  plausibly longer, not shorter.
* **mode 3, repair** — F0-a §3 finds this dominates expected unavailability and is in no layer of the
  model. Also spectrum-independent.
* **balance-of-plant and thermal constraints** — for Natrium specifically, the reactor, the salt loop and
  the turbine island are three coupled systems, and TerraPower publishes **nothing** on restart
  (F0-a §4.4). The sodium and salt thermal transients after a scram are not a xenon question and are not
  addressed here; **F0-c (SFR decay heat) should be checked for interaction with this note** before any
  Natrium restart duration is asserted.

> **So the correct statement is narrow and should be quoted in this form:** *for Natrium, xenon does not
> set a floor on time-to-restart at any point in the fuel cycle; for NuScale and BWRX-300 it does, by an
> amount nobody publishes.* Anything broader than that is not supported by this note.

---

## 5 · The thermal side: the PWR and BWR override window

### 5.1 The OECD/NEA report — **RETRIEVED**, closing F0-a §10 item 2

**OECD Nuclear Energy Agency, *Technical and Economic Aspects of Load Following with Nuclear Power
Plants*, OECD Publishing, Paris, June 2011, ISBN 9789264530584, DOI 10.1787/29e7df00-en.** F0-a could not
reach `oecd-nea.org` (proxy denial) and correctly declined to cite it unread. **It has now been read.**

**It does not contain an override window.** Searched directly: there is no stated time limit after
shutdown within which restart is possible, and no override-window duration for any reactor type. **F0-a's
expectation that this report would close the gap was wrong, and the gap is not closable this way.**

**What it does contain is the burnup dependence, quantified — `sourced`, and this is the single most
useful new figure in this note.** Table 2.1, p.20, French PWR-900 load-following ramp capability:

| Control mode | Until 80 % of fuel cycle | After 80 % of fuel cycle | Degradation |
|---|---|---|---|
| **Mode A** (black rods + boron) | **2 %Pr/min** | **0.2 %Pr/min** | **10x** |
| **Mode G** (grey banks) | **5 %Pr/min** | **2 %Pr/min** | **2.5x** |

Mode A load following is "possible up to 85% of the fuel cycle" and "limited in the amplitude
(15-20% Pr)" for a rapid return to full power (§2.2.1.1, p.20).

**The mechanism, in the report's own words (§3.1, p.26):**

> "Fuel burn up has significant (indirect) influence on the manoeuvrability of the reactor. In the
> beginning of the cycle boric acid (or other neutron absorber) is used to compensate the initial
> reactivity of the core. The concentration of boron decreases with time. At the end of the fuel cycle the
> boron concentration is almost zero, and the control rods are in the upper position. Thus the margins for
> the manoeuvrability decrease."

**And the closest thing in the report to an override statement (Mode A, p.31):**

> "the reactor would not be able to return back to full power if it is required to do so (because the
> control rods are withdrawn and hence the reactivity margin is small)"

Also `sourced` from the same report, and relevant to S7b rather than S7a: xenon peaks **7-8 h** after a
power *reduction* and reaches a minimum **~3 h** after a power increase (§3.1, pp.25-26); and before power
may be raised above 90 %Pr in Mode A the axial offset must stay in its permitted domain **"for at least 12
hours"** (p.31) — a **sourced 12 h operational hold** that has nothing to do with xenon decay per se but
would apply on the way back up.

**BWR content is thin and negative:** the report describes BWR power control by recirculation flow
(§3.2.2, pp.38-40), notes the EUR requirement that "load following shall be achieved by recirculation flow
control as much as possible, i.e. minimising control rods movements" (p.18), and **does not discuss BWR
xenon transients at all.**

### 5.2 PWR — the override *condition*, `sourced`; the *duration*, `unsourceable`

**NRC Westinghouse Technology Systems Manual, Section 2.1, "Reactor Physics Review"** (NRC HRTD,
Rev 1208) — commercial PWR vendor training material published by the NRC:

> "At EOL there is a possibility that there is not enough positive reactivity remaining in the fuel to
> overcome the negative reactivity added by xenon. In such a case the reactor restart is delayed until the
> xenon has decayed to lower values."

> "In returning the reactor to power, the negative reactivity associated with the xenon is overcome... by
> withdrawing the control rods to a higher position than usual"

Peak xenon **"about 8 or 9 hours after shutdown"**; xenon **"almost gone in about 3 days."**

> **Read the EOL sentence precisely. It says "a possibility that there is not enough" — not "there is not
> enough."** This **sources the direction** of F0-a's end-of-cycle claim and **refuses its magnitude**.
> See §5.5.

### 5.3 BWR — same shape, `sourced`

**GE Systems Technology Manual, Chapter 1.7, "Reactor Physics"** (NRC ADAMS ML11258A296, Rev 09/11):

> "If the value of the positive reactivity needed to overcome the negative reactivity due to peak xenon is
> not available from the control rods, reduced steam voids, and temperature, the reactor will not be able
> to achieve criticality."

BWR override means are **rod withdrawal plus core flow increase** — "As the flow increases, voids are
swept from the core, resulting in a lower void fraction and a net positive core reactivity increase."
Xenon concentration "rises for a period of about **7 to 11 hours** after shutdown"; after a *downpower*,
"About **40 to 50 hours** after a decreasing power maneuver, Xe135 reaches the new equilibrium value."

**`sourced` worths, quoted in the source's units:** equilibrium xenon "on the order of **-0.03 dK/K**" with
slow transient effects of "**-0.04 dK/K**".

**`derived` — unit conversion, shown because it is easy to get wrong:** 0.03 dk/k = **3000 pcm**
equilibrium; 0.04 dk/k = **4000 pcm** transient. (An automated summary of this same source rendered these
as "approximately -30 to -40 pcm" — wrong by a factor of 100. Flagged so the error does not propagate.)

**No duration for the override window appears in this chapter, and no BOC/EOC comparison is
quantified** — GE states the condition and stops.

### 5.4 The generic framing and the name for it — `sourced`

**DOE-HDBK-1019/2-93, *Nuclear Physics and Reactor Theory*, Module 3: Reactor Theory (Nuclear
Parameters), U.S. Department of Energy, January 1993**, cited from the civilian CED Engineering copy:

> "xenon dead time" — "the period of time where the reactor is unable to 'override' the effects of xenon"

> "xenon precluded startup" — the inability to start "because there is insufficient positive reactivity
> available from control rod removal or chemical shim dilution"

Peak **~10 h** after shutdown from 100 %; the reactor "can be assumed to be xenon free about 3 days after
shutdown." The handbook also notes thermal power reactors are "normally limited to flux levels of about
5 x 10^13 neutrons/cm2-sec so that timely restart can be ensured after shutdown" — i.e. **the flux level
itself is a design input chosen partly to preserve restart capability**, which is a useful framing and not
a duration.

**The handbook gives no numerical dead time.** It is a civilian DOE contractor-training document; its
figures are generic teaching values, not plant data, and nothing here is load-bearing beyond terminology.

### 5.5 The structural finding — the PWR/BWR window is not the kind of number that gets published

**Four independent commercial-power sources, three reactor types, one pattern:**

| Source | Reactor type | States the override *condition*? | States a *duration*? |
|---|---|---|---|
| CANDU Fundamentals ch.20 (F0-a §4.3) | CANDU | Yes | **Yes — 35-40 min** |
| Westinghouse / NRC HRTD 2.1 | PWR | Yes | **No** |
| GE Systems Technology Manual 1.7 | BWR | Yes | **No** |
| DOE-HDBK-1019/2-93 | generic | Yes (names it "xenon dead time") | **No** |
| OECD/NEA 2011 | PWR + BWR | Indirectly (margin) | **No** |

**Why CANDU is the exception, and why that is not a gap in the other sources.** CANDU's adjuster rods have
a **fixed, designed worth**, always available, independent of boron concentration and largely of burnup.
Comparing a fixed worth against a known xenon build-up rate yields a **single number** — 35-40 min — that
is a property of the design and can be printed in a training manual. A PWR's or BWR's override capability
is whatever excess reactivity happens to remain **at that point in that cycle in that core**: a function
of burnup, boron concentration, rod position, power history and the xenon state at trip. **It is not a
design constant, so there is no number to publish.**

> **This retires F0-a §4.3 as a gap that literature can close. It cannot.** The right response is not to
> keep searching for a PWR override window but to **stop treating it as a sourceable scalar**. Two
> replacements are available:
>
> 1. **Reframe S7a's gate as a condition, not a clock** — "is remaining positive reactivity greater than
>    the xenon transient at the moment restart is attempted?" — which is what all four sources actually
>    state, and which is **`sourced`**.
> 2. **Derive a window per reactor** from published rod worth plus a xenon build-up calculation. This is
>    tractable in principle and **blocked in practice for all three candidates**: NuScale and BWRX-300 do
>    not publish the needed core-specific worths in open literature, and **Natrium's are redacted as
>    proprietary in its own NRC docket** (§4.2). For Natrium it is also moot.

**F0-a's "effectively zero at end-of-cycle" — verdict: DEMOTED, not sourced as stated.** What is sourced:
Westinghouse says at EOL there is "a possibility that there is not enough positive reactivity remaining";
GE states the same conditionally; OECD/NEA says margins "decrease" and quantifies a **10x** ramp
degradation after 80 % of cycle. **No source says the override window is zero at EOC.** The claim should
read: *"at end-of-cycle the override window may close entirely; whether it does is plant- and
cycle-specific and is not published"* — `sourced` as a possibility, `unsourceable` as a certainty.

### 5.6 Cross-checks across sources — one project figure fails

**Xenon peak timing after a full-power trip — consistent, `sourced` five times over:**

| Source | Peak timing |
|---|---|
| GE (BWR) | rises 7-11 h |
| Westinghouse (PWR) | 8-9 h |
| DOE-HDBK-1019/2 | ~10 h |
| CANDU ch.20 (F0-a §4.3) | ~10 h |
| OECD/NEA (after a power *reduction*, not a trip) | 7-8 h |
| **Project, `F_scope_and_S7_split.md` Decision 1** | **11.3 h** |

**The project's 11.3 h sits at or just above the top of the published range.** It is inside GE's 7-11 h
band only at its edge and above the Westinghouse and DOE central values. **Not an error worth chasing** —
S7b's duration is dominated by the unsourced post-trip review term (F0-a §5.2), so a 1-3 h shift in peak
timing changes nothing — but the figure should carry "~7-11 h (project uses 11.3 h)" rather than a bare
11.3 h.

**Equilibrium xenon worth — consistent across three reactor types, and this is a genuine cross-check:**

| Source | Reactor | Equilibrium worth | Post-trip transient |
|---|---|---|---|
| CANDU ch.20 (F0-a §4.3) | CANDU | 28 mk = **2800 pcm** | peak exceeds equilibrium |
| GE 1.7 | BWR | -0.03 dk/k = **3000 pcm** | -0.04 dk/k = **4000 pcm** |
| **Project, `F_scope_and_S7_split.md`** | — | — | **"up to ~2500 pcm"** |

> **FINDING — the project's ~2500 pcm peak figure is low and unsourced.** It is quoted as the *peak* after
> a full-power trip, yet it is **below** two independent *equilibrium* figures (2800 and 3000 pcm) and
> **40 % below** GE's published post-trip transient figure of 4000 pcm. A peak cannot be below the
> equilibrium it decays back toward. **Either the 2500 pcm is an equilibrium figure mislabelled as a
> peak, or it is simply wrong.** Its origin is not recorded in F0-a or `F_scope_and_S7_split.md`.
> **Consequence:** the figure appears only in narrative framing, not in the model, so nothing computed
> depends on it — but it should be replaced with **~3000 pcm equilibrium / ~4000 pcm post-trip peak
> (GE, `sourced`)** wherever it appears, or dropped.

---

## 6 · Per-reactor table — the answer to the question this sub-step asked

| | **NuScale** 4 x 77 MWe | **BWRX-300** | **Natrium** 345+155 MWe |
|---|---|---|---|
| Reactor type / spectrum | integral **PWR**, thermal | **BWR**, thermal | **sodium fast reactor**, fast |
| **Is there a xenon override window?** | **Yes** | **Yes** | **NO — not a constraint** |
| Override means | rod withdrawal + soluble boron dilution via CVCS — `sourced`, NRC SER Ch.4: "two independent means for reactivity control: (1) CRAs and soluble boron through the CVCS" | rod withdrawal + core flow increase (void reduction) — `sourced`, GE 1.7 | none required |
| **Window duration** | **`unsourceable`** | **`unsourceable`** | **not applicable** — `derived` from JENDL-4.0 (§3) + IAEA/ICTP + ANL/NRC (§4.1) |
| Vendor's own published claim | "better xenon override" **on beginning-of-life cores only**, no duration — ICAPP 2015 (F0-a §4.4) | **nothing** — GE Vernova 005N9751 Rev J publishes no xenon or restart statement (F0-a §4.4) | **nothing** on xenon or restart; reactivity worths **proprietary-redacted** in the NRC docket (§4.2) |
| Burnup dependence of the window | **degrades toward EOC**; may close entirely at EOL — `sourced` as a possibility (Westinghouse §5.2), direction quantified by OECD/NEA 10x ramp degradation (§5.1). NuScale's own advantage claim is explicitly **BOL-only**, so it is weakest exactly where it matters | **degrades toward EOC** by the same physics; **GE quantifies nothing** and BWRX-300 publishes nothing — `unsourceable` | **none** — no xenon term to lose margin against, at any burnup |
| Is S7a (prompt restart) physically available? | **Only when margin permits** — cycle-position dependent, unquantified | **Only when margin permits** — cycle-position dependent, unquantified | **Always, as far as xenon is concerned.** Gated instead by post-trip review, BOP/thermal recovery and repair — all `unsourceable` (§4.3) |
| What still gates S7a | review + repair + margin + ramp floor **2.0 h** (F0-a) | review + repair + margin + ramp floor **1.42 h** (F0-a) | review + repair + BOP/thermal (**no ramp floor published**) |

**The asymmetry to notice.** For the two thermal reactors the override window is an **additional** gate on
top of review and repair, and it is the one gate that can close for reasons having nothing to do with the
trip — purely because the core is late in its cycle. **For Natrium that gate is absent entirely.** That is
the whole of the finding, and it is real; §8 bounds how much it is worth.

---

## 7 · Does the NRC-derived 13.3 % / 86.7 % split survive being applied per-reactor?

**F0-a §5.1 derived S7a <= 13.3 %, S7b >= 86.7 % from 323 scram-like outages across 495 unit-years,
99 US units, 2021-2025 NRC Power Reactor Status Reports.**

### 7.1 The fleet is thermal — `sourced` by construction

**Every one of the 99 units is a PWR or a BWR.** The US commercial fleet contains no fast reactor and
never has (EBR-II and FFTF were DOE test reactors, not in the PRSR population; Fermi-1 predates the data
by decades). So the split is, strictly, **a thermal-reactor fleet statistic.** Applying it to a fast
reactor is an extrapolation across the exact physics this note just showed to be different.

### 7.2 But the split was never set by xenon — and this is the part that matters

**The question is not whether the fleet is thermal. It is which mechanism the 13.3 % boundary actually
measures.** Per F0-a §5.1 the classifier is **a zero-power run of one day or less in daily-sampled data**.
That boundary is set by:

* **the sampling interval** — F0-a is explicit that 13.3 % is a **ceiling, not a measurement**, because a
  genuine prompt restart may produce no zero-power daily sample at all; and
* **cause diagnosis and repair** — F0-a §3 finds **mode 3 (repair-limited) dominates expected
  unavailability**, and the LOOP distributions in F0-a §4.2 (mean 11x median) are sourced evidence of the
  heavy repair tail.

**Xenon is nowhere in that boundary.** A one-day zero-power run is far longer than any override window of
"tens of minutes" and far shorter than a xenon-out wait of ~35 h. **The events that fall on either side of
the 1-day line are separated by how long the cause took to find and fix, not by whether xenon was
overridden.**

### 7.3 The verdict — split three ways, because the honest answer is not one sentence

**(a) As a physics statement about restart mechanism: the split does NOT transfer to Natrium.** For an
LWR, F0-a's mode 2 (xenon-limited) is a real population with real physics. **For Natrium, mode 2 does not
exist as a mechanism.** Events that would have been xenon-limited for an LWR are, for Natrium, either
mode 1 (cause known and cleared, restart proceeds) or mode 3 (repair). **S7b's composition changes even if
its mass does not** — and that cuts *against* Natrium's S7b being well-founded: **for Natrium, S7b is
justified by no sourced physics at all**, only by the post-trip review and repair terms, both of which
F0-a records as unpublished. **Natrium's S7b is therefore the least defensible of the three, not the
shortest.**

**(b) As a probability weighting for the adequacy model: the 86.7 % figure survives, and should be kept.**
It is dominated by review-and-repair, which is spectrum-independent. Nothing in this note gives grounds to
lower it for Natrium. **Using 86.7 % for all three reactors remains the defensible choice.**

**(c) The 13.3 % ceiling is no longer the same *kind* of bound for all three.** For NuScale and BWRX-300
it bounds a population whose members must satisfy **two** conditions — cause cleared **and** margin
available. For Natrium, only the first. So **Natrium's S7a ceiling is bounded by the cause-known-and-
cleared fraction alone**, which is **weakly greater than** the thermal reactors' ceiling — but **that
fraction is itself `unsourceable`** (F0-a §5.1 searched for it and found no publication decomposing scrams
by prompt-restart eligibility). **A larger ceiling with no measured value inside it is not a better
number.**

> **Answer to the question as posed: the mass split is now reactor-dependent in mechanism, and the
> fleet-derived figure cannot be presented as a single physics-equivalent number across the three
> reactors. But it also cannot be replaced.** The correct handling is F0-a's own: **F1 runs as a
> sensitivity across the split, not a point estimate** — with **one change**: the sensitivity should be
> run **per reactor**, and Natrium's plausible S7a range should be allowed to extend higher than the
> thermal reactors', with the note that its upper end is unmeasured.

**What must NOT be done with this finding.** It does **not** license raising Natrium's S7a mass to some
more favourable figure. Removing the xenon gate raises a **ceiling**, not a measurement (§4.3), and the
binding constraint in the large majority of real events is the repair tail, which is unchanged. **Any
number written into the model that is more favourable to Natrium than 13.3 % would be an assumption
dressed as a physics result** — the exact failure mode F0-a exists to refuse.

---

## 8 · Does this change the reactor comparison? — **Yes, in Natrium's favour, and bounded**

**Direction: it cuts for Natrium.** Natrium has been losing ground in the adequacy comparison all week;
this is a real point recovered, on a specific axis.

**What is actually recovered:**

1. **Natrium can attempt a prompt restart at any point in its fuel cycle.** NuScale and BWRX-300 cannot —
   they lose the option whenever remaining excess reactivity is insufficient, and **NuScale's own
   published override advantage is explicitly BOL-only** (ICAPP 2015, F0-a §4.4), i.e. it evaporates
   exactly where the comparison bites.
2. **It removes a failure mode that is uncorrelated with the trip.** A thermal reactor can be unable to
   restart *for reasons that have nothing to do with what tripped it* — the core is simply late in cycle.
   For an islanded campus with no grid import across S7b, that is a genuine adequacy exposure, and
   Natrium does not have it.
3. **It is `sourced`, and cheaply defensible in a design review** — evaluated nuclear data plus an IAEA
   lecture plus an ANL statement to the NRC. This is the best-sourced reactor-discriminating finding in
   Track F so far.

**How far it goes — the bound, stated so it is not over-claimed:**

1. It applies **only** to the S7a population, whose mass is **<= 13.3 %** and whose true value is lower
   (F0-a §5.1). **~87 % of scram-like events are unaffected**, because they are governed by review and
   repair.
2. It **cannot be cashed into an availability number**, because the cause-known-and-cleared fraction is
   `unsourceable` (§7.3c).
3. It is **partly offset** by a countervailing finding in the same analysis: **Natrium publishes no
   restart duration, no ramp floor, and has its reactivity worths redacted** (§4.2), so Natrium's S7a is
   the **least characterised** of the three even though it is the least physically constrained. NuScale
   and BWRX-300 at least have `derived` ramp floors (2.0 h and 1.42 h, F0-a §4.4). **Removing a physics
   gate is not the same as being able to state a duration** — and the second dashboard needs durations.
4. It says **nothing** about the other axes Natrium has been losing on. This is one axis.

> **Net: a real, well-sourced, narrow gain for Natrium on restart capability, which improves its standing
> on the S7a axis and slightly worsens the defensibility of its S7b duration. It does not by itself
> reverse an adequacy comparison, and it must not be presented as doing so.** Whether it moves the overall
> ranking is an F1 question, and F1 should now run the split sensitivity **per reactor** (§7.3).

---

## 9 · What remains unsourced, with the consequence of each gap

| # | Gap | Class | Consequence |
|---|---|---|---|
| 1 | **PWR/BWR override window duration** | `unsourceable`, and **structurally so** (§5.5) | S7a's gate for the two thermal reactors cannot be expressed as a time. **Do not keep searching** — reframe as the sourced *condition*, or derive from rod worths that are not published. Affects how S7a is described, not how it is simulated |
| 2 | **Xe-135 sigma_gamma at ~100-200 keV** (SFR spectrum) | `unsourceable` — egress blocked from both machines (§3.3) | **None material.** The conclusion is 5-9 orders of magnitude robust. Would matter only if a small nonzero Natrium xenon worth were ever needed |
| 3 | **Natrium burnup reactivity swing and control rod worth** | `unsourceable` — **withheld as proprietary** in its own NRC docket, `[[ ]](a)(4)` | Blocks the derive-the-window route (§5.5 option 2) for Natrium. **Moot for xenon**, but it also blocks any independent check of Natrium's reactivity margins for other purposes |
| 4 | **Natrium restart duration / ramp floor** | `unsourceable` (F0-a §4.4, re-confirmed here against PRISM too) | Natrium's S7a has **no lower bound at all**, where NuScale and BWRX-300 have `derived` ramp floors. **The second dashboard cannot show a Natrium S7a duration without an assumption** — it must show the absence |
| 5 | **Post-trip review duration** | `unsourceable` (F0-a §5.2, unchanged) | Still the term that separates mode 1 from mode 2, still unpublished, and now **the *only* term separating them for Natrium** (§7.3a). **This gap got more important for Natrium, not less** |
| 6 | **Cause-known-and-cleared fraction of scrams** | `unsourceable` (F0-a §5.1) | The quantity that would let Natrium's xenon advantage be priced. Without it the advantage is **directional only** |
| 7 | **BWR BOC/EOC override margin comparison** | `unsourceable` — GE states the condition, quantifies nothing | BWRX-300's burnup dependence is assumed analogous to PWR physics rather than sourced. Weakest leg of the BWRX-300 row in §6 |
| 8 | **SFR core spectrum median energy** | `assumed` (~0.1-0.2 MeV, a standard characterisation) | Used only to argue the SFR average lies above the fission-spectrum average. Does not affect the conclusion's sign or order |

---

## 10 · Corrections and re-labellings this note requires elsewhere

1. **F0-a §4.3 / §7** — the "~35-40 min CANDU adjuster-rod window" keeps its qualifier, and gains a
   second: **it is the exception rather than the benchmark**, because CANDU's fixed adjuster worth is the
   only configuration that *can* produce a published number (§5.5). Wherever F0-a says the PWR/BWR window
   is "unquantified", it should say **"not a publishable constant"**.
2. **F0-a §4.3 / §7 / `F_scope_and_S7_split.md` Decision 1** — "effectively zero at end-of-cycle" is
   **DEMOTED** to "may close entirely at end-of-cycle; plant- and cycle-specific; not published"
   (§5.5). Two sources support the possibility; none supports the certainty.
3. **F0-a §7, Natrium row (and the per-reactor tables in the gate artifact)** — Natrium's S7a is
   **not xenon-gated at all**. The mode-2 row does not apply to it.
4. **`F_scope_and_S7_split.md` Decision 1** — the **"~2500 pcm"** peak xenon figure is unsourced and
   inconsistent with two published equilibrium figures and one published transient figure. Replace with
   **~3000 pcm equilibrium / ~4000 pcm post-trip (GE 1.7, `sourced`)** or drop (§5.6).
5. **Xenon peak timing** — quote as **~7-11 h** with the project's 11.3 h identified as the project's own
   choice at the top of the published range (§5.6).
6. **F0-a §10 item 2 — CLOSED.** The OECD/NEA report was retrieved and read. It does not contain the
   override window; it does contain the burnup dependence (§5.1). **The sub-step it was owed to is
   satisfied; the gap it was expected to close is instead shown to be unclosable by literature.**

---

## 11 · Sources, with provenance

**Evaluated nuclear data (strongest source in this note for the physics):**

1. JAEA Nuclear Data Center, *Cross Section Table, 54-Xe-135*, **JENDL-4.0 at 300 K**.
   `https://wwwndc.jaea.go.jp/cgi-bin/Tab80WWW.cgi?lib=J40&iso=Xe135`
   Thermal, Maxwellian, resonance integral, fission-spectrum-average and 14 MeV values for MT 1 / 2 / 102.
2. Bernstein, S. et al., *Neutron Cross Section of Xenon-135 as a Function of Energy*, **Phys. Rev. 102,
   823 (1956)**; and *Neutron Cross Section of Xenon-135*, **Phys. Rev. 104, 555 (1956)**.
   **Identified but NOT read** — paywalled (HTTP 403 at APS, robots-disallowed at ADS). Recorded as the
   primary measurement of the thermal/resonance region so the chain is traceable. **Nothing in this note
   depends on it.**

**Fast-spectrum statements (institutional):**

3. Puthiyavinayagam, P., *Fast Reactor Core Design, Module 2: Core Neutronics*, **IAEA/ICTP School on
   Physics and Technology of Fast Reactor Systems**, IGCAR Kalpakkam, 9-20 November 2009, §2.5.
   `https://indico.ictp.it/event/a08209/session/7/contribution/5/material/0/0.pdf`
4. Sofu, T., *Fast Reactor Safety*, **Argonne National Laboratory**, Fast Reactor Technology Training
   delivered to the **U.S. NRC**, 27 March 2019. NRC ADAMS **ML19149A618**.

**Thermal-reactor override condition and burnup dependence:**

5. **OECD Nuclear Energy Agency**, *Technical and Economic Aspects of Load Following with Nuclear Power
   Plants*, OECD Publishing, Paris, **June 2011**, ISBN 9789264530584, DOI 10.1787/29e7df00-en.
   **RETRIEVED AND READ** — closes F0-a §10 item 2. Table 2.1 p.20; §3.1 pp.25-26; pp.29-36; §3.2.2
   pp.38-40.
6. **NRC**, *Westinghouse Technology Systems Manual, Section 2.1, Reactor Physics Review*, NRC HRTD,
   Rev 1208. `https://www.nrc.gov/docs/ML1122/ML11223A207.pdf`
7. **NRC**, *General Electric Systems Technology Manual, Chapter 1.7, Reactor Physics*, Rev 09/11.
   NRC ADAMS **ML11258A296**.
8. **U.S. DOE**, *DOE Fundamentals Handbook: Nuclear Physics and Reactor Theory*, **DOE-HDBK-1019/2-93**,
   Module 3, Reactor Theory (Nuclear Parameters), January 1993. Cited from the **civilian** CED
   Engineering copy; the `.navy.mil` copy was **not used**.
9. *CANDU Fundamentals*, Chapter 20, "Xenon: A Fission Product Poison", CANTEACH 20040720 — **via F0-a
   §4.3**, not re-fetched. CANDU-specific.

**Candidate-reactor design documentation:**

10. **TerraPower**, *Core Nuclear and Thermal Hydraulic Design Technical Report*, **TP-LIC-RPT-0011
    Rev 0**, 27 March 2024, NRC construction-permit application, ADAMS **ML24088A085** (public version,
    proprietary content redacted).
11. **GE Hitachi Nuclear Energy**, *Demonstration Sodium-Cooled Fast Reactor GE-PRISM*, **003N4516
    Rev 2**, March 2016, INL Advanced Reactor Technologies document library.
12. **NRC**, *Safety Evaluation Report, NuScale DCA Part 2, Chapter 4 "Reactor"*, retrieved as ADAMS
    **ML19105B219** (document text references Rev 1, March 2018). §§4.2.1, 4.3.1.5, 4.3.2.1, 4.3.4.3-6.
13. Wootan, D.W., Omberg, R.P. & Grandy, C., *Lessons Learned from Fast Flux Test Facility Experience*,
    **PNNL**, IAEA International Conference on Fast Reactors and Related Fuel Cycles (FR17), 26-29 June
    2017.

**Consulted and found not to apply — recorded because the negative result is useful:**

14. **IAEA Nuclear Energy Series NP-T-3.23**, *Non-baseload Operation in Nuclear Power Plants: Load
    Following and Frequency Control Modes of Flexible Operation*, 2011/2018.
    `https://www-pub.iaea.org/MTCD/Publications/PDF/P1756_web.pdf` — §1.3 states: "Technical issues that
    might arise with flexible operation of developing reactor technologies, such as fast breeder reactors,
    or novel small modular reactors (SMRs) are not within the scope of this publication."
    **The IAEA's flexibility literature deliberately excludes both fast reactors and SMRs, i.e. all three
    candidates.** This is a structural reason the project keeps finding nothing, not a search failure.

**Weak source, cited only for traceability:** `lmfbr.com`, "Appendix 1 — Fast Spectrum Reactor Neutronic
Considerations", 11 October 2021 (technical blog). Consistent with sources 1/3/4; load-bearing for
nothing.

**Deliberately excluded:** any `.navy.mil`-hosted document, including the copy of DOE-HDBK-1019 (source 8
is the civilian copy); any claim resting on naval reactor design or naval operating procedure. **No figure
in this note traces to either.**

---

## 12 · Next engineering step

1. **Apply the six corrections in §10** to F0-a, `F_scope_and_S7_split.md` and the Track F gate artifact.
   Items 2 and 4 are substantive (a demoted claim and a wrong reactivity figure); the rest are labelling.
2. **F1 runs the mass-split sensitivity PER REACTOR**, not fleet-wide (§7.3), with Natrium's S7a range
   allowed to extend above the thermal reactors' and its upper end marked unmeasured.
3. **Do not re-open the PWR/BWR override window as a literature search.** §5.5 shows it is not a
   publishable constant. If a number is needed, derive it from rod worth + xenon build-up and label it
   `derived` with the rod-worth source named — and note it is blocked today for all three candidates.
4. **Check F0-c (SFR decay heat) against §4.3** before any Natrium restart duration is asserted. Removing
   the xenon gate does not remove the thermal and BOP gates, and Natrium's are the least documented of the
   three (§9 gap 4).
5. **Gap 5 (post-trip review duration) is now the highest-value remaining unknown for Natrium
   specifically** — it is the only mechanism left separating its mode 1 from its mode 2. If any single
   further literature search is funded, it is this one, and F0-a §5.2 already records that the obvious
   routes (NRC, INPO, EPRI) do not publish it.

---

*Provenance classes: `sourced` = published figure with citation · `derived` = arithmetic on sourced
inputs, shown in full · `assumed` = a stated convention · `unsourceable` = searched in open literature and
not found. No figure in this note is an estimate presented as a fact. Every citation is open commercial
or academic literature; none depends on naval reactor design or naval operating procedure.*
