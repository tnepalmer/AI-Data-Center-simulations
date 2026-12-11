# C3: The Ride-Through Duration — SOC Enforced, and Three Numbers

**Track C · 2026-09-14 · closes C3 · answers Q12 for Track A · withdraws a C3.0 commercial claim**

> **UNITS. Every MW in this document is either GRID-FORMING INVERTER rating or ISLAND LOAD, and the two
> are labelled everywhere. No reactor rating appears in this analysis and none has moved.** The published
> SMR ratings (NuScale VOYGR 4×77 = 308 MWe, GE Vernova BWRX-300 = 300 MWe, TerraPower Natrium v6 =
> 345 MWe + 155 MW TES) are fixed inputs. In S7 the BWRX-300's turbine trips with the reactor, so it
> contributes 0 MWe and −7 MW of house load — the machine is *gone*, which is the whole scenario.

C3 is the priority deliverable of Track C. It owed three numbers, and it could not publish any of them
until two things happened: someone said what the ride-through product *is* (C-P1, answered 14 September —
**shut down safely**), and SOC stopped being a measurement and became a constraint.

Both are now done. The second one did not go the way a reader would expect, and that is the main result.

---

## 1 · The three numbers

| # | What the gate asked for | Answer | Basis |
|---|---|---|---|
| **1** | First-10-s MW and bandwidth | **Peak island transfer 253.9 MW; inverter ≥ 212 MW to survive it; 275 MW for the checkpoint to be a measurement; shed ≤ 20 ms** | C2.4, reproduced here |
| **2** | Safe-shutdown energy, re-derived from SOC | **13.16 MWh held / 8.26 MWh shed**, and the fleet draws **1.360 MWh in the first 50 s** | this document |
| **3** | The MWh-versus-hours hold curve | **Not a constraint. It is a byproduct — see §6** | this document |

Number 3 is the one that changed character. Under "resume", hold hours were the product. Under "shut down
safely" they are something you get for free, and §6 explains why that is a finding rather than a shrug.

## 2 · SOC enforcement — a prediction, and what actually happened

C3.0 integrated SOC but never constrained it: nothing stopped a device discharging past empty. The obvious
fix is to clamp the former's power limit when its energy runs out. Before running it, C3 predicted that
this would not work, and said why:

> REGF1's `Pmax` is not a hard power limit. It is the set point of the power-limit PI whose output biases
> the **droop reference** — `dw = ω₀·wdrp·(PIplim_y − Psen_y)`. Clamping it lowers the frequency the former
> is trying to hold. **A2.10 made every load in this island constant power, so lowering frequency sheds
> nothing.** The prediction was that clamping `Pmax` at depletion would not reduce the fleet's draw at all;
> it would collapse frequency instead.

Run at the product's operating point — 300 MW inverter, 58.7 MW of GPU retained, 20 ms shed — with a
deliberately tiny energy allowance (0.05 MWh) so the limit binds inside the window:

| | Unenforced | Enforced | |
|---|---:|---:|---|
| Fleet energy, 50 s | 1.3595 MWh | 1.3584 MWh | **−0.08 %** |
| Former output, settled | 92.77 MW | 12.40 MW | former stops |
| Fast BESS output, settled | 5.06 MW | **85.33 MW** | **1.138 pu of its 75 MW rating** |
| Fleet output, settled | 97.836 MW | 97.734 MW | **unchanged** |
| Nadir | 59.4023 Hz | **57.0005 Hz** | the ±3 Hz limiter floor, exactly |

**The prediction was right, and the mechanism is more complete than predicted.** The energy limit did not
reduce the island's draw by any measurable amount. What it did was hand the entire load to the other
storage device and collapse the frequency:

* depletion at **t + 1.81 s**
* UFLS stage 1 pickup crossed at **t + 3.57 s**
* UFLS stage 2 pickup crossed at **t + 3.63 s** — **63 ms later**
* frequency pinned at **57.0005 Hz**, which is the `dw` limiter floor (60 − 3.0) to four decimals

**In retrospect the result is forced, and that is exactly why it matters.** With constant-power loads and
no shedding, the sources *must* sum to the load. No limit applied to one unit can change that sum. It can
only decide which unit supplies it and how far the frequency falls in the process.

> **Therefore: an energy limit cannot be a control in this model, only a verdict — the same conclusion
> C2.1 reached for the current limit, arrived at independently.** This is the third hard limit REGF1 does
> not enforce (current, power, energy). A run whose fleet passes its usable energy is reported **NOT HELD**,
> with the time to depletion quoted.

