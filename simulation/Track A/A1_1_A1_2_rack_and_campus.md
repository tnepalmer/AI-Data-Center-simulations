# A1.1 / A1.2 — Reference Rack Budget and Campus Scaling

**Track A · Deliverable A1, tasks A1.1 and A1.2**
**Date:** 2026-09-01 · **Status:** derived
**Model:** `Track A/rack_campus_model.py` (pure stdlib, reproduces every number below)

---

## 1. Objective

**A1.1** — establish what a rack is, in watts, line by line, and settle
`RECTIFIER_EFF = 0.97`.

**A1.2** — scale that rack to a campus, and justify the diversity factor. This
is the task that produces the step magnitudes every S1–S7 scenario uses.

Reference platform: **NVIDIA GB300 NVL72 (Blackwell Ultra)** — the current
published reference architecture. GB200 NVL72 is carried as the alternate case.
The design is *parameterized on kW/rack*, not on this platform; the platform is
a reference point, not a dependency.

---

## 2. Boundary convention (this is where the existing defect lives)

**P_IT is measured at the rack PDU input.** AC, upstream of the power shelves,
downstream of nothing. Every vendor rack figure — NVIDIA's 142 kW, HPE's 132 kW,
Supermicro's 125–135 kW — is quoted at that plane.

The consequence: **all in-rack conversion loss is *inside* P_IT, not applied to
it.** Getting this backwards is what `RECTIFIER_EFF` currently does. See §5.

---

## 3. Assumptions

| # | Parameter | Value | Class |
|---|---|---|---|
| B1 | B300 (Blackwell Ultra) TDP | 1400 W × 72 | **Known fact** — NVIDIA published max TDP |
| B2 | Grace CPU module | 250 W × 36 | **Derived** — Grace CPU Superchip is 500 W for two dies *including LPDDR5X*; NVL72 uses single-die modules |
| B3 | ConnectX-8 mezzanine | 45 W × 72 | Engineering assumption — CX-7 400G is ~26 W typical; scaled for 800 Gb/s |
| B4 | BlueField-3 B3240 | 110 W × 18 | Engineering assumption — NVIDIA spec caps at 150 W max; typical taken at ~73% |
| B5 | Storage per tray | 56 W (1× M.2 + 4× E1.S) | Engineering assumption |
| B6 | OOB management switches | 100 W × 2 (SN2201) | Engineering assumption |
| B7 | Tray fans | 150 W × 18 | Engineering assumption — Lenovo documents 8 fans/tray for the air-cooled residual |
| B8 | Board VR efficiency (54 V → core) | 0.93 | Engineering assumption |
| B9 | PSU efficiency (415 VAC → 54 VDC) | 0.965 | Industry practice — 5.5 kW Titanium-class at typical load |
| B10 | NVLink switch tray power | **closed, not assumed** | See §4 |
| B11 | Diversity factor across racks | **1.00** | **Derived from published cluster behaviour** — §7 |

---

## 4. A1.1 — The rack budget

Six line items are independently sourced. The seventh — NVLink switch tray
power, which NVIDIA does not publish — is **closed against the published rack
total** rather than guessed.

### Point of load

| Item | kW | % |
|---|---:|---:|
| GPU — 72 × B300 @ 1400 W | 100.80 | 80.7 |
| CPU — 36 × Grace @ 250 W | 9.00 | 7.2 |
| NVLink switch trays — 9, *closed* | 8.70 | 7.0 |
| NIC — 72 × ConnectX-8 @ 45 W | 3.24 | 2.6 |
| DPU — 18 × BlueField-3 @ 110 W | 1.98 | 1.6 |
| Storage — 18 trays @ 56 W | 1.01 | 0.8 |
| OOB switches — 2 × 100 W | 0.20 | 0.2 |
| **Subtotal at point of load** | **124.93** | |

### Conversion and air movement

| Item | kW |
|---|---:|
| Board VR loss (η 0.93) | 9.40 |
| Tray fans (18 × 150 W) | 2.70 |
| PSU loss (η 0.965) | 4.97 |
| **Rack PDU input (AC)** | **142.00** |

### Closure check

