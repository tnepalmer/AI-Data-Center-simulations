# A5.1 — Why BWRX-300 Fails S7, and What It Means for the Sweep

**Track A · 2026-09-10 · diagnosis + recommendations · 27 of 567 runs**

> **Status note, 16 Sep:** the 21 MWe BWRX output and associated generation-
> replacement figures below are historical, superseded by A5.2. For the
> duration decision and R4, use [A5.1-a](A5_1a_island_duration.md): evaluate
> utility-unavailable and healthy-utility cases separately. 115 minutes is
> not a sourced restoration requirement, and earlier reconnection cannot
> repair an island that already collapsed at the trip.

The only genuine engineering failure left in the model after five sweeps of
artifact removal — and the first failure population that survives diagnosis.

**Rev B (10 Sep):** §3 originally argued that S7 "is not a controlled
comparison" and that the SMR-selection axis was contaminated by it. **That was
wrong and is withdrawn.** S7 gives each reactor its own true N-1, which is the
correct study and is the variable being compared. §3 is rewritten below to what
actually survives — a documentation fix and a reporting note.

---

## 1 · The mechanism

S7 islands the full 250 MW campus and scrams at t = 30 min. Post-event
generation, measured from the stored runs:

| Reactor | Post-event MW | of rated | **Generation lost** |
|---|---:|---:|---:|
| NuScale VOYGR 4×77 | **231.0** | 75.0 % | **25 %** |
| Natrium 345+155 | 169–179 | ~52 % | 93 % nuclear, TES bridges |
| **BWRX-300** | **21.0** | **7.0 %** | **93 %** |

BWRX-300 then carries a **165.2 MW mean deficit for 115 minutes = 316.5 MWh**
against a 117 MW / 468 MWh battery. Two things bind, in order:

1. **Power binds immediately.** 21 MW reactor + 117 MW battery = 138 MW against
   193 MW of load → **~55 MW unserved continuously from t = 35 min**.
2. **Energy binds at t = 177 min.** SOC falls 0.599 → 0.196, hits its floor, the
   battery drops to 0 MW, and unmet jumps to **219 MW** — full island collapse.

**No storage option in the sweep closes it.** All 27 combinations fail. Ranked
by unserved energy, the best is the largest battery offered:

| Slow ESS | Unserved | Steps with unmet |
|---|---:|---:|
| **Megapack 48u — 187 MW / 749 MWh** | **130.5 MWh** | 39 |
| Megapack 38u — 148 MW / 593 MWh | 188.4 MWh | 138 |
| Na-ion 56u — 112 MW / 196 MWh | 320.0 MWh | 148 |

Doubling the battery cuts the *duration* of unmet load from 148 steps to 39, and
still leaves 130 MWh unserved. Closing it entirely needs roughly **800–850 MWh
at ≥ 165 MW** — about 2× the largest option in the sweep, bought for one
contingency.

## 2 · Finding 1 — generation granularity, not nameplate, decides islanded N-1

BWRX-300 (300 MW) and NuScale (308 MW) have **nearly identical nameplate** and
opposite outcomes. The difference is entirely architectural:

> A 4×77 MWe plant has a partial-SCRAM state. A 1×300 MWe plant does not.
> On a single-unit plant the smallest generation contingency **is** the whole
> plant.

Natrium sits in between and shows the other route to the same protection: it
loses 93 % of *nuclear* output but its 155 MW TES discharges through the same
turbine, so its **effective** post-event capacity is ~52 %. Granularity and
thermal storage are two ways of buying the same thing.

**This is the design conclusion, and it is a real one:** for an AI campus that
must ride through an islanded generation contingency, *post-contingency firm
capacity* — 231 / ~179 / 21 MW — predicts the outcome, and nameplate does not.

**And storage is the wrong tool for it.** This is a 115-minute, 316 MWh energy
problem. A4.5 established "bandwidth, not MW" for *transient* response, and that
still stands — but this is a different regime, and it is the first place in the
project where storage **energy** binds. Batteries sized for seconds-to-minutes
of frequency support do not become a two-hour generation replacement, and sizing
them to be one is poor economics.

## 3 · What S7 measures, and the one thing to fix

**S7 is a correct N-1 contingency study.** Each reactor loses its largest single
generating unit: one module of four for NuScale, the whole plant for a
single-unit BWRX-300, the reactor-minus-TES for Natrium. That is standard
practice and it is exactly the comparison a campus that must island should be
making. The asymmetry in outcome is **the result, not a flaw in the method** —
and equal-weighting seven scenarios probably *understates* the problem, since
S7 is the scenario that matters most for islanded operation.

**Rev A claimed otherwise and it was wrong.** The claim that the SMR axis was
contaminated, and the recommendation to "report it both ways" as if 2.65 were
the honest number and 10.29 the distorted one, are both withdrawn. **10.29 is
the answer.** The 2.65 excluding-S7 figure is still worth computing, but as a
*decomposition* — it isolates dynamic response from architecture — not as a
correction.

### The one real defect: an undocumented literal

The three `scram_floor_mw` values **do not mean the same thing**, and nothing
in the code says so:

```python
make_nuscale_set1:  scram_floor_mw=231.0,          # bare literal, NO comment
make_bwrx300:       scram_floor_mw=300.0 * 0.07,   # "ANS-5.1 decay heat"
make_natrium:       scram_floor_mw=345.0 * 0.07,   # "ANS-5.1 decay heat"
```

