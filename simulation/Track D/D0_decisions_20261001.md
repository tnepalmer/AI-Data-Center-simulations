# Track D inputs — decisions of 1 October 2026

**All six decided by Nathan on 1 Oct 2026; D-1 confirmed and D-6 setting fixed after D0-b the same day.** They set the inputs Track D (D1 CAPEX, D2 LCOE, D3 $/minute) prices.
Live checklist and time log: Track D gate (artifact, Rev A) · map tab: Track D workbench (project map Rev 48).
Provenance classes: `measured` · `derived` · `sourced` · `assumed` · **policy** (a chosen number, not a model output).

## D-1 (was C2.1-a) — grid-forming inverter rating: **275 MW**

| | |
|---|---|
| Alternatives | 212 MW (hard floor — survives the transfer, holds no GPU load, so no checkpoint); 250 MW + one accepted UFLS stage (sheds 25 of the 58.7 MW writing the checkpoint, 42.6 % of work in flight); 300 MW (+102 mHz margin) |
| Why 275 | Smallest rating at which "the checkpoint holds" is a measurement rather than noise: +50 mHz against ±22 mHz ripple (C2.4, `measured`). Cheapest option that delivers the C-P1 product, "shut down safely". |
| Cost delta vs 250 | +25 MW inverter; at commodity 0.125–0.5 C, ≈ +50 MWh of cells come with it (`derived`) |
| Revisit if | D0-b shows 250 MW holds the checkpoint with no shed under the permitted relay delays; or the 20 ms shed proves unbuildable |
| D0-b outcome (1 Oct) | 250 MW holds with no shed only if stage-1 delay ≥ 13.5 cycles; it sheds at 6 cycles. Nathan: **design to the worst case** → the 6-cycle setting governs → **275 MW confirmed**. It holds across the whole 6–30 cycle envelope (+50 mHz, never below pickup), so the inverter rating does not depend on how the relay is set. Revisit condition closed. |

## D-2 (was C2.1-b) — post-scram shed by direct transfer trip, ≤ 20 ms: **adopted**