The switch trays fall out at **0.97 kW/tray, ≈483 W per NVSwitch5 ASIC**. That
is physically plausible for a switch ASIC of this class, so the closure is
accepted rather than forced. If a published NVSwitch figure appears later, it
becomes an independent check on assumptions B3–B9 collectively — any error in
those shows up as an implausible switch power.

**One number worth carrying into every conversation about this facility: the
GPUs are 80.7% of rack power, and everything else — CPUs, the entire NVLink
fabric, all networking, all storage, all conversion loss, all fans — is the
other 19.3%.**

---

## 5. A1.1 — `RECTIFIER_EFF`, and why it should be deleted

| Quantity | Value |
|---|---|
| PSU stage, AC → 54 VDC | 0.965 |
| Board VR stage, 54 V → core | 0.930 |
| Product of the two stages | **0.897** |
| Chain including fans as overhead | **0.880** |
| **Constant currently in code** | **0.970** |

**0.97 matches neither.** There are only two coherent readings, and both say the
constant is wrong:

1. **If `RECTIFIER_EFF` means the whole in-rack conversion chain,** it should be
   ≈0.90 and is roughly 7–8 points optimistic. At GPU = 200 MW that hides
   ~15 MW of load.
2. **If `gpu` is already the rack PDU figure** — which is how every vendor
   quotes it, and how A1.3 treated it — then the chain loss is already inside
   `gpu` and dividing by `RECTIFIER_EFF` **double-counts it.**

Reading 2 is what the code actually does: `gpu_ac_mw = gpu_mw / RECTIFIER_EFF`
inflates a PDU-plane number by another 3%.

### Recommendation

**Define the IT tier at the rack PDU and retire the constant.**

```python
# P_IT is measured at the RACK PDU INPUT (AC). All in-rack conversion loss
# (PSU 0.965 x board VR 0.930 = 0.897) is already inside this number, exactly
# as vendors quote it. Do not apply a conversion efficiency on top.
RECTIFIER_EFF = 1.0    # was 0.97 - double-counted in-rack conversion.
                       # Derived in-rack chain efficiency: 0.897. See A1.1.
```

### The dependency this creates

The correct answer changes if the campus adopts **800 VDC distribution**. In
that architecture a facility-level rectifier appears *outside* the rack (AC
distribution → 800 VDC busway → rack), and a `RECTIFIER_EFF` at roughly 0.985
becomes legitimate — at a different plane, representing a different device.

**`RECTIFIER_EFF` cannot be finally set until A2.4 decides the distribution and
UPS architecture.** Use 1.0 in the interim, and treat this as an explicit A1 → A2
dependency rather than a loose end. Note that NVIDIA claims up to 5% end-to-end
efficiency improvement and 45% less copper for 800 VDC versus 415 VAC — that is
an A2.4 input, not an A1 conclusion.

---

## 6. A1.2 — Campus structure

| Level | Count | Power | Note |
|---|---|---:|---|
| Rack | — | 142.0 kW | GB300 NVL72 at the PDU |
| Pod | 8 racks | 1.136 MW | one 1.3 MW in-row CDU per pod (HPE reference) |
| Hall | 22 pods = 176 racks | 24.99 MW | one electrical block |
| **Campus** | **8 halls = 1,408 racks** | **199.9 MW** | IT tier |

| Campus totals | |
|---|---:|
| Racks | 1,408 |
| Blackwell Ultra GPUs | 101,376 |
| Grace CPUs | 50,688 |
| GPU silicon alone | 141.9 MW |
| IT tier at the rack PDU | 199.9 MW |
| Cooling (A1.3, ratio 0.10) | 20.0 MW |
| Network + storage | 24.0 MW |
| Facility BOP | 6.0 MW |
| **Facility total** | **249.9 MW** |

**The campus closes on its own nameplate to 0.03%.**

That is not a coincidence worth glossing over. With the *old* constants the same
200 MW IT tier produced a 312 MW facility — **25% above the 250 MW campus rating
the project has been quoting all along.** The load model and the headline campus
figure have been inconsistent with each other for the whole project, and nobody
caught it because no one had built the model that makes them meet. The corrected
cooling ratio from A1.3 is what closes the gap.

