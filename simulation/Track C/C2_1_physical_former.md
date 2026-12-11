# C2.1: Building a Physical Grid-Forming Unit — and Two Requirements That Fall Out of It

**Track C · 2026-09-11 · C2.1 · depends on C2.0 · sets decision C2-a**

C2.0 showed C1's island behaviour came from the model, not the plant. C2.1 rebuilds the former on
defensible parameters, adds the two control functions it was missing, and re-measures. The re-measurement
produces the first number Track C owes anyone:

> **A grid-forming island for this campus needs two things together, and neither works alone: a former
> sized to the instantaneous transfer (≈250 MW, not 150), and a shed that lands in ~20 ms off the reactor
> trip signal rather than on a frequency relay. With both, the BWRX-300 island holds with no UFLS
> operation. With either one alone it does not.**
>
> **And the parameter set is not yet acceptable.** The former leaves a 3.8–7.5 Hz mode with damping
> ratio **0.001–0.007**, against the ≥0.03 normally required. That is the next piece of work, and no
> C2 result should be published before it closes.

---

## 1 · What was changed, and why each change

| # | Change | From | To | Why |
|---|---|---|---|---|
| 1 | Droop base | `wdrp = 0.02` on the **system** base | `wdrp = 0.02 × 500/Sn` | C2.0 §4a. The REPCA1 fleet is scaled to the device base (andes_v12.py:180); the former was not, so "2 %" was 0.6 % |
| 2 | Frequency-deviation limiter | ±75 rad/s = **±11.94 Hz** | **±3 Hz** | Nothing in this design tolerates ±12 Hz. IEEE 1547 Cat III trips outside ~57.0–61.2 Hz; UFLS acts at 59.3. A ±12 Hz limiter hides a limit hit; a ±3 Hz one shows it |
| 3 | Power-limit integrator | winds up and never unwinds | **tracked back** to the droop reference, τ = 2 s, whenever the limiter is inactive | C2.0 §2. A state may persist only while the condition that created it persists |
| 4 | Secondary restoration | none for the former (D1's loop acts on `TGOV1N` and reads `GENROU.omega`, so it is inert in a machine-out island) | slow loop on the **measured** island frequency, ±36 mHz deadband (the fleet's) | An island on droop alone settles off-nominal by construction |
| 5 | Current limit | none anywhere in the REGF family | **verdict criterion at 1.2 pu** | See §2 |

Implementation note, because it constrains the design: REGF1 exposes exactly one external handle. `Paux`
is pinned to zero by its own equation, so both the anti-windup tracking and the restoration loop act
through the power-limit integrator state. They cannot be separated in this model, and they are reported
together. Verified before use: clamping that state externally reproduces the `KIplim = 0` diagnostic to
four decimals (59.9139 Hz).

## 2 · The current limit is a criterion, not a control — and that is a finding

`REGF1`, `REGF2` and `REGF3` share `REGFInnerPIModel`, and **none of them bounds `Id` or `Iq`**. Rather
than invent post-limit behaviour, a case whose former exceeds **1.2 pu** of its rating is reported as
**not held**: a real unit would have hit its current limit and stopped acting as a voltage source.

The physics this exposes matters more than the bookkeeping. A2.10 made the loads constant power, so
**lowering frequency does not shed load.** A current-limited former in a constant-power island has no way
to reduce its own output. Only load shedding can. That is why every result below turns on shed timing.

## 3 · The former alone: better, and still not enough

BWRX-300 S7 scram, 150 MW former, device-base 2 % droop, ±3 Hz limiter, anti-windup and restoration on,
shed at t + 200 ms, BusFreq bus 8, 60 s.

| Retained GPU | Nadir | Settle | Peak output | Time > 1.2 pu | Held? |
|---:|---:|---:|---:|---:|---|
| 0 MW | 57.00 (limiter) | 59.85 | **1.69 pu** | 37 ms | no |
| 100 MW | 57.00 (limiter) | 59.41 | 1.69 pu | 37 ms | no |
| 190 MW | 57.00 (limiter) | 57.00 | 1.69 pu | 508 ms | no |

Restoration works: 58.75 → **59.85 Hz** at zero retained load, with no change to the plant. Raising its
gain from 0.02 to 0.1 overshoots to 60.56 Hz, so the gain is itself a tuning decision, recorded in C2-a
at 0.02 and not yet optimised.

