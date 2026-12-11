# A1.8 — Regression Delta of the A1.7 Constants Patch

**Track A · Deliverable A1, task A1.8 — the last A1 item**
**Date:** 2026-09-03 · **Status:** complete · **Result: 8/8 checks pass, and the patch was found not to reach the model**
**Scripts:** `Track A/a18_delta.py`, `Track A/a18_intent.py` · **Raw:** `Track A/a18_delta.json`, `a18_reg_full.log`

---

## 1. Objective

A1.7 replaced nine load constants. A1.8 measures what that did to the results —
*before* the W5 freeze, not after — and specifically whether the v12 headline
finding survives:

> "A single 25 MW UFLS S1 shed arrests every S7 run."

The prediction going in, recorded in A1.5, was that the corrected model would
make the dynamics **worse**: the fast-slewing fraction rises from 66% to 84%,
and both UFLS blocks shrink because they are percentages of a smaller total.

**That prediction was wrong, and the reason it was wrong is the finding.**

---

## 2. The headline: the patch never reached the model

The regression suite was run against the patched code. All five physics checks
returned **bit-identical numbers to the pre-patch baseline**:

| Check | Pre-patch baseline | Post-patch |
|---|---|---|
| `storage_null` | nadir 58.766 vs 50.914, diff 7.851 | **identical** |
| `scram_cap` | 74.9 MW vs 75.6 target, err 0.7 | **identical** |
| `sizing_sense` | 58.766 vs 58.836, diff 0.070 | **identical** |
| `wscc_anchor` | swing 83.4° | **identical** |
| `sfr_anchor` | ROCOF 4.2%, settle 4.2% | **identical** |

Nine constants changed — two by more than an order of magnitude — and *nothing
moved*. That is not a null result. It is a defect.

### The load model exists in two places

`andes_v12.run_s7_scram()` and `run_s2_islanding()` default to
`andes_v10.LOAD_S7` / `LOAD_S2` — **hardcoded literal dicts**, not values
computed from the constants:

```python
LOAD_S2 = dict(gpu_mw=100.0, cool_mw=38.0, net_mw=21.0, bop_mw=6.0)  # ~165 MW
LOAD_S7 = dict(gpu_mw=160.0, cool_mw=61.0, net_mw=23.0, bop_mw=6.0)  # ~250 MW
```

Check them against the **old** constants and they reconcile to within 0.4 MW:
`160 × 0.38 = 60.8 ≈ 61`, `18 + 160 × 0.03 = 22.8 ≈ 23`, `bop = 6`. They were
derived once, correctly, and then **frozen as literals**.

So the moment A1.7 landed, the two copies were 23% apart — and **every check in
the suite kept passing, because every check reads the dicts.** The regression
gate could not see the change it existed to police.

This is the same failure mode as the v11 story in a different costume: a
validation that only ever compares a model to itself.

---

## 3. The real delta, measured against equal loads

Re-running the scenarios with load dicts recomputed from the patched constants:

| Case | SMR | Load MW | Nadir Hz | UFLS stages |
|---|---|---|---|---|
| S7 | natrium | 250.0 → 193.3 | 59.195 → **59.321** (+0.127) | 1 → **0** |
| S7 | nuscale | 250.0 → 193.3 | 59.228 → **59.308** (+0.081) | 1 → **0** |
| S7 | bwrx300 | 250.0 → 193.3 | 59.247 → 59.272 (+0.026) | 1 → 1 |
| S2 | natrium | 165.0 → 127.1 | 59.731 → 59.729 (−0.002) | 0 → 0 |
| S2 | nuscale | 165.0 → 127.1 | 59.724 → 59.720 (−0.004) | 0 → 0 |
| S2 | bwrx300 | 165.0 → 127.1 | 59.676 → 59.671 (−0.005) | 0 → 0 |

At face value the corrected model **improves** S7 and two of three SMRs stop
tripping UFLS S1 — which would overturn a headline finding.

**It does not, and they do not.** The improvement is an artifact.

---

## 4. Why the improvement is not real

`LOAD_S7`'s `gpu_mw = 160` was chosen so that, under the **old** constants, the
four tiers summed to **250 MW — the campus nameplate**. S7 was designed to
island a full campus.

Under the corrected constants the same `gpu_mw = 160` sums to **193.3 MW**. The
scenario quietly stopped islanding a full campus and started islanding a 77%
one. A smaller island loses less generation in absolute MW when the reactor
scrams, so the nadir improves — for reasons that have nothing to do with the
load model being more correct.

Solve for the GPU load that restores design intent:

```
total = gpu·(1 + 0.10 + 0.003) + 16.5 + 0.3 = 1.103·gpu + 16.8
250 = 1.103·gpu + 16.8   →   gpu = 211.4 MW
```

Re-run at that load:

| SMR | Hardcoded (250 MW) | Design-intent, corrected (250 MW) | Δ |
|---|---|---|---|
| natrium | 59.195, UFLS_S1 | **59.188, UFLS_S1** | −0.007 |
| nuscale | 59.228, UFLS_S1 | **59.231, UFLS_S1** | +0.003 |
| bwrx300 | 59.247, UFLS_S1 | **59.253, UFLS_S1** | +0.006 |

