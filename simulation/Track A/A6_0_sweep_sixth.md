# A6.0 — The Sixth 567-Run Sweep

**Track A · 2026-09-10 · 567/567, zero errors · supersedes A5.0**

Carries A5.2 (scram physics), A4-c-3 (post-scram deficit shed), and A5.3
(island collapse as a recorded outcome). 19/19 regression, zero state leaks.

---

## 1 · The result is a clean, surgical change

| | A5.0 | **A6.0** |
|---|---|---|
| PASS / DEGRADED / FAIL | 213 / 327 / 27 | **213 / 327 / 27** |
| Verdict transitions | — | **zero** |
| **Island collapses recorded** | **0 — not representable** | **27** |
| Mean score change | — | **+0.39** |

**Every scenario except S7 is unchanged to two decimal places:**

| S1 | S2 | S3 | S4 | S5 | S6 | **S7** |
|---|---|---|---|---|---|---|
| +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | **+2.73** |

That is the headline, and it is the point. A5.2 corrected **scram** physics, and
S7 is the only scenario that scrams. Six scenarios moving by exactly zero is the
strongest available evidence that the correction went where it was aimed and
nowhere else — after a session in which three separate changes turned out to
have leaked into places nobody intended.

## 2 · The 27 failures are now recorded as what they are

| | |
|---|---|
| Island collapses | **27** |
| By reactor | **BWRX-300 × 27** |
| By scenario | **S7 × 27** |

Before A5.3 these were indistinguishable from runs where ANDES had simply not
executed — `andes_validated=False` covered both, and nothing in the scoring
function read it. They now carry `andes_collapsed=True`, a stated reason, and a
forced FAIL at score 0 that the dispatch layer cannot override.

The verdict was already FAIL by way of 247 MW of unserved load, so the *count*
does not move. What moves is that the record now says **the island died**, which
is a different engineering claim from "the load exceeded supply."

## 3 · S7 by reactor — the correction's real effect

| Reactor | A5.0 | **A6.0** | Δ | Verdicts |
|---|---:|---:|---:|---|
| **NuScale 4×77** | 57.31 | **64.42** | **+7.11** | 27 DEGRADED |
| Natrium 345+155 | 54.87 | **55.96** | +1.09 | 27 DEGRADED |
| **BWRX-300** | 0.00 | **0.00** | +0.00 | **27 FAIL — island collapse** |

**NuScale gains 7.11 points, and it was owed.** Its ANDES turbine cap had been
the shared 0.30 "stored steam" fraction while the dispatch layer credited three
of four modules at 0.75 — a factor of 2.5, in one layer only. Correcting it
lifts the S7 nadir 58.7988 → **59.9789**, and NuScale now rides through its own
N-1 without touching UFLS at all.

**Natrium gains 1.09 net of two opposing corrections.** Removing its TES double
count *cost* it 669 mHz of nadir; A4-c-3's better-sized shed gave more back.

## 4 · The SMR axis, and what it now means

| Axis | A5.0 | **A6.0** | Excluding S7 |
|---|---:|---:|---:|
| **SMR selection** | 10.29 | **11.30** | **2.65** |
| Slow ESS | 0.24 | 0.21 | 0.21 |
| Fast layer | 0.44 | 0.49 | 0.59 |

| Reactor | Mean, all 567 |
|---|---:|
| NuScale 4×77 | **75.37** |
| Natrium 345+155 | 74.33 |
| BWRX-300 | 64.07 |

The axis *widens* to 11.30 — the corrections separated the reactors further
rather than compressing them, because they removed a penalty NuScale did not
owe and a credit Natrium and BWRX-300 had not earned.

**Excluding S7 the three sit within 2.65 points**, unchanged. That decomposition
still says the same thing and it is still the actionable half: **BWRX-300 is not
dynamically inferior.** It trails on one axis only — surviving its own
contingency — and the mitigation is architectural.

## 5 · Storage: the conclusion holds and tightens

**Slow ESS spread: 0.21 points** across nine options spanning +71 % power and
−25 % energy. A4.5's *"bandwidth, not MW"* now rests on six sweeps and survives
every correction made to the physics underneath it.

Worth stating plainly, because it is the recommendation Track C acts on:

> Nothing in six sweeps has made storage **megawatts** matter. What has mattered,
> repeatedly, is whether storage can act at all — A4.7's charging defect — and
> now, whether it can **form** an island. Capability, not capacity.

## 6 · What this sweep does not resolve

* **A5.1-a — the 115-minute island duration.** A5.2 partly answers it for
  BWRX-300: the island collapses in seconds, so duration is not that reactor's
  binding assumption. It remains binding for the *mitigation* question.
* **A4-d — `fs_settle` is still a step function** at ±0.05 Hz. It moved no
  verdict this time, which is luck rather than evidence.
* **A4-e — the two layers' UFLS models still disagree.** Pre-existing, and it
  affects no A6.0 conclusion.
* **A5.2-a — the BWRX-300 house load** rests on a 316/300 gross-net pairing
  that neither source states.

## 7 · Status

**No load input moved. The W5 freeze can be declared on the constants in the
model**, and every freeze-critical decision is closed.

The single design conclusion this sweep exists to support:

> **A single-unit reactor architecture requires grid-forming storage, or it has
> no island.** 27 of 567 runs demonstrate it, and they are the only runs in six
> sweeps whose failure survived diagnosis.

## References

* `A5_2_scram_physics.md` — the correction this sweep carries
* `A5_1_s7_bwrx_failure.md` — the failure it quantifies
* `A5_0_sweep_fifth.md` — the sweep this supersedes
* `A_DECISION_REGISTER.md` Rev 2.0 — every decision and every withdrawn claim
* `A5_2_regression.log` — 19/19, zero leaks
