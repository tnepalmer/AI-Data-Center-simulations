# C2.4: The Sweep and the Retained-Load Boundary — Track C's Deliverable

**Track C · 2026-09-12 · 56 runs, all at the corrected solver step · closes C2.2 · answers Q11 · revises C3.0-a**

> **UNITS, before anything else. Every MW in this document is the GRID-FORMING INVERTER — the slow BESS's
> power-conversion rating. No reactor rating is involved, and none has moved.** Three different quantities in
> this project sit near 250–300 MW and they must not be confused:
>
> | Quantity | Value | Where it comes from |
> |---|---:|---|
> | NuScale VOYGR 4×77 / GE Vernova BWRX-300 / TerraPower Natrium v6 | 308 / 300 / 345 MWe | **Published reactor ratings — fixed inputs, never design variables.** In S7 the BWRX-300's turbine trips with the reactor, so it contributes **0 MWe and −7 MW of house load** |
> | Campus load, `LOAD_S7` | 249.97 MW | **Derived by Track A** from 1,408 racks (A1.2). This is the "250 MW" in the project title |
> | **Grid-forming inverter — what this document sizes** | **212–300 MW** | **Derived here**, from the campus transfer ÷ the 1.2 pu inverter overload. The slow BESS is **150 MW** today |
>
> **A reactor rating cannot enter this calculation**: the former is not sized against the machine, it is sized
> against *the load the machine stopped serving*. In S7 the reactor is gone — that is the entire scenario. The
> numbers land near each other only because a 300 MW-class reactor was chosen to serve a 250 MW campus.
>
> **And it is a power requirement, not an energy one.** C3.0 measured the whole transient at **0.507 MWh**, so
> a 300 MW inverter on the catalogue fleets (468–749 MWh) is roughly **0.6C** — ordinary grid-battery duty.
> **Track D prices power conversion and controls here, not cells.**

---

C2 has owed one thing since C2.1: **a boundary a reviewer can act on.** Everything before this measured
corners. This is the surface — former rating × shed latency × position, then the retained-load boundary in
hall steps — and it is the first Track C sweep run at a solver step that is actually applied (C2.3).

> **The two failure modes are not two halves of one curve. The current verdict is a hard threshold at
> 212 MW, set by the network and independent of everything else. The frequency verdict is set almost
> entirely by shed latency, and it falls off a cliff between 20 and 40 ms. And the trade between them is
> priceable: 20 ms of shed latency is worth about 140 MW of grid-forming inverter.**

---

## 1 · A prediction made before the runs, and confirmed

C2.3 left three peak-output figures on the table: 150 / 250 / 350 MW formers reached **253.84 / 253.85 /
253.89 MW**. A 2.3× rating range and a **0.05 MW spread**. That is not a coincidence — it says the peak
transfer is set by the **network**, not by the former. If true, the current verdict is not a curve at all:

```
minimum rating = 253.9 MW / 1.20 pu = 211.6 MW
```

200 and 212 MW were put into the grid specifically to break this.

| Rating | Peak output | Peak transfer | Verdict on current |
|---:|---:|---:|---|
| 150 MW | 1.6923 pu | 253.84 MW | fails |
| 200 MW | **1.2690 pu** | 253.80 MW | **fails — 1.27 > 1.20** |
| **212 MW** | **1.1972 pu** | 253.81 MW | **holds — 1.197 < 1.20** |
| 225 MW | 1.1281 pu | 253.82 MW | holds |
| 250 MW | 1.0154 pu | 253.85 MW | holds |
| 350 MW | 0.7254 pu | 253.90 MW | holds |

**Across all 54 completed runs — 7 ratings, 6 latencies, 5 positions, 6 retained loads — peak transfer spans
253.80 to 253.91 MW.** The prediction called the crossing to inside the 12 MW test spacing.

