# F2-b — Implementing the S7a / S7b Split

**Track F · 24 September 2026 · implements decision F-1 (Nathan, 17 Sep)**
**Amends a frozen input under freeze-memo §9 — see `A_DECISION_REGISTER.md` entry `A-W5-a`**
**Rev B, 24 Sep — O-3 and O-7 decided by Nathan and implemented; see §7.1 and §9.
Registered as `A-W5-b` (weights) and `A-W5-c` (S7b scoring basis).**

---

## 1 · The question

S7 carried **one** island duration: 115 minutes, from A5.1-a, never sourced.
Decision F-1 (17 Sep) retired it on the grounds that the restart timeline is
bimodal and 115 min falls in the gap between the two modes — in Nathan's words,
*"a value for a plant that does not exist"*: too long for a prompt restart, far
too short for a xenon-out one.

**F0-a closed today** and supplies the replacement. Measured from NRC Power
Reactor Status Reports — 323 scram-like outages over 495 unit-years, 2021–2025:

| Mode | Duration | Mass | Provenance |
|---|---|---:|---|
| **S7a** prompt restart, cause known | ramp floor **1.42 h** (BWRX-300) / **2.0 h** (NuScale) | **≤ 13.3 %** | duration `derived`; mass is a **ceiling, not a measurement** |
| **S7b** extended outage, cause unknown | **24–72 h** | **≥ 86.7 %** | xenon peak ~10–11 h and ~35 h poisoned-out `sourced`; **24 h lower bound UNSOURCED** |

So the question this step answers is: **how do you put a 24–72 hour scenario
into a model whose dispatch layer is 180 samples at one-minute resolution, and
whose 24 scoring terms all assume a frequency transient — without producing a
scenario that looks simulated and is actually inert?**

---

## 2 · What changed

All changes are in `smr_bess_sim_v13.py` unless stated. **`andes_v13.py` and
`andes_base_v13.py` were not touched at all** (verified by mtime: both predate
this session). `ANDES_TSTEP_SWEEP = 1/30` and `ANDES_TSTEP_GRIDFORMED = 1/240`
are **unchanged** — confirmed by inspection at `andes_v13.py:1470–1471`.

### 2.1 S7 → S7a

`scenario_7_partial_scram_reconnect()` **keeps its function name** and becomes
S7a. The name is retained deliberately: `load_model_sync` reaches this builder
*by name* to assert that the dispatch array and `LOAD_S7` describe the same
island, and renaming it to match the new label would have broken a
falsification guard to buy a cosmetic.

One substantive change: **island duration 115 → 120 min.** Basis is F0-a §7
mode 1 — power ascension *alone* floors at 1.42 h (BWRX-300) and 2.0 h
(NuScale). The scenario is reactor-independent (one load profile swept across
all three reactors), so it takes the **binding — longest — floor across the
reactor set, 2.0 h**. This is the *best* case for a prompt restart, which is
correct, because S7a is the best case by definition.

Residual conservatism, stated: 120 min is the floor for **return to full
power**, not for resynchronisation, so S7a's island is if anything slightly
long.

### 2.2 S7b is new

`scenario_7b_extended_outage()`. Same trip, same seed, same pre-SCRAM operating
point. What differs is everything after it, and the layer that answers it.

### 2.3 The adequacy layer is new

`evaluate_s7b_adequacy()` plus `_flatten_ess()` / `_usable_storage_mwh()`.
Wired into `run_scenario()`, which attaches `res["s7b_adequacy"]` when the
scenario declares `adequacy_layer` and **`None` — absent, not zero — otherwise**.
Carried into the stored run by `generate_dashboard_v13.collect_run_data`
alongside `outage_mode`, `scoring_note`, `metrics_window_truncated` and
`metrics_absent`.

### 2.4 Shared helpers, to prevent frozen copy #6

`_S7_GPU_FULL_MW = 211.4` is now defined **once** and used by both builders,
as are `_s7_pre_trip_profile()` and `_s7_facility_from_gpu()`. Writing 211.4 a
second time would have been the sixth frozen copy of a load value in this
codebase; five have already been found. The facility-load derivation chain is
shared for the same reason — `load_model_sync` bans literal `cool[i]` / `bop[i]`
assignments precisely because four of the five copies started that way.

