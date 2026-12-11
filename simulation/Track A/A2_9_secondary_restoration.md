# A2.9 — Secondary Frequency Restoration

**Track A · 2026-09-10 · closes inherited REQ 1, open since A4.0c**

---

## The problem, re-measured after A4.7 — and it changed shape

A4.0c's original statement was "the SMR trips at t ≈ 192 s after an ordinary
workload transition." Re-measured on S6 × BWRX-300 over a **300-second** horizon
with the A4.7 charging fix in place:

| | |
|---|---|
| Settled frequency | **60.5957 Hz**, dead flat — spread **0.00000 Hz** from t = 30 s to 300 s |
| Offset from nominal | **+595.7 mHz** |
| Storage output, sustained | **−80.31 MW** for the entire 300 s |
| PRC-024 60.6 Hz / 180 s | **no trip — by 4.3 mHz** |

**It no longer trips. That is worse than it sounds, for two reasons.**

**1 · 4.3 mHz is not a margin.** It is inside the noise of every assumption
feeding the model — droop setting, inertia, load composition, the deadband.

**2 · The restoration is being done by the battery, and the battery cannot hold
it.** REPCA1's frequency path is a PI controller (`Kpg`, `Kig` into a
`PITrackAW`), so in steady state it drives its own frequency error inside the
±0.036 Hz deadband — by parking real power on an **energy-limited** asset. At
80.31 MW into a 150 MWh fleet starting at 60 % SOC, the headroom is 60 MWh:
**about 45 minutes.** Then the BESS saturates and frequency walks back up.

> **"No trip" was temporary, and the thing making it true was a battery slowly
> filling up.** The turbine never picks the load up, because droop has no
> mechanism to.

---

## The fix

A slow integral loop on the **turbine** that drives frequency to nominal. As it
does, REPCA1's own frequency error goes to zero and the BESS unloads itself —
**one loop fixes both failure modes.**

This is the standard islanded-microgrid arrangement. SEL, *Isochronous Load
Sharing Principles for an Islanded System With Steam*: *"In islanded power
systems, droop-only control (without isochronous operation) is not recommended
because of its inability to actively maintain the system frequency during system
events,"* and *"the regulation at each unit is performed by biasing the speed
governor using a control signal (typically an analog bias)."*

### Result

| | Before D1 | **After D1** |
|---|---|---|
| Settled frequency | 60.5957 Hz | **60.0074 Hz** |
| Offset from nominal | +595.7 mHz | **+7.4 mHz** |
| Margin to PRC-024 60.6 Hz | **4.3 mHz** | **593 mHz** |
| Storage held indefinitely | **−80.31 MW** | **−0.00 MW** |
| S6 peak frequency | 61.2586 Hz | **60.9891 Hz** |
| Settling time | never | **~45 s** |

The residual +7.4 mHz is inside the loop's own 10 mHz deadband, by design.
**The battery unloads completely.**

---

## Three implementation findings worth keeping

**1 · `TGOV1` → `TGOV1N`, and the reason is a factor of twenty.** In plain
TGOV1 the `paux` signal is summed *before* the droop and multiplied by
`gain = ue/R` — 20× at R = 0.05. ANDES's own TGOV1N docstring says the model
exists for exactly this: *"useful for incorporating AGC and scheduling signals,
which will not be multiplied by 1/R like in the original TGOV1 model."*

**2 · `paux0` is the documented hook and it does not work.** `tgbase.py` says
*"changing paux0 is allowed … a way how one can input from external programs
such as reinforcement learning."* But `paux0` is a **`ConstService`**, and ANDES
recomputes ConstServices during the step, so the write is reverted before it
reaches an equation. Verified: the callback fired 3600+ times with omega at
1.00993 and `paux0` read back **0.00000** every time.

> **This is the same trap as A4.7's `Ipmin` — hit twice in one session.** Both
> times the symptom was identical: a fix that looks applied and does nothing.

The handle used instead is **`wref0`**, a `NumParam`, which is not recomputed —
and biasing the speed reference is the physically standard implementation
anyway. Authority verified independently: forcing `wref0 = 0.90` drives omega
1.0383 → 0.9906.

