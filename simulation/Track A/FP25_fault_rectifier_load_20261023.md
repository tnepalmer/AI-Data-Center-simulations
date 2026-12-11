# FP-25: the fault study on the rectifier load (23 Oct 2026)

**Status:** done. The critical clearing time (CCT) on the sweep's own load model is now established up to the limits the model can resolve, and each solver stop is classified.

- **Script:** `Current V13/fp25_cct.py`. It is a study driver only: the model and the physics fingerprint are unchanged.
- **Outputs:** in `Track A/FP25/`:
  - `fp25_cct.csv` (122 runs)
  - `fp25_summary.json`
  - `fp25_overvoltage.json` (21 runs)
- **Environment:** ANDES 1.10.1 in Claude's workspace. The PC runs **ANDES 2.0.0** (confirmed from `andes.__version__` in the FP-7 log). Every fault case that solves on both versions gives the same nadir to 1 mHz. Examples:

  | Case | Nadir (Hz) |
  |---|---|
  | NuScale, real, 9 cycles | 59.625 |
  | Natrium, placeholder, 18 cycles | 59.241 |
  | BWRX-300, real, 24 cycles | 58.856 |

## 1 · Why fp7_studies.py's CCT on this load could not be quoted

FP-12 moved the fault study from constant impedance to the rectifier load (PQR). After that, several islanded cases stopped with "TDS did not converge", and `fp7_studies.py` counts every stop as UNSTABLE.

## 2 · Diagnosis

The worst case was Natrium on the real bank at 6 cycles. It stops at the clearing instant, t = 5.10 s, and is stable at 3 cycles.

- **Where the solver fails.** The largest algebraic mismatches at the stop are the angle equations of bus 8 (GPU) and bus 11 (the fast-layer plant).
- **What fixes it.** With storage dynamics off, the case solves.
- **What does not fix it:**
  - a 1/960 s step
  - honest Newton
  - 50 iterations
  - restoring algebraic variables at clearing (ANDES `Fault.config.restore` = 0)
  - restoring bus voltages only (`Fault.config.mode` = 3)
  - a ramped clearing through a switched shunt
  - REGCA1 low-voltage power logic off
  - REGCA1 high-voltage limit off
  - REECA1 Thld or Thld2 holds
- **The cause.** REECA1's voltage-dip logic (Vdip 0.8 / Vup 1.2). Its dip flag is a hard switch inside the algebraic equations (Iqinj = Iqv·Volt_dip + …). When the voltage jumps back through 0.8 pu at clearance, the Newton iteration flips the flag back and forth. With the dip logic off (Vdip = 0) the case solves, holding 59.755 Hz.
- **The later stops (24–36 cycles)** come 0.65–1.6 s after clearing, with every bus at 1.12–1.20 pu.
  - At the stop, bus 11 is at 1.2001 pu and the largest mismatch is REGCA1's high-voltage gain (`HVG_y`).
  - So the solver chatters at the converters' 1.2 pu thresholds (REGCA1 Volim and REECA1 Vup).
  - The island itself is not running away: frequency is 59.3–61.1 Hz, and stable cases swing to 61.6 Hz and recover.

## 3 · Method

Each case is a combination of configuration of record × real or placeholder network × 3–36 cycles, islanded. It runs:
- **dip_on:** the model as published.
- **dip_off:** REECA1 Vdip = 0.
- **dip_on at 1/480 s:** only when dip_on fails.

Verdicts:
- **STABLE:** a run solves and meets fp7's criteria (frequency within 1 Hz of 60 in the last 3 s; bus 4 above 0.90 pu within 1 s of clearing).
- **UNSTABLE:** a run solves and fails those criteria, or the island runs away before a stop after clearing (more than 2 Hz off 60, or bus 4 below 0.5 pu).
- **UNRESOLVED:** otherwise, with the reason recorded.

Where both forms solve (31 cases), dip_on minus dip_off nadir is median 6 mHz and at most 33 mHz.