### 2.5 Cosmetic honesty fixes

`generate_dashboard_v13` advertised "7 scenarios = 567 runs" in its header;
`run_v13_full` printed a hardcoded `[n/567]`. Both now derive the total. A
dashboard that says 567 while producing 648 is a small lie that becomes a
citation error three weeks later.

---

## 3 · The S7b representation decision, and why

**S7b is not a 72-hour ANDES transient.** Decision F-1 puts it in the adequacy
/ economics layer, and integrating three days of swing equations to answer an
energy question would be absurd. The representation is **split across three
layers, each answering the part it can actually answer**:

| Layer | Horizon | What it answers for S7b |
|---|---|---|
| ANDES transient | ~60–90 s | the trip itself — **identical to S7a**, and correctly so |
| dispatch | 180 min | the island holding reduced ops while the post-trip review runs |
| **adequacy (new)** | **24 / 48 / 72 h** | unserved energy, required import, whether storage covers it |

### 3.1 Why the transient is shared, and why that is not the inertness defect

S7a and S7b are **the same trip**. The first sixty seconds of a two-hour outage
and the first sixty seconds of a seventy-two-hour outage are the same event —
the machine does not yet know how long it will be down. So both builders use
the same seed and the same pre-SCRAM operating point **on purpose**, they
produce the **same ANDES cache key**, and they *should* return an identical
transient.

That is correct physics. It also looks exactly like this project's recurring
defect, so it is **measured rather than asserted** — see §5, layer 4.

### 3.2 Why the dispatch window differs only after minute 155

The 180-minute array represents the **first three hours** of the outage. In
those three hours the operator does not yet know the outage is long: the
post-trip review is still running, so the island holds the same reduced-ops
posture S7a holds. Two things change at t = 155 min:

1. **no resynchronisation**, so the load never recovers; and
2. **`reconnect_min` is `None`**, so `is_islanded` stays `True` for the
   remainder of the run — the island never ends.

The array difference is confined to 25 of 180 samples **by design**, because
the physical difference between the two modes does not appear until the review
concludes, which is outside this window. **That is the argument for an adequacy
layer, not against one.**

The deep curtailment to the checkpoint floor is *not* forged into the array. It
is a decision taken when the review concludes, and baking a curtailment policy
into a demand profile would pre-empt the very calculation the dispatch layer
exists to perform.

### 3.3 Alternatives considered and rejected

| Option | Rejected because |
|---|---|
| Extend the dispatch axis to 4,320 samples (72 h at 1 min) | Every downstream consumer assumes the 180-sample shape; and the only real quantity over that span is an energy integral, so 4,140 extra samples of synthetic dither would buy nothing but false precision — across a horizon whose lower bound is *unsourced*. |
| Change `DT_S` for this scenario only | `DT_S` is global and the storage integrators are built on it. A per-scenario timestep is a silent-divergence generator. |
| Report a frequency nadir for S7b and nothing else | The nadir is real but answers the wrong question. It would let a 24–72 h outage be scored on a 60-second event. |
| Pick one horizon (say 48 h) and simulate it | The 24 h lower bound contains an unpublished post-trip-review term (F0-a §5.2). A point estimate on an unsourced bound is exactly the false-confidence failure F0-a refused to commit. Swept instead. |

### 3.4 The cause-branch contradiction — named, not resolved

**S7b is by definition the cause-unknown case. NuScale's `scram_floor_mw` of
231 MW (3 of 4 modules still running) is defensible only for an independent
single-module trip with the cause KNOWN — which is S7a's premise, not S7b's.**
Decision 2 of the 17 Sep memo says so directly: on a common-cause trip
`post_scram_frac` → 0 and NuScale becomes BWRX-300.

Building the (reactor × cause) table is **F0-b's** job. Quietly picking a branch
would be the unstated assumption this project keeps finding, so **both branches
are computed and both are returned**:

* `independent` — the model's `scram_floor_mw` as it stands. **Optimistic for
  S7b by an unquantified margin.**
* `common_cause` — module-availability floors go to zero; **decay-heat floors
  and stored TES energy do not**, because a common-cause trip does not repeal
  either.

