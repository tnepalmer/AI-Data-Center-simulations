# G2 — Minimum storage by size ladder (5 Oct 2026)

> **15 Oct 2026 — pending the A1.9 re-run.** Decision A1.9 (GPU tier 199.9 MW, 8 halls = 237.29 MW, `RECTIFIER_EFF` 1.0) post-dates the figures on this page, which are on the 249.97 MW basis. The BWRX-300 ladder rows marked "audit re-run" used a 62.1 MW checkpoint that A1.9 withdraws (on the A1.9 basis, 8 halls: 275 MW passes at +58.0 ± 22.0). The whole page is in scope of the A1.9 Track G re-run — see `../Track A/A1_9_gpu_tier_rack_basis.md`.

> **15 Oct 2026, 06:30 — A1.9 re-run done. The figures below are superseded where they differ** — every Track G number on this page is on the 249.97 MW basis. The re-run results (minimum inverters, run stores, rankings, economics) are in `../Track A/A1_9_gpu_tier_rack_basis.md`, section *Track G re-run on the A1.9 basis*. Minimum inverter on the A1.9 basis: BWRX-300 200 / 250 / 275 / 300 / 350 / 300, Natrium 250 / 225 / 225 / 200 / 200 / 175, NuScale 50 at every size (6–11 halls).

**Track G, sub-step G2. Closed against its exit criterion, including the falsification anchor.**

## 0 · Decision G-9 (Nathan, 5 Oct) — G2 is a size-ladder sweep, not a bisection solver

*Alternatives:*
- a bisection solver: about 7–8 runs per point, and it returns one number;
- re-running the 81-combination catalogue at every campus size: about 19,000 runs. It has no grid-forming inverter in it, it spans only 117–187 MW of grid-following storage, and its fast layer is three product choices rather than a range of ratings.

*Selected:* step each storage rating across a ladder, run the case that sizes it, and read the minimum off the curve.
- It costs about the same as bisection.
- It keeps the whole margin-versus-rating curve, which can be plotted on the dashboard.
- 25 MW steps are no real loss, because the measured ripple already blurs anything finer.

*Kept from the alternative:* the catalogue sweep runs at 6, 8 and 10 halls in G3, so the dashboard shows real products against campus size.

## 1 · What was run

| Ladder | Harness | Case | Rungs | Runs |
|---|---|---|---|---|
| **Grid-forming inverter** | `g2_ladder.py` (C2.4 generalised) | S7a scram, islanded, 20 ms transfer-trip shed (D-2), tstep 1/240 s | 0, 25 … 125 (reactors that keep a machine), 150 … 400 | 225 |
| **Fast layer** (flywheel, grid-following, bus 8) | `g2_fast.py` | S1 training surge and S6 training → inference, inverter at the ladder minimum, relay loop + over-frequency element | 0, 25, 50, 75, 100, 150; stops at the first pass | 52 |
| **Battery energy** | `g2_energy.py` | computed: safe-shutdown staircase (C3), module-ramp bridge, import-ramp bridge (D-5 addendum), above-rating peak, and the 0.5 C floor | — | — |

**Pass tests (G-4, read with D-4).**
- *Inverter:* within 1.20 pu of its rating, and the island-frequency nadir above 59.3 Hz by more than the measured ripple. A nadir inside the ripple counts as "uncallable", which is a fail.
- *Fast layer:* no protection operation of any kind, UFLS or over-frequency.

**Anchor — passed.** BWRX-300 at 8 halls, islanded, returns 250 MW uncallable (−13.1 mHz against ±25.1) and 275 MW passing (+50.0 against ±22.3). Those are C2.4's and D-1's numbers to the decimal, so the generalised harness reproduces the published one.

> **Audit 14 Oct 2026 — BWRX-300 re-run.** The checkpoint the BWRX-300 keeps (58.7 MW) is an IT-basis figure at the PDU, but it was held on the 211.4 MW AC GPU bus. Re-run with 62.1 MW AC (58.7 ÷ 0.945) × K, all 55 rungs plus 11 halls. At 8 halls: **250 MW now fails (−40.7 ± 26.0); 275 MW still passes, +24.9 ± 23.0 (was +50.0)**. The minimum moves at 6, 9 and 10 halls (table). NuScale and Natrium do not keep the checkpoint (they shed the deficit), so their rows are unchanged. Old ladder: `../archives_pre_audit_20261014/Track G/g2_ladder.json`.