**At equal total load the corrected model reproduces the old nadirs to within
±0.007 Hz, and all three SMRs still trip UFLS S1.**

### What this actually establishes

1. **The v12 headline finding survives.** "All S7 runs trip UFLS S1" and "a
   single 25 MW shed arrests everything" hold under the corrected load model.
   That was the thing most at risk and it is intact.
2. **The corrected constants change *composition*, not *magnitude*.** At a fixed
   facility MW, S7 does not care how the load splits between GPU, cooling and
   network — a SCRAM removes generation, and the island responds to total
   inertia and total load. My A1.5 prediction confused two different kinds of
   disturbance.
3. **Where the fast fraction *does* matter is load-driven events** — S1 and S6
   ramps, the 0.5–1.5 Hz collective oscillation, and the 141 MW checkpoint drop.
   None of those are in the current scenario set, which is why the constants
   patch shows up nowhere. **A4 is where the corrected model will finally bite.**

That third point is worth stating plainly: the load model got much more accurate
and the results barely moved, because **the scenarios do not currently exercise
the thing that changed.**

---

## 5. What was fixed

### `andes_v10.py` — the second copy, corrected
Backup: `andes_v10.py.bak_A1_8_20260903`.

```python
LOAD_S2 = dict(gpu_mw=100.0, cool_mw=10.00, net_mw=16.80, bop_mw=0.3)  # 127.1 MW
LOAD_S7 = dict(gpu_mw=160.0, cool_mw=16.00, net_mw=16.98, bop_mw=0.3)  # 193.3 MW

LOAD_S7_DESIGN_INTENT = dict(gpu_mw=211.4, cool_mw=21.14,
                             net_mw=17.13, bop_mw=0.3)   # 250.0 MW
```

`gpu_mw` is left at 160 deliberately. **Raising it is a scenario decision and
belongs to A4, not A1** — but the design-intent dict is now in the code so C3
and A4 can use it without re-deriving it.

### `run_v12_regression.py` — a ninth check
Backup: `run_v12_regression.py.bak_A1_8_20260903`.

`load_model_sync` recomputes the dicts from the constants and fails on drift
above 0.25 MW. It reads the constants **textually** rather than importing
`smr_bess_sim_v10`, because that module imports `andes_v10` and an import here
would be circular.

**Falsified, per the project's standing rule.** Restoring the pre-A1.8 dicts:

```
[FAIL] largest drift 45.00 MW (tol 0.25); OUT OF SYNC ->
  LOAD_S2.cool_mw 38.00 vs 10.00; LOAD_S2.net_mw 21.00 vs 16.80;
  LOAD_S2.bop_mw 6.00 vs 0.30;   LOAD_S7.cool_mw 61.00 vs 16.00;
  LOAD_S7.net_mw 23.00 vs 16.98; LOAD_S7.bop_mw 6.00 vs 0.30
```

The check fails against the exact state the codebase was in between A1.7 and
A1.8. It is a real guard, not an inert code path.

---

## 6. Final regression state

**8 of 8 checks pass** (`load_model_sync`, `storage_null`, `scram_cap`,
`sizing_sense`, `wscc_anchor`, `sfr_anchor`, `cb_grid_island`,
`breaker_falsification`).

`metric_budgets` needs the 567-run results store, which was not staged into the
run environment. It reads scoring terms, not load constants, and is unaffected
by this patch — re-run it locally before the freeze for completeness.

---

## 7. An environment note worth recording

The desktop VM **cannot run these simulations**: each `device_bash` call is a
fresh sandbox that kills detached processes between calls and caps at ~180 s,
and ANDES's one-time codegen for 97 models never completed there. The same
codegen takes **5 seconds** in the cloud container.

ANDES 1.10.1 and pandapower **do** install on the desktop (PyPI is reachable),
so import-checking works there — but **anything that actually runs a TDS belongs
in the container.** The project map's code-map tab already says this; A1.8
confirms it and adds the reason.

---

## 8. What A1.8 changes for the rest of the project

1. **The v12 headline result is safe.** Say so in the report, and say that it
   was re-verified against a derived load model rather than assumed.
2. **A4 inherits a concrete number.** `LOAD_S7`'s `gpu_mw` must go 160 → 211.4
   to keep S7 islanding a full campus. If A4 re-parameterizes the scenarios
   without doing this, the sweep silently answers an easier question.
3. **The regression gate had a blind spot and now does not.** Worth a paragraph
   in the report — it is the same lesson as the v11 rebuild and the `fs_over`
   defect, found a third time by a different route.
4. **Do not regenerate the 38 MB dashboard yet.** The sweep should re-run once,
   after A4 sets the scenario loads — not twice.

**A1 is complete: 16 of 40 Track A hours, all nine constants derived, verified,
patched and now regression-guarded.**
