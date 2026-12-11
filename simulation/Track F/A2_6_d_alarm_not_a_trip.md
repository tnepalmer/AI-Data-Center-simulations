# A2.6-d — a device-49 ALARM must not be priced as a breaker trip

**Status:** CLOSED 27 September 2026. Code fix + falsification guard landed.
Amends **A2.6-c**. Found by Track F's architecture A/B sweep (F6).
**No figure in the 648-run sweep of record moves.**

---

## Objective

Decide whether the transformer thermal **alarm** introduced by A2.6-c should
carry the `CB_PENALTY` that prices a breaker operation — and if not, fix it in
a way that corrects the stored arm-B records without re-simulating them.

## The defect

Two lines, in two different places, that contradict each other.

`smr_bess_sim_v13.py`, inside `_check_cb_trips`, on the alarm branch:

> *"Alarm at sustained nameplate. Logged once, does NOT trip and does NOT shed
> — an alarm is an operator action, and treating it as a trip is the defect
> A2.6-c exists to remove."*

…and `_log`, immediately above it:

```python
if not self.cb_tripped:
    self.cb_tripped = True; self.cb_trip_min = t_min
```

`_log` is called for *every* event, alarms included, and `score_result_weighted`
then does:

```python
cb_tripped = res.get("cb_tripped", False)
if cb_tripped:
    ws = max(0.0, raw_score - CB_PENALTY)      # CB_PENALTY = 30.0
```

So A2.6-c removed the spurious instantaneous **trip** from the relay and the
same defect reappeared in the **scorer**: an alarm at E = 1.006 against a 1.00
threshold costs the same 30 points as opening a breaker.

## Why it survived seven sweeps

**Because grid-parallel operation never produces an alarm-only run.** Measured
across all three stores:

| store | runs | `cb_tripped` | **alarm-only** |
|---|---|---|---|
| `full/runs` (sweep of record) | 648 | 54 | **0** |
| `full/runs_A` (arm A control) | 648 | 54 | **0** |
| `full/runs_B` (arm B, islanded) | 567 | 162 | **108** |

In arm A and the sweep of record every penalised run *also* trips a real UFLS
stage, so the alarm rides along on a penalty that was owed anyway and is
invisible. **It takes the islanded architecture to produce a run where the
alarm is the only event.** 108 of 567 — 19.0 %.

This is the same failure shape the project keeps finding: a defect that is
numerically silent in the configuration it was written in.

## What it cost

The 108 alarm-only runs are exactly four cells, 27 combinations each:

| cell | arm A | arm B as-scored | Δ | arm B corrected | verdict A → B |
|---|---|---|---|---|---|
| NuScale × S7a  | 64.55 | 28.19 | **−36.36** | 58.19 | DEGRADED → **FAIL** (27/27) |
| Natrium × S7a  | 56.39 | 20.06 | **−36.33** | 50.06 | DEGRADED → **FAIL** (27/27) |
| NuScale × S7b  | 100.00 | 100.00 | 0.00 | 100.00 | PASS → PASS |
| Natrium × S7b  | 29.67 | 29.67 | 0.00 | 29.67 | FAIL → FAIL |

Of the −36.3 on S7a, **exactly −30.0 is the alarm penalty** and the residual
**−6.3 is real physics**. Verdict thresholds are PASS ≥ 75 / DEGRADED ≥ 45, so
correcting it removes **54 spurious FAILs** from arm B and restores the
verdict-for-verdict comparability the A/B experiment was built to have.

**S7b carries the alarm and pays nothing**, because per decision O-3 it is
scored on adequacy terms only and that path never reads `cb_tripped`. Half the
alarm-only population was therefore already harmless — which is the second time
S7b's structural blindness to transient terms has masked a plumbing question.

### The islanding penalty was half artifact

Over the 7 cells common to both arms (weight 6.50 per combination, 81
combinations):

| | arm A | arm B | islanding penalty |
|---|---|---|---|
| as scored | 68.540 | 63.926 | **−4.614** |
| alarm-corrected | 68.540 | 66.234 | **−2.306** |

**Exactly 50.0 % of the as-scored islanding penalty was this one artifact.**

| reactor | A | B as-scored | B corrected |
|---|---|---|---|
| NuScale 4×77 | 78.39 | 72.24 (−6.15) | 75.70 (**−2.69**) |
| Natrium 345+155 | 69.37 | 64.20 (−5.17) | 67.66 (**−1.71**) |
| BWRX-300 | 57.86 | 55.34 (−2.52) | 55.34 (−2.52) |

