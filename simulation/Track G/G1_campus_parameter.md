# G1 — Campus size is a parameter (5 Oct 2026)

**Track G, sub-step G1. Closed against its exit criterion.**
Exit: `n_halls` threads through every layer; **8 halls reproduces the sweep of record exactly**; new regression check `campus_scale_identity`; suite green.

## 1 · What was built

One module, `campus_scale.py`, holds campus size in whole **halls** (A1.2 block: 176 racks, 24.99 MW GPU, 31.25 MW facility). Set with the `CAMPUS_HALLS` environment variable (spawned sweep workers inherit it) or `campus_scale.set_halls(n)`. Default 8.

**Design choice: scale at the boundary, not in the constants.** Every scenario builder, every Track A load constant and every regression guard stays written at the 8-hall basis. Campus size enters in four places only:

| # | Where | What scales | File |
|---|---|---|---|
| 1 | `run_scenario` entry — the one choke point every run passes | every MW quantity in the scenario: load / GPU / cooling / network / BOP series, `gpu_full_mw`, `fast_noise_std`, every `dyn_events` `*_mw` | `campus_scale.scale_scenario` |
| 2 | runtime tier derivations from GPU MW | network base (per-GPU, A3-b), cooling floor, BOP default | `smr_bess_sim_v13` |
| 3 | per-hall electrical assets | ANDES `L_Cool`, `L_Net`, `L_GPU`, `L_BOP` impedance ÷K (K banks in parallel); pandapower T4–T7 MVA ×K and their MV feeders ÷K | `andes_v13`, `smr_bess_sim_v13` |
| 4 | campus-referenced constants | S7b held-fabric (18.4 MW) and full-campus (250 MW); the 20 MW ramp-error denominator | `smr_bess_sim_v13` |
| — | ANDES result cache | key gains the campus tag (`h10`) **only off the basis**, so every published entry is still a hit at 8 | `v13_full_pipeline` |

**Deliberately not scaled:** the reactor (published 300 / 308 / 345 MWe, never adjusted), its step-up and the 138 kV substation (T1, T2, `L_SMR`, `L_MV`, `L_Grid`), the Natrium TES tap, the ESS tie and storage ratings (G2 solves for those), and everything already a fraction of load (UFLS blocks, the A4-c-3 shed, which is computed from the load it is handed).

**Why linear scaling is right:** A1.2 builds the campus rack-up, every tier is per-rack or per-GPU (A3-b), and diversity is 1.00 (A1.2-a), so facility load is proportional to halls. The only non-linear terms — the 1.0 MW cooling floor and scenario clip bounds — are scaled with everything else. Load noise is scaled linearly too (`fast_noise_std`), consistent with the phase-locked collective behaviour behind A1.2-a; a √K diversity reading would be the alternative and is recorded, not adopted.

## 2 · Identity at 8 halls — proved three ways

| Test | Result |
|---|---|
| **Structural** — G1 modules vs the pre-G1 backups (`Track G/pre_G1_backup/`) | 8/8 scenarios returned as the same object; **21/21** pandapower tables equal (3 reactors × 7 tables); **624/624** ANDES device parameters equal (3 reactors × 2 load sets × 5 models) |
| **Runs, G1 vs pre-G1** — 3 reactors (combos 1, 28, 55) × all 8 scenarios, each with a **fresh, empty ANDES cache** so the transient really runs | **24/24 run records identical** field for field (a repeat batch of 10 also 10/10) |
| **Runs vs the stored sweep of record** | Same 24: every score, verdict and data field identical. The only differences are bookkeeping that a fresh cache must produce — `andes_relay.reproduces_cache`, and on S2 two relay-dict fields from the older record format — plus the architecture / F-11 stamps that the sweep driver and `f11_rescore` add after the run |

## 3 · Scaling, sanity-checked (NuScale, combo 1)

| | 6 halls | **8 halls** | 10 halls |
|---|---|---|---|
| peak facility load, S7a (MW) | 194.6 | **259.5** | 324.3 |
| network tier at t = 0 (MW) | 12.84 | **17.12** | 21.40 |
| S1 ANDES frequency band (Hz) | 59.58–60.25 | **59.44–60.32** | 59.29–60.41, **UFLS stage 1 trips** |
| S1 verdict | PASS | **DEGRADED** | FAIL |

Loads move by exactly ×0.75 / ×1.25. The S1 result is what Track G exists to find: the same reactor and storage take a 37.5 %-of-capacity training swing at 10 halls that is 25 % larger, and stage 1 picks up.

**Two things found here that G2 must handle — recorded now, not fixed in G1:**
1. **S7a is not a storage test as built.** The A4-c-3 shed is sized to the *rated* deficit, `L − 231` for NuScale, and fires within the transient. At 10 halls it sheds ~81 MW against a ~78 MW instantaneous loss and the island *over*-frequencies (60.52 Hz); at 6 halls there is no deficit, no shed, and the storage alone carries the module trip (nadir 59.45 Hz — **deeper** than at 8 halls). So the prediction's "cliff" shows up as a *change of mechanism*, not a drop in storage need. G2's inverter criterion must be measured with the shed as designed, and the report must say which mechanism carried each point.
2. **Above-rating points need storage before the trip.** At 10 halls NuScale's pre-trip island (324 MW) exceeds the reactor (308 MW); the ANDES initial dispatch puts the excess on the reactor's PV set-point. G2 must put the excess on storage for the above-rating points (G-7), or those two points are not physical.

## 4 · Regression suite — 26 / 26, 0 FAIL, 0 LEAK, one process

New check **`campus_scale_identity`** (26th). Asserts the 8-hall basis is untouched; at 10 halls every scenario MW is exactly ×1.25, the four per-hall ANDES branches exactly ÷1.25 with every other branch untouched, T4–T7 ×1.25 and T1–T3 not, the four per-hall feeders ÷1.25 and the ESS tie not, the network tier scales per GPU, the cache key carries `h10` off the basis and nothing on it, and returning to 8 restores the network exactly.

**Falsified four ways** (each defect injected into a copy, check run alone): dyn events not scaled → FAIL; ANDES branches not scaled → FAIL; cache tag removed → FAIL; T6 not scaled → FAIL.

The leak detector now also watches campus size, so a check that leaves the campus at 10 halls is reported and restored.

**Environment and one caveat, stated:** Linux cloud container, CPython 3.13.16, ANDES 1.10.1, pandapower 3.5.5, numpy 2.4.6, scipy 1.16.3. That container held only the 24 stored records needed for the identity runs, so `metric_budgets`, `tie_credit_arch` and `relay_events_charged` asserted over **24 records, not 648**. G1 changes no metric term at 8 halls (proved above), so this does not weaken the result; a full-store run on Windows is the cleaner evidence and should be the next suite run. Log: `Track G/logs/regression_v13_20261005_g1.log`.

## 5 · Files

Changed: `smr_bess_sim_v13.py`, `andes_v13.py`, `v13_full_pipeline.py`, `run_v13_regression.py`. New: `campus_scale.py`, `g1_identity.py` (structural part; the run comparison is `Track G/g1_dump.py` + `g1_cmp.py`). Pre-G1 copies: `Track G/pre_G1_backup/`. Every change is marked `G1` in the source.

**G2 is next:** the minimum-storage solver, with the two items in §3 in its scope.