The classifier that separates the two meanings of `scram_floor_mw` (NuScale
0.750 of rated = module availability; Natrium 0.070 and BWRX-300 0.000 = decay
heat) is returned as `scram_floor_kind` so it is visible rather than buried.

---

## 4 · What the adequacy layer says

Storage: Megapack MD, **315.3 MWh usable**. Natrium TES: **852.5 MWh**
deliverable = `155 MW × 5.5 h`, **5.5 h at the 155 MW tap** — `derived` from two
`sourced` figures, a **lower bound**.
**SUPERSEDED 25 Sep by `A-W5-g`:** this section was computed on an assumed
**511.5 MWh** = `(0.70 − 0.20) × 1100 × 0.93`, three unsourced constants. The
model **understated the store by 1.67×**. The table below is therefore
**pessimistic for Natrium**; corrected figures are in
`F2_c_prerun_fixes.md` §2.9 (Natrium S7b 43.2 FAIL → **45.0 DEGRADED**).

| Reactor | Branch | Firm MW | Full-campus deficit | Storage lasts | Unserved @24 h | @72 h |
|---|---|---:|---:|---:|---:|---:|
| NuScale | independent | 231.0 | **19.0** | 16.6 h | 141 MWh | 1,053 MWh |
| NuScale | common-cause | 0.0 | 250.0 | 1.26 h | 5,685 MWh | 17,685 MWh |
| Natrium | either | 24.15 | 225.8 | 3.66 h | 4,594 MWh | 15,434 MWh |
| BWRX-300 | either | **−7.0** | 257.0 | 1.23 h | 5,853 MWh | 18,504 MWh |

**Four findings.**

1. **"No BESS covers this" is now measured, not stated.** At the *shortest*
   horizon and the *most favourable* demand, storage covers 1.2–3.7 h against a
   24 h floor. `bess_covers_shortest_horizon_full_campus` is `False` for all
   three reactors.

2. **Natrium's TES credit does not survive the horizon.** The frozen shed policy
   (A4-c-3) credits the 155 MW tap as firm: `250 − 24.15 − 155 = 70.85 MW`,
   which is the **70.8 MW** in freeze memo §5 — and `shed_effective` reproduced
   it this session. Over 115 minutes that credit is sound. Over 24–72 h the tank
   holds a fixed 852.5 MWh (`A-W5-g`, sourced; this paragraph was written on an
   assumed 511.5), so the honest horizon-averaged contribution is
   **21.3 MW at 24 h, 10.7 at 48 h, 7.1 at 72 h — overstated by 7.3× / 14.5× /
   21.8×.** Natrium's S7 advantage is a *transient* advantage. **This bears
   directly on A6.0-a and on the F-track hypothesis that S7 stops
   discriminating.**

3. **The cause branch dominates everything else for NuScale.** Its 24 h unserved
   energy moves from 141 MWh to 5,685 MWh — a factor of 40 — purely on the
   branch. **F1 must sweep this, not choose**, exactly as F0-a §5.1 requires.

4. **Sanity check passed.** The independent-branch NuScale full-campus deficit
   comes out at **19.0 MW**, which is the frozen shed figure in freeze memo §5
   arrived at by a completely different route. The arithmetic is consistent with
   the shed policy it was not derived from.

**An absent input found on the way:** `house_load_mw` defaults to 0.0 in the base
`SMR` class, so **NuScale and Natrium carry no station service at all**. Only
BWRX-300 has one (7.0 MWe — itself flagged unsourced in freeze memo §7). That is
reported as `house_load_mw: None, house_load_modelled: False`, **absent rather
than a measured zero**, and it means NuScale's and Natrium's firm output above
is optimistic by an unquantified few MW.

---

## 5 · Proof that S1–S6 were not touched

Method follows F2-a: build the same objects from a **byte copy of the
pre-change module** and from the patched module, and compare. The change is not
inspected; it is measured. Script `f2b_prove_s1_s6.py`, log
`f2b_s1_s6_proof.log`, PRE arm archived as
`Track F/smr_bess_sim_v13_pre_f2b_reference.py`.