The 25 MW hall is also a better electrical block than the ~35 MW A1.3 assumed
for loop zoning; the effect on τ is under a second and does not warrant a rerun.

---

## 7. A1.2 — The diversity factor, and why conventional practice is dangerous here

An enterprise data center is designed with a diversity factor of roughly
**0.7–0.85**: not every rack peaks at once, so the sum of nameplates overstates
the design load.

**That reasoning inverts for AI training.** Published cluster behaviour is
unambiguous:

- Meta's LLaMa 3 training on 24,000 H100s (≈30 MW IT) produces "instant
  fluctuations of power consumption across the datacenter on the order of tens
  of megawatts" during synchronization.
- "Tens of thousands of GPUs may increase or decrease power consumption at the
  same time" — driven by collective communication and coordinated checkpointing.
- Google's own comparison puts AI training facility volatility at roughly **15×**
  that of a cloud data center (≈15 MW swings versus ≈1.5 MW).

Collective operations are a synchronizing mechanism. The whole cluster is one
machine executing one program, so the racks do not merely fail to diversify —
they are *actively phase-locked*.

**Adopted: DF = 1.00.**

Using the enterprise 0.80 would have sized the IT tier at 159.9 MW instead of
199.9 MW — **a 40 MW undersizing, 20% of the campus.** On an islanded microgrid
that is not a comfort-margin error; it is the difference between a design that
holds and one that sheds load on every training job.

### And a peaking factor on top

Published peak-versus-nominal figures show transients *above* nameplate:
GB300 NVL72 nominal 142 kW, published peak design **155 kW** — a factor of
**1.09**. At campus scale that is **218 MW of transient peak against a 200 MW
nameplate IT tier.** Conventional practice would apply a margin *below*
nameplate; the correct treatment here applies one *above* it.

---

## 8. What this hands the rest of the project

### To A1.5 and Track C3

| Quantity | Value |
|---|---|
| Campus IT tier (fast-slewing) | 199.9 MW |
| Collective-phase demand reduction | 30% → **60.0 MW** |
| Dominant oscillation band | **0.5–1.5 Hz** |
| Transient peak | 218.2 MW (factor 1.09) |

### The finding that matters most

The dominant load-oscillation band is **0.5–1.5 Hz**. The MATLAB validation
anchor established that the REPCA1 plant PI loop runs at **τ ≈ 2.2 s**, a corner
near **0.45 Hz**.

**The synchronization oscillation sits entirely above the plant control
bandwidth.** The SMR plant controller cannot follow a 60 MW swing at 0.5–1.5 Hz —
it is not a dispatch problem. It has to be absorbed by machine inertia and the
fast storage layer, or it appears directly as frequency deviation.

This reframes the fast-layer trade study. The question is not only *how much*
fast MW, but whether the fast layer's own bandwidth covers 0.5–1.5 Hz. That
should be checked before the C2 sweep spends hours on MW sizing.

### To A4

The existing S1–S7 "±30% oscillation" turns out to **match the published 30%
collective-phase reduction** — the magnitude was a good guess. What is missing is
the *frequency*, and 0.5–1.5 Hz is the parameter that makes the scenario
physical. A4.2 should add it.

### To A2

- **A2.2** — the 25 MW hall is the natural unit substation block; 8 blocks.
- **A2.3** — 1,408 racks × 142 kW at the PDU sets busway and feeder current.
- **A2.4** — owns the `RECTIFIER_EFF` plane (§5) *and* the power-shelf
  redundancy topology. Sources disagree: 8 × 33 kW = 264 kW installed against a
  142 kW rack implies something between 4+4 and 7+1, and the vendor documents do
  not agree with each other. Resolve it there.

---

## 9. Design Decision Log entries

**Decision A1.1-a.** Adopt GB300 NVL72 at 142 kW/rack as the reference rack;
parameterize the design on kW/rack rather than on the platform.
*Alternatives:* GB200 NVL72 at 132 kW (current-generation, lower risk);
a generic 130 kW rack (what the project used implicitly).
*Reason:* 142 kW is a published NVIDIA reference-architecture figure rather than
a round number, and it is the platform deploying through the design window.
*Risk:* platform generations turn over faster than the facility is built — hence
the kW/rack parameterization.
*Revisit if:* the design horizon moves past the Rubin generation, where
NVIDIA has already shown ~600 kW and 1 MW rack concepts.

