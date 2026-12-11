# A2.5 — Busway and Feeder Ampacity

**Track A · Phase 2 · 2026-09-09**

---

## Objective

Size every current-carrying element from the 34.5 kV unit-substation primary
down to the rack whip, on the plane A2.4-a settled: **480 VAC, 3000 kVA unit
substations, 96 campus-wide, 2 pods per transformer.**

The sizing itself is not the interesting part — it falls out of NEC once the
currents are known. A2.5 was worth doing because it puts three claims already in
the project's record under test:

1. Does the **2-pods-per-transformer** mapping A2.2 chose for its clean
   arithmetic actually produce *buildable* busway, or a 5000 A section nobody
   installs?
2. Is A2.2's **"the LV busway is 40 % of the loss"** still true?
3. Does A2.4's **"14 % less copper"** convert into smaller parts, or only into
   smaller amps?

All three moved.

---

## 1 · The current ladder

| Element | kW / kVA | A @ 480 V | A @ 415 V | × 1.25 | Section |
|---|---|---|---|---|---|
| Rack whip, nominal | 142 | 171 | 198 | 213 | — |
| Rack whip, peak | 155 | 186 | 216 | 233 | 250 kcmil Cu |
| Pod busway, nominal | 1,136 | 1,366 | 1,580 | 1,708 | 2000 A |
| Pod busway, peak | 1,240 | 1,491 | 1,725 | 1,864 | 2000 A |
| Transformer secondary — 2 pods, IT only | 2,272 | 2,733 | 3,161 | 3,416 | 4000 A |
| Transformer secondary — A2.2 block, all load | 2,735 | 3,290 | 3,806 | 4,113 | 5000 A |

Transformer FLA at 3000 kVA / 480 V = **3,608 A**; loading at the A2.2 block =
**91.2 %**, consistent with A2.2.

---

## 2 · Finding A2.5-1 — the architecture builds, but only if the secondary splits

| Configuration | Current | × 1.25 | Section | Fault-exposed block |
|---|---|---|---|---|
| One run off the secondary | 3,290 A | 4,113 A | **5000 A** | 16 racks, 2.27 MW |
| **Two runs, one per pod** | **1,491 A** | **1,864 A** | **2000 A** | **8 racks, 1.14 MW** |

A 5000 A busway is a special-order item, needs bolted joints on a maintenance
schedule, is awkward to route above a rack row, and puts two pods behind a single
protective device. **Two 2000 A runs are catalogue parts and halve the
fault-exposed block.**

> **A2.2's pod mapping produces the buildable answer — but only with the split.
> That is not implied by "one transformer per 2 pods," and it has to be stated
> explicitly or a detailed designer will land on the 5000 A run.**

---

## 3 · Finding A2.5-2 — voltage drop is not a constraint here

| r (µΩ/m) | Run | Current | V drop | % of 480 V | vs NEC 3 % |
|---|---|---|---|---|---|
| 6.0 | pod | 1,491 A | 0.620 V | 0.129 % | OK |
| 6.0 | 2-pod | 3,290 A | 1.368 V | 0.285 % | OK |
| **8.0** | **pod** | **1,491 A** | **0.827 V** | **0.172 %** | **OK** |
| 8.0 | 2-pod | 3,290 A | 1.824 V | 0.380 % | OK |
| 12.0 | pod | 1,491 A | 1.240 V | 0.258 % | OK |
| 12.0 | 2-pod | 3,290 A | 2.735 V | 0.570 % | OK |

Even at the top of the resistance band on the larger run, the drop is **a
fraction of one percent** against NEC's 3 % branch recommendation. The 40 m run
is short and the plane is 480 V.

**The binding constraints on this feeder are ampacity and fault withstand, not
regulation.** Worth recording because "voltage drop" is the reflex answer to a
busway sizing question, and here it is the wrong one.

---

## 4 · Finding A2.5-3 — the "40 % of the loss" claim does not survive

| r (µΩ/m) | Config | Runs | A/run | Loss/run | Campus | $/yr |
|---|---|---|---|---|---|---|
| 6.0 | 2 × pod | 176 | 1,491 | 1.602 kW | 0.282 MW | $0.15 M |
| 6.0 | 1 × 2-pod | 88 | 3,290 | 7.794 kW | 0.686 MW | $0.36 M |
| **8.0** | **2 × pod** | **176** | **1,491** | **2.136 kW** | **0.376 MW** | **$0.20 M** |
| 8.0 | 1 × 2-pod | 88 | 3,290 | 10.393 kW | 0.915 MW | $0.48 M |
| 12.0 | 2 × pod | 176 | 1,491 | 3.203 kW | 0.564 MW | $0.30 M |
| 12.0 | 1 × 2-pod | 88 | 3,290 | 15.589 kW | 1.372 MW | $0.72 M |

A2.2 reported **1.33 MW** of busway loss out of a 3.29 MW electrical total — 40 %
— computed at 3,805 A on one run per transformer at 415 V. On the A2.4-a plane
with two pod runs it is **0.376 MW, 28 % of A2.2's figure.**

**Reconciliation, so this reads as a plane change rather than a contradiction:**
reproducing A2.2's own case — one run per transformer at 415 V, 3,806 A — gives
**1.223 MW against their reported 1.33 MW, 92 % agreement.** *A2.2's arithmetic
was right.* What changed is the plane.

Why it moved:

- **Splitting one run into two halves the loss.** Each run carries half the
  current, so each dissipates a quarter, and two of them dissipate half. I²R is
  not linear in conductor count.
- **415 → 480 V cuts current 14 %, which is a further 25 % off the loss.**

