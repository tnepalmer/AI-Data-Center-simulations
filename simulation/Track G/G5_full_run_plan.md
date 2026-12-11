# G5 — The full run: both architectures, every SMR/ESS iteration, every campus size (6 Oct 2026)

**Decision G-10 (Nathan, 6 Oct):** "a full run of both architectures, all iterations of SMR/ESS, and all iterations of campus size". Two follow-up choices were put to him and both were answered:

- **Campus sizes:** 6 to 11 halls for every reactor. The alternative was each reactor's own Track G range.
- **Grid-forming inverter:** added as a 10th slow-storage option, so the G2 minimum design gets run through all eight scenarios.

## 1 · The grid of runs

| Piece | Calculation | Runs | Status |
|---|---|---|---|
| Catalogue at 6, 8, 10 halls | 81 × 15 × 3 | 3,645 | done (8 = the record; 6, 10 = G3) |
| **Catalogue at 7, 9, 11 halls** | 81 × 15 × 3 | **3,645** | G5 |
| **Grid-forming option at 6–11 halls** | 3 reactors × 4 fast choices × 15 × 6 | **1,080** | G5 |
| **Extra inverter ladders** | NuScale and BWRX-300 at 11 halls, Natrium at 6 | **51 + 6 fast-layer runs** | done |

How to read the calculations:

- **15** means 8 scenarios in architecture A plus 7 in B; B has no grid-islanding scenario.
- **4 fast choices** means the catalogue's 3 fast layers plus no fast layer. The no-fast-layer case is the G2 design.

**Total when done: 8,370 records, 4,725 of them new in G5.**

## 2 · The grid-forming switch (`andes_v13.GFM_SLOW_DEFAULT_MW`, default None)

**When off, the code runs the published model.**
- Regression check `gfm_option_switch` compares 1,755 parameter arrays with the pre-G5 module (`Track G/pre_G5_backup/`), for 3 reactors × 2 shunt sets. All are identical.
- The check was falsified three ways: wrong shed timing, a non-None default, and a wrong solver step. It fails in all three.
- The suite's leak detector now also watches tunables whose value is None.

**When on, for a single run, the run becomes the G2 design:**
- a REGF1 former at the switch rating replaces the grid-following slow plant;
- island meters are added;
- above the reactor rating, the former carries the excess before the trip;
- solver step is 1/240 s;
- the former's anti-windup and restoration are installed;
- the reported frequency is the island's own (BusFreq on bus 8), not a rotor that may have tripped;
- the scram shed lands at **t0 + 20 ms** (D-2);
- a single-unit plant keeps the **58.7 MW × K checkpoint** (C-P1);
- the former's peak output is recorded, and **above 1.2 pu it is charged as a hard protection operation** (`GFM_OVERCURRENT`, D-4).

**How the pipeline uses it.**
- The pipeline sets the switch from the slow ESS object's `gfm` flag and clears it in a `finally` block.
- The ANDES cache key carries `"gfm"`.
- With no fast layer, the fast plant is **0 MW**; otherwise the pipeline would fall back to its 50 MW default.

**Drivers:**
- `g5_gfm.py` runs combos 82–93 into its own store at every size, `full/runs_{A,B}_h{N}_gfm`, so the 8-hall record is never written to.
- `g3_catalogue.py` runs the 81 combinations at 7, 9 and 11 halls.

## 3 · New inverter ladders (same harness as G2, `g2_ladder.py` / `g2_fast.py`)

| Point | % of rating | Minimum grid-forming inverter | What sets it | S1 / S6 with no fast layer |
|---|---|---|---|---|
| NuScale, 11 halls | 112 % | **50 MW** | 25 MW collapses; 50 MW passes at +639 mHz, 1.12 pu | pass, **S1 +13.5 mHz** (thin), S6 +205 |
| BWRX-300, 11 halls | 115 % | **300 MW** | **current**: 275 MW passes on frequency (+116 mHz) but runs at 1.28 pu | pass +328 / +648 |
| Natrium, 6 halls | 54 % | **250 MW** | frequency: 225 MW is uncallable (−1.4 against ±12.7) | pass +521 / +680 |

**What the new points show:**

- **Natrium needs more inverter, not less, as the campus shrinks** (250 MW at 6 halls, against 175 MW at 10–11). The trend G2 found continues. A smaller campus has a smaller shed, so a larger share of the transfer falls on the former.
- **BWRX-300 at 11 halls is the first point where the current limit, not frequency, sets the minimum.**

## 4 · Path check — the sweep against G2 at the D-1 point

BWRX-300 at 8 halls with a 275 MW former and no fast layer was run through the full sweep path, scenario S7a in architecture A.

**Transient: survives.**
- No UFLS operation, peak 0.94 pu.
- Island nadir 59.3105 Hz, a margin of **+10.5 mHz** against G2's +50.0 mHz.
- Same verdict as G2 on the protection test, but a thinner margin. The sweep's S7a takes its load snapshot from the dispatch at the scram minute, which is heavier than G2's fixed LOAD_S7 basis. Under G2's ripple criterion this would read "uncallable", so 275 MW is closer to the edge in the scenario of record than the ladder said.

**Whole scenario: FAIL** (raw 27.7, −30 hard UFLS → 0).
- The single unit is islanded for 120 minutes with no generation.
- The 550 MWh battery runs flat, and the 60-second dispatch layer sheds at about minute 92 (UFLS S1/S2).
- **The former fixes the transient but not the two-hour island.** For a single-unit reactor that is an energy question (F1), not an inverter one.

## 5 · Machine time, measured

- Catalogue runs: ~10.8 per minute on 2 cores.
- Grid-forming runs: **~1.4 per minute** at 1/240 s.
- Total for G5: **~19–22 h.**
- Order of the grid-forming runs: 9, 8, 6, 7, 10, 11 halls, so the recommended design comes first. The catalogue follows at 9, 7 and 11 halls.
