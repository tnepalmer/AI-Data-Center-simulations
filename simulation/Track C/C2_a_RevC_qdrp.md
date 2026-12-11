# C2-a Rev C: `Qdrp` on the Correct Per-Unit Base

**Track C · 2026-09-14 · closes the last open parameter in the former · no published number moves**

> **Every MW here is grid-forming INVERTER rating. No reactor rating is involved.**

`Qdrp` was the last parameter in the grid-forming former still sitting on an ANDES default **and** on the
wrong per-unit base. It has been flagged since C2.3 and carried as a stated caveat on every Track C result.
This closes it.

---

## 1 · The defect, stated precisely

ANDES REGF1 forms its voltage reference as

```
vref2 = (PIqlim_y − Qsen_y) · Qdrp + vref              (regf1.py)
```

`Qsen_y` is a filtered `Qe`, which is in **system-base pu** (500 MVA), and `Qdrp` carries no base flag, so it
is never converted device → system at `setup()`. The **effective device-base voltage droop** is therefore

```
droop_dev = Qdrp · Sn / BASE
```

At the ANDES default of 0.045 that is **1.35 % on a 150 MW unit, 2.25 % at 250, 2.70 % at 300, 3.15 % at 350.**

> **The former's reactive droop changes every time its rating changes.** That is the same defect C2.0 found in
> `wdrp`, in the other half of the same model — and `Qdrp` was the last parameter still carrying it.

## 2 · What the correct value is — and it is *not* the same question `wdrp` posed

