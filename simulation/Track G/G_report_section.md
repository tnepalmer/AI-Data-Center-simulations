# Report section — Sizing the campus and its storage to the reactor (Track G)

> **15 Oct 2026 — pending the A1.9 re-run.** Decision A1.9 (GPU tier 199.9 MW, 8 halls = 237.29 MW, `RECTIFIER_EFF` 1.0) post-dates the figures on this page, which are on the 249.97 MW basis. The BWRX-300 ladder rows marked "audit re-run" used a 62.1 MW checkpoint that A1.9 withdraws (on the A1.9 basis, 8 halls: 275 MW passes at +58.0 ± 22.0). The whole page is in scope of the A1.9 Track G re-run — see `../Track A/A1_9_gpu_tier_rack_basis.md`.

> **15 Oct 2026, 06:30 — A1.9 re-run done. The figures below are superseded where they differ** — every Track G number on this page is on the 249.97 MW basis. The re-run results (minimum inverters, run stores, rankings, economics) are in `../Track A/A1_9_gpu_tier_rack_basis.md`, section *Track G re-run on the A1.9 basis*. Minimum inverter on the A1.9 basis: BWRX-300 200 / 250 / 275 / 300 / 350 / 300, Natrium 250 / 225 / 225 / 200 / 200 / 175, NuScale 50 at every size (6–11 halls).

*Draft for the final report, 6 Oct 2026; figures corrected 14 Oct 2026 (Track D audit, BWRX-300 ladder re-run on the AC checkpoint basis). Architecture A is grid-parallel behind the meter with an import-only tie; architecture B is permanently islanded. Every storage figure is a storage rating; reactor ratings are the published 308 / 300 / 345 MWe and are never adjusted.*

## Why the question exists

The design studies to this point put one 250 MW campus behind three reactors, which tested each at a different loading of its own nameplate:

- NuScale VOYGR-4 at 81 %;
- BWRX-300 at 83 %;
- Natrium at 72 %.

Storage is sized by what is left when the largest generating unit trips, and that depends on the ratio of campus load to surviving generation, not on absolute MW. Track G therefore treated campus size as a design variable. It swept the campus in whole halls (31.25 MW of facility load each) from about 60 % to just above 100 % of each reactor's rating, in both architectures, and found:

- the minimum storage at each point;
- how the catalogue products perform at each point;
- what each point costs.

## Method

1. **Campus size as a parameter (G1).**
   - Campus size was applied at four boundaries of the model: scenario power, runtime load tiers, per-hall network elements, and campus-referenced scoring constants.
   - The 8-hall case was proved identical to the published 250 MW record structurally (21/21 power-flow tables, 624/624 dynamic-model parameters) and on 24 fresh dynamic runs.
   - A falsification check (`campus_scale_identity`) guards it in the regression suite.

2. **Minimum storage by rating ladder (G2).**
   - **Inverter:** each grid-forming inverter rating from 0 to 400 MW, in 25 MW steps, was run through the scram that sizes it. The island is islanded with the 20 ms transfer-trip shed and a 1/240 s solver step.
   - **Inverter pass test:** within 1.2 pu current, and a frequency nadir above the 59.3 Hz UFLS pickup by more than the measured ripple.
   - **Fast layer:** ladders were run through the training surge and the training-to-inference drop with the protection loop live. Any protection operation fails the rung.
   - **Battery energy:** computed from the shutdown, bridging and above-rating duties, against the commodity 0.5 C product floor.
   - **Anchor:** the method reproduced the project's measured 275 MW rating for BWRX-300 at 8 halls to the decimal.

3. **Catalogue at three sizes (G3).** The 81 storage combinations were swept through all eight scenarios at 6, 8 and 10 halls in both architectures: 2,430 new runs, zero errors. They are shown on one dashboard per campus size.

4. **Economics (G4).**
   - The Track D cost model was re-run, unmodified, at every point with G2's storage.
   - Results are reported as P10–P90 Monte Carlo ranges.
   - The model reproduces Track D's published $243–291/MWh at the 250 MW record configuration exactly.

## Results

**Minimum grid-forming inverter** (MW of power conversion, not reactor):