```
LAYER 1  S1-S6 scenario dicts: 6 scenarios, 21 arrays, 76 scalar fields — ALL BIT-IDENTICAL
LAYER 2  S1-S6 routing + pre-event operating point + ANDES cache key — IDENTICAL for all six
LAYER 3  S3 full dispatch run, Natrium/MegapackMD/SC: 17 result arrays and all 68 score
         terms BIT-IDENTICAL (weighted_score 81.1 both arms)
LAYER 4a S7a / S7b / old-S7 ANDES cache key all ('s7', 214, 21, 17, 0)
         -> S7a's transient is UNCHANGED from published S7, and S7b shares it (same trip)
LAYER 4b S7a vs S7b dispatch load arrays: 25/180 samples differ, first at t=155 min;
         max |delta| = 70.72 MW; island flag differs (S7a reconnects, S7b never does)
LAYER 4c S7a island duration 115 -> 120 min. Dispatch load array vs published S7:
         30/180 samples differ, mean |delta| 2.232 MW, energy 621.51 -> 615.59 MWh
PASS — S1-S6 untouched; S7a transient unchanged; S7b is live.
```

Layer 4 is the half of the burden that points the other way: it is the evidence
that S7b is **not** a silent copy of S7a.

**Honest note on layer 4c.** Of the 30 changed S7a samples, all lie at
t ≥ 150 min. They combine the intended duration change with a *changed noise
realisation in the recovery tail*, because the draw order changed when the
pre-trip phase moved into a shared helper. The noise is synthetic dither
(σ = 4–5 MW) carrying no physical claim, the declared design value
(`gpu_full_mw = 211.4`) is unchanged, and the pre-SCRAM phase the transient
layer actually reads is bit-identical — which layer 4a proves via the cache key.

---

## 6 · Verification

**Falsification suite: 22/22 PASS**, ANDES 1.10.1 + pandapower 3.5.5.
The six most exposed to this change:

| Check | Result |
|---|---|
| `scenarios_not_inert` | **PASS — 8/8** `[S1:dyn(2), S2:s2, S3:dyn(2), S4:dyn(2), S5:dyn(1), S6:dyn(1), S7a:s7, S7b:s7]` |
| `load_model_sync` | PASS — largest drift 0.01 MW (tol 0.25); all four copies agree |
| `shed_effective` | PASS — Natrium 70.8 MW, matches A4-c-3; grid-tied shed 0.0 |
| `storage_null` | PASS — nadir 57.953 with droop vs 47.332 without |
| `metric_budgets` | PASS — but see the caveat below |
| `collapse_recorded` | PASS — bwrx300 FAIL/0.0/collapsed=True; natrium DEGRADED/57.4/collapsed=False |

Remaining 16 also PASS: `feeder_sync`, `dyn_cache_key`, `storage_bidirectional`,
`scram_cap`, `sizing_sense`, `wscc_anchor`, `sfr_anchor`, `cb_grid_island`,
`breaker_falsification`, `thermal_replica`, `scram_physics_sync`,
`mv_voltage_sync`, `load_model_zip`, `solver_step_effective`,
`island_freq_discriminates`, `grid_forming_null`.

### 6.1 `scenarios_not_inert` went 7/7 → 8/8 with no code change

Stated plainly because a guard whose numbers move without explanation is
indistinguishable from a guard that was quietly relaxed. **The count was always
derived from `len(ALL_SCENARIOS)`, never hardcoded**, and the assertion
(`ok = not inert`) is exactly as strong as it was. A documentation block was
added to the guard recording the transition; **no logic was altered.**

**What that guard does not prove.** It tests *routing only*. S7a and S7b both
route to the `s7` branch and share a cache entry, so it would report both
"live" even if S7b were a byte-for-byte copy of S7a. The distinctness claim
rests on `f2b_prove_s1_s6.py` layer 4, not on this guard.

### 6.2 `metric_budgets` passed on stale data — so the new scenarios were checked separately

`metric_budgets` scans the run store when one exists, and the store still holds
the **567 pre-split runs**. It therefore passed **without ever seeing S7a or
S7b.** That is the check behaving as designed, but it is not coverage, so the
new scenarios were budget-checked directly: **all 24 terms present and within
budget** for S7a and S7b on Natrium (`f2b_budget_check_natrium.json`). This
matters because `fs_over` was once broken by exactly the 81 S7 runs where
frequency never recovers to nominal, and S7b never recovers by construction.

