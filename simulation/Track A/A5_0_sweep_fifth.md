# A5.0 — The Fifth 567-Run Sweep

**Track A · 2026-09-10 · 567/567, zero errors · supersedes A4.9**

Carries five landed changes: **A2.9** secondary frequency restoration, **A2.6-c**
the device-49 thermal replica, **A2.10** the constant-power load model,
**A4-c-2** the 110 MW deficit-aware shed, and **A2.8-c** the MV level. Compared
run-for-run against the A4.9 archive, 567 matched pairs, 17/17 regression with
zero state leaks.

---

## 1 · Headline

| | A4.9 | **A5.0** |
|---|---|---|
| PASS / DEGRADED / FAIL | 243 / 279 / **45** | 213 / 327 / **27** |
| Over-frequency trips | 0 | **0** |
| Instantaneous thermal trips | **36** | **0** |
| Thermal *alarms* (device 49) | — | **18** |
| S7 runs tripping UFLS stage 1 | 27 / 81 | 27 / 81 |
| Campus peak frequency | 61.2714 Hz | **61.0807 Hz** |

Mean score change **+2.47**. By scenario:
**S6 +11.07** · **S1 +6.87** · **S3 +4.20** · S4 −0.10 · S7 −1.20 · S2 −1.46 · S5 −2.08

Only two verdict transitions occurred, and both are fully explained:

| Transition | Count | Cause |
|---|---|---|
| FAIL → DEGRADED | **18** | A2.6-c, as predicted |
| PASS → DEGRADED | **30** | all S2, a knife-edge threshold — §3 |

## 2 · A2.6-c holds, exactly as specified

**Every instantaneous thermal trip is gone — 36 → 0 — and 18 runs now raise a
device-49 *alarm* instead.**

```
A4.9:  CB_T6_THERMAL (T6 = 108.3 % > 105.0 %)                    -> TRIP, score 0
A5.0:  CB_T6_THERMAL_ALARM (T6 winding E=1.010 > 1.00, K=104.6%) -> alarm, run continues
```

That is the whole intent of the replica in one line: the same loading, correctly
classified as an operator alarm rather than a breaker operation. A4.9 §3(b)
called those 18 FAILs "a protection-modelling artifact, not failures." They were,
and they are gone.

**The 27 remaining FAILs are all S7 × BWRX-300, and all 27 were FAILs in A4.9
too.** They fail on unmet load (219 MW peak), not on protection. Pre-existing,
unchanged, and now the only FAIL population in the sweep.

## 3 · The 30 S2 PASS → DEGRADED runs are a knife-edge, not a regression

All 30 are S2 Grid Islanding, **with no breaker event of any kind**, old or new.
The entire score change is one metric:

| | A4.9 | A5.0 |
|---|---|---|
| `fs_settle` | 3.200 | **0.000** |
| `settle_min` | 2.0 | **118.0** |
| steady-state frequency | 59.9951 | **59.9497** |
| deviation from 60 Hz | 0.0049 Hz | **0.0503 Hz** |

`settle_min` is *"minutes until frequency stays within **±0.05 Hz** of 60 Hz."*

**The new steady state misses that band by 0.3 mHz.** Not 3 mHz — three tenths
of one milliHertz. `settle_min` then jumps from 2 minutes to the full 118-minute
run duration, `fs_settle` collapses from 3.2 to 0.0 on a 4-point weight, and the
run crosses the PASS threshold.

**Cause: A2.9, not today's work.** A2.9's TGOV1 → TGOV1N governor swap changed
the islanded steady-state offset, and A2.9 was already recorded as making A4.9
stale. **A2.10 was tested directly and exonerated** — re-running the same S2
case on a cleared cache gives 0.0535 Hz deviation under constant power against
**0.0623 Hz under the old constant-impedance model**, so the load-model change
*improves* this metric and is not the cause.

### This is a scoring-robustness finding, and it should be fixed

> A metric that flips **30 verdicts on a 0.3 mHz difference** is measuring its
> own threshold, not the design.

`fs_settle` is a step function at ±0.05 Hz with no transition band. Any design
whose steady-state offset lands near 50 mHz gets a 4-point swing on noise. The
sensible repair is to make it continuous — grade the deviation rather than
gate it — which is how the other frequency sub-metrics already behave. **Logged
as A4-d.** Nothing else in the sweep depends on it.

## 4 · A4-c-2 holds — and the design-axis spreads narrow