Two consequences worth stating plainly:

1. **Depletion is a fleet event, not a device event.** The fast BESS absorbed the whole transfer and ran to
   1.138 pu of its own rating. That is *inside* the project's 1.2 pu current verdict, so the current axis
   would have called this island "held" while it sat at 57 Hz. Neither axis alone catches depletion.
2. **Running the fleet to empty costs both UFLS stages in under two seconds.** The 63 ms between the two
   pickups is a second, independent demonstration of C2.4's point that staged shedding has nothing to work
   with — the frequency is moving far too fast for a staged scheme to sequence.

## 3 · The solver step — C3.0's energy figures survive, its accounting does not

`c3_soc.py` line 99 sets `ss.TDS.config.h`, which C2.3 established is not an ANDES key. **Every C3.0 energy
figure therefore ran at 33.3 ms, not the 1/240 s it requested.** Re-measured at the step that is actually
applied, with an assert on the *effective* value after `init()`:

| Same case, retain 0 MW, 250 MW inverter | 33.3 ms | 4.17 ms | Δ |
|---|---:|---:|---:|
| Fleet energy, 50 s | 0.5429 MWh | 0.5429 MWh | **0.00 %** |
| Nadir | 59.7042 Hz | 59.6487 Hz | **−55 mHz** |
| Peak | 1.0161 pu | 1.0154 pu | −0.7 mpu |

**Energy is step-independent; frequency margins are not.** That is the expected behaviour of an integral
against a derivative-sensitive quantity, and it is a useful separation to have measured rather than assumed:
the C2.3 defect invalidated frequency margins across six sweeps but left every energy figure standing.

**One C3.0 number is corrected, for a different reason.** C3.0 reported 0.507 MWh; that was the *former's*
share. The fast BESS also discharges, and with the machine tripped the storage fleet is the island's only
source, so the honest figure is the fleet's: **0.5429 MWh**, 7 % higher. All figures in this document are
fleet figures.

## 4 · The cross-layer check — the two-layer split validated properly

C3.0 justified splitting the horizon (ANDES for 0–60 s, quasi-steady for the minutes) by checking its
callback integral against a trapezoidal integral of the same trace, agreeing to 0.05–0.12 %. **That is
self-consistency, not validation** — it cannot detect the two layers modelling different systems.

Here is a check that can. The ANDES window and A1.5's staircase should *disagree*, by a predictable amount:

| | MW |
|---|---:|
| Window, measured fleet output t+20…50 s | **97.836** |
| Window, static island load at the checkpoint (58.7 IT + 21.14 cooling + 17.13 network + 0.30 BOP) | 97.27 |
| → network losses | 0.566 (0.58 %) |
| A1.5 phase 0, published total | **90.8** |
| **Gap** | **7.036** |
| Cooling difference (21.14 instantaneous vs A1.5's 14.0) | 7.14 |
| **Unexplained** | **−0.104** |

**The two layers reconcile to 0.1 MW.** They differ only because A1.5's phase-0 cooling figure is the 240-second
*mean* of a load decaying with τ = 130 s, while the window samples the first minute, when almost none of that
decay has happened. Same system, different point on the same curve.

**A hypothesis raised and falsified, recorded.** Before checking, C3 suspected A1.5's staircase might ignore
its own cooling lag — that would have understated the checkpoint energy. It does not. A first-order decay
from 21.6 MW toward the 7.9 MW non-sheddable floor at τ = 130 s has a 240-second mean of **14.15 MW** against
A1.5's published **14.0** — a 0.15 MW error, which is rounding. **A1.5 already carries the lag correctly.**

## 5 · Q12 answered — and it belongs to Track A

C3.0 recorded that A1.5's Total column runs 0.6–1.6 MW above the sum of its own IT + cooling + network
columns, in all three phases, unlabelled. Reading `A1_5_model_output.txt` directly resolves it: **A1.5 prints
a five-tier table and a three-column staircase.** The residual is the two tiers the staircase does not show —
T4 facility BOP (0.3 MW, flat) and T5 distribution losses (3.6 MW at full load, marked "FAST — follows load").

Scaling T5 linearly with served load at 3.6 / 238.3 = **1.511 %**:

| Phase | Residual | BOP + scaled losses | Error |
|---|---:|---:|---:|
| Checkpoint | 1.60 | 1.652 | **+0.052** |
| GPU shutdown | 0.60 | 0.614 | +0.014 |
| Thermal decay | 0.60 | 0.586 | −0.014 |

**Closes to 0.05 MW across all three phases. Nothing is missing from A1.5 and no load input moves.** This is
a documentation matter, not a technical one: the staircase's Total column includes two tiers it does not
display. **Recommendation to Track A: one footnote on the A1.5 table, and a line in §7 of the freeze memo.**
Reproducing the staircase from the published totals gives **13.157 / 8.257 MWh** against A1.5's 13.2 / 8.3 —
a −0.043 MWh rounding difference.

## 6 · The commercial finding — and it WITHDRAWS what C3.0 and the gate say

C3.0 concluded, and the Track C gate and the project map both repeat, that the catalogue fleets carry
468–749 MWh against a 13.2 MWh requirement and are therefore **"oversized on energy by ~35–55×"**, with the
recommendation that Track D price a smaller-energy product.

**That claim treats energy and power as independently purchasable. They are not, and it is withdrawn.**

A battery's deliverable power is its energy times its C-rate. Current manufacturer data for the two
highest-volume grid product lines:

| Product | Energy | Power | C-rate |
|---|---:|---:|---:|
| Tesla Megapack 2 XL | 3.916 MWh | 1.927 MW | **0.49 C** |
| Tesla Megapack 2 | 3.854 MWh | 1.284 MW | 0.33 C |
| Sungrow PowerTitan 3.0 | 6.9 MWh/container | "2- to 8-hour designs" | 0.125–0.5 C |

**Two hours is the shortest standard duration in either line.** So delivering the 300 MW this campus needs:

| C-rate | Cells required for 300 MW | vs the 13.16 MWh actually used |
|---:|---:|---:|
| **0.5 C** — shortest standard | **600 MWh** | **45.6×** — *lands inside the 468–749 MWh catalogue* |
| 0.33 C — Megapack 2 | 909 MWh | 69× |
| 0.25 C — the 4 h volume product | 1,200 MWh | 91× |
| 2 C — high-power, outside the grid catalogue | 150 MWh | 11× |
| 8 C — would fit this duty | 37.5 MWh | 2.9× |

> **The catalogue fleets are not oversized by a procurement error. 600 MWh is simply what 300 MW of
> commodity cells costs in energy. The duty uses 2.2 % of it.**

This is a better finding than the one it replaces, because it points at a real gap instead of a mistake:
**no commodity grid-storage product has the power-to-energy ratio this duty wants.** The requirement is
~300 MW against ~13 MWh, which is about 23 C. The catalogue tops out near 0.5 C.

**Three responses, and they are different businesses:**

1. **Buy the power and accept the energy.** 600 MWh, ~98 % of it never used for ride-through. Simple,
   procurable today, and the stranded energy is available for arbitrage or other services — which is an
   argument for the hybrid business case, not against the design.
2. **A high-C-rate device** — supercapacitors, flywheels, or high-power cells — sized to the transfer, with
   a small conventional fleet behind it for the 26-minute staircase. **Constrained by C2.4's positional-share
   rule: any parallel unit must be rated for its full positional share of the transfer, so this is not a
   "small helper" architecture.**
3. **Re-examine whether the campus needs a 300 MW inverter at all** — which routes back to Q9, the 20 ms
   shed. C2.4 priced 20 ms of shed latency at ~140 MW of inverter; at 0.5 C that is **280 MWh of cells**.
   **Q9 is now worth roughly half the storage plant.**

**Number 3, the hold curve, in this light.** A fleet sized by power carries far more energy than the
shut-down needs, so hold hours stop being a design variable:

| Fleet | After a 13.16 MWh shutdown | At 18.4 MW (fabric held) | At 3.7 MW (fabric shed) |
|---:|---:|---:|---:|
| 468 MWh | 454.8 MWh | 24.7 h | 122.9 h |
| **600 MWh** (0.5 C for 300 MW) | 586.8 MWh | **31.9 h** | 158.6 h |
| 749 MWh | 735.8 MWh | 40.0 h | 198.9 h |

**Buying the power buys about 32 hours of hold nobody asked for.** Track D should price ride-through
*duration* at essentially zero marginal cost and put the whole cost of the ride-through product on power
conversion and controls.

## 7 · The ladder at the product's operating point, and a regression check

Re-run at 58.7 MW retained, 20 ms shed, `tf = 60 s` — a different horizon from C2.4's 25 s:

| Inverter | Nadir | C2.4 | Peak | Fleet energy, 50 s |
|---:|---:|---:|---:|---:|
| 250 MW | 59.2869 | 59.2869 ✓ | 1.0154 pu | 1.35946 MWh |
| 275 MW | 59.3500 | 59.3500 ✓ | 0.9231 pu | 1.35948 MWh |
| 300 MW | 59.4023 | 59.4023 ✓ | 0.8463 pu | 1.35949 MWh |

**Every nadir reproduces C2.4 to four decimals at more than twice the simulated horizon.** That is a real
regression check on the C2.4 deliverable, not a restatement of it.

**And the energy is identical to five decimals across a 1.2× rating range.** It has to be — the load is the
load, and the inverter rating decides whether the island survives, not what it costs in MWh. **The two axes
are cleanly separable: sizing is a power question, fleet energy is a load question.**

## 8 · Assumptions, limits, and what this does not show

* **The enforced case is not a survivable state and is not offered as one.** It shows what the model does
  when nothing stops the discharge. A real island would have shed load twice before reaching 57 Hz.
* **SOC enforcement is implemented as a verdict**, for the reason established in §2. The clamp path is kept
  in the code as the falsification that established it, not as a control.
* **`run_with_relays` is still not in this loop.** A "crosses 59.3 Hz" row means the pickup is crossed, not
  a simulated shed-and-recover. The stage-1-during-checkpoint case remains untested.
* **The C-rate band rests on two manufacturer product lines**, taken as representative of commodity grid
  storage. A vendor quoting a genuinely high-C product would change §6's arithmetic, not its structure.
* Carried from C2: BWRX-300 × S7 only; as-built plant gains, not A4.5's retune; C2-a Rev B (`rf = 0.06`,
  ±3 Hz limiter, 2 % device-base droop); the 1.2 pu current limit enforced as a verdict because no ANDES
  REGF model bounds Id/Iq; `Qdrp` still an ANDES default on the wrong per-unit base.
