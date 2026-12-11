# C2.2-a: The Damping Blocker Was Mis-Measured — What Is Actually Wrong Is Worse

**Track C · 2026-09-11 · C2.2 step 1 · amends C2.1 §6b**

C2.1 said the island rings at 3.8 Hz with ζ = 0.006 and that this blocks C2.2. The blocking conclusion
survives. **Every number in it was wrong, and the reason is that both of the model's observers sample at
30 Hz.** What replaces it is a sharper and more expensive problem.

> **A 25 MW load step into the grid-formed island excites a ~4.5 Hz oscillation that does not decay: it is
> still 0.29 Hz peak-to-peak nine seconds later. It is not the integrator, not the controllers, and not the
> deadband. The island's eigenvalues at the pre-step operating point contain no such mode. So it is a limit
> cycle belonging to the post-step state, and until it is understood, no frequency margin measured in this
> model means anything to better than ±0.15 Hz — while the UFLS margins Track C exists to quote are
> 10 mHz numbers.**

---

## 1 · Both observers sample at 30 Hz, and neither is the solver step

`andes_v12.run_tds` sets `TDS.config.h = 1/240` (4.17 ms). That is the **solver** step. The **stored trace**
is governed by `TDS.config.tstep`, which defaults to **33.3 ms — 30 Hz**. Nyquist is therefore 15 Hz on
every trace this project has ever plotted or measured.

The `TDS.callpert` hook is no better: it fired **920 times in a 30 s run**, i.e. at the same 30 Hz cadence,
not once per solver step.

Two consequences, one for this track and one for the project:

* **C2.1's "3.8 Hz" is a peak-picking artefact** on a 30 Hz trace. Measured properly by FFT, the component
  is at **4.3–4.7 Hz** (below Nyquist, so it is real rather than aliased — see §2), and the ζ computed from
  two picked peaks on that trace is not a damping ratio of anything.
* **Anything the project has concluded about oscillation from a stored trace inherits this limit.** The
  persisted sub-second traces are decimated further still — 300 points over 70 s, ~4.3 Hz — which is
  correct for the depth claims made from them (peak-preserving) and **invalid for any frequency claim.**

## 2 · It is not aliased — the two-rate test

If a sustained component were folded down from above Nyquist, its apparent frequency would move when the
sampling rate moved. Requested 30 / 20 / 15 Hz output (ANDES delivered 30.0 / 23.7 / 23.6):

| Sampling | Apparent frequency | Ripple, peak-to-peak |
|---:|---:|---:|
| 30.0 Hz | 4.65 Hz | 0.289 Hz |
| 23.7 Hz | 4.44 Hz | 0.285 Hz |
| 23.6 Hz | 4.29 Hz | 0.282 Hz |

**The apparent frequency barely moves, so the component is genuinely near 4.5 Hz.** (A 25.4 Hz alias, for
instance, would have appeared at 1.7 Hz in the second row.)

## 3 · What it is not

| Suspect | Test | Result |
|---|---|---|
| Fixed-step integration artefact | h = 4.17 / 2.08 / 1.04 ms | ripple 0.284 → 0.277 → 0.271 Hz. **Step-independent — not numerical** |
| My anti-windup / restoration callback | run without it | 0.263 Hz. **Still there** |
| v12's D1 secondary control | run without it | **bit-identical** — which independently confirms C2.1's claim that D1 is inert in a machine-out island |
| The fleet's ±36 mHz frequency deadband | `fdbd1 = fdbd2 = 0` | 0.284 Hz. **Not the deadband** |
| The fast BESS current limit | `Imax` 1.5 → 3.0 | identical to four decimals |
| The former's power limiter | `Pmax` 1.0 → 2.0 pu | identical to three decimals |
| **A load step** | same island, **no step** | **0.011 Hz — 26× smaller.** The island is quiet until something steps it |

## 4 · And the linearised island says it should not exist

Eigenvalues of the **post-scram island** — the operating point C2.1 never linearised, since its EIG run was
taken grid-connected with the machine in service:

| Configuration | Oscillatory modes | Least damped | Unstable |
|---|---:|---|---:|
| C2.1 former, as built | 4 of 48 | **ζ = 0.257 at 3.51 Hz** | 0 |
| + `rf = 0.06` (virtual resistance) | 4 | ζ = 0.282 at 2.58 Hz | 0 |
| + `Tr = 0.05` (power filter) | 4 | ζ = 0.280 at 2.58 Hz | 0 |
| Nothing above 7.72 Hz in any case | | | |

