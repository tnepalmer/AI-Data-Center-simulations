# C3.0: State of Charge, a Horizon in Minutes — and a Sizing Basis That Disagrees With C2.1

**Track C · 2026-09-12 · C3 prerequisite · uses Track A's frozen A1.5 staircase**

C3 needs three things v12 lacks: state of charge, a horizon in minutes, and Track A's critical-load
figure. The first two are built here. Building them surfaced the third as a problem.

> **C2.1 sized the former on the instantaneous transfer and got 250 MW. C3's own requirement — hold
> 58.7 MW of GPU through the 240 s checkpoint — lands the 250 MW former at a nadir of 59.291 Hz, nine
> millihertz below the UFLS stage-1 pickup. The two sizing bases do not agree, and C3's is larger:
> ~350 MW holds it with margin (59.497 Hz) at 0.73 pu.**

---

## 1 · SOC, and why it is not "run the TDS for 26 minutes"

A 26-minute run at h = 1/240 is ~374,000 steps per case. That cannot be swept, and it answers an energy
question with a dynamics tool. So C3 splits at the physics:

* **The ANDES window, 0–60 s** — where frequency, current limits and protection decide whether the island
  exists. SOC is integrated from each device's own `Pe` on the **measured** callback period (C2.2-a).
* **The endurance layer, minutes** — quasi-steady, where the only question is MWh against the staircase.

**The overlap check, which is what makes the split a method rather than an assumption:** the callback
integral and an independent trapezoidal integral of the stored trace agree to **0.05–0.12 %**.

| ANDES window, 250 MW former, 20 ms shed | Energy drawn | % of a 200 MWh fleet | Peak |
|---|---:|---:|---:|
| to t + 50 s | 0.507 MWh | **0.25 %** | 254 MW |
| to t + 110 s | 1.157 MWh | 0.58 % | 254 MW |

**A1.5's conclusion survives contact with a real integral: energy is not the binding constraint.** The
whole transient costs a quarter of one percent of the fleet.

## 2 · The staircase, read from Track A rather than rebuilt

First attempt reconstructed the staircase from the nine frozen constants and got **15.31 MWh** against
A1.5's published 13.2. **The reconstruction was wrong, not Track A.** Cooling *declines* through the
phases (14.0 → 3.7 → 1.8 MW) rather than sitting at `COOLING_CRITICAL_MW`, and the 18.4 MW hold rate
**is** network + cooling tail + BOP, so adding it to the network tier double-counted.

Reading A1.5's published per-phase totals instead reproduces it to **−0.04 MWh**:

| Phase | Duration | Held | Shed |
|---|---:|---:|---:|
| Checkpoint | 240 s | 90.8 MW | 90.8 MW |
| GPU shutdown | 120 s | 21.1 MW | 21.1 MW |
| Thermal decay | 1200 s | 19.2 MW | 4.5 MW |
| **Energy to a safe state** | | **13.16 MWh** (A1.5: 13.2) | **8.26 MWh** (A1.5: 8.3) |

**One residual, recorded not absorbed:** A1.5's Total column runs **0.6–1.6 MW above the sum of its own
IT + cooling + network columns** in all three phases. Probably BOP and distribution, but it is not
labelled. Track A question, not a Track C one.

**The hold curve — Track D's input:**

| Fleet | Fabric held, 18.4 MW | Fabric shed, 3.7 MW |
|---:|---:|---:|
| 100 MWh | 4.7 h | 24.8 h |
| 200 MWh | **10.2 h** | **51.8 h** |
| 400 MWh | 21.0 h | 105.9 h |

## 3 · The finding: two sizing bases, two different answers

C2.1's requirement table swept retained load at **0 and 100 MW**. The staircase needs **58.7 MW** — the
emergency-checkpoint IT floor — held for 240 s. That case had never been run.

| Former | Retained GPU | Nadir | Peak | Ripple | Verdict |
|---:|---:|---:|---:|---:|---|
| 250 MW | **58.7 MW** | **59.291** | 1.019 pu | 0.033 | **fails — 9 mHz below pickup** |
| 250 MW | 40 MW | 59.434 | 1.019 pu | 0.027 | held |
| **350 MW** | **58.7 MW** | **59.497** | **0.729 pu** | 0.024 | **held** |

**Read the 9 mHz honestly.** The ripple on that row is 0.033 Hz peak-to-peak, so ±0.017 — the margin and
the measurement uncertainty are the same size. **This is not "it fails by a hair"; it is "at 250 MW the
checkpoint sits on the pickup line."** No design should be placed there.

Three ways out, and they are different products:

1. **Size the former on the checkpoint, not the transfer** — ~350 MW. It holds at 0.73 pu, i.e. the
   current limit stops binding and frequency becomes the only axis. Cleanest, and the most expensive.
2. **Accept UFLS stage 1 during the checkpoint.** One 25 MW hall sheds while the rest checkpoints. That
   may be entirely acceptable — the hall was going to be shut down 240 s later anyway — but it means
   the *facility deliberately drops a hall's work to save the other seven*, which is a customer-facing
   commitment, not a control setting.
3. **Stage the shed** — drop to 58.7 MW at 20 ms, then to 0 after the checkpoint, instead of one step.
   Not yet tested; it is the cheapest if it works and it belongs in the C2.2 sweep.

**The sizing basis disagreement is the point.** C2.1-a says "size on the instantaneous transfer,
~250 MW". C3 says that number holds the island but not the *product*. **C2.1-a should not be ratified
until this is settled**, because it would lock in the smaller of two numbers that answer different
questions.

## 4 · What C3 still needs

* **C-P1 remains open** and now costs more than it did: shut-down needs 13.2 MWh and a former that can
  hold 58.7 MW for 240 s; resume needs 18.4 MW indefinitely and the hold curve above.
* **SOC enforcement.** SOC is currently *measured*, not *enforced* — nothing stops a device discharging
  past empty. Harmless while the window costs 0.25 % of the fleet; it must be enforced before any
  minutes-scale claim.
* **Staged shed** (option 3) — one run in the C2.2 sweep.

## Files

`c3_soc.py` — SOC integration, the A1.5 staircase, the hold curve · `c3_soc.json`,
`c3_staircase.json`, `c3_checkpoint_hold.json`
