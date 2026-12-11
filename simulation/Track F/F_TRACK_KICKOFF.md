# Track F — Kickoff Note for the Track F Gate Chat

**Written 17 Sep 2026 at the end of the Track C chat · read this first in the new chat**

> **Purpose of this file:** the Track F chat opens cold. This is everything it needs that is not already in
> a project doc — the standing rules, the artifact URLs, what F0/F1/F2 are and how each one exits, and the
> traps this project has already paid for. Read `claude/F_scope_and_S7_split.md` alongside it for the
> decisions themselves.

---

## 1 · First action in the new chat

**Create the Track F gate artifact**, on the pattern of the Track C Ride-Through Gate. It is the
verification checklist Nathan works from, and the standing rule below attaches to it from creation.

| Artifact | URL | State |
|---|---|---|
| Project map (11 tabs) | `claude.ai/artifact/UtyG4Ms88iqZipkBz4YQAu` | **Rev41** = Version 34 |
| Track C Ride-Through Gate | `claude.ai/artifact/FJW51afmvTBY23Hjhqorin` | **Rev R** = Version 18 |
| Track A Freeze Gate | `claude.ai/artifact/93Vgu8nn5nbJ3VSqupLkZW` | Rev J |
| **Track F gate** | *does not exist yet* | **build it first** |

The map's share link is **pinned to a version** — Nathan must bump the pin after a republish or external
viewers keep seeing the old one.

## 2 · Standing rules (carried from Track C, all of them Nathan's)

1. **One chat per track.** All Track F work happens in the Track F chat.
2. **The Track F gate AND the project map's semester-workflow / open-questions tabs are updated after
   every decision point.** Not at the end — after each one.
3. **Write questions out in full.** Not "F0" alone — *"what is the distribution of time-to-reconnect after
   a scram?"* Numbers-only references make the record unreadable later.
4. **Units discipline.** Every MW figure states whether it is a **grid-forming inverter rating** or a
   **reactor rating**. The SMRs stay at their published 300 / 308 / 345 MWe and those numbers are never
   invented or adjusted.
5. **No manufactured deadlines and no unasked scope cuts.** State dependencies and triggers; do not
   propose trimming work because it looks tight.
6. **Never publish a figure that was not measured.** Budgets are labelled budgets. Hours that were not
   tracked are not reported (gate Rev Q exists because this was violated once).

## 3 · The three sub-steps, with exit criteria

### F0 — the scenario definition · W5

**Question:** *what is the distribution of time-to-reconnect after a scram, and what fraction of scrams
leaves a synchronous machine running?*

Two pieces:

**F0-a — the restart distribution.** Answered in *shape* already: it is **bimodal**. A prompt restart
needs the cause cleared *and* enough excess reactivity to override the xenon already building — at
end-of-cycle that window is effectively zero. Otherwise wait out the Xe-135 peak: **~11.3 h to peak at up
to ~~~2500 pcm~~ (corrected 7 Oct: ~4000 pcm post-trip peak, ~3000 pcm equilibrium, F0-d), ~20 h back to the equilibrium-at-power level, ~3 days to a small fraction**, plus the
post-trip review. What is owed is the **distribution**, sourced from open commercial literature — NRC,
INPO, EPRI, and licensee event reports for actual trip-to-sync times.

> **Source constraint:** open commercial literature only. Nathan is Navy nuclear-trained and his instinct
> here is a good prior, but nothing in the citation chain may depend on naval operating procedure.

**F0-b — the `post_scram_frac` cause table.** Replace one number per reactor with a distribution over trip
causes: independent single-module trip, common-mode plant trip, grid-side disturbance. NuScale's **0.75**
holds only for the first of those.

**Exit:** S7a and S7b have sourced durations, and `post_scram_frac` is a table with the probability mass
stated (or explicitly stated as unestimated, with the consequence named).

### F1 — adequacy and the N+1 reactor question · W6

**Question:** *with no interconnection, what covers refuelling (weeks) and forced outages?*

This is the piece that decides whether the islanded campus carries a **second reactor**, and it is the
single largest CAPEX consequence on the project. It is also why F runs before D: a cost model that cannot
represent two reactors gets rewritten, not adjusted.

**Exit:** a stated generation adequacy basis for the islanded architecture, with the reactor count, backup
generation MW and acceptable curtailment hours/year named as numbers Track D can price.

### F2 — the islanded sweep · W7

**Question:** *what changes when the tie is gone?*

**Most of this is not a re-run.** Per decision A4-a (3 Sep) the dynamic scenarios **already run islanded** —
a grid-parallel load step produces 6.45 mHz at +25, +100 *and* +200 MW, the numerical settling floor.

| Scenario | Islanded |
|---|---|
| S1, S3, S5, S6 | **reproduce** — do not re-run them to discover this; cite A4-a |
| S2 grid islanding | **becomes meaningless** — no grid to lose. Delete or replace. |
| S4 black start | **mandatory** — genuinely new transient |
| S7b | **no grid import across 24–72 h** |

**Fold in F2-a while the sweep is being set up:** the three questions Track C cannot answer — what the
grid-forming former does under **S2**, with **NuScale** (machine still present — does it help or fight the
governor), and at **partial campus load**. Today's 567-run sweep contains **zero grid-forming cases**;
`add_gfm_plant` exists in `andes_v12.py` but `build_9bus` does not call it.

