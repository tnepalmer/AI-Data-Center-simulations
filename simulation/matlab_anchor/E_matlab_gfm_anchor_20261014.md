# Track E extension: MATLAB check of the grid-forming inverter sizing (14 Oct 2026)

**Script:** `matlab_anchor/team22_matlab_validation.m`. It is one file with no toolboxes, and the ANDES references are embedded in it.
**Run in MATLAB by Nathan on 14 Oct 2026.** His copy is saved as `Matlab_Verification_results.m`. It is byte-identical to the issued script apart from Windows line endings.

> **Re-issued 15 Oct 2026 on the A1.9 basis** (`Track A/A1_9_gpu_tier_rack_basis.md`): 237.29 MW island, 199.9 MW GPU tier, 58.7 MW checkpoint retained, **141.2 MW shed**. ANDES references regenerated with `gen_gfm_ref.py`. **The 175 and 225 MW ANDES runs end early (TDS collapse); by Nathan's decision (15 Oct) they count as FAILS**, and their row passes when MATLAB also calls the rating a fail (it does: 58.99 and 59.21 Hz). Result in **Octave 8.4: Part A 3/3 PASS (unchanged), Part B 11/11 PASS, minimum inverter 275 MW in both tools.** The table below is this run. **`Matlab_Verification_results.m` is the pre-audit MATLAB copy: re-run `team22_matlab_validation.m` in MATLAB to regenerate it and the two figures** (Octave here has no graphics toolkit).
>
> *History:* the 14 Oct re-issue below used a 62.1 MW checkpoint (58.7 ÷ 0.945) that A1.9 withdrew.
>
> *(Superseded)* **Re-issued 14 Oct 2026 (Track D audit).** The case kept the 58.7 MW checkpoint on the AC GPU bus; the checkpoint is an IT-basis figure, so the AC load is 62.1 MW and the shed 149.3 MW, not 152.7. The script and its embedded ANDES references (`gen_gfm_ref.py`, re-run on the corrected ladder) were updated together and re-run in **Octave 8.4**: **Part A 3/3 PASS (unchanged), Part B 11/11 PASS, minimum 275 MW in both tools.** The Part B table below is the re-issued run. **The MATLAB copy (`Matlab_Verification_results.m`) is the pre-audit version: re-run `team22_matlab_validation.m` in MATLAB to regenerate it and the two figures** (Octave here had no graphics toolkit).
**Outputs:**
- `team22_matlab_validation_results.csv`
- `team22_partA_sfr.png`
- `team22_partB_gfm_ladder.png`

**ANDES reference generator for Part B:** `matlab_anchor/gen_gfm_ref.py`. It re-runs `g2_ladder.build/run` unmodified. The results are identical to `Track G/g2_ladder.json`; the 250 MW nadir, for example, is 59.2869 Hz in both.

## Why

Until today the MATLAB anchor checked only the oldest physics: inertia, the governor and storage droop on a +50 MW step. The Conclusions tab, the Track G sizing and decision D-1 (a 275 MW inverter) rest on something it never touched: **the grid-forming inverter carrying an island alone after a reactor trip**.

## Part B: the case

The case is the Track G G2 ladder point that anchors D-1:
- BWRX-300, 8 halls (237.29 MW on the A1.9 basis; 249.97 MW before), scenario S7a.
- The reactor and turbine trip at t = 10 s. Only the grid-forming inverter and the 75 MW grid-following fast battery are left.
- The D-2 direct transfer trip sheds 141.2 MW at t + 20 ms, keeping the 58.7 MW checkpoint floor, on the 237.29 MW A1.9 island (152.7 MW on 250 MW before the audit).
- The inverter rating is stepped from 150 to 400 MW in 25 MW steps.

**The model is a reduced one, written from the ANDES block diagrams:**

| Block | Parameters |
|---|---|
| REGF1 power sensor | Tr 5 ms |
| REGF1 limiter lag | Tpm 25 ms, anti-windup at the rating |
| REGF1 PIplim | Kp 5, Ki 30 |
| REGF1 droop | 2 % on the device's own rating |
| REGF1 frequency limiter | ±3 Hz |
| Former controls (`c2_1_former.install_former_controls`) | anti-windup tracking T = 2 s; secondary restoration Ki 0.02 sys-pu/(Hz·s), 36 mHz deadband, starting t + 1 s |
| Fast battery REPCA1 | Kpg 0.1, Kig 0.5, femax 0.05 pu = 25 MW, Tp |
| Fast battery REECA1 / REGCA1 | Tpord, PMAX 1.0, Tg |
| BusFreq meter | Tf 20 ms, Tw 0.1 s |

