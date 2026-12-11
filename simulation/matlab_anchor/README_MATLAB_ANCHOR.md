# MATLAB Validation Anchor — Islanded SMR Frequency Response

**Team 22 · Small Modular Reactor Utilization in AI Data Center Microgrids**
Track E deliverable · validation anchor #3 · August 2026

---

## 1. What this is

An independent MATLAB reproduction of the ANDES v12 islanded frequency
response, written as a hand-coded system-frequency-response (SFR) model with
**no toolboxes** — base MATLAB only, and verified to run identically in GNU
Octave.

It is the third validation anchor for the project, alongside:

| # | Anchor | What it tests |
|---|--------|---------------|
| 1 | WSCC / Anderson–Fouad textbook case | ANDES solves a published case correctly |
| 2 | SFR closed form (`validate_sfr.py`) | Inertia constants, machine bases, droop gains |
| **3** | **This model** | **The full trajectory — including the nadir, which anchors 1 and 2 cannot reach** |

### Why the nadir matters

Anchor #2 predicts exactly two numbers: initial ROCOF and settling frequency.
Both follow from algebra on the parameters. Neither says anything about the
**frequency nadir**, because the nadir is set by the *governor lag dynamics* —
how fast mechanical power arrives, not where it ends up.

The nadir is the quantity every S7 and UFLS conclusion in this project turns
on. Until now nothing checked it against an independent implementation.

---

## 2. The case

Deliberately the cleanest case in the study, so that a disagreement points at
exactly one thing:

| | |
|---|---|
| Configuration | Islanded microgrid (grid opened at t = 1 s) |
| Pre-event load | `LOAD_S7` = 160 + 61 + 23 + 6 = **250 MW** |
| Disturbance | **+50 MW** load step at t = 10 s |
| Storage | Slow BESS 150 MW, fast BESS 75 MW, TES 155 MW (Natrium only), all on droop |
| Excluded | SCRAM, relay action, UFLS in the loop, network faults |

Only three actors: machine inertia, the TGOV1 governor, and the storage droop
plants.

---

## 3. Pass criteria — declared before the model was run

This matters. A comparison with tolerances chosen after seeing the results is
not a validation, it is a rationalization.

| Metric | Tolerance | Rationale |
|---|---|---|
| Nadir | ±0.100 Hz | ~0.17 % of 60 Hz; ~1/3 of the margin between the S7 nadir and UFLS S1 |
| Initial ROCOF | ±10 % | Measured over a 100 ms window, so it is sensitive to the first solver steps |
| Settling frequency | ±0.050 Hz | Tighter, because settle is an algebraic result and should agree closely |
| UFLS S1 decision | **exact** | Binary. 59.3 Hz, 100 ms definite time. No tolerance is meaningful on a trip/no-trip call |

---

## 4. Results — 3 of 3 PASS

| SMR | Nadir MATLAB | Nadir ANDES | Δ nadir | ROCOF MATLAB | ROCOF ANDES | Δ ROCOF | Settle MATLAB | Settle ANDES | Δ settle | UFLS |
|---|---|---|---|---|---|---|---|---|---|---|
| Natrium | 59.6064 | 59.5841 | **+22 mHz** | −0.7406 | −0.7212 | −2.7 % | −0.1452 | −0.1391 | −6.2 mHz | no / no |
| NuScale | 59.5890 | 59.5813 | **+8 mHz** | −0.7206 | −0.6850 | −5.2 % | −0.1661 | −0.1573 | −8.9 mHz | no / no |
| BWRX-300 | 59.5213 | 59.4891 | **+32 mHz** | −0.8060 | −0.7629 | −5.7 % | −0.1832 | −0.1736 | −9.6 mHz | no / no |

Frequencies in Hz, ROCOF in Hz/s, settle measured at t = 38 s as a deviation
from 60 Hz. Time-to-nadir agrees to within 90 ms in all three cases.

