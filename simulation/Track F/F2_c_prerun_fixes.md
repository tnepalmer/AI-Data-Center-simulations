# F2-c — Two Pre-Run Fixes: The Horizon On A Stored-Energy Credit, And The Signal The Relays Read

**Track F · 25 September 2026 · ANDES 1.10.1, pandapower 3.5.5**
**Both fixes amend §5 of a declared freeze. Registered as `A-W5-d` (TES credit
horizon) and `A-W5-e` (relay signal) — see `../Track A/A_DECISION_REGISTER.md`
Rev 2.4 and freeze memo §5.2.**

**Scope note, updated 25 Sep:** this note was written while the third pre-run
item — `post_scram_frac` — was still open. **Nathan decided it mid-session**, so
`S7B_SCORING_BRANCH` **is** now changed here, as **`A-W5-f`**, recorded in §2.8.
FIX 2 collides with the *other half* of that question — Natrium's decay-heat
floor — which remains **pending** and is left flat; §2.6 and **O-12** stand.

**Provenance classes:** `measured` (produced by a run in this note) · `derived`
(arithmetic on measured or pinned inputs, shown) · `sourced` (earlier record,
cited) · `assumed` (a choice, named).

---

## 0 · Result in one paragraph

**FIX 2 moved no number and was never going to.** The adequacy layer already
accounted Natrium's TES as *stored energy*; the 155 MW firm credit lives in the
transient shed policy, which is out of scope by instruction. What was missing was
the **horizon** — nothing in the model expressed one, so a 155 MW credit that is
sound for 2.0 h could be, and in freeze memo §5 effectively was, quoted as firm
at 24 h. The credit is now a function of the horizon, the frozen 70.8 MW shed is
reproduced **exactly** as its value below the tap-limited knee, and 360
pre-existing adequacy fields and all three reactors' S7b scores are unchanged
(`measured`). **FIX 3 moved numbers.** The relay loop now scans the island's own
frequency instead of the machine's rotor. Decomposed across four arms: the code
change is bit-identical, **adding the BusFreq meters is bit-identical**, and every
movement is attributable to the signal. The movement is **0 mHz for S1, S2, S3,
S5, S6**, **−6 to −7 mHz of nadir and +100 ms of UFLS pickup for S4** on all three
reactors, and **−49.5 mHz with +133 / +67 ms of pickup for Natrium × S7** at the
sweep's per-run storage ratings. **No UFLS stage set changed anywhere in the
published configuration, and no measured score, sub-term or verdict moved.** My
own F2-a claim that the 567 published runs are *unaffected* is therefore
**refuted in part and confirmed in part**, and §3.5 states which is which.

---

## 1 · Why these two, and why before the sweep

Both sit upstream of the 162-run re-sweep. Landing them after it would mean
running it twice; landing them separately would mean running it three times. That
is the whole of the scheduling argument, and it is the reason a re-baseline is
being taken deliberately now rather than discovered in the middle of a sweep.

---

## 2 · FIX 2 — a stored-energy asset was carried in the units of firm generation

### 2.1 The defect, stated precisely

The frozen shed policy A4-c-3 credits Natrium's 155 MW TES tap as **firm
generation**:

```
shed = 250 − 24.15 − 155 = 70.85 MW        (freeze memo §5: 70.8 MW)
```

Over S7a's island that is **sound**. The tank holds

```
E_TES = 155 MW × 5.5 h                   = 852.5 MWh        derived  (A-W5-g)
t_tap = 852.5 MWh / 155 MW               = 5.5 h             derived

        [SUPERSEDED 25 Sep by A-W5-g — was (0.70 − 0.20) × 1100 × 0.93
         = 511.5 MWh = 3.30 h, on three ASSUMED constants with no source.
         See §2.9.  Every figure in §2.3 below is the SOURCED one.]
```

and S7a's island is 2.0 h. Over S7b's 24–72 h it is not: the honest
horizon-averaged contribution is **21.3 / 10.7 / 7.1 MW**, so the firm credit is
overstated by **7.3× / 14.5× / 21.8×**.

**The defect is not the 155 MW figure.** It is that a *stored-energy* asset was
carried in the same units, and with the same permanence, as *firm generation*, and
that **nothing in the policy expressed a horizon** — so one number reads
identically at 2 h and at 72 h.

### 2.2 What I found that changes the framing

The instruction was to stop S7b using the nameplate tap. **S7b was not using it.**
Read from the code, not a write-up:

```python
firm_mw = floor − house_mw            # floor = scram_floor_mw; NO TES term
E_store = E_bess + tes_mwh            # the TES is ENERGY here, correctly
```

So the two accountings already sat in two different layers, one per layer, with
**no function connecting them and no horizon on either**. That is the real defect
and it is a worse one than the stated version, because it is invisible: each layer
is locally right.

### 2.3 What changed

`smr_bess_sim_v13.py`, adequacy layer only. **`andes_v13.py`'s
`_shed_deficit_mw` is untouched** — the transient layer and S7a keep the credit
they were measured with, as instructed.

```python
def tes_firm_equivalent_mw(tes_usable_mwh, tes_max_mw, horizon_h):
    return min(tes_max_mw, tes_usable_mwh / horizon_h)
```

The `min` is **not conservatism, it is the tap**: a tank cannot deliver more power
than its heat exchanger and turbine path allow, however much energy it holds. So
the credit is **flat at 155 MW out to the 5.5 h knee and falls as 1/T beyond
it** — which makes the frozen 70.85 MW a **special case of the new function
rather than a contradicted value**:

| Horizon | TES firm-equivalent | Shed = 250 − 24.15 − credit |
|---|---:|---:|
| 115 min (retired S7) | 155.00 MW | **70.85 MW** ← freeze memo §5 |
| 120 min (S7a, `A-W5-a`) | 155.00 MW | **70.85 MW** |
| 5.5 h (the knee, `A-W5-g`) | 155.00 MW | 70.85 MW |
| 24 h | 35.52 MW | 190.33 MW |
| 48 h | 17.76 MW | 208.09 MW |
| 72 h | 11.84 MW | 214.01 MW |

*(Figures updated 25 Sep for `A-W5-g` — §2.9. On the superseded assumed
capacity they were 21.31 / 10.66 / 7.10 MW and 204.54 / 215.19 / 218.75 MW.)*

All `measured` from the patched model.

The adequacy result now carries, per branch × per demand × per horizon:
`tes_firm_equivalent_mw`, `firm_equivalent_mw`,
`required_import_at_horizon_mw`, `unserved_mwh_firm_equivalent_view` and
`accounting_views_agree`; and at the top level `tes_credit_is_horizon_aware` and
`accounting_views_agree_all_horizons`.

### 2.4 The equivalence, computed rather than asserted

Two ways to account the same tank:

```
VIEW A  (this layer, unchanged)  unserved = max(0, (D − firm)·T − (E_bess + E_TES))
VIEW B  (the shed policy's units) unserved = max(0, (D − firm − P_eq(T))·T − E_bess)
```

They are **identical whenever `P_eq(T) = E_TES/T`**, i.e. at every horizon at or
beyond the knee; **below** the knee VIEW B is the conservative one, because the
tap binds. Since `S7B_HORIZONS_H = (24, 48, 72)` all lie beyond the 5.5 h knee,
the two
views agree exactly — `accounting_views_agree_all_horizons = True`, `measured` —
and **that is the proof that FIX 2 corrects a representation and not a number.**

