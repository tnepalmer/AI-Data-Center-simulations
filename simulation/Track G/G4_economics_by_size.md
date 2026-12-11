# G4 — Economics at every campus size (6 Oct 2026, corrected 14 Oct 2026)

> **15 Oct 2026 — pending the A1.9 re-run.** Decision A1.9 (GPU tier 199.9 MW, 8 halls = 237.29 MW, `RECTIFIER_EFF` 1.0) post-dates the figures on this page, which are on the 249.97 MW basis. The BWRX-300 ladder rows marked "audit re-run" used a 62.1 MW checkpoint that A1.9 withdraws (on the A1.9 basis, 8 halls: 275 MW passes at +58.0 ± 22.0). The whole page is in scope of the A1.9 Track G re-run — see `../Track A/A1_9_gpu_tier_rack_basis.md`.

> **15 Oct 2026, 06:30 — A1.9 re-run done. The figures below are superseded where they differ** — every Track G number on this page is on the 249.97 MW basis. The re-run results (minimum inverters, run stores, rankings, economics) are in `../Track A/A1_9_gpu_tier_rack_basis.md`, section *Track G re-run on the A1.9 basis*. Minimum inverter on the A1.9 basis: BWRX-300 200 / 250 / 275 / 300 / 350 / 300, Natrium 250 / 225 / 225 / 200 / 200 / 175, NuScale 50 at every size (6–11 halls).

> **Audit 14 Oct 2026** (`../Track D/D_audit_20261014.md`). Re-run on the corrected Track D model (BWRX-300 site systems, NuScale campus-dark hours 25.6 h/yr, SB 6 security) and the re-run BWRX-300 ladder (225 / 250 / 275 / 325 / 325 MW at 6–10 halls). **What changed: NuScale is now cheapest at every size in both architectures; NuScale islanded costs almost the same as grid-parallel up to 8 halls; BWRX-300's minimum inverter rises at 6, 9 and 10 halls.** Previous version: `../archives_pre_audit_20261014/Track G/G4_economics_by_size.md`.

**Track G, sub-step G4. Closed against its exit criterion.** The exit was:

- the Track D model re-run with G2's minimum storage, not linear scaling;
- all-in $/MWh served and lost GPU time against campus fraction;
- the lowest-cost fraction for each reactor and architecture.

## 1 · Method

**Model.** `g4_economics.py` imports `Track D/trackd_model.py` **unmodified** and sets its campus constants for each point. Everything is in the same units and on the same input ranges as D1/D2.

**What scales with campus size.** With K = halls ÷ 8:
- facility MW, IT MW, racks, GPUs and the shed device count scale with K;
- land does not, because it is set by the 300 m EPZ (A9.1);
- reactor ratings stay at the published 308 / 300 / 345 MWe.

**Storage at each point is G2's minimum:**
- the grid-forming inverter from the ladder;
- battery energy at the 0.5 C commodity floor, 2 h × inverter, which governed every G2 point;
- **no flywheel** (G2 finding 1).

**Two corrections** apply to a campus that is not 250 MW. Both are stated in the code.
1. **NuScale's staggered refuelling shortfall** is charged in **whole halls shed**: ceil(short ÷ 31.25 MW) for 641 h/yr, with 231 MWe left. `trackd_model` charges one hall, which is right at 8 halls and wrong above it.
2. **Above the rating**, reactor energy is capped at its MWe. The excess is imported in A, and counted as lost GPU time in B. At load factor ≤ 0.95 the average load stays below every rating, so this binds only at the peak.

**Policy inputs (unchanged):**
- 8 % discount rate, 60-year reactor life, load factor 0.80–0.95 (assumed);
- GPU time valued at $2.25–10.50 per GPU-hour (D-3);
- grid tie credited at ERCOT, c = 0.9956 (F-11).

**Anchor: passed.** The record configuration reproduces Track D's D2 figure exactly.
- The record configuration is NuScale, 8 halls, 275 MW inverter, 42.5 MW flywheel, 200–750 MWh, architecture A, ERCOT, energy only.
- `trackd_model` gives **$242–290/MWh, mid 264.37**.
- The G4 wrapper, at the same inputs, gives **264.37**.