**Architecture.** S7a runs islanded in both architectures (A4-a), so the inverter and fast-layer ladders are the same in A and B **by construction**. The architectures differ only in battery energy (§3).

## 2 · The minimum storage at every point

All storage figures are storage ratings, not reactor ratings. Reactor ratings are the published 308 / 300 / 345 MWe.

| Reactor | Halls | Campus MW | % of rating | **Grid-forming inverter** | as % of reactor | **Flywheel** | How the scram is carried |
|---|---|---|---|---|---|---|---|
| BWRX-300 | 6 | 187.5 | 63 % | **225 MW** (was 200) | 75 % | 0 | inverter alone, then checkpoint (200 uncallable, +15.2 ± 25.6) |
| | 7 | 218.7 | 73 % | **250** | 83 % | 0 | 〃 (225 uncallable) |
| | **8** | **250.0** | **83 %** | **275** | 92 % | 0 | 〃 — **anchor**; +24.9 ± 23.0 |
| | 9 | 281.2 | 94 % | **325** (was 300) | 108 % | 0 | 〃 (300 uncallable, +1.0 ± 23.0) |
| | 10 | 312.5 | 104 % | **325** (was 300) | 108 % | 0 | 〃, inverter carries 12 MW before the trip (300 uncallable, +8.6 ± 23.1) |
| Natrium | 7 | 218.7 | 63 % | **225** | 65 % | 0 | inverter + 40 MW shed; TES ramps in |
| | **8** | **250.0** | **72 %** | **200** | 58 % | 0 | inverter + 71 MW shed |
| | 9 | 281.2 | 82 % | **200** | 58 % | 0 | inverter + 102 MW shed |
| | 10 | 312.5 | 91 % | **175** | 51 % | 0 | inverter + 133 MW shed |
| | 11 | 343.7 | 100 % | **175** | 51 % | 0 | inverter + 165 MW shed |
| NuScale | 6 | 187.5 | 61 % | **50** | 16 % | 0 | inverter carries the lost module (no shed) |
| | 7 | 218.7 | 71 % | **50** | 16 % | 0 | 〃 |
| | **8** | **250.0** | **81 %** | **50** | 16 % | 0 | 19 MW shed; inverter needed for **S1, not the scram** |
| | 9 | 281.2 | 91 % | **50** | 16 % | 0 | 50 MW shed; inverter needed for S1 |
| | 10 | 312.5 | 101 % | **50** | 16 % | 0 | 81 MW shed; inverter also carries 4 MW before the trip |

### What the ladders found

1. **With a grid-forming inverter installed, no flywheel is needed at any of the 15 points.** S1 and S6 pass with the fast layer at 0 MW everywhere. The project's flywheel-only 42.5 MW recommendation (fast-layer trade study) was made on grid-following fleets, so a grid-forming plant **supersedes it**. That is a CAPEX line Track D can remove.

2. **Without one, no grid-following fast layer fixes the training surge.** NuScale at 8 and 9 halls with no grid-forming inverter clears the scram but trips UFLS stage 1 on S1 at **every** fast-layer size up to 150 MW. Margin plateaus near −126 mHz at 8 halls; at 9 halls it gets *worse* as the fast layer grows, −421 → −502 mHz (an observation, not yet a claim). This is the A4.5 / MATLAB-anchor finding at its strongest: a grid-following plant controller (τ ≈ 2.2 s) cannot follow a 0.5–1.5 Hz swing however many MW it has. **Capability, not capacity.**

3. **A small grid-forming inverter is worse than none.** 25 MW collapses at every NuScale and Natrium point, while 0 MW does not. Below roughly 50 MW, a former saturates on the transfer and takes the island with it (C2.4 saw the same at 150 MW against a full-campus BWRX-300 transfer). A specification can't say "some grid-forming". It has to name a floor.

4. **The inverter tracks the instantaneous gap, not the campus.**
   - **NuScale:** load-following (G-8) leaves the survivors at 0.75 L. With the shed sized to the rated deficit, the transient gap stays at about 45–55 MW at every size. Result: a flat 50 MW.
   - **Natrium:** the 20 ms shed removes everything above 172.5 MW, and the gap left for the inverter is about 172.5 − 0.07 L. That *falls* as the campus grows, and so does the requirement: 225 → 175 MW.
   - **BWRX-300:** loses everything and keeps the checkpoint, so the gap is the whole transfer and scales with campus up to 9 halls.