Both effects are **free** — consequences of decisions already taken for other
reasons (A2.2's pod mapping, A2.4-a's voltage), not new spend. This is the
cleanest example in Phase 2 of second-order benefit falling out of a first-order
decision, and it belongs in the report as one.

---

## 5 · Finding A2.5-4 — "14 % less copper" is real, but partly quantised away

| Element | A @ 415 | Part | A @ 480 | Part | Saved |
|---|---|---|---|---|---|
| Rack whip (peak), **cable** | 270 | 300 kcmil | 233 | **250 kcmil** | 1 size |
| Pod busway (peak) | 2,156 | 2500 A | 1,864 | **2000 A** | 1 step |
| 2-pod secondary | 4,757 | 5000 A | 4,113 | 5000 A | same |

**Amps are continuous; sections are quantised.** The 14 % only converts into a
smaller part where it happens to cross a catalogue boundary — twice out of three.

It lands where it matters most, though: on the **rack whip, 1,408 of them
campus-wide**, one conductor size smaller. The honest way to claim the 480 V
benefit is as *headroom inside the same section* plus the I²R saving in §4 — not
as a smaller bill of materials.

> Method note: the first version of this calculation sized the rack whip against
> the **busway** catalogue and reported "same section." The whip is cable and
> belongs on NEC 310.16. Using the wrong catalogue *hid the one place 480 V
> genuinely buys a smaller part.*

---

## 6 · Finding A2.5-5 — the MV feeder is not ampacity-limited at all

| | |
|---|---|
| 2,735 kVA at 34.5 kV | **45.8 A** per unit substation |
| × 1.25 continuous | 57.2 A |
| 1/0 AWG 35 kV shielded in duct (NEC 310.60(C)(77)) | ~185 A → **31 % utilised** |
| A whole hall, 30.09 MVA at 34.5 kV | **504 A** |

The MV conductor will be chosen for **minimum bending radius, shield-grounding
practice and short-circuit withstand** against A2.3's duty — not for load
current.

This is the quantitative reason **A2.1's 34.5 kV decision makes MV distribution
trivial and pushes all the difficulty onto the LV plane**, which is exactly where
A2.2, A2.4 and A2.6 all ended up spending their effort. The three phases are
telling one consistent story.

---

## Design Decision Log

### A2.5-a · Busway configuration

| | |
|---|---|
| **Decision** | **Two 2000 A busway runs per unit substation, one per pod**, sized on the 155 kW rack peak. Rack whips 250 kcmil Cu. MV feeder 1/0 AWG 35 kV shielded, selected on withstand not ampacity. |
| **Alternatives** | One 5000 A run per transformer (rejected — special-order, awkward routing, doubles the fault-exposed block to 16 racks, and dissipates 2.4× the loss). Sizing on 142 kW nominal instead of 155 kW peak (rejected — the peak is a published rating, not a transient). |
| **Key assumptions** | Busway resistance 8 µΩ/m over 40 m (**A2.2 assumption, not manufacturer-sourced**; band 6–12 swept); NEC 1.25 continuous factor; 91.2 % transformer loading at the A2.2 block. |
| **Reason selected** | Catalogue parts, half the fault-exposed block, half the loss, and it preserves the pod mapping A2.2 selected on independent grounds. |
| **Risks** | (1) Busway resistance is unsourced and every loss figure scales linearly with it. (2) Fault withstand against A2.3's 58.7 kA LV duty is a **separate rating** from ampacity and is not checked here. (3) The secondary run between an outdoor unit substation (A2.2-b) and the conditioned hall is not ambient-derated. |
| **Revisit if** | Vendor busway resistance lands outside 6–12 µΩ/m; rack peak moves above 155 kW; the pod size changes from 8 racks. |

---

## Corrections owed to earlier phases

| Doc | Claim | Status |
|---|---|---|
| A2.2 | "LV busway is 40 % of the loss (1.33 MW)" | **Superseded** — 0.376 MW, ~11 % of the electrical total, on the A2.4-a plane with split runs. A2.2's arithmetic reproduces to 92 %; only the plane changed. |
| A2.4 | "14 % less busway and whip copper" | **Refined** — true in amps, converts to a smaller part in 2 of 3 elements. Claim it as headroom + I²R, not as bill of materials. |

---

## What A2.5 does not close

1. **Busway resistance is an assumption.** Every loss number scales linearly with
   it. Needs a manufacturer document before the final package.
2. **`L_ESS` (bus 4 → 5) is still a placeholder** at r = 0.001, x = 0.004 pu.
   A2.2 derived the four *load* feeders only; the ESS coupling run was never
   done. Surfaced by A2.6's new `feeder_sync` guard. **Owed to Track C.**
3. **Busway fault withstand** against A2.3's 58.7 kA worst-case LV duty — a
   separate rating from ampacity, not checked here.
4. **Ambient derate** on the outdoor-to-hall secondary run.

---

## Project impact

- **A2.2-a stands**, and is now better supported: the pod mapping was chosen for
  arithmetic and turns out to be the buildable and lower-loss answer too.
- **Facility loss and PUE improve** — 0.94 MW off A2.2's busway figure, on top of
  A2.6's 3.68 MW of phantom T6 loss. Together that is **~4.6 MW, 1.9 % of
  facility load**, and it moves PUE in the right direction.
- **A2.7 (one-line) inherits** the full current ladder and section list.
- **Phase 2 is complete** apart from the one-line.

## Next engineering step

**The 567-run sweep re-run.** It now carries four reasons rather than one: A2.3's
impedances, A2.6's dispatch feeders, the T6 correction, and the `UV_TRIP_T_S`
re-basing. All four are in the code and the regression is green at 12/12, so the
re-run should be done once, now, rather than incrementally.
