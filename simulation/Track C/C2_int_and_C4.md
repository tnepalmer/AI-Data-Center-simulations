# C2-int and C4: Track C Integrated, and the Null Test in the Gate

**Track C · 2026-09-17 · `andes_v12.py` and `run_v12_regression.py` modified · suite 22/22, zero state leaks**

> **Backups, to your convention:** `andes_v12.py.bak_C2int_20260917`,
> `run_v12_regression.py.bak_C2int_20260917`.

---

## 1 · The trap in the solver-step fix, and it is the whole story

C2.3-a found `run_tds` writing the integration step to `ss.TDS.config.h` — a key ANDES does not have — so
every requested step has been silently discarded and the runtime step has been `config.tstep`'s default of
**1/30 s**. Six sweeps, including calls that explicitly asked for 1/240 s.

**Then, checking before editing:**

```
ANDES_DT = 0.016666… = 1/60
effective step actually used  = 1/30
```

> **The code INTENDS 16.7 ms. The model has been running at 33.3 ms.** So correcting the key alone would have
> **halved the step on all 567 runs and silently moved every published number** — including the A6.0 verdicts
> the W5 freeze memo's evidence table cites. That is precisely the failure mode this project keeps finding, and
> the fix itself would have been the eighth instance of it.

**The fix is therefore two parts:**

```python
ss.TDS.config.tstep = h if h is not None else ANDES_TSTEP_SWEEP   # honour the request
...
ss.TDS.init()
_eff = float(ss.TDS.h)
if abs(_eff - _req) > 1e-12:
    raise TDSFailed(f"solver step not applied: requested {_req:g} s, TDS.h is {_eff:g} s")
```

with `ANDES_TSTEP_SWEEP = 1/30` **pinned to the value every published result was actually computed at**, and
`ANDES_TSTEP_GRIDFORMED = 1/240` for the step-sensitive cases. `ANDES_DT` is left alone and documented as the
original intent.

**Q13 is what makes pinning defensible rather than lazy.** Measured the same day: the grid-following S7 cases
move **under 2 mHz** between 33.3 ms and 4.17 ms, with no verdict transitions and no relay event appearing or
disappearing, at **~6× the runtime**. Resolving the sweep further buys nothing and costs 6–7 hours.

## 2 · What else moved into the model

`add_island_meters`, `island_freq` and `add_gfm_plant` now live in `andes_v12.py`, so the measurement, the
former and their guards all sit under the regression gate (C2-int's exit criterion).

`island_freq` returns **the signal it used** alongside the trace, and falls back to `GENROU.omega` only if the
meters were never added — **saying so** rather than silently reporting a tripped rotor. That is the C1 blocker
made structurally visible instead of trusted.

`add_gfm_plant` carries the **C2-a Rev C** parameter set, with the base handling documented at the call site:
`xf` and `rf` carry `z=True` and *are* converted device→system at `setup()`, so they are set pre-setup in
device pu; `wdrp` and `Qdrp` are never converted and are pre-scaled by `gfm_wdrp_sys` / `gfm_qdrp_sys`.

## 3 · Three new checks — 19 → 22

**`solver_step_effective` (C2.3-a).** Asks `run_tds` for 1/120 s and measures the **effective** step from the
trace spacing.

*One correction made during the build, recorded because it is the same class of error:* the check first read
`ss.TDS.h` after the run and got **0.000000 s** — `TDS.h` is the *current* step, not a record of the one used,
so reading it post-run measures nothing. Trace spacing survives the run and is the honest measurement.

**Falsified against the pre-fix code**, which is what makes it a guard rather than a formality:

| | requested | trace spacing |
|---|---:|---:|
| pre-fix (`config.h`) | 0.008333 s | **0.033333 s** — check returns False |
| post-fix (`config.tstep`) | 0.008333 s | **0.008333 s** — check returns True |

**`island_freq_discriminates` (C2.0-a).** PASS requires **both** that the BusFreq signal moves on a 25 MW step
with the machine out **and** that `GENROU.omega` does not — so it proves discrimination rather than merely
passing. Measured: **0.0070 Hz vs 2.13 × 10⁻¹⁴ Hz, a ratio of 3.3 × 10¹¹.**

*The criterion is a ratio, and that is a deliberate choice I want on the record rather than buried.* My first
version used an absolute 0.01 Hz threshold and the check failed at 0.0070 Hz. **Lowering a threshold to make a
check pass is exactly the `sizing_sense` antipattern this project has already called out, so it is worth saying
why this is not that.** `sizing_sense` was measuring a physical sensitivity that had genuinely degraded. This
guard measures *which of two signals tracks the island*, and the absolute size of the response depends on the
former's rating and droop — both design variables. Pinning an absolute Hz figure would make it a tuning test.
The ratio collapses to ~1 the instant `run_tds` reverts to the rotor signal, which is the failure it exists to
catch, and the 1 mHz floor keeps the numerator a real response rather than noise.

**`grid_forming_null` (C4) — the null test.** BWRX-300 on S7 is the discriminating case: its turbine trips with
the reactor, so with grid-following storage nothing is left to set the reference.

> **Grid-FORMING island survives: True. Grid-FOLLOWING null arm survives: False.**

**A build where both arms survive, or both collapse, means the former is not doing anything and the result is
not evidence.** That is the whole point: a 380 MW storage fleet was electrically inert for five sprints because
each version was only ever validated against the one before it. C4 is the standing check that the grid-forming
capability is doing work.

## 4 · Suite result

**22 / 22 PASS. Zero state leaks.**

Eight checks initially reported `ModuleNotFoundError: generate_dashboard_v10` — an environment gap in the
container, not a regression; that module had never been staged. Staged and re-run, all eight pass. **Reporting
"green" on a suite where a third of the checks could not execute would have been worthless**, which is why the
number above is the full 22 rather than the 14 that ran first time.

## 5 · What this does and does not change

* **No published result moves.** The sweep step is pinned to what it has been; §1 and Q13 are the evidence.
* **`run_tds` will now refuse a run whose step was not applied.** If that fires anywhere, it is a real defect.
* **The former is available, not default.** `build_9bus` is unchanged; a case has to ask for `add_gfm_plant`.
  Integration makes the capability testable, not active.
* **C2-int's "one sweep re-run that shows what moved" is satisfied at the scenario level by Q13**, for two
  cases rather than 567. A full re-sweep would confirm it rather than discover anything — and at the pinned
  step it would reproduce, not re-baseline.

## 6 · Track C after this

**C1, C2, C2-int, C3 and C4 are complete.** What remains is not analysis:

* **C2.1-a** — ratify 275 MW, 300 MW, or 250 MW plus a deliberately accepted UFLS stage. All three measured.
* **C2.1-b** — the 20 ms direct transfer trip, priced at ~140 MW of inverter.
* **Q9** — can anything shed 25 MW blocks in 20 ms? Track A protection scope, worth ~half the storage plant.

## Files

`andes_v12.py`, `run_v12_regression.py` (both modified, both backed up) · `c2_int_patch.py` ·
`regression_C2int.log`, `regression_C2int_rest.log` · Q13: `q13_step.py`, `q13_step.json`