**Why this matters more than the number:** a threshold is a specification, a curve is a study. *"The
grid-forming fleet must be rated at least 212 MW"* is a line an equipment vendor can quote against. It also
means **oversizing the former buys nothing on the current axis** — every MW above 212 is bought for the
frequency axis or for margin, and should be justified there.

## 2 · The latency cliff — and why 40 ms is not a design point

250 MW former, 0 MW retained, shed latency swept:

| Shed lands at | Nadir | Margin to pickup | Own ripple |
|---:|---:|---:|---:|
| **20 ms** | 59.6487 | **+349 mHz** | 0.014 |
| 40 ms | 59.3105 | **+10.5 mHz** | 0.021 |
| 60 ms | 58.9759 | −324 mHz | 0.013 |
| 80 ms | 58.7174 | −583 mHz | 0.016 |
| 100 ms | 58.5035 | −797 mHz | 0.019 |
| 200 ms | 58.1020 | −1198 mHz | 0.017 |

**The boundary is between 20 and 40 ms, and 40 ms clears by 10.5 mHz against a ±10.4 mHz ripple.** It is
*on the line*, not above it. The honest requirement is **≤ 20 ms**, and 40 ms must not be designed to.

Note the 100 ms row: **58.5035 Hz is UFLS stage 2's pickup.** A shed that arrives in 100 ms does not merely
fail to prevent stage 1 — it arrives as stage 2 fires. That is the quantitative form of C2.1-b's argument
that a frequency relay cannot do this job: by the time it has measured the consequence, the consequence has
happened twice.

## 3 · The retained-load boundary — the deliverable

250 MW and 350 MW formers, 20 ms shed, retained GPU load stepped in **halls** (24.99 MW, A1.2) plus Track A's
**58.7 MW emergency-checkpoint floor**:

| Retained | | 250 MW former | | 350 MW former | |
|---:|---|---:|---|---:|---|
| 0 MW | 0 halls | 59.6487 (+349) | held | 59.6463 (+346) | held |
| 24.99 MW | 1 hall | 59.5510 (+251) | held | 59.6056 (+306) | held |
| 49.98 MW | 2 halls | 59.3571 (**+57**) | **held** | 59.5332 (+233) | held |
| 58.70 MW | checkpoint | 59.2869 (**−13**) | **on the line** | 59.4838 (+184) | held |
| 74.97 MW | 3 halls | 59.1556 (−144) | fails | 59.3894 (**+89**) | **held** |
| 99.96 MW | 4 halls | 58.9534 (−347) | fails | 59.2441 (−56) | fails |

> **A 250 MW former holds 2 halls (49.98 MW). A 350 MW former holds 3 halls (74.97 MW).**

> **Audit 14 Oct 2026, two corrections.**
> 1. This line used to read "2 halls (57 MW) … 3 halls (90 MW)". **57 and 90 are the mHz margins in the table above, not megawatts.** The figures travelled into `trackd_model.LADDER` and the D3 cost table and are corrected there too.
> 2. **Every retained value in this table is an IT-basis figure** (hall blocks and the A1.5 checkpoint are MW at the PDU) but was subtracted from the 211.4 MW **AC** GPU bus. On one basis the retained load is ÷ 0.945. Re-run on the corrected basis (`Track C/c2_4_hall_basis.json`, `Track G/g2_ladder.json`):
>
> | Retained (IT → AC) | 250 MW former | 275 MW | 300 MW | 350 MW former |
> |---|---|---|---|---|
> | 2 halls, 49.98 → 52.89 MW | **+33.7 mHz, held** (was +57) | | | |
> | checkpoint, 58.7 → 62.1 MW | **−40.7 mHz, fails** (was −13, on the line) | **+24.9 ± 23.0, held** (was +50) | +79.3 (was +102) | |
> | 3 halls, 74.97 → 79.33 MW | | | | **+64.1 mHz, held** (was +89) |
>
> The boundary findings stand (250 holds 2 halls, 350 holds 3, 275 is the smallest rating that holds the checkpoint), **but 275 MW now clears its ripple band by 1.9 mHz.**
>
> **Superseded 15 Oct 2026 by decision A1.9** (`Track A/A1_9_gpu_tier_rack_basis.md`): the GPU bus is the 199.9 MW rack count with `RECTIFIER_EFF` 1.0, so the IT and bus figures were on one basis after all and the ÷ 0.945 above is withdrawn. On the A1.9 basis (237.29 MW island, 58.7 MW checkpoint): **250 MW uncallable, +1.8 ± 24.8; 275 MW passes, +58.0 ± 22.0; 300 MW +108.5.** Correction 1 (57 / 90 are mHz) stands.