* **`min_fleet`'s energy answer (16.1 MWh rated) is reported but does not bind.** Sizing the fleet on
  shut-down energy alone understates it ~37×. It is kept in the output so the comparison is visible.

**Portfolio deliverable.** §2 is the piece to show an employer: a prediction written down before the run,
a falsification test built specifically to break it, a result that confirmed it, and a conclusion that a
limit which cannot be a control must become an exit criterion. §4 is a cross-layer validation that a
reviewer can check in one line of arithmetic. §6 is a published claim of our own being withdrawn on
manufacturer data and replaced with a better one.

## 9 · What C3 hands on

* **To Nathan.** C3 does not change the C2.4 ladder — it confirms it and adds that the fleet's *energy* is
  invariant across it. **The ratification question is unchanged: 275 MW, 300 MW, or 250 MW plus a
  deliberately accepted UFLS stage. All three are inverter ratings and the choice is a margin policy.**
  The new input to that choice is §6: at 0.5 C the step from 275 to 300 MW is ~50 MW of inverter *and*
  ~50 MWh of cells that come with it.
* **To Track A.** Q12 is answered and closed — a footnote on the A1.5 table and a line in §7 of the freeze
  memo. **No load input moves.** Q9 is now worth roughly half the storage plant.
* **To Track D.** Fleet energy 13.16 MWh; fleet size set by power at 600 MWh for a 300 MW inverter at
  commodity C-rates; ride-through duration ~32 h as a byproduct at zero marginal cost; and the
  power-to-energy gap in §6 as the commercial opening.
* **Still open in Track C.** The stage-1-during-checkpoint case through `run_with_relays`; `Qdrp` on the
  correct per-unit base (C2-a Rev C); the current limit as a control rather than a verdict, which needs a
  model ANDES does not ship; C4's regression null test; and C2-int integration into `andes_v12.py`, which
  is where the `config.h` → `config.tstep` fix lands.

## Files

`c3_enforce.py` (blocks A/B/C/D, resumable, checkpoints every case) · `c3_enforce.json` ·
supersedes the energy figures in `c3_soc.py` / `c3_soc.json`

## Sources

* [Tesla Megapack — variant energy and power specifications](https://en.wikipedia.org/wiki/Tesla_Megapack)
* [Sungrow PowerTitan 3.0 — 6.9 MWh in a 20-ft container, 2- to 8-hour designs](https://www.solarpowerworldonline.com/2025/09/sungrow-powertitan-3-0-bess-reaches-6-9-mwh-in-20-ft-container/)
* `A1_5_model_output.txt` (Track A) — the five-tier table and the published staircase, read directly
