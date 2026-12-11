# A6.0-a — The Recommendation Changed Reactor, Two Sweeps Ago

**Track A · 2026-09-11 · amendment to A6.0 · found by regenerating the dashboard**

The configuration dashboard was rebuilt from the 567 stored A6.0 run records.
Verdicts, collapse counts and axis spreads all reconciled exactly. **The
combination ranking did not.**

---

## 1 · What the project has been saying

> **Top combo:** Natrium 345+155 MWe + Active Power CleanSource flywheel
> 42.5 MW + Megapack 48u (187 MW / 749 MWh) — 80.0 avg, worst nadir 59.108 Hz.

That figure dates from the **31 August** re-run. It has been carried forward
into the project map, the trade study and every summary since.

## 2 · What the stored runs actually say

| Rank | Combination | Mean, 7 scenarios |
|---|---|---:|
| 1 | **NuScale 4×77 + flywheel 42.5 MW + TENER 64u** | **75.89** |
| 2 | NuScale 4×77 + flywheel 42.5 MW + Megapack 48u | 75.89 |
| 3 | NuScale 4×77 + flywheel 42.5 MW + Na-ion 100u | 75.87 |
| … | | |
| — | *best Natrium* — + supercap/flywheel 66.5 MW + Megapack 48u | 74.64 |

**The top five are all NuScale + flywheel.** The published figure is wrong in
three ways at once: wrong reactor, wrong fast layer, and a score (80.0) that no
sweep since August has produced.

## 3 · It flipped at A5.0, not A6.0

| Sweep | Top combination | Reactor |
|---|---|---|
| pre-A4.7 | Natrium + supercap/flywheel + Megapack 48u — 74.86 | Natrium |
| A4.7-only | Natrium — 70.70 | Natrium |
| A4.9 | Natrium — 73.29 | Natrium |
| **A5.0 (fifth)** | **NuScale + flywheel — 74.77** | **NuScale** |
| **A6.0 (sixth)** | **NuScale + flywheel — 75.89** | **NuScale** |

**Two sweeps, unreported.** Neither `A5_0_sweep_fifth.md` nor
`A6_0_sweep_sixth.md` states a top combination at all — both report verdict
counts, per-scenario deltas and design-axis spreads, which are the right
statistics for the questions those sweeps were asked, and none of which
surfaces a ranking change.

**This is a reporting defect, not a physics one.** The sweep write-ups measure
what changed; nothing measured *what the answer currently is*. A headline
recommendation went stale for four sweeps inside a process specifically built
to catch stale figures.

## 4 · But "NuScale wins" is the wrong conclusion to draw

| Scenario | NuScale | Natrium | BWRX-300 | Best |
|---|---:|---:|---:|---|
| S1 AI training surge | 73.13 | **73.98** | 69.87 | Natrium |
| S2 Grid islanding | 77.04 | **77.97** | 72.39 | Natrium |
| S3 Cooling failure | 82.47 | **82.60** | 82.08 | Natrium |
| S4 Black start | 71.08 | **71.63** | 70.29 | Natrium |
| S5 Inference marathon | 86.13 | **86.30** | 85.14 | Natrium |
| S6 Training → inference | **73.31** | 71.86 | 68.70 | NuScale |
| **S7 SCRAM** | **64.42** | 55.96 | 0.00 | **NuScale** |

**Natrium wins five of seven scenarios**, and leads the non-scram mean
**77.39 to 77.19**. NuScale's 1.04-point overall lead comes entirely from S7,
where it leads by **8.46 points** — enough to swamp five small losses.

So the correct statement is not that the recommendation flipped. It is:

> **The reactor ranking is decided by a single scenario**, and that scenario is
> each reactor's own largest single contingency.

Whether that is the right way to decide it is an engineering judgement, not a
score, and it should be made explicitly:

**For deciding on S7.** Riding through the loss of your own largest generating
unit without shedding revenue load is not one criterion among seven — it is the
availability case the whole facility exists to make. NuScale clears S7 with
**no UFLS at all** (A4-c-3); Natrium trips stage 1 and cannot be made not to
(110 → 170 MW of extra shed buys 97 mHz). A 0.2-point mean advantage in quiet
scenarios does not trade against that.

**Against deciding on S7.** An unweighted mean over seven scenarios is a score,
not a design criterion, and S7 is one scenario with one assumed duration
(115 min, still unjustified — A5.1-a). Natrium's losses elsewhere are real and
consistent: it is better in every quasi-steady case.

**Recommendation: decide on S7, and say so.** But record it as a decision with
alternatives, not as a ranking, because the ranking is 1.04 points wide on an
axis whose sub-components resolve to 0.21.

## 5 · What did *not* change

**Flywheel-only 42.5 MW holds.** Fast-layer means across all 567 runs: flywheel
**71.53**, supercapacitor 71.19, supercap+flywheel 71.05. It is also the best
fast layer within NuScale and within BWRX-300; within Natrium the spread is
**0.07**, which is indistinguishable. The trade study's recommendation survives
six sweeps and every physics correction.

**Slow ESS still does not matter — and the ranking is now inverted.**

| Slow ESS | Mean |
|---|---:|
| Megapack 30u — 117 MW / 468 MWh | **71.37** |
| Megapack 38u — 148 MW / 593 MWh | 71.35 |
| Megapack 48u — 187 MW / 749 MWh | 71.29 |
| … | |
| Na-ion 56u — 112 MW / 196 MWh | 71.16 |

**The smallest Megapack scores highest.** Spread 0.21 across options spanning
+71 % power and −25 % energy, and the ordering runs mildly *against* size. That
is not a result that says "buy the small one" — it says the axis is noise, and
slow-ESS sizing should stop being treated as an optimisation variable at all.
A4.5's *"bandwidth, not MW"* now has a sixth sweep behind it and a sign.

## 6 · Actions

1. **Corrected** in the project map and the freeze gate — the Natrium/80.0 line
   is replaced with the S7-decided framing above.
2. **Open a decision**, `A6.0-a`, in the register: *reactor selection is decided
   on S7 performance* — alternatives, assumptions and revisit conditions
   recorded, rather than inherited from a mean.
3. **Add the ranking to the sweep report template.** Every future sweep
   write-up states the top three combinations and flags a change of reactor,
   whether or not the sweep was about ranking.
4. **No load input moves. The W5 freeze is unaffected.**

## References

* `A6_0_sweep_sixth.md` — the sweep this amends
* `A5_2_scram_physics.md` — why NuScale gained 7.11 points on S7
* `TRADE_STUDY_fast_layer.md` — the fast-layer recommendation, which holds
* `A4_5_bandwidth_vs_mw.md` — the storage finding this strengthens
* `full/runs/*.json` — 567 records, the source for every figure above