The curve is monotonic and its slope is worth carrying: after the first hall, each additional hall costs
**~200 mHz** on the 250 MW former and **~145 mHz** on the 350 MW one. **Margin is bought in halls, and a
hall is expensive.**

## 4 · C3.0-a revised — "~350 MW" was a bracketing value, not a requirement

C3.0 tested 250 MW (fails) and 350 MW (holds) at the checkpoint floor and reported that *"~350 MW holds it
with margin"*. That was true and it was misleading: nothing between the two had been run. Filling it in:

| Former at the 58.7 MW checkpoint | Nadir | Margin | Own ripple (±) | Callable? |
|---:|---:|---:|---:|---|
| 250 MW | 59.2869 | −13.1 mHz | ±25.1 | **no — inside the ripple** |
| 260 MW | 59.3136 | +13.6 mHz | ±23.9 | **no — inside the ripple** |
| **275 MW** | 59.3500 | **+50.0 mHz** | ±22.3 | **yes** |
| **300 MW** | 59.4023 | **+102.3 mHz** | ±19.9 | yes, comfortably |
| 325 MW | 59.4463 | +146.3 mHz | ±22.0 | yes |
| 350 MW | 59.4838 | +183.8 mHz | ±19.6 | yes |

**The crossing is near 255 MW, not 350.** Three consequences, and the middle one is the uncomfortable part:

1. **C3.0-a option (1) is much cheaper than C3.0 priced it** — the checkpoint needs roughly **+50 MW** over
   C2.1-a's 250, not +100.
2. **The 250 MW failure is not callable.** At −13.1 mHz against a ±25.1 mHz ripple, *"the 250 MW former
   fails the checkpoint"* is **not a measurement this model supports**. What it supports is *"at 250 MW the
   checkpoint sits on the UFLS pickup line."* C3.0 said exactly this in words and then leaned on the number
   anyway; the sweep makes the restraint mandatory. **The same applies to 260 MW in the other direction.**
3. **So the design point is set by margin policy, not by the crossing.** At ≥ 2× the measured ripple,
   **275 MW** is the minimum defensible rating and **300 MW** is the first one that is comfortable.

**C3.0-a option (3) — the staged shed — is refuted.** C3.0 proposed dropping to 58.7 MW at 20 ms and to zero
after the checkpoint, as the cheap alternative to a bigger former. That *is* the `D_250_r59` case, and it is
the one that sits on the pickup line. **Staging cannot help, because the binding moment is the first second
with 58.7 MW retained, not the later transition.** One branch of C3.0-a closes with no further work.

## 5 · The trade that Track D can price

The two axes are separable at 0 MW retained. **They stop being separable at the checkpoint floor**, which is
the only operating point that matters:

| | 20 ms shed | 40 ms shed |
|---|---|---|
| 300 MW | **+102 mHz** | −59 mHz |
| 350 MW | **+184 mHz** | −32 mHz |
| 400 MW | — | +13 mHz (inside the ripple) |
| 260 MW | +14 mHz (inside the ripple) | — |

> **Matching a 260 MW former at 20 ms takes a 400 MW former at 40 ms. Twenty milliseconds of shed latency
> is worth roughly 140 MW of grid-forming inverter.**

