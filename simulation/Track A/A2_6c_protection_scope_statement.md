# Protection scope statement (A2.6-c), filed 7 Oct 2026

**Status: FILED.** Drafted 17 Sep in `Track A/OUTSTANDING_settled_20260917.md` §"The protection scope statement" and chosen against five times before that. This revision brings it up to date with everything decided since: D-2, D-4 and D-6 (1 Oct), A2.6-d (27 Sep), A4-e (1 Oct), D0-c (1 Oct) and the G5 grid-forming option (7 Oct).

This is the paragraph a reviewer is pointed to when they ask **"what protects this campus, and how fast?"** It closes open question A2.6-c.

---

> ## Protection scope: what this study models, and what it does not
>
> This project models protection at **three timescales**. The boundaries between them are deliberate, and each layer answers a different question.
>
> ### 1 · Pre-armed transfer trip (≤ 20 ms), decision D-2
>
> **The post-scram load shed is a direct transfer trip off the reactor trip signal, not a frequency relay.** The scram is a known event at t = 0, so the island does not wait to measure its consequences.
>
> - **What it sheds:** the GPU load above the checkpoint floor, **141.2 MW** at 8 halls (199.9 MW GPU tier − 58.7 MW checkpoint, both at the rack PDU; decision A1.9, 14 Oct 2026). It read 152.7 = 211.4 − 58.7 before the 14 Oct audit, and briefly 149.3 on a 0.945 factor that A1.9 withdrew. It does this through **solid-state breakers on the row feeds** — *the mechanism D0-c proposed as the D-2 amendment. **Correction 7 Oct: Nathan did not adopt that amendment**, so D-2 stands as originally worded and the shed device is not yet chosen. The row-feed path below is the only one D0-c found that closes 20 ms with purchasable equipment; see `Track A/OPEN_audit_20261007.md` §3.*
> - **Time budget** (D0-c, every term sourced or tagged `assumed`):
>   - reactor-protection output → transfer-trip relay → IEC 61850 GOOSE → solid-state breaker;
>   - **≈ 6 ms best, ≈ 20 ms worst**, so the margin is 0–14 ms.
> - **Status: achievable with equipment that can be bought today, but unproven.** It closes only with vendor answers and a hardware-in-the-loop bench test.
> - **What it is worth:** each millisecond of shed latency costs about **$1.2–2.7 M of grid-forming inverter** (C2.4: about 140 MW of inverter per 20 ms).
> - **Medium-voltage breakers are ruled out:** 45–60 ms to open and break. Software GPU power capping is also ruled out: it works on a 1 s window.
> - **In the model:** a shunt shed applied at t0 + 20 ms in the ANDES window. That is `GFM_SHED_DELAY_S` when the grid-forming option is on, and the C2.4 basis otherwise.
>
> ### 2 · Inside the ANDES transient model, operating in cycles
>
> **Under-frequency load shedding (UFLS):**
> - stage 1 at **59.3 Hz**, stage 2 at **58.5 Hz**;
> - each with a **6-cycle (100 ms) security delay**: decision D-6, the shortest delay inside the NERC PRC-006 regional envelope and the worst case for nuisance shedding. ERCOT's limit is ≤ 30 cycles for the relay and ≤ 40 total;
> - blocks of 10 % and a further 15 % of facility load, taken from the GPU bus;
> - sheds latch.
>
> **The GPU-bus under-voltage element:** **0.70 pu for 0.500 s**, per ITIC "sag to 70 %, 0.5 s" and ERCOT NOGRR 282 / NPRR 1308. It trips half of the GPU fleet.
>
> **How the relays act on the simulation:**
> - They are coupled by a fixed-point iteration that admits one event per pass, earliest first. An earlier shed can therefore prevent a later stage that would otherwise have been detected.
> - The relay signal is the island's own frequency (BusFreq on bus 8), not a tripped machine's rotor (F2-c).
> - Since A4-e, every relay operation reaches the scorer as a hard protection operation and is charged the 30-point penalty (D-4).
>
> **Two verdict-only limits, enforced because no ANDES grid-forming model enforces them:**
> - the **1.2 pu inverter current limit**: above it, a run is charged `GFM_OVERCURRENT`, a hard operation (G5);
> - the battery **energy limit**: C3 showed it can only be a verdict, not a control.
>
> ### 3 · Inside the 60-second pandapower dispatch layer
>
> **What this layer models:**
> - steady-state overload and under-voltage **screening**;
> - the same UFLS pickups (59.3 / 58.5 Hz), with no timer: a 60 s step that sits below pickup is already sustained far beyond any permitted delay;
> - an **IEEE C37.2 device-49 transformer thermal replica**: τ_winding 5 min and τ_oil 150 min per IEC 60076-7:2018. It alarms at E = 1.00 and trips at E = 1.69, i.e. 1.30 pu sustained.
>
> **An alarm is not a protection operation (A2.6-d).** It is recorded and shown, and is not penalised.
>
> **This layer cannot represent a breaker operating in cycles and must not be read as if it could.** It answers "is any element thermally or electrically overstressed over minutes?", not "does protection operate correctly during a fault?".
>
> ### Explicitly out of scope
>
> - short-circuit current calculation to IEEE 551;
> - time–current curve coordination;
> - relay setting sheets;
> - arc-flash incident energy;
> - ground-fault protection.
>
> These need impedance and equipment data the project does not have, and a credible study is 30–40 hours.
>
> **How fault behaviour is covered instead:**
> - The **S8 three-phase fault and critical-clearing-time study** shows the islanded CCT of 18–21+ cycles is at least 3× typical 3–6 cycle clearing.
> - The **A2.3 fault study** fixes the MV bus duty: 34.5 kV was chosen because 13.8 kV put 86 kA on a bus whose best standard gear is 63 kA.
>
> **Harmonic and power-quality protection** (IEEE 519 compliance, resonance) is assessed separately in A8 and is not a protection function.

---

## Where each element lives

| Element | Layer | Code | Decision / record |
|---|---|---|---|
| Post-scram transfer trip | ANDES | `andes_v13._apply_scram_v12`, `GFM_SHED_DELAY_S` | D-2, C2.1-b, D0-c |
| UFLS stage 1 and 2 | ANDES and dispatch | `andes_v13.UFLS_STAGES`; `smr_bess_sim_v13.FREQ_UFLS_S1/S2` | D-6, A4-e |
| GPU under-voltage | ANDES | `UV_TRIP_V_PU`, `UV_TRIP_T_S` | A2.6 |
| Inverter current limit | ANDES, as a verdict | `GFM_I_LIMIT_PU`, `GFM_OVERCURRENT` | C2.1, G5 |
| Device-49 thermal replica | Dispatch | `BREAKER_DEFS` | A2.6-c |
| Alarm vs trip | Scorer | the `hard` flag on `cb_events` | A2.6-d |
| Protection-operation penalty | Scorer | `CB_PENALTY` | D-4, A4-e |

## The one difference between the two UFLS models (A4-e)

Both layers use the same pickups and the same delay basis. **They differ in block size:**

- ANDES sheds **10 % then a further 15 %** of facility load;
- the dispatch layer sheds **7 % then 14 % cumulative** (an older PRC-006 reading).

This is measured, and a decision is recorded for it, in `Track A/A4e_ufls_reconciliation.md`.