**But the peak is 1.69 pu in every row, including the row with no GPU load retained.** That is the whole
finding: the peak is not set by what the island carries afterwards. It is set by the 200 ms during which
the machine is gone and the shed has not yet landed, when the former is the only voltage source behind
the entire 250 MW campus.

## 4 · The A4.5 retune, applied to the fast layer

Applying A4.5's gains (`Kpg 2.0`, `Kig 5.0`) to the **fast** BESS plant controller, with the former as above:

| Retained | Nadir, as built | Nadir, retuned | Time > 1.2 pu, as built | retuned |
|---:|---:|---:|---:|---:|
| 0 MW | 57.00 | **57.60** | 37 ms | 37 ms |
| 190 MW | 57.00 | 57.00 | 508 ms | **37 ms** |

**The retune cuts the overload duration 13× at high retained load and does not touch the peak** (1.690 →
1.683 pu). This is A4.5's finding in a new place and it sharpens it: the fast layer's controller
bandwidth decides *how long* the former is overloaded, because a slow plant PI leaves the former carrying
the step alone. It cannot help in the first instant, because nothing can — that instant is inertialess.

## 5 · The two requirements, measured

Shed timing and former rating, swept against each other. "Held" = no excursion above 1.2 pu **and** no UFLS
stage-1 pickup.

| Former | Shed lands at | Retained | Nadir | Settle | Peak | Held? |
|---:|---:|---:|---:|---:|---:|---|
| 150 MW | t + 200 ms | 0 MW | 57.00 | 59.85 | 1.69 pu | no — overload |
| 150 MW | **t + 20 ms** | 0 MW | **59.44** | 59.71 | 1.69 pu | no — overload |
| 150 MW | t + 60 ms | 0 MW | 58.86 | 59.71 | 1.68 pu | no — overload |
| **250 MW** | t + 200 ms | 0 MW | 58.75 | 59.93 | **1.02 pu** | no — UFLS |
| **250 MW** | **t + 20 ms** | 0 MW | **59.66** | 59.72 | **1.02 pu** | **YES** |
| 250 MW | t + 20 ms | 100 MW | 59.16 | 59.60 | 1.02 pu | no — UFLS S1 |

Read the two failure modes separately, because they have different fixes:

* **A fast shed fixes the frequency and not the current.** 20 ms takes the nadir from 57.00 to 59.44 Hz,
  and the former still spends 12.5 ms above 1.2 pu. A 150 MW unit cannot carry a 250 MW transfer, and
  no relay is fast enough to change that — the overload happens at the trip instant.
* **A bigger former fixes the current and not the frequency.** At 250 MW the peak is 1.02 pu, comfortably
  inside any inverter's capability, but with the shed still 200 ms away the island still reaches 58.75 Hz
  and trips both UFLS stages.

**Sizing rule that falls out:** the grid-forming fleet must cover the **instantaneous transfer** — here the
whole campus, ~250 MW — within its current limit, not the retained load after shedding. That is a
different sizing basis from anything the project has used, and it is roughly 1.7× the current slow-layer
rating.

**Shedding rule that falls out:** ~20 ms means a **direct transfer trip from the reactor trip signal**, not
a frequency relay. The UFLS scheme picks up in 6 cycles (100 ms) and then has to open a breaker, so it is
structurally too slow for this event. The scram is a *known* event at t = 0 — the island does not have to
wait to measure its consequences. **Whether hall breakers, or rack-level power capping, can act in 20 ms
is the open engineering question, and it belongs to Track A's protection scope as much as to Track C.**

## 6 · Stability: two results, and neither one is a pass

**(a) Eigenvalue analysis cannot see the A4.5 gains.** Six configurations — `Kpg` 0.1 / 2.0 / 5.0,
`Kig` 0.5 / 5.0, deadband on and off — return **bit-identical eigenvalues**: 69 modes, zero unstable,
least-damped oscillatory mode ζ = 0.121 at 0.25 Hz, `max Re = 0.0` in every case. The parameter patch was
verified to survive `setup()` (`Kpg` reads back 2.0 on the patched plant), so this is the tool, not the
edit.

> **This is the project's own defect signature — a number that did not move when it had to — appearing in
> the validation layer.** Whatever ANDES's EIG routine is linearising here, the storage plant controller's
> gains are not in it. **A4.5's retune therefore remains unverified**, and the way to verify it is
> time-domain: ringdown damping, not eigenvalues. Do not let anyone quote "eigenvalue-checked" for it.