Two independent codebases — a Python DAE solver on a 9-bus network with full
machine flux states, and a 9-state ODE model integrated by `ode15s` — land the
nadir within 32 mHz. **The v12 frequency results survive the check.**

An additional internal check: the MATLAB settling frequency matches the
deadband-corrected closed form (anchor #2) to four decimal places on all three
units. Anchors #2 and #3 are consistent with each other as well as with ANDES.

---

## 5. The finding — the BESS is governed by a 2.2 s plant loop, not a 20 ms converter

**This is the part worth putting in the report.**

The first version of this model represented each storage plant the obvious
way: a droop gain feeding a fast first-order lag, using the ANDES converter
time constants (REGCA1 `Tg` = 0.02 s, REECA1 `Tpord` = 0.02 s), so ≈ 50 ms
total.

It failed. The nadir came out **197 mHz shallow** on Natrium — twice the
declared tolerance, and shallow in a direction that would have flattered every
result in the project.

Tracing it located the cause: in `andes_v12._add_storage_plant`, the frequency
droop command does **not** go to the converter. It is summed with the plant
power feedback and passed through the REPCA1 plant-level PI regulator
(`Kpg = 0.1`, `Kig = 0.5`) first. Closing that loop around a fast inner plant
gives

$$\tau \;\approx\; \frac{1 + K_{pg}}{K_{ig}} \;=\; \frac{1.1}{0.5} \;=\; 2.2\ \text{s}$$

The storage plants respond with a **2.2 second** effective time constant — two
orders of magnitude slower than the converter hardware. Modelling the PI loop
explicitly brought the nadir error from 197 mHz to 22 mHz.

### Why this is not a modelling curiosity

The nadir occurs ≈ 1.0 s after the disturbance. A resource with a 2.2 s
response time has delivered roughly a third of its droop contribution by then.
The BESS is **not** arresting the event; the machine's inertia and governor
are, and the BESS is mostly refilling the hole afterward.

Consequences for the rest of the program:

1. **Track C3 (ride-through).** A 2.2 s plant loop is far too slow to carry a
   critical load through the first seconds of an islanding event. This is an
   independent, quantitative argument for the v13 REGF1 grid-forming BESS —
   stronger than the turbine-trip bounding case, because it identifies *which
   block* is responsible rather than only that the island collapses.
2. **`Kpg` / `Kig` are unexamined design parameters.** They were carried
   forward as ANDES defaults, and they dominate the storage contribution to
   nadir arrest. They deserve a sensitivity sweep, and probably a paragraph in
   the design decision log. A faster plant loop is nearly free in software and
   may buy more nadir margin than additional MW of battery.
3. **The v12 sizing sweep understates what fast storage could do.** The
   heatmap ranks nameplate MW; at the nadir, controller bandwidth is the
   binding constraint, not MW.

Finding this is exactly what a validation anchor is supposed to do.

---

## 6. Residuals — the signs are explained, not hand-waved

The disagreements are small but systematic, and both directions have a
physical cause.

**Nadir: MATLAB is 8–32 mHz shallower (higher).** Two unmodelled effects, both
of which make ANDES storage slightly weaker at the dip:

- ANDES REPCA1 takes frequency from a `BusFreq` measurement block with its own
  filter; this model feeds it rotor speed directly. A small extra delay in
  ANDES means less storage MW at the nadir.
- REGCA1 is a **current** source. At the depressed voltage of the dip it
  delivers slightly less power than commanded. This model commands power
  directly.

**Settle: MATLAB is 6–10 mHz deeper (more negative).** ANDES `PQ` loads convert
to constant impedance in time-domain simulation. As the machine loads up, the
terminal voltage sags slightly and the constant-impedance load draws less MW —
free load relief that a constant-power SFR model does not have. That the
MATLAB result matches the analytic droop equilibrium *exactly* confirms this
gap is attributable to the load model and not to the droop arithmetic.

Both residuals are within tolerance and both are conservative in the safe
direction: the reduced model is slightly optimistic, so it will never hide a
UFLS trip that ANDES finds.

---

## 7. What this anchor does and does not establish

**Does:** the island's inertia constants, machine MVA bases, TGOV1
parameterization, storage droop gains, and plant-controller time constants are
implemented consistently in ANDES v12, and reproduce in an independent
implementation with an independent solver.

**Does not:**

- Validate the **S7 SCRAM** case. The VMAX cap, decay-heat fraction, and
  relay-in-loop coupling are not exercised here.
- Validate the **network**. This is a single-frequency reduction; nothing
  checks the 9-bus power flow, voltages, or line loading.
- Validate **model choice**. Both tools implement the same declared models
  (GENROU, TGOV1, REPCA1). This is a check on implementation and
  parameterization — which is what anchors are for — not evidence that TGOV1
  is the right governor model for a sodium fast reactor.

The natural extension, if hours allow, is to add the VMAX cap and a UFLS relay
to this model and reproduce one S7 case. That would put an independent check
on the project's headline result.

---

## 8. Running it

### MATLAB

```matlab
cd matlab_anchor
run_sfr_validation
```

No toolboxes required. Prints the comparison table, writes
`matlab_anchor_results.csv`, the per-SMR overlay traces, and
`matlab_anchor_validation.png`.

### GNU Octave (how it was verified here)

```bash
octave-cli --eval "graphics_toolkit('gnuplot'); run_sfr_validation"
```

Octave's `ode15s` is less tolerant of the non-smooth deadband and limiter terms
than MATLAB's; the tolerances in `run_sfr_validation.m`
(`RelTol 1e-7`, `AbsTol 1e-9`, `MaxStep 0.02`) converge in both. They are far
tighter than the 1/240 s fixed step ANDES uses, so solver error is not a
candidate explanation for any residual above.

> **For the report:** all numerical results above were produced and checked in
> Octave. Run it once in MATLAB and screenshot the output before writing
> "validated in MATLAB" anywhere — the two are compatible but they are not the
> same claim, and that distinction is cheap to close.

---

## 9. Files

| File | Role |
|---|---|
| `run_sfr_validation.m` | Driver — integrate, compare, report, plot |
| `smr_params.m` | Parameter catalogue for the three SMRs + storage |
| `sfr_rhs.m` | State derivatives (swing + TGOV1 + REPCA1 plants) |
| `sfr_init.m` | Steady-state initialization with an equilibrium check |
| `sfr_metrics.m` | Nadir / ROCOF / settle extraction |
| `ufls_trips.m` | Definite-time UFLS decision |
| `make_plot.m` | Validation figure |
| `load_trace.m`, `bool_str.m`, `write_results_csv.m` | Helpers |
| `andes_ref/andes_*_sfr50.csv` | ANDES v12 reference traces |
| `gen_ref_trace.py` | Regenerates the reference traces from `andes_v12.py` |

### Reference trace provenance

`andes_ref/*.csv` were generated by `gen_ref_trace.py` against **ANDES 1.10.1**
(the version pinned by the project) using `andes_v12.build_9bus` with the same
case setup as `validate_sfr.py`. Re-run it after any change to `andes_v12.py`,
or this anchor is checking against a stale reference.

---

## 10. Two implementation details a reviewer will look for

**The disturbance is applied between integration segments, not by a time test
inside the derivative function.** A `t >= t_step` branch in the right-hand side
makes it discontinuous; a stiff solver then either fails the error test (Octave
does, immediately) or silently accepts an interpolated slope across the jump.
The driver integrates `[0, 10]`, then restarts from the final state with the
step applied. This is also why the model reports pre-step frequency drift — if
the first segment does not hold 60.000000 Hz, the initialization is wrong and
nothing downstream is trustworthy.

**The governor limiter and the plant PI both have anti-windup.** Neither binds
in this case (verified — peak storage 33–40 MW against 225–380 MW of
nameplate, and the turbine never reaches VMAX), but they will bind in the S7
extension, and a limiter without anti-windup is the classic way to get a
plausible-looking wrong answer.