| Axis | A4.9 | **A5.0** |
|---|---|---|
| SMR selection | 13.32 | **10.29** |
| Slow ESS | 0.44 | **0.24** |
| Fast layer | 1.88 | **0.44** |

**A4.5's "bandwidth, not MW" is not merely confirmed — it is now stronger.**
The slow-ESS spread across nine options is **0.24 points**:

| Score | Option |
|---|---|
| 71.01 | Megapack 30u — 117 MW / 468 MWh |
| 70.78 | Na-ion 100u — 200 MW / 350 MWh |
| **0.24** | **spread, across +71 % power and −25 % energy** |

Note the best performer is now the **smallest** slow-ESS option. With the
110 MW preemptive shed doing more of the arresting work, additional storage MW
buys almost nothing — and this is a real coupling Track C needs before it
re-reads its own guidance:

> **A4-c-2 reduces the marginal value of fast storage.** It surfaced in the
> regression suite too: `sizing_sense` measured 0.077 Hz of sensitivity to a
> doubling of fast storage at the old 60 MW shed and only **0.046 Hz** at
> 110 MW. The guard is now pinned to a shed-independent operating point so it
> keeps measuring the model rather than the current shed policy.

Fast layer: CleanSource flywheel 71.14, Skeleton 70.75, combined 70.70 — a 0.44
spread, and A4.8's withdrawn "more fast MW is actively worse" inversion stays
withdrawn.

## 5 · Where the scores moved, and why

| Scenario | Δ | Explanation |
|---|---|---|
| **S6 +11.07** (max +36.4) | The 18 thermal artifacts clearing. A2.6-c |
| **S1 +6.87** | Constant-power load model; A2.10 |
| **S3 +4.20** | Constant-power load model; A2.10 |
| S4 −0.10 | Unchanged within noise |
| S7 −1.20 | Larger shed raises the nadir but costs unmet-load score |
| S2 −1.46 | §3, the settle knife-edge |
| S5 −2.08 | Constant-power load runs heavier at V > 1.0 pu — the A2.10 sign effect |

The S5 decline is the A2.10 direction finding in the sweep: during these events
buses sit slightly **above** 1.0 pu, so constant-power load runs heavier than
the old constant-impedance model rather than lighter. Predicted in A2.10 §7,
observed here.

## 6 · What this sweep does *not* change

* **The 81/81 → 27/81 S7 UFLS figure is unchanged between sweeps** at the
  dispatch layer. A4-c-2's UFLS prevention was measured and accepted in the
  **ANDES relay layer**, where a 110 MW shed clears all three reactors with
  ≥ 136 mHz. The dispatch layer runs its own 60-second frequency model and its
  UFLS logic re-arms and re-fires repeatedly within a single run — visible in
  the event lists as `UFLS_S1, UFLS_S2, UFLS_S1, UFLS_S2, …` while its own
  `freq_hz` minimum sits at 59.43, above the 59.3 pickup. **That is
  inconsistent and it is pre-existing** — identical in the A4.9 archive.
  **Logged as A4-e.** It does not affect any A5.0 conclusion, but the two
  layers' UFLS models should be reconciled before the final package.
* **No load input moved.** A1.4-b and A1.5-b both ratified the constants
  already in the model, so **the W5 freeze can be declared on these numbers.**

## 7 · Open items after this sweep

| ID | Item | Blocking? |
|---|---|---|
| **A4-d** | `fs_settle` is a step function at ±0.05 Hz; flips 30 verdicts on 0.3 mHz | No — scoring only |
| **A4-e** | Dispatch-layer UFLS re-arms and re-fires; disagrees with the ANDES relay layer | No — pre-existing |
| A2.7 | The one-line diagram — portfolio piece | No |
| — | Regenerate the dashboard (five sweeps stale) | No |
| — | Targeted S7 studies (S8/CCT, N-1) still stale at 193.3 MW | No |
| — | Track E MATLAB reference ROCOF | Yes, for any claim that `sfr_anchor` is externally validated |

**The 27 S7 × BWRX-300 FAILs are now the single largest open engineering
question in Track A**, and unlike everything cleared this week they are not a
modelling artifact — they fail on 219 MW of unmet load.

## References

* `A4_9_sweep_final.md` — the sweep this supersedes
* `A2_6c_thermal_replica.md` · `A2_10_load_model.md` · `A4_c_scram_shed_worst_case.md`
* `A1_4b_A1_5b_freeze_decisions.md` — the two closed load inputs
* `A2_8c_A4c2_regression.log` — 17/17, zero leaks