5. **NuScale at 9–10 halls passes, but only just.** S1 peaks at 60.62 Hz (9 halls) and 60.69 Hz (10 halls), crossing the 60.6 Hz PRC-024-3 (WECC) generator boundary, above which the SMR generator is permitted to trip after 180 s. It is there for seconds, so nothing trips. UFLS margin falls to 84 mHz at 9 halls and 33 mHz at 10. *(Corrected 6 Oct: the first version named the 61.2 Hz IEEE 1547 inverter OF1 pickup; the threshold crossed is the generator's 60.6 Hz boundary in `andes_of.py`.)* A 75 MW inverter there would buy margin; this is reported, not decided.

### Scoring the prediction written before any run (G0 §6)

| # | Prediction | Result |
|---|---|---|
| 1 | NuScale has a cliff between 7 and 8 halls | **Half right.** The *scram* case does cliff: no inverter needed at ≥ 8 halls, because the shed carries it. But S1 needs 50 MW at every size, so the overall minimum is **flat**. |
| 2 | BWRX-300 scales linearly, ~1.1 × campus | **Holds to 9 halls** (225/250/275/325 against 206/241/275/309; audit re-run), **breaks at 10** (325, not 344). |
| 3 | Natrium linear in campus − 172.5 | **Falsified, sign reversed.** The requirement falls as the campus grows, because the deficit shed grows with it. |
| 4 | Islanded needs more energy, not more power | **Power: identical by construction. Energy: moot** — the 0.5 C floor governs both architectures (§3). |
| 5 | Each reactor has its own best fraction | **Owed by G4.** |

## 3 · Battery energy — the commodity C-rate floor governs everywhere a grid-forming inverter exists

| | BWRX-300 | Natrium | NuScale |
|---|---|---|---|
| Islanded duty | safe-shutdown staircase, **9.9–16.5 MWh** | transient only (TES carries the deficit 5.5 h), **0.5–1.4 MWh** | module-ramp bridge, **0.2–3.5 MWh** (10 halls: above-rating peak, S7a) |
| Grid-parallel duty (import ramp 50 → 25 MW/min) | **5.9–30.0 MWh** | **0.7–11.9 MWh** | **0.4–2.0 MWh** |
| Energy that comes with the inverter at 0.5 C (2 h) | **450–650 MWh** | **350–450 MWh** | **100 MWh** |
| Governs | **C-rate floor**, every point, both architectures | | |

**The energy decision is the inverter decision.** No duty exceeds 30 MWh, while the cheapest standard product delivers 100–650 MWh with the inverter. This is C3's commodity C-rate finding, now shown to hold at every campus size and for all three reactors.

S7b, the 24–72 h outage, is *not* a storage duty. F1 showed no battery covers it; it is grid import, backup generation or curtailment, and it stays in the adequacy layer.

## 4 · Caveats, stated

- **Resolution is the ladder step, 25 MW.** The anchor shows the true crossing can sit between rungs (BWRX-300 8 halls: 250 uncallable, 275 passes).
- **The fast-layer runs set the operating point from the scenario's own GPU level**, with cooling at its steady-state ratio. Both event instants follow at least 30 minutes of flat load, so the 130 s cooling lag has settled. They do not run the full dispatch.
- **The 0 MW inverter rung means no slow storage layer at all**, not the catalogue's 150 MW grid-following fleet. Natrium at 0 MW falls about 2.9 Hz, against the sweep of record's ~0.7 Hz with that fleet in place.
- **Above-rating points put the excess on the inverter before the trip** (G1 handoff #2, implemented). That is how a load-following plant would run, but it assumes the storage is charged at the instant of the trip.
- **The fast layer is the catalogue's grid-following model** at its default droop. A grid-forming fast layer was not tested and is not needed at any point (finding 1).

## 5 · Files

`g2_ladder.py`, `g2_fast.py`, `g2_energy.py` (folder root, because they use bare-name imports). Results: `Track G/g2_ladder.json` (225 rows), `Track G/g2_fast.json` (52 rows), `Track G/g2_energy.json`. Machine time, measured: 3.0 h of run time summed over the 277 cases, on 2 cores.

**G3 is next:** the catalogue sweep at 6, 8 and 10 halls in both architectures, for the dashboard.
