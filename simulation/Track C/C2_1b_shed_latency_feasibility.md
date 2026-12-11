# C2.1-b — Can A 25 MW Hall Shed In 20 ms? A Sourced Latency Budget For Three Mechanisms

**Sub-step C2.1-b of Track C · literature and equipment research, no simulation · 25 September 2026**

> **The question, in full:**
>
> *Can a 250 MW AI data center campus shed load in blocks of ~25 MW within 20 ms of a trigger?*
>
> **Why it decides something.** C2.4 priced 20 ms of shed latency at **~140 MW of grid-forming
> inverter** (a 260 MW former at 20 ms matches a 400 MW former at 40 ms). F2-a then reproduced the
> same conclusion in a second harness: at the published S7 scenario's **200 ms** shed, a **275 MW**
> former at full campus load crosses **both** UFLS stages, where at 20 ms it crossed neither.
> **Latency binds, not rating.** Decision C2.1-b commits to a **20 ms direct transfer trip**, and
> nothing in this project has ever established that 20 ms is achievable by anything. This note is
> Q9, answered from equipment data rather than from the model.

**Provenance classes used below:** `sourced` (a figure published by a manufacturer, standards body,
peer-reviewed paper or vendor technical document, cited inline) · `derived` (arithmetic on sourced or
pinned inputs, shown) · `assumed` (a choice or engineering estimate, named as one) ·
`unsourceable` (a figure that would decide something and that no public source states).

**Nothing in the model was run, read for state, or changed.** A 648-run sweep was in progress on the
workstation while this note was written; no `.py` file, no `full/runs/` record, no `.csv` and no
`acache/` entry was touched.

---

## 1 · Answer in one paragraph