**Every mode is well damped, and a ζ = 0.26 mode decays to nothing in about two seconds.** The observed
ripple does not decay in nine. A linear system cannot do both.

> **So the oscillation is a limit cycle of the post-step state, not a mode of the pre-step one.** That is
> consistent with every negative result in §3: switching off any one nonlinearity leaves it, because the
> linearisation is being taken somewhere the oscillation does not live. **The next measurement is the
> obvious one — linearise *after* the step, not before.**

## 5 · Why this is worse than "the former is undamped"

The C2.1 framing had a comfortable fix: tune the inner loops. Two of the physically correct damping terms
were swept and they do move the pre-step modes — virtual resistance `rf` 0 → 0.06 and power filter
`Tr` 0.005 → 0.05 both raise pre-step damping, and `Tr = 0.05` also **halves the post-step dip**
(0.272 → 0.155 Hz). Neither stops the ripple.

**The real consequence is measurement, not stability.** A sustained ±0.145 Hz ripple sits on top of every
frequency reading after every load step in this model. Track C's deliverables are margin numbers:

* UFLS stage 1 pickup margin — C2.1 called a case "held" at a 59.66 Hz nadir, **0.36 Hz clear of 59.3**.
  That survives a ±0.145 Hz ripple, but not comfortably.
* The 100 MW retained case sat at **59.16 Hz — 0.14 Hz below pickup, which is inside the ripple.** That
  row cannot be called either way until this closes.
* Anything C2.2 would publish as a retained-load *boundary* is exactly a margin-to-pickup number, so the
  boundary's resolution is currently ±1 hall at best.

## 6 · A defect in C2.1's own controller, found on the way

`install_former_controls` advances its anti-windup tracking by `h / T_TRACK_S` and its restoration integral
by `SEC_KI · err · h` **per callback**, with `h = 1/240`. The callback fires at 30 Hz. **Both time constants
are therefore 8× slower than stated**: the tracking runs at τ ≈ 16 s rather than 2 s, and the restoration
gain is effectively 0.0025 rather than 0.02.

C2.1's qualitative results stand — anti-windup removed the windup, restoration took the settle from 58.75
to 59.85 Hz — but **C2-a's time constants are wrong as written**, and the restoration reaching only 59.85 Hz
in 50 s is explained by this rather than by the gain being conservative. Fix: divide by the actual callback
period, measured at run time, not by `h`.

## 7 · What C2.2 does next

1. **Linearise after the step.** Run the island, apply the 25 MW step, settle, then take eigenvalues at
   *that* point. If a lightly damped 4.5 Hz mode appears there, the problem is a normal tuning problem
   again and §5's measurement worry goes away with it.
2. **If it does not appear**, the ripple is a genuine limit cycle and the next suspects are the algebraic
   interfaces rather than the controls: the shed shunt `Sh_GPU` and the constant-power PQ model at
   depressed voltage (A2.10), which is a nonlinearity that only engages after a load change.
3. **Fix the callback period** (§6) and restate C2-a's time constants.
4. **Only then** the configuration sweep and the retained-load boundary. A boundary curve whose resolution
   is ±1 hall is not the deliverable Track D needs.

**Do not quote a Track C frequency margin tighter than ±0.15 Hz until item 1 or 2 closes.**

## Files

* `c2_2_damping.py` — the `rf` / `Tr` / `xf` ringdown sweeps
* `c2_2_probe.py` — FFT + least-squares envelope, and the 30 Hz discovery
* `c2_2_stepsize.py` — the h = 4.17 / 2.08 / 1.04 ms comparison
* `c2_2_ringsource.py` — controllers off one at a time
* `c2_2_island_eig.py` — eigenvalues of the post-scram island
* `c2_2_fullrate.py` — the callback-rate measurement (920 calls in 30 s)
* JSON: `c2_2_rf.json`, `c2_2_Tr.json`, `c2_2_combo.json`, `c2_2_probe.json`, `c2_2_stepsize.json`,
  `c2_2_ringsource.json`, `c2_2_island_eig.json`, `c2_2_limitcycle.json`
