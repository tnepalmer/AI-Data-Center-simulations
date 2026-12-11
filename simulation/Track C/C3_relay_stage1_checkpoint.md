# C3-relay: The Stage-1-During-Checkpoint Case, Actually Simulated

**Track C · 2026-09-17 · closes the last untested branch of C3.0-a · a prediction made and falsified**

> **Every MW here is grid-forming INVERTER rating or island load. No reactor rating is involved.**

C2.4 and C3 both reported the 250 MW inverter as failing Track A's 58.7 MW checkpoint, and both carried the
same caveat: **the harness never ran the UFLS relay loop.** A "fails" row meant *the nadir crosses 59.3 Hz and
stage 1 would pick up* — not a simulated shed-and-recover. So C3.0-a option (2), *"accept one UFLS stage during
the checkpoint"*, has rested on an assumption since 12 September. It is also the cheapest branch on the C2.4
ladder, which makes it the one most likely to be chosen.

This runs it.

---

## 1 · What the relay actually requires — and why I expected it not to fire

`_scan_relay_events` does not trip on a nadir. It trips when frequency is **continuously below 59.3 Hz for a
full 0.100 s**:

```python
below = f < pickup
... if t[j] - t[i] >= delay:   t_pick = t[i] + delay
```

The 250 MW checkpoint row has a nadir of **59.2869 Hz — 13.1 mHz below pickup**, on a row whose own ripple is
±25 mHz. So the prediction, written before the run:

> **Predicted: stage 1 does NOT pick up.** The excursion below 59.3 Hz is a transient dip around the nadir
> lasting well under 100 ms, and restoration lifts the island back through 59.3 long before the security delay
> expires. If so, the branch does not exist — there is no stage to accept — and C2.4's "fails" verdict would be
> a property of the *verdict rule* rather than of the protection system.

## 2 · The prediction is wrong, and not marginally

| 250 MW inverter, 58.7 MW retained, 20 ms shed | |
|---|---:|
| Nadir | 59.2869 Hz |
| **Longest continuous dwell below 59.3 Hz** | **225.0 ms** |
| Relay security delay | 100 ms |
| **Margin over the requirement** | **2.25×** |
| Stage 1 picks up | **yes, at t + 0.353 s** |

**It is not a dip. It is a broad sag, and the nadir sits inside it.** Tracing the first 1.6 s:

| Window after the scram | min | max | |
|---|---:|---:|---|
| t+0.0–0.1 s | 59.4274 | 59.9977 | descending |
| t+0.1–0.2 s | 59.3265 | 59.4226 | |
| t+0.2–0.3 s | 59.2897 | 59.3237 | **crosses below at t+0.253 s** |
| **t+0.3–0.4 s** | **59.2869** | 59.2897 | **entirely below 59.3 · nadir at t+0.345 s** |
| t+0.4–0.5 s | 59.2901 | 59.3041 | recovers through at t+0.478 s |
| t+0.9–1.0 s | 59.3867 | 59.4054 | climbing |
| t+1.5–1.6 s | 59.4802 | 59.4916 | restoration working |

**Why I got it wrong, and it is worth naming.** I reasoned by analogy to C2.3's voltage minimum, which was a
damped ring living inside a single 33 ms solver step — so I assumed the frequency nadir was a similarly fast
transient. **It is not. The two axes live on different timescales**: the *current* excursion is a first-instant
phenomenon (which is why shed latency matters in tens of milliseconds), while the *frequency* excursion takes
~350 ms to reach its minimum and lingers there. A 100 ms security delay is comfortably satisfied by the second
and would be meaningless against the first. **Conflating those two timescales is the error, and it is the same
error that would make anyone read "13 mHz below pickup" as "barely fails".** It does not barely fail. It fails
for a fifth of a second.

## 3 · The branch is real — and it survives

| Case | Inverter | Retained | Dwell < 59.3 | Stage 1 | Stage 2 | Final | Result |
|---|---:|---:|---:|---|---|---:|---|
| **A** | 250 MW | 58.70 MW (checkpoint) | **225.0 ms** | **fires t+0.353 s** | never — dwell < 58.5 is **0 ms** | **59.9082 Hz** | recovers |
| **B** | 275 MW | 58.70 MW | **0.0 ms** | no | no | 59.8766 Hz | **never crosses at all** |
| **C** | 250 MW | 74.97 MW (3 halls) | 941.7 ms | fires t+0.212 s | never | 59.8884 Hz | recovers |
| **D** | 250 MW | 49.98 MW (2 halls) | **0.0 ms** | no | no | — | **null test — C2.4 said held** |

**Four things fall out of that table:**