**3 · The callback's `dt` is unusable.** The first working version computed
`dt = t - t_prev` from successive callback times and **never accumulated** —
successive calls do not present a usable time delta. TDS runs with `fixt=True`
at `h = ANDES_DT`, and `callpert` fires once per fixed step, so **a per-call
increment already *is* a fixed-dt integration.** `SEC_KI_STEP = 0.005` per step
at h = 1/30 s is Ki ≈ 0.15 /s.

Closure check: the integrator settles at **−0.02286 pu** of speed reference
against **−0.0231 pu** predicted from droop arithmetic (154 MW / 333 MVA / 20) —
**1 % agreement**, which is the check that says the loop is doing the physics
rather than curve-fitting.

### Design details

- **Deadband 10 mHz**, deliberately *tighter* than REPCA1's ±36 mHz. The turbine
  must pull frequency **inside** the BESS deadband or the BESS never unloads.
  That inequality is the whole mechanism.
- **Integrator frozen post-SCRAM.** Secondary control chasing frequency through
  a reactor trip is not what a real plant does, and it would fight FIX 1
  directly.
- **Re-bases on external writes**, so FIX 1's SCRAM `Alter` on the same handle
  is adopted rather than fought.
- **Authority ±0.05 pu** of speed reference (±3 Hz).

---

## The anchor caught it immediately, which is the point of anchors

`sfr_anchor` failed on the first run after D1 landed: **settle −0.019 Hz against
−0.158 predicted.** That is not a regression — it is the controller working. The
anchor validates **primary (droop) response** against a droop-only closed form,
and with secondary restoration active the island returns to nominal.

Fixed by disabling the secondary loop for that check's duration, so it keeps
testing what it was written to test. It now reads **−0.157 vs −0.158 (0.2 %)** —
*better* than before D1, because TGOV1N's cleaner `paux` path removed a small
error the 1/R multiplication was introducing.

Suite: **13/13.**

---

## Decision A2.9-a

| | |
|---|---|
| **Decision** | **Secondary frequency restoration by integral bias on the SMR speed reference**, deadband 10 mHz, gain Ki ≈ 0.15 /s, authority ±0.05 pu, frozen post-SCRAM. Governor moves `TGOV1` → **`TGOV1N`**. Droop is retained for grid-parallel operation and for sharing during the transient. |
| **Alternatives** | **Isochronous** on the SMR (rejected for now — equivalent in a single-machine island, but droop-plus-reset keeps the grid-parallel case unchanged and degrades gracefully if the loop is lost). **Centralised microgrid controller** per IEEE 2030.7 (rejected on timescale — 2030.7 puts dispatch "in the range of minutes"; PRC-024 gives 180 s). **Leave the BESS to do it** (rejected — that is the current behaviour, and it parks 80 MW on an energy-limited asset for 45 minutes). |
| **Key assumptions** | `callpert` fires once per fixed step; GENROU omega is a valid island frequency proxy; the BESS deadband stays at ±36 mHz. |
| **Reason selected** | It removes the offset *and* unloads the battery with one loop, uses a handle that provably works, and settles in ~45 s against a 180 s obligation. |
| **Risks** | (1) Implemented as a TDS **callback**, not a DAE model — it is outside the implicit solve, so very high gains could interact badly with the integration step. Ki ≈ 0.15 /s is well below that. (2) Two integral loops (REPCA1's PI and this one) now act on the same frequency error; separated by the deadband inequality, but worth a stability check. (3) Settling ~45 s is inside PRC-024 but slower than the ~10 s ERIGrid measured for secondary control. |
| **Revisit if** | The loop is re-implemented as a proper ANDES model; the BESS deadband changes; or a stability study finds interaction with REPCA1's PI. |

---

## Consequence: the sweep is stale again

D1 changes island frequency behaviour materially — S6's peak alone moves
61.2586 → **60.9891 Hz**, and every scenario's settling behaviour changes.
**A4.9's 567 runs no longer describe this model.**

That is the correct order of operations, not a mistake: D1 was a known open
defect, and sweeping before fixing it would have produced another set of numbers
built on a plant that cannot hold its own frequency. But it must be re-run
before the freeze package quotes anything.

**Do not start it until A2.6-c (the device-49 thermal characteristic) also lands** —
that is the last known change to the physics, and it clears the 18 S6 failures.
Two fixes, one sweep.