### 6.3 Suite-level state-leak detector not exercised

The 22 checks were run in five batches to fit the 180 s call cap. The suite-level
state-leak detector only runs on a whole-suite invocation, so **it has not been
run against this change.** Nathan should run `run_v13_regression.py` whole on
Windows; it is not time-limited there.

---

## 7 · What the scoring means for S7b — and the one result that is wrong

`weighted_score` for S7b scores **the first three hours of a 24–72 hour
outage.** It is a transient-and-front-end score. **It is not an adequacy
verdict and must never be read as one.** The adequacy answer is in
`s7b_adequacy`, is computed separately, and is deliberately **not folded into
`weighted_score`** — a single number that mixes a 60-second nadir with a
three-day energy balance would be worse than either alone.

| Class | Terms | Status for S7b |
|---|---|---|
| Frequency, voltage, thermal | `fs_*`, `vq_*`, `tc_*` | **Valid.** They describe the trip, and they are identical to S7a's. |
| Power adequacy, ESS | `pa_avg`, `pa_peak`, `pa_dur`, `ee_soc`, `ee_head`, `ee_cycle` | **Window-truncated.** Measured over 180 min against an outage 8–24× longer. `pa_dur` in particular reads as "3 h unmet" for a 72 h event. Recorded in `metrics_window_truncated`. |
| Reconnection | `andes_reconnect_blocked` | **Absent.** No reconnection outcome exists for S7b. Recorded in `metrics_absent` — **absent, not zero.** |

### 7.1 S7b scored HIGHER than S7a — **CLOSED 24 Sep by decision O-3 (`A-W5-c`)**

> **RESOLVED.** S7b is now scored on **adequacy terms only**. Measured after the
> change: **S7a 57.4 / S7b 43.2** (Natrium) and **S7a 64.2 / S7b 8.8** (NuScale).
> The inversion is gone and the ordering is now the physical one. The diagnosis
> that follows is kept because it is the evidence that made the decision, and
> because the defect class — a scorer rewarding a scenario for being quiet —
> will recur.

#### What O-3 decided, and the second thing it fixed

S7b's score comes from **unserved energy (40), required import or backup
generation (30), and endurance at the A1.5 held-fabric posture (30)**. It does
not score the frequency, voltage or thermal terms it shares with S7a, and it
does not score a reconnect it never performs.

That was chosen to fix **two** things at once:

1. **The inversion**, below.
2. **The double-count.** S7a and S7b share a transient *by construction* — same
   trip, same operating point, same ANDES cache entry (§3.1). Under O-7's
   0.75 / 0.75 that shared physics would have carried **1.5×** its pre-split
   weight, while the genuinely new information — the adequacy result — carried
   only 0.75. **Scoring the shared transient once, under S7a, and spending
   S7b's 0.75 on the adequacy result is what makes the weighting defensible
   rather than merely arithmetic.**

**Absent, not zero.** The transient terms are *omitted* from S7b's metrics dict,
not set to 0.0. A zero reads as "scored badly on frequency"; the truth is "not
scored on frequency". Verified by measurement: `fs_under`, `fs_over`, `vq_ac`,
`tc_peak`, `pa_dur`, `ee_soc` are all **absent** from an S7b run and all
**present** in an S7a run.

**Not like-for-like, and the record says so.** Every scored run now carries
`score_basis` — `transient` for S1–S7a, `adequacy` for S7b — and the rankings
row carries `n_adequacy_scored`. **An S7b score of 43 and an S1 score of 43 do
not mean the same thing**, and nothing in the stored record now implies they do.

**New terms got budgets on the day they were created:** `ad_unserved` 40,
`ad_import` 30, `ad_endurance` 30, `cat_adequacy` 100, added to
`METRIC_BUDGETS`. That is a **strengthening** of `metric_budgets`, stated
plainly; no existing budget was changed. An uncapped scoring term is precisely
what broke `fs_over` for three versions.

#### The one choice in this that Nathan has not reviewed

