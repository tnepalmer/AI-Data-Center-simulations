# Team 22 MATLAB verification, version 2 (Nov 2026)

This is an independent MATLAB check of the ANDES results that the inverter sizing and the scram findings rest on. It replaces the single-file `../team22_matlab_validation.m`. That file is kept as a record, but its embedded ANDES numbers came before the Final Processes and Track R physics (fingerprint `aee83053b6`).

## Run it

Open MATLAB in this folder and run:

```matlab
res = run_team22_verification;                         % everything
res = run_team22_verification('Ladders', {'bwrx300_8','nuscale_8'});   % a subset
```

- It needs base MATLAB R2016b or newer and no toolboxes. It also runs in GNU Octave 8.
- It prints a report and writes `results/team22_verification_results.csv` plus three PNGs.
- Run time is a few minutes in MATLAB and about 15 min in Octave.

## Files

| File | What it is |
|---|---|
| `run_team22_verification.m` | Driver. It runs the staleness guard, Part A and Part B, then the report, CSV and figures. The pass criteria are in its header. |
| `t22_params.m` | Every model input, transcribed by hand from the v13 code, with each source named. |
| `t22_check_inputs.m` | Compares that transcription with the inputs exported from the live model. |
| `t22_live_fingerprint.m` | Asks Python for `v13_full_pipeline.physics_fingerprint()`. You can also pass `'ExpectedFingerprint'` instead. |
| `t22_case_ladder.m`, `t22_case_partA.m`, `t22_machine.m`, `t22_storage.m` | Case builders. They mirror `g2_ladder.build` and the A6.0-c step case. |
| `t22_simulate.m` | The reduced island model, solved with fixed-step RK4 and one column per case. |
| `t22_metrics_A.m`, `t22_min_rating.m`, `t22_write_csv.m`, `t22_figures.m` | Helpers. |
| `andes_reference.json` | The ANDES references, the fingerprint they were made on, and the model inputs. |
| `gen_matlab_refs.py` | Regenerates `andes_reference.json` from Current V13. |

## When the model changes

The staleness guard catches two problems:

1. **A reference made on other physics.** The JSON's fingerprint differs from the live one, and the verdict becomes STALE.
2. **A transcription that no longer matches the code.** Any input in `t22_params.m` that differs from the exported value is listed by name, and the verdict also becomes STALE.

To fix either one:

```
cd "Current V13"
python matlab_anchor/team22_matlab_verification/gen_matlab_refs.py
    # optional: RERUN=bwrx300:11,nuscale:11 re-runs whole ladders on the current code
```

Then update `t22_params.m` if the guard listed any differences, and re-run the driver.

## The model in one paragraph

The model has one island frequency.

- The reactor machines use a classical swing equation (GENROU M and D on the machine base) with TGOV1N. The turbine limit follows the R-3 headroom staircase, and the D1 secondary loop runs at the ladder's per-step gain.
- The grid-forming inverter is modelled as REGF1: power sensor, limiter lag, power-limit PI, device-base droop, and the ±3 Hz limiter. It also has the `c2_1_former` anti-windup tracking and restoration.
- The fast battery is modelled as REPCA1, then REECA1, then REGCA1, including the 25 MW error clamp.
- Each voltage source connects to the MV junction through its own reactance: transient reactance plus GSU plus main transformer for a machine, and xf plus tie plus L_ESS for the inverter.
- Losses come from the line resistances and the load reactive power.
- Before the grid tie opens, the grid supplies the losses. After it opens, the island does.
- Frequency is measured by a BusFreq meter on the GPU-bus angle.
- Loads are constant power and V = 1 pu.
- No ANDES output is used as an input.
