# A4.5 — Bandwidth vs MW: Why Storage Sizing Doesn't Move the Score

**Track A · A4.4 follow-up — gates C2** · **Date:** 2026-09-08 · **Status:** complete
**Script:** `Track A/bandwidth_vs_mw.py` · **Raw:** `A4_5_output.txt`

---

## Objective

A4.4's clean 567-run sweep found the slow-ESS design axis had a mean-score
spread of **0.33 points**, down from 2.80 before the scenarios became dynamic.
Nine ESS options spanning 112 → 200 MW and 196 → 749 MWh — 2× in power, 4× in
energy — land inside a 0.3-point band, against 10.79 for reactor selection.

Two explanations, pointing at completely different C2 programmes:

- **(a) Physics.** The events are fast relative to the storage *plant*
  controller; if the plant cannot respond inside the event, rating is
  irrelevant and only bandwidth matters.
- **(b) The score.** The scoring function cannot see the difference — the
  `fs_over` defect precedent.

The sweep already established that the **score** is flat in rating. So the only
thing left to measure was whether the **physics** is flat too.

---

## Method

S1's A4.2 events (+75 MW job launch over 2 s, then 0.2 Hz oscillation of
±22.5 MW × 8 cycles), islanded, natrium, **relays off** so load shedding cannot
confound the storage response. Only the **slow BESS** plant controller is
retuned — there are three REPCA1 plants (BESS_S, BESS_F, TES) and moving all
three would have made the sweep say nothing about any of them.

Measured per case: peak frequency deviation, nadir, **and the BESS's own output
trace** via `device_outputs_mw`. That last one is the decisive measurement — if
the device delivers the same MW regardless of rating, rating cannot matter and
no amount of scoring work will make it matter.

---

## Result 1 — rating barely moves the physics, and the device is 77 % idle

| Slow BESS rating | Peak dev | Nadir | BESS peak | Utilisation |
|---|---:|---:|---:|---:|
| 112 MW | 539.1 mHz | 59.4609 | 29.13 MW | **26.0 %** |
| 150 MW | 517.9 mHz | 59.4821 | 34.94 MW | **23.3 %** |
| 200 MW | 505.0 mHz | 59.4950 | 40.44 MW | **20.2 %** |
| | **spread 34.1 mHz** | | +39 % for +79 % rating | |

**The controller never asks for more than a quarter of the nameplate.** A 79 %
increase in rating buys 34 mHz. That is why the sizing axis is flat: not because
the score is blind, but because **the battery is not the constraint.**

## Result 2 — bandwidth moves it 4.6× more, on the same delivered power

| Plant P-gain | Peak dev | Nadir | BESS peak |
|---|---:|---:|---:|
| Kpg 0.02 | 546.7 mHz | 59.4533 | 35.10 MW |
| **Kpg 0.1 — as built** | **517.9 mHz** | **59.4821** | **34.94 MW** |
| Kpg 0.5 | 447.8 mHz | 59.5522 | 34.45 MW |
| Kpg 2.0 | 390.1 mHz | 59.6099 | 36.75 MW |
| | **spread 156.6 mHz** | | spread 2.30 MW |

156.6 mHz against 34.1 mHz — **4.6× the effect — while the peak power delivered
barely changes.** The device isn't delivering *more*; it is delivering *sooner*.
That is the signature of a bandwidth-limited loop, not a capacity-limited one.

Sweep C (lead-lag `Tft`/`Tfv`, 1.0 → 0.2 s) produced **bit-identical** results —
those constants serve the reactive path, which is inactive here (`RefFlag=0`,
`VCFlag=0`). Recorded so nobody spends time on them.

## Result 3 — the ranked levers, and the battery comes last

| Change | Peak dev | vs as-built | BESS peak |
|---|---:|---:|---:|
| **as built** — Kpg 0.1, Kig 0.5, 150 MW | 517.9 | — | 34.94 MW |
| **bigger battery** — 200 MW, same gains | 505.0 | **−12.9** | 40.44 MW |
| ANDES defaults — Kpg 1.0, Kig 0.1 | 439.6 | −78.3 | 33.59 MW |
| proportional — Kpg 2.0 | 390.1 | −127.8 | 36.75 MW |
| **integral ×10 — Kig 5.0** | 346.2 | **−171.7** | 38.77 MW |
| **retuned — Kpg 2.0, 2× droop** | 280.8 | **−237.1** | **53.05 MW** |

**+33 % more battery buys 12.9 mHz. A controller constant buys 171.7 mHz —
thirteen times more, for free.** And the retuned case is the only one that
actually *uses* the battery already installed: delivered power rises 34.9 →
53.1 MW, utilisation 23 % → 35 %.

The frequency deadband is ±0.0006 pu = **±36 mHz** — not binding against
500 mHz excursions, but worth knowing.

