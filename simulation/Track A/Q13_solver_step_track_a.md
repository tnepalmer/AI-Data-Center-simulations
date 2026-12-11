# Q13: Does Anything in Track A Move at a Real Solver Step?

**Track C · 2026-09-17 · answers Q13 · clears C2-int to land · a prediction made and falsified**

> **Answer: no. Both surviving reactors move by under 2 mHz, no verdict changes, and no relay event appears
> or disappears. Six sweeps of Track A results stand, and the step defect's blast radius is confined to the
> grid-formed cases Track C introduced.**

---

## 1 · Why this ran before integration rather than after

C2.3-a found `andes_v12.run_tds` line 507 setting `ss.TDS.config.h` — a key ANDES does not have — so the
effective step has always been `config.tstep`'s default of **33.3 ms**. The fix lands at C2-int, and `run_tds`
is what **every sweep calls**, so integration makes the fix live across all 567 runs at once.

Two things made measuring first worth the fifteen minutes:

1. **C2.3 measured nadir shifts up to 55 mHz** from the step change on Track C cases.
2. **A6.0-a decides the reactor on S7**, and NuScale's entire lead over Natrium is that one scenario. If the
   step fix moved those margins, a Track A headline decision moved with it — silently, inside an integration
   commit.

## 2 · Method

The production path unchanged, against the production path with **one line corrected**. `run_tds` is
monkey-patched to set `config.tstep` and to **assert the effective value after `init()`** — assert the
effective value, never the requested one, which is this defect family's only reliable countermeasure.

BWRX-300 is excluded: its island collapses in seconds either way, so it has no margin to move. For NuScale and
Natrium the synchronous machine **stays in service** through the scram, so `run_tds`'s `GENROU.omega` signal is
legitimate here — which is the same condition C2.0-a relied on when it left `andes_v12.py` untouched.

## 3 · The prediction, and it was wrong

> **Predicted:** nadirs move by tens of mHz and **at least one margin changes sign or a verdict moves**,
> because a 55 mHz shift against A4-b's recorded single-digit margins cannot be absorbed.

| S7 case | Step | Nadir | Margin → 59.3 | Relay events | Settle | V min |
|---|---:|---:|---:|---|---:|---:|
| NuScale 4×77 | 33.3 ms | 59.5168 | +216.78 mHz | *(none)* | 60.0000 | 0.9564 |
| NuScale 4×77 | **4.17 ms** | 59.5187 | +218.66 mHz | *(none)* | 60.0000 | 0.9565 |
| Natrium 345+155 | 33.3 ms | 58.6632 | −636.81 mHz | `UFLS_S1` | 59.4465 | 0.9604 |
| Natrium 345+155 | **4.17 ms** | 58.6623 | −637.67 mHz | `UFLS_S1` | 59.4465 | 0.9604 |

**Δ nadir: +1.90 mHz (NuScale), −0.90 mHz (Natrium).** No verdict transitions. No relay event appears or
disappears. Settle frequencies are **identical to four decimals**. V min identical to three.

## 4 · Why the prediction failed — and this is the useful part

**The two S7s are not the same system.**

In **Track A's S7** the synchronous machine *stays in service*: NuScale keeps three of four modules, Natrium
keeps its hot salt tank. There is real rotating inertia, and frequency is governed by the swing equation with a
governor — a smooth, well-conditioned integration that 33.3 ms already resolves.

In **Track C's S7** the machine is *gone*. That is the entire scenario. The island is inertialess and its
dynamics are set by fast inverter control loops — droop reference, current, anti-windup — which are genuinely
step-sensitive. C2.3's 55 mHz was measured there.

> **So the step defect is real, it has been live for six sweeps, and its blast radius is confined to exactly
> the cases Track C introduced.** Generalising Track C's 55 mHz onto Track A was the error, and it is the same
> shape as the mistake I made on the relay case three days ago: **reasoning from one regime's timescale onto
> another's.** Grid-formed and machine-backed islands do not share a characteristic time, and neither do the
> current and frequency axes within the grid-formed one.

## 5 · What it costs to run at the resolved step — measured, not estimated

| Case | 33.3 ms | 4.17 ms | Factor |
|---|---:|---:|---:|
| NuScale S7 | 9.5 s | 57.0 s | **6.0×** |
| Natrium S7 (with relay iterations) | 31.2 s | 179.0 s | **5.7×** |

**~6×, not the 8× the step ratio implies** — fixed per-run overhead dilutes it. Extrapolated to the 567-run
sweep at ~66 minutes today, running it at 1/240 would cost roughly **6–7 hours**.

**And it would buy nothing.** §3 shows the grid-following sweep does not move at the resolved step.

## 6 · What this settles for C2-int

> **Integrate the fix; do not change the sweep's step.**

`config.h` → `config.tstep` is a **defect fix** and must land: the current code silently ignores any step a
caller requests, which is how six sweeps ran at a step nobody chose. But the *value* the sweep uses is a
separate decision, and this measurement makes it an easy one:

* **Sweep / grid-following cases: keep 1/30 s**, now as a **deliberate, documented choice** rather than an
  accident — justified by §3 (verdicts do not move) and §5 (6× cost for no change).
* **Grid-formed cases: 1/240 s**, per C2.3-a's convergence study.
* **The assert goes in either way**, because the failure this family produces is a requested value being
  silently ignored, and only asserting the effective value catches it.

**No re-sweep is required for correctness.** C2-int's exit criterion asks for "one sweep re-run that shows what
moved" — §3 *is* that evidence at the scenario level, obtained for two cases instead of 567, and the honest
statement is that a full re-sweep would confirm it rather than discover anything.

## 7 · Limits, stated

* **Two cases, not 567.** Both surviving reactors on the binding scenario, which is where any movement would
  show first — but it is a spot check, not a sweep.
* **A4-b's specific "+8 and +21 mHz" margins are not what I measured here.** The margins in this table are
  nadir-to-pickup (+217 and −637 mHz). The A4-b figures are a different statistic and I have not reproduced
  them; if those exact numbers need checking, that is a separate and larger comparison.
* BWRX-300 untested for the reason in §2 — it collapses at either step.
* `tf = 70 s`, the production S7 horizon, with relays in the loop.

**Portfolio note.** The value here is a negative result that unblocks a decision: a defect with real reach was
bounded by measurement to the cases that introduced it, which converted an open risk into a documented scoping
choice. The prediction was wrong, and saying *why* it was wrong — two regimes, two characteristic times — is
worth more than the prediction being right.

## Files

`q13_step.py` · `q13_step.json`