That is the strongest possible support for **C2.1-b**, and it converts a protection argument into a capital
one: the direct transfer trip is not a refinement, it is **the cheapest 140 MW in the design**. At any
plausible $/kW for grid-forming storage this dwarfs the cost of the trip scheme — which is what makes Q9
(*can hall breakers or rack power capping act in 20 ms?*) the highest-value open question in the project.

## 6 · Position — parallel formers must be sized to their positional share

250 MW and 350 MW total, 20 ms shed, distributed between the ESS bus (5) and the GPU bus (8):

| Configuration | Peaks, per unit | Verdict |
|---|---|---|
| All at ESS bus | 1.0154 pu | held |
| All at GPU bus | 1.0032 pu | held — and peak transfer falls to 250.8 MW |
| 50 / 50 split (125 + 125) | 1.1225 / 0.9611 pu | held |
| **80 / 20 (200 ESS + 50 GPU)** | 0.9855 / **2.6165 pu** | **fails — the small unit** |
| **20 / 80 (50 ESS + 200 GPU)** | **3.1568** / 0.9528 pu | **fails — the small unit** |

**Every unequal split fails, and it is always the smaller unit that saturates — whichever bus it is on.**
Converting to MW says why: the transfer divides roughly **140 MW / 120 MW** between the two buses almost
independently of the ratings. A unit placed at a bus is handed that bus's share whether it is rated for it
or not.

> **Design rule: parallel grid-forming units must each be rated for their POSITIONAL share of the transfer,
> not for a fraction of the total.** Two equal formers work because the positional split happens to be near
> 50/50 here. There is no such thing as a "small helper former" at a major bus.

This is the answer to Q4's successor, and it is the opposite of the hopeful reading of C2.2-d: position does
allocate the transfer, and that is exactly why an unequal split cannot be made to work by choosing positions
well. **It also removes a cheap-looking option from the design space**, which is worth more than it sounds.

## 7 · Q11 answered, and it inverts

C2.2-c left the `Tr` + `rf` divergence "avoided rather than understood". Re-run at the corrected step, the
150 MW / 60 ms case collapses at **every** value of `rf`, and **less `rf` is worse**:

| `rf` (device base) | Outcome |
|---:|---|
| 0.00 | collapses at t = 0.72 s — **before the island forms at t = 5 s** |
| 0.01 | collapses at t = 1.10 s |
| 0.03 | survives to t = 10.03 s (the shed) |
| 0.06 | survives to t = 10.02 s (the shed) |

**`rf` was never the cause — it was what was holding the case together.** The 150 MW former cannot hold this
network at a resolved step, event or no event; virtual resistance only postpones the failure to the
disturbance. C2.2-c's reading was an artefact of the 33.3 ms step (C2.3).

**And it is harmless**, which is the part that matters: **both non-completing runs in the whole 56-run sweep
are at 150 MW**, which is below the 212 MW current threshold and therefore already excluded. **No
configuration that passes the current verdict diverges.** Q11 closes as a property of ruled-out designs.

## 8 · Two standing results confirmed at scale

* **Q5 (C2.3) holds across the sweep, not just four corners.** Over all 54 completed runs the worst bus
  voltage is **0.7257 pu** and the highest is **1.0971 pu** — **never below 0.70, never above 1.10.** The
  undervoltage element does not pick up anywhere in the design space.
* **Ripple stays in the band C2.2-c established** — 0.0105 to 0.0704 Hz — so the margin discipline is
  workable: **every row is quoted against its own ripple**, and four of the 56 are explicitly marked
  uncallable rather than rounded into a verdict.

## 9 · The requirement, as a ladder

**All figures are grid-forming inverter rating (see the units note above).**

