# A1.4-b and A1.5-b — The Two Freeze-Critical Load Inputs

**Track A · 2026-09-10 · decisions A1.4-b and A1.5-b · both CLOSED**

The last two open load inputs before the W5 freeze (Mon 21 Sep 2026). Both are
resolved here, and **neither changes a model constant** — each ratifies the
value already in `smr_bess_sim_v10.py`.

---

# A1.4-b — Network optics: DSP vs LPO

**Impact: 4.87 MW — 30 % of the network tier, ~2 % of facility load.** The
largest single discretionary lever anywhere in the load model.

## The question

| Optics choice | Optics MW | Tier total |
|---|---:|---:|
| Standard DSP-based 800G (14–16 W/module) | 9.12 | **16.5** |
| Linear pluggable optics, LPO (6–8 W) | 4.26 | 11.63 |
| Saving | **4.87** | |

A1.4 deferred it explicitly: *"LPO reach and interoperability constraints are
real and this project has not scoped them."* Scoped below.

## Research

**IEEE EPS, *Linear Pluggable Optics — An Overview* (updated Mar 2026):**

* **Reach.** LPO shows *"reduced transmission distances owing to higher BER"* —
  it removes the retiming DSP, so there is nothing to recover the eye.
* **1.6T power.** LPO at 200G/lane needs **> 30 W**, with stated thermal
  management difficulty. **LRO** (linear receive, transmit-side DSP retained)
  gets **below 20 W** and is called the *better choice for near-term
  deployment* at 1.6T.
* **Standardisation.** LPO is governed by the **LPO-MSA**, a vendor MSA founded
  by MACOM and Eoptolink, still *"developing specifications … to enable an
  ecosystem of interoperable LPO solutions."* **LRO transmitters are designed
  for compliance with existing IEEE 802.3.**
* **Market.** At 800G, *"LPO will be a small part of the market"* because the
  installed base is DSP-compatible.
* **Production.** Eoptolink Gen 1/Gen 2 are in volume; MACOM and
  Alphawave/Innolight showed 200G-lane LPO at OFC 2024–2025. Real, but early.

## Analysis

Three things make LPO the wrong **design basis** for this campus, none of which
makes it a bad technology:

1. **Reach against campus topology.** A1.1/A1.2 puts 1,408 racks in 8 halls.
   GPU-to-leaf links are short and are LPO's best case, but leaf-to-spine and
   hall-to-hall runs are hundreds of metres — A2.1 assumes 600 m longest /
   350 m average for the MV feeders, and the fabric follows the same building.
   LPO's reduced reach bites exactly on the links that cross halls.
2. **A vendor MSA is not a procurement basis for a decade-lived facility.**
   The saving is banked at design time; the interop risk is realised at
   procurement time, repeatedly, over refresh cycles. LRO keeps IEEE 802.3
   compliance and captures part of the saving.
3. **The direction of error is asymmetric.** Design to 16.5 MW and get LPO:
   4.87 MW of headroom on a 250 MW campus. Design to 11.63 MW and LPO does not
   qualify: the transformer banks, feeders and busway are **4.87 MW short**, and
   A2.2's banks are already at 95.3 % at the S6 peak. There is no room to absorb
   it.

**LPO is a real ~5 MW opportunity. It is an operating-cost upside to be
captured if it qualifies, not a capacity assumption to build on.**

## Decision A1.4-b

| | |
|---|---|
| **Decision** | **Design basis = standard DSP optics. `NETWORK_BASE_MW = 16.5` stands.** LPO/LRO recorded as a **4.87 MW upside**, not a design assumption |
| **Alternatives** | LPO basis (11.63 MW) — rejected: reach, MSA-only interop, asymmetric error direction. LRO basis — rejected as a *basis* for the same procurement reason, but it is the more likely route to the saving at 1.6T and is the option to test first |
| **Key assumptions** | 800G/1.6T scale-out fabric; multi-hall campus with inter-hall runs in the hundreds of metres; ≥10-year facility life with multiple optics refreshes |
| **Reason selected** | Sizing electrical infrastructure to the higher figure is safe in both futures; sizing to the lower one is recoverable in neither. The saving is 2 % of facility load — real, but not architecture-changing |
| **Risks** | Overstates facility load by up to 4.87 MW if LPO/LRO qualifies campus-wide — a **headroom** risk, not a shortfall risk. Carries ~1.4 MW of avoidable cooling and ~$X/yr of energy if never captured |
| **Revisit if** | LPO-MSA interop reaches multi-vendor plugfest maturity at 200G/lane; or the fabric topology changes so that inter-hall optical runs disappear; or LRO at < 20 W is qualified for the spine layer — **test LRO on the spine first, it is the standards-compliant path to most of the saving** |

**Model impact: none.** `NETWORK_BASE_MW = 16.5` is already the DSP basis.

---

# A1.5-b — Emergency checkpoint architecture

**Impact: roughly halves the energy to a safe state.** A1.5 names C1
(checkpoint duration, 240 s) as *"the weakest of these, and also the one the
answer is most sensitive to — Phase 0 is 46–73 % of the total energy."*

## The question

Durable off-node checkpoint (240 s) versus flash-local to node NVMe plus an
asynchronous flush (tens of seconds).

## Research