**The reactor order is NuScale > Natrium > BWRX-300 in arm A, in arm B as
scored, and in arm B corrected.** The recommendation does not turn on this, and
that is worth stating: the fix changes a headline number by 2.3 points and
changes no design conclusion.

## The alarm itself is real — it is the *penalty* that is wrong

This is not a spurious alarm, and it must not be "fixed" by silencing it.

| | peak T6 loading, grid-parallel | peak T6 loading, islanded | Δ |
|---|---|---|---|
| NuScale S7a | 105.90 % | 107.43 % | +1.53 |
| Natrium S7a | 102.50 % | 104.00 % | +1.50 |
| BWRX-300 S7a | 104.43 % | 106.72 % | +2.29 |

**Arm A goes over nameplate too and does not alarm.** The winding image has
τ_w = 5 min, so a brief excursion never integrates past E = 1.00 — which is
precisely what a device-49 replica is for. Islanded, T6 sits above nameplate
long enough that the image reaches **E = 1.006 at t = 21 min, at K = 102.7 %,
with the island at 60.000 Hz and nothing open**. A 0.6 % margin on the
threshold.

**So there are two findings here, and they are separate:**

1. *Scoring:* the alarm must not carry `CB_PENALTY`. **Fixed (this decision).**
2. *Engineering:* the islanded architecture holds the GPU transformer over
   nameplate long enough to raise a real device-49 alarm that the grid-parallel
   architecture does not. **That is a transformer-sizing consequence and it
   belongs in D1** — it is the first hard CAPEX delta between the two
   architectures, and it is now a *measurement*, not an inference.

## The fix

1. **`_log(stage, breaker_id=None, hard=True)`** — a new `hard` argument
   separates a protection *operation* (breaker opening, UFLS stage, generator
   trip, voltage collapse) from an *alarm*. Only a hard event may set
   `cb_tripped`. The alarm call passes `hard=False`, and every event now records
   `"hard": bool(hard)` so the record is self-describing.
2. **`cb_alarmed`** is carried on the result, the run record and the dashboard
   row, so an alarm remains visible rather than being quietly dropped — the
   opposite failure to the one being fixed.
3. **`hard_cb_trip(res)`** derives the distinction **from `cb_events`**, not
   from the stored flag, falling back to stage names and `breaker` for records
   written before the `hard` key existed. **So the 567 arm-B records re-score
   correctly under `rebuild_dashboard_v13.py --from-runs --rescore` with no
   re-simulation.**
4. `score_result_weighted` calls `hard_cb_trip(res)` in place of
   `res.get("cb_tripped")`. This is the only `CB_PENALTY` site.

Backups: `Track F/smr_bess_sim_v13_pre_alarm_fix.py`,
`run_v13_regression_pre_alarm_fix.py`,
`generate_dashboard_v13_pre_alarm_fix.py`.

## The guard — `alarm_not_trip`, suite 22 → 23 checks, and 23/23 PASS

Falsified in both directions, and **leg 2 is the discriminating one**: it
requires the alarm to be **logged** and `cb_tripped` to be **false** in the same
run, which fails on the pre-fix code *and* fails on a build where the alarm has
been switched off to dodge the penalty.

- **Leg 1, ten cases** on `hard_cb_trip` against records that predate the
  `hard` key, with `cb_tripped` deliberately left true on every one so the
  helper cannot pass by echoing it: alarm-only → False; breaker opening, UFLS
  S1, UFLS S2, gen trip, voltage collapse, alarm-then-trip → True.
- **Leg 2a, negative, end-to-end.** T6 forced to 105 % sustained through
  `validate_powerflow_v6`, real scenario, real scorer:
  `alarm=True, CB_T6 open=False, cb_tripped=False, penalty=0.0`.
- **Leg 2b, positive, end-to-end.** T6 forced to 160 %:
  `alarm=True, CB_T6 open=True, cb_tripped=True, penalty=30.0`. The alarm fires
  in this arm too, so it proves the helper is not simply ignoring thermal events.

**Falsification run, on the pre-fix code** (only the alarm's `hard=False`
reverted):

```
[FAIL] alarm_not_trip: hard_cb_trip: 10/10 cases;
  T6@105% -> alarm=True CB_T6 open=False cb_tripped=True penalty=30.0
             (need alarm=True, open=False, tripped=False, penalty=0);
  T6@160% -> alarm=True CB_T6 open=True cb_tripped=True penalty=30.0 (need 30.0)
  <-- FAILED: end-to-end
```

