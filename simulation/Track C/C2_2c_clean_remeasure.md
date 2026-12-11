# C2.2-c: The Requirement Table, Re-Measured Clean — and C2-a Rev B

**Track C · 2026-09-11 · C2.2 step 3 · supersedes the C2.1 §5 table**

Two defects were fixed before re-running: `c2_1_shed.build`'s silent `fast_retune=(2.0, 5.0)` default
(C2.2-b) and the control callback advancing by `h` while firing at the output cadence (C2.2-a §6).

> **Every verdict in the C2.1 requirement table survives the clean re-measurement. Two nadirs moved by
> 0.2–0.3 Hz, the ripple fell from 0.28 Hz to 0.010–0.047 Hz, and the one row C2.2-a could not call either
> way is now decisively a fail. The requirement stands as stated: a 250 MW former AND a 20 ms shed.**

---

## 1 · The table, on as-built plant gains

BWRX-300 S7 scram, machine out, 250 MW or 150 MW grid-forming former at device-base 2 % droop, ±3 Hz
limiter, anti-windup and restoration at their now-correct time constants. **Plant gains as built
(`Kpg 0.1 / Kig 0.5`), recorded per row rather than inherited from a default.**

| Former | Shed at | Retained | Nadir | Settle | Peak | Ripple | Verdict |
|---:|---:|---:|---:|---:|---:|---:|---|
| 150 MW | t + 200 ms | 0 | 57.00 | — | 1.690 pu | 0.016 | fails on current |
| 150 MW | t + 60 ms | 0 | 58.63 | 59.97 | 1.690 pu | 0.010 | fails on current |
| 150 MW | t + 20 ms | 0 | 59.57 | — | 1.690 pu | 0.018 | fails on current |
| 250 MW | t + 200 ms | 0 | 58.46 | — | 1.020 pu | 0.014 | fails on frequency |
| **250 MW** | **t + 20 ms** | **0** | **59.69** | 59.95 | **1.019 pu** | 0.014 | **HELD** |
| 250 MW | t + 20 ms | 100 MW | 58.97 | — | 1.019 pu | 0.047 | fails on frequency |

**What moved against C2.1.** The 150 MW / 20 ms nadir improved 59.44 → 59.57 and the 250 MW / 200 ms case
worsened 58.75 → 58.46 — both inside the 0.28 Hz ripple the old rows carried, which is the point. **The
100 MW-retained row went 59.16 → 58.97**: C2.2-a could not call it because its ±0.14 Hz bar straddled the
59.3 Hz pickup. At ±0.02 Hz it is 0.33 Hz below pickup. **It fails, and now that is a measurement rather
than a guess.**

**What did not move at all.** Every peak output, to three decimals. The current axis never depended on the
plant gains, which is consistent with C2.1's finding that the 200 ms pre-shed window is inertialess.

## 2 · C2-a Rev B — and the two candidates behave differently

C2.2-a proposed adopting both the former's power filter `Tr = 0.05` and a virtual resistance `rf = 0.06`.
Measured separately on the held case, they are not the same kind of change:

| 250 MW · 20 ms · 0 retained | Nadir | Peak | Ripple |
|---|---:|---:|---:|
| Quiet baseline | 59.692 | 1.0186 | 0.0137 |
| **+ `rf = 0.06` only** | **59.704** | **1.0161** | 0.0137 |
| + `Tr = 0.05` only | 59.549 | 1.0187 | 0.0137 |
| + both (arm R, whole table) | 59.543 | 1.0162 | **0.0002** |

* **`rf` is free.** Virtual resistance slightly *improves* both the nadir and the peak. REGF1 ships with
  `rf = 0`, which is not a physical inverter — every grid-forming control has damping resistance, virtual
  or real. **Adopt it.**
* **`Tr` costs 0.14 Hz of nadir**, which is the expected trade: filtering the power fed to the droop law
  buys damping and spends response speed. On a quiet configuration the ripple is already 0.014 Hz, so it
  is paying for something already bought. **Do not adopt by default.**
* **`Tr` is the mitigation for A4.5's retune, not a general setting.** C2.2-b measured it suppressing the
  retune's 0.280 Hz ripple to 0.018. It belongs with `Kpg = 2.0`, conditionally.
* **And the bundle is not robust:** with both terms, the 150 MW / 60 ms case **fails to converge**,
  reproducibly, where the quiet configuration runs it fine. A parameter set that makes one case of six
  diverge is not a default.

**Decision C2-a Rev B:** `wdrp = 0.02 × 500/Sn` · `dw` limiter ±3 Hz · `Pmax/Pmin` ±1.0 pu device ·
current limit 1.2 pu as a verdict · anti-windup tracking τ = 2 s **on the measured callback period** ·
restoration Ki 0.02 with the ±36 mHz deadband · **`rf = 0.06`** · **`Tr = 0.005` (default) unless A4.5's
retune is adopted, in which case `Tr = 0.05` comes with it.** *Risk:* the `Tr`+`rf` divergence is not
understood, only avoided.

## 3 · A measurement note worth keeping

The control callback's period, now measured rather than assumed, is **not constant**: 33.2 ms in some runs
and 6.6–13.2 ms in others. ANDES calls the perturbation hook more often around events. Any external
controller attached this way must therefore integrate on the measured interval — **a fixed `h` is wrong in
both directions**, and this is what made C2.1's time constants 8× slow.

## 4 · Where C2.2 stands

Done: the ripple's cause (C2.2-b), the sampling limits (C2.2-a), the clean table (here), and C2-a Rev B.
**Remaining for C2.2:** re-test C1's configuration result — slow-only holds, fast-only and both collapse —
at the corrected droop base, then sweep **former rating × shed latency together** and publish the
retained-load boundary in hall steps. The boundary is now worth publishing: **margin resolution is
±0.02 Hz on a quiet configuration**, against the ±0.14 Hz that made C2.2-a refuse it.

## Files

* `c2_2c_remeasure.py` — both arms, with the plant gains and former parameters recorded per row
* `c2_2c_armQ.json`, `c2_2c_armQ_rest.json`, `c2_2c_armR.json`, `c2_2c_split.json`
* Fixes: `c2_1_shed.py` (no default retune), `c2_1_former.py` (measured callback period)
