# F-lbl — the grid-parallel labelling sweep

**Track F · closed 2026-09-24 · projected 2 h**

## Why

Per the kickoff: the current dashboard becomes **the grid-parallel dashboard**, and every
existing artifact, figure and write-up that currently says nothing about grid mode must
start saying **grid-parallel** explicitly. *Cheap now; expensive the moment F2 produces its
first number* — because from that point two architectures coexist and any unlabelled result
is ambiguous.

The architecture being labelled is the 2026-09-03 decision: **grid-parallel, behind-the-meter,
with islanding capability**; dynamic scenarios run islanded.

## What was changed

Generators first, because they are the source of truth, then the artifacts re-rendered from them.

| File | Change |
|---|---|
| `generate_dashboard_v13.py` | `<title>` → "… — {DASHBOARD_VERSION} · grid-parallel"; H1 carries a GRID-PARALLEL tag; subtitle gains an explicit architecture statement naming Track F as the separate islanded comparison; new chipbar chip "grid-parallel (BTM + islanding)"; footer says "grid-parallel architecture" |
| `make_validation_dashboard.py` | title and H1 → v13 + GRID-PARALLEL, plus an architecture line under the H1. (Also corrected two stale `v12` strings.) |
| `make_v13_report.py` | title and H1 → v13 + GRID-PARALLEL |
| `make_v13_plots.py` | figure titles qualified grid-parallel |
| `README_V13.md`, `TRADE_STUDY_fast_layer.md`, `00_INDEX_V13.md` | architecture banner after the H1. README H1 also corrected from "Version 12" to "Version 13" |

**Re-rendered, not re-run** (per `dashboard-rerender` practice — labels are a render-layer change):

* `validation_dashboard_v13.html` — regenerated from its script.
* `dashboard_v13_full.html` — rebuilt with `rebuild_dashboard_v13.py`, which recovers the
  inlined data and re-renders. **Integrity verified:** 567 runs / 81 combos / 7 scenarios /
  81 rankings recovered, and the `rankings` and `summary` blocks are **byte-identical**
  before and after. No simulation was re-run and no metric changed.
* `dashboard_v13_full_STANDALONE.html` — rebuilt from the new render by inlining
  `full/plotly-2.35.2.min.js`.

## A stale figure this sweep caught

`TRADE_STUDY_fast_layer.md` — a paste-ready report section — still quoted
**340 / 198 / 29 and "Natrium … at 80.0"** from the 2026-08-31 dataset. Current measured
values from `batch_v13_full_results.csv` (A7.0, 17 Sep) are **213 / 327 / 27**, top
configuration **NuScale 4×77 + CleanSource flywheel 42.5 MW + Megapack 48u at 75.9**.

A SUPERSEDED note now carries both, dated. The numbers were **not** silently swapped: the
document was written against the older dataset and is not re-derived against A7.0. The
fast-layer recommendation is unaffected — the flywheel still heads the ranking — but the
reactor at the top changed, which is a Track A / A6.0-a matter, not a fast-layer one.

This is the same underlying gap as the missing A7.0 write-up that A6.0-b requires.

## Not changed, deliberately

* **The `v12` label inside previously rendered artifacts is a separate question** from grid
  mode and is handled in `00_INDEX_V13.md` §7. Where an artifact was legitimately re-rendered
  here, it now carries v13 because the generator does.
* Track A/C/F **notes** are dated records and were not rewritten.
* `archives/` and `Current V12/` were not touched.

## Exit

Every current dashboard, figure, generator and top-level write-up states the architecture
explicitly. A reader landing on any of them cannot mistake a grid-parallel result for an
islanded one. **F-lbl is closed.**