**TierCheck, *Tiered Checkpointing for Fault Tolerance in LLM Training*
(arXiv 2605.17821)**, plus Lockwood's 85,000-checkpoint production study and
DataStates-LLM:

| Tier | Duration | Survives |
|---|---|---|
| Local / peer volatile, differential | **3.1–3.2 s** per iteration (20B) | Software failures — **58.7 % of incidents** |
| Peer replica (Tier-2) | — | Single-node hardware failure |
| Remote persistent (Tier-3), async migration | **11.5–20.0 s** for persistent-only baselines | **Rack failures — only remote survives** |

Recovery speedups with tiering: 3.6–6.9× (software), 1.8–3.5× (node),
1.3–2.5× (rack). The recommended architecture is **all three tiers**:
high-frequency differential checkpoints on the fast volatile path, with
complete states periodically and asynchronously migrated to remote storage.

## Analysis

The literature is unambiguous that **tiered checkpointing is correct
operational practice**, and this project should say so. But the question A1.5-b
actually asks is narrower and the distinction matters:

> What must complete during an **emergency site shutdown**, and therefore what
> ride-through energy must the electrical design carry?

A1.5's own note is the crux, and it is right: *"a local checkpoint is only
useful if the nodes come back."* The event that triggers an emergency
checkpoint here is S2 or S7 — loss of grid, loss of the reactor. Those are
**site-level** events, and TierCheck's own failure taxonomy puts site- and
rack-scale events in the one tier where **only remote persistent storage
survives**. A node-local NVMe copy is non-volatile and would survive an orderly
de-energisation, but it is unavailable for the entire outage, and unrecoverable
if the site stays down or the hardware does not return.

So the fast tiers do not remove the durable write from the emergency path.
They make it *rarer* — most failures never reach a site event — but when one
does, the durable write is the whole point.

**The electrical design must carry the bounding case, and the bounding case is
the durable write.** Designing ride-through to the flash figure would halve the
energy budget on the assumption that the nodes come back, which is the one
assumption a site power event does not license.

## Decision A1.5-b

| | |
|---|---|
| **Decision** | **Design basis = durable off-node checkpoint, C1 = 240 s.** Tiered checkpointing (local + peer + async remote) is adopted as the recommended *operational* architecture, and explicitly does **not** reduce the emergency-path duration |
| **Alternatives** | Flash-local + async flush (tens of seconds) — rejected as a *design basis*: it assumes node return, which a site event does not license, and it halves the ride-through energy on that assumption. Tiered with *reduced* emergency allowance — rejected: no measured basis for a partial credit, and A1.5 already flags C1 as the most sensitive input |
| **Key assumptions** | 240 s from a published 800B-parameter production run (median 3.6 min); 14 bytes/parameter; emergency checkpoint taken as equal to a routine global checkpoint |
| **Reason selected** | It is the bounding case for the quantity the electrical design must cover, and it is the only tier that survives the class of event that triggers it. Conservative in the direction where being wrong is unrecoverable |
| **Risks** | Oversizes the fast/ride-through layer if the site adopts a flash-first emergency path and accepts the node-return risk. Phase 0 is 46–73 % of the energy to a safe state, so this is the dominant single assumption in the C3 denominator |
| **Revisit if** | Track C3 shows the ride-through layer dominating storage CAPEX; or the operator accepts a documented flash-first emergency policy; or checkpoint bandwidth provisioning changes the 240 s materially — **this is the input most worth measuring against a real cluster** |

**Model impact: none.** C1 = 240 s is already the A1.5 basis and the C3
denominator.

---

## Consequence for the W5 freeze

| Decision | Basis selected | Model constant | Changes? |
|---|---|---|---|
| A1.4-b | DSP optics | `NETWORK_BASE_MW = 16.5` | **No** |
| A1.5-b | Durable checkpoint | C1 = 240 s | **No** |

**Both freeze-critical load inputs are closed, and no load input moves.** The
fifth sweep is therefore not invalidated by either decision, and **the W5 load
freeze can be declared on the constants currently in the model.**

Both decisions went the same way for the same reason: where the error is
asymmetric — headroom on one side, an unrecoverable shortfall on the other —
the design basis takes the conservative value and the optimistic one is
recorded as an upside to be earned, not assumed.

## References

* IEEE EPS, *Linear Pluggable Optics — An Overview*, updated Mar 2026 —
  https://eps.ieee.org/wp-content/uploads/2026/03/Linear-Pluggable-Optics_V2-UPDATED.pdf
* *TierCheck: Tiered Checkpointing for Fault Tolerance in Large Language Model
  Training* — https://arxiv.org/html/2605.17821
* *DataStates-LLM: Lazy Asynchronous Checkpointing for Large Language Models* —
  https://arxiv.org/html/2406.10707v1
* G. K. Lockwood, *LLM training in practice: insights from 85,000 checkpoints*,
  PDSW '25 — https://pdsw.org/pdsw25/papers/wips/ws_pdswwip108s2-file1.pdf
* VAST Data, *Optimizing Checkpoint Bandwidth for LLM Training* —
  https://www.vastdata.com/blog/optimizing-checkpoint-bandwidth-for-llm-training
* `A1_4_network_and_bop.md`, `A1_5_tiers_and_critical_load.md` — where both were opened