A claimed identity that nothing evaluates is the failure mode this project keeps
finding, so it is **evaluated on every run** and surfaced as one top-level
boolean. **`False` there is a result to investigate, not a tolerance to widen.**

### 2.5 Measured consequence: none, and that is the point

PRE arm = `smr_bess_sim_v13_pre_f2c_reference.py`, a byte copy taken before the
edit; POST = the patched module. Same method as F2-a and F2-b: build the same
objects on both arms and compare every field.

| Reactor | Pre-existing fields compared | Moved | New | S7b score PRE → POST |
|---|---:|---:|---:|---|
| Natrium | 124 | **0** | 102 | 42.5 → **42.5** |
| NuScale | 118 | **0** | 92 | 8.7 → **8.7** |
| BWRX-300 | 118 | **0** | 92 | 5.6 → **5.6** |

**360 pre-existing adequacy fields, zero moved, zero missing.** (The scores here
are at a fixed 203 MW reduced-ops demand for a controlled comparison, so they sit
fractionally below the 43.2 / 8.8 the real runs give; what matters is that PRE and
POST are identical.)

### 2.6 What FIX 2 does NOT fix, and where it collides with `post_scram_frac`

**`scram_floor_mw` is credited exactly the way the TES was.** Natrium's 24.15 MW
is `345 MW × 0.07` — an ANS-5.1 decay-heat fraction evaluated **at the instant of
the trip** — and the adequacy layer carries it **flat across 72 h**. Decay heat
falls by roughly an order of magnitude over that span. So:

* the **same defect class** applies to the firm floor;
* it is worth **more MW-hours than the TES term** (24.15 MW × 72 h = 1,739 MWh of
  credited energy against the TES tank's 852.5 MWh — still more, even after
  `A-W5-g` raised the tank by 1.67×);
* and it is the term that hands Natrium `ad_endurance` **30/30** — "firm
  generation holds the held fabric indefinitely" — because 24.15 MW exceeds the
  18.4 MW held-fabric demand. On a decaying source that claim needs a horizon it
  does not have.

**The objection applies to Natrium's floor and NOT to NuScale's module credit,
and that distinction is the reason this section is narrower than "the floor is
credited wrong."** The two numbers differ **in kind**:

* **NuScale 231 MW = three healthy modules at power.** Genuinely firm, and
  genuinely **flat across 72 h** — a module at power does not decay. The open
  question about it is whether the siblings survive the event **at all**, which
  is a *binary*, not a horizon question. **`A-W5-f` (§2.8) answers that binary
  by assumption.**
* **Natrium 24.15 MW = ANS-5.1 decay heat at the instant of the trip.** A
  **decaying** source carried flat. The horizon objection applies here in full,
  and it is what the rest of this section is about.

**I have not touched Natrium's floor, and I am not going to.** `scram_floor_mw`
is `post_scram_frac`'s sibling; the module half of that question is now decided
(`A-W5-f`) and **the decay-heat half is a separate PENDING decision of
Nathan's.** **But fixing one and not the other is an inconsistency,
and it is recorded as one, in the code and here:** after FIX 2 the adequacy layer
discounts a stored-energy asset for the horizon and does not discount a decaying
one. That is strictly better than discounting neither, and it is not finished.

**This is the interaction the task asked me to flag rather than work around, and
half of it has since been decided.** `A-W5-f` fixes the *module-availability*
branch by assumption and leaves the *decay-heat* floor flat. **If the pending
decay-heat decision lands, it lowers Natrium's firm floor across 24–72 h while
leaving NuScale's 231 MW untouched — so it would WIDEN the gap `A-W5-f` opens,
not close it.** That interaction is on the record now, before either decision is
quoted anywhere.

### 2.7 The guard change, stated plainly

`shed_effective` gains a **horizon condition**. This is a **strengthening, not a
relaxation**: the 115-minute assertion `|shed − 70.8| < 3.0` is **untouched**, and
a second condition is added that the same arithmetic at 24 h must **not** return
70.8 MW. Every sub-condition is an **identity on derived quantities**:

1. the frozen figure is reproduced at 115 min and at 120 min;
2. at 24 h the credit **is** `E/T`;
3. the extra shed equals **exactly** the lost credit, `P_tap − E/T` = 133.69 MW;
4. below the knee the credit is flat at `P_tap`;
5. at twice the knee, `E/T` is **exactly** `P_tap/2`, by construction.

**The first draft of this guard failed**, and it is worth recording why: it
asserted `shed_24h > 3.0 × 70.8` and measured 204.54 MW, which is 2.89×. **The
model was right and the threshold was a number I picked.** A guard built on a
picked multiple tests the multiple, so all of them were removed in favour of the
identities above. A check that fails is a result.

### 2.9 · A-W5-g — the TES capacity is now SOURCED, and the model understated it

**This is the one amendment in the series that makes an input *better sourced*
rather than merely different**, and it happens also to be a correction.

| | Was | Now |
|---|---|---|
| Deliverable TES energy | `(0.70 − 0.20) × 1100 × 0.93` = **511.5 MWh** | **852.5 MWh** = 155 MW × 5.5 h |
| Provenance | **`assumed` ×3** — SOC window, tank size and RTE, none sourced | **`derived` from two `sourced` figures** |
| Hours at the 155 MW tap | 3.30 h | **5.5 h** (a **lower bound**) |
| `tes_firm_equivalent_mw` 24/48/72 h | 21.31 / 10.66 / 7.10 MW | **35.52 / 17.76 / 11.84 MW** |
| Nameplate overstatement | 7.3× / 14.5× / 21.8× | **4.4× / 8.7× / 13.1×** |
| Natrium full-campus endurance | 3.66 h | **5.17 h** |

**Sources, both fetched 25 Sep 2026, independent of each other:**

* Natrium is **345 MWe nominal, boosted to 500 MWe** — a **155 MW tap** — and the
  molten-salt store sustains that boost *"for **more than** five and a half hours
  when needed."* — ANS / Nuclear Newswire, article-490,
  `https://www.ans.org/news/article-490/terrapowers-natrium-pairs-a-sodium-fast-reactor-with-heat-storage/`
* *"a molten salt energy storage system that will allow **over five hours** of
  energy storage."* — World Nuclear News, *TerraPower, GEH introduce Natrium*,
  `https://world-nuclear-news.org/Articles/TerraPower,-GEH-introduce-Natrium`

**It is a lower bound.** Both sources say *"more than"* / *"over"*. 5.5 h is the
**floor** of the published claim, so **every Natrium adequacy figure downstream is
a floor** — carried in the result as `is_lower_bound: true`.

**Not double-discounted.** The published 5.5 h at 155 MW **already is** the usable
window from a charged tank — the SOC window and the RTE are inside it. Applying
the old 0.20–0.70 fraction on top would discount the same tank twice. A
partial-SOC case is kept as an **explicit, separately reported scaling**
(`tes_partial_soc_case`: 0.625 of the window = **532.8 MWh = 3.44 h**), clearly
labelled `assumed`, and **never folded into the headline**.

**One definition, not two.** `shed_effective` used to **recompute** the
deliverable energy from the class constants. That copy would have gone on testing
the superseded 511.5 MWh while the model used 852.5 — so it now calls
`tes_deliverable_mwh()`. **This would have been frozen copy #7; six have been
found in this codebase.**

**The frozen shed still reproduces exactly.** 115 min and 120 min both sit below
the (now *longer*) knee, so `shed_effective` measures **70.85 MW at both**, as
before. The transient layer and S7a are untouched.

#### Two caveats, recorded rather than buried

