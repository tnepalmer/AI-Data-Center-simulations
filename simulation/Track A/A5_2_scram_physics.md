# A5.2 — What a SCRAM Actually Does

**Track A · 2026-09-10 · physics correction · 18/18 regression, zero state leaks**

Prompted by one question: *after a scram, do plants use the remaining thermal
energy, or do they shut down and find out why?* The answer is the second, and
the model was assuming the first.

**Consequence: five defects, four of them favouring the reactor being judged.**

---

## 1 · What actually happens

**The turbine trips with the reactor.** Reactor trip and turbine trip are
interlocked in essentially every commercial plant; the generator breaker opens
within seconds.

**Decay heat goes to a heat sink, not through the machine.** For BWRX-300 the
design path is the **Isolation Condenser System — ~33 MW per IC**, passive,
gravity-driven natural circulation, *"decay heat removal sustained for seven
days without operator action."* Heat goes to a pool and boils off. There is no
electrical path from it, by design. A PWR does the equivalent through steam
dump to the condenser and then RHR.

**The plant becomes a net consumer.** Feedwater, condensate, service water,
instrument air, I&C, HVAC — picked up from the island through the GSU.

**And the unit stays down.** Post-trip review, cause determination,
authorisation before restart — and the physics enforces it regardless: Xe-135
peaks 9–11 hours after a trip, so the restart window is tens of minutes and
missing it means waiting a day or two.

## 2 · Defect 1 — BWRX-300 was credited 21 MW it cannot produce

```python
scram_floor_mw = 300.0 * 0.07   # ≈ 21 MW — "ANS-5.1 decay heat"
```

The decay heat is real. Crediting it as **electrical output** is not — it
conflates reactor thermal power with generator terminal power, and it assumes a
turbine that has already tripped.

**Corrected to 0 MWe, plus house load.** BWRX-300 now returns **−7.0 MW** after
a scram.

House load is **7 MWe, band 5–10**. Sourcing was attempted and **no vendor
station-service figure exists**:

| Source | Figure |
|---|---|
| GE Vernova *General Description* | 316 MWe, read as gross |
| IAEA ARIS *SMR Catalogue 2024* | 870 MW(t) / 300 MW(e), **not labelled gross or net** |
| Wikipedia | no output figures at all |

An at-power auxiliary load of **~16 MWe (5.1 % of gross)** is *inferable* from
the 316/300 gap — but **that inference is ours.** The two figures come from
different documents and neither labels itself. Weak corroboration from the
efficiency: 300/870 = 34.5 % is squarely typical for a BWR, 316/870 = 36.3 % is
high, which points to 300 being net.

Post-scram house load is lower than at-power — feedwater and condensate off
full flow, and the ICS is passive and needs no pumping power. Taking 40–60 % of
a ~16 MWe at-power load gives **6.4–9.6 MWe**, bracketing the 7.0 assumed.

**Derived-and-bounded rather than guessed, but resting on an unstated
gross/net pairing.** It belongs with A4.1's three no-primary-source parameters.
It moves the S7 unmet figure only — BWRX-300's island collapses regardless.

## 3 · Defect 2 — the "bounding case" is the base case

`run_s7_turbine_trip` is documented as *"the bounding case where the turbine
trips WITH the reactor."* But that interlock is **standard practice**, so S7T
is what a scram normally looks like and S7 — turbine online, capped, for 115
minutes — was the optimistic outlier.

Corrected: whether a synchronous machine survives is now a **per-reactor
property**, `turbine_survives_scram`, carried in both layers.

| | Survives? | Why |
|---|---|---|
| NuScale VOYGR 4×77 | **Yes** | Three modules keep their own steam supplies **and their own turbine-generators** |
| Natrium 345+155 | **Yes** | Salt from the hot tank keeps feeding the steam generator whether or not the reactor is critical — decoupling the nuclear island from the power block is the design intent |
| **BWRX-300** | **No** | Single unit. No other steam source exists |

**Measured result, ANDES S7:**

| | Before | **After** |
|---|---|---|
| NuScale | 58.7988 | **59.9789** |
| Natrium | 58.7466 | **58.7668** |
| BWRX-300 | 59.1084 | **ISLAND COLLAPSE** |

## 4 · The design conclusion this produces

> **A single-unit reactor architecture requires grid-forming storage, or it has
> no island.**

BWRX-300 loses its only synchronous source on any scram. With grid-following
inverters the island has nothing to form it and the TDS diverges — which is
precisely the outcome `run_s7_turbine_trip` was written to bound.

That reframes A5.1's answer. The BWRX-300 problem is **not** "buy 800 MWh of
storage." It is **grid-forming capability**, and Track C1's REGF1 prototype
moves from a nice-to-have to a **precondition** for this reactor on this campus.
Cheaper, and it addresses the actual failure mode.

## 5 · Defect 3 — NuScale was under-credited by 2.5× in one layer only

The ANDES layer applied a single shared **0.30** "stored steam bridge" fraction
to all three reactors, while the dispatch layer gave NuScale **231 MW = 0.75**.
Same event, two layers, a factor of 2.5 apart.

Corrected to a per-reactor `post_scram_frac`. **NuScale's nadir improves 1.19 Hz**
(58.7988 → 59.9789) — it had been carrying a penalty that belonged to nobody.

**This is the third instance of the same defect family**, after A2.8-c (feeder
voltage) and A2.10 (load model): a decision landing in one layer and not the
other. It now has a guard.

