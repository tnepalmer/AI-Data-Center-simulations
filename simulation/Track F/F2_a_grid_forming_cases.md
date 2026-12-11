# F2-a — The Grid-Forming Former Outside The One Cell Track C Measured It In

**Sub-step F2-a of Track F · simulation · 24 September 2026 · ANDES 1.10.1, pandapower 3.5.5**

> **Questions, in full — the three Track C could not answer:**
>
> 1. *What does the grid-forming former do under **S2**, grid islanding, where the synchronous machine
>    never trips?*
> 2. *What does it do with **NuScale**, where the machine is still running after the scram — does the
>    former help the governor or fight it?*
> 3. *What does it do at **partial campus load**, rather than at the full 250 MW?*
>
> **Why they were open.** `add_gfm_plant` landed in `andes_v13.py` with C2-int on 17 Sep, but
> `build_9bus` never called it. Every grid-forming result in this project was therefore measured in
> one hand-built cell — **BWRX-300 × S7 × full campus load** — and **the 567-run published sweep
> contains zero grid-forming cases.**

**Provenance classes used below:** `measured` (a number this note produced from a run) ·
`derived` (arithmetic on measured or pinned inputs, shown) · `sourced` (from an earlier
record, cited) · `assumed` (a choice, named as one).

---

## 1 · Result in one paragraph

The former **is not inert and it is not neutral**, but what it buys depends entirely on which axis the
case sits on. Under **S2** it improves the nadir by **+136 mHz** and cuts the over-frequency peak by
**−195 mHz**, while running at **0.134 pu** of its rating — it helps, but **neither arm needed help**:
no UFLS stage picks up with or without it. With **NuScale on S7** it improves the nadir by **+96 mHz**
and **does not fight the governor** — the machine's electrical output is within **0.33 MW (0.17 %)** of
the grid-following arm — but again neither arm trips a relay. At **partial campus load** the former is
the difference between an island and a diverged solver: the grid-following arm **does not converge**
and the grid-forming arm holds, at **0.465 pu** of rating. **Track C's finding that a former is
*necessary* generalises to every case where the machine's output collapses; Track C's ladder of
*ratings* does not generalise, because the rating that matters is set by the shed latency, and the
published S7 scenario sheds at 200 ms, not at the 20 ms Track C's ladder assumed.**

Two findings fell out that were not asked for and matter more than two of the three answers:
the **published S7 headline nadir for NuScale is a grid-reconnect artefact** (§7.1), and the
**relay loop is blind in exactly the cases F2 introduces** (§7.2).

---

## 2 · Method

1. Wired `add_gfm_plant` into `build_9bus` behind a flag that **defaults to OFF** (§3).
2. **Proved** the off path unchanged before running anything else (§4). Not asserted — measured,
   against a byte copy of the pre-change module.
3. Ran **four cases × two arms**, changing **one axis at a time** from Track C's cell, at parameters
   Track C had already chosen so the comparison is controlled rather than new (§5).
4. Ran the regression checks most likely to be disturbed (§8).
5. Reconciled the grid-following baseline against the published S7 runner, which is where §7.1
   came from.

**Nothing was tuned.** No parameter was adjusted to make a case interesting or to make one run. The
two non-converging arms are reported as non-convergent.

---

## 3 · What changed in the model

**One function, two keywords, both defaulting to off.** `andes_v13.py` · `build_9bus`:

```
def build_9bus(smr_key, ..., avr_enabled=True, bess_dynamic=True, tes_dynamic=True,
               gfm_slow_mw=None, island_meters=False):
```

| Keyword | Default | What it does when set |
|---|---|---|
| `gfm_slow_mw` | `None` | Adds `add_gfm_plant` at **bus 5 / plant bus 10** — the slow BESS's own host bus, plant bus and tie line — **in place of** the grid-following slow plant. The fast BESS at bus 8 stays grid-**following**. This is the exact arrangement every Track C grid-forming case and the `grid_forming_null` regression check were measured in. |
| `island_meters` | `False` | Adds `add_island_meters` (BusFreq at buses 8 and 5). **Forced on whenever `gfm_slow_mw` is set**, because without the meters `island_freq` falls back to `GENROU.omega` and a decoupled rotor reports a healthy number forever (C2.0-a). Exposed separately so a grid-**following** baseline arm can be measured on the **same signal** — otherwise the comparison is not like-for-like. |