1. **The published 5.5 h is a PEAKING capability measured with the reactor
   RUNNING.** In S7b the reactor has **scrammed** and the salt loop has **no heat
   input**. The stored energy is what it is and the tap bounds the power, so
   `min(155, 852.5/T)` is defensible *arithmetic* — but **whether the turbine can
   actually hold 155 MW on stored heat alone, with no reactor input, is a design
   question neither source answers.** That is an `assumed` step sitting between a
   sourced figure and the use made of it, and it is the weakest link in this
   amendment.
2. **It presumes a charged tank at the moment of the trip.** The adequacy layer
   now takes the full published window (SOC 1.0); **the dispatch layer still
   initialises Natrium at `tes_soc = 0.70`** against the assumed 1100 MWh and
   0.93 RTE. **Two layers now hold two different numbers for one tank** — opened
   deliberately here, named as **O-15**, and not reconciled, because reconciling
   the dispatch integrator moves every Natrium dispatch result.

#### What it does to the scores

| Reactor | S7a | S7b before | S7b **after** | Δ | why |
|---|---:|---:|---:|---:|---|
| NuScale 4×77 | 64.2 DEGRADED | 100.0 PASS | **100.0 PASS** | 0 | no TES |
| Natrium 345+155 | 57.4 DEGRADED | 43.2 **FAIL** | **45.0 DEGRADED** | **+1.8** | all of it `ad_unserved` |
| BWRX-300 | 0.0 FAIL | 0.0 FAIL | **0.0 FAIL** | 0 | no TES |

**A verdict transition: Natrium × S7b, FAIL → DEGRADED, 27 runs.** Combo
`avg_score` moves **+1.8 × 0.75 / 7.50 = +0.18 pts** on Natrium combos only, so
NuScale's lead narrows **≈10.4 → ≈10.2** — a 1.7 % dent in a lead `A-W5-f` opened
by 9.12 points. **The ordering does not change.**

**And the finding that matters most here is a null result.** The whole gain is
`ad_unserved` (8.9 → 10.6 at a fixed demand). **`ad_import` and `ad_endurance` did
not move at all** — a **67 % increase in real storage energy moved
`ad_endurance` by exactly zero**, because that term is decided entirely by the
flat 24.15 MW decay-heat floor clearing the 18.4 MW held-fabric demand. The
term's own docstring calls it *"the only term in the whole sweep that tests
storage energy."* It does not. **That makes O-12 visibly less defensible than it
looked an hour ago**, and it is the strongest argument yet for taking the
decay-heat decision.

**And the new figure is 18 minutes of history worth updating:** F2-b §7.2 said
the TES empties at *"3.30 h = 198 min, eighteen minutes past the end"* of the
180-minute dispatch window. At 5.5 h = **330 min** it now outlasts the window by
**150 minutes** — so the dispatch layer cannot see the TES run out **at all**,
which **strengthens** the case for an adequacy layer rather than weakening it.

---

### 2.8 · A-W5-f — the cause branch, decided mid-session, as an **assumption**

**Decision (Nathan, 25 Sep 2026):** S7b's design basis is the **independent
single-module branch** — `post_scram_frac = 0.75`, **231 MW**, three of four
modules still at power. His words: *"lets assume the NuScale modularity wins on
this specific one."* **O-1 is closed by assumption, not by evidence.**

**Provenance: `assumed`.** Not `derived`, not `sourced`. Nobody has established
that three of four modules keep running through a **cause-unknown** event — that
is the whole of S7b's premise, and no vendor document, NRC filing or operating
record in this project supports or refutes it. The tag travels with the number:
the constant's own comment block, `adequacy_branch_provenance` and
`design_basis_provenance` on **every scored run and every stored run record**
(`generate_dashboard_v13.collect_run_data` was extended so it reaches the record
and not just the score dict), and every write-up that quotes it.

**It departs from freeze memo §6, and the departure is recorded as one.** §6:
*"where the error is asymmetric — headroom on one side, an unrecoverable
shortfall on the other — the design basis takes the conservative value and the
optimistic one is recorded as an upside to be earned, not assumed."* That rule
governed **A1.4-b** and **A1.5-b**. Nathan is departing from it here. Both sides,
as given, without argument from me:

* **For** — modularity is the thing NuScale is *for*. A four-module plant
  evaluated on the assumption that all four fail together has been evaluated as
  a single-unit plant, which is not the machine. S7b is one scenario of eight
  and the horizon is already swept, so the assumption is bounded.
* **Against** — the error is genuinely asymmetric. If three modules do not
  survive, the campus is dark for 24–72 h. This one assumption decides whether
  NuScale wins or loses the scenario.

**Both branches are reported as a band** (`measured`, sweep path, Natrium/NuScale/
BWRX-300 × SC × Megapack MD):

| Reactor | S7a | S7b **design basis** | conservative end | **band width** | floor kind |
|---|---:|---:|---:|---:|---|
| NuScale 4×77 | 64.2 DEGRADED | **100.0 PASS** | 8.8 | **91.2 pts** | module availability |
| Natrium 345+155 | 57.4 DEGRADED | **43.2 FAIL** | 43.2 | **0.0** | decay heat |
| BWRX-300 | 0.0 FAIL (collapse) | **0.0 FAIL** (collapse) | 5.6 raw | **0.0** | decay heat (none) |

Natrium and BWRX-300 have **zero** band width because a common-cause trip does
not repeal decay heat — the assumption reaches NuScale and nothing else. The
BWRX-300 row shows the one place the band and the score legitimately differ: the
band is the **raw adequacy score**, and `weighted_score` is 0.0 because **A5.3's
island-collapse override** zeroes it. Both are recorded, and the band's own
`note` field says which is which, because a reader finding 0.0 beside 5.6 will
otherwise assume one of them is a bug.

**Field naming, changed deliberately.** The design basis is now the *optimistic*
branch, so the pre-existing `weighted_score_optimistic` would have held the
**conservative** number under an optimistic name. The band is therefore keyed by
**branch name** (`independent_231mw`, `common_cause_0mw`) and
`weighted_score_optimistic` is computed from the band rather than from "whichever
branch is not the design basis". **A misnamed field is worse than an absent one.**

**Ranking effect, `derived`.** Under `A-W5-b`'s weights, S7b carries 0.75 of a
7.50 total, so NuScale's +91.2 points become **+91.2 × 0.75 / 7.50 = +9.12 points
on every NuScale combo's weighted average**; Natrium and BWRX-300 move **zero**.
NuScale already led `avg_score` **75.9 to Natrium's 74.6**, so **the top rank does
not flip — the lead widens from 1.3 to ≈10.4 points.** The shift is **larger than
the 8.46-point S7 gap** behind **A6.0-a**, so A6.0-a must be re-read against the
new sweep rather than carried forward. And one verdict transition: **NuScale ×
S7b, FAIL → PASS, 27 runs.**

**What remains open about it** is the assumption itself, and it is cheap to test:
the conservative end is in every run record, so if the independent-module premise
is ever examined and fails, NuScale's S7b returns to 8.8 and the lead loses 9.12
points without re-running anything.

### 2.10 · A-W5-h and A-W5-i — O-15 and O-12 closed, together

They had to be done together: fixing O-15 alone would have left the sourced TES
correction **invisible**, because `ad_endurance` saturated on the flat
decay-heat floor and could not respond to storage energy at all.

#### A-W5-h (O-15) — one tank, one source of truth, and it is free

