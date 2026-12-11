# Final processes — the first re-sweep, and why it has to run again (18 Oct 2026)

**Status:** the first FP re-sweep ran to completion on the PC (17–18 Oct) but **is not a valid
result**: it reused pre-FP ANDES windows. The cache defect is fixed and the corrected re-sweep is
prepared but **not yet run**. The inverter minima (fp_ladders) stand. Record of state; nothing on
the published map moves until the corrected re-sweep has run.

## 1 · What ran (times EDT)

| Step | Finished | Result |
|---|---|---|
| Backup + pre-sweep regression | Sat 17 Oct 21:05 | 41/41 |
| Inverter ladders (`fp_ladders.py`, direct time-domain runs, no cache) | Sat 17 Oct 23:56 | 18 minima → `Track G/g5_minima.json` (131 min) |
| 25 stores, 9,018 runs | Sun 18 Oct 12:03 | complete |
| Completeness count | 12:05 | done |
| Post-sweep regression | 12:25 | 41/41 |

### The inverter minima with REGF1L (FP-3) — these stand

| Reactor | 6 | 7 | 8 | 9 | 10 | 11 halls |
|---|---|---|---|---|---|---|
| BWRX-300 | 200 | 250 | **275** | 300 | 350 | **400** (was 300) |
| Natrium | 250 | 225 | 225 | 200 | 200 | 175 |
| NuScale | **25** (was 50) | **25** (was 50) | **25** (was 50) | 50 | 50 | 50 |

- NuScale 6–8 halls: 25 MW passes **only with the 25 MW fast layer**; 25 MW with no fast layer
  collapses on S6 at all three sizes.
- BWRX-300 11 halls: 300 → 400 MW. The current limit binds at the largest campus.
- Every other point is unchanged.
- The ladders are direct time-domain runs and never read the cache, so the defect below does not
  touch them.

## 2 · The defect: the re-sweep reused pre-FP transient windows

- The ANDES cache key carries the physics fingerprint **only off the published state** (H-3).
  The re-sweep moves `PUBLISHED_PHYSICS_FP` itself (232108d7cd → 1c847cb74c), so the new physics
  mapped onto **the same keys the old physics had written**.
- Every run whose loads matched an old entry got the **pre-FP window**. Only **112 windows** (the
  new inverter ratings) were computed fresh.
- So the **dispatch-side** fixes were applied (FP-2's settling time and aligned shed, FP-4's
  scoring of both extremes, the dispatch half of FP-1's OLTC), but the **ANDES-side** fixes mostly
  were not: FP-1's 0.187 pu main transformer and GSU, and FP-3's current limit, outside the 112.
- The post-sweep 41/41 did not catch it: no check compared the physics a window was computed under
  with the physics reading it.

**Fix (`v13_full_pipeline._cache_entry_current`).** Every cache entry now stores the fingerprint it
was computed under; an entry with none, or a different one, is a miss. Regression
`check_cache_fingerprint` item 5 pins it (current entry hits; old-fingerprint and unstamped entries
miss; `_run_andes` writes the stamp).

## 3 · Found in the fresh windows: the current limit did not hold

18 grid-forming records — NuScale + the new 25 MW minimum with **no fast layer** (combo 085),
6/7/8 halls, A and B, scenarios S3/S6, S7a, S7b — ran with converter current of **6 to 150,000 pu**
after the first 100 ms, and no collapse check fired. REGF1L bounds the current *references*; in an
island the unit cannot hold, the network sets the current and it runs away. A real unit's
overcurrent protection would trip it.

**Fix (`v13_full_pipeline._gfm_limit_verdict`).** When the current stays above 1.2 pu × 1.005 after
the first 100 ms at the limit, `GFM_OVERCURRENT` is charged as a hard operation, as before FP-3.
Applied on every read, fresh or cached. Regression `check_gfm_limit_not_held` (new, suite now 42).

- The 18 records were moved to `full/_fp_limit_not_held_20261018/` (kept). Their verdicts were
  already FAIL on S3/S6/S7a (30.8–36.7); S7b scored 100 PASS on the adequacy terms.
- Their re-run was overtaken by section 2: the corrected re-sweep applies the verdict to every run.
- Prepared, not run: `G5_DESIGN_MW` in `g5_gfm.py` — a design-value study (e.g. NuScale at 50 MW)
  beside the minimum, into separate `_design` stores, for the case where the ladder minimum passes
  its ladder but not the scenarios of record.

## 4 · What has to run, in order (PC, nothing else running)

1. `python run_v13_regression.py` — the suite has not been run since the two code changes above
   (expect 42/42).
2. `python fp_resweep_reset.py` — moves the 25 stale stores to `full/<store>_FPstale_20261018`
   (kept) and the sweep / count / post-sweep markers to `logs/fp_stale_20261018/`. Leaves the
   regression, backup and ladder steps marked done (the minima stand) and `acache/` in place (old
   entries are now misses and are overwritten).
3. `python fp_resweep.py` — re-runs the 25 stores (9,018 runs) on fresh ANDES windows, then the
   count and the post-sweep suite.
4. FP-6 rebuild, FP-7 fault / CCT / N-1, FP-8 battery floor on the new stores.

**Expect a much longer run than the first pass**, which computed only 112 windows fresh.

## Decision-log entry

- **Decision:** discard the first re-sweep; re-run every store on fresh windows.
- **Alternatives:** keep the stores and recompute only windows affected by the ANDES-side fixes —
  rejected, because FP-1 changes the network for every run, so that set is all of them.
- **Revisit if:** never for this sweep; the fingerprint stamp prevents a recurrence.
