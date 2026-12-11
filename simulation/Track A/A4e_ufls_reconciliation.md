# A4-e: the two UFLS models, reconciled (7 Oct 2026)

**Closes open question A4-e**, "Reconcile the two UFLS models." The 60-second dispatch layer and the ANDES transient layer each carry their own under-frequency load shedding.

## What was already reconciled before today

| Setting | ANDES relay layer | Dispatch layer | Status |
|---|---|---|---|
| Stage-1 / stage-2 pickup | 59.3 / 58.5 Hz | 59.3 / 58.5 Hz (`FREQ_UFLS_S1/S2`) | **identical** |
| Delay | 6 cycles (D-6) | none needed: a 60 s step below pickup is sustained far past any permitted delay (D0-b correction) | **consistent by construction** |
| Does it reach the score? | **yes since A4-e (1 Oct):** relay events are hard `cb_events`, charged under D-4 | yes, always | **closed 1 Oct** (`Track D/a4e/A4e_result.md`) |
| **Block size** | **10 %, then a further 15 %** of facility load (25 % cumulative) | **7 %, then 14 % cumulative** | **the one remaining difference** |

## The block-size difference, measured

`smr_bess_sim_v13.UFLS_DISPATCH_SHED` was added as a tunable. Its default is `(0.07, 0.14)`, which is the published value, so nothing changes unless it is set.

`Track A/a4e_recon_test.py` re-ran a **stratified sample of 29 catalogue runs**:
- one per store × scenario × reactor where the dispatch layer fires UFLS;
- stores at 7, 9 and 11 halls, architectures A and B;
- scenarios S1, S4 and S7a.

Each run was done twice: at the published `(0.07, 0.14)` and at the ANDES-aligned `(0.10, 0.25)`. Nothing was written to a store.

| Check | Result |
|---|---|
| Harness reproduces the stored record at the published value | **29 / 29 exactly** |
| Verdict changes when aligned | **0 / 29** (every sampled run is already FAIL on a hard operation) |
| Weighted score change | **0.0 in 28 runs; +0.1 in one** (NuScale S7a at 11 halls, 6.5 → 6.6) |
| Unmet energy | **−8 to −15 %** in the 7 S7a runs that shed: shedding more, earlier, serves less unserved load. Raw score moves ≤ 1.5 points, all inside runs already floored by the penalty or the collapse |
| S7b | not affected: scored by the adequacy layer, which does not read the dispatch shed |

Of the 4,725 runs in the cloud stores, 2,300 carry a dispatch-layer UFLS event. **Every transient one of those is already FAIL.**

## Decision A4-e (recorded, not Nathan-gated: it moves nothing)

**The two layers stay as they are, and the difference is documented.**
- Aligning the dispatch blocks to 10 % / +15 % changes **no verdict** and at most **0.1 point** in the sample.
- Doing it now would put the code out of step with 8,370 stored records for a change below the scoring resolution.
- **The alignment lands with the next scoring re-sweep** (the A4-d `fs_settle` change, which needs a full re-sweep anyway): set `UFLS_DISPATCH_SHED = (0.10, 0.25)` in the same commit.

**Why this is not the defect family again:**
- the decision now exists in both layers;
- it is named in both;
- the difference is measured, so it is not silent.

That is the countermeasure this project adopted after A2.8-c and A2.10.

## Files

- `Track A/a4e_recon_test.py`
- `Track A/a4e_recon/runs_{A_h9,A_h11,B_h9,B_h7}.json` (+ `.log`)
- `smr_bess_sim_v13.UFLS_DISPATCH_SHED` (pre-change copy: `Track G/pre_G5_backup/smr_bess_sim_v13_pre_A4e_recon.py`)
