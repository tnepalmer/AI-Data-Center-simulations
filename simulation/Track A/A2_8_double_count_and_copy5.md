# A2.8 — The A2.6 Double Count, and Frozen Copy #5

**Track A · 2026-09-09 · corrects A2.6 and A4.8**

Started as "fix `L_BOP`." It was two defects stacked, and the second had been
hiding for three sprints behind a placeholder.

---

## Defect 1 — A2.6 counted every transformer twice

A2.6 added A2.2's branch impedances to the dispatch layer as series feeders
ahead of the transformers, on this stated basis:

> *"A2.2's cable impedances are **feeder-only** — derived from Southwire SPEC
> 46702 and the 40 m / 8 µΩ-per-m busway, not feeder-plus-transformer — so they
> can be added in series ahead of the transformers without double counting."*

**That was wrong, and it was never checked against A2.2's own derivation.**
`a22_unit_substation.z_pu_on_base()` returns a *transformer bank* impedance:

```python
def z_pu_on_base(n_units, kva_each, pct_z, base=BASE_MVA):
    """Parallel transformer bank impedance, per-unit on the SYSTEM base."""
    return pct_z * base / (n_units * kva_each / 1e3)
```

Decomposing every branch:

| Branch | Transformer x | Cable x | **Transformer share** |
|---|---|---|---|
| L_GPU | 0.1462 | 0.00115 | **99.2 %** |
| L_Cool | 1.1699 | 0.00917 | **99.2 %** |
| L_BOP | 64.3467 | 0.00917 | **100.0 %** |

`L_BOP`'s 64 pu is **one 500 kVA transformer on a 500 MVA base** — 0.065 × 1000
= 65. It was never a cable.

The dispatch layer already models T4–T7 explicitly, so A2.6 put a second
transformer in series with each of them. **ANDES is unaffected**: its 9-bus model
has lines and no transformers, so transformer-inclusive branches are correct
there, and A2.3 applied them correctly.

### The placeholder transformers were also wrong

Comparing what the dispatch layer modelled against what A2.2 actually specifies:

| | Dispatch sn_mva | vk % | z on 500 MVA | A2.2 bank | z on 500 MVA | Error |
|---|---|---|---|---|---|---|
| T4 cooling | 100.0 | 7.0 | 0.3500 | 27.5 MVA (11 × 2500) | 1.1818 | **3.4× too stiff** |
| T6 GPU | 250.0 | 6.0 | 0.1200 | 220 MVA (88 × 2500) | 0.1477 | 1.2× |
| **T7 BOP** | **15.0** | 5.0 | 1.6667 | **0.5 MVA** | **65.0** | **39× too stiff** |

**T7 was rated 15 MVA to serve a 0.3 MW load — 50× oversized.** That single
placeholder is why bus 9 looked comfortable in every study ever run on this
model.

### Fix

- Dispatch feeders → **cable-only** (0.0006–0.009 pu).
- T4 → 27.5 MVA / 6.5 %, T6 → 220 MVA / 6.5 %, T7 → **0.5 MVA** / 6.5 %.
- ANDES unchanged. `MV_FEEDERS_ANDES` added as a declared mirror of
  `andes_v12.LINES` so the two layers stay provably related rather than
  accidentally different.
- `feeder_sync` now checks the mirror for equality **and** asserts the cable-only
  values are strictly smaller than the transformer-inclusive ones — an
  inequality that catches a re-introduced double count without pinning a value.

### Effect at the design load point, islanded

| Bus | Pre-A2.6 (no feeders) | A2.6 (double-counted) | **A2.8 (correct)** |
|---|---|---|---|
| b4 | 0.9818 | 0.9761 | 0.9804 |
| **b6 cooling** | 0.9728 | 0.9241 | **0.9478** |
| b8 GPU | 0.9557 | 0.9368 | 0.9717 |
| b9 BOP | 0.9813 | 0.9542 | 0.9625 |

**A2.6's qualitative finding survives** — the governing bus is still **b6
(cooling)**, not the GPU bus. Its margin is **+0.0478**, not the +0.0241 A2.6
reported. The corrected model sits between the two earlier versions, which is
exactly what removing a double count while right-sizing transformers should do.

---

## Defect 2 — frozen copy #5, hidden behind the placeholder

Right-sizing T7 to 500 kVA made S4 black start **worse**, not better: bus 9 fell
to 0.5350 pu and `CB_T7` tripped on **`THERMAL (T7 = 1031.6 %)`**.

T7's *mean* loading was 75.9 % — correct for 0.3 MW through a 500 kVA unit. Only
the peak was absurd. The cause, in `scenario_4_black_start`:

```python
# Phase 0 (0-2 min): only BOP (emergency lighting, fire systems)
if m < 2:
    gpu[i] = 0; net_load[i] = 0; bop[i] = 3.0        # <-- FACILITY_BOP_MW is 0.3
```

**A hardcoded 3.0 MW against a constant of 0.3 — 10× stale**, left over from
before A1.4 moved `FACILITY_BOP_MW` from 6.0 to 0.3. Every other phase in the
same function uses the constant. This one line did not follow.