NuScale's `231.0` is **3 of 4 modules still running** — an *availability*
statement. The other two are **decay heat after a full scram** — a *thermal*
statement. Both are correct; neither is commented, so a reader cannot tell that
the same field carries two different physical meanings. **That is the fix: a
comment, and a scenario name that does not say "Partial SCRAM" when it is
partial for exactly one of three reactors.**

The axis decomposition, for reporting rather than correction:

| SMR-axis mean-score spread | |
|---|---:|
| All 567 runs | **10.29** |
| **Excluding S7** | **2.65** |
| S7 only | 57.31 |

**Excluding S7 the three reactors sit within 2.65 points** — NuScale 77.19,
Natrium 77.39, BWRX-300 74.75. That is the *dynamic-response* comparison:
inertia, droop and governor, with architecture held out. Including S7 the axis
is 10.29 and BWRX-300 drops to 64.07.

Both numbers are useful and they answer different questions:

| Figure | What it measures |
|---|---:|
| **10.29** | **The selection answer.** Reactor merit for this campus, contingency included |
| 2.65 | Dynamic response alone — is BWRX-300 *also* worse on inertia and droop, or only on granularity? |

The second matters because it is actionable: **BWRX-300 is not dynamically
inferior.** It trails by 2.4 points on everything except its own N-1. So the
mitigation is architectural — a companion source — not a reactor-control
problem, and that is a much cheaper class of fix.

## 4 · Recommendations

### Immediate — documentation, no new engineering

**R1. Rename and comment.** S7 is "largest single generating-unit trip,
islanded", not "partial SCRAM" — that name is true for exactly one of three
reactors. Comment `scram_floor_mw = 231.0` to say it is a 3-of-4-module
availability figure rather than decay heat. **Cost: minutes.**

**R2. Report 10.29 as the SMR axis**, with 2.65 alongside as the
dynamic-response decomposition and a sentence saying what each measures. The
useful consequence is that BWRX-300 is **not dynamically inferior** — it trails
by 2.4 points everywhere except its own N-1 — so the fix is a companion source,
not reactor control.

**R3. S8, a controlled generation-loss scenario — optional, and not a
correction.** Same fractional loss for all three would isolate dynamic response
cleanly. Worth doing if the decomposition needs to be defended in a review;
not needed to trust the selection result.

### Design options for the failure itself, ranked

**R4. Reconnect the grid earlier — cheapest by a wide margin.** S7 holds the
island for 115 minutes with a 138 MW source and 193 MW of load. The 138 kV tie
is the natural N-1 backup for a generation contingency; A4-a already makes
grid-parallel the base case. If the tie is available, reconnecting at t ≈ 40
rather than t = 150 eliminates the entire 316 MWh problem. **The 115-minute
island is an assumption, and it is the one doing the damage — it should be
justified or relaxed.**

**R5. Deeper load shed — zero capex.** The island can serve 138 MW. Load is
193 MW. Shedding a further ~55 MW of GPU (total ~53 % against the scenario's
current 25 %) closes it completely. For a *generation* contingency of this
depth, deep curtailment is the correct and standard response — this is exactly
the discretionary-load argument the whole facility is built on.

**R6. Non-nuclear bridge generation.** ~165 MW of gas or diesel gensets is
conventional data-centre practice and is sized by power, not energy, so it does
not scale with island duration. Compare against R4 on cost per avoided
MWh-unserved — if the grid tie is credible, R4 dominates.

**R7. Do not pair BWRX-300 with a single-unit islanded architecture.** If
BWRX-300 is selected on other grounds (licensing maturity, OPG precedent,
capital cost), the campus needs one of R4–R6 as a stated design requirement,
not an option. Multi-module plants get this for free.

**R8. Rejected — buy 800–850 MWh of storage.** 2× the largest option in the
sweep, procured for a single contingency, to solve an energy problem that R4 or
R5 solves for nothing. Recorded so the option is visibly considered and
visibly rejected.

## 5 · What this does not change

* **No load input moves. The W5 freeze is unaffected.**
* The 27 FAILs remain FAILs — they are correct, not artifacts. This is the
  first failure population in the project that survives diagnosis.
* A4.5's "bandwidth, not MW" stands for transient response. §2 identifies a
  *second, different* regime where energy binds; the two conclusions are about
  different timescales and do not conflict.

## 6 · Open

| ID | Item |
|---|---|
| **A5.1-a** | Is the 115-minute island duration justified? R4 hangs on it |
| **A5.1-b** | S8 controlled generation-loss scenario — optional decomposition, not a correction |
| **A5.1-c** | If BWRX-300 stays a candidate, which of R4/R5/R6 becomes a requirement |

## References

* `full/runs/*S7*.json` — 81 stored runs, 27 BWRX-300 failures
* `smr_bess_sim_v10.py` — `make_nuscale_set1`, `make_bwrx300`, `make_natrium`,
  `SMR.scram`, `scenario_7_partial_scram_reconnect`
* `A5_0_sweep_fifth.md` — the sweep this comes from
* `A4_5_bandwidth_vs_mw.md` — the transient-regime conclusion this does not disturb
* ANS-5.1 — decay heat basis for the 7 % floors