1. **Option (2) works.** One stage, 25 MW, and the island recovers to **59.91 Hz** — *better* than the 275 MW
   case's 59.88 Hz, because the shed removes load the bigger inverter is still carrying. **Stage 2 is never
   approached: dwell below 58.5 Hz is 0 ms in every case.** So the branch C3.0-a proposed and C2.4 could not
   test is a genuine, working option rather than an open risk.
2. **The cost is exactly what C2.4 said.** `UFLS_S1` sheds `0.10 × 249.97 = 25.00 MW` on the **pre-event**
   total, against **58.70 MW** of GPU still writing the checkpoint. That leaves **33.70 MW** —
   **42.6 % of the work in flight is shed.** C2.4's "~43 %, not one hall that was shutting down anyway" is
   confirmed to the decimal, and C3.0's original framing of this option stays withdrawn.
3. **275 MW does not merely clear — it never crosses.** Dwell is **0.0 ms**, not a small positive margin. The
   step from 250 to 275 MW is the difference between *shedding 43 % of the checkpoint* and *the protection
   system never seeing an event at all*.
4. **The harness discriminates.** Case D is the null test: on a row C2.4 called held (+57 mHz), the relay loop
   returns **zero events and zero dwell**. It fires where C2.4 said fail and stays silent where C2.4 said hold,
   so agreement between the two methods is a measurement rather than a coincidence of construction.

**One honest detail.** After the stage-1 shed lands, the frequency still dwells **112.6 ms** below 59.3 Hz —
the shed arrives at t+0.353 s and ends the excursion, but it does not lift the island clear instantly. With
latching stages, as modelled and as built in practice, that cannot re-trip stage 1. It is recorded because a
non-latching or reclosing scheme would behave differently, and because it shows the shed *terminates* the
excursion rather than *preventing* it.

## 4 · What this does to C2.1-a

The ratification choice was 275 MW, 300 MW, or **250 MW plus a deliberately accepted UFLS stage** — and that
third option was the only one resting on an untested assumption. **It no longer is.** All three are now
measured, and the trade is clean:

| Option | What it costs | What it buys |
|---|---|---|
| **250 MW + accepted stage 1** | **42.6 % of the checkpoint work in flight**, shed at t+0.353 s | the smallest inverter; island still recovers to 59.91 Hz |
| **275 MW** | +25 MW of inverter, and ~50 MWh of cells that come with it at 0.5 C | **the protection system never sees an event** |
| **300 MW** | +50 MW of inverter, ~100 MWh of cells | +102 mHz of margin — a margin policy, not a model output |

**The engineering observation, which is not the same as the decision.** Under C-P1 the product is *reach a safe
state*, and the 240 s checkpoint at 58.7 MW is the thing the product exists to deliver. Shedding 42.6 % of it
to save 25 MW of inverter damages the deliverable rather than the margin. That argues for 275 MW. **But the
weighing of a real capital saving against a real loss of checkpoint work is a commercial judgement and it is
Nathan's**, not the model's — and it now rests on measurements on both sides instead of an assumption on one.

## 5 · Assumptions and limits

* BWRX-300 × S7 only; as-built plant gains, not A4.5's retune; C2-a **Rev C** (`rf = 0.06`, ±3 Hz limiter,
  2 % device-base frequency droop, 4.5 % device-base `Qdrp`).
* The 1.2 pu current limit is still enforced as a **verdict**, because no ANDES REGF model bounds Id/Iq. Peak
  output is 1.0153 pu in every 250 MW case here, so that verdict is not active and does not colour these
  results.
* **The fixed-point loop admits one event per iteration, earliest first**, exactly as `run_with_relays` does,
  so a stage-1 shed can prevent a stage 2 that would otherwise have been detected. Both 250 MW cases converged
  in two iterations with one event.
* This is `tf = 40 s`. The final frequencies are on the restoration ramp, not settled values.
* The UV element never participates: V min is 0.7318–0.7338 pu throughout, above the 0.70 pu pickup.

**Portfolio note.** The value of this one is the shape of it: a prediction written down, a mechanism proposed
for why it should hold, a run that falsified it, and a diagnosis of *why the reasoning failed* — two axes on
different timescales — that is more useful than the original prediction would have been if it had been right.
The null test in case D is what makes the whole harness quotable.

## 6 · What is left in Track C

* **C4** — the regression null test, which travels with integration.
* **C2-int** — integration into `andes_v12.py`, where the `config.h` → `config.tstep` fix also lands, after the
  W5 load-input freeze.
* **Two decisions for Nathan** — C2.1-a (275 / 300 / 250 + accepted stage) and C2.1-b (the 20 ms direct
  transfer trip, priced at ~140 MW of inverter).
* Open questions Q9 and Q13, both in Track A's scope.

## Files

`c3_relay.py` · `c3_relay.json`
