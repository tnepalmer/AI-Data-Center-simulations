# Code audit High findings H-1, H-3, H-4, H-5 — fixed 16 Oct 2026

Findings: `Claude outputs/code_audit_V13_2026-10-14.md`. H-2 was closed by A1.9 and the Track G re-run (15 Oct). These four are hardening: **none moves a published number**, and that is proved below. Reference copies of every edited file: `*_pre_H_reference.py`.

## H-1 — ANDES faults no longer become normal-looking runs; the cache is written atomically

- `smr_bess_sim_v13.run_scenario` no longer catches every exception from the ANDES pass and scores the run on the droop placeholder.
  - A genuine island collapse never reaches there: the pass returns it as `collapsed=True`, and A5.3 scores it FAIL.
  - Anything that does reach there is a fault. It is now raised, so the sweep drivers log `ERR`, write no record, and resume re-runs it.
- `v13_full_pipeline` writes every cache file (`.npz` trace, `.relay.json` sidecar) to a unique temp file and `os.replace`s it into place. This is atomic on NTFS and POSIX.
- A cache file that will not load is a miss: it is renamed `*.corrupt` and recomputed, never swallowed.
- The file is read into memory and closed before it is parsed. The first version parsed it in place, and on Windows a failed `np.load` kept the handle open, so the quarantine rename was refused. The new `cache_fingerprint` check caught this. A good cache file loads identically either way.
- **Inert:** all 9,018 live records are ANDES-validated or a recorded collapse. None ever came through the swallowed-error path.

## H-3 — the physics is in the cache key

- `v13_full_pipeline.physics_fingerprint()` hashes every upper-case scalar, tuple or dict constant of `andes_v13`, `andes_base_v13`, `andes_dyn`, `andes_of` and `c2_1_former`. That is 98 constants: relay settings, UFLS stages, the ZIP load model, `SEC_*`, the solver steps, `SMR_PARAMS` and so on.
- Excluded:
  - per-run storage sizes, which are already in the key as MW;
  - non-physics constants: plot styling, paths, worker counts.
- Every fingerprinted module is imported explicitly, so the set cannot grow mid-process.
- `ACACHE_MODEL_REV` is for physics code changes the constants cannot see; bump it with such a change.
- `PUBLISHED_PHYSICS_FP = "bcaa7b26e1"` is the physics of the live stores.
  - At that state nothing is appended to the key, so every existing cache entry still hits.
  - Any other state appends `("fp", <hash>)` and misses.
- **Inert:** in the 45-run proof below the cache gained **0** entries (5,708 before and after). Every lookup hit.

## H-4 — one run-file name rule; `--emit-runs` cannot touch a run store

- `arch_v13.safe_run_name` is the one sanitiser. `run_v13_full`, `run_v13_arch`, `g3_catalogue` and `g5_gfm` import it; their four identical copies are removed.
- `rebuild_dashboard_v13 --emit-runs` used its own rule, which kept the `:` of "S1: …" (an NTFS alternate data stream). It also wrote stripped HTML-recovered records into `full/runs`.
  - It now writes them to `full/runs_recovered/` under the shared rule, marked `recovered_from_html`.

## H-5 — conditions travel at the top level; readers refuse what is missing

- **Writer:** `generate_dashboard_v13.collect_run_data` now writes:
  - `campus_halls` and `campus_mw`;
  - for S7b, `s7b_tie_credit` and `s7b_tie_region`, copied from the score.
- `run_v13_full` stamps `architecture = "A"`, as the other drivers already stamp their arm.
- **Readers no longer default a missing architecture to "A":** `generate_dashboard_v13.generate_html`, `gen_full_dash`, `gen_merged_dash`.
  - `generate_html` also refuses mixed S7b tie regions; before, it silently labelled them "none".
  - `gen_campus_dash` refuses a record without `campus_halls`; before, it defaulted it to the page's size.
  - Tested: both 8-hall stores render. A record with no architecture is refused, and so is a store with ERCOT and PJM-interim mixed.
- **Live stores stamped, add-only:** 2,817 records.
  - All three 8-hall stores: architecture and campus labels.
  - S7b records in the Track G stores: top-level tie fields, copied from their own `metrics`.
  - Nothing existing changed; the script refused any disagreement and found none.
  - Manifest: `logs/h5_stamp_manifest_20261016.json`.

## One fix to yesterday's A-imp change

`grid_import_mw` was being written as a series of zeros in architecture B, which never ties. It is now written only where import is possible. In B it is absent, not zero (AGENTS.md rule 4), matching the stored B records.

## Proof — 45 runs re-run on the new code, compared with the stored records

| Set | Runs | Result |
|---|---|---|
| 8 halls, architecture A (`full/runs`) | 24 | identical except the new top-level fields (architecture, campus, S7b tie) |
| 11 halls, architecture B (`full/runs_B_h11`) | 21 | 18 identical; 3 S7b identical except the new top-level tie credit |
| Cache | — | 0 new entries: every lookup hit |

## Regression

**30/30 PASS, no state leaks** (`logs/regression_v13_20261016_H_fixes.log`): the 28 existing checks plus the two below.

**Correction to earlier records.** The 14–15 Oct notes gave the suite as 26/26, then 27/27, and said one check "printed twice". That was a miscount:

- the suite had **27** checks, then **28** with `c1_freq_placement`;
- every line was a distinct check, and every check passed each time.

The totals in `A1_9_gpu_tier_rack_basis.md`, `C1_andes_window_fix.md`, `A_imp_grid_import.md` and `00_INDEX_V13.md` §17 have been corrected. No result changes.

## New regression checks

- **`store_integrity`** reads all 9,018 live records and asserts:
  - each is validated or collapsed (H-1);
  - each file is named by the shared rule, with no `:` (H-4);
  - each record carries the architecture and campus size of its store, and S7b top-level tie fields equal its metrics (H-5).
- **`cache_fingerprint`** asserts:
  - the fingerprint equals the published one. If an ANDES constant changes, this fails until the stores are re-swept.
  - a physics constant moves the fingerprint, and a per-run storage size does not;
  - a truncated cache file is a quarantined miss, not an exception.
