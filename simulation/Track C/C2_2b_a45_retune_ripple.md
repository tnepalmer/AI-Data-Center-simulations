# C2.2-b: The Ripple Is A4.5's Retune — and This Is the First Hard Evidence on Its Stability

**Track C · 2026-09-11 · C2.2 step 2 · closes C2.2-a's open question · answers Q6**

C2.2-a characterised a ~4.5 Hz post-step ripple, ruled it out against the integrator, both callbacks, the
deadband and every limiter, and left one question: what sustains it? The answer was an uncontrolled
variable between two of my own scripts.

> **`Kpg = 2.0` — A4.5's plant-controller retune, applied to the fast BESS — sustains a ~4.5 Hz
> oscillation in a grid-formed island. The as-built gains do not. The integral half of the retune is
> innocent. A4.5 said "DO NOT change the gains yet, stability NOT verified"; this is the first measurement
> that says why it was right to say so.**

---

## 1 · The controlled comparison

Identical island: BWRX-300 S7 scram, machine out, 250 MW grid-forming former at device-base 2 % droop,
shed at t + 20 ms, 25 MW step at t = 20 s. **The fast BESS plant controller's gains are the only variable.**
Ripple is peak-to-peak island frequency over t = 25–29.5 s, five seconds *after* the step.

| Fast plant controller | Ripple p-p | Nadir | Settle |
|---|---:|---:|---:|
| **As built** — `Kpg 0.1` / `Kig 0.5` | **0.019 Hz** | 59.610 | 59.715 |
| **A4.5 retune** — `Kpg 2.0` / `Kig 5.0` | **0.280 Hz** | 59.523 | 59.616 |
| `Kpg 2.0` / `Kig 0.5` | 0.256 Hz | 59.570 | 59.592 |
| `Kpg 0.1` / `Kig 5.0` | **0.018 Hz** | 59.615 | 59.711 |
| A4.5 retune **+ former `Tr = 0.05`** | **0.018 Hz** | 59.551 | 59.711 |

**`Kpg` owns it.** Raising the proportional gain alone reproduces the ripple (0.256); raising the integral
gain alone does not (0.018). That is the expected signature — a high proportional gain on a plant loop
closing around a measurement delay is how a loop is pushed to its phase margin, and the integral term acts
too slowly to matter at 4.5 Hz.

**And there is a mitigation that keeps the retune.** The former's own power transducer filter,
`Tr = 0.005 → 0.05 s`, removes the ripple entirely while `Kpg` stays at 2.0. The retune and the filter are
not alternatives; the filter is what makes the retune survivable here.

## 2 · How this was found, which is the part worth keeping

The ripple appeared in one script and not another, both of which I had described as "the same island".
They were not. `c2_1_shed.build` carries **`fast_retune=(2.0, 5.0)` as a default argument** — A4.5's gains,
applied silently to every case built through it. The comparison script built its own system and got the
ANDES defaults.

So C2.2-a's statement "the island is quiet without a step (0.011 Hz)" was **true but for the wrong reason**:
that case was quiet because it was not retuned, not because it was not stepped. Re-measured with the gains
controlled, the un-retuned island is quiet **with** a step too (0.019 Hz).

**A default argument that silently changes the physics is the same defect family this project keeps
finding** — a decision living in a place nobody looks. It is the seventh instance, and the first one I
introduced myself. `c2_1_shed.build` should take the gains explicitly, with no default.

## 3 · What this does to A4.5

A4.5 measured the retune on the **grid-following** fleet against S7 and found it worth 171.7 mHz of nadir —
13× more than a bigger battery — and then correctly refused to recommend it: *"Stability NOT verified.
Kpg 2.0 with doubled droop is exactly the change that yields a marginally stable controller which converges
in one sim and oscillates in another."* That is precisely what happened, in a different configuration.

Three qualifications, because the two studies are not measuring the same system:

* **Configuration.** A4.5 retuned `REPC_BESS_S` with a grid-following slow BESS. Here the slow layer *is*
  the grid-forming former and the retune is applied to the fast plant. The finding is that `Kpg = 2.0` is
  fragile, not that A4.5's specific S7 result is void.
* **Direction.** In this islanded grid-forming case the retune does not even buy nadir — 59.523 against
  59.610 as built, i.e. **86 mHz worse**. A4.5's benefit was measured where the storage fleet is the only
  fast actor; with a former holding the island, the former is already doing that job.
* **Eigenvalues still cannot see any of this.** C2.1 found six gain sets returning bit-identical
  eigenvalues, and C2.2-a found the island's linearisation holds no mode that could sustain the ripple
  (least damped ζ = 0.257 at 3.51 Hz, unchanged pre- and post-step to three decimals). **The ripple is
  invisible to the linear tool and plain in the time domain**, which is the answer to Q6: A4.5's retune can
  only ever be verified by ringdown.

## 4 · Status of the C2.2-a blocker

**Downgraded, not closed.** The measurement worry stands but it is now conditional and steerable:

| | Ripple | Margin resolution |
|---|---:|---|
| As built, or `Kpg 0.1` | 0.019 Hz | **±10 mHz — good enough for a boundary curve** |
| A4.5 retune as-is | 0.280 Hz | ±140 mHz — a retained-load boundary would resolve to ±1 hall |
| A4.5 retune + `Tr = 0.05` | 0.018 Hz | **±10 mHz** |

So C2.2 is unblocked **provided the configuration is one of the quiet rows**, and the choice between them
is now an engineering decision rather than an unknown. The 100 MW retained case that C2.2-a could not call
either way should be re-run on a quiet configuration before anyone reads it.

## 5 · What C2.2 does next

1. **Re-measure the requirement table** (C2.1 §5) on a quiet configuration, since every row in it was run
   through `c2_1_shed.build` and therefore carries `Kpg = 2.0` and the ripple. **The held/not-held verdicts
   are unlikely to move — the ripple is 0.28 Hz against margins of 0.36 Hz — but they are not yet clean.**
2. **Remove the default argument** from `c2_1_shed.build`.
3. Decide C2-a Rev B: former `Tr = 0.05` (it suppresses the ripple *and* halves the post-step dip), plus
   `rf` as a virtual-resistance term, plus the corrected callback period from C2.2-a §6.
4. Then the configuration sweep and the retained-load boundary.

## 6 · One line for Track A

A4.5's retune is the headline that *"a correctly tuned plant controller removes the need for load shedding
on a partial scram."* It is still a candidate, and it is still unrecommended. **What it now has is a named
failure mode and a named mitigation**, which is more than it had this morning.

## Files

* `c2_2b_poststep_eig.py` — the post-step linearisation (and the run that exposed the discrepancy)
* `c2_2b_gain_cause.json` — the five-row controlled comparison above
* `C2_2a_ripple_and_sampling.md` — the 30 Hz sampling finding this rests on
