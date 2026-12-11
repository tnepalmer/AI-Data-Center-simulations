# AI Data Center / SMR Simulations

**SMR + battery storage microgrids for a 250 MW AI data center — simulated end to end in Python.**

Senior design capstone (ECE 488, Arizona State University, 2026), *Small Modular Reactor Utilization in AI Data Center Microgrids*.
All modeling, simulation, and analysis in this repository: **Thomas Nathan Palmer**.

![Simulation pipeline](deliverables/pipeline_00_all.png)

## The question

AI training clusters swing hundreds of megawatts in seconds. Can a small modular reactor carry that load, and how much fast storage does it take to keep frequency inside limits when something goes wrong: a training surge, grid loss, a cooling failure, black start, or a reactor SCRAM?

## What the model does

| Layer | Tool | What it answers |
|---|---|---|
| Load model | Python (`smr_bess_sim_v13.py`) | Rack-up / tier-down decomposition of a GPU campus into fast IT, slow cooling, and critical tiers. All constants derived and cited (Track A) |
| Steady-state dispatch | pandapower | Minute-by-minute power flow, transformer loading, voltage |
| Transient dynamics | ANDES 1.10.1 | GENROU + TGOV1 reactors; REGCA1/REECA1/REPCA1 storage, plus grid-forming REGF1 inverters; UFLS and protection relays in the loop |
| Scoring | Python | 16 metrics across frequency, voltage, protection, adequacy and economics, giving a PASS / DEGRADED / FAIL verdict per run |
| Independent check | MATLAB / Octave | Hand-coded system-frequency-response anchor that reproduces the ANDES results (`simulation/matlab_anchor/`) |

**Design space:** 3 reactors (NuScale 4×77 MWe, GE BWRX-300, Natrium 345 MWe + thermal storage) × fast layers (flywheel, supercapacitor, none) × 9 commercial BESS products × 8 disturbance scenarios × 2 grid architectures (grid-parallel and fully islanded) × 6 campus sizes (6–11 halls of 31 MW). That comes to **8,370 simulated runs**.

## Headline findings

- **The reactor choice dominates.** For campuses of 6 to 9 halls (the 250 MW reference campus is 8 halls), 96–100% of score variance comes from the reactor, and the storage product chosen explains less than 1%. At 10 and 11 halls the reactor's share drops to about 57–71%.
- **NuScale's multi-module design is the only family with zero-fail configurations** (74 of 1,116 combinations).
- **A reactor trip (S7) is the defining scenario.** BWRX-300 and Natrium fail the prompt-restart case in every pairing. The physics review found the v11 model hid this: the "scrammed" reactor kept producing power through governor droop, and the storage models were electrically inert. The v13 model corrects both (`simulation/v11_physics_review.md`).
- **Controller tuning beats capital.** Retuning one storage plant-controller gain clears the first under-frequency load-shedding stage for all three reactors, a bigger lever than adding megawatts of battery (`simulation/Track A/A4_5_bandwidth_vs_mw.md`).

## Repository layout

```
deliverables/        Final interactive dashboards and the project map (standalone HTML: download and open in a browser)
simulation/          The model. Scripts are flat on purpose: they import each other by module name
  00_INDEX_V13.md    Authoritative file index, results tables, verification status (start here)
  README_V13.md      What v13 corrected relative to v11, and the headline sweep
  smr_bess_sim_v13.py, andes_v13.py, v13_full_pipeline.py   core model
  run_v13_*.py       runnable entry points (sweep, regression, CCT, N-1)
  Track A/  load definition, electrical one-line, fault study, protection
  Track C/  grid-forming inverters, ride-through duration
  Track D/  economics: CAPEX, cost of power, ride-through cost
  Track F/  grid-parallel vs fully islanded (off-grid) comparison
  Track G/  campus sized as a fraction of reactor output, ESS sizing ladders
  Track R/  refinements from the expert-panel review
  matlab_anchor/  independent MATLAB/Octave verification
  Conclusions/    cross-run statistics behind the conclusions
```

## Running it

```bash
cd simulation
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt                     # pins andes==1.10.1, pandapower==3.5.5
python run_v13_regression.py                        # regression suite
python run_v13_full.py                              # full sweep (hours; resumable)
python rebuild_dashboard_v13.py --from-runs         # render the dashboard from run records
```

The 88,000 per-run trace records (`simulation/full/`) are not in this repository because of their size. The sweep regenerates them. The summary results are in `simulation/batch_v13_full_results.csv` and `batch_v13_full_rankings.csv`.

## Scope and honesty notes

- This is a planning-level dynamic study, not a licensing or protection-coordination study. Reactor dynamics are represented by standard governor and machine models with vendor-published ramp rates, not by a reactor kinetics code.
- Scenario event types reflect published AI-cluster behaviour. Their magnitudes are engineering assumptions documented in `simulation/Track A/`.
- S7b (extended outage) is scored on adequacy terms only, so its scores cannot be compared with the transient-scored scenarios.

## Built with

Python · ANDES · pandapower · NumPy · pandas · Matplotlib · Plotly · MATLAB/Octave
