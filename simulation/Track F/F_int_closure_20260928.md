# F-int closed — Track F complete (11 of 11), 28 September 2026

**Track F · 28 Sep 2026.** Closes the last row on the Track F gate. F-int's exit was:
*the suite is green, no published figure has moved without being named, and every artifact
carrying an F result states its grid mode* — plus decision F-6's islanded dashboard.
All four are met below, and two decisions Nathan made today (F-11 and F-12) are implemented.

Provenance classes: `measured` · `derived` · `sourced` · `assumed`.

---

## 0 · What landed today, in one paragraph

**F-11 decided and implemented** — the grid-parallel architecture's S7b now credits the tie at
an expected-delivery fraction that is a regional parameter, published at ERCOT, c = 0.9956
(`F_11_tie_credit_decision.md`). **Arm B re-run** under A2.6-d's corrected scoring, with its
result predicted before it was read and matched exactly. **The A/B comparison re-computed** on
both corrections: the islanding penalty is **−4.77 points**, which decomposes exactly into
**−2.31 of lost voltage support** (unchanged) and **−2.47 of lost import across S7b**, and the
second half falls **entirely on Natrium**. **Both dashboards rendered** — the grid-parallel one
re-rendered with its architecture and tie credit in the page, the islanded one new. **Suite at
24 checks, 24 PASS / 0 FAIL / 0 LEAK in one process.** And a **tenth instance** of one decision
living in one layer only was found and fixed along the way: the dashboard one-line still read
13.8 kV for the campus MV bus that A2.1-a moved to 34.5 kV.

## 1 · Decision F-12 — the grid-forming inverter is NOT credited in shed sizing

| | |
|---|---|
| **Question** | Should `_shed_deficit_mw` (the islanded post-scram shed sizing, A4-c-3) credit a grid-forming inverter's MW? F2-a left it open. |
| **Decided** | **No credit.** Nathan, 28 Sep. |
| **Why** | The former is **stored energy, not firm generation** — the same rule F2-c's TES-horizon fix (A-W5-d) applied to Natrium's salt tank. Crediting it at rating would size the shed as if a battery could hold a 70 MW deficit indefinitely. |
| **Alternative rejected** | Credit its MW over S7a's ~2 h island, horizon-limited like the TES tap. Defensible, but it would make shed size a function of state of charge, which nothing in the transient layer models. |
| **What moves** | **Nothing.** The former is off by default (`gfm_slow_mw=None`) and no published run uses it. The disposition is recorded so the next grid-forming study does not have to rediscover it. |
| **Revisit if** | a study adopts the former as a design element *and* models its SOC through the island. |

**The relay-signal item F2-a also left open is already closed** — F2-c fixed
`run_with_relays` to read the island bus (A-W5-e, 25 Sep). The gate still listed it as open;
that text was stale and is corrected in Rev T.

## 2 · Arm B re-run — predicted, then matched

**Prediction written before the comparison** (`f11_armB_rerun_check.py`): the only scoring
change between the 27 Sep arm-B store and today's is A2.6-d, so **exactly the 54 alarm-only
S7a runs (NuScale + Natrium) move, each by exactly +30.0, and nothing else moves.**

| | Result |
|---|---|
| Runs | **567 / 567, 0 errors**, 61.0 min, 2 workers (`logs/armB_rerun_20260928.log`) |
| Runs moved by exactly +30.0, S7a, no sub-term change | **54** (27 NuScale, 27 Natrium, 0 BWRX-300) |
| Any other change — score, verdict, or any of six category / raw terms | **0** |
| Arm-B S7a verdicts | **27 FAIL / 54 DEGRADED** — identical to arm A, as the 27 Sep amendment computed |

**PREDICTION HELD** (`measured`). So the corrected figures quoted on the gates since 27 Sep were
exact, and the store now agrees with them. The 27 Sep store is kept as
`full/runs_B_pre_A2_6_d_stored_20260927`.

## 3 · The A/B comparison, with both corrections applied

`f6_arch_compare.py` → `Track F/f6_arch_compare_20260928.json`. Seven common scenarios,
weight 6.50, both arms. **Arm A's S7b now carries F-11's tie credit; arm B's cannot.**

| Scenario | A | B | Δ |
|---|---|---|---|
| S1 AI training surge | 72.3 | 67.4 | −5.0 |
| S3 Cooling failure | 82.4 | 80.9 | −1.5 |
| S4 Black start | 71.0 | 69.6 | −1.4 |
| S5 Inference marathon | 85.9 | 85.9 | +0.0 |
| S6 Training → inference | 71.3 | 67.3 | −4.0 |
| S7a Prompt restart | 40.3 | 36.1 | −4.2 |
| **S7b Extended outage** | **64.6** | **43.2** | **−21.4** |

| Reactor | A best | B best | penalty | A mean (27) | B mean (27) | of which S7b |
|---|---|---|---|---|---|---|
| NuScale 4×77 | **78.83** | **76.03** | −2.80 | 78.39 | 75.70 | 0.00 |
| Natrium 345+155 | 77.49 | 68.48 | **−9.01** | 76.77 | 67.66 | **−7.40** |
| BWRX-300 | 58.78 | 56.31 | −2.47 | 57.86 | 55.34 | 0.00 |

**Mean islanding penalty over 81 configurations: −4.77** (range −9.21 to −2.45) =
**−2.31 voltage support** + **−2.47 S7b import** — exact to the rounding (`derived`).
**Reactor order NuScale > Natrium > BWRX-300 in both arms.** Sign check PASS.

### What this changes about Track F's conclusion