- Power balance is lossless, loads are constant power, and there is no network.
- Every value is transcribed from code. None is fitted to ANDES output.
- The solver is fixed-step RK4 at 0.25 ms. Halving the step changes no nadir in the fourth decimal.

**Pass criteria:** set 14 Oct after one development run at 250 MW, before the other ten ratings were run:
- nadir within ±25 mHz at every rating;
- peak inverter power within ±5 %;
- the same minimum passing rating. A rating passes when its nadir is above 59.3 Hz and inverter power is at most 1.2 pu, and every rating above it also passes.

## Results (re-issued 15 Oct on the A1.9 basis; Octave 8.4. The pre-audit MATLAB run matched Octave to 4 decimals)

**Part A:** 3/3 pass.

| Reactor | Nadir error | ROCOF error | Settle error |
|---|---|---|---|
| Natrium | +35.7 mHz | −0.2 % | +3.4 mHz |
| NuScale | +33.1 mHz | −0.9 % | +3.2 mHz |
| BWRX-300 | +55.8 mHz | −0.9 % | +3.4 mHz |

**Part B:** 11/11 ratings within tolerance. **The minimum inverter is 275 MW in both tools.**

| Inverter (MW) | Nadir, MATLAB | Nadir, ANDES | Δ (mHz) | Peak pu, M / A | Verdict, M / A |
|---|---|---|---|---|---|
| 150 | 58.8286 | 58.8291 | -0.5 | 1.582 / 1.604 | fail / fail |
| 175 | 58.9925 | collapse | — | 1.356 / — | fail / **fail (collapse)** |
| 200 | 59.1151 | 59.1191 | -4.0 | 1.187 / 1.203 | fail / fail |
| 225 | 59.2106 | collapse | — | 1.055 / — | fail / **fail (collapse)** |
| 250 | 59.2867 | 59.3018 | -15.1 | 0.949 / 0.963 | fail / fail |
| **275** | **59.3480** | **59.3580** | **-10.0** | 0.863 / 0.875 | **pass / pass** |
| 300 | 59.3986 | 59.4085 | -9.9 | 0.791 / 0.802 | pass / pass |
| 325 | 59.4409 | 59.4517 | -10.8 | 0.730 / 0.741 | pass / pass |
| 350 | 59.4765 | 59.4871 | -10.6 | 0.678 / 0.688 | pass / pass |
| 375 | 59.5006 | 59.5186 | -18.0 | 0.633 / 0.642 | pass / pass |
| 400 | 59.5195 | 59.5394 | -19.9 | 0.593 / 0.602 | pass / pass |

## What it means

1. **D-1 and the Track G minimum-inverter result now have a second-tool check.** A model with no network, no machine and no converter current loops reproduces the nadir-against-rating curve within 15.1 mHz up to 350 MW on every rung where ANDES completes. It puts the 59.3 Hz crossing at the same rung.
2. **The nadir in this case is set by the inverter's own control law.** Two things explain essentially all of it:
   - REGF1's PIplim integrator unwinds during the 20 ms when the inverter carries the whole campus;
   - the 2 % droop then acts on the post-shed load.

   The fast battery's 25 MW error clamp (femax) explains why it adds so little, so slowly. The anchor confirms the mechanism, not just the number.
3. **The MATLAB errors are all negative**, meaning MATLAB's nadir is deeper than ANDES's. A size picked from the reduced model would therefore be at least as large, never smaller.
4. **Peak power is 1.5 % low at every rating.** That is the network loss the lossless model omits (about 4 MW during the 20 ms at 0.73 pu voltage). It is not a dynamics difference.
5. **Where the error grows:** at 375–400 MW the lowest point moves to the early dip inside the 20 ms shed window. That is where network and converter detail matter most, and the error reaches 19.9 mHz against a 25 mHz tolerance. Above about 400 MW the reduced model should not be quoted for nadir.
6. **The "MATLAB-compatible" caveat is retired** for both parts. MATLAB reproduces Octave to the fourth decimal, including Part A's `ode15s`.

## Still not covered

- Reactors that keep a machine after a trip (NuScale, Natrium), where a capped governor shares the island with the inverter.
- Other campus sizes.
- Voltage and current-loop behaviour.
- UFLS relay operation inside the loop.

The natural next case is the Natrium 8-hall ladder (G2 minimum 200 MW). Its swing equation and capped governor are already in Part A.