`wdrp` had a like-for-like target: the REPCA1 fleet runs 2 % droop on its own device base, so C2.1 matched it.
**`Qdrp` has no counterpart to match.** The fleet's plant controller is configured `VCFlag=0, RefFlag=0,
Fflag=1, PLflag=1` (`andes_v12.py:182`) — frequency and power control only, with **no plant-level reactive
droop**. The fleet's reactive behaviour is REECA1's local voltage control, which is not a droop.

So the device-base value has to be **chosen with a basis rather than matched**, and that is worth saying out
loud rather than presenting a number as if it were inherited.

**Decision: keep the number, fix the base.** 0.045 read as a *device-base* value is **4.5 % voltage droop
referred to the unit's own reactive rating**, which sits inside the conventional **3–5 %** band for
synchronous-machine AVR reactive droop and for droop-controlled inverters.

```
Qdrp_sys = 0.045 · BASE / Sn          (the same transform as wdrp_sys)
```

> **ANDES's default is a perfectly ordinary device-base value. Only the base was wrong.** That framing is the
> point: this is a **units correction, not a retuning** — nothing about the intended design behaviour changes,
> which is why it can land without reopening anything.

*Alternatives considered.* (a) Leave it — rejected: the effective droop would keep moving with rating, and
every comparison across the ladder would silently vary a second parameter. (b) Pick a different device value
such as 2 % to echo the frequency droop — rejected: frequency and reactive droop are not the same quantity
and there is no reason they should share a number; 4.5 % is already inside the conventional band. (c) Model
the fleet's reactive behaviour and match it — rejected as out of proportion: REECA1's local voltage control
is not a droop, so there is nothing to match, and inventing one would be a bigger change than the defect.

## 3 · The prediction, made before the runs

Correcting the base roughly **doubles** the effective reactive droop at 250 MW (0.045 → 0.090 system-base), so
the former becomes a softer voltage source. But C2.3 measured the former's reactive output at only 0.09–0.18 pu
of rating, so the error the droop acts on is small:

```
at 250 MW:  Q ≈ 0.15 pu dev = 37.5 MVAr = 0.075 system pu
voltage-reference shift = Qdrp · Q  →  0.0034 pu default, 0.0068 pu corrected
```

> **Predicted: bus voltages move by single-digit milli-pu, frequency moves by less than each row's own ripple,
> no verdict changes, and V min stays far above the 0.70 pu undervoltage element.**
>
> **Falsifiable:** if the nadir moved by more than its ripple, P and Q would be coupled strongly enough in this
> island to matter, and C2-a would reopen on more than the base — every Track C frequency result would then
> carry a reactive tuning dependency nobody has swept.

## 4 · Result — the prediction holds, and precisely

Product operating point: 58.7 MW of GPU retained, 20 ms shed, `tstep = 1/240 s`, effective step asserted.

| Inverter | `Qdrp` | Effective device droop | Nadir | Own ripple | Peak | V min | V max | Q max |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 250 MW | 0.0450 | 2.25 % | 59.2869 | ±0.0136 | 1.0154 pu | 0.7321 | 1.0128 | 31.9 MVAr (0.127 pu) |
| **250 MW** | **0.0900** | **4.50 %** | **59.2869** | ±0.0136 | 1.0153 pu | **0.7338** | 1.0161 | 31.0 MVAr (0.124 pu) |
| 300 MW | 0.0450 | 2.70 % | 59.4023 | ±0.0116 | 0.8463 pu | 0.7292 | 1.0124 | 30.3 MVAr (0.101 pu) |
| **300 MW** | **0.0750** | **4.50 %** | **59.4023** | ±0.0116 | 0.8462 pu | **0.7302** | 1.0146 | 30.3 MVAr (0.101 pu) |
| 350 MW | 0.0450 | 3.15 % | 59.4838 | ±0.0100 | 0.7254 pu | 0.7272 | 1.0121 | 30.1 MVAr (0.086 pu) |
| **350 MW** | **0.0643** | **4.50 %** | **59.4837** | ±0.0100 | 0.7254 pu | **0.7278** | 1.0135 | 30.2 MVAr (0.086 pu) |

**Deltas, each quoted against its own ripple:**

| Inverter | Δ nadir | vs ripple | Δ V min | Δ V max | Δ peak |
|---:|---:|---|---:|---:|---:|
| 250 MW | **+0.00 mHz** | inside ±13.6 | +1.70 mpu | +3.30 mpu | −0.10 mpu |
| 300 MW | **+0.00 mHz** | inside ±11.6 | +1.00 mpu | +2.20 mpu | −0.10 mpu |
| 350 MW | **−0.10 mHz** | inside ±10.0 | +0.60 mpu | +1.40 mpu | +0.00 mpu |

**Frequency does not move at all.** Not "moves less than the ripple" — the nadir is *identical to four decimals*
at 250 and 300 MW and moves 0.1 mHz at 350. P and Q are effectively decoupled in this island, which is what the
falsification test was built to detect and did not find.

**Three checks that the small effect is real rather than numerical noise:**

1. **It scales with the correction factor, monotonically.** The correction multiplies `Qdrp` by ×2.00 / ×1.67 /
   ×1.43 at 250 / 300 / 350 MW, and Δ V min follows at **+1.70 / +1.00 / +0.60 mpu**. A numerical artefact would
   not order itself by the size of the change.
2. **The direction is physical.** During the transient `(PIqlim_y − Qsen_y)` is positive — the limiter commands
   more reactive output than the filtered measurement shows — so a larger `Qdrp` raises `vref2`. **Both V min and
   V max go up**, which is what that sign predicts, and V min moving *up* means the correction slightly improves
   the margin to the 0.70 pu undervoltage element rather than eroding it.
3. **`Qdrp` is confirmed unconverted.** The script asserts the value read back after `setup()` equals the value
   written, so the "no base flag" claim is verified in this build rather than inherited from C2.3.

**And the reactive output confirms why the effect is small:** 30–32 MVAr throughout, **0.086–0.127 pu of
rating**, inside C2.3's 0.09–0.18 pu band. The former is nowhere near Q-limited, so the droop has very little
error to act on.

## 5 · Nothing published moves — and a third independent reproduction

The default rows reproduce C2.4's checkpoint nadirs **exactly**: 59.2869 / 59.4023 / 59.4838, now at
`tf = 40 s` against C2.4's 25 s and C3's 60 s. **That is the third independent reproduction of the C2.4 ladder
at a third simulated horizon.**

The corrected rows read 59.2869 / 59.4023 / 59.4837. **No verdict, no boundary row, no ladder figure and no
margin in any Track C document changes.** V min anywhere here is 0.7272 pu against C2.4's sweep-wide worst of
0.7257 — consistent, and never near 0.70.

## 6 · Decision C2-a Rev C

> **Adopt `Qdrp_sys = 0.045 × 500 / Sn` — 4.5 % voltage droop on the device's own reactive rating.**
>
> *Basis:* conventional 3–5 % reactive/AVR droop band; no fleet counterpart exists to match.
> *Reason selected:* the effective droop must not vary with the unit's rating, which it did.
> *Result attached:* **none** — this is a units correction, and the measurement above is the evidence that it
> carries no result with it.
> *Risk:* the chosen 4.5 % is a convention, not a derivation. It is bounded rather than exact, and the
> measurement shows the answer is insensitive to it across a 2× range of effective droop.
> *Revisit if:* the former ever runs near its reactive limit — at 0.086–0.127 pu of rating it is not close —
> or if a reactive-power requirement (grid code, POI power factor) is imposed that this droop has to meet.
> *Lands at:* integration into `andes_v12.py`, with `wdrp` and the `config.h` → `config.tstep` fix.

**What this closes.** The former's parameter set now has **no parameter left on an ANDES default that also sits
on the wrong base.** Every Track C result can drop the `Qdrp` caveat. What remains genuinely open in C2 is the
current limit as a *control* rather than a verdict, which needs a model ANDES does not ship.

**Portfolio note.** This is the smallest kind of result worth writing down: a falsification test that found
nothing. The value is that the caveat is retired *by measurement* rather than by assertion, and that the
prediction and its falsification condition were both written before the runs.

## Files

`c2_a_revc.py` · `c2_a_revc.json`