---

## ⚠ Result 4 — the retune flips the project's headline finding

The obvious objection to any retune is that the as-built gains were presumably
chosen to make S7 and S2 work. **Tested, and the opposite is true.**

**S7 SCRAM, full 250 MW campus island, UFLS S1 pickup 59.30 Hz:**

| SMR | Tuning | Nadir | Margin | UFLS S1 | Peak dev |
|---|---|---:|---:|---|---:|
| Natrium | as built | 59.1879 | −0.112 | **TRIP** | 812.1 mHz |
| Natrium | retuned | 59.6026 | **+0.303** | **clear** | 397.4 mHz |
| NuScale | as built | 59.2311 | −0.069 | **TRIP** | 768.9 mHz |
| NuScale | retuned | 59.5866 | **+0.287** | **clear** | 413.4 mHz |
| BWRX-300 | as built | 59.2526 | −0.047 | **TRIP** | 747.4 mHz |
| BWRX-300 | retuned | 59.5918 | **+0.292** | **clear** | 408.2 mHz |

S2 islanding also improves: 301.5 → 258.3 mHz, nadir 59.7292 → 59.8342.

**"All S7 runs trip UFLS stage 1" — the project's most-cited finding — is a
property of the storage plant controller tuning, not of the reactors and not of
the storage sizing.** One gain change clears it for all three reactors by
roughly 290–300 mHz.

### And those gains were never justified

`Kpg=0.1, Kig=0.5` appears **exactly once** in the codebase, at
`andes_v12.py:185`, with **no comment**. ANDES defaults are `Kpg=1.0, Kig=0.1` —
so the proportional path was set **ten times lower** than default and the
integral **five times higher**. Every other non-default parameter in that same
function carries a justification; the `ddn_sys` scaling immediately above it has
a five-line explanation. These two have none.

That does not make them wrong. It makes them **undocumented, and the single
largest lever in the model.**

---

## ⚠ What this is NOT

**This is not yet a recommendation to retune.** Three reasons, and the first is
serious:

1. **Stability is not verified.** `Kpg=2.0` with doubled droop is an aggressive
   plant tuning, and this is exactly the change that produces a marginally
   stable controller which converges in one simulation and oscillates in
   another. Every run here converged over 60–100 s — **that is not a
   small-signal stability proof.** A retune needs eigenvalue and damping-ratio
   analysis before it goes anywhere near the report. **That is C1 work**
   (REGF1 prototype) and it should be done there.
2. **The retune point is crude.** Kpg 2.0 / 2× droop was picked off a
   four-point sweep, not optimised. The real answer is a tuning study.
3. **Narrow coverage.** One ESS and one fast-layer configuration per reactor,
   one scenario for the sweeps. The direction is consistent across three
   reactors and two scenarios, so it is unlikely to reverse — but the
   magnitudes will move.

---

## Answering the original question

**Primarily (a), physics — with a secondary (b).**

- **Physics dominates.** Rating moves frequency by 34 mHz across the whole ESS
  range while bandwidth moves it 157 mHz, and utilisation never exceeds 26 %.
  Storage rating is not the binding variable at these ratings.
- **But the score is also under-sensitive.** 34 mHz of real physics maps to
  0.33 score points. Whether that weighting is right is a separate question
  from this one, and it should be asked — but it is the smaller effect.

### What this means for C2

**C2 is a control-bandwidth problem, not an MW-sizing problem.** Hours spent
choosing between a 112 MW and a 200 MW battery are hours spent on the axis that
matters least. The productive work is:

1. A proper plant-controller **tuning study with stability analysis** — where
   the gains should sit, and what the damping margin is. Pairs naturally with
   C1's REGF1 prototype.
2. Then a sizing study **at the tuned operating point**, where the device is
   actually being asked for its rated power and MW might start to matter.

Doing (2) before (1) sizes a battery against a controller that will not use it.

### And it bears directly on the A4.0c requirement

A4.0c found the island has **no secondary frequency restoration** and parks
off-nominal after a load rejection. The plant controller's integral gain is
precisely the mechanism that would provide restoration — and it is currently set
to a value that makes the loop slow. **These are the same problem seen from two
directions, and they should be worked together, not as separate A2 items.**

---

## Next engineering step

1. **Do not change the gains yet.** Record the finding; leave the model as-is so
   the 567-run sweep stays internally consistent.
2. **C1 takes the tuning study**, with eigenvalue/damping analysis, and reports
   a defensible gain set with a stability margin.
3. **Re-run S7 at the tuned gains** once (1) has a defensible answer. If the
   UFLS result still clears, the report's headline needs rewriting — and the
   more interesting finding replaces it: *a correctly tuned plant controller
   removes the need for load shedding on a partial SCRAM.*
4. Fold the A4.0c secondary-restoration requirement into the same study.