**Exit:** the islanded column of the comparison exists, and the Track C results are either generalised or
explicitly bounded to the cell they were measured in.

### F-lbl — the labelling sweep · runs alongside, W5

The current dashboard becomes **the grid-parallel dashboard**. Every existing artifact, figure and
write-up that currently says nothing about grid mode must start saying **grid-parallel** explicitly.
Cheap now; expensive the moment F2 produces its first number.

## 4 · Schedule and the one trigger

| | Week |
|---|---|
| F0 + F-lbl | W5 — 21–27 Sep |
| F1 adequacy / N+1 | W6 — 28 Sep–4 Oct |
| F2 islanded sweep | W7 — 5–11 Oct |
| D1 CAPEX | W8–W9 |
| D2 / D3 | W10–W13 — unchanged |
| W14 | Thanksgiving buffer — **untouched** |

> **Trigger at the W9 gate:** if F is not complete, **cut F2's islanded sweep to the three scenarios that
> actually change and keep the adequacy answer**, which is the part Track D consumes. Stated now so it is
> not discovered in November.

**Entry criterion, on the record:** Track F's own 3 Sep rule was *W5 freeze held* ✓, *C2 landed* ✓, *and
the 7 h Rev C slack untouched* — **not met**. Overridden deliberately by Nathan on 17 Sep, not stepped
over.

## 5 · What F reuses, and where it lives

Everything: A1's load model, the 9-bus, the scenario set, the sweep harness, the scoring, the dashboards.
**The tie is already a modelled element that opens.**

| | |
|---|---|
| Device folder | `C:\Users\Nathans\OneDrive\Documents\Claude\Projects\AI Data Centers\Current V12\` |
| Model | `andes_v12.py` — grid-forming former, island meters and the pinned solver step all landed 17 Sep |
| Regression gate | `run_v12_regression.py` — **22 checks, 22/22, zero state leaks.** Keep it green. |
| Sweep | `run_batch_v9.py` / the A7.0 harness — 567 runs ≈ 66 min at the pinned step |

**Pinned constants that must not be changed casually:**
`ANDES_TSTEP_SWEEP = 1/30` — the value every one of the 567 published results was actually computed at.
`ANDES_TSTEP_GRIDFORMED = 1/240` — step-sensitive grid-formed cases pass this explicitly.

## 6 · Traps this project has already paid for

**The defect family — one decision landing in one layer and not the other.** Six instances so far, the
worst being the validation anchor drifting out of configuration with the model it validates, *in the
direction that made the validation look like a physics failure.* **Whenever F changes a scenario, a
constant or a switch, find every layer that carries it.** A4-e is still open precisely because two UFLS
models exist.

**Assert the effective value, never the requested one.** The solver step was written to `TDS.config.h` —
a key ANDES does not have — for six sweeps. `run_tds` now raises if the effective step differs from the
requested one. This is the only reliable countermeasure to this defect family.

**Counters must count their own rows.** Both the gate and the map have shipped a numerator bumped without
its denominator re-derived ("6 of 6" when there were 7 rows; "63 of 52 h"). **Derive totals from the DOM
or from the data, never hardcode them.**

**Artifact republish mechanics.** `Artifact read` returns only the head, and a publish is refused until
every line of the saved file has been Read — *unless* this session has already published that artifact,
after which republishes go straight through. Anchor matching on artifact HTML fails on literal
`str.count` because newlines appear where a grep shows spaces; use
`re.compile(r'\s+'.join(re.escape(x) for x in needle.split()), re.S)`.

**Verify renders headlessly.** Chromium is at `/opt/pw-browsers/chromium`; load the page, capture
`pageerror`, and read back the computed counters before publishing.

## 7 · The open questions F touches

From the map's **Open questions** tab (15 items, 7 design layers):

| ID | Owned by F |
|---|---|
| **F0** | the restart distribution |
| **F0-b** | the `post_scram_frac` cause table |
| **F2-a** | the former outside BWRX-300 × S7a |
| **F-lbl** | the grid-parallel labelling sweep |
| **A6.0-a** | *blocked on* F0 and F0-b — reactor selection |

**Two decisions are Nathan's and belong to Track C, not F:** **C2.1-a** (inverter rating — 275 / 300 /
250 + an accepted UFLS stage) and **C2.1-b** (the 20 ms direct transfer trip, under which sits **Q9** —
can hall breakers or rack power capping act in 20 ms, which nothing in the current scheme does).

## 8 · The hypothesis F0 exists to test

> If the transient survives regardless of reactor (grid-forming former) **and** the outage is covered
> regardless of reactor (grid import / backup generation / curtailment), then **S7 stops discriminating
> between reactors at all** — and reactor selection falls back to S1–S6, where **Natrium wins five of six**.

**Stated as a hypothesis, not a result.** If it holds, A6.0-a was mis-specified rather than undecided,
and that is a finding worth more than either answer.

## References

`claude/F_scope_and_S7_split.md` · `claude/C_discriminating_case.md` · `claude/C2_int_and_C4.md` ·
`claude/A6_0a_ranking_flip.md` · `claude/OUTSTANDING_settled_20260917.md` · project map Rev41
