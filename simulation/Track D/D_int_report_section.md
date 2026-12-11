# Economics: what the campus costs, and against what

*Track D, integrated (D-int, 28 Oct 2026). Every figure is labelled with its reactor, architecture and market, and every range is the P10–P90 of 4,000 Monte Carlo draws. Source data: `Track G/g5_econ.json` and `g4_results.json` (Track D's `trackd_model.py`, run at every campus size), on the published results (physics aee83053b6).*

## Method

The cost of power is the **all-in cost per MWh of campus demand**. It includes:
- reactor capital, its operation and maintenance, and fuel;
- the grid-forming inverter, battery, fast layer and load-shed system;
- the grid tie, and firm grid service and imported energy while the reactor is out;
- the value of GPU time lost to outages, priced at the GPU-hour.

The data-center building is in CAPEX but not in the cost of power, and the GPUs and other IT equipment are excluded.

Each capital line is annualised with a capital recovery factor at 8 % over its asset life: reactor 60 years, grid tie 40, flywheel and shed 20, battery 15. The tie imports only, so reactor output above the campus load earns nothing (D-5).

Each design costed is the minimum grid-forming inverter for its reactor and campus size, plus the fast layer that scored best for it in the full sweep (Track G, G5).

The model has 41 ranged inputs, drawn from 124 unit costs: 79 sourced, 41 derived and 4 assumed. The inputs that matter most:

| Input | Range | Class |
|---|---|---|
| Reactor, overnight | NuScale $14,000–17,000/kWe; BWRX-300 $14,000–19,000; Natrium $11,600–17,400 | assumed / derived |
| Data-center building, excluding IT | $15–20 M per MW of IT | sourced (secondary) |
| Grid-forming inverter | $176–288/kW plus a $0–100/kW grid-forming premium | sourced / derived |
| Battery DC block | $175–241/kWh | derived |
| Firm grid service while the reactor is out | ERCOT $0–68.55/kW-yr; PJM $195–295/kW-yr | sourced / derived |
| Campus load factor | 0.80–0.95 | assumed |

## Results

**The reference campus: 8 halls, 237.29 MW.** All-in cost of power in $/MWh, mid (P10–P90):

| Reactor | A, grid-parallel, ERCOT | A, grid-parallel, PJM | B, islanded | CAPEX, A, ERCOT (mid) |
|---|---|---|---|---|
| NuScale | 267 (243–292) | 295 (271–324) | 269 (245–295) | $8.4 B |
| BWRX-300 | 289 (258–324) | 318 (286–354) | 444 (353–538) | $8.7 B |
| Natrium | 311 (271–352) | 340 (299–382) | 466 (374–563) | $8.8 B |

None of these 8-hall designs passes every scenario. NuScale fails the job launch (S1); BWRX-300 and Natrium fail the trip (S7a), and S7b as well when islanded.

**The cheapest design that fails nothing** is NuScale at 7 halls:
- grid-parallel in ERCOT: **$302/MWh ($275–331)**;
- islanded: $304 ($277–334).

At 6 halls the same design costs $347 ($316–381).

**Filling the reactor lowers the cost.** Reactor capital is fixed and is about three quarters of the cost of power, so every hall added spreads it further. NuScale grid-parallel in ERCOT falls from $347/MWh at 6 halls to $203 at 11. The scenarios start failing as the campus approaches the reactor's rating, so this is a trade-off between cost and robustness, not an optimum.

**Against grid supply.** The comparator is a 250 MW load at 95 % load factor, including energy, capacity, transmission, ancillary services and margin (D2-b).

| Market | Grid at market | Grid + firm nuclear PPA |
|---|---|---|
| ERCOT | $47–94/MWh | $88–144/MWh |
| PJM (Dominion) | $80–130/MWh | $94–161/MWh |

The cheapest design that fails nothing costs **1.9–3.8×** grid power plus a firm nuclear PPA in ERCOT, and **2.9–7.0×** grid power at market.

As an outside check, unsubsidised new nuclear is $175–255/MWh (Lazard v19, 2026), and the reactors' nameplate LCOE falls inside that range. Much of the gap is the no-export decision: the campus pays for reactor output it cannot use, which puts delivered LCOE at 1.32–1.70× nameplate.

**Where the capital goes** (D1 worked example: NuScale, A, ERCOT, every input at mid, $8.53 B):

| Line | Share |
|---|---|
| Reactor | 56 % |
| Data-center building | 41 % |
| Inverter, battery, flywheel, fast shed and tie, together | about 3 % |

Everything the storage and islanding work designed is a rounding error on the capital. The decisions that move cost are the reactor's $/kWe, which no vendor publishes, and the building benchmark.

**What dominates the uncertainty:**
- For CAPEX: the building $/MW and the reactor $/kWe.
- For the cost of power: the campus load factor, then the reactor $/kWe.
- The value of lost GPU time matters only for an islanded campus. Grid-parallel, the tie catches nearly every reactor outage.

**Architecture C (island first, tie later)** has A's CAPEX. It pays for the tie later and pays no firm service until the tie arrives, and in exchange carries islanded outage hours through the interim.
- For NuScale in PJM, C comes out $9–83 M cheaper than A over a 0–24-month interim (P10–P90).
- In ERCOT, where firm service can cost close to nothing, C ranges from $5 M cheaper to $16 M dearer (D1-c).

## What the economics say

On cost alone, an on-site reactor never beats grid supply. If the project has a commercial case, it is firm, carbon-free power without waiting in the utility interconnection queue, or certainty from building off-grid. It is not price. That claim belongs to the commercial question (D-q2).

## Limits

- No reactor of any of the three designs has operating history. Every capital, availability and schedule figure is a vendor projection or a first-of-a-kind estimate.
- No nuclear PPA price has been disclosed, so the Case N comparator is estimated from published deals.
- Dollar years are mixed (2024–2026 nominal) and not escalated to one year.
- The building benchmark includes conventional UPS and generators that this design replaces. No credit is taken, so CAPEX is conservative.
- Independent, uniform input ranges are themselves an assumption.

*Full inputs, sources and equations are on the project map's Track D tab and in `Track D/trackd_model.xlsx`. The same figures are on the final dashboard: the Design basis tab (cost basis) and the campus-size tab.*