**20 ms is not achievable with a circuit breaker, and it is not achievable with GPU power capping.
It is achievable, on published figures, with exactly one mechanism: a solid-state (thyristor or
IGBT) load switch at the hall feeder or at the unit-substation low-voltage side.** The fastest
medium-voltage vacuum breaker whose opening time is published parts its contacts in **22.9 ms at
best and 33 ms typically** ([ABB ADVAC](https://docs.ips.us/docs/W1003355.pdf),
[Siemens TechTopics 6](https://manuals.npeinc.com/pdf/Adobe%20E-Manuals/AC%20Stuff%20from%20Voyten/Tech%20Topics/interrupting%20time.pdf))
— the 20 ms budget is spent **before any signalling, relay or arcing time is counted**, and a
realistic direct-transfer-trip-to-current-zero figure is **27 ms floor, 42–58 ms typical**. GPU power
capping is slower than it looks: the NVML cap write is ~5 ms, but the measured end-to-end response
of the only published grid-responsive GPU controller is **97 ms median**, with a **best-case
open-loop floor of ~24 ms** ([GridPilot, EPFL](https://arxiv.org/html/2605.26384)) — and capping
cannot reach the shed *depth* the model applies, because GPU power has a non-zero configurable floor.
Solid-state switching is the outlier: **1/4 cycle = 4.17 ms** is a published transfer time for
5–38 kV static transfer switches at up to 40 MVA
([EPRI 1020086](https://restservice.epri.com/publicdownload/000000000001020086/0/Product),
[Electric Energy](https://electricenergyonline.com/energy/magazine/26/article/considerations-involving-the-application-of-medium-voltage-subcycle-static-transfer-switches.htm)),
and the hard physical bound for a thyristor opening on load current is one half cycle to natural
current zero, **8.33 ms**.

**So C2.1-b is not wrong, but it is under-specified in a way that changes the design.** It names a
latency and a signalling method (*direct transfer trip*) and does not name the **interrupting
device**, and the device is the whole question. Written as it stands, a reviewer who assumes a hall
breaker will read 20 ms and be wrong by a factor of two to three.

Two findings fell out that were not asked for and that matter as much as the verdict:
the **GB300 NVL72 reference rack ships with a feature whose explicit purpose is to prevent the campus
from dropping load quickly** (§4.4), and the **project's own model already says the fallback is
survivable** (§7.2) — which reframes this from a feasibility failure into a costed choice.

---

## 2 · Method

1. Fixed the electrical target from the frozen campus structure: the shed block is **one hall**,
   **24.99 MW**, **one 34.5 kV feeder**, **12 × 3000 kVA unit substations** (A1.2, A2.1, A2.2).
2. Decomposed the 20 ms into a **budget with named terms** — trigger, decide, signal, actuate,
   interrupt — so that each mechanism is costed against the same arithmetic rather than against a
   single vendor headline (§3.1).
3. For each of the three candidate mechanisms, searched for **manufacturer datasheets, IEEE/ANSI
   standard values, and peer-reviewed or vendor technical papers**, in that order of preference, and
   recorded the figure, its source, and its provenance class. Trade press was used only where nothing
   better exists, and is marked.
4. Where the published figure is for a *different* action than shedding (a transfer rather than an
   open, a fault interruption rather than a load interruption), **said so and re-derived the bound for
   the action actually required** rather than quoting the headline.
5. Re-read C2.4's latency cliff at the latency each mechanism actually reaches (§7).

**What this note does not do.** It runs nothing. Every frequency figure quoted is `sourced` to C2.4,
C2.3, C3 or F2-a; none is new. It also does not price anything — the `$/kW` comparison against
140 MW of inverter is Track D's, and is flagged as the obvious next step (§9).

---

## 3 · The target, and the budget the mechanisms are costed against

### 3.1 · What 20 ms has to contain

A shed latency is not one number. It is the interval from **the trigger instant** (the reactor trip
signal asserting, which is t = 0 in every C2.4 and F2-a run) to **the instant campus real power has
actually fallen**. Five terms, and every mechanism pays some of them:

| Term | What it is |
|---|---|
| **L_trigger** | trigger contact or signal asserting to the shedding controller's input being aware of it |
| **L_decide** | any measurement, logic or arming decision between input and output |
| **L_signal** | controller output to the interrupting device's actuator being energised |
| **L_actuate** | actuator energised to the interrupting element beginning to act |
| **L_interrupt** | element beginning to act to current actually ceasing (or power actually falling) |

**A direct transfer trip is precisely a scheme that drives L_decide to zero.** That is its whole
value and it is a real one: it removes the frequency relay from the loop, which C2.4 established is
mandatory, since *"by the time a frequency relay has measured the consequence, the consequence has
happened twice"* — the 100 ms row of the cliff table lands at 58.5035 Hz, which **is** UFLS stage
2's pickup. **But a direct transfer trip does not touch L_actuate or L_interrupt, and those are where
the milliseconds actually are.** This is the central arithmetic error the decision is exposed to:
C2.1-b was reasoned to from a protection argument about *decision* latency, and the binding terms are
*mechanical*.

### 3.2 · The block, in amperes

`derived`, from the frozen structure:

| Quantity | Value | Basis |
|---|---|---|
| Hall IT load at PDU | **24.99 MW** | 176 racks × 142 kW (A1.2) |
| Hall current at 34.5 kV | **418 A** at unity pf, **440 A** at 0.95 pf | 24.99e6 / (√3 × 34 500) |
| Hall current at 480 V, aggregate | **~30.1 kA** | 24.99e6 / (√3 × 480) |
| Per unit substation, 480 V side | **~2 505 A**, 69 % of a 3000 kVA sub's 3608 A | 30.1 kA / 12 |

**Why this matters for mechanism choice:** 418 A at 34.5 kV is a *small* switching duty — well inside
published solid-state ratings (1400 A, 40 MVA at 38 kV) — whereas 30 kA at 480 V has to be split
across 12 devices. Both are viable; they are different products with different lead times, and the
34.5 kV side is one device per hall against twelve.

---

## 4 · Mechanism 1 — circuit breakers

### 4.1 · The standards frame, and why "3-cycle" is already a fail

ANSI/IEEE C37.04 defines **rated interrupting time** as *"the maximum permissible interval between the
energizing of the trip circuit at rated control voltage ... and the interruption of the current in the
main circuit in all poles"*
([Siemens TechTopics 6](https://manuals.npeinc.com/pdf/Adobe%20E-Manuals/AC%20Stuff%20from%20Voyten/Tech%20Topics/interrupting%20time.pdf), `sourced`).
That is exactly L_actuate + L_interrupt, which is the part a transfer trip cannot help.

| Class | Rated interrupting time | Of which, opening time | Source |
|---|---|---|---|
| 2-cycle | 33 ms | 1.0 cycle | [IEEE R5 Houston MV switchgear](https://r5.ieee.org/houston/wp-content/uploads/sites/32/2016/01/7-MV-Switchgear-Mar-24-25.pdf) `sourced` |
| **3-cycle** | **50 ms** | **1.5 cycles = 25 ms** | same, and [ABB ADVAC](https://docs.ips.us/docs/W1003355.pdf) *"total interrupt time is 50 ms or less"* |
| 5-cycle | 83 ms | 2.5 cycles = 42 ms | same, ADVAC *"83 ms or less"* |

**The fastest commonly available medium-voltage class has a rated interrupting time 2.5× the entire
20 ms budget.** Nothing in the C37.06 preferred-ratings family is close.

### 4.2 · Actual measured times, which are better than rated and still too slow

Ratings are worst-case; real breakers are faster. This is the strongest case that can be made for a
breaker, and it still fails:

| Breaker | Opening time (trip energised → contacts part) | Arcing | Total | Source |
|---|---|---|---|---|
| Siemens GMI | **33 ms nominal, 25–41 ms range** | 9 ms avg, 2–17 ms | **42 ms nominal, 27–58 ms** | [TechTopics 6](https://manuals.npeinc.com/pdf/Adobe%20E-Manuals/AC%20Stuff%20from%20Voyten/Tech%20Topics/interrupting%20time.pdf) `sourced` |
| ABB ADVAC, 3-cycle | **22.9–34.0 ms** / 26.4–34.3 ms | — | ≤ 50 ms | [ADVAC guide](https://docs.ips.us/docs/W1003355.pdf) `sourced` |
| ABB ADVAC, 5-cycle | 57.5–70.9 ms / 60.0–70.3 ms | — | ≤ 83 ms | same `sourced` |
| ABB ADVAC, coil-operated | opening 40–60 ms (Table 5); UV coil 60–80 ms | — | — | same `sourced` |
| Eaton VCPW-ND | **30–45 ms** | — | 3-cycle (IEC) | [Eaton/WESCO 1A33585G02](https://buy.wesco.com/static/catalog/products/images/PDF/1A33585G02.pdf) `sourced` |

> **The single cleanest statement in this note: 22.9 ms is the fastest published opening time for a
> medium-voltage vacuum breaker, and the contacts have not yet parted at that instant. The 20 ms
> budget is exhausted by L_actuate alone, before L_trigger, L_signal or L_interrupt are counted.**

**One correction in the breaker's favour, which does not rescue it.** The 9 ms average / 17 ms maximum
arcing time above is for *fault* current. A load shed interrupts **load** current, and a vacuum
interrupter clears at the first natural current zero after contact parting — at 60 Hz that is
**≤ 8.33 ms, ~4.2 ms on average** (`derived`). So a load-shedding breaker's honest total is
**opening + ≤8.33 ms**: a **27 ms absolute floor** with the fastest published mechanism, **42–58 ms
typical**.

### 4.3 · What a direct transfer trip actually buys, in milliseconds

The signalling terms, all `sourced`:

| Term | Fastest published | Typical / worst published | Source |
|---|---|---|---|
| Relay output contact, high-speed high-current interrupting | **0 µs pickup** | 8 ms dropout | [SEL-451 data sheet](https://selinc.com/api/download/7413/) |
| Relay output contact, standard | 6 ms pickup | 6 ms dropout | same |
| Relay processing interval | **2.08 ms** (8× per cycle) | — | same |
| Instantaneous overcurrent element, max operate | — | **25 ms** (1.5 cycles) | same |
| IEC 61850 GOOSE, device to device | **< 3 ms** | 7 ms measured max on Relion IEDs | [SEL-451](https://selinc.com/api/download/7413/); [ABB GOOSE paper](https://library.e.abb.com/public/dc853877595c4086ae649ca29924c0ec/Paper_GOOSE%20Utilisation%20in%20Protection.pdf) |
| IEC 61850-5 type 1A trip requirement | 3 ms (P2/P3) | 10 ms (P1) | [ABB GOOSE paper](https://library.e.abb.com/public/dc853877595c4086ae649ca29924c0ec/Paper_GOOSE%20Utilisation%20in%20Protection.pdf) |
| SEL MIRRORED BITS relay-to-relay | 3 ms | 6 ms | [SEL-451](https://selinc.com/api/download/7413/) |
| **Hardwired copper**, aux signalling relay make/break | **8–10 ms** | input conditioning 10–50 ms total | [ABB GOOSE paper](https://library.e.abb.com/public/dc853877595c4086ae649ca29924c0ec/Paper_GOOSE%20Utilisation%20in%20Protection.pdf) |

**Two consequences, and the second is counter-intuitive.**

1. **The signalling is cheap: 0–6 ms.** A transfer trip from a high-speed relay output over fibre,
   direct to the trip coil, costs **~3 ms**. The decision C2.1-b makes is therefore *correct in its
   reasoning* — removing the frequency relay removes 25 ms of element operate time plus the 100 ms
   dwell the project's own relay scan requires.
2. **"Hardwired" is not the fast option.** An interposing auxiliary relay costs 8–10 ms to make and
   input conditioning 10–50 ms; a fibre GOOSE or MIRRORED BITS path at <3 ms beats a copper path that
   goes through an aux relay. **If C2.1-b is implemented as a hardwired trip through interposing
   relays, it is slower than the fibre scheme it was chosen over.** The decision should specify
   *direct to trip coil, from a high-speed output*, not merely *hardwired*.

**Best-case breaker budget**, `derived` from the sourced terms above, every term taken at its most
favourable published value:

```
L_trigger    1 ms   (fast input, assumed from the 1 ms UDP figure in GridPilot; SEL input
                     conditioning would be worse)
L_decide     0 ms   (direct transfer trip — this is what C2.1-b buys)
L_signal     0 ms   (high-speed high-current interrupting output, 0 us pickup)
L_actuate   22.9 ms (fastest published MV vacuum opening time, ABB ADVAC 3-cycle)
L_interrupt  4.2 ms (mean wait to natural current zero at 60 Hz; 8.33 ms worst)
             ------
TOTAL     ~28 ms best case, ~31 ms worst-case current zero
```

Typical, with a Siemens GMI-class breaker and a fibre trip: **3 + 33 + 4.2 = ~40 ms**, worst case
**6 + 41 + 8.3 = ~56 ms**.

### 4.4 · Fast and high-speed alternatives in the breaker family

| Device | Opening / interrupting time | Status | Source |
|---|---|---|---|
| Thomson-coil (electromagnetic repulsion) ultra-fast vacuum switch | **3 mm gap at 2 ms**; design target **15 kV / 630 A / 1 ms** | **Research.** No 34.5 kV commercial product found | [NCSU FREEDM](https://www.freedm.ncsu.edu/wp-content/uploads/2017/11/Active-Damping-of-Ultrafast-Mechanical-Switches.pdf) `sourced` |
| 2-cycle MV breaker | 33 ms rated | Exists in the ratings family; still > 20 ms | [IEEE R5 Houston](https://r5.ieee.org/houston/wp-content/uploads/sites/32/2016/01/7-MV-Switchgear-Mar-24-25.pdf) `sourced` |

The Thomson-coil switch is the only mechanical device in the literature that opens inside 20 ms, and
**630 A at 34.5 kV is 37 MVA — enough for a hall with margin** (`derived`). It is genuinely the right
size. It is also a research artefact: the cited work is a 15 kV laboratory switch inside a hybrid DC
breaker programme, it still needs a current-zero or a commutation path to interrupt AC, and **no
vendor datasheet for a 34.5 kV repulsion-actuator load switch was found** (`unsourceable`).

### 4.5 · What integrated fast load shedding systems actually achieve

Two independent figures for the *control* half of the problem, which bound how good L_trigger +
L_decide + L_signal get in practice:

| System | Published figure | Note |
|---|---|---|
| SEL contingency-based load shedding | **"typical round-trip time, excluding the breaker operation, is expected to be between 30 and 50 milliseconds"** | [SEL 135487](https://selinc.com/api/download/135487/) `sourced`. Note *excluding the breaker* |
| ETAP intelligent load shedding | **"within 25 milliseconds or less to an event"** | [ETAP iLS](https://etap.com/solutions/load-shedding-system) `sourced` but **vendor marketing**, one case study, no test method given |

**A commercial fast load shedding system, with its published control latency and a breaker added, lands
at 55–100 ms.** That is the 60–100 ms region of C2.4's cliff, where stage 1 has already picked up and
the 100 ms row *is* stage 2's pickup. **This is the strongest available evidence that C2.1-b's 20 ms
cannot be bought as an off-the-shelf load shedding scheme.** A direct transfer trip beats both figures
by removing L_decide — which is the correct instinct — but it cannot beat the breaker.

> **Mechanism 1 verdict:** **not achievable inside 20 ms.** Achievable inside **~28 ms** with the
> fastest published vacuum breaker, a high-speed relay output and a fibre trip; **~40 ms typical**;
> **~56 ms worst case**. A 5-cycle breaker, which is the common 38 kV class, is **~70–90 ms**.

---

## 5 · Mechanism 2 — GPU and rack-level power capping

### 5.1 · The distinction that decides this section

NVIDIA's own management library documents **three different throttle mechanisms with three different
paths** ([NVML clocks event reasons](https://docs.nvidia.com/deploy/nvml-api/group__nvmlClocksEventReasons.html), `sourced`):

| NVML reason | Documented trigger | Path |
|---|---|---|
| **SW Power Cap** | *"the clocks have been optimized to ensure not to exceed currently set power limits"* | software, driver-enforced |
| **HW Power Brake Slowdown** | *"External Power Brake Assertion being triggered (e.g. by the system power supply)"* | **hardware pin, asserted externally** |
| **HW Slowdown** | temperature, external power brake assertion, or *"power draw is too high and Fast Trigger protection is reducing the clocks"* | hardware |

**A hardware power brake asserted by the power supply is exactly the primitive a 20 ms shed would
want.** It is documented to exist. **Its latency is not published anywhere** — `unsourceable`, and
§8 records it as the single highest-value question to put to NVIDIA.

### 5.2 · The software path, measured

The only published closed-loop grid-responsive GPU power controller with an end-to-end latency budget
is **GridPilot** (Constantinescu & Atienza, Embedded Systems Laboratory, EPFL), tested on three
Tesla V100 SXM2 32 GB at 300 W TDP ([arXiv 2605.26384](https://arxiv.org/html/2605.26384), `sourced`):

| Term | Measured |
|---|---|
| L_trigger (UDP socket read) | **≈ 1 ms** |
| L_decide (lookup table) | **< 50 µs** |
| L_actuate (NVML cap write) | **≈ 5 ms**; *"worst-case NVML cap-update latency is ~5 ms"* |
| L_settle (PID settling on the V100 thermal plant) | **≈ 90 ms** |
| **End-to-end, median** | **97.2 ms** (matmul) / 97.5 ms (inference) / 97.8 ms (bursty) |
| End-to-end, max over 90 trials | **101.1 ms** |
| Inner-loop step response, settle to ±2 % of new setpoint | **18 / 21 / 29 ms median** |
| Control loop period, per-GPU tier | 5 ms (200 Hz) |
| Grid service targeted | Nordic Fast Frequency Reserve, **700 ms** activation window, ~6.9× margin |

**The honest best case for software capping**, `derived` by taking a single open-loop cap write with
no PID iteration and the fastest of the three settling figures: **1 + 0.05 + 5 + 18 ≈ 24 ms**.
**Still outside 20 ms**, and that is on a 300 W V100 with the most favourable workload, tuned by the
paper's own authors, with the closed loop removed.

Corroborating figures, all `sourced`:

| Source | Figure |
|---|---|
| Microsoft, [ASPLOS'24 LLM power study](https://www.microsoft.com/en-us/research/wp-content/uploads/2024/03/GPU_Power_ASPLOS_24.pdf) | in-band (`nvidia-smi`) config changes *"can typically be done within a few milliseconds"*; **out-of-band via SMBPBI up to 40 s**; *"power brake, a faster OOB option, brings all GPUs down to almost a halt **within 5 seconds**"* |
| Microsoft, [IGCC 2012](https://www.microsoft.com/en-us/research/wp-content/uploads/2012/06/IGCC2012.pdf) | OS frequency change 10–50 ms; **power** change 100–300 ms, smallest adjacent-level 60 ms; total actuation **110–350 ms** |
| Google, [Thunderbolt, OSDI'20](https://www.usenix.org/system/files/osdi20-li_shaohong.pdf) | polling 1/s, parameters updated every second, **5 s end-to-end budget**, typical trigger-to-significant-reduction **~2 s**. Actuator response times: **RAPL 100 µs, DVFS 100 µs, CPU bandwidth control 1 ms** |
| Emerald AI with EPRI and National Grid, [arXiv 2606.25098](https://arxiv.org/html/2606.25098v1) | field demonstration: **30 % reduction in ~40 s**, **40 % in ~1 min**, *"zero-notice, immediate-ramp-down"* |
| Li & Li, U. Alberta, [arXiv 2502.01647](https://arxiv.org/html/2502.01647v2) | GPU current falls to near-idle *"within milliseconds"* at a checkpoint; *"at least a few AC cycles are involved in stabilizing current after the GPU load drop"*; PSU cascade is the *"fundamental timescale bottleneck"* |

> **The pattern is consistent across three hyperscalers and two universities: the hardware actuators
> are 100 µs–1 ms, and every published orchestration path around them is 24 ms at the absolute floor,
> ~100 ms realistically, and seconds to a minute in field deployment.** Google's 100 µs RAPL figure
> against Thunderbolt's own 2 s reaction time is the same gap, measured at a hyperscaler: the actuator
> is never the problem, the path to it always is.

### 5.3 · Depth, and why capping cannot be the shed at all

Even at zero latency, capping does not do what the model does. The model's shed is a **step to zero**
— 211.40 MW in the A0 anchor case, 100.00 MW in A3. Capping is proportional and floored:

| Figure | Value | Source |
|---|---|---|
| A100 power caps swept | 300–400 W on a 400 W part, i.e. **25 % depth** | [Microsoft ASPLOS'24](https://www.microsoft.com/en-us/research/wp-content/uploads/2024/03/GPU_Power_ASPLOS_24.pdf) `sourced` |
| Peak power reduction from frequency locking, inference | **up to 20 %** | same `sourced` |
| Thunderbolt actuator floors (CPU, as an analogue) | RAPL to **0.22** of peak; DVFS only to **0.57**; CPU bandwidth to **0.34** | [OSDI'20](https://www.usenix.org/system/files/osdi20-li_shaohong.pdf) `sourced` |
| GB300 NVL72 configurable floors | **"GPU-active floor power"** and **"GPU-idle floor power"** are explicit tunables | [NVIDIA](https://developer.nvidia.com/blog/how-new-gb300-nvl72-features-provide-steady-power-for-ai/) `sourced` |

**Capping a hall gets 20–30 % of its GPU power, not 100 % of its load.** To produce the modelled
24.99 MW block by capping alone, roughly **3.5–5 halls** would have to be capped to their floor
(`derived`), which is a campus-wide action with a campus-wide compute cost, and it still leaves the
cooling load — a hall is *"one cooling loop"* — untouched. **Capping and a hall shed are not the same
control action and cannot be substituted for one another in the model.**

### 5.4 · The finding that was not asked for: the reference rack is designed to resist this

The GB300 NVL72 — the project's reference rack — ships **power smoothing**, and reading its mechanism
against this question is uncomfortable ([NVIDIA](https://developer.nvidia.com/blog/how-new-gb300-nvl72-features-provide-steady-power-for-ai/), all `sourced`):

* **65 joules per GPU** of capacitive energy storage in the power shelf, *"about half of the volume is
  occupied by capacitors"*, managed by a new charge-management controller.
* **Ramp-down is deliberately slowed**: *"GPU burn system continues to dissipate power"*, with the
  ramp-down rate a configurable parameter.
* Non-zero **GPU-active and GPU-idle floor power**, configurable.
* Result claimed: *"peak power demand seen by the grid is reduced by 30 % when training the Megatron
  LLM"*.

`derived`, and this is the number that matters: **65 J/GPU × 72 GPUs = 4 680 J per rack. Against a
142 kW rack that is 33.0 ms of full-power stored energy.** Scale-invariant, so the same 33 ms holds
for the hall and for the campus IT load.

> **A 20 ms GPU-side power reduction would not be visible at the hall transformer inside 20 ms,
> because the power shelf capacitors hold ~33 ms of rack energy and the charge-management controller
> will recharge them.** The rack's power-smoothing feature exists specifically to decouple
> grid-observed power from GPU power on the tens-of-milliseconds timescale — which is precisely the
> timescale C2.1-b operates on. **The reference hardware is engineered against the control action the
> decision assumes.** A breaker or switch upstream of the shelf is unaffected by this; a GPU-side cap
> is defeated by it.

This also cuts the other way and is worth carrying to C3: **the campus has ~33 ms of distributed
ride-through it is not currently credited with anywhere in the model.**

> **Mechanism 2 verdict:** **not achievable inside 20 ms, and not the right action even if it were.**
> Software capping floor **~24 ms** (`derived`, optimistic), **~97 ms** measured end-to-end, seconds
> in field deployment; depth **20–30 %**, not a step to zero; and the reference rack's power smoothing
> buffers ~33 ms of the response. The hardware power brake path is documented to exist and its latency
> is **`unsourceable`**.

---

## 6 · Mechanism 3 — everything else the literature offers

### 6.1 · Solid-state and static switches — the only mechanism that clears 20 ms

| Figure | Value | Source |
|---|---|---|
| MV sub-cycle static transfer switch, transfer time | **"less than 1/4 of a 60 Hz cycle or 4.17 mSec"** | [Electric Energy Online](https://electricenergyonline.com/energy/magazine/26/article/considerations-involving-the-application-of-medium-voltage-subcycle-static-transfer-switches.htm) `sourced` |
| Voltage classes available | **5 kV to 38 kV**; a *"Silicon Power 38 kV switch operating at 33 kV"* | same `sourced` |
| Rating | up to **1 400 A**, *"up to 40 MVA at 38 kV"* | same `sourced` |
| EPRI: fastest solid-state target | **1/4 cycle**; vacuum-switch designs 1½–2 cycles; legacy electromechanical *"a few seconds up to approximately ten seconds"* | [EPRI 1020086](https://restservice.epri.com/publicdownload/000000000001020086/0/Product) `sourced` |
| EPRI: installed MV thyristor switches cited | 15 kV / 600 A (Ford, mobile), **38 kV (PECO, Pennsylvania)**, 15 kV (Applied Materials) | same `sourced` |
| **Thyristor (SCR) turn-off** | *"slow turn-off speed: typically larger than 500 µs"*, and **cannot turn off until current crosses zero** | same, and [Electric Energy](https://electricenergyonline.com/energy/magazine/26/article/considerations-involving-the-application-of-medium-voltage-subcycle-static-transfer-switches.htm) `sourced` |
| **GTO / IGBT turn-off** | *"fast turn-off speed ... typically less than 10 µs"*, gate-controlled, force-commutated | [EPRI 1020086](https://restservice.epri.com/publicdownload/000000000001020086/0/Product) `sourced` |
| IGBT voltage classes commercially available | 1.2, 1.7, 2.5, 3.3, **6.5 kV at 600 A** | same `sourced` |
| LV static transfer switch, commercial | **2–4 ms**, *"approximately one-quarter cycle"*, 250–4000 A, 208–600 V | [LayerZero](https://www.layerzero.com/service-and-support/faqs/what-is-a-static-transfer-switch/) `sourced` |
| MV solid-state **circuit breaker** at 15 kV+ | µs interruption, **research only** — paralleled 15 kV SiC ETO devices | IEEE 8341247 `sourced` as research; no commercial 34.5 kV datasheet found, `unsourceable` |

**The action has to be re-derived, because every published figure is for a *transfer*, not an open.**
A static transfer switch commutates load from one source to another; the 4.17 ms figure is the time to
move it. Shedding a hall is an **open**, with no alternate source to commutate into. Two honest bounds
(`derived` from the sourced device physics):

* **Thyristor / SCR switch:** gate drive is removed on the trip signal, and the device stops
  conducting at the next natural current zero. **Bound: ≤ 8.33 ms, ~4.2 ms mean at 60 Hz.**
  No commutation circuit needed, because we are opening, not transferring.
* **GTO / IGBT switch:** force-commutated, gate turn-off **< 10 µs**, with no current-zero wait.
  But 6.5 kV / 600 A is the commercial device ceiling, so a 34.5 kV switch requires **series device
  stacking** — which is exactly why the field installations EPRI cites are thyristor-based.

**Total budget for a solid-state hall switch**, `derived`:

```
L_trigger    1 ms    (fast input)
L_decide     0 ms    (direct transfer trip)
L_signal     0-3 ms  (high-speed relay output, or fibre GOOSE)
L_actuate  <<1 ms    (gate drive)
L_interrupt  4.2 ms  mean / 8.33 ms worst  (SCR, to natural current zero)
                     or <0.01 ms (IGBT/GTO, force-commutated)
            --------
TOTAL      ~5-12 ms, worst case ~12 ms
```

> **This is the only mechanism whose published figures fit inside 20 ms, and it fits with roughly 8 ms
> of margin.** It is also the only one at the right voltage class and the right power in the same
> sentence: 418 A at 34.5 kV against a published 1 400 A / 40 MVA at 38 kV.

**The low-voltage variant is the more procurable version of the same answer.** Doing the shed on the
480 V side of the unit substations uses a product class that is commercially abundant — 2–4 ms,
250–4000 A, 208–600 V, with LayerZero, Cyberpower, Raritan, ABB and others in the market — at
**~2 505 A per substation, 12 per hall, 96 campus-wide** (`derived`, §3.2). It costs 96 devices instead
of 8 and it leaves the unit-substation transformers energised at no-load, which changes the modelled
shed by roughly a few hundred kW campus-wide (`assumed`, not computed here).

### 6.2 · UPS / BBU-mediated shedding

**No published figure supports this as a shed mechanism, and the physics runs the wrong way.** The
GB300 power shelf and the emerging "AI UPS" product class exist to **absorb** transients, not to create
them:

* GB300: 65 J/GPU, capacitors *"charge during times of low GPU power demand and discharge during times
  of high GPU power demand"* ([NVIDIA](https://developer.nvidia.com/blog/how-new-gb300-nvl72-features-provide-steady-power-for-ai/), `sourced`) → **33 ms buffer**, §5.4.
* Bidirectional UPS at 3.5 MW/module, *"almost instantaneous"*, but **no millisecond figure published**
  ([IEEE Spectrum](https://spectrum.ieee.org/data-center-power-fluctuation), `sourced` as trade press,
  and this is the **weakest source cited in this note**).

A UPS-mediated shed would mean commanding the UPS to stop drawing from upstream and run the hall from
stored energy, which is a **transfer**, not a shed — the load does not disappear, it moves. For frequency
support that is not useless (it is the same effect as more inverter), but **it is not the 25 MW block
the model applies**, and it consumes the ride-through §5.4 identifies. `assumed`: treat as out of scope
for C2.1-b and hand the 33 ms buffer to C3 instead.

### 6.3 · Rack PDU outlet control

Switched rack PDUs actuate mechanical latching relays over an SNMP/network command path. **No vendor
publishes a switching latency** (`unsourceable` after searching APC, Server Technology, Raritan and
Cyberpower product literature). `derived` from the structure of the path — network command, embedded
controller poll, mechanical relay — the figure is **hundreds of milliseconds at best**, and the action
is per-outlet across 176 racks per hall. **Not a candidate.** Recorded so the option is closed rather
than unexamined.

---

## 7 · The comparison, in milliseconds

### 7.1 · Every mechanism on one axis

| Mechanism | Best published / derived | Realistic | Worst | Inside 20 ms? | Strongest source |
|---|---:|---:|---:|:---:|---|
| **Solid-state hall switch, IGBT/GTO** | **~1 ms** | ~4 ms | ~12 ms | **YES** | EPRI 1020086 (<10 µs gate turn-off) |
| **Solid-state hall switch, SCR** | **~5 ms** | ~8 ms | **~12 ms** | **YES** | EPRI 1020086 + Electric Energy (4.17 ms, 38 kV, 40 MVA) |
| **LV solid-state switch, unit-sub side** | ~3 ms | ~6 ms | ~10 ms | **YES** | LayerZero (2–4 ms, 208–600 V) |
| Thomson-coil ultra-fast vacuum switch | ~2 ms travel | — | — | yes, but **not a product** | NCSU FREEDM (research) |
| **MV vacuum breaker, 3-cycle + DTT** | **~28 ms** | **~40 ms** | ~56 ms | **NO** | ABB ADVAC (22.9 ms opening) |
| MV vacuum breaker, 5-cycle + DTT | ~62 ms | ~75 ms | ~90 ms | **NO** | ABB ADVAC (57.5 ms opening) |
| Commercial fast load-shed scheme + breaker | ~55 ms | ~75 ms | ~100 ms | **NO** | SEL 135487 (30–50 ms *excl.* breaker) |
| **GPU power capping, software (NVML)** | **~24 ms** | **~97 ms** | ~101 ms | **NO** | GridPilot / EPFL |
| GPU power capping, OOB / SMBPBI | ~5 s | ~40 s | — | **NO** | Microsoft ASPLOS'24 |
| GPU power capping, hardware power brake | **unsourceable** | — | — | **unknown** | NVML docs (exists; no latency) |
| Workload orchestration (field-demonstrated) | ~40 s | ~60 s | hours | **NO** | Emerald AI / EPRI / National Grid |
| Rack PDU outlet switching | unsourceable | ~100s of ms | — | **NO** | none |

**What drives the width of each range.** For breakers it is **mechanism scatter plus the current-zero
wait**: the ADVAC 3-cycle opening band alone is 22.9–34.3 ms, an 11 ms spread on a 20 ms budget, and
the arcing term adds 0–8.33 ms depending on where in the cycle the trip lands. That phase dependence is
irreducible — it is not a tolerance to be engineered out. For GPU capping it is **whether the loop is
closed**: 18 ms of settling if a single open-loop cap is written, ~90 ms if a PID converges, and the
published systems all close the loop because an open-loop cap on a varying workload does not hold a
setpoint. For solid-state it is **device family**: force-commutated devices have no current-zero wait
and thyristors do.

### 7.2 · Re-reading C2.4's ladder at the latencies that are actually reachable

C2.4's measured cliff, 250 MW former, 0 MW retained (`sourced`, C2.4 §2), with this note's mechanism
budgets placed on it:

| Shed lands at | Nadir | Margin to 59.3 Hz | Mechanism that lands here |
|---:|---:|---:|---|
| **5–12 ms** | — | **≥ +349 mHz** (at least as good as the 20 ms row) | **solid-state hall switch** |
| **20 ms** | 59.6487 | **+349 mHz** | C2.1-b as written |
| *28 ms* | *~59.51 interpolated* | *~+213 mHz* | **fastest possible breaker** — **INTERPOLATED, NOT MEASURED** |
| **40 ms** | 59.3105 | **+10.5 mHz** against ±10.4 mHz ripple — *on the line* | **typical breaker + fibre DTT**; software GPU cap |
| *56 ms* | *~59.04 interpolated* | *~−257 mHz — stage 1 fires* | breaker worst case |
| 60 ms | 58.9759 | −324 mHz | — |
| 80 ms | 58.7174 | −583 mHz | 5-cycle 38 kV breaker |
| **100 ms** | 58.5035 | −797 mHz — **this row IS stage 2's pickup** | commercial load-shed scheme; GPU cap closed-loop |
| 200 ms | 58.1020 | −1198 mHz | the published S7 scenario |

> **The most useful thing this note produces is the gap in that table.** C2.4 measured 20 and 40 ms and
> nothing between, and **the fastest achievable breaker lands at 28 ms — inside the unmeasured
> segment, on the steepest part of the curve.** The two interpolated rows above are `derived` by linear
> interpolation across a segment C2.4 itself describes as a cliff, and **linear interpolation across a
> cliff is not evidence.** Whether a breaker-based shed holds or fails is currently **unknown, and it
> is four runs away from being known**: sweep shed latency at **25, 30, 35, 45 and 55 ms** at the 250
> and 275 MW ratings. That is the highest-value follow-on in this note and it needs no new inputs.

**And the fallback is already measured as survivable.** `andes_v13.py` records that UFLS stage 1 sheds
10 % of facility load — **25 MW, one hall** — and that **all 81 S7 runs survive it**, and that the
preemptive shed and UFLS are *substitutes, with UFLS the cheaper one* (`sourced`, model commentary).
So the consequence of a breaker-based shed at 40–56 ms is **a stage-1 UFLS event the project has
already measured 81 times**, not a loss of the island. C3 independently measured that a stage-1 shed
*terminates* the excursion.

---

## 8 · Verdict, and what it means for C2.1-b

### 8.1 · Per mechanism

| Mechanism | Verdict |
|---|---|
| **Circuit breakers** | **NOT achievable inside 20 ms.** Achievable inside **~28 ms** best case with the fastest published MV vacuum breaker, a 0 µs high-speed relay output and a fibre direct transfer trip; **~40 ms** typical; **~56 ms** worst case; **~75 ms** for the common 5-cycle 38 kV class. The 20 ms budget is exhausted by the breaker's own opening time before signalling is counted. |
| **GPU / rack power capping** | **NOT achievable inside 20 ms, and the wrong control action regardless.** Software floor **~24 ms** derived-optimistic, **~97 ms** measured, 40 s field-demonstrated. Depth is 20–30 %, not a step to zero, so it cannot produce the modelled block. The reference rack's power smoothing buffers ~33 ms of any GPU-side reduction from the transformer. The hardware power-brake latency is **unsourceable**. |
| **Solid-state / static hall switch** | **ACHIEVABLE inside 20 ms**, at **~5–12 ms** (SCR) or **~1–4 ms** (IGBT/GTO), on published 5–38 kV / 40 MVA / 1 400 A ratings. This is the only mechanism that clears the requirement. |
| Thomson-coil ultra-fast switch | Achievable on physics (~2 ms), **not procurable** — no 34.5 kV product datasheet exists. |
| UPS / BBU-mediated | Not a shed. It is a transfer, it consumes the campus's own ride-through, and no millisecond figure is published. |
| Rack PDU control | Not a candidate. Hundreds of ms at best, 176 devices per hall. |

### 8.2 · So: is C2.1-b sound as written?

**The latency is defensible. The decision is under-specified in the one place that decides whether the
latency is real.**

C2.1-b says *20 ms direct transfer trip*. That names **L_decide = 0** and nothing else, and this note
shows that L_decide was never the binding term — **L_actuate is.** Three specific consequences:

1. **The decision must name the interrupting device.** *"20 ms direct transfer trip to a solid-state
   hall switch"* is achievable and sourced. *"20 ms direct transfer trip"* read by any protection
   engineer as a breaker trip is **not achievable, by a factor of 1.4 to 2.8.**
2. **The decision must say "direct to trip coil from a high-speed output", not "hardwired".** An
   interposing auxiliary relay costs 8–10 ms, and input conditioning 10–50 ms; a fibre GOOSE path at
   <3 ms beats a copper path through an aux relay (§4.3). As commonly implemented, "hardwired" is the
   *slower* choice.
3. **The 20 ms figure should be restated as a device requirement, not a scheme requirement.** The
   honest form: *the shed device must interrupt in ≤ 12 ms, which excludes mechanical breakers and
   requires a static switch at the hall feeder or the unit-substation LV side.*

### 8.3 · Recommended restructuring — split C2.1-b in two

**C2.1-b(i) — the requirement.** Shed latency ≤ 20 ms, mechanism **named**: a solid-state / static
load switch at the hall feeder (34.5 kV, ~418 A) or, as the more procurable variant, at the 480 V side
of the 12 unit substations (~2 505 A each). Budget ~5–12 ms, margin ~8 ms. Carries a **procurement
risk**, not a physics risk: the MV installations EPRI cites are from an older product generation and
**no current 34.5 kV vendor datasheet was located** (§9).

**C2.1-b(ii) — the fallback, which must be costed rather than assumed away.** If the shed device is a
conventional vacuum breaker, latency is **28–56 ms** and the design must either buy inverter — C2.4
priced 40 ms at ~140 MW, and 400 MW at 40 ms matched 260 MW at 20 ms — or **accept a UFLS stage-1
event as a designed outcome**, which the model already measures as survivable 81/81 and which C3
measured as self-terminating. **This is the cheaper answer and it deserves to be evaluated on its
merits rather than treated as a failure**: one hall of UFLS against ~140 MW of grid-forming inverter is
not obviously the wrong trade, and at 0.5 C that inverter is ~280 MWh of cells (C3's own figure).

**Neither branch can be closed until the 25–55 ms segment of the cliff is measured** (§7.2). At
present the project knows what happens at 20 ms and at 40 ms and has to guess about 28 ms, which is
exactly where the best breaker lands.

---

## 9 · Protection coordination — three interactions, one of them serious

**1 · A 20 ms shed does not race the UFLS relays, it races the voltage ring — and it loses.**
The project's relay scan requires *continuous dwell ≥ 100 ms below pickup*, so a shed at 20 ms
completes long before any UFLS stage can assert. That part is clean. **But C2.3 measured that the
voltage dip is the machine trip, not the shed, and that it is a damped ring with the
undershoot at t + 20 ms and the overshoot at t + 53 ms** (`sourced`, C2.3). **A 20 ms shed therefore
lands exactly on the voltage undershoot.** F2-a measured V min **0.7266 pu** at full campus load in the
A0 anchor. Opening a hall feeder at the instant bus voltage is at its minimum superimposes the shed's
own transient on the ring's trough, and **Track A's open item — UV trip versus ITIC ride-through — is
evaluated at exactly that instant.** A 12 ms solid-state shed is *better* on this axis than a 20 ms
one, because it lands on the rising part of the undershoot rather than its floor. **This is the
strongest new argument for the fast mechanism and it is a protection argument, not a frequency one.**

**2 · Over-shedding is the real misoperation risk, and it has a measured ceiling.** If the transfer
trip sheds its blocks and UFLS stage 1 is left armed on the remaining halls, a residual dip picks up
stage 1 and sheds a further 25 MW that is no longer needed. F2-a measured over-frequency peaks to
**60.4318 Hz** in S2 against PRC-024's **60.6 Hz / 180 s** boundary — **168 mHz of headroom** — and
UFLS blocks latch, so restoration is operator-paced. **Mitigation:** the transfer trip should **arm or
block UFLS stage 1 for a defined window** after it operates. That is a scheme requirement C2.1-b does
not currently contain, and it is the item most likely to cause a real misoperation.

**3 · A transfer trip is non-selective by construction.** It acts on a signal, not a measurement, so
nothing can block it if the reactor trip contact asserts spuriously — and a spurious assertion sheds
the whole shed schedule. The standard answer, a two-out-of-two or two-out-of-three input arrangement,
**adds one relay processing interval (2.08 ms) plus one input-conditioning delay**, which a solid-state
mechanism can absorb inside its ~8 ms of margin and a breaker mechanism cannot. **Security costs
milliseconds, and only the fast mechanism has milliseconds to spend.** `assumed`: the security scheme
is a Track A protection-scope item and is not designed here.

---

## 10 · What remains unsourced

1. **NVIDIA hardware power brake latency — the single highest-value gap.** NVML documents *"External
   Power Brake Assertion ... (e.g. by the system power supply)"* and *"Fast Trigger protection"* as
   distinct hardware mechanisms. **No latency is published for either.** Google's analogous CPU
   actuators are 100 µs (RAPL, DVFS), which suggests the pin is fast, but the only published *path* to
   it is Microsoft's out-of-band figure of **5 s**. If the pin can be asserted in ~1 ms from a hall-level
   contact, mechanism 2 becomes viable for a *partial* shed and this note's verdict on it changes.
   **This is a question to put to NVIDIA directly, and a good one to ask in an interview.**
2. **No current 34.5 kV solid-state switch datasheet.** The MV installations are cited from
   [EPRI 1020086](https://restservice.epri.com/publicdownload/000000000001020086/0/Product) and a trade
   article whose 38 kV example (Silicon Power, PECO) is from an **older product generation**. The
   physics and the ratings are sound; **current commercial availability, lead time and price at
   34.5 kV / 418 A are unsourced**, and that is the procurement risk in C2.1-b(i). Vendor RFI required.
3. **Interruption, not transfer.** Every solid-state figure found is a *transfer* time. The ≤8.33 ms
   current-zero bound for an *open* is `derived` from device physics, not quoted from a datasheet for a
   solid-state **load-break** product. A vendor should confirm it.
4. **38 kV class rated interrupting time.** Confirmed 3-cycle/50 ms and 5-cycle/83 ms as classes, and
   3 cycles at 15 and 27 kV specifically; the **38 kV-specific C37.06 row was not obtained** (the
   VacClad-W 38 kV design guide returned 403). Treated conservatively — the note quotes the *faster*
   3-cycle numbers throughout, which favours the breaker and still fails.
5. **GPU capping latency on Blackwell.** Every measured figure is V100 (GridPilot) or A100 (Microsoft).
   **No GB200/GB300 power-cap response measurement is published.** GB300's power-smoothing controller
   makes it likely that Blackwell behaves *differently*, probably slower as seen upstream (§5.4).
6. **The 33 ms rack buffer is derived from one number.** 65 J/GPU × 72 GPUs assumes the published
   figure is the whole shelf storage per GPU and that it is fully available. Worth confirming against
   an NVIDIA power-shelf specification.
7. **Weakest source in this note**, stated plainly: [IEEE Spectrum's AI UPS
   piece](https://spectrum.ieee.org/data-center-power-fluctuation) (§6.2) is trade press with no
   quantified response time, and [ETAP's 25 ms claim](https://etap.com/solutions/load-shedding-system)
   (§4.5) is vendor marketing from a single case study with no stated test method. **Neither carries any
   verdict in this note.** The verdicts rest on ABB, Siemens, Eaton, SEL, EPRI, NVIDIA's own NVML
   documentation, and four peer-reviewed or hyperscaler-published papers.
8. **Nothing here is priced.** The comparison that decides C2.1-b(i) versus C2.1-b(ii) is *cost of 8
   MV static switches (or 96 LV ones) plus a transfer trip scheme* against *~140 MW of additional
   grid-forming inverter, ~280 MWh of cells at 0.5 C*. That is Track D's, and it is the natural next
   sub-step.

---

## 11 · Handover

**To Track C:** C2.1-b needs the split in §8.3 and the UFLS-blocking requirement in §9.2. The four-to-
five-run latency sweep at 25/30/35/45/55 ms in §7.2 is the prerequisite for closing either branch.

**To Track A protection scope:** the UV-trip-versus-ITIC open item now has a specific coincidence to
evaluate — the shed lands on the voltage undershoot at t + 20 ms, V min 0.7266 pu (§9.1) — and a
non-selective transfer trip needs a security scheme (§9.3).

**To C3:** the reference rack carries **~33 ms of distributed stored energy** (65 J/GPU × 72, §5.4)
that nothing in the model currently credits.

**To Track D:** the trade in §10.8, and the observation that a solid-state shed mechanism is a far
smaller capital item than the inverter it substitutes for.

**To the model, for later and not now:** `_shed_deficit_mw` applies an instantaneous step to zero.
That is a faithful representation of a **breaker or switch** shed and **not** of a capping shed, which
is proportional, floored at 20–30 % depth and buffered by ~33 ms of shelf capacitance. If capping is
ever modelled as a shed mechanism, it needs a different shed shape, not just a different latency.

## 12 · Sources

Manufacturer and standards: [Siemens TechTopics No. 6, interrupting time](https://manuals.npeinc.com/pdf/Adobe%20E-Manuals/AC%20Stuff%20from%20Voyten/Tech%20Topics/interrupting%20time.pdf) ·
[ABB/IPS ADVAC technical guide](https://docs.ips.us/docs/W1003355.pdf) ·
[Eaton VCPW-ND MV vacuum breakers](https://buy.wesco.com/static/catalog/products/images/PDF/1A33585G02.pdf) ·
[IEEE Region 5 Houston, MV switchgear](https://r5.ieee.org/houston/wp-content/uploads/sites/32/2016/01/7-MV-Switchgear-Mar-24-25.pdf) ·
[SEL-451 data sheet](https://selinc.com/api/download/7413/) ·
[SEL integrated power management and load shedding](https://selinc.com/api/download/135487/) ·
[ABB, GOOSE utilisation in protection](https://library.e.abb.com/public/dc853877595c4086ae649ca29924c0ec/Paper_GOOSE%20Utilisation%20in%20Protection.pdf) ·
[EPRI 1020086, solid-state transfer switch update](https://restservice.epri.com/publicdownload/000000000001020086/0/Product) ·
[Electric Energy, MV sub-cycle static transfer switches](https://electricenergyonline.com/energy/magazine/26/article/considerations-involving-the-application-of-medium-voltage-subcycle-static-transfer-switches.htm) ·
[LayerZero static transfer switch](https://www.layerzero.com/service-and-support/faqs/what-is-a-static-transfer-switch/) ·
[NVIDIA NVML clocks event reasons](https://docs.nvidia.com/deploy/nvml-api/group__nvmlClocksEventReasons.html) ·
[NVIDIA, GB300 NVL72 power features](https://developer.nvidia.com/blog/how-new-gb300-nvl72-features-provide-steady-power-for-ai/) ·
[ETAP intelligent load shedding](https://etap.com/solutions/load-shedding-system) (vendor marketing).

Peer-reviewed and hyperscaler-published: [GridPilot, Constantinescu & Atienza, EPFL](https://arxiv.org/html/2605.26384) ·
[Google, Thunderbolt, OSDI'20](https://www.usenix.org/system/files/osdi20-li_shaohong.pdf) ·
[Microsoft, LLM power management, ASPLOS'24](https://www.microsoft.com/en-us/research/wp-content/uploads/2024/03/GPU_Power_ASPLOS_24.pdf) ·
[Microsoft, speed and stability in power capping, IGCC 2012](https://www.microsoft.com/en-us/research/wp-content/uploads/2012/06/IGCC2012.pdf) ·
[Li & Li, AI load dynamics, U. Alberta](https://arxiv.org/html/2502.01647v2) ·
[Williams et al., Emerald AI with EPRI and National Grid](https://arxiv.org/html/2606.25098v1) ·
[NCSU FREEDM, ultrafast mechanical switches](https://www.freedm.ncsu.edu/wp-content/uploads/2017/11/Active-Damping-of-Ultrafast-Mechanical-Switches.pdf) ·
[IEEE Spectrum, AI UPS](https://spectrum.ieee.org/data-center-power-fluctuation) (trade press).

Project records cited, unchanged: C2.1, C2.3, C2.4, C3.0, C3 relay checkpoint, F2-a, A1.2, A2.1, A2.2,
and `andes_v13.py` commentary on the shed/UFLS substitution.

**No model file was modified, no run record was read for state, no script was executed, and the
in-progress 648-run sweep was not disturbed.**
