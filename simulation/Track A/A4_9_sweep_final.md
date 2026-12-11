# A4.9 — The 567-Run Sweep, Final

**Track A · 2026-09-10 · 567/567, zero errors · supersedes A4.8**

The fourth and definitive sweep. Carries six corrections: A2.3's line
impedances, A2.6's dispatch-layer feeders, the T6 `vkr` correction, the
`UV_TRIP_T_S` re-basing, A4.7's REECA1 charging fix, and A2.8's double-count and
transformer re-rating. Compared run-for-run against the pre-fix archive, 567
matched pairs.

---

## 1 · A4.7 holds. Every over-frequency trip is gone.

| | PRE | POST |
|---|---|---|
| Runs with an OF trip | **27 / 567** (all BWRX-300 × S6, OF2_1547) | **0 / 567** |
| Campus peak frequency | 62.0697 Hz | **61.2714 Hz** |

| SMR | PRE (all runs identical) | POST range | Δ peak |
|---|---|---|---|
| BWRX-300 | 62.0697 | 60.9937 – 61.2714 | **−0.7983** |
| Natrium | 61.3476 | 60.6138 – 60.7391 | −0.6085 |
| NuScale | 61.4658 | 60.7722 – 60.9377 | −0.5281 |

The PRE column is one number per reactor across all 27 runs — nine slow-ESS
options, three fast layers, no variation. That is what an inert asset looks like.
The POST spread is the fix, measured.

## 2 · A2.8 holds. The S4 artifact is gone.

| S4 Black Start | A4.8 sweep | **This sweep** |
|---|---|---|
| Runs failing | 45 / 81 | **0** |
| Mean score change | −19.97 | **−1.00** |
| Worst bus voltage | 0.5287 pu (b9) | inside band |

No bus in any of 567 runs falls below 0.90 pu, b9 included.

---

## 3 · New finding — 18 S6 failures on an instantaneous thermal element

18 runs moved DEGRADED → FAIL, all S6, all BWRX-300, all one event:

```
CB_T6_THERMAL (T6 = 108.6 % > 105.0 %)   at 246.6 MW load
```

S6 peak transformer loading, and this is the whole story in one table:

| Transformer | PRE (placeholder ratings) | POST (A2.2 banks) | Pickup |
|---|---|---|---|
| T4 cooling | 23.1 % | **85.7 %** | 110 |
| **T6 GPU** | 97.5 % | **108.6 %** | 105 |
| T7 BOP | 2.2 % | 66.0 % | 120 |

**Same MVA flow, two denominators.** 238.9 MVA is 95.6 % of the old 250 MVA
placeholder and **108.6 % of A2.2's actual 88 × 2500 kVA = 220 MVA bank.** The
placeholder was hiding it.

### Two separate conclusions — and (a) was later withdrawn

**(a) Sizing — WITHDRAWN by A2.2-c.** This section originally read "the GPU
transformer bank runs 8.6 % over nameplate … A2.2 owes a decision." It does not.
The 9-bus model splits the bank by **tier**; A2.2's architecture splits it by
**geography** — one 3000 kVA unit per 2 pods, serving mixed load. There is no
"GPU transformer." On the real architecture the S6 peak loads the working units
to **95.3 %**, and the tiers do not peak together, which is the whole reason
they share a transformer. See `A2_2c_transformer_bank.md`.

**(b) Protection — stands, and is the real defect.** An **instantaneous 105 %
thermal element is not how transformer protection works.** IEEE C37.2 device 49
is a thermal replica that integrates over τ_w ≈ 4 min; at `DT_S = 60 s` a
108.6 % reading is one minute of loading, which A2.2-c computes as a **+0.68 °C**
hot-spot excursion. What would matter at 60 s is 4–6 pu — a fault, not a load
transient.

This is the **same defect family A2.6 found on the undervoltage side**: every
element in `BREAKER_DEFS` is instantaneous. A2.6-b specified definite-time
device 27 settings; the thermal side needs the same treatment, tracked as
**A2.6-c**. Until it lands, these 18 FAILs are a protection-modelling artifact,
not failures.

---

## 4 · A4.5 confirmed at full strength

Design-axis mean-score spread. **Quote the excluding-S6 column** — the all-567
figures are contaminated by the CB_T6 artifact above.

| Axis | PRE | POST (all 567) | **POST excl. S6** |
|---|---|---|---|
| SMR selection | 12.08 | 13.32 | **11.52** |
| Slow ESS | 0.34 | 0.44 | **0.49** |
| Fast layer | 0.29 | 1.88 | **0.26** |

The all-567 fast-layer figure of 1.88 is **entirely the artifact**: the 18 trips
land 9 and 9 on two of the three fast options and zero on the third, so a −30
penalty falls unevenly across an axis whose real spread is 0.26.

Slow ESS, excluding S6:

| | Score | Option |
|---|---|---|
| best | 69.96 | TENER 64u — 200 MW / 400 MWh |
| worst | 69.47 | Na-ion 56u — 112 MW / 196 MWh |
| | **0.49** | **spread, for +79 % power and 2× energy** |

> **"Bandwidth, not MW" is confirmed on storage that can charge in both
> directions.** Track C's guidance stands, and now rests on a model where the
> asset actually participates.

Fast layer, excluding S6: CleanSource flywheel 69.86, combined 69.80, Skeleton
69.60 — a 0.26 spread, and **the inversion reported in A4.8 does not survive.**
That earlier "more fast MW is actively worse" was the S4 artifact. Withdrawn.

---

## 5 · The headline is intact

| | PRE | POST |
|---|---|---|
| S7 runs tripping UFLS stage 1 | **81 / 81** | **81 / 81** |

Survives all six corrections.

| Verdicts | PASS | DEGRADED | FAIL |
|---|---|---|---|
| PRE | 243 | 297 | 27 |
| POST | 243 | 279 | **45** |

18 changed verdict, all the CB_T6 thermal case. **PASS count is unchanged at
243.**

Mean score change **−2.44** (A4.8's double-counted sweep showed −6.51). By
scenario: S1 −1.09 · S2 −0.84 · S3 −2.39 · S4 −1.00 · S5 −0.63 · **S6 −8.21** ·
S7 −2.91. Only S6 moved materially, and §3 explains it.

---

## What A4.8 got wrong

| A4.8 claim | Status |
|---|---|
| 45 S4 failures are a "lumped `L_BOP`" artifact; split or re-derive it | **Withdrawn.** It was a double-counted transformer plus frozen copy #5. Neither proposed fix would have worked |
| `cat_volt` −4.52 | **Superseded** — that included the double count |
| Fast-layer axis 4.26× | **Withdrawn** — artifact |
| "More fast MW is actively worse" | **Withdrawn** — artifact |
| All 27 OF trips eliminated | **Stands** |
| A4.5 survives | **Stands, strengthened** |

---

## Next

1. **A2.6-c — thermal elements need a time characteristic** (device 49,
   τ_w ≈ 4 min), the same fix A2.6-b applied to the undervoltage side. Clears
   the 18 S6 FAILs.
2. **A2.2-c / A2.2-d — settled.** No overload; hot standby selected.
3. **A2.9 — secondary frequency restoration — landed**, and it makes this sweep
   stale. Re-run once A2.6-c is in.
3. **Regenerate the dashboard** — four sweeps stale.
4. **A2.7 one-line**, the portfolio piece.

Nothing here changes a load input. **The W5 freeze is unaffected.**