| | |
|---|---|
| Why | The scram is a known event at t = 0; UFLS (6-cycle pickup + breaker) is structurally too slow. 40 ms clears by 10.5 mHz against ±10.4 mHz ripple. Each 20 ms of latency costs ~140 MW of inverter (C2.4). |
| Consequence | **Q9 becomes a requirement to prove (D0-c).** MV breakers interrupt in 3–5 cycles (50–83 ms) before signalling time, so 20 ms almost certainly means **electronic shed at the rack** (power-shelf disable / GPU power capping), breakers as backup. |
| Revisit if | no rack-level mechanism can act in 20 ms |
| **D0-c finding (1 Oct)** | **Achievable on paper, unproven, margin 0–14 ms** (`D0_c_shed_mechanism.md`). The path is: pre-armed transfer trip → GOOSE → **solid-state breaker on the row feed**. MV breakers, commercial load-shed controllers and GPU power capping all fail the 20 ms. The shed is **152.7 MW** (all GPU load above the 58.7 MW checkpoint), not "25 MW blocks". **Proposed amendment (Nathan's call):** "electronic shed at the rack" becomes "solid-state shed at the row feed" (60–90 devices instead of ~1,400 racks). Each ms of latency is worth $1.2–2.7 M of inverter. |

## D-3 — the value of a curtailed MWh is **GPU time**

| | |
|---|---|
| Decision | The campus sells no energy to the grid. All generation serves a tech company's AI training / inference; a curtailed MWh is lost GPU time. |
| Conversion | 101,376 GPUs on 250 MW → ~2.47 kW of facility power per GPU → **~405 GPU-hours per facility MWh** (`derived`) |
| Price range (`sourced`, 2026) | $2.25 /GPU-h (B200, 36-month commitment, Apr 2026) to ~$10.50 /GPU-h (GB200 NVL72 on-demand) — IntuitionLabs, *Data center GPU pricing 2026* |
| Value | **≈ $900 – 4,250 /MWh**; base case at the long-commitment end |
| Corrects | F1's "O($3,000)/MWh", which used accelerator power only |
| Consequence | Single-unit reactors (377 h/yr gap): value > $321/MWh, so gas backup pays. NuScale (17 h/yr): break-even $6,062/MWh > the whole range, so **accept the 17 h** — the NuScale recommendation is robust to this input. |
| Not yet priced | checkpoint rollback and cluster restart — both make a lost MWh worth more (D2-d) |

## D-4 (was A4-f) — the 30-point CB penalty applies to **every protection operation**

| | |
|---|---|
| Decision | Nathan: no breaker trip is planned, so every protection operation — UFLS stage 1 or 2, generator trip, voltage collapse, a breaker opening — carries the penalty. The status-quo rule stands. |
| Found while checking (1 Oct) | Today the penalty lands **only on the 54 collapsed BWRX-300 runs** (S7a + S7b), already scored 0 by A5.3, so **no published score moves**. Natrium's stage-1 shed is not charged because the dispatch layer decides protection events before the ANDES frequency is written in (the known co-iteration limitation). The 27 Sep note's "54 runs in each arm" was right as a count but they are collapses, not stage-1 sheds. |
| When it goes live | When the two UFLS models are reconciled (A4-e, via D0-b): Natrium's 27 S7a runs lose 30 each → −3.0 on every Natrium configuration → NuScale's lead **1.09 → ~4.09**. |
| Consistency | The post-scram transfer trip (D-2) is also a protection operation; when it is modelled it costs every surviving S7a run 30 equally — no ranking change. |
| **Live (1 Oct, A4-e)** | ANDES relay events now reach the scorer (re-sweep of both arms, prediction held). 114 runs per arm charged: S4 ×81, Natrium S7a ×27, BWRX S1 ×6. Arm A best: NuScale 74.66, Natrium 70.57, BWRX 56.61 — **NuScale lead 4.09**; arm B lead 11.01. No ranking order change; raw scores unchanged. See `Track D/a4e/A4e_result.md`. |
| Revisit if | a shed stage becomes a contracted service the customer buys |

## D-5 — the grid connection is **no-export (import-only)**

| | |
|---|---|
| Decision | The tie exists to import power during a reactor outage; the campus never exports. |
| Why it fits | F-11's S7b credit is an import credit, so no sweep figure moves. A non-export arrangement sidesteps the behind-the-meter netting FERC found no longer just and reasonable (Dec 2025). |
| How it is enforced | a reverse-power / minimum-import relay (IEEE C37.2 device 32) at the point of interconnection, with a small import margin |
| Consequence | **The reactor's headroom earns nothing** (NuScale 308 MWe vs a 250 MW campus): it must load-follow, be absorbed in storage, or be matched by a larger campus — an input to D1 (D0-d). |
| To verify (D0-d) | what a generator that never injects needs from ERCOT and PJM (interconnection study scope, protection review) |
| Revisit if | a market rule requires or rewards export; or the interconnection study treats a non-exporting generator like an exporting one |
| **D0-d findings (1 Oct)** | (`D0_d_no_export.md`)<br>• **Rationale corrected.** FERC's finding (EL25-49-000, 193 FERC ¶ 61,217, ¶5, verified) is about PJM's tariff only. Non-export does **not** get around it: backup import still needs transmission service.<br>• **Revisit condition partly triggered.** The generator is still studied as a generator (ERCOT WLPUN, PJM interconnection request).<br>• **Firm 250 MW backup costs** $0–17 M/yr in ERCOT and $49–74 M/yr in PJM.<br>• **Relay scheme:** +10 MW import setpoint; 32R trip at 1.5 MW for 2 s, voltage-supervised; high-set 15 MW for 0.25 s.<br>• **Proposed addendum:** on reactor trip, the battery ramps the import at ≤ 25–50 MW/min. |

## D-6 — UFLS timing follows the **industry standard**

| | |
|---|---|
| What the standards say | **IEEE C37.117** (the IEEE guide for abnormal-frequency load shedding) is a guide and **prescribes no delay**: delays are set by study; it describes 3–5 definite-time steps 0.2–0.5 Hz apart, with some regions using 8–10 s on intermediate steps. **NERC PRC-006** regional programs set the binding limits — e.g. SPP: intentional delay ≤ 30 cycles; Xcel NM/TX: 6 cycles standard, 30 only on motor-heavy feeders (SEL technical papers). **NERC PRC-024** bounds generator under-frequency tripping (ERCOT: ≥ 58.0 Hz for 2 s, instantaneous below 57.5 Hz). Inverter trips follow **IEEE 1547-2018** (defaults UF1 58.5 Hz / 300 s, UF2 56.5 Hz / 0.16 s — from the standard's default table, to confirm against the text). |
| Decision | The campus uses **definite-time UFLS steps inside the NERC/IEEE envelope (6–30 cycles intentional delay)**, setting chosen by study in D0-b. Not an inverse-time curve — the standards do not call for one. |
| Design basis (1 Oct, after D0-b) | **Stage-1 delay = 6 cycles (100 ms)**, the shortest in the envelope and the worst case for nuisance shedding. It is what the ANDES relay loop already uses. *Correction (same day):* the dispatch layer steps every 60 s, so anything it sees below pickup is sustained far longer than any permitted delay; its check needs no timer. The real gap was that the ANDES relay events were discarded before scoring — A4-e carries them into the penalty. |
| Why it matters | The 250 MW checkpoint sag (13.1 mHz under 59.3 Hz for 225 ms) trips a 6-cycle timer and would not trip a 30-cycle one, so the permitted range may bring 250 MW back (D-1 revisit). |
| To verify | ~~ERCOT Nodal Operating Guide §2.6.1 delay requirement~~ **Found (1 Oct, D0-d):** ERCOT Operating Guides (2008) require relay delay **≤ 30 cycles** and total clearing **≤ 40 cycles**, with no minimum. Nodal-era records carry the same wording; the current §2.6.1 text was not read directly. The 6-cycle basis complies. |

## Inherited — F-10: D1 produces two architecture columns, A (base) and C (island-first)

## Open for Nathan after the D0–D3 work (1 Oct 2026)

Each written out in full; the numbers are in the notes cited.

1. **Reactor headroom (D0-d §4).** Load-follow and carry the cost of the capacity above 250 MW? That is $77–88 M/yr for NuScale, $54–81 M for BWRX-300, $109–145 M for Natrium. Or grow the campus toward the reactor? For NuScale that is +1.8 halls: $1.6–3.0 B more CAPEX for about $390–450 M/yr of GPU value, at the price of a larger shortfall during module outages. **Recommended for this project: load-follow** (Track A is frozen). Log "grow the campus" as the commercial recommendation.
2. **The project's commercial claim (D2).** On cost alone the on-site reactor loses to grid supply (2.1–6.2×) and to a firm nuclear PPA (1.4–3.4×), and F3 found no schedule saving. Should the proposal claim:
   - "firm clean power without the queue",
   - "a second-of-a-kind fleet", or
   - something else?
3. **D-2 amendment (D0-c).** Accept "solid-state shed at the row feed" in place of "electronic shed at the rack"?
4. **D-5 rewrite (D0-d).** Accept the corrected rationale and the battery ramp-rate addendum?
5. **Discount rate and life.** The model uses the F1 basis: 8 %, a 60-year reactor and 30-year gas, as **policy**, with 6 % and 10 % shown. Keep it?
6. **S6 training→inference transition frequency (D2-c).** It sets the transformer loss of life: negligible up to daily, 18.5 % faster ageing if hourly.

**Update 5 Oct 2026 — open item 1 (reactor headroom), operating mode decided.** Nathan, in Track G (decision G-8): the reactor **load-follows** at campus load. Whether to grow the campus toward the reactor is now answered with numbers by Track G (campus sized as a fraction of reactor output, storage solved per point). See `Track G/G0_scope_and_decisions.md`.

**6 Oct update - open decision (1), reactor headroom, answered with Track G's numbers.** Operating mode: load-follow (G-8, 5 Oct). Sizing: Track G G4 (`Track G/G4_economics_by_size.md`) re-ran this model at 15 campus sizes with G2's minimum storage. Growing the campus toward the rating is the cheapest use of the headroom - each hall cuts all-in cost $20-44/MWh in architecture A, and the marginal hall's power ($20-44/MWh) undercuts grid supply. Recommended: NuScale 9 halls (281 MW), 50 MW grid-forming inverter, no flywheel, $208-249/MWh vs $232-278 at 8 halls. Which size goes into the design remains Nathan's call (map open question G-q4).

**7 Oct 2026 - Nathan's answers to open items 2-6** (record: `Track A/OPEN_audit_20261007.md`).
- **(2) Commercial claim: deferred to Phase 11** (commercialisation assessment). Still open.
- **(3) D-2 amendment (row-feed solid-state shed): not adopted as written.** D-2 stands as originally worded. The device that delivers the 20 ms shed is now open item **D-2-b**; D0-c's row-feed SSCB is the only path it found that closes 20 ms with equipment that can be bought today.
- **(4) D-5 rewrite + battery ramp-rate addendum: ADOPTED.** D-5's rationale is replaced by D0-d section 2's text. On a reactor trip with the tie closed, the battery carries the load and ramps import up at <= 25-50 MW/min (10-21 MWh).
- **(5) Cost basis: model each reactor on its own published life cycle.** All three vendors give a 60-year design life, so the reactor CRF is unchanged. Vendor capacity factors (NuScale >95 %, Natrium >90 %) now set the nameplate LCOE. Natrium's "up to 80 years" is a sensitivity (-$1.6/MWh all-in). Discount rate 8 % unchanged (policy). Implemented in `trackd_model.py` (`REACTORS[...]['life_yr', 'cf_vendor', ...]`, `reactor_life()`); pre-change copy `pre_reactor_basis_trackd_model.py`.
- **(6) S6 transition frequency: HOURLY.** The T6 loss-of-life term is now a cost line (`t6_loss_of_life`): insulation life 20.5 -> 17.3 yr, +$0.06-0.17 M/yr (+$0.03-0.09/MWh), an upper bound.
