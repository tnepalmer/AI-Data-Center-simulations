# D3 — What a minute of safe-shutdown margin costs (1 Oct 2026, corrected 14 Oct 2026)

> **Audit 14 Oct 2026.** The 250 MW and 350 MW rows used "57 MW" and "90 MW" of held GPU load; those were C2.4's **+57 / +89 mHz margins**. Two halls are 49.98 MW and three are 74.97 MW. Both rows are corrected below.
>
> **15 Oct 2026 — decision A1.9 applied.** GPU tier 199.9 MW, `RECTIFIER_EFF` 1.0, so held load is taken at the rack PDU with no ÷ 0.945, and the network tier is 17.10 MW. The D-1 margin was re-measured on that basis (BWRX-300, 8 halls, 237.29 MW island, 58.7 MW checkpoint): **275 MW +58.0 mHz against ±22.0**; 250 MW uncallable (+1.8 ± 24.8); 300 MW +108.5. The interim +24.9 mHz figure (62.1 MW, the withdrawn 0.945 factor) is superseded.

**Gate item D3.** Built from Track C's inverter ladder (C2.4, C3, D0-b), the shed latency (D0-c), and the energy needed to hold a load. Model: the `d3()` function in `trackd_model.py`; low–high values are in the workbook sheet "D3 ride-through".

![D3 curve](trackd_d3_curve.png)

## The ladder, priced

What each inverter size can hold through a reactor trip (`project`, Track C), and what it costs:

| Inverter | What it holds through a scram | Inverter cost (low–high) | Facility power while holding | **Each extra minute of hold** | Minutes the configured battery already gives |
|---|---|---|---|---|---|
| 212 MW | survives the transfer; holds only the network fabric | $37–82 M | 17 MW | **$58–80 k** | 600–2,250 |
| 250 MW | 2 halls (50 MW of GPUs) | $44–97 M | 81 MW | $277–381 k | 127–475 |
| **275 MW (D-1)** | the 58.7 MW checkpoint, with +58.0 mHz margin (±22.0 ripple) | **$48–107 M** | 90 MW | **$306–422 k** | **114–428** |
| 300 MW | the checkpoint, with +108.5 mHz margin | $53–116 M | 90 MW | $306–422 k | 114–428 |
| 350 MW | 3 halls (75 MW of GPUs) | $62–136 M | 106 MW | $362–498 k | 97–363 |

**Inverter cost** = MW × (PCS $176–288 /kW + grid-forming premium $0–100 /kW).

**Facility power while holding** = held GPU load at the rack PDU (`RECTIFIER_EFF` 1.0, A1.9-d) + 17.10 MW network + 14.0 MW checkpoint cooling.

**Each extra minute** = (facility MW ÷ 60) MWh × DC-block $/kWh ÷ 0.855 usable fraction.

**Minutes already given** = the installed 200–750 MWh at 0.855 usable, divided by the facility MW held.

## Four findings

1. **A minute is cheap; a megawatt held is not.**
   - At the D-1 rating, the installed battery already holds the checkpoint load for **114–428 minutes**. The checkpoint needs **4**.
   - So the marginal minute costs **nothing** until hour two, and about **$0.3–0.4 M** per minute after that.
   - What the customer actually buys is *what is held*: 2 halls, the checkpoint, or 3 halls. That is the ladder steps, at **$4–10 M per 25 MW**.
   - **This is Track C's "power, not energy" finding, now priced.**
2. **Shed latency is the most valuable dimension.** Every millisecond of shed latency costs **$1.2–2.7 M of inverter** (C2.4: 140 MW per 20 ms). The whole shed system is a **$2–18 M** placeholder (D0-c). Cutting the D0-c worst case from 20 to 15 ms is worth about **$6–14 M of inverter**, more than the shed system costs.
3. **The checkpoint product is worth buying only on an islanded campus.**

   | Islanded campus (architecture B or C) | Value of holding the checkpoint |
   |---|---|
   | Single-unit reactor | rollback avoided **$0.06–2.1 M per event × 0.40 events/yr**, so **$0.2–7.3 M** of present value over 15 years at 8 % |
   | NuScale | at most **$2.3 M**, because only 0.07–0.13 campus-dark events a year |

   The 250 → 275 MW step that buys the checkpoint costs **$4–10 M**. **It pays back only for a single-unit reactor on an islanded campus, at the high end of GPU price and checkpoint interval.** When grid-tied (A), the tie picks up the scram and the checkpoint transient almost never happens.
4. **So D-1 (275 MW, decided to the 6-cycle worst case) stays the right engineering call. Its commercial value depends on the architecture:**
   - **Islanded (B, or C's interim) with a single-unit reactor at high GPU prices:** it pays for itself.
   - **Islanded with NuScale, or islanded at long-commitment prices:** it does not pay back on GPU time alone.
   - **A:** insurance against a grid outage that coincides with a scram.

   Say so in the proposal rather than pricing it as a headline feature.

## What a customer would negotiate over

Ride-through tiers, with the price of each step taken from the table above:

| Tier | What it holds | Step price |
|---|---|---|
| Basic | survive, hold the fabric | base inverter |
| Checkpoint | hold the checkpoint | +$11–24 M over Basic |
| Extended | hold 3 halls | +$13–29 M over Checkpoint |

Hold *minutes* are free up to the installed energy, and **$0.3–0.5 M per minute** beyond it. This is the bridge from simulation to a commercial proposal: **a ladder of MW tiers, not a price per minute.**