**The value is an INVERTER rating, never a reactor rating** (Track C units rule). The three SMRs stay
at their published 308 / 300 / 345 MWe.

**Three things deliberately not done.** No default moved. No pinned constant moved
(`ANDES_TSTEP_SWEEP = 1/30`, `ANDES_TSTEP_GRIDFORMED = 1/240`, `SLOW_BESS_RATED_MW = 150.0`,
`DECAY_HEAT_FRACTION`, `SHED_POLICY` — all untouched). No scenario runner's default behaviour moved;
`run_s2_islanding` and `run_s7_scram` were not modified at all.

**Files:** `andes_v13.py` (patched) · `andes_v13.py.bak_F2a_20260924` (backup, Nathan's convention) ·
`andes_v13_pre_f2a.py` (**evidence, not a live module** — a byte copy of the pre-change file, kept so
the proof in §4 can be re-run; `cmp` confirms it is byte-identical to the backup) ·
`f2a_prove_offpath.py` · `f2a_cases.py`.

---

## 4 · How the off path was proved unchanged

567 published runs, two dashboards and four gate artifacts rest on `build_9bus`. The W5 freeze covers
load inputs and does not cover model physics, so this work is permitted — **but the burden is on the
change.** `f2a_prove_offpath.py` therefore does not inspect the diff. It **builds the same system from
both modules and compares them.**

| Layer | What it compares | Result (`measured`) |
|---|---|---|
| **1 — structure and parameters** | Every ANDES model, every device index, every parameter vector, over a grid of `build_9bus` argument combinations: 3 SMRs × improved/original × `bess_dynamic` × `tes_dynamic` × `avr_enabled` × 4 shunt sets × `LOAD_S7`/`LOAD_S2` | **384 argument combinations, 13,440 devices, 85,952 parameter vectors — ALL IDENTICAL** |
| **2 — the problem the solver sees** | Power flow + a 6 s TDS on both modules, traces compared **bit for bit**, not to a tolerance | `natrium`/`LOAD_S7` and `bwrx300`/`LOAD_S2`: 182 steps each, **t / f / v traces BIT-IDENTICAL** (nadir 59.989443 Hz and 59.995270 Hz, both arms) |
| **3 — end to end through a published runner** | `run_s7_scram("nuscale")` at its own defaults — relays, reconnect attempt, `h=None` → 1/30 s — run from **both** modules | **bit-identical**, 2109 steps, nadir **59.516779 Hz** both arms, relay-event lists equal |
| **4 — the flag is not inert** | Build with the flag ON | `REGF1` present at `Sn = 275 MW`; `BusFreq` 1 → 3; `REGCA1` 2 → 1 (fast BESS only) |

`metric_budgets` (§8) independently re-checks **all 567 stored run records** against their budgets and
passes, so the published data itself is also demonstrably untouched.

> **Why layer 2 exists separately from layer 1.** Structural equality of the inputs does not by itself
> prove the solver sees the same problem — ordering, device counts and base conversions all enter after
> `setup()`. Bit-identity of the traces does.

---

## 5 · The cases, and why these parameters

**Four cases, two arms each.** `gfm` = a 275 MW grid-forming inverter replacing the slow BESS.
`gfl` = the published grid-following slow BESS at 150 MW. Everything else is held at the published
value in both arms, including the island meters, so the frequency comparison is on the same signal.

| Case | Reactor | Scenario | Campus load | Axis changed vs Track C's cell |
|---|---|---|---|---|
| **A0** | BWRX-300 | S7 | 249.97 MW | *none* — **the anchor**, Track C's own cell re-run through the new flag |
| **A1** | BWRX-300 | **S2** | 127.10 MW | **scenario** — question 1 |
| **A2** | **NuScale** | S7 | 249.97 MW | **reactor** — question 2 |
| **A3** | BWRX-300 | S7 | **127.10 MW** | **load** — question 3 |

**Why 275 MW of inverter** (`sourced`, C2.4-a's ladder): 212 MW is the derived hard floor on current;
250 MW puts the 58.7 MW checkpoint **on** the UFLS pickup line and was recorded as uncallable;
**275 MW is the smallest rating at which "the checkpoint holds" is a measurement**; 300 MW is a margin
policy that is Nathan's to set, not the model's. 275 is the only rating in the ladder chosen *by
measurement*, so holding it fixed across all four cases makes these a controlled extension of Track C
rather than a new sweep.

**Why 127.10 MW for partial load** (`derived`, and this is a freeze question): it is **`LOAD_S2`**, an
existing frozen Track A load vector — **50.85 % of the 249.97 MW campus**. Inventing a load vector
would be a **new load input**, and the W5 load-input freeze was declared on 24 Sep. Combining two
already-frozen inputs is not. The tier split rides along with it rather than being re-proportioned by
hand.

**Solver step** (`pinned`): **every run here is at `ANDES_TSTEP_GRIDFORMED = 1/240 s`, passed
explicitly**, including the grid-following arms. Grid-formed cases are step-sensitive (C2.3-a); the
grid-following arms are not (Q13: nadirs move < 2 mHz, reproduced in §7.1 at **0.023 mHz**), so running
both at 1/240 s costs the `gfl` arm nothing and removes the step as a confound.
**`ANDES_TSTEP_SWEEP = 1/30 s` — the step every one of the 567 published results was computed at — is
not used here and was not touched.** Every run asserts its effective step from trace spacing, not from
the requested value; all report **0.0041667 s**.

**Scenario construction** (`sourced`, unchanged from the published runners): S2 = tie opens t=5 s, GPU
oscillation +30 % at t=15 s, −15 % at t=65 s, zero at t=95 s, `tf=100 s`. S7 = tie opens t=5 s, partial
scram t=10 s, deficit shed at t=10.2 s, `tf=40 s`, **no reconnect** — Track F's architecture has no tie
to reclose, and the reconnect is after the nadir in any case.

**The shed is identical in both arms by construction.** `_shed_deficit_mw` credits firm generation only
and does not credit storage, so the former's rating does not change it (`derived`):

| Case | post-scram firm gen | raw deficit | shed applied (clamped to the GPU tier) |
|---|---|---|---|
| A0 | BWRX-300, `post_scram_frac = 0.0` → 0 MW | 249.97 MW | **211.40 MW** |
| A2 | NuScale, `0.75 × 308` = 231 MW | 18.97 MW | **18.97 MW** |
| A3 | BWRX-300 → 0 MW | 127.10 MW | **100.00 MW** |

That is what makes the two arms a controlled comparison — and it also means **the former's extra
125 MW of rating buys no reduction in shed under the current scenario logic.**

**Relays: scanned, not actuated.** Each run is a single TDS; the finished trace is then scanned with
the project's own `_scan_relay_events` (continuous dwell ≥ 100 ms below pickup). Where a stage would
pick up, **the trace after that instant is an un-shed island and is therefore pessimistic** — C3's
relay work measured that a stage-1 shed *terminates* the excursion. Stated rather than hidden.

---

## 6 · Measured results

All frequencies from **BusFreq bus 8** (the island's own frequency) unless the row says rotor.
All values `measured`, 24 Sep 2026.

### 6.1 · The four cases

| | **A0** anchor BWRX × S7 × 250 MW | **A1** BWRX × **S2** × 127 MW | **A2** **NuScale** × S7 × 250 MW | **A3** BWRX × S7 × **127 MW** |
|---|---|---|---|---|
| | gfm / gfl | gfm / gfl | gfm / gfl | gfm / gfl |
| **survived** | **True / False** | True / True | True / True | **True / False** |
| island nadir (Hz) | 58.2463 / — | **59.8455 / 59.7095** | **59.7658 / 59.6698** | 59.0781 / — |
| island peak (Hz) | 59.9970 / — | **60.2373 / 60.4318** | 60.0129 / 60.0129 | 59.9987 / — |
| island settle (Hz) | 59.7867 / — | 59.9999 / 59.9813 | 59.7658 / 59.7362 | 59.8472 / — |
| V min (pu, buses 1–9) | 0.7266 / — | 0.9709 / 0.9717 | 0.9590 / 0.9607 | 0.8836 / — |
| V max (pu) | 1.0999 / — | 1.0152 / 1.0093 | 1.0074 / 1.0115 | 1.0400 / — |
| UFLS S1 dwell (s) | **0.2208** / — | 0.0 / 0.0 | 0.0 / 0.0 | **0.1625** / — |
| UFLS S2 dwell (s) | **0.1083** / — | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / — |
| machine P min (MW) | 0.00 / — | 110.17 / 109.71 | **189.84 / 190.17** | 0.00 / — |
| machine P max (MW) | 252.13 / — | 159.82 / 159.07 | 252.17 / 252.53 | 127.62 / — |
| former peak (MW) | **253.89** / — | 36.88 / — | 30.67 / — | 127.88 / — |
| former peak (pu of 275) | **0.923** / — | **0.134** / — | **0.112** / — | **0.465** / — |
| t above 1.2 pu (s) | **0.0** / — | 0.0 / — | 0.0 / — | 0.0 / — |
| grid-following slow BESS peak (MW) | — / *diverged* | — / 18.84 | — / 28.46 | — / *diverged* |
| fast BESS peak (MW) | 11.08 / — | 5.68 / 10.77 | 12.38 / 14.23 | 7.30 / — |
| runtime (s) | 24.3 / 5.0 | 69.4 / 63.9 | 27.4 / 33.0 | 24.2 / 4.5 |

Records: `f2a_A0_anchor_bwrx_s7_full_{gfm,gfl}.json` and the same pattern for A1/A2/A3.

### 6.2 · A0 — the anchor validates the wiring

Two independent cross-checks that the flag reproduces Track C's physics rather than something new:

* **Peak transfer 253.89 MW**, inside Track C's measured band of **253.80–253.91 MW** across all 54
  runs of the C2.4 sweep. Track C's prediction — *peak transfer is set by the NETWORK, not by the
  former* — holds in a different harness, at a different rating, under a different scenario
  construction.
* **The null test discriminates here too**: the grid-forming arm survives and the grid-following arm
  **does not converge**, which is `grid_forming_null`'s criterion, reproduced outside the regression
  suite.

**But the anchor also does something Track C's cell did not: it crosses both UFLS stages.** Track C
measured *"275 MW never crosses at all — dwell 0.0 ms."* Here, 275 MW gives **220.8 ms below 59.3 Hz
and 108.3 ms below 58.5 Hz**. The difference is **shed latency, not rating**: Track C's ladder was
measured with the **20 ms direct transfer trip** of decision C2.1-b, and **the published S7 scenario
sheds at t₀ + 200 ms**. Track C's own latency cliff (20 ms → +349 mHz; 100 ms → 58.5035 Hz, which *is*
stage 2's pickup; 200 ms → −1198 mHz) predicts exactly this regime. **This is the single most important
bounding statement in this note** — see §7.3.

### 6.3 · Question 1 — S2, grid islanding

**The former helps on both ends of the excursion and is needed on neither.**

* Nadir **+136.0 mHz** (59.8455 vs 59.7095) — `derived`.
* Over-frequency peak **−194.5 mHz** (60.2373 vs 60.4318) — `derived`. In S2 the *over*-frequency
  direction is the larger excursion, and it is the direction PRC-024 bounds at 60.6 Hz / 180 s. The
  grid-following arm sits **168 mHz** under that; the grid-forming arm **363 mHz** under.
* Settle **+18.6 mHz**, and the grid-forming arm settles at **59.9999 Hz** — effectively nominal.
* **No UFLS stage picks up in either arm**, so the improvement is margin, not survival.
* The former peaks at **36.88 MW = 0.134 pu** of its 275 MW rating. **A former sized by S7 is doing a
  37 MW job in S2** — roughly **7.5× oversized** for this scenario (`derived`).
* Where the improvement comes from: the former delivers **36.88 MW** where the grid-following slow BESS
  delivered **18.84 MW** — about **2×** into the same disturbance — while the fast BESS's contribution
  **halves**, 10.77 → 5.68 MW. The former takes over the fast duty.
* **It does not fight the machine.** The machine's swing is 110.17–159.82 MW with the former against
  109.71–159.07 MW without: **within 0.75 MW on a ~50 MW swing, 1.5 %.**

> **S2 answer, bounded honestly:** under grid islanding at 127.1 MW the former is a **margin
> improvement, not an enabling technology.** That is a different product claim from S7, and it is the
> first case in this project where the former's value is *quantified and small.*

### 6.4 · Question 2 — NuScale, machine still running

**It helps the governor. It does not fight it.**

* Nadir **+96.0 mHz** (59.7658 vs 59.6698) — `derived`.
* Machine electrical output at settle: **189.84 MW with the former vs 190.17 MW without — a difference
  of 0.33 MW, 0.17 %.** The former is **not** displacing the governor and the governor is **not**
  working against the former. It is additive.
* Qualitative change worth more than the 96 mHz: the grid-following arm **undershoots to 59.6698 Hz and
  recovers to 59.7362 Hz**; the grid-forming arm's **nadir and settle are the same number, 59.7658 Hz**
  — a monotone approach to the droop offset with **no undershoot at all**.
* Former at **30.67 MW = 0.112 pu** of rating, against the grid-following slow BESS's 28.46 MW. The
  former is doing very nearly the same job, slightly better.
* **Neither arm picks up a relay.** NuScale's post-scram deficit is only 18.97 MW because
  `post_scram_frac = 0.75` leaves 231 MW of firm generation running.
* Neither arm returns to 60 Hz inside 40 s: the secondary loop **freezes its integrator once the
  turbine is capped by a scram**, by design, so the island parks at a droop offset. Expected and
  documented behaviour, not a failure.

> **NuScale answer:** the former and a surviving machine **coexist without conflict**. But NuScale's S7
> is mild enough that the former changes no verdict — which is evidence *for* the F0 hypothesis that
> S7 stops discriminating between reactors, and **evidence against** the former being what makes
> NuScale survivable. NuScale survives S7 on `post_scram_frac`, not on the former.

### 6.5 · Question 3 — partial campus load

**At half load the former is still the difference between an island and a diverged solver.**

* Grid-following arm: **does not converge** (`TDSFailed: TDS did not converge`, 4.5 s). Grid-forming
  arm: holds, nadir **59.0781 Hz**.
* Against the full-load anchor: halving the campus raises the nadir by **+831.8 mHz** (58.2463 →
  59.0781), lifts V min from **0.7266 to 0.8836 pu**, and **removes UFLS stage 2 entirely** (dwell
  0.1083 s → 0.0 s). Stage 1 still picks up, at 162.5 ms of dwell.
* The former's loading scales with the load, not with its own rating: **0.923 pu at 250 MW, 0.465 pu at
  127 MW** — a ratio of **1.985** against a load ratio of **1.966** (`derived`). Peak transfer
  **127.88 MW** against a campus of 127.10 MW. Track C's *"the transfer is set by the network"* result
  holds at partial load, and it scales essentially linearly.
* **The current verdict holds in every grid-forming case run here**: 0.0 s above 1.2 pu, everywhere.

> **Partial-load answer:** the requirement for a former does **not** relax with load, but the *severity*
> does, roughly linearly. **A former sized for full campus load is not over-specified for partial load —
> it is simply lightly loaded there.** Nothing pathological appears at low loading: no windup, no
> limiter contact, no instability.

---

## 7 · Three things that were not asked for

### 7.1 · The published S7 headline nadir for NuScale is a RECONNECT artefact

The grid-following baseline arm gave an island nadir of **59.6699 Hz** where the published
`run_s7_scram("nuscale")` reports **59.5168 Hz**. Isolated one variable at a time
(`f2a_reconcile_published_s7.json`, all `measured`):

| h (s) | tf (s) | reconnect at t=50 s | rotor nadir (Hz) | island nadir (Hz) |
|---|---|---|---|---|
| 1/30 | 70 | **yes** — the published configuration | **59.516779** | 59.669859 |
| 1/30 | 70 | no | 59.663456 | 59.669859 |
| 1/30 | 40 | no | 59.663456 | 59.669859 |
| 1/240 | 40 | no | 59.663433 | 59.669832 |

* **The published number is the grid-reconnect swing at t = 50 s, not the scram at t = 10 s.** Removing
  the reconnect raises the rotor nadir by **146.7 mHz**.
* **The island's own frequency is 59.669859 Hz in every row** — identical to six decimals across step,
  horizon and reconnect. On reclose the slack bus pins bus 8 while the rotor swings against it, so the
  reconnect excursion is a **rotor** phenomenon the island bus never sees. Both signals are correct;
  they are measuring different things.
* Step sensitivity: **0.023 mHz** between 1/30 s and 1/240 s — Q13's grid-following result reproduced
  independently.

> **Consequence for Track F, and it is squarely in F2's scope.** F2 asks *what changes when the tie is
> gone.* For NuScale × S7 the answer is that **the published severity was partly the reconnect**, and in
> an islanded architecture **S7 is 146.7 mHz milder than the grid-parallel sweep reports.** This is a
> Track A / scoring question, not a Track C one, and **nothing was changed here** — the finding is
> handed over, not acted on.

#### SCOPE CORRECTION — added 2026-09-24 on independent check

The paragraph above over-reaches, and the correction matters because the claim as written would
call every published NuScale S7 nadir into question. It should not.

**What was independently measured**, directly from the stored run records in `full/runs/`
(`andes_trace`, which `run_tds` fills from `GENROU.omega` — the rotor signal, the same one
discussed above):

| | |
|---|---|
| NuScale × S7 records carrying a trace | **27** |
| Records whose trace minimum falls in the **scram** window | **27 of 27**, at t = 12.73–14.47 s against `t_event = 10.0` |
| Records whose trace minimum falls at or after t = 45 s (the reconnect) | **0** |
| Nadir range across those 27 | **58.9951 – 59.2170 Hz** |
| Records with a minimum within 10 mHz of 59.5168 Hz | **0** |

Spot check, `001__S7_Partial_SCRAM+Reconnect.json` (NuScale + SkelGrid supercapacitor 24 MW +
Megapack 30u): minimum **58.9981 Hz at t = 14.47 s**; the trace is flat at 59.2252 Hz from
t ≈ 45 s through t = 55 s. Nothing happens at the reconnect.

**So the finding is real but narrower than stated.** 59.5168 Hz is what the bare
`run_s7_scram("nuscale")` reference call produces, and in *that* configuration the reconnect
swing does set the rotor nadir. In the 567-run sweep it does not: every stored NuScale S7 run
is dominated by the scram, and all 27 are **deeper** than 59.5168 Hz. The difference is the
storage configuration — the reference call's arrangement makes the scram shallow enough for
the reconnect to become the minimum, and the swept combinations do not.

**Corrected consequence.** The reconnect artefact is a property of the **reference call used in
targeted studies**, not of the published sweep. Nothing in the 567-run results is invalidated,
and *"S7 is 146.7 mHz milder islanded than the grid-parallel sweep reports"* does **not** follow
for the sweep. What does follow, and is still worth handing to Track A: **a targeted-study
headline and a sweep record for nominally the same case can differ by 150 mHz for a reason that
is neither documented nor visible in either number**, and any write-up that quotes
`run_s7_scram()` alongside sweep figures is comparing two different things.

### 7.2 · The relay loop is blind in exactly the cases F2 introduces

`run_with_relays` scans the frequency trace returned by `run_tds`, which is **`GENROU.omega` — the
synchronous machine's rotor speed.** In A0 and A3 the BWRX-300 machine is capped to ~0 MW by the scram
but **is not tripped**, so the rotor decouples and coasts:

| Case | island nadir | rotor nadir | max divergence | relays on the island signal | relays on the rotor signal |
|---|---|---|---|---|---|
| A0 gfm | 58.2463 Hz | 59.9969 Hz | **1750.6 mHz** | UFLS_S1 @ 10.146 s, **UFLS_S2 @ 10.213 s** | **none** |
| A3 gfm | 59.0781 Hz | 59.9987 Hz | **920.6 mHz** | UFLS_S1 @ 10.171 s | **none** |

**The relay loop would report "no UFLS" for an island that crosses both stages.** This is the C2.0-a
trap, one layer downstream of where C2-int fixed it: `island_freq` was fixed, `run_with_relays` still
reads the rotor.

**It is an exposure F2 creates, not a defect in the 567 published runs.** The published sweep has no
island meters, and the grid-following arms that would expose it (A0 gfl, A3 gfl) do not converge — so
there is no published number to correct. In the grid-following cases that *do* converge the two
signals agree closely (A2: 31.5 mHz apart; A1: 62.0 mHz).

> **This must be closed before F2's islanded sweep publishes a UFLS column**, and closing it will move
> grid-following numbers slightly (A2's rotor and island nadirs differ by 6.5 mHz), so it is a
> re-baseline decision, not a bug fix. **Not touched here.** Same defect family as every other entry in
> §6 of the kickoff: *one decision landing in one layer and not the other.*

### 7.3 · The rating ladder does not travel; the latency cliff does

Track C's ladder (212 / 250 / 275 / 300 MW) was measured against a **20 ms** direct transfer trip. The
published S7 scenario sheds at **200 ms**. At 200 ms, a **275 MW** former at full campus load crosses
**both** UFLS stages (§6.2) — the regime Track C's own latency cliff predicts. **The binding variable in
the published scenario is shed latency, not inverter rating**, which re-states C2.4's *"20 ms of shed
latency is worth ~140 MW of inverter"* in a second, independent harness.

> **Q9 — can hall breakers or rack power capping act in 20 ms? — is confirmed as the highest-value open
> question in the project, and F2-a is the second independent measurement to say so.**

---

## 8 · Regression checks

Run individually with `--check=<name>` (a full in-process run does not fit the 180 s command cap —
a known, recorded limitation, not something this sub-step tried to solve).

| Check | Result | What it reported |
|---|---|---|
| `grid_forming_null` | **PASS** | grid-FORMING island survives True; grid-FOLLOWING null arm survives False |
| `island_freq_discriminates` | **PASS** | BusFreq moves 0.0070 Hz; GENROU.omega moves 2.13e-14 Hz; ratio 3.3e+11 |
| `solver_step_effective` | **PASS** | requested 0.008333 s, trace spacing 0.008333 s (old code would give 0.033333 s) |
| `storage_null` | **PASS** | nadir with droop 57.953 vs without 47.332 Hz (diff 10.621, need > 0.3) |
| `scenarios_not_inert` | **PASS** | 7/7 scenarios route to a disturbance |
| `storage_bidirectional` | **PASS** | S6 f_max 61.0712 Hz; fleet absorbs −75.46 MW |
| `shed_effective` | **PASS** | 70.8 MW at 250 → 0.0 at 125; legacy equivalence |d| = 0.00e+00 |
| `metric_budgets` | **PASS** | **567 stored runs: all 24 terms within budget** |

**8 of the 22 checks run, 8 PASS.** `metric_budgets` is the one that matters most for the freeze: it
re-checks every stored run record and passes, so the published dataset is demonstrably untouched.
**The remaining 14 checks were not run** and F2-a does not claim 22/22 — that claim belongs to a full
suite run, which is a Windows / single-process task per `00_INDEX_V13.md` §8.

---

## 9 · What this means for Track C

| Track C finding | Status after F2-a |
|---|---|
| A grid-forming former is **necessary** where the machine's output collapses | **GENERALISES.** Holds at full load (A0) and at half load (A3); in both, the grid-following arm does not converge and the grid-forming arm holds. |
| Peak transfer is set by the **network**, not by the former (253.80–253.91 MW) | **GENERALISES, and scales.** 253.89 MW at 250 MW campus, 127.88 MW at 127 MW campus — essentially linear in load. |
| The **current verdict** (1.2 pu) holds above 212 MW of inverter | **GENERALISES so far.** 0.0 s above 1.2 pu in all four grid-forming cases, at loadings from 0.112 to 0.923 pu. |
| The **rating ladder** — 212 / 250 / 275 / 300 MW, and "275 MW means no relay event" | **STAYS BOUNDED to its cell.** It was measured with a 20 ms shed. Under the published S7 scenario's 200 ms shed, 275 MW crosses both UFLS stages at full load. The ladder is a function of shed latency and cannot be quoted without it. |
| The former as the thing that makes the island survivable | **BOUNDED.** True for BWRX-300 (`post_scram_frac = 0.0`). **Not** what saves NuScale — NuScale survives on 231 MW of firm post-scram generation, and the former only adds 96 mHz of margin. |
| The former under **S2** | **NEW, and it bounds the product claim.** +136 mHz nadir, −195 mHz peak, at 0.134 pu of rating, with no relay pickup in either arm. **Margin, not survival.** |
| The former **fighting the governor** | **FALSIFIED, measured.** Machine output within 0.17 % (NuScale S7) and 1.5 % (BWRX S2) between arms. It is additive. |

---

## 10 · What remains open

1. **§7.2 — `run_with_relays` reads the rotor, not the island.** Must be closed before F2's islanded
   sweep publishes a UFLS column. Closing it is a **re-baseline decision** (it moves grid-following
   numbers by ~6.5 mHz), not a bug fix. **Highest-value item from this sub-step.**
2. **§7.1 — the reconnect artefact in the published S7 nadir.** Goes to Track A / scoring, and directly
   to A6.0-a: for the bare `run_s7_scram()` reference call NuScale's S7 rotor nadir is 146.7 mHz
   milder without the reconnect. **This does NOT carry to the 567-run sweep** — see the scope
   correction in §7.1.
3. **Relays scanned, not actuated.** A0 and A3's traces after the first pickup are un-shed and
   therefore pessimistic. The relay fixed-point loop at 1/240 s can take up to 4 TDS iterations and
   does not reliably fit the 180 s command cap; it was not run rather than run truncated.
4. **One rating only.** Every case here is at 275 MW of inverter. The ladder was not re-swept outside
   Track C's cell, and §7.3 says it should not be quoted outside it either.
5. **Only one partial-load point (50.85 %).** Whether the linear scaling in §6.5 holds at 25 % or 75 %
   is unmeasured. Two more runs would answer it; they were not run.
6. **S4 black start with a former is untouched** — the one genuinely new islanded transient per the
   kickoff, and the case where a grid-forming source is most obviously the enabling element.
7. **The shed logic does not credit the former.** `_shed_deficit_mw` credits firm generation only, so a
   275 MW former buys no shed reduction. Whether it *should* is a scenario decision (A4-c family), not
   a modelling one, and it is now a live question because grid-forming cases exist.
8. **Natrium was not run with a former.** A6.0-a's ranking question involves all three reactors; this
   sub-step covered two.

---

## 11 · Files

**Model:** `andes_v13.py` · `andes_v13.py.bak_F2a_20260924` · `andes_v13_pre_f2a.py` (evidence)
**Scripts:** `f2a_prove_offpath.py` · `f2a_cases.py`
**Records (this folder):** `f2a_A0_anchor_bwrx_s7_full_{gfm,gfl}.json` ·
`f2a_A1_s2_bwrx_island_{gfm,gfl}.json` · `f2a_A2_s7_nuscale_full_{gfm,gfl}.json` ·
`f2a_A3_s7_bwrx_partial_{gfm,gfl}.json` · `f2a_reconcile_published_s7.json`

**Reproduce:**

```
$HOME/venv13/bin/python f2a_prove_offpath.py
$HOME/venv13/bin/python f2a_cases.py --case A2_s7_nuscale_full --arm gfm
$HOME/venv13/bin/python run_v13_regression.py --check grid_forming_null
```

**No artifact was published or modified, and the sweep was not re-run.**