**(b) The former's own damping is unacceptable.** Measured by log decrement on the frequency ringdown
after a 25 MW (one hall) step into the machine-out island:

| Former | Droop | Ringing | Decay per cycle | ζ |
|---:|---:|---:|---:|---:|
| 250 MW | 2 % | 3.8 Hz | 4.0 % | **0.0065** |
| 250 MW | 5 % | 3.8 Hz | 0.7 % | **0.0011** |
| 150 MW | 2 % | 5.1 Hz | 3.8 % | **0.0062** |
| 250 MW | 0.5 % | 7.5 Hz | 2.1 % | **0.0034** |

**Essentially undamped**, against the ≥0.03 normally required of an oscillatory mode. ANDES's EIG on the
same configurations reports two *unstable* modes at 8.4 Hz (Re = +18.2), which the time-domain runs do not
exhibit — the former's output is flat to 0.68 MW over the 4.5 s before the event. **The two methods
disagree on sign and agree on location: there is a weakly damped few-Hz mode and the default inner-loop
gains (`KPv`, `KIv`, `KPi`, `KIi`, `xf`) own it.**

And the frequency band is the uncomfortable part. A4.1 established the measured AI-load oscillation band
as **0.2–3 Hz** (Choukse et al., arXiv:2508.14318). The island's weakly damped mode sits at **3.8 Hz with
the 250 MW former and 5.1 Hz with the 150 MW one** — adjacent to the band the load itself excites, and it
moves *towards* it as the former gets larger. **This must be closed before C2.2 sweeps configurations,
because a sweep over an undamped plant measures the damping, not the configuration.**

## 7 · Decision C2-a — grid-forming parameter set, Rev A

| Parameter | Value | Basis |
|---|---|---|
| `wdrp` | `0.02 × 500/Sn` (device-base 2 %) | Matches the REPCA1 fleet it replaces. **Alternative rejected:** leaving the system-base value, which silently made the former 3.3× stiffer |
| `dwmax/dwmin` | ±3 Hz | Contains the IEEE 1547 Cat III envelope and the UFLS scheme. **Alternative rejected:** the ±11.94 Hz default, which let a limiter hit look like a settled island |
| `Pmax/Pmin` | ±1.0 pu device | Rated power, correctly converted |
| current limit | 1.2 pu, enforced as a **verdict** | No REGF model limits current. **Alternative rejected:** inventing post-limit behaviour |
| anti-windup | tracking, τ = 2 s | **Alternative rejected:** `KIplim = 0`, which disables power limiting entirely |
| restoration | Ki 0.02, ±36 mHz deadband, starts t + 1 s | 0.1 overshoots to 60.56 Hz. **Not optimised** |
| `Qdrp`, `xf`, inner-loop gains | ANDES defaults | **Still undefended, and §6b says they are the problem.** This is why C2-a is Rev A |

**Risks:** the damping in §6b; the current limit being a criterion rather than a control; a restoration
loop and an anti-windup tracker sharing one handle; and everything measured on BWRX-300 × S7 only.
**Revisit when:** §6b closes, or a REGF variant with current limiting becomes available.

## 8 · What C2.2 inherits

1. **Close the damping question first.** Inner-loop gains and `xf`, measured by ringdown. C2.2's sweep is
   meaningless until ζ ≥ 0.03.
2. **Re-test C1's configuration result** (slow-only holds, fast-only and both collapse) — it was measured
   at the wrong droop base.
3. **Sweep the two requirements together**, since §5 shows they are not separable: former rating × shed
   latency, with the retained-load boundary as the output.
4. **Take the 20 ms shed to Track A's protection scope.** It is a direct transfer trip, and nothing in the
   current scheme does that.
5. The A4.5 retune still needs a time-domain damping verification (§6a).

## Files

* `c2_1_former.py` — the parameter set, anti-windup, restoration, verdict
* `c2_1_shed.py` — shed-latency × former-rating sweep
* `c2_1_eig.py`, `c2_1_eig2.py` — eigenvalue analysis, including the six bit-identical configurations
* `c2_1_ringdown.py` (+ `c2_1_ringdown_zeta.json`) — log-decrement damping
* `c2_1_a.json`, `c2_1_b.json`, `c2_1_shed.json`, `c2_1_eig.json`, `c2_1_eig2.json`
