# A4.4 — The Clean Sweep, and What It Says

**Track A · Deliverable A4, final task** · **Date:** 2026-09-07 · **Status:** complete
**Script:** `Track A/a44_recompute.py` · **Raw:** `A4_4_recompute_output.txt`
**Includes decision A4-b** (`apply_a4b.py`, backups `*.bak_A4_b_20260907`)

567 of 567 runs, **zero errors**. Every cached ANDES result was stale twice over —
the cache key gained the disturbance signature and the parameters changed — so
this was a full re-simulation.

---

## 1 · The inertness is gone

| | Before A4 | After |
|---|---:|---:|
| Runs whose ANDES pass simulated nothing (< 50 mHz) | **405 of 567 (71 %)** | **0 of 567 (0 %)** |

Every scenario now produces a real transient, and the range is wide enough to
discriminate between them:

| | Scenario | Peak deviation, mHz | PASS | DEGRADED | FAIL |
|---|---|---:|---:|---:|---:|
| S1 | AI training surge | 479.6 – 741.2 | 0 | 81 | 0 |
| S2 | Grid islanding | 298.5 – 421.7 | 81 | 0 | 0 |
| S3 | Cooling failure | 116.6 – 172.9 | 81 | 0 | 0 |
| S4 | Black start | 896.7 – 1265.1 | 0 | 81 | 0 |
| S5 | Inference marathon | 135.0 – 165.8 | 81 | 0 | 0 |
| S6 | Training → inference | **1347.6 – 2069.7** | 0 | 81 | 0 |
| S7 | Partial SCRAM + reconnect | 749.1 – 1018.6 | 0 | 54 | **27** |

Overall: 243 PASS (42.9 %), 297 DEGRADED (52.4 %), 27 FAIL (4.8 %).
**All 27 failures are S7 × BWRX-300.**

---

## 2 · Decision A4-b applied — and the headline is restored

S7 now islands the **full 250 MW campus** rather than 77 % of it. Measured across
all 81 S7 runs, against the UFLS S1 pickup of 59.30 Hz:

| SMR | n | Nadir range | Worst margin | UFLS S1 |
|---|---:|---|---:|---|
| Natrium 345+155 MWe | 27 | 58.9814 – 59.1761 | −0.319 Hz | **all trip** |
| NuScale 4×77 MWe | 27 | 58.9897 – 59.2286 | −0.310 Hz | **all trip** |
| BWRX-300 300 MWe | 27 | 59.1918 – 59.2509 | −0.108 Hz | **all trip** |

**"All S7 runs trip UFLS stage 1" is now true across the entire sweep**, not just
at one default sizing — and it is true of a full-campus island, which is what the
project has claimed to be modelling all along. At the old 193.3 MW it would have
been false, with Natrium and NuScale clearing by 21 and 8 mHz.

S7's peak deviation rose from 706–756 mHz to **749–1019 mHz** with the full
campus.

**Caveat, and it makes these numbers conservative:** `_apply_scram_v12` still
applies a **hardcoded 60 MW GPU shed** ("pending Sprint-3b coupling"). At
193.3 MW that was 31 % of facility load; at 250 MW it is 24 %. A proportionally
scaled shed (~78 MW) would arrest the event sooner and improve every nadir
above. Scaling it belongs with A2.4, not here.

---

## 3 · The design-axis statistic, recomputed

The fast-layer trade study reported a mean-score spread of **14.2 / 2.8 / 0.27**
(SMR / slow ESS / fast layer) across all 567 runs. A4.0b found that number was
diluted by 405 runs in which no storage device could have influenced anything,
and recommended **dropping or re-scoping** it. That recommendation is now wrong:
those runs are live, so the number had to be **recomputed**.

| | | Spread now | Spread before | Change |
|---|---|---:|---:|---:|
| **All 567 runs** | SMR | **10.79** | 14.20 | −3.41 |
| | slow ESS | **0.33** | 2.80 | −2.47 |
| | fast layer | **0.35** | 0.27 | +0.08 |
| | *SMR : fast layer* | *31 : 1* | *53 : 1* | |
| **S2 + S7 only** | SMR | **31.86** | 35.00 | −3.14 |
| | slow ESS | **0.66** | 3.00 | −2.34 |
| | fast layer | **0.43** | 0.35 | +0.08 |
| | *SMR : fast layer* | *74 : 1* | *100 : 1* | |

### The result is the opposite of what the dilution argument predicted

A4.0b's reasoning was that the inert runs *understated* every storage axis. Make
the scenarios dynamic, the argument went, and storage should start to matter.

**It didn't. The slow-ESS axis collapsed by a factor of eight, from 2.8 points to
0.33.** Nine ESS options spanning 112 → 200 MW and 196 → 749 MWh — nearly 2× in
power and 4× in energy — produce mean scores of 71.56 to 71.82 on the pre-A4-b
run, a spread smaller than the rounding on a single score.