| Reactor | Inverter at 6 / 7 / 8 / 9 / 10 (11) halls | Governing case |
|---|---|---|
| BWRX-300 | 225 / 250 / 275 / 325 / 325 (300) | the scram — no machine survives, so the inverter carries the whole transfer and holds the 62.1 MW (AC) checkpoint |
| Natrium | — / 225 / 200 / 200 / 175 / (175) | the scram — falls as the campus grows, because the transfer-trip shed removes more of the deficit |
| NuScale | 50 at every size | the training surge, not the scram |

**Three storage findings that change the design:**

1. **With a grid-forming inverter installed, no flywheel or other fast layer is needed at any size.** This supersedes the project's earlier 42.5 MW flywheel recommendation, which was made on grid-following storage.
2. **Without a grid-forming inverter, no grid-following fast layer up to 150 MW clears the training surge on NuScale at 8–9 halls.** The storage plant controller cannot follow a 0.5–1.5 Hz swing; the limit is capability, not capacity.
3. **A small grid-forming inverter is worse than none.** 25 MW collapses where 0 MW survives, so a specification must state a floor, not "some grid-forming".

**Battery energy is set by the product, not the duty.**
- No duty exceeds 30 MWh.
- Commodity batteries ship at 2 h or longer, so the cells that come with the inverter (100–650 MWh) govern everywhere.
- The energy decision is the inverter decision.

**The catalogue at three sizes** confirms the reactor ranking at every size and in both architectures: NuScale, then Natrium, then BWRX-300.
- Above the reactor rating the training surge, not the scram, becomes the failure.
- At 10 halls BWRX-300 trips under-frequency load shedding in all 27 of its configurations.

**Economics.** Reactor capital is fixed and is about three quarters of the cost of power, so the cheapest campus is the one that fills the reactor.
- Each additional hall lowers all-in cost by $18–46/MWh in architecture A.
- The marginal hall's power costs $20–44/MWh, below grid supply at market ($47–94/MWh).
- Islanded, the marginal hall costs more but stays far below the $900–4,250/MWh value of a GPU MWh.
- G2's storage alone lowers NuScale's cost by about $12/MWh ($24 M/yr): $206 M of record storage becomes $44 M.
- **Sized to its rating, NuScale is the cheapest reactor in both architectures** ($206 vs BWRX-300's $225 grid-parallel; $251 vs $373 islanded).

| Reactor (A, ERCOT, all-in $/MWh, P10–P90) | 8 halls | Lowest-cost size |
|---|---|---|
| NuScale | 230–277 | 207–248 at 9 halls; 188–226 at 10 (above rating, thin dynamic margin) |
| BWRX-300 | 244–306 | 201–252 at 10 halls (above rating) |
| Natrium | 253–330 | 193–249 at 11 halls |

Filled to its rating, the on-site reactor still costs 1.3–2.6× grid supply plus a nuclear PPA ($88–144/MWh). The economic case for on-site generation remains firm, clean power outside the interconnection queue, not the lowest price.

## Recommendation

Size the campus to the reactor, not the reactor to an arbitrary campus. For the recommended NuScale VOYGR-4:

- **9 halls (281 MW, 91 % of rating);**
- a **50 MW grid-forming inverter** with the 100 MWh that comes with it;
- **no flywheel**;
- the 20 ms transfer-trip shed.

Ten halls is cheaper by a further $20/MWh but sits above the rating, with a 33 mHz under-frequency margin on the training surge (84 mHz at 9 halls), and the surge briefly crosses the 60.6 Hz generator boundary at both sizes (seconds against a 180 s allowance). The step from 9 to 10 halls is a margin policy, not a model output.

The 250 MW results of record are unchanged. Track G answers a different question, and its 8-hall point is the record.

## Limits

- **The transient layer runs islanded in both architectures** (decision A4-a), so the inverter and fast-layer minima are the same in A and B by construction. The architectures differ in energy, adequacy and cost.
- **Resolution is the 25 MW ladder step.**
- **The economics price the campus linearly per MW of IT** and carry Track D's input ranges, including its assumed overnight reactor cost and an 8 % discount rate.
- **None of the three reactors has operating history.** Every availability figure is a vendor projection.

**Portfolio Deliverable.** A parameterised sizing study, run end to end:
- a model change proved identical at its anchor;
- a falsifiable search that reproduced a prior measurement;
- 2,707 dynamic simulations;
- a cost model re-run with uncertainty ranges.

It answers a design question an employer would recognise: how big a load to put behind a fixed generator, and what storage that implies.