**Decision A1.1-b.** Define the IT tier at the rack PDU input; set
`RECTIFIER_EFF = 1.0` pending A2.4.
*Alternatives:* define at the silicon and use 0.897; keep 0.97.
*Reason:* every vendor figure and every meter is at the PDU plane; 0.97
double-counts.
*Risk:* if A2.4 selects 800 VDC, a facility-level rectifier at ~0.985 must be
added at a different plane.
*Revisit if:* A2.4 selects 800 VDC distribution.

**Decision A1.2-a.** Adopt diversity factor 1.00 with a 1.09 peaking factor
above nameplate.
*Alternatives:* enterprise 0.7–0.85 (rejected — see §7); measured DF from a
production cluster (unavailable).
*Reason:* collective operations phase-lock the cluster; published behaviour shows
coincident, not diversified, load.
*Risk:* a mixed training/inference campus would diversify somewhat; this
assumption is conservative for training-dominant use and should be revisited if
the business case shifts toward inference.
*Revisit if:* the campus is repositioned as inference-primary.

---

## 10. Open items

1. **NVSwitch tray power** is closed, not sourced. If NVIDIA publishes one, use
   it as an independent check on assumptions B3–B9.
2. **Power-shelf redundancy topology** is genuinely unresolved across vendor
   documents → A2.4.
3. **Mixed training/inference diversity** — if the campus is not training-pure,
   DF = 1.00 is conservative. Quantify only if the business case changes.
4. **Fast-layer bandwidth versus the 0.5–1.5 Hz band** — new, and it may matter
   more than MW sizing. Raise before C2.

---

## Sources

- NVIDIA, *NVL72 AI Factory Enterprise Reference Architecture — System Hardware & Components* — rack up to 142 kW, 8 power shelves × 33 kW (6 × 5.5 kW PSUs), 18 compute trays of 4× B300 + 2× Grace + 4× ConnectX-8 + 1× BlueField-3 B3240 + 1× M.2 + 4× E1.S, 9 NVLink5 switch trays (2 ASICs each), 2× SN2201 OOB switches.
- NVIDIA, *GB200 NVL72 product page* — 72 Blackwell GPUs, 36 Grace CPUs, 13.4 TB HBM3E, 130 TB/s NVLink.
- NVIDIA, *Grace CPU Superchip* — 500 W for 144 cores across two dies, including LPDDR5X.
- NVIDIA, *800 VDC architecture* — up to 5% end-to-end efficiency gain, 45% less copper versus 415 VAC, 85% more power through the same conductor, 1 MW rack target for 2027.
- NVIDIA, *BlueField-3 DPU Controller specifications* — maximum power does not exceed 150 W.
- Supermicro, *SuperCluster GB200 NVL72 datasheet* — operating power 125–135 kW, 8 power shelves of 33 kW, 4× ConnectX-7 per tray, in-rack 250 kW CDU / in-row 1.3 MW CDU.
- HPE, *NVIDIA GB200 NVL72 by HPE QuickSpecs* (via Pantheon) — 132 kW nominal GB200, 142 kW GB300 nominal, 155 kW GB300 peak, 1.3 MW in-row CDU per 8 racks.
- SemiAnalysis, *GB200 Hardware Architecture and Component Supply Chain* — 18 compute trays at ~6.3 kW, 9 NVSwitch trays, 123.6 kW total rack draw including AC rectification losses.
- SemiAnalysis, *AI Training Load Fluctuations at Gigawatt Scale* — Meta LLaMa 3 on 24k H100s (~30 MW) with instantaneous swings of tens of MW; Google cloud-vs-AI volatility ratio ≈15×; millisecond-to-second collective and checkpoint dynamics.
- *Wide-Area Power System Oscillations from Large-Scale AI Workloads*, arXiv:2508.16457 — 30% demand reduction during synchronization phases, dominant training oscillation band 0.5–1.5 Hz, 55–80% high-power duty within the cycle.
- Modal, *Decoding NVIDIA's Blackwell Products* — B100 700 W, B200 1000 W, Blackwell Ultra max TDP 1400 W.