The previous ordering is also gone. Slow ESS used to beat the fast layer roughly
10 : 1 (2.8 vs 0.27); they are now **within noise of each other** (0.33 vs 0.35
across all runs; 0.66 vs 0.43 on S2 + S7). Do not read that as "the fast layer
won" — read it as *the scoring cannot distinguish storage configurations at all*.

### Two candidate explanations, and they need separating

1. **Physics.** The A4.2 events are fast — a 2 s job-launch ramp, a 4.1 s job
   drain, oscillations at 0.2–1 Hz — while the storage plant controller's
   REPCA1 PI has τ ≈ 2.2 s, a corner near **0.45 Hz** (Track E's MATLAB anchor).
   If the plant cannot respond inside the event, its *rating* is irrelevant and
   only its *bandwidth* matters. Every device would then look the same
   regardless of MW or MWh — which is what the table shows.
2. **The scoring function.** This project has been here before: the `fs_over`
   defect had four unclamped terms that inverted the fast-layer ranking outright.
   A score insensitive to a 4× change in stored energy deserves suspicion before
   it is believed.

**This is now the sharpest form of the question already open against C2** —
*"the fast-layer question may be bandwidth, not MW; raise before C2 spends hours
on MW sizing."* A4.4 turns that from a hypothesis into a measurement, and it
should be settled before C2 sizes anything. The test that separates the two
explanations is cheap: re-run one scenario with the REPCA1 plant PI time
constant swept, and see whether the score moves when bandwidth changes while
rating is held fixed.

---

## 4 · Over-frequency — a failure mode the model could not previously see

This section could not have been written before A4.0d. There was no
over-frequency element of any kind.

- **81 of 567 runs (14.3 %) cross an over-frequency threshold.** Every one is S6.
- **27 of those actually trip**, and they trip **IEEE 1547-2018 Cat III OF2** —
  62.0 Hz with a 0.16 s delay, short enough to fire inside the simulation window.

| S6, by reactor | f max | OF trips | Stage |
|---|---:|---:|---|
| Natrium 345+155 MWe | 61.3476 | 0 / 27 | — |
| NuScale 4×77 MWe | 61.4658 | 0 / 27 | — |
| **BWRX-300 300 MWe** | **62.0697** | **27 / 27** | **OF2_1547** |

**On BWRX-300, an ordinary training-to-inference transition trips the storage
inverters off the island.** Not a fault — a workload change. Worst margin across
the sweep is **−1.470 Hz**.

The margin distribution is strikingly bimodal: 486 runs sit between +0.17 and
+0.79 Hz of headroom, and 81 sit at −0.67 to −1.47. There is nothing in between.
S6 is not a marginal case; it is a different regime.

### ⚠ The trip is measured but **not scored**

`andes_of_trips` reaches the run record (A4.0d wired it through
`collect_run_data`) but **nothing in the scoring function reads it**. The 27 runs
where the inverters trip are scored DEGRADED — the same verdict as the 54 S6 runs
where nothing tripped at all.

That is a real gap and it is deliberately left open rather than silently closed:
wiring over-frequency into the score changes every weighted score in the project
and would require another full sweep. It should be a decision, not a side effect.
**Recommend it be taken together with the secondary-frequency-control requirement
(A4.0c), since fixing that would remove most of these trips anyway.**

---

## 5 · What A4.4 discharges, and what it leaves open

**Discharged**
- The all-567 design-axis statistic is recomputed, not dropped (§3).
- S1/S4/S5/S6 are genuinely dynamic scenarios now; report, map and dashboards
  should describe them as such rather than carry a disclaimer.
- Decision A4-b is applied, with the S7 array and `LOAD_S7` moving together and
  a regression guard falsified in **both** directions.

**Open, and each needs a decision**
1. **Secondary frequency restoration** (A4.0c). Still the largest finding: droop
   only, so the island parks off-nominal and PRC-024's 60.6 Hz / 180 s stage
   eventually trips the generator. → A2.
2. **`UV_TRIP_V_PU = 0.70` vs the ERCOT LEL ride-through envelope** (A4.1). → A2.3.
3. **Score the over-frequency trip** (§4). Costs another sweep; take it with (1).
4. **Bandwidth vs MW** (§3). Settle before C2 sizes storage.
5. **Re-run the targeted S7 studies** — S8/CCT, N-1, the single-25 MW-shed result
   were all computed at 193.3 MW and are now stale.
6. The **38 MB dashboard** can now be regenerated; it was correctly held until
   this sweep landed.

---

## 6 · Method note

The sweep died three times to container reclamation before completing. Detached
background processes do not survive the gaps between turns in this environment;
only foreground work progresses. It was finished in ten-minute foreground chunks
against the runner's own resume-on-file-existence check, which is what made that
recoverable at all. **Worth keeping: any long job here needs to be resumable at
the file level, not just restartable.**

Sweep parameters: ANDES 1.10.1, pandapower 3.5.4, 2 workers on 2 cores with BLAS
pinned to one thread each (pinning roughly doubled throughput — unpinned, two
workers on two cores gave almost no speedup over one).