The 27 Sep reading was *"the physics islanding penalty is small, 1.7–3.3 points, and it is
voltage."* With the tie credited where it exists, that is still true **for NuScale and
BWRX-300** — and **false for Natrium**, which loses **9.0 points** without a tie because its
decay-heat floor cannot carry a 24–72 h outage and the tie is what would have. So:

- **Architecture and reactor interact.** NuScale is the reactor that needs the tie least
  (three of four modules carry S7b, derived under F5); Natrium is the reactor that needs it most.
- **That pairs architecture C with NuScale.** An island-first campus pays NuScale's ~2.7-point
  voltage-support penalty during its interim; a Natrium campus would pay ~9.
- **The reactor recommendation does not move in either arm**, but the grid-parallel margin
  over Natrium is now **1.09 points** at ERCOT (F-11 §3) — say so wherever it is quoted.

The storage #1 differs between arms (Megapack 48u in A, TENER 64u in B) by **0.02 points** —
**noise, not a finding**, as on 27 Sep.

## 4 · The two dashboards (decision F-6)

| File | Architecture | Runs | Notes |
|---|---|---|---|
| `dashboard_v13_full.html` / `_STANDALONE.html` | **A — grid-parallel** | 648 | re-rendered from the sweep of record with F-11 applied; page states architecture A, the 7.50 vs 6.50 comparability rule, and the tie credit (ERCOT, c = 0.9956) |
| `dashboard_v13_islanded.html` / `_STANDALONE.html` | **B — permanently islanded** | 567 | new; S2 absent (not applicable), no tie credit, and the scope limit stated in the header: two dispatch-layer architectures sharing one islanded transient |

**How:** the generator was changed first, then both pages rendered from it — `generate_html`
now reads the architecture from the run records (`ARCH_TEXT`) and refuses a store that mixes
architectures, and `gen_full_dash.py` takes `RUNS_STORE`. Rendered in headless Chromium: all
plots draw, no script errors. `_STANDALONE` copies inline Plotly 2.35.2 for offline review.

**Found while rendering — tenth instance of the defect family:** the dashboard one-line labelled
**b4 and b5 at 13.8 kV**, and the slow-ESS selector said *(13.8 kV)*. The model has built both
buses at **34.5 kV since A2.1-a**; `mv_voltage_sync` checks the model and the A2 scripts but
never the dashboard template. Fixed in the generator; b1 (SMR terminal, 13.8 kV) is correct and
unchanged. **No number moved — it was a label.**

**Validation dashboard:** its suite header was a hard-coded **"5 / 5 PASS"** — true once, stale
for weeks. Now derived from the rows, and re-rendered against today's 24-check run.

## 5 · The suite — 24 checks

**24 PASS / 0 FAIL / 0 LEAK, one contiguous process**, ANDES 1.10.1 / pandapower 3.5.5,
`logs/regression_v13_20260928_f11.log`. New check **`tie_credit_arch`** (F-11): arm B gets
c = 0 at every region; region `none` gives 0; the credit is not inert (Natrium S7b 30.8 → 94.7)
and NuScale does not move; and every stored S7b record carries the region the scorer is set to.
**Falsified** by pointing it at the pre-F-11 store: *"store disagrees with scorer: 81 arm-A
records"* — FAIL, as it must.

## 6 · Figures that moved today — every one named

| Figure | Was | Now | Why |
|---|---|---|---|
| Sweep-of-record verdicts | 240 / 327 / 81 | **267 / 327 / 54** | F-11: the 27 Natrium S7b runs go FAIL → PASS |
| Natrium S7b (27-config mean) | 29.7 | **93.8** | F-11 |
| Best by reactor (8-scenario mean) | 78.66 / 71.26 / 60.61 | **78.66 / 77.57 / 60.61** | F-11, Natrium only |
| NuScale's lead over Natrium | 7.40 | **1.09** | F-11 (never below 1.06 at any credit) |
| F2-b's "tie credited" upper bound for BWRX-300 | S7b 73.4, mean +7.41 | **0.0, +0.00** | correction: A5.3 zeroes a collapsed island whatever the energy balance |
| Islanding penalty, 7 common cells | −2.31 | **−4.77** | F-11 gives arm A an S7b credit arm B cannot have |
| Arm-B stored S7a (54 runs) | 27.2–29.5 / 18.0–21.3 | **+30.0 each** | A2.6-d, now in the store |
| Suite | 23 checks | **24** | `tie_credit_arch` |

**Unchanged:** the top configuration and its score, every S1–S7a figure in the sweep of record,
the reactor order in both arms, and every transient result.

## 7 · Still open — none of it Track F's to close

- **Mode 3 (repair-limited outages, days to weeks) is in no layer** — every availability
  figure is optimistic by an unquantified margin. Carried, not closed.
- **The cold black start from a de-energised campus does not exist** in either arm (F2-b §2).
- **A4-f / A4-d** — does a stage-1 UFLS shed deserve the 30-point CB penalty? Track A.
- **C2.1-a and C2.1-b** — the inverter rating and the 20 ms direct transfer trip. Track C / Nathan.
- **The S6 transition frequency** — sets the T6 loss-of-life OPEX term. Track D input.
- **PJM's co-location service terms** are still in FERC's paper hearing — re-verify before
  quoting F-11's PJM-interim figure in a report.
- **The project map's share pin** is behind the live version — only Nathan can move it.

## 8 · Portfolio note

The reportable result is the decomposition: a two-architecture comparison over 486 paired
runs where the answer is *"islanding costs every reactor about 2.3 points of voltage support,
and costs Natrium a further 7.4 points because it is the only reactor that needs the grid to
ride out a multi-day outage."* That is a design finding a developer can act on — it says which
reactor to pair with an island-first build — and every number behind it was predicted, proven
inert off-path, or falsified before it was trusted.