| Inverter rating | What it buys, and what it does not |
|---:|---|
| **150 MW** — today's slow BESS | **Does not survive the transfer** — driven to 1.69 pu whatever the retained load |
| **212 MW** — the hard floor | **Derived, not chosen:** 253.9 MW transfer ÷ 1.2 pu. Survives the transfer, holds **0 retained GPU load** at +350 mHz. **Below this nothing works; above it, current never binds again** |
| **250 MW** | Holds **2 halls (49.98 MW IT)**. Track A's checkpoint floor **fails** here: −40.7 mHz against ±26.0 on the corrected AC basis (−13, "on the line", before the 14 Oct audit) |
| **275 MW** | **+24.9 mHz against ±23.0** on the corrected AC basis (+50 before the 14 Oct audit). Still the smallest rating at which "the checkpoint holds" is a measurement rather than noise — **by 1.9 mHz** |
| **300 MW** | +79.3 mHz (+102 before the audit). **This last step is a MARGIN POLICY — the only chosen number in the set, and Nathan's to set, not the model's** |
| **Shed ≤ 20 ms** — independent of all the above | 40 ms clears by 10.5 mHz against a ±10.4 mHz ripple, i.e. on the line. Worth **~140 MW of inverter** |
| **Single unit, or equal parallel units** | positional-share rule — unequal splits saturate the smaller unit |

**The alternative to buying the last 25–50 MW is accepting one UFLS stage during the checkpoint — and that
is dearer than C3.0 said.** `UFLS_S1` sheds `0.10 × total_load_mw` on the **pre-event** facility total, i.e.
**25 MW**, while only **58.7 MW** of GPU is still running. **That is about 43 % of the work in flight, not
"one hall that was shutting down anyway"** — C3.0's framing of this option was wrong and is withdrawn.

**It is also untested.** The C2.4 harness does not run the UFLS relay loop: a "fails" row means *the nadir
crosses 59.3 and stage 1 would pick up*, **not** a simulated shed-and-recover. **Run that case through
`run_with_relays` before choosing this branch.**

*Assumptions and limits, stated:* BWRX-300 × S7 only; as-built plant gains, not A4.5's retune; C2-a Rev B
(`rf = 0.06`, ±3 Hz limiter, 2 % device-base droop); the 1.2 pu current limit is enforced as a **verdict**,
because no ANDES REGF model bounds Id/Iq (C2.1) — a real unit would current-limit and stop behaving as a
voltage source, so these are **optimistic where they fail and unaffected where they hold**; `Qdrp` is still an
ANDES default on the wrong per-unit base (C2.3). Nadirs are converged to <1 mHz on solver step and quoted
against each row's own ripple.

**Portfolio deliverable.** Sections 1–5 are an engineering trade study in the form employers actually ask
for: a falsifiable prediction stated before the data, a threshold separated from a curve, four results
refused as uncallable, a trade converted into a number another discipline can price — and a design point left
**explicitly as a margin policy for the responsible engineer to set**, rather than smuggled in as a model
output. The boundary chart is the artifact to put in front of a reviewer.

## 10 · What is left in C2, and what this hands on

* **To Nathan:** C2.1-a can be ratified at **275 MW** (the checkpoint becomes a measurement) or **300 MW**
  (conventional margin) — or left at **250 MW plus a deliberately accepted UFLS stage**, which is the cheapest
  branch and the one that still needs a relay-loop run. **All three are inverter ratings.**
  C3.0-a's option (3) is closed; options (1) and (2) remain, and (1) is cheaper than C3.0 said.
* **To Track A:** Q9 — 20 ms shed feasibility — is now worth ~140 MW of inverter. Q13 — does anything in
  Track A move at a real solver step — is unchanged and still one S7 run.
* **To Track D:** the boundary curve, the 140 MW-per-20 ms trade, and the hall-step slope (~200 mHz/hall at
  250 MW, ~145 at 350).
* **Still open in C2:** `Qdrp` on the correct base (C2-a Rev C), and the current limit as a *control* rather
  than a verdict — which needs a model ANDES does not ship.

## Files

`c2_4_sweep.py` (blocks A–F, resumable, checkpoints every case) · `mkboundary.py` (the chart) ·
`c2_4_sweep.json`, `c2_4_q11.json`, `boundary_snippet.svg`