`A-W5-g` left the **adequacy** layer on a sourced 852.5 MWh while the
**dispatch** integrator still carried an independently assumed
`TES_CAPACITY_MWH = 1100.0`. One physical tank, two representations — the
frozen-copy class this project has paid for six times, and nearly a seventh in
`shed_effective` an hour earlier.

Both layers now derive from the single sourced base. **They need different
quantities, and that is legitimate — what was not legitimate was deriving them
from different numbers:**

| Layer | Needs | Takes |
|---|---|---|
| Adequacy | deliverable **energy** over a horizon | `TES_DELIVERABLE_MWH` = **852.5 MWh** |
| Dispatch | an instantaneous **SOC-tracked tank** | `CAP = 852.5 / ((1 − 0.20) × 0.93)` = **1145.83 MWh** |

`TES_SOC_RESERVE` and `TES_RTE` stay `assumed` — no source was found — but they
are now assumptions about the tank's **shape**, not its **size**. The size is
sourced. The algebra round-trips to **852.5 MWh exactly**, and `shed_effective`
asserts it.

**Magnitude: a null result, with a reason.** The tank grows **1100.0 → 1145.83
MWh (+4.17 %)** and moves **zero result arrays and zero score terms in all eight
scenarios** on Natrium/MegapackMD/SC:

```
S1  80.1 -> 80.1   arrays moved 0   terms 0      S5  89.1 -> 89.1   0   0
S2  84.3 -> 84.3   arrays moved 0   terms 0      S6  80.2 -> 80.2   0   0
S3  82.1 -> 82.1   arrays moved 0   terms 0      S7a 74.9 -> 74.9   0   0
S4  81.4 -> 81.4   arrays moved 0   terms 0      S7b 45.0 -> 32.6   0  10  (A-W5-i, not the tank)
```

**Why:** inside the 180-minute window the binding TES constraint is
`TES_MAX_MW = 155 MW` — **power, not energy** — so the integrator never reaches
the reserve floor or the capacity ceiling, and a 4 % larger tank changes nothing.
This was expected to move every Natrium dispatch result. It does not, and the
reason is measured rather than assumed. **The 486 stored S1–S6 runs stay valid.**

*(The ANDES pass was disabled on both arms for this measurement — it is in droop
fallback on this machine, O-10 — so it isolates the dispatch layer, which is the
only layer a tank size can reach. Absolute scores therefore differ from the
sweep-path figures; the PRE/POST comparison is what this measures.)*

#### A-W5-i (O-12) — decay heat is a heat load, not a sustained power source

Natrium was credited **24.15 MW of firm generation flat across 24–72 h** —
**1,739 MWh**, more than the whole 852.5 MWh salt tank. Two independent reasons
it is wrong, and **the second one decides it**.

**(a) Decay heat decays.** 0.07 is the value at the *instant* of trip. Sourced
anchors, two references in agreement:

| Source | at shutdown | 1 h | 1 day | 1 week |
|---|---|---|---|---|
| [DOE Fundamentals Handbook (Heat Transfer)](https://engineeringlibrary.org/reference/heat-transfer-decay-heat-doe-handbook) | ~7 % | *"about 2 %"* | *"1 %"* | — |
| [Decay heat overview, citing Way–Wigner 1948](https://en.wikipedia.org/wiki/Decay_heat) | 6.5 % | ~1.5 % | ***0.4 %*** | *0.2 %* |

Implemented as the **Way–Wigner t^−0.2 power law pinned to the sourced 0.4 %
one-day anchor** — not an invented exponential. At Natrium's **840 MWt**
([SMR database](https://smr.nucnet.org/reactor/natrium-reactor): 840 MWt /
345 MWe):

| t | fraction | MWt | MWe at 41.07 % |
|---|---:|---:|---:|
| instant of trip | 7.0 % | 58.8 | 24.2 |
| 24 h | **0.400 %** | **3.36** | **1.38** |
| 48 h | 0.348 % | 2.93 | 1.20 |
| 72 h | 0.321 % | 2.70 | 1.11 |

**Provenance of the substitution, named:** both sources are **LWR** references.
**No SFR-specific decay-heat curve was found.** Sodium fast reactors differ in
decay-heat fraction and time constant (harder spectrum, different fission-product
and actinide inventory), so applying an LWR curve to an SFR is an **`assumed`
substitution**. Sanity against anchors *not* used for the fit: 168 h → 0.0027 vs
a sourced 0.002 (**35 % high — generous to the plant**); 1 h → 0.0076 vs a sourced
0.015–0.02 (**2× low**, stated plainly, and outside every adequacy horizon).

**(b) And it cannot be converted to electricity at all.** A steam turbine has a
**minimum stable load** — typically **25 % of rated full load**
([POWER Magazine, *Managing Minimum Load*](https://www.powermag.com/managing-minimum-load/):
*"the typical 25 % rated full-load limits"*). Natrium's turbine is rated
**500 MWe** boosted.

```
minimum stable load = 0.25 × 500 MWe        = 125 MWe
decay heat at 24 h  = 3.36 MWt × 0.4107     =   1.38 MWe
ratio                                        =   0.011      ← ~90× BELOW
```

And it **never** reaches minimum load: even at the instant of trip, 7 % of
840 MWt = 58.8 MWt = 24.2 MWe = **4.8 %** of a 500 MWe turbine. **So the old
credit was not merely optimistic — it was the wrong physical claim.** Decay heat
is heat the plant must **reject**, through the decay-heat removal path. It is not
a source of net electrical output. **Sustained credit: 0.0 MW.**

**The transient layer is untouched and the two are not in conflict.**
`DECAY_HEAT_FRAC = 0.07` and the ANDES scram cap stand — `scram_cap` still
measures **17.4 MW against its 17.6 MW target**, verified. Over the first ~60 s
the Natrium turbine genuinely does deliver, from **stored steam and the TES salt
path**, which is real deliverable energy and is why `turbine_survives_scram=True`
is correct for this plant. **Short-horizon output is stored energy; long-horizon
output from decay heat is nothing.** One constant had been making both claims at
once, and `A-W5-i` separates them.

#### What it costs, and the test that justifies doing both at once

| Reactor | floor kind | S7a | S7b before | S7b **after** | Δ |
|---|---|---:|---:|---:|---:|
| NuScale 4×77 | module availability | 64.2 DEGRADED | 100.0 PASS | **100.0 PASS** | 0 |
| Natrium 345+155 | **decay heat** | 57.4 DEGRADED | 45.0 DEGRADED | **32.6 FAIL** | **−12.4** |
| BWRX-300 | decay heat (already 0) | 0.0 FAIL | 0.0 FAIL | **0.0 FAIL** | 0 |

Natrium: `ad_unserved` 11.2 → **6.2**, `ad_import` 3.8 → **0.0**, `ad_endurance`
30.0 → **26.4**. **A second verdict transition, opposite in direction to
`A-W5-g`'s**: DEGRADED → FAIL, 27 runs. Combo `avg_score` **−1.24 pts** on
Natrium (`−12.4 × 0.75 / 7.50`), which **more than reverses `A-W5-g`'s +0.18** —
net **−1.06**. NuScale's lead **widens ≈10.2 → ≈11.4**. **Ordering unchanged.**

**`ad_endurance` now responds to storage energy. Before this it could not.**
Measured by sweeping the TES figure and watching the term:

| TES | store | held-fabric endurance | `ad_endurance` **POST** | `ad_endurance` **PRE** |
|---|---:|---:|---:|---:|
| 0.5× (426 MWh) | 741 MWh | 40.3 h | **16.8** | 30.0 |
| 1.0× (852 MWh) | 1168 MWh | 63.5 h | **26.4** | 30.0 |
| 1.5× (1279 MWh) | 1594 MWh | 86.6 h | **30.0** | 30.0 |
| 2.0× (1705 MWh) | 2020 MWh | 109.8 h | **30.0** | 30.0 |

**PRE: halving or doubling the store moved the term by zero**, with
`endurance_h` reported as `None`, because the flat 24.15 MW floor exceeded the
18.4 MW held-fabric demand and the term saturated regardless of storage. The
term's own docstring calls it *"the only term in the whole sweep that tests
storage energy."* **It now does.** That is the whole argument for doing O-12 and
O-15 in one step: O-15 alone would have made the sourced TES correction land on a
term that could not feel it.

**Guard strengthened, and it had been half-fixed.** `shed_effective`'s 24 h line
used a horizon-averaged TES credit **with an instantaneous decay-heat floor** —
the state the TES fix left it in until the floor fix landed. Both halves are now
horizon-valid, and the guard asserts the extra shed **decomposes exactly**:

```
214.48 MW at 24 h = 250 − 0.00 (decay heat worth ZERO sustained, A-W5-i)
                        − 35.52 (TES horizon average, A-W5-d/g)
143.63 MW difference = 119.48 (lost TES credit) + 24.15 (decay-heat floor)
```

**The 115/120-minute case still uses the instantaneous floor and still reproduces
70.85 MW exactly** — because over 2 h that output is real.

---

## 3 · FIX 3 — the relay loop read rotor speed, not island frequency

### 3.1 The defect

`run_with_relays` scanned the trace `run_tds` returns, which is **`GENROU.omega`,
the synchronous machine's rotor speed**. A real UFLS relay measures a PT on the
load bus, never the generator rotor. The two part company exactly when the
machine is **capped by the scram but not tripped**: the rotor decouples and coasts
on its own equations while the island falls away underneath it. `sourced`, F2-a
§7.2:

| Case | island nadir | rotor nadir | divergence | island signal | rotor signal |
|---|---|---|---|---|---|
| A0 gfm | 58.2463 Hz | 59.9969 Hz | **1750.6 mHz** | UFLS_S1 **and S2** | **none** |
| A3 gfm | 59.0781 Hz | 59.9987 Hz | **920.6 mHz** | UFLS_S1 | **none** |

C2-int fixed `island_freq`. `run_with_relays` was left **one layer downstream
still reading the rotor** — the same "one decision landing in one layer and not
the other" that is now on its fourth appearance in this project.

**And the loop is not off the published path.** `v13_full_pipeline._run_andes`
routes `dyn` through `andes_dyn.run_dyn` and `s7` through `run_s7_scram`, both of
which use the relay loop. It was inert on that path for one reason only: **the
sweep builds no island meters, so `island_freq` silently fell back to the rotor.**

### 3.2 What changed

`andes_v13.py`:

* `RELAY_SIGNAL = "island"`, `RELAY_BUS = 8` (the GPU bus, where the UFLS blocks
  actually are). `"rotor"` reproduces the pre-F2-c behaviour exactly and exists so
  the re-baseline can be **measured** rather than argued about. It is not a
  supported operating mode.
* `run_with_relays` scans `island_freq(ss, bus=8)`.
* `_ensure_island_meters(ss)` adds the BusFreq meters **itself**, on the system
  `build_fn` returns and before `run_tds` calls `setup()`. Idempotent, because
  `build_9bus` already adds them when a former is wired in.
* `run_s7_scram` records `relay_signal`, `f_min_relay_hz`, `f_min_rotor_hz` and
  `signal_divergence_mhz` in its `info` dict.

### 3.3 The fallback question, decided: **refuse, and make the refusal unreachable**

`island_freq` falls back to `GENROU.omega` when no meter exists, and says so in
its return value. **The relay path is not allowed that fallback.** If the scan
signal is not `BusFreq`, `run_with_relays` raises `RelaySignalUnavailable`
(a `TDSFailed` subclass). It does not degrade.

Two reasons, and the second is the one that matters:

1. A silent fallback gives a relay loop that **looks** wired to the island and, in
   the published configuration, is still reading the rotor. That is an
   inert-looking-wired-in path, this project's most recurrent failure mode, and
   the reason `island_freq_discriminates` exists at all.
2. **A raise alone would only relocate the problem.** Every existing call site
   builds without meters, so a bare refusal would break the sweep and the fix
   would arrive as a demand that six call sites remember to do something. So the
   relay loop **adds the meters itself**, and the guarantee becomes **structural**:
   there is no way to call it and have it quietly measure the wrong thing. The
   raise is kept anyway, because "unreachable" is a claim and this project has
   been wrong about that claim before.

**What `f` still means.** `run_with_relays` returns the **rotor** trace as before,
so every downstream frequency metric keeps the signal it was defined on and this
change does not *also* re-baseline `f_min_hz`. That is deliberate scope control,
and it leaves a hazard which §5 records as open: **after this fix the relay column
and the frequency column of the same run come from different meters.** Both are
correct; they are not the same quantity; and for a capped-not-tripped machine the
frequency column is the misleading one. `return_signal=True` gives a caller both
nadirs and the divergence so a run can say so.

### 3.4 Measured consequence — four arms, so three effects are separated

`Track F/f2c_relay_arms.py`, one case per call under the 180 s cap. Arms:

| Arm | Module | Signal | Meters | Isolates |
|---|---|---|---|---|
| **A** | pre-F2-c byte copy | rotor | no | **the published behaviour** |
| **B** | patched | rotor | no | the code change |
| **C** | patched | rotor | **yes** | the meter perturbation |
| **D** | patched | **island** | yes | **the fix** |

**A → B bit-identical and B → C bit-identical in every case measured.** The
refactor moves nothing, and **putting two BusFreq observers on the system does not
perturb the trace by one bit** — which had to be measured, not assumed, because
adding states to a DAE is not obviously free. **Every movement below is therefore
attributable to the signal alone.**

| Case (Natrium unless stated) | rotor nadir A → D | UFLS A → D | pickup A → D | trace Δ |
|---|---|---|---|---:|
| S1 Training Surge | 59.554118 → **same** | none → none | — | **0.0 mHz** |
| S2 Islanding | **not on the relay path at all** | — | — | **0.0** |
| S3 Cooling Failure | 59.993972 → **same** | none → none | — | **0.0 mHz** |
| S4 Black Start | 59.136312 → 59.129176 | S1 → S1 | 10.7001 → 10.8001 s | 35.2 mHz |
| S4 · NuScale | 59.090371 → 59.083748 | S1 → S1 | 10.7001 → 10.8001 s | 40.7 mHz |
| S4 · BWRX-300 | 58.872099 → 58.866004 | S1 → S1 | 10.6001 → 10.7001 s | 63.4 mHz |
| S5 Inference Marathon | 59.858533 → **same** | none → none | — | **0.0 mHz** |
| S6 Train→Inference | 59.990331 → **same** | none → none | — | **0.0 mHz** |
| S7 · default ratings | 58.663191 → 58.627783 | S1 → S1 | 11.5668 → 11.7001 s | −35.4 mHz |
| S7 · **sweep ratings** | 58.469004 → 58.419544 | S1+S2 → S1+S2 | 11.5668/13.1336 → 11.7001/13.2002 s | **−49.5 mHz** |
| S7 · NuScale | 59.663456 → **same** | none → none | — | **0.0 mHz** |
| S7 · BWRX-300 | collapse → **collapse** | — | — | identical outcome |

All `measured`. "Sweep ratings" = the per-run values `v12_frequency_pass` sets for
the combo F2-b quoted (slow 148.2 MW / 592.8 MWh, fast 24.0 MW); "default
ratings" = the module constants `shed_effective` pins.

**Why S1/S3/S5/S6 are exactly zero:** no UFLS stage picks up in either arm, so the
scanned signal never enters the loop. The fix is live on their path and changes
nothing because there is nothing for a relay to do. **S4 is the only S1–S6
scenario in which a relay fires**, which is why it is the only one that moves.

**Signal divergence, `measured`:** 148.8 mHz (Natrium × S7, sweep ratings),
142.0 mHz (Natrium × S7, default ratings), 32.4 mHz (NuScale × S7) — the last
reproducing F2-a's 31.5 mHz for A2 independently.

### 3.5 Is any published run affected? **Partly — and my earlier claim was wrong**

F2-a §7.2 said: *"It is an exposure F2 creates, not a defect in the 567 published
runs."* Tested rather than repeated:

**Confirmed.** No published **UFLS outcome** is wrong. No stage set changed in any
measured case. The cases that expose the defect hardest (A0, A3 — BWRX-300 capped
but not tripped) are grid-**forming**, and **the published sweep contains zero
grid-forming cases**; the grid-following BWRX-300 × S7 arm *trips* the GENROU and
collapses identically in all four arms, so its stored FAIL / score 0 stands.

**Refuted.** "Unaffected" is too strong. **The stored traces of S4 (81 runs, all
three reactors) and S7 (27 Natrium runs) would move by 6–50 mHz if recomputed** —
up to **108 of the 567** stored runs. They move because a relay pickup moves by
~100 ms, which is a real protection-timing change, not numerical noise.

**But no score moved in anything I measured.** End-to-end through the sweep path,
same combo, cache bypassed:

| | rotor (pre-fix) | island (post-fix) |
|---|---|---|
| S4 · Natrium · SC · Megapack MD | **71.6 DEGRADED** | **71.6 DEGRADED** |
| `fs_under` / `fs_rocof` / `fs_settle` / `fs_devi` / `cat_freq` | 0.0 / 0.0 / 3.2 / 3.8 / 9.5 | **identical** |
| S7a · Natrium · SC · Megapack MD | 57.4 DEGRADED (f_min 58.4671) | **57.4 DEGRADED** (f_min **58.42**) |

**The honest statement is therefore: the published *traces* move, the published
*scores* do not, in the combos measured — and I measured one storage combo per
case out of twenty-seven.**

**The caveat is not cosmetic, and it has a name in the register.** **A4-d** is
open precisely because *"`fs_settle` is a step function at ±0.05 Hz — flipped 30
verdicts on a 0.3 mHz difference."* A 6–50 mHz shift is **two orders of magnitude
larger than the difference that once flipped 30 verdicts**. So FIX 3 is fully
capable of moving scores in combos I have not run, and the fact that it moved none
of the four I did run is **evidence, not proof**.

### 3.6 A pre-existing finding that fell out of this, and is not mine

At the **sweep's** per-run storage ratings, **Natrium × S7 crosses UFLS stage 2**
— `measured`, at 13.1336 s **pre-fix** as well as 13.2002 s post-fix. The frozen
A4-c-3 acceptance criterion is *"Natrium — stage 1 only, never stage 2"*, and
`shed_effective` asserts it **with the storage ratings pinned to the module
defaults**, where only stage 1 fires.

**So the frozen acceptance criterion holds at the ratings the guard pins and is
violated at the ratings the sweep actually runs.** This predates F2-c and is
independent of it — both signals give S1+S2 — but a guard that pins the very
variable the sweep sweeps is not testing the sweep. Recorded as open item
**O-11**; it is a Track A question, not one to fix here.

---

## 4 · Proof that S1–S6 were not touched, and where that proof is weaker than it reads

`f2b_prove_s1_s6.py` re-run **after FIX 2** and again **after FIX 3**, unchanged,
against the same pre-F2-b byte-copy arm — so it now proves S1–S6 unmoved across
**both** amendments. Log: `f2c_s1_s6_proof.log`.

```
LAYER 1  S1-S6 scenario dicts: 6 scenarios, 21 arrays, 76 scalar fields — ALL BIT-IDENTICAL
LAYER 2  S1-S6 routing + pre-event operating point + ANDES cache key — IDENTICAL for all six
LAYER 3  S3 full dispatch run, Natrium/MegapackMD/SC: 17 result arrays and all 68 score
         terms BIT-IDENTICAL (weighted_score 81.1 both arms)
LAYER 4a S7a / S7b / old-S7 ANDES cache key all ('s7', 214, 21, 17, 0)
LAYER 4b S7a vs S7b dispatch load arrays: 25/180 differ, first at t=155 min; max 70.72 MW
LAYER 4c S7a island duration 115 -> 120 min; 30/180 differ, energy 621.51 -> 615.59 MWh
PASS — S1-S6 untouched; S7a transient unchanged; S7b is live.
```

**And a finding about the proof itself, which I would rather report than inherit.**
Layer 3's ANDES pass **did not run**. It printed *"90 total TDS failures (droop
fallback)"* on **both** arms, because `andes_base_v13.run_tds` raises
`AttributeError: 'TDS' object has no attribute 'get_timeseries'` on ANDES 1.10.1 —
a pre-existing API incompatibility in the **standalone** `run_scenario` path.
(The sweep is unaffected: `v13_full_pipeline` monkeypatches
`andes_frequency_pass` and drives ANDES through `andes_v13`, which works.)

Consequences, stated rather than buried:

* **Layer 3 is a dispatch-layer proof only.** "17 result arrays and 68 score terms
  bit-identical" is true and is a claim about dispatch, not about ANDES.
* **It therefore gives ZERO coverage of FIX 3.** A proof that passes while the
  layer under test never executes is exactly the defect class this project keeps
  finding, so FIX 3's evidence rests entirely on §3.4's four arms, which drive the
  sweep's own ANDES path directly — not on this script.
* **`andes_base_v13.run_tds` is broken on ANDES 1.10.1** and should be fixed or
  its fallback made loud. Recorded as **O-10**.

---

## 5 · Verification

**Falsification suite: 22/22 PASS**, ANDES 1.10.1 + pandapower 3.5.5, run in five
batches to fit the 180 s cap.

The eight named for this step:

| Check | Result | What it reported |
|---|---|---|
| `shed_effective` | **PASS** | Natrium 70.8 MW at 250 → 0.0 at 125; grid-tied 0.0; NuScale no UFLS, Natrium S1 only (at pinned ratings); legacy equivalence \|d\| = 0.00e+00; **and the new horizon block: 70.85 MW at 115 min and 120 min, 204.54 MW at 24 h, the 133.69 MW difference exactly the lost credit, knee 5.5 h** |
| `storage_null` | **PASS** | nadir 57.953 with droop vs 47.332 without (diff 10.621) |
| `scenarios_not_inert` | **PASS — 8/8** | `[S1:dyn(2), S2:s2, S3:dyn(2), S4:dyn(2), S5:dyn(1), S6:dyn(1), S7a:s7, S7b:s7]` |
| `metric_budgets` | **PASS** | 567 stored runs, all 24 terms within budget — **and still on pre-split data, see below** |

**Re-verified after `A-W5-f` and again after `A-W5-g`:** `shed_effective`, `metric_budgets`,
`collapse_recorded`, `scenarios_not_inert`, `storage_null` — **all PASS**, and
`f2b_prove_s1_s6.py` **PASS** (S1–S6 bit-identical across all three amendments).
| `collapse_recorded` | **PASS** | bwrx300 FAIL/0.0/collapsed=True; natrium DEGRADED/57.4/collapsed=False |
| `island_freq_discriminates` | **PASS** | BusFreq moves 0.0070 Hz with the machine out; GENROU.omega moves 2.13e-14 Hz; ratio 3.3e+11 |
| `cb_grid_island` | **PASS** | CB_GRID open 100 % of the island window, closed 100 % before it |
| `breaker_falsification` | **PASS** | b6 forced to 0.80 pu: CB_T4 opened **and** logged |

The other fourteen, all **PASS**: `feeder_sync`, `load_model_sync`,
`dyn_cache_key`, `scram_cap`, `sizing_sense`, `wscc_anchor`, `sfr_anchor`,
`thermal_replica`, `scram_physics_sync`, `mv_voltage_sync`, `load_model_zip`,
`solver_step_effective`, `storage_bidirectional`, `grid_forming_null`.

**One check failed on its first run and is recorded rather than tuned away:** the
new `shed_effective` horizon condition, on a threshold I had picked. §2.7.

**`metric_budgets` still passes on pre-split data.** The run store holds the 567
pre-split runs, so it passed **without seeing S7a, S7b or a single post-F2-c
trace** — as designed, but not coverage. F2-b's separate budget check on S7a/S7b
stands and FIX 2 added no scoring term.

**Not exercised:** the **suite-level state-leak detector**, which only runs on a
whole-suite invocation. Five batches again, same limitation as F2-b §6.3. One
command on Windows.

---

## 6 · The re-run — what changed, and a second trap in the caches

### 6.1 `acache/` will make FIX 3 invisible unless it is cleared

`v13_full_pipeline._cache_path` keys the ANDES memo cache on
`(reactor, kind, loads…)` and **carries no code version**. The project cache
already holds, dated before F2-c:

```
natrium_s7_148_24_214_21_17_0_none.npz    f_min = 58.46705   (pre-fix)
nuscale_s7_148_24_214_21_17_0_none.npz    f_min = 59.630538
bwrx300_s7_148_24_214_21_17_0_none.npz    collapsed = True
natrium_dyn_*.npz, natrium_s2_*.npz
```

**S7a and S7b share the retired S7's cache key** (proof layer 4a:
`('s7', 214, 21, 17, 0)`). So if the cache survives, the 162 new runs will load a
**pre-F2-c transient from disk** and FIX 3 will not appear in the sweep at all.
Demonstrated, not asserted: bypassing the cache for the same combo gives
**58.420044 Hz against the cached 58.46705 — a 47.0 mHz difference that the cache
would have hidden.**

This is the same trap class as F2-b §8's phantom ninth scenario, one layer down.
**Archive `acache/` as well as the 81 old S7 run files.**

### 6.2 What the 162-run sweep will now produce that it would not have before

**Before F2-c**, the sweep would have produced: S7a and S7b for 81 combos, with
S7b's adequacy result carrying a TES credit with **no horizon attached**, and
both relay columns scanned on **rotor speed**.

**After F2-c**, and with `acache/` cleared, it will produce:

0. **An S7b score on a DECIDED cause branch, tagged `assumed`, with both ends
   of the band in every run record** (`A-W5-f`, §2.8). NuScale's S7b becomes
   **100.0 PASS** where it was 8.8 FAIL, lifting every NuScale combo's weighted
   average by **+9.12 points**; Natrium and BWRX-300 are unmoved. Before F2-c
   the branch was a `common_cause` placeholder that nobody had reviewed.
1. **An S7b adequacy result that states its own horizon.** Every per-horizon
   record carries `tes_firm_equivalent_mw` and `firm_equivalent_mw`, the
   nameplate-vs-horizon comparison names its 7.3× / 14.5× / 21.8× overstatement,
   and `accounting_views_agree_all_horizons` is computed on every run. **None of
   the adequacy energies or S7b scores change** — the sweep will reproduce
   F2-b's numbers, with the horizon now attached to them.
2. **A UFLS column measured on the signal a relay would actually see**, for both
   S7a and S7b, with `relay_signal`, `f_min_relay_hz`, `f_min_rotor_hz` and
   `signal_divergence_mhz` recorded per run — so a reader can see that the relay
   column and the frequency column come from different meters, which was
   previously invisible.
3. **S7a transients ~47–50 mHz deeper on Natrium** with UFLS pickups ~133 ms
   later, and **unchanged on NuScale and BWRX-300**. The S7a weighted score is
   **57.4 either way** in the combo measured.
4. **A dataset that is honest about its own mixed provenance** — which brings up
   the one thing that is now Nathan's call.

### 6.3 **162 or 648 — a decision, not a recommendation I can make alone**

The 486 stored S1–S6 runs are still **reusable in the narrow sense**: the sweep
resumes on filename and never recomputes them, so FIX 3 cannot reach them.

**But the basis for reusing them has changed.** F2-b justified reuse with a
*proof that the model was unchanged*. That is no longer the justification: **the
model has changed for S4, and S4's 81 stored runs were computed on the rotor
signal while S7a's and S7b's 162 new runs will be computed on the island signal.**
The reuse now rests on the run store rather than on the model, and the result is a
**mixed-signal dataset**.

| | 162 runs | 648 runs |
|---|---|---|
| Cost | ~20 min | ~75 min |
| S1–S6 | rotor-signal relays (S4: 81 runs) | island-signal relays throughout |
| Footnote required | **yes, on every S1–S6 vs S7a comparison** | none |
| Exposure to **A4-d** | S4's stored `fs_settle` computed on a trace 6–50 mHz away from the current model's | removed |

**I would run 648.** 55 extra minutes removes a caveat that would otherwise
attach to every cross-scenario comparison in the final package, and A4-d's
step-function scoring means the caveat is not theoretical. But the measured
evidence is that no score moves, so 162 is defensible, and the choice is Nathan's.

### 6.4 PowerShell, on Nathan's machine

```powershell
cd "C:\Users\Nathans\OneDrive\Documents\Claude\Projects\AI Data Centers\Current V13"

# 1. Archive the 81 invalidated S7 runs (NOT delete - they are the 115-minute record)
New-Item -ItemType Directory -Force -Path ".\full\runs_archive_S7_115min"
Move-Item ".\full\runs\*__S7_Partial_SCRAM+Reconnect.json" `
          ".\full\runs_archive_S7_115min\"

# 2. F2-c: archive the ANDES memo cache. It keys on (reactor, kind, loads) with
#    NO code version, and S7a/S7b share the retired S7 key -- leave it and the
#    sweep reuses a pre-F2-c transient and FIX 3 never appears.
New-Item -ItemType Directory -Force -Path ".\acache_archive_pre_f2c"
Move-Item ".\acache\*.npz" ".\acache_archive_pre_f2c\"

# 2b. IF running all 648 (decision 6.3) - archive the S1-S6 runs too
# New-Item -ItemType Directory -Force -Path ".\full\runs_archive_pre_f2c"
# Move-Item ".\full\runs\*.json" ".\full\runs_archive_pre_f2c\"

# 3. Whole falsification suite - exercises the suite-level state-leak detector,
#    which five batched runs did not
.\.venv-v13\Scripts\python.exe .\run_v13_regression.py

# 4. The sweep (resume-capable)
.\.venv-v13\Scripts\python.exe .\run_v13_full.py

# 5. Rebuild the dashboard
.\.venv-v13\Scripts\python.exe .\rebuild_dashboard_v13.py
```

---

## 7 · What remains open

Continuing F2-b's numbering; **O-1 … O-8 all still stand as written there.**

| # | Item | Why it matters |
|---|---|---|
| **O-9** | **The relay column and the frequency column of the same run come from different meters.** FIX 3 moved the relays to BusFreq and deliberately left `f_min_hz` on `GENROU.omega`, to avoid re-baselining every published nadir in the same step. | Both numbers are correct and they are not the same quantity. For a capped-not-tripped machine the frequency column is the **misleading** one — F2-a measured 1750.6 mHz of divergence. Moving `f_min_hz` to the island signal is a **much larger** re-baseline and needs its own decision. |
| **O-10** | **`andes_base_v13.run_tds` is broken on ANDES 1.10.1** (`'TDS' object has no attribute 'get_timeseries'`), so the standalone `run_scenario` ANDES pass is in **silent droop fallback** — 90/90 steps. It prints, but the run still returns and `andes_validated` reads False. | It makes `f2b_prove_s1_s6.py` layer 3 a dispatch-only proof while it reads as a full one, and any targeted study using `run_scenario` outside the pipeline is quietly unvalidated. §4. |
| **O-11** | **`shed_effective` pins the storage ratings the sweep sweeps.** At the module defaults Natrium × S7 fires UFLS stage 1 only, satisfying A4-c-3's frozen acceptance criterion; at the sweep's per-run ratings it fires **stage 1 and stage 2**, pre-fix and post-fix alike. | The frozen criterion is asserted in a configuration the sweep does not run. **Pre-existing, not caused by F2-c.** §3.6. |
| ~~**O-12**~~ | **CLOSED 25 Sep — `A-W5-i`. Decay heat is a heat load, not a sustained power source; the credit is 0.0 MW over 24–72 h.** Sourced: 0.4 % of thermal at 1 day (two references) → 3.36 MWt → 1.38 MWe against a **125 MWe turbine minimum stable load** (25 % of a 500 MWe rating), ~90× below it and never reaching it even at the instant of trip. Natrium S7b **45.0 → 32.6**, `ad_endurance` now responds to storage energy. §2.10. *Original text:* **The decay-heat floor is credited flat across 72 h** while the TES credit is now horizon-aware. 24.15 MW × 72 h = 1,739 MWh of credited energy, more than even the raised 852.5 MWh tank. **`A-W5-g` made this LESS defensible, not more: a 67 % increase in real storage energy moved `ad_endurance` by exactly ZERO** (30.0 → 30.0), because that term — whose own docstring calls it *"the only term in the whole sweep that tests storage energy"* — is decided entirely by the flat decaying floor clearing the 18.4 MW held-fabric demand. **STILL OPEN after `A-W5-f`**, which decided the *module-availability* half of the question and left this half untouched by instruction. | Same defect class as FIX 2, larger term. **It applies to Natrium and NOT to NuScale** — three modules at power are firm *and* flat; decay heat is not (§2.6, §2.8). It decides `ad_endurance` 30/30 for Natrium, and if it lands it **widens** the gap `A-W5-f` opens. **Nathan's separate pending decision.** |
| ~~**O-15**~~ | **CLOSED 25 Sep — `A-W5-h`, and the reconciliation is FREE: zero dispatch arrays moved in all eight scenarios**, because inside the 180-min window the TES is power-limited at 155 MW, not energy-limited. §2.10. *Original text:* **The adequacy layer and the dispatch layer now hold two different numbers for one tank.** Adequacy: **852.5 MWh** sourced, charged tank (`A-W5-g`). Dispatch: `tes_soc = 0.70` against an assumed **1100 MWh / 0.93 RTE** → 511.5 MWh. | The project's recurring defect class, **opened deliberately and named rather than hidden**. Reconciling the dispatch integrator against the sourced figure **moves every Natrium dispatch result**, so it invalidates S1–S6 for Natrium and is a decision, not a cleanup. §2.9. |
| **O-16** | **Natrium's S7b lands at 45.0 against a `SCORE_DEGRADED` threshold of exactly 45.0** — on the line. | The sourced figure is a **lower bound**, so the true value is above and the verdict is *at least* DEGRADED. But **A4-d**'s step-function scoring once flipped 30 verdicts on 0.3 mHz, and a verdict sitting exactly on a threshold must not be quoted without that sentence. |
| **O-17** | **Decay heat is not merely worth zero — it is a PARASITIC LOAD.** The decay-heat removal path costs pump and blower power the adequacy layer does not model. | No sourced figure was found for Natrium, so it is **ABSENT rather than invented**. The adequacy result is therefore still optimistic by that unquantified amount — smaller than the 24.15 MW `A-W5-i` removed, but the same direction. |
| **O-18** | **The decay-heat curve is an LWR curve applied to a sodium fast reactor.** No SFR-specific curve was found. | An `assumed` substitution, named. **The conclusion does not depend on it** — the margin to turbine minimum load is ~90×, not a few percent — but any *quantitative* decay-heat figure quoted from this model carries the substitution. |
| **O-13** | **FIX 3's score-neutrality is measured on four combos of eighty-one.** | **A4-d**'s `fs_settle` step function once flipped 30 verdicts on 0.3 mHz; this shift is 6–50 mHz. Evidence, not proof. §3.5. |
| **O-14** | The **suite-level state-leak detector** has still not been run against these changes (five batches). | One command on Windows. Carries O-8 forward unchanged. |

---

## 8 · Portfolio note

The showable content here is not the two fixes; it is the **four-arm
decomposition** in §3.4. A change that moves numbers was separated into *the
refactor* (bit-identical), *the added instrumentation* (bit-identical) and *the
physical signal* (6–50 mHz), so the re-baseline is attributed to a cause rather
than reported as a lump. Alongside it: a guard that **failed on a threshold the
author picked** and was rebuilt on identities; a claim from an earlier note
(F2-a §7.2) **tested and partly refuted** by its own author; a proof layer found
to be **passing while the layer under test never executed**; and a cache that
would have made the whole fix invisible, **demonstrated with the 47.0 mHz it
would have hidden**. That is what change control looks like when it is working.

## References

`F2_b_s7_split_implementation.md` §7.1, §7.2, O-1…O-8 · `F2_a_grid_forming_cases.md`
§7.2 (the exposure), §7.1 (scope correction) · `../Track A/A_W5_FREEZE_MEMO.md`
§0, §5, §5.2, §6, §9 · `../Track A/A_DECISION_REGISTER.md` Rev 2.4, entries
`A-W5`, `A-W5-a`…`A-W5-e`, **A4-d** · `A4_c_scram_shed_worst_case.md` (A4-c-3) ·
`A5_2_scram_physics.md` · artifacts: `f2c_relay_arms.py`,
`f2c_arms_s7_{natrium,nuscale,bwrx300}.json`,
`f2c_arms_dyn_*_{S1,S3,S4,S5,S6}.json`, `f2c_natrium_s7_sweepratings.json`,
`f2c_s4_score_delta.json`, `f2c_sweeppath_s7.json`, `f2c_s1_s6_proof.log`,
`andes_v13_pre_f2c_reference.py`, `smr_bess_sim_v13_pre_f2c_reference.py`,
`run_v13_regression_pre_f2c_reference.py`