> **REVIEWED AND REVERSED, 25 Sep 2026 — `A-W5-f`.** Nathan chose the
> **`independent`** branch (`post_scram_frac = 0.75`, 231 MW), tagged
> **`assumed`**, as an explicit departure from §6's asymmetry rule. **NuScale's
> S7b is now 100.0 PASS, not 8.8 FAIL.** The paragraph below describes the
> placeholder that decision replaced and is kept because it is the evidence
> that framed the choice — *every figure in it that says `common_cause` is now
> the conservative end of a reported band, not the design basis.*

The adequacy score is built on the **conservative `common_cause` branch**,
per freeze memo §6's asymmetry rule (*"where the error is asymmetric… the design
basis takes the conservative value and the optimistic one is recorded as an
upside to be earned"*). The optimistic branch is carried alongside as
`weighted_score_optimistic`.

**That single constant — `S7B_SCORING_BRANCH` — moves NuScale's S7b score from
8.8 to 100.0.** It does not move Natrium or BWRX-300 at all, because a
common-cause trip does not repeal decay heat. So **the branch choice, and
nothing else in this implementation, decides whether NuScale wins or loses
S7b.** It is a placeholder for **F0-b**, not a finding, and it reverses in one
line. **This is the item most in need of Nathan's review.**

#### The original diagnosis, kept as evidence

Measured, Natrium, Megapack MD, SC fast layer:

| | S7a | S7b | Δ |
|---|---:|---:|---:|
| `weighted_score` | **57.4** | **58.0** | **+0.6** |
| `avg_load_mw` | 206.41 | 202.97 | −3.44 |
| `peak_load_mw` | 259.5 | 257.6 | −1.9 |
| `ramp_err_avg_mw` | 4.13 | 3.74 | −0.39 |
| `cycling_depth` | 0.071 | 0.053 | −0.018 |
| `avg_therm_margin` | 19.9 | 21.3 | +1.4 |
| `f_min_hz` | 58.4671 | 58.4671 | 0.000 |

**Every differing term moves in S7b's favour, and for the same reason: S7b
never reconnects, so it never ramps back to full load. The scoring function
rewards S7b for precisely the thing that makes it the bad scenario.** A 24–72 h
outage scoring better than a two-hour one is not a result; it is the dispatch
scorer measuring "how hard was the last 25 minutes" and calling it merit.

This is the **single biggest weakness in this step**. It does not invalidate
S7b — the adequacy layer carries the real answer, and the frequency terms are
identical so nothing is being hidden — but it means **S7b's `weighted_score`
should probably be suppressed from the rankings rather than published.**
Recorded as open item **O-3** below rather than fixed here, because changing
the scoring function is not in F2-b's scope and would need its own decision.

### 7.2 The dispatch window cannot see the most important event in S7b

**UPDATED 25 Sep — `A-W5-g`.** Natrium's TES runs out at **5.5 h = 330 min**, not
198 min, so it now outlasts the 180-minute window by **150 minutes** and the
dispatch layer cannot see it empty **at all**. The conclusion below is
**strengthened, not weakened** — only the margin changes, from 18 minutes to 150.
The original text follows.

Natrium's TES runs out at **3.30 h = 198 min**. The dispatch window ends at
**180 min**. The single most consequential moment in S7b — when Natrium's TES
path empties and its S7 advantage disappears — falls **eighteen minutes past
the end of the window.** The dispatch layer cannot see it; the adequacy layer
reports it explicitly. That gap is the reason S7b needs an adequacy layer at
all, and it is stated here so nobody concludes from a 180-minute trace that
Natrium held.

---

## 8 · The re-run, and a trap in the run store

**Do not simply re-run.** The 81 stored `S7: Partial SCRAM+Reconnect` run files
are **invalidated** by the duration amendment, but the resume logic keys on
filename, so they will not be overwritten — they will *survive* alongside S7a
and S7b and be loaded by the dashboard as a **phantom ninth scenario**, with
stale 115-minute results, into the rankings. They must be archived first.

The rename from `S7` to `S7a` is what forces that, rather than letting a stale
file quietly persist under a name that still matches.

**S1–S6's 486 stored runs are safe to reuse** — that is the practical payoff of
§5: bit-identical dicts, identical routing, identical cache keys, and a
bit-identical full dispatch run. So the outstanding work is **162 runs, not
648**. The runner already reports `done=486 todo=162 total=648`.

### PowerShell, on Nathan's machine