## 2 · Results

All-in $/MWh means energy cost plus lost GPU time, per MWh of campus demand (D2's definition). Ranges are P10–P90 with the mid in brackets. CAPEX is architecture A, ERCOT, IT excluded.

| Reactor | Halls | % of rating | Inverter / MWh | Storage CAPEX | CAPEX ($B) | $/MW IT | **A, ERCOT** | A, PJM | **B, islanded** |
|---|---|---|---|---|---|---|---|---|---|
| BWRX-300 | 6 | 62 % | 225 / 450 | $164 M | 7.2–8.4 | $51.9 M | 314–397 (354) | 342–427 (382) | 410–593 (500) |
|  | 7 | 73 % | 250 / 500 | $183 M | 7.6–8.9 | $47.1 M | 274–345 (308) | 302–376 (337) | 367–545 (455) |
|  | 8 | 83 % | 275 / 550 | $201 M | 8.0–9.4 | $43.5 M | 244–306 (273) | 272–336 (302) | 335–509 (420) |
|  | 9 | 94 % | 325 / 650 | $237 M | 8.5–9.9 | $40.8 M | 221–277 (248) | 249–307 (277) | 310–483 (395) |
|  | 10 | 104 % | 325 / 650 | $237 M | 8.9–10.4 | $38.5 M | 201–252 (225) | 229–282 (254) | 288–459 (373) |
| Natrium | 7 | 63 % | 225 / 450 | $165 M | 7.4–9.1 | $47.3 M | 286–373 (329) | 314–403 (358) | 385–569 (476) |
|  | 8 | 72 % | 200 / 400 | $148 M | 7.8–9.6 | $43.5 M | 253–330 (291) | 281–359 (320) | 350–529 (438) |
|  | 9 | 82 % | 200 / 400 | $149 M | 8.2–10.0 | $40.6 M | 229–298 (263) | 257–327 (292) | 324–500 (410) |
|  | 10 | 91 % | 175 / 350 | $133 M | 8.6–10.5 | $38.3 M | 209–271 (239) | 237–300 (268) | 302–476 (387) |
|  | 11 | 100 % | 175 / 350 | $133 M | 9.0–11.0 | $36.4 M | 193–249 (221) | 221–279 (250) | 285–457 (368) |
| NuScale | 6 | 61 % | 50 / 100 | $42 M | 7.0–8.0 | $49.9 M | 300–362 (330) | 329–393 (358) | 302–364 (331) |
|  | 7 | 71 % | 50 / 100 | $43 M | 7.4–8.4 | $45.3 M | 260–313 (285) | 288–344 (314) | 262–315 (287) |
|  | 8 | 81 % | 50 / 100 | $44 M | 7.8–8.9 | $41.9 M | 230–277 (252) | 258–308 (281) | 237–282 (254) |
|  | 9 | 91 % | 50 / 100 | $45 M | 8.2–9.4 | $39.2 M | 207–248 (226) | 235–279 (255) | 228–277 (252) |
|  | 10 | 101 % | 50 / 100 | $45 M | 8.6–9.9 | $37.0 M | 188–226 (206) | 216–257 (235) | 218–276 (251) |

Storage CAPEX covers inverter, cells, flywheel and shed, at the mid.

![cost vs size](g4_cost_vs_size.png)

## 3 · What the economics say

1. **The lowest-cost campus is the one that fills the reactor, for every reactor in both architectures.** Each extra hall cuts all-in cost **$18–46/MWh (8–13 %)** in A.
   - The reason is that reactor capital is fixed. It is ~75 % of the cost, so adding halls spreads it over more MWh.
   - **The marginal hall's power costs $20–44/MWh in A.** That is below grid supply at market ($47–94). So the reactor's headroom is the cheapest power the campus can buy.
   - Islanded, the marginal hall costs $170–192/MWh for the single-unit reactors. For NuScale it is $23/MWh up to 8 halls and $238/MWh above, where refuelling starts shedding whole halls. Even $238 is far below the $900–4,250/MWh a GPU MWh is worth (D-3).

2. **Lowest-cost size per reactor:**

   | Reactor | A, grid-parallel | B, islanded |
   |---|---|---|
   | NuScale | **10 halls (101 %)**, $206 mid — but 9 halls ($226) is the defensible point | 9–10 halls, flat ($252 / $251) |
   | BWRX-300 | **10 halls (104 %)**, $225 | 10 halls, $373 |
   | Natrium | **11 halls (100 %)**, $221 | 11 halls, $368 |

   **Why 9 halls is the defensible NuScale point, not 10:**
   - 10 halls sits above the rating, and G2 found it passes only just: UFLS margin is 33 mHz on the training surge (84 mHz at 9 halls).
   - In the G3 catalogue, NuScale's training-surge score falls from 73 to 60 at 10 halls.
   - 9 halls (91 %) gives up $20/MWh and keeps the margin.
   - **Policy choice for Nathan, not a model output.**

3. **G2's storage alone is worth $12/MWh to NuScale.**
   - At 8 halls the record storage (275 MW + 42.5 MW flywheel + ~475 MWh, **$206 M**) falls to G2's 50 MW / 100 MWh (**$44 M**).
   - All-in A, ERCOT goes **264 → 252 $/MWh**, about **$24 M/yr**.
   - BWRX-300's storage barely moves (275 MW either way). Natrium's falls to 200 MW and saves ~$4/MWh.

4. **Sized to the reactor, NuScale is the cheapest in both architectures.** (Before the 14 Oct audit this read "NuScale and BWRX-300 tie in A"; the tie came from BWRX-300's low capital cost leaving out its site systems.)
   - In A: **$206 vs $225** at ~100 % of rating.
   - Islanded: **$251 vs $373**: BWRX-300's 465 dark hours a year against NuScale's 25.6.
   - With the dynamics (G3: BWRX-300 trips UFLS on the training surge at 10 halls, and now needs a 325 MW former against NuScale's 50), **NuScale stays the recommendation, on cost as well as dynamics.**

5. **Filling the reactor narrows the gap to the alternatives but does not close it.**
   - Best case A, ERCOT is $190–227/MWh (NuScale, 10 halls), against **$88–144** for grid plus a nuclear PPA.
   - That is still **1.3–2.6×**, down from 1.7–3.3× at 8 halls with the record storage.
   - D2's conclusion stands: the commercial claim cannot be "cheapest power".

## 4 · The answer to Track D's open headroom decision

Track D left this open: "load-follow, or grow the campus?" G-8 settled the operating mode (load-follow). Track G answers the sizing half with numbers:

- **Grow the campus toward the reactor's rating.** The headroom is worth $20–44/MWh of marginal power in A, the cheapest on the site.
- At 8 halls the unused NuScale headroom (58 MW) cost $77–88 M/yr (D0-d). At 9 halls the campus uses about 27 MW more of it on average (31 MW at peak) and all-in cost falls **$26/MWh**.
- **Recommended, pending Nathan:**
  - NuScale **9 halls / 281 MW**, with a 50 MW inverter and 100 MWh;
  - BWRX-300 9–10 halls with a 325 MW inverter (300 before the audit re-run);
  - Natrium 11 halls with a 175 MW inverter.

  The 250 MW results of record stay as they are (G-1). This is a recommendation for the design, not a change to the record.

## 5 · Caveats

- **The campus is priced linearly** (facility $/MW IT). Real costs step by hall and substation bank; the error is the same at every size, so the shape holds.
- **The 0.5 C floor sets battery MWh.** A higher-C product would cut BWRX-300 / Natrium storage cost further. NuScale is already at $44 M.
- **No gas backup is priced in B.** F1's gas option applies unchanged: dark hours are set by the reactor, not by the campus size.
- **The above-rating points rely on the storage or tie carrying the peak** (G2, before the trip). Their economics assume the reactor's average output stays below the rating, which holds at load factor ≤ 0.95.

## 6 · Files

- `g4_economics.py` — the model wrapper, using `trackd_model.py` unmodified.
- `g4_results.json` — every point, every range, plus the anchor.
- `g4_plot.py` → `g4_cost_vs_size.png`.
- All in `Track G/`. Running them takes about 6 s.
