# Final processes — corrected re-sweep result (19 Oct 2026)

**Status:** the corrected re-sweep (section 4 of `FP_resweep_20261018.md`) ran to completion on the PC.
It is a **valid** result. Two findings below change Track G / G5 sizing before FP-6 can be rebuilt on it.

## 1 · Run record (EDT)

| Step | Finished | Result |
|---|---|---|
| Sweep of record + arms A/B | Sun 18 Oct 21:14–21:44 | 648 / 648 / 567 |
| 10 catalogue stores (A/B × 6,7,9,10,11) | Mon 19 Oct 02:50 | 648 or 567 each, 0 errors |
| 12 G5 stores (A/B × 6–11) | Mon 19 Oct 14:26 | 96 or 84 each, 0 errors |
| Count | 14:27 | 9,018 live records |
| Post-sweep regression | 14:49 | **42/42** |

- A-arm G5 stores at 6–8 halls took 171–207 min each; the time went on combo 085 (NuScale, no fast layer), whose island runs take 2–3.5 h before diverging. B-arm G5 stores take ~2.5 min because they reuse arm A's island windows (the same as in the first pass, 2.2 min).
- **Cache fix verified:** 2,773 ANDES windows were written after the reset (vs 112 in the discarded pass), every one stamped `fp = 1c847cb74c`; the 490 older unstamped entries were never read.

## 2 · What moved compared with the discarded first pass

| Store | Verdict flips | Mean score, stale → new |
|---|---|---|
| runs / runs_A / runs_B (8 halls) | 3 each | +0.1 / +0.1 / +0.2 |
| catalogue 6, 7, 9, 10 halls | 0–9 | within ±0.4 |
| **runs_A_h11** | **51** | 60.0 → **56.7** |
| **runs_B_h11** | **42** | 51.6 → **48.2** |
| runs_A_h9 / h10 / h11_gfm | 3 / 7 / 3 | 73.6→71.0 / 72.6→66.9 / 64.6→62.3 |
| runs_B_h9 / h10 / h11_gfm | 3 / 3 / 1 | 65.9→63.0 / 64.2→61.2 / 56.1→54.1 |

Reading: the dispatch-side FP fixes (already in the first pass) carried most of the change; the ANDES-side fixes (FP-1 0.187 pu main transformer and GSU, FP-3 REGF1L current limit) only bite where the island is weakest — the largest campus, and the smallest inverter or fast layer.

## 3 · Findings

**F-1 · 11 halls: NuScale + 24 MW supercapacitor now collapses.** Every NuScale | Skeleton SkelGrid 24 MW combo (all 9 bulk-storage options) collapses on S6, S7a and S7b in both arms (27 runs per arm; island TDS diverged). Zero-score runs at 11 halls: 54 → 90 per arm (the 54 are the known BWRX-300 scram collapses). Because the bulk size has no effect, this is set by the fast layer and network, not by energy. NuScale mean at 11 halls −7.7; BWRX-300 −2.7; Natrium +0.5. The 42.5 MW flywheel and the 66.5 MW hybrid still survive. **Result: at 11 halls the NuScale fast-layer minimum is above 24 MW.**

**F-2 · G5 NuScale, no fast layer, fails the scenarios of record at every campus size.** At 9–11 halls the ladder minimum (50 MW GFM) collapses on S6, S7a and S7b (score 0, island diverged). At 6–8 halls the 25 MW minimum collapses or runs away (085 S3/S6). The ladder minimum passes its ladder but not the scenarios of record — exactly the case `G5_DESIGN_MW` in `g5_gfm.py` was prepared for.

**F-3 · G5 BWRX-300 at 10 halls (350 MW GFM): S7b collapses** for all four fast-layer options (score ~75 → 0, CB tripped, island diverged). S7a is unchanged.

**Resolved:** 085 S6 scoring 0.0 with no peak at 7 and 8 halls is a recorded island collapse (`andes_collapsed`, hard FAIL), not a solver error being hidden.

## 4 · Next, in order

1. Decide whether `G5_DESIGN_MW` runs before FP-6 (F-2, F-3) — it writes to separate `_design` stores and leaves these stores untouched.
2. FP-6 rebuild on these stores; carry F-1 into the Track G fast-layer table at 11 halls.
3. FP-7 fault / CCT / N-1, FP-8 battery floor.

## Decision-log entry

- **Decision:** accept the corrected re-sweep as the FP sweep of record (9,018 records, 42/42).
- **Open:** whether the G5 minima published for NuScale (all sizes, no fast layer) and BWRX-300 (10 halls) stand as minima or are replaced by design values.
- **Revisit if:** the G5 design-value study shows a different collapse threshold, or a later physics change moves the fingerprint.