```powershell
cd "C:\Users\Nathans\OneDrive\Documents\Claude\Projects\AI Data Centers\Current V13"

# 1. Archive the 81 invalidated S7 runs (NOT delete - they are the 115-minute record)
New-Item -ItemType Directory -Force -Path ".\full\runs_archive_S7_115min"
Move-Item ".\full\runs\*__S7_Partial_SCRAM+Reconnect.json" `
          ".\full\runs_archive_S7_115min\"

# 2. Confirm: expect 486 remaining, 0 old-S7
(Get-ChildItem .\full\runs\*.json).Count
(Get-ChildItem .\full\runs\*S7_Partial*.json).Count

# 3. Whole falsification suite (not time-limited here; exercises the
#    suite-level state-leak detector, which the batched runs did not)
.\.venv-v13\Scripts\python.exe .\run_v13_regression.py

# 4. The sweep - 162 outstanding runs (S7a + S7b x 81 combos), resume-capable
.\.venv-v13\Scripts\python.exe .\run_v13_full.py

# 5. Rebuild the dashboard
.\.venv-v13\Scripts\python.exe .\rebuild_dashboard_v13.py
```

**Conservative alternative**, if you would rather not rely on the reuse proof:
archive the whole `full\runs` directory and let step 4 run all 648. It costs
~75 min instead of ~20. The proof in §5 is what makes the cheap path defensible,
but it is your call, not mine.

---

## 9 · What remains open

**F2-b was CLOSED on 27 Sep** — see `F2_b_closure_and_dispositions.md` for the three
scenario dispositions (S2 not-applicable, S4's falsified prediction, S7b's
architecture-blind adequacy layer) and for the scope limit that must travel with
every A/B figure. **The largest item it raises is proposed decision F-11: does S7b
credit the grid tie? It narrows A6.0-a's margin from 7.40 points to 1.05.**


| # | Item | Why it matters |
|---|---|---|
| ~~**O-1**~~ | **CLOSED BY ASSUMPTION 25 Sep — `A-W5-f`.** Nathan chose the **independent single-module branch**: `post_scram_frac = 0.75`, **231 MW**. *"lets assume the NuScale modularity wins on this specific one."* Provenance **`assumed`** — not derived, not sourced — and an explicit **departure from freeze memo §6's asymmetry rule**, recorded as one. **NuScale's S7b goes 8.8 FAIL → 100.0 PASS**; Natrium (43.2) and BWRX-300 (0.0) do not move, band width **0.0**, because a common-cause trip does not repeal decay heat. Both branches are now carried as a **band** on every run record. See `F2_c_prerun_fixes.md` §2.8 and `../Track A/A_DECISION_REGISTER.md` Rev 2.5. | **Closed by a choice, not by evidence.** The factor of 40 on NuScale's 24 h unserved energy has not been resolved — it has been *assigned a design basis*, with the other end of the band kept visible so the assumption can be tested later at no cost. The original text is preserved in the register entry. |
| **O-2** | **The 24 h lower bound is unsourced.** It contains an unpublished post-trip-review term (F0-a §5.2). | The horizon is swept, not chosen, so no result rests on it — but no result can be quoted as sourced either. |
| ~~**O-3**~~ | **CLOSED 24 Sep — `A-W5-c`.** S7b is scored on adequacy terms only. Inversion gone: 43.2 vs 57.4 (Natrium), 8.8 vs 64.2 (NuScale). §7.1. | Superseded by a live sub-item: **the `common_cause` scoring branch is a placeholder for F0-b and flips NuScale's S7b between 8.8 and 100.0.** |
| **O-4** | **Mode 3 (repair-limited) is in no layer of the model**, and per F0-a §5.3 it *dominates* expected unavailability. | Any availability figure built from S7a + S7b alone is **optimistic by an unquantified margin**. Must be stated wherever availability is reported. |
| **O-5** | **Station service is absent for NuScale and Natrium.** Reported as `None`, not zero. | Their firm output in §4 is optimistic by a few MW. Small, but it is an absent input masquerading as a modelled one. |
| **O-6** | **The adequacy layer evaluates from the fresh pre-trip design state.** An outage beginning from a depleted fleet is worse and is not covered. | Stated in the result as `evaluated_from`, not silently assumed away. |
| **O-7b** | **`A-W5-f`'s +9.12 points land on every NuScale combo** (`+91.2 × 0.75 / 7.50`). NuScale already led `avg_score` 75.9 to Natrium's 74.6, so the top rank does **not** flip — the lead widens to ≈10.4 points. | The shift is **larger than the 8.46-point S7 gap** behind **A6.0-a**, so A6.0-a must be re-read against the new sweep rather than carried forward. |
| ~~**O-7**~~ | **CLOSED 24 Sep — `A-W5-b`.** Weighted mean: S1–S6 = 1.00 baseline, S7a = S7b = 0.75, total 7.50, scram family **20.0 %** (14.3 % pre-split, 25 % naive). Nathan: the two scrams test genuinely different failure modes, so neither should be halved into insignificance, but two scenarios replacing one should not double the family's influence. | Map is `SCENARIO_WEIGHTS` in `smr_bess_sim_v13.py`, **one copy**, imported by both ranking producers. See §9.1. |
| ~~**O-8**~~ | **CLOSED 27 Sep.** The suite ran all **23** checks in ONE process with the leak detector live across every one — **23 PASS, 0 FAIL, 0 LEAK** — on the code as it stands after F2-c, F6 and A2.6-d. Log: `../logs/regression_v13_20260927_alarmfix.log`. | **Residual:** with no run store in that container `metric_budgets` took its one-fresh-S7 fallback, so the 648-record assertion rests on the separate store-wide budget pass. A full-store run on Windows is the cleaner evidence. |

### 9.1 · Where the weight map lives, and why there is only one

`SCENARIO_WEIGHTS` is defined **once**, in `smr_bess_sim_v13.py` beside
`ALL_SCENARIOS`, and is imported by both ranking producers:

* `generate_dashboard_v13.build_rankings` — `np.mean(scores)` →
  `weighted_avg_score(names, scores)`
* `make_v13_report` — `sum(sc)/len(sc)` → the same imported function

Two copies of a weight map would have been **frozen copy #7**; this project has
found six. If the import fails, `make_v13_report` **exits loudly** rather than
falling back to an unweighted mean, because a silent fallback would reintroduce
exactly the divergence between two ranking producers that O-7 exists to remove.

Keyed on the scenario **tag** (`short_name` up to the colon), so editing a
display label cannot silently change a weight. An unrecognised tag takes the
1.0 baseline **and is reported** by `scenario_weight_audit()` — a scenario
quietly weighting 1.0 because its name was mistyped is the same defect class as
a scenario quietly running inert.

**`make_v13_report`'s dataset predates the split.** `batch_v13_relay_results.csv`
is the 54-case relay study; its scenario column holds `s2` and `s7`, where `s7`
is the **retired 115-minute S7**, not S7a. Those legacy tags take the
**pre-split 1.0 baseline** — *not* S7a's 0.75, which belongs to one half of a
split that dataset does not contain — and the script now prints that its
rankings are not comparable with the post-split dashboard's.

## 10 · Portfolio note

This step is worth showing to an employer less for the scenario than for the
**amendment procedure**: a frozen input was changed, and the change came with a
register entry naming the invalidated results, a memo amendment, a
three-layer measured proof that the untouched inputs were untouched, a
statement of which guard moved and why it did not weaken, and a named weakness
(§7.1) that the work itself surfaced and did not bury. That is what change
control looks like in a design organisation, and it is rarer in student work
than any amount of simulation.

## References

`F_scope_and_S7_split.md` (decision F-1) · `F0_a_restart_distribution.md` §5.1,
§5.2, §7 · `f0a_split_derivation.json` · `A_W5_FREEZE_MEMO.md` §5, §9 ·
`A_DECISION_REGISTER.md` entry `A-W5-a` · `F2_a_grid_forming_cases.md` (proof
method) · `A1_5_tiers_and_critical_load.md` (hold rates) · `A5_2_scram_physics.md`
· artifacts: `f2b_prove_s1_s6.py`, `f2b_s1_s6_proof.log`,
`f2b_s7b_adequacy.json`, `f2b_budget_check_natrium.json`,
`smr_bess_sim_v13_pre_f2b_reference.py`
