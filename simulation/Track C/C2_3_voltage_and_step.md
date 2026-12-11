# C2.3: Q5 Is Closed — and the Solver Step Has Never Been Set in This Project

**Track C · 2026-09-12 · closes Q5 (open since C1) · amends C2.2-a §1 and §3 · project-wide action for Track A**

Q5 asked why every surviving run bottoms out near **0.768 pu**, close to the 0.70 pu GPU undervoltage element
and inside ERCOT's mandatory ride-through band. C3.0 sharpened it: the **350 MW** former that holds the
checkpoint did so at **0.6625 pu** — a *bigger* former producing a *deeper* sag, which is backwards for
anything that behaves like a capacity limit.

It is backwards because it is not physics.

> **`ANDES TDS.config` has no `h` key.** `andes_v12.run_tds` (line 507) and every Track C script set
> `ss.TDS.config.h = 1/240`, which silently creates an unused attribute. The runtime step comes from
> **`tstep`**, whose default is **1/30 s = 33.3 ms — two cycles of 60 Hz**. Every time-domain simulation in
> this project, across six sweeps, has run at 33.3 ms.
>
> **At a step that is actually applied, the voltage excursion converges to 0.729 pu and never crosses 0.70.
> The 1.14 pu over-voltage disappears entirely. Every Track C held/not-held verdict is unchanged.**

---

## 1 · The mechanism, from the ANDES source rather than inferred

```
TDS.config keys: method tol t0 tf fixt shrinkt honest TSTEP max_iter refresh_event ...
                                                      ^^^^^  no 'h'
self.deltat = config.tstep ;  self.h = self.deltat
logger:  "Fixed step size: h={1000 * self.config.tstep:.4g} ms."
```

Measured directly on a built case: `'h' in ss.TDS.config.as_dict()` → **False**; after
`ss.TDS.config.h = 1/240` and `TDS.init()`, **`ss.TDS.h = 0.03333`**.

Two independent confirmations that `h` is inert:

| Swept | Range | Stored points | vmin (bus 6) | vmax (bus 8) |
|---|---|---:|---:|---:|
| `config.h` | 1/240 → 1/3840 (**16×**) | 23, 23, 23 | 0.7138, 0.7138, 0.7138 | 1.1373 ×3 |
| `config.tstep` | 1/30 → 1/240 (**8×**) | 23 → 149 | 0.7138 → **0.7320** | 1.1373 → **1.0129** |

Both runs with every callback removed, so nothing of mine is in the loop.

**This also re-explains C2.2-a's "30 Hz trace".** C2.2-a reported a 240 Hz solution being decimated to 30 Hz
for storage. There was never a 240 Hz solution. **The trace is at 30 Hz because the solver is at 30 Hz**, and
`callpert` fires once per step for the same reason. The observation was right; the mechanism was not.

**It also invalidates C2.2-a §3's step-independence test.** That test ran `h` = 4.17 / 2.08 / 1.04 ms and
reported the ripple at 0.284 / 0.277 / 0.271 Hz. All three ran at 33.3 ms. What moved was `install_former_controls`,
which was passed the same `h` and used it as its integration period (the defect C2.2-a §6 found and C2.2-c
fixed). **The conclusion — "the ripple is not numerical" — still stands**, because C2.2-c's re-measurement and
the convergence study below both hold it, but *the test as written could not have detected a numerical
artefact.* Eighth instance of this project's recurring defect family, and the first in the solver itself.

## 2 · Step convergence — 350 MW former, checkpoint case

| Step | vmin | vmax | time below 0.70 pu | Nadir | Peak output |
|---:|---:|---:|---:|---:|---:|
| **33.3 ms** (de facto, all six sweeps) | **0.6625** | **1.0801** | **0.0667 s** | 59.4969 | 0.7274 |
| 16.7 ms | 0.6737 | 1.012 | 0.050 s | 59.4932 | 0.7270 |
| 8.3 ms | 0.7194 | 1.012 | 0 | 59.4878 | 0.7256 |
| **4.2 ms** | **0.7272** | 1.012 | **0** | 59.4838 | 0.7254 |
| 2.1 ms | 0.7286 | 1.012 | 0 | 59.4831 | 0.7254 |

**vmin converges monotonically upward and settles by 4.2 ms** (240 → 480 Hz moves it 1.4 mpu). Frequency
converges to **0.7 mHz** and peak output to **0.2 mpu** by the same step. **The undervoltage crossing exists
only at 33.3 and 16.7 ms. It is a discretisation artefact of a sub-cycle transient sampled every two cycles.**

## 3 · What Q5 actually was, and its answer

Before the step was fixed, the measurement itself located it:

* **The minimum is at bus 6 (cooling), not bus 8 (GPU)** — and all nine buses move together within 0.05 pu.
  It is a **common-mode island voltage swing**, not a feeder voltage drop.
* **It is the machine trip, not the shed.** Same island with the shed at 20 ms, 200 ms and never: 0.7139 /
  0.7076 / **0.7076**. Removing the shed entirely changes nothing.
* **It is a damped ring, not a depression.** Undershoot at t + 20 ms, overshoot at t + 53 ms, gone by
  ~0.3 s — the whole event lives inside **one 33.3 ms window**.
* **It is not reactive capability.** The former's peak reactive output is **0.09–0.18 pu** of its rating
  against a 1.0 pu limit. It is nowhere near Q-limited in any case.

**The answer to Q5, at a converged step:** the deepest excursion in the whole set is **0.729 pu for ~37 ms**,
with **25 ms below 0.80 pu** and **no time below 0.70 pu in any case**. Against the two things that matter:

| Requirement | Limit | Measured | Margin |
|---|---|---|---|
| GPU undervoltage element | trip below 0.70 pu for **0.500 s** | never below 0.70 pu | does not pick up |
| ERCOT LEL ride-through | must ride 0.50–0.80 pu for **0.5 s** | 0.025 s in that band | **20× inside** |
| ERCOT / IEEE 1547 continuous | 0.90–1.10 pu | 0.037 s below 0.90; **0 s above 1.10** | transient only |

**Q5 closes as an artefact, not a finding** — and the 1.14 pu *over*-voltage, which nobody had looked at
because nobody was reporting vmax, closes with it: **1.0801 → 1.012 pu.**

## 4 · One hypothesis raised and falsified, recorded

`Qdrp` **does** carry the `wdrp` defect. From the REGF1 source, the voltage loop is
`vref2 = (PIqlim_y − Qsen_y)·Qdrp + vref` with `Qe = −vd·Iq + vq·Id`, i.e. the **network injection in system
base**. Neither `wdrp` nor `Qdrp` carries a base flag, while `xf` and `rf` carry `z=True` and **are**
converted device → system at `setup()` (verified: `xf = 0.2` becomes 0.4 at 250 MW, 0.667 at 150 MW). So
C1's `Qdrp = 0.045` is **1.35 % voltage droop on a 150 MW unit and 3.15 % on a 350 MW one** — the same
parameter is a different machine at every rating, and the softer droop goes with the bigger former, which
predicted the sign of the C3.0 observation.

**It is not the cause.** Holding the *device-base* droop at 4.5 % across ratings moved vmin by **5 mpu**
against a 69 mpu rating spread:

| | 150 MW | 250 MW | 350 MW |
|---|---:|---:|---:|
| `Qdrp` as built (0.045 system) | 0.7314 | 0.7139 | 0.6625 |
| `Qdrp` at device-base 4.5 % | 0.7262 | 0.7171 | — |

**Hypothesis rejected by measurement.** The rating dependence was the discretisation, not the droop — which
§2 then confirmed by removing it. **But the base asymmetry is real and still needs a decision**: `Qdrp` is
the last C2-a parameter left on an ANDES default *and* on the wrong base, and it should be set the way
`wdrp` is. It is now a tuning question rather than a suspect.

## 5 · What this costs, and what it does not

**Nothing in Track C's deliverable moves.** Four cases spanning the requirement table's corners, each at both
steps:

| Case | Nadir 33.3 ms → 4.2 ms | Peak pu | Held? |
|---|---|---|---|
| 150 MW / 20 ms / retain 0 | 59.5671 → 59.5720 | 1.6923 → 1.6923 | **not held** → not held |
| 250 MW / 20 ms / retain 0 | 59.7042 → 59.6487 | 1.0161 → 1.0154 | **held** → held |
| 250 MW / 20 ms / **checkpoint 58.7** | 59.2924 → 59.2869 | 1.0161 → 1.0154 | **fails** → fails |
| 350 MW / 20 ms / **checkpoint 58.7** | 59.4969 → 59.4838 | 0.7274 → 0.7254 | **held** → held |

**Every verdict is unchanged, ripple is unchanged to 0.1 mHz, and C3.0's headline survives** — the 250 MW
former still misses the checkpoint, now by **13 mHz** rather than 8. Nadirs move by **≤ 55 mHz** and peak
outputs by **≤ 1 mpu**. The electromechanical dynamics were adequately resolved at 33 ms; **the voltage
transient never was**, and one duration was overstated 3× (the 150 MW case's time above the current limit,
0.100 → 0.0333 s).

**Cost:** 8× the steps. A 40 s window goes from 905 to 7,205 stored points and runs comfortably. C2.2-a
reported that lowering `tstep` destabilised the solve; that was measured with the controller integrating on
the wrong period, and it does not reproduce now — all five steps above ran clean to completion.

## 6 · The action, and it is Track A's as much as Track C's

1. **Fix `run_tds`.** `ss.TDS.config.h = h` at `andes_v12.py:507` must become `ss.TDS.config.tstep = h`.
   This is a model change behind the 19-check regression gate, so it lands at integration, not before the
   W5 freeze — **but it is a load-bearing one and it should not be quietly folded into another change.**
2. **Add a regression check.** The defect family's signature is a setting that lands where nothing reads it,
   and the guard is always the same shape: assert the *effective* value, not the requested one. Here:
   `ss.TDS.h == requested` after `TDS.init()`. **This one is trivially falsifiable against today's code.**
3. **Track A has to decide whether anything re-runs.** The Track C evidence says frequency results move by
   tens of mHz — and A4-b's own table records margins of **+8 and +21 mHz**, which is the same order.
   This does not mean those results are wrong; it means **nobody has measured whether they move**, and the
   cheapest answer is one S7 case at both steps. **Recorded as a question for Track A, not an assertion
   about it** — six sweeps of results are anchored against WSCC and the SFR models and they pass.
4. **`tstep = 1/240 s` for Track C**, on the convergence study in §2 rather than by habit.

## Files

`c2_3_voltage.py` — per-bus location, shed dependence, the `Qdrp` arms · `c2_3_resolve.py` — trace shape and
step independence · `c2_3_step.py` — the requirement table at both steps · JSON: `c2_3_voltage.json`,
`c2_3_a.json`, `c2_3_resolve.json`, `c2_3_step_a.json`, `c2_3_step_b.json`, `c2_3_converge.json`