## 6 · Defect 4 — Natrium's TES was counted twice

Natrium's ANDES fraction was also 0.30, but its **TES is already modelled
separately** as a REGCA1 plant on bus 1. Crediting the salt path again through
the turbine cap gave Natrium ~75 MW of reactor output where the dispatch layer
gives 24.2 MW.

Corrected to **0.07** — the reactor's own decay contribution — so the TES is
counted exactly once. **Natrium's nadir falls 59.4358 → 58.7668** and it now
trips UFLS S1 where it previously cleared. It had been riding on a double count.

## 7 · Defect 5 — a shed that restored the load it shed

The corrected physics made Natrium trip UFLS, which exposed a bug **I introduced
in A4-c and A2.10 armed**.

`Alter ... src="Ppf" method="="` **sets** the load; it does not subtract from it.
The SCRAM shed reduced `PQ_GPU`, then a UFLS block recomputed its target from
the untouched `gpu_mw` and **set the load back up.**

The symptom was impossible and that is how it was caught:

| Natrium shed | nadir, buggy |
|---|---|
| 110 MW | 57.2083 |
| 130 MW | 56.9609 |
| 150 MW | 56.7129 |
| 170 MW | 56.3337 |

**More load shed, deeper nadir.** A load shed cannot lower frequency.

Latent until A2.10: under the old `p2z = 1` the PQ leg was a no-op and every
shed went to an additive shunt, where this cannot happen. Fixed by moving
accumulation into `_apply_load_shed` via `ss._pq_shed_total_mw`, so it sees
every shed on the system regardless of who applied it — no caller can forget.
**Worth ~2 Hz** on the affected cases.

## 8 · Decision A4-c-3 — the shed is per reactor, superseding A4-c-2

A4-c-2's fixed **110 MW** was sized against a Natrium with a double-counted TES
and a BWRX-300 credited with 21 MW. It does not survive the correction.

**The shed is now the sustained post-scram deficit**, crediting firm generation
only:

```
shed = L − P_reactor_post_scram − P_TES        clamped to [0, gpu_mw]
```

| | Deficit | Shed | Nadir | UFLS | **Total lost** |
|---|---|---|---|---|---|
| NuScale | 250 − 231 | **19.0 MW** | 59.6635 | **none** | **19.0 MW** |
| Natrium | 250 − 24.2 − 155 | **70.8 MW** | 58.6632 | S1 only | **95.8 MW** |
| BWRX-300 | 250 − 0 | 211.4 (clamped) | — | — | collapses |

**Against A4-c-2's fixed 110 MW this saves 91 MW on NuScale and 39 MW on
Natrium, with equal or better frequency outcomes.**

Two principles behind it:

**Storage is not credited, deliberately.** The BESS arrests the *transient*; the
shed closes the *steady-state* gap so the battery is never asked to hold it.
Same division of labour A4.5 found. Crediting nameplate storage is what made the
older `deficit` policy return 0 MW for an island that measurably collapses.

**Sustained, not instantaneous, capacity.** A tripped module's siblings pick up
its share within minutes at 5 %/min, and bridging that ramp is exactly what the
BESS is for. Using instantaneous capacity sheds 62.5 MW on NuScale where the
measured optimum is 0.

### The acceptance criterion had to change too

"Prevent UFLS on the binding reactor" is **no longer achievable** for Natrium —
its nadir asymptotes just below the 59.3 Hz pickup, and 110 → 170 MW of extra
shed buys only **97 mHz**. Chasing it spends revenue load on an outcome that
cannot be bought. What is achievable, and is what the guard now asserts:

* NuScale — no UFLS at all
* Natrium — stage 1 only, **never stage 2**
* less total load lost than A4-c-2

## 9 · Falsification

`scram_physics_sync`, asserting the two layers agree per reactor: the
`turbine_survives_scram` flag matches; where the turbine survives,
`post_scram_frac × rated` equals the dispatch `scram_floor_mw`; where it does
not, the dispatch layer goes **net negative** and ANDES actually adds the
generator toggle.

**Falsified three ways, all correctly failing:** flipping BWRX-300's survives
flag, and breaking either Natrium's or NuScale's fraction. The Natrium case is
the one that would have caught the TES double count.

## 10 · Project impact

* **Every S7 result changes**, and BWRX-300's changes character — from unmet
  load to island collapse.
* **The fifth sweep is stale.** A sixth is required.
* **No load input moves. The W5 freeze is unaffected.**
* **A5.1 stands and is strengthened** — the correction makes BWRX-300's case
  worse, not better, and replaces an expensive mitigation with a cheaper one.
* **Both A5.2 follow-ups are now closed.** The house load is derived and
  bounded (§2), and A5.3 makes island collapse a first-class recorded outcome
  that forces FAIL rather than sharing `andes_validated=False` with a skipped
  run.

## References

* GE Vernova, *BWRX-300 General Description*, section 3.3 (Isolation Condenser
  System) — https://www.gevernova.com/content/dam/gevernova-nuclear/global/en_us/documents/carbon-free-power/005N9751-BWRX-300-General-Description.pdf
* ANS-5.1 — decay heat, the basis being corrected here
* `A5_1_s7_bwrx_failure.md` — the failure this explains
* `smr_bess_sim_v10.py` — `SMR.step`, the three factories
* `andes_v10.py` — `SMR_PARAMS` post-scram properties
* `andes_v12.py` — `_apply_scram_v12`, `_apply_load_shed`, `_shed_deficit_mw`
