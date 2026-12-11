# Trade Study — Fast Energy Storage Layer Selection

> **Architecture: GRID-PARALLEL.** Every result in this document is for the
> grid-parallel architecture — behind-the-meter with islanding capability
> (decision 2026-09-03). The off-grid / islanded comparison is **Track F** and
> is reported separately. Labelled 2026-09-24 under Track F sub-step F-lbl.

*Team 22 · SMR Utilization in AI Data Center Microgrids · v12 dataset, 2026-08-31*
*Paste-ready report section. Source data: 567 runs (81 configurations × 7 scenarios), `full/runs/`,*
*Written against the 2026-08-31 dataset; see the SUPERSEDED note under Recommendation item 3.*
*re-run 2026-08-31 under the corrected scoring function.*

---

## Objective

Determine which fast-response storage layer best supports the microgrid through the two
dynamic disturbances — S2 grid islanding and S7 partial SCRAM with reconnect — and whether
deploying both technologies together is justified.

## Alternatives evaluated

| Option | Hardware | Rating | Response | Round-trip |
|---|---|---|---|---|
| Supercapacitor | Skeleton SkelGrid 2.0, 8 cabinets × 3 MW / 0.578 MWh | 24 MW / 4.6 MWh | < 1 ms | 97% |
| Flywheel | Active Power CleanSource HD, 9 groups × 7 units × 0.675 MW | 42.5 MW | 50 ms | 98% |
| Both | Supercapacitor + flywheel in parallel | 66.5 MW | < 1 ms | — |

## Method

Each option appears in 27 configurations (3 SMRs × 9 slow-ESS options). Comparisons are
**paired** — same reactor, same slow ESS, same scenario — so the fast layer is the only
variable. Frequency comes from the ANDES transient traces persisted per run, not from the
60-second dispatch grid.

## Result 1 — more fast power monotonically improves the frequency nadir

Paired S7 SCRAM comparisons, 27 pairs each:

| Comparison | Nadir change | Improved in |
|---|---|---|
| Supercapacitor → flywheel | **+0.090 Hz** | 27 / 27 |
| Supercapacitor → both | **+0.139 Hz** | 27 / 27 |
| Flywheel → both | **+0.050 Hz** | 27 / 27 |

The physics is unambiguous and monotonic in installed fast power: 24 MW → 42.5 MW → 66.5 MW
raises the mean S7 nadir 59.384 → 59.432 → 59.460 Hz. The cumulative frequency-deviation
integral improves in step (54.1 → 49.7 → 45.2 Hz-min).

## Result 2 — the score now follows the physics, after a scoring fix

The first pass of this study found the opposite: scores fell as fast power rose, losing in
27 of 27 paired cases. That was traced to an unclamped scoring term, since corrected.

`fs_over` carries a documented 4-point budget but was floored at zero without an upper cap:

```python
fs_over = 4.0 * max(0.0, (60.3 - f_max_hz) / 0.3)     # before — reached 14.6
fs_over = 4.0 * min(1.0, max(0.0, (60.3 - f_max_hz) / 0.3))   # after
```

Any run whose frequency stayed below nominal scored above full marks — up to **14.6 against a
4-point allowance** — on exactly the **81 S7 runs**, where an islanded microgrid never recovers
to 60 Hz. Since better fast-layer support recovers *closer* to nominal, the inflated term
rewarded the weaker configuration. Three further terms (`fs_under`, `vq_ac`, `vq_gpu`) shared
the same unbounded form without currently triggering it; all four are now clamped.

The defect survived three versions because nothing downstream looked wrong: `cat_freq` peaked
at 24.9 of its 25-point budget and no total ever exceeded 100. A regression check now asserts
every one of the 24 scoring terms stays within budget.

Paired S7 comparisons under the corrected scorer:

| Comparison | Nadir | Score |
|---|---|---|
| Supercapacitor → flywheel | +0.090 Hz (27/27) | **+0.30** |
| Supercapacitor → both | +0.139 Hz (27/27) | +0.00 |
| Flywheel → both | +0.050 Hz (27/27) | −0.30 |

The perverse inversion is gone. Adding the flywheel to the supercapacitor is now
score-neutral rather than a 1.24-point penalty, and the flywheel's advantage over the
supercapacitor is positive on the mean — though concentrated rather than uniform (better in 6
of 27 pairs, so a few configurations account for most of the gain).

Fast-layer means across the dynamic scenarios, corrected: supercapacitor **58.89**,
flywheel **59.24**, both **58.97**.

## Result 3 — the fast layer is a second-order decision

Across the dynamic scenarios, the spread attributable to each design axis:

| Design variable | Score spread | Range |
|---|---|---|
| **SMR selection** | **~35 pts** | BWRX-300 → NuScale |
| Slow ESS selection | ~3 pts | Na-ion 100u → Megapack |
| Fast layer selection | **0.35 pts** | supercapacitor 58.89 → flywheel 59.24 |

Reactor selection dominates by roughly **fifty to one**. Every fast-layer option holds the
island; none of them rescues a poorly matched reactor.

## Recommendation

1. **Flywheel-only (42.5 MW).** It has the best corrected score, holds a nadir within
   0.05 Hz of the dual-technology configuration, and avoids a second technology stack —
   one controller, one maintenance regime, one spares inventory.
2. **Do not deploy both.** The dual configuration buys +0.05 Hz of nadir over the flywheel
   alone for 24 MW of additional equipment and a second control interface — a 0.30-point
   score cost under the corrected scorer. That is not a defensible return.
3. **Scoring defect corrected and the full sweep re-run** (2026-08-31). All 567 runs were
   regenerated under the clamped scorer rather than adjusted after the fact. Verdicts moved
   from 343/195/29 to **340 PASS / 198 DEGRADED / 29 FAIL**; the top configuration is
   Natrium + CleanSource flywheel + Megapack 48u at 80.0.

   > **SUPERSEDED — 2026-09-24.** The figures in item 3 are the 2026-08-31 (sixth-sweep-era)
   > dataset this document was written against. Two further sweeps have run since, and the
   > current results file `batch_v13_full_results.csv` (A7.0, 2026-09-17) measures
   > **213 PASS / 327 DEGRADED / 27 FAIL**, with the top configuration
   > **NuScale 4×77 MWe + Active Power CleanSource flywheel 42.5 MW + Megapack 48u at 75.9**.
   > The *reactor* at the top changed; **the fast-layer recommendation did not** — CleanSource
   > flywheel 42.5 MW still heads the ranking, so items 1, 2 and 4 stand as written.
   > Note also that the top three combos tie at 75.9 and differ only in the slow BESS, which
   > says the slow-BESS choice is not discriminating at the top of the ranking.
   >
   > **This document has not been re-derived against A7.0** — only the headline verdicts and
   > ranking have been re-measured. The full re-check belongs with the missing A7.0 write-up
   > that A6.0-b requires.
4. **Spend design effort on reactor selection, not the fast layer.** The 34.7-point spread
   is where the performance is.

## Assumptions and limits

- Ratings are manufacturer nameplate; no derating for temperature, age or auxiliary load.
- Cost is not modelled here. The recommendation rests on performance and system complexity;
  a $/kW comparison belongs in the economics track and could change the ordering.
- Nadir depth is exact in the persisted traces; **duration** resolves only to ~0.2 s.
- Conclusions are specific to the S2 and S7 disturbances as parameterised. The scenario
  magnitudes are engineering judgement, not measured data.