**This is the fifth frozen copy of the load model this project has found.** It
survived A1.7's constant patch, A1.8's `load_model_sync` guard, A4.0c's hunt that
killed copies #3 and #4, and three full 567-run sweeps — because **a 15 MVA T7
made 3.0 MW read as 20 % loading.** Only correcting the transformer made a
three-sprint-old stale literal visible.

### The guard, and the anchor mistake I made twice

`load_model_sync` already catches S3's `cool[i] = 55` literal. Extended to reject
any bare numeric literal assigned to a `bop` or `cool` array in any scenario
builder. (`gpu` and `net_load` literals are legitimate load *profiles*, not
copies of constants, and are deliberately not caught.)

**The first version of the extension passed on the broken code.** The offending
line is `gpu[i] = 0; net_load[i] = 0; bop[i] = 3.0` — `bop[i]` sits mid-line
after two semicolons, and a `^\s*` anchor never matches it. **That is the third
time in this project a guard has been defeated by its own anchor.** Rewritten to
strip comments per line and then search anywhere in the code; the comment
stripping is what keeps it from firing on the explanatory comment that quotes the
defect verbatim.

Falsified: reverting the literal produces
`FAIL … scenario builder assigns a literal bop[i] = 3.0 — frozen copy of a constant`.

### S4 after both fixes

| | Before | After |
|---|---|---|
| b9 minimum | 0.5350 pu | **0.9768 pu** |
| T7 peak loading | 1031.6 % | **65.4 %** |
| Breaker tripped | yes (`CB_T7_THERMAL`) | **no** |
| Verdict / score | FAIL / 27.2 | **DEGRADED / 68.2** |

Regression: **13/13**.

---

## What this does to A4.8

A4.8 reported the 45 S4 failures as *"a flagged modelling artifact of the lumped
BOP branch"* and recommended splitting or re-deriving `L_BOP`. **The diagnosis
was directionally right and mechanically wrong.** It was not lumping. It was a
double-counted transformer plus a stale literal, and the fix is neither of the
two things A4.8 proposed.

Everything in A4.8 that depends on the dispatch-layer voltages must be
re-derived:

| A4.8 result | Status |
|---|---|
| All 27 over-frequency trips eliminated | **Stands.** A4.7 is a TDS-layer fix; the dispatch network does not touch it |
| Storage sizing now moves the S6 peak | **Stands** |
| `cat_volt` −4.52 | **Overstated** — includes the double count |
| Governing bus b8 → b6 | **Stands qualitatively**, margin +0.0478 not +0.0241 |
| 45 new CB trips in S4 | **Withdrawn** — the defect is fixed |
| A4.5 "bandwidth not MW" survives | **Stands**, and the excluding-S4 caveat is no longer needed |

**A fourth sweep is required.** That is the cost of A2.6's unchecked assumption,
and it is worth stating plainly.

---

## Design Decision Log

### A2.8-a · Dispatch-layer network correction

| | |
|---|---|
| **Decision** | Dispatch feeders carry **cable-only** impedance; T4/T6/T7 are re-rated to A2.2's actual banks (27.5 / 220 / **0.5** MVA at 6.5 %). ANDES keeps transformer-inclusive branches. `MV_FEEDERS_ANDES` declares the mirror. |
| **Alternatives** | Keep A2.6's values and accept the double count (rejected — it inflates every voltage penalty and manufactured 45 false failures). Remove the feeders entirely (rejected — cable impedance is small but real, and removing it returns to A2.6-1's original defect). Split `L_BOP` as A4.8 recommended (rejected — the branch was never a cable, so splitting it fixes nothing). |
| **Key assumptions** | A2.2's %Z = 6.5 % and its bank sizing; bus 7 remains a flagged modelling artifact and T5 is left as-is. |
| **Reason selected** | It is the only arrangement in which each physical element appears exactly once, and it makes the two layers' different numbers *declared* rather than accidental. |
| **Risks** | (1) T5 / bus 7 is still an unresolved artifact A2.2 flagged. (2) `L_ESS` is still a placeholder. (3) A 0.5 MVA T7 is now a genuinely stiff-limited bus — any future scenario that puts real load on b9 will find it. |
| **Revisit if** | Bus 7 is merged or split per A2.2's recommendation; vendor %Z lands outside 6.0–7.5 %. |

### A2.8-b · Frozen copy #5

| | |
|---|---|
| **Decision** | S4 phase 0 uses `FACILITY_BOP_MW`, not a literal. `load_model_sync` rejects any numeric literal assigned to a `bop` or `cool` array in any scenario builder. |
| **Alternatives** | Set phase 0 to a fraction of BOP for "emergency systems only" (rejected — black start energises the full house block first, and inventing a fraction would be a new unsourced number). |
| **Key assumptions** | Black start energises the complete 0.3 MW BOP block in phase 0. |
| **Reason selected** | The constant is the derived value; nothing justifies a different one. |
| **Risks** | The guard covers `bop` and `cool` only. A stale `gpu` or `net_load` literal would still pass, and cannot be caught the same way because those arrays legitimately carry profile shapes. |
| **Revisit if** | A sixth copy appears in a form this guard cannot see. |

---

## Next engineering step

**Re-run the 567-run sweep.** Clear `acache` and the resume directory first —
the cache key covers loads and disturbances but not the network, so every entry
would return stale.

Then A4.8's numbers are superseded and the freeze package can quote a set of
results in which every physical element is modelled exactly once.