**Whole-suite verification.** `run_v13_regression.py` returned **23 PASS,
0 FAIL, 0 LEAK** in **one contiguous in-process run** on ANDES 1.10.1 /
pandapower 3.5.5, with the state-leak detector live across all 23 — so the new
guard is verified in-suite, not only alone, which is the distinction that
mattered when `load_model_zip` passed alone and failed in the suite.
Every pre-existing check reproduces its published figure.

## The correction to the arm-B store — and why it cannot be re-scored in place

**The alarm correction itself is exactly recoverable from the stored records.**
The only term that changes is the penalty: `ws = max(0, raw − 30)` becomes
`ws = raw`, so the corrected score is `ws + 30` for the 54 affected transient
runs. Verified: **no affected run is clipped at 0** (minimum stored score 18.0),
so nothing is lost to the `max(0, …)`, and the correction is exact rather than
inferred. Corrected range **48.0–59.5**, so all 54 land **DEGRADED** and none
reaches PASS ≥ 75.

**But a general re-score pass is not possible, and that is a finding in its own
right.** I wrote one, ran it, and withdrew it: `score_result_weighted` reads ten
fields that the stored run record does not carry —

`ess_soc`, `ess_power`, `pf_v_max`, `pf_converged`, `andes_nadir_rocof`,
`sc_mw_slow`, `fw_mw_slow`, `cb_alarmed`, `_smr_obj`, `_ess_objs`

— and they are not cosmetic: `ess_soc` feeds `ee_soc` and `ee_head`, the ESS
objects feed `ee_cycle` (15 points of `cat_ess` between them), `pf_v_max` feeds
the voltage terms and `andes_nadir_rocof` feeds `fs_rocof`. Defaulting them
would fabricate measurements, which is the exact class of error this project
keeps catching, so the tool was deleted rather than shipped with defaults.

**⇒ Scoring is NOT a pure function of the stored run record.** That is why every
scoring change in this project has cost a full 66-minute sweep, and it means
**A4-d's three deferrals were a hard constraint, not conservatism.**

Two consequences:

1. **Arm B's stored scores stay as they are until arm B is re-run.** The
   corrected figures above are exact and are the ones to quote; the store will
   agree with them after a re-run. **No arm-A or sweep-of-record figure is
   affected, so nothing published needs re-running on account of this fix.**
2. **Persisting those four arrays would decouple scoring changes from sweeps.**
   `ess_soc`, `pf_v_max`, `pf_converged` and `andes_nadir_rocof` are already
   computed; the ESS/SMR objects can be replaced by the two scalars `ee_cycle`
   needs. That is a small change that makes A4-d and A4-f cheap for the first
   time — **proposed, not done.**

## Risks and assumptions

- **Assumption:** a device-49 alarm is an operator notification and carries no
  score penalty of its own. The *consequence* of the condition that raised it
  is already priced by the `tc_peak` / `tc_step` / `tc_margin` thermal terms, so
  charging 30 on top is double counting as well as mislabelling.
- **Risk:** `hard_cb_trip`'s fallback for pre-`hard` records keys on stage-name
  prefixes. A new hard stage added without either a `hard=True` (the default) or
  an entry in `_HARD_CB_STAGES` would be missed *only when re-scoring an old
  record*. Live runs are safe because `hard=True` is the default. Leg 1 of the
  guard pins the list.
- **Revisit if:** a protection element is added that is neither an alarm nor a
  breaker operation, or if the alarm threshold moves off sustained nameplate.

## Raised, NOT decided — a second question the same audit found

**`UFLS_S1` also sets `cb_tripped`, so a stage-1 shed costs 30 points on top of
whatever the unserved-load and frequency terms already charge.** That is 54 runs
in each arm. It is defensible as written — a UFLS stage *is* a protection
operation — but A4-c-3 **deliberately accepts** stage 1 on Natrium as the shed
policy, so the project is charging a 30-point penalty for executing its own
design intent, and the frequency terms have already priced the nadir that
caused it. **Whether that is double counting is a scoring-philosophy decision,
not a bug, and it should be taken on its own with its own re-score.** Proposed
as **A4-f**, alongside A4-d (`fs_settle` continuity), which needs a re-score too
— they should land together.

## Note for the record, unrelated to this fix

Running `collapse_recorded` in the cloud container returns **natrium score
57.4** where the 23 Sep Linux and 24 Sep Windows runs both recorded **57.3**.
Measured on **both** the pre-fix and post-fix code in that container, so it is a
platform/library difference of the same 0.1-unit class already documented for
the S7 nadir, **not** a consequence of this change. It is inside the check's
band and the check passes.