## 4 · Results (islanded, cycles)

| Configuration | Real bank: last stable | Unresolved beyond | Placeholder: last stable | Unresolved beyond | No UFLS stage 1 up to |
|---|---|---|---|---|---|
| NuScale | 24 | 30, 36 | 18 | 24–36 | 15 |
| Natrium | ≥ 36 | — | 18 | 24–36 | 15 |
| BWRX-300 | 24 | 30, 36 | 18 | 24–36 | 15 (12 on the placeholder) |

- **No case is UNSTABLE.** Every unresolved case stops at the converters' 1.2 pu thresholds, or while the fault is still on (dip_off).
- **Natrium on the real bank at 6 cycles** solves only with dip_off: 59.755 Hz, consistent with 3 and 9 cycles.
- **Real bank on constant impedance (FP-7) for comparison:** UFLS-free only to 9 cycles. The rectifier load widens it to 15.

## 5 · The new limit: post-clearing overvoltage (real bank, dip_on)

Cause: the AVR (SEXS) drives field forcing during the fault, and the voltage overshoots when the fault clears.

**Peak on the GPU bus (bus 8), in pu, and time above 1.10 pu:**

| Cycles | NuScale | BWRX-300 | Natrium |
|---|---|---|---|
| 3 | 1.078 | 1.079 | 1.232 spike (25 ms) |
| 6 | 1.061 | 1.061 | not solved with dip_on |
| 9 | 1.074 | 1.073 | 1.225 spike |
| 12 | **1.097** | 1.097 | 1.223 spike |
| 15 | 1.119, **0.95 s > 1.10** | 1.119, 0.96 s | spike only (0.033 s > 1.10) |
| 18 | 1.140, 1.31 s | 1.140, 1.31 s | 1.225, 0.92 s > 1.10 |
| 24 | 1.178, 1.68 s | 1.179, 1.68 s | 1.232, 1.47 s |

**ITIC (CBEMA) overvoltage envelope:** up to 120 % for 0.5 s, then 110 %.
- NuScale and BWRX-300 stay inside it up to 12 cycles and leave it at 15.
- Natrium, apart from the spike, stays inside it up to 15 cycles.

**Natrium's spike.** After every clearing, Natrium shows a 25 ms spike to 1.22–1.23 pu on the GPU bus. It is reactive current injected during the dip that outlasts the fault: Natrium carries the largest fast layer, 66.5 MW, and it sits on bus 8. It is marginally outside ITIC's 120 % band. Its magnitude depends on how the vendor's converter releases Iq after clearance, so it joins the existing EMT requirement.

## 6 · What it means

- **Order of the islanded limits on the design network, on the sweep's load model:**
  1. GPU-bus overvoltage at about 12–15 cycles
  2. UFLS stage 1 at about 15–18 cycles
  3. stability at 24 cycles or more
- **On constant impedance (FP-7), UFLS bound first, at 9 cycles.**
- **The ≤ 9-cycle primary-protection requirement stands.** It holds on both load models, now with about 3 cycles of margin to the overvoltage limit. Standard 34.5 kV relaying plus breaker time is 5–8 cycles.
- **New design input for the protection engineer:** post-fault temporary overvoltage. It sets the coordination of generator excitation field forcing and limiting, overvoltage elements (ANSI 59), and the GPU power supplies' overvoltage tolerance.
- **The grid-forming inverter case (BWRX-300 islanded on REGF1L) stays as FP-7 left it:** outside what the generic model can represent; EMT on the vendor's model.
- **Exit criteria:**

  | Criterion | Status |
  |---|---|
  | Solve made robust | partly. dip_off solves the clearing-instant case. Stops at the 1.2 pu thresholds remain, but lie beyond the overvoltage and UFLS limits |
  | CCT repeated | yes |
  | Stops shown numerical or physical | numerical; none showed runaway |
  | ANDES version confirmed | yes, PC on 2.0.0 |
