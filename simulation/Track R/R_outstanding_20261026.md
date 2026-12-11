# Track R — outstanding items, 26 Oct 2026

Published physics is unchanged: fingerprint **aee83053b6**, stores `full/runs*`. Everything below is either a single-case sensitivity run on that physics, which has **not** been adopted, or a change to the tooling and suite that does not affect the physics.

## Results

| Item | Result | Bears on |
|---|---|---|
| R-1b Natrium hot turbine restart (grid-forming combination 92, 8 halls, S7a) — **WITHDRAWN 26 Oct: no published restart time; not part of the project** | 30 min: 62.8 A / 57.3 B; 60 min: 58.2 / 52.6 (DEGRADED); 90 min: 5.4 / 0.0 (FAIL); published (held off until the 155-min resync): 2.5 FAIL. The threshold lies between 60 and 90 min. A generic large steam turbine hot start reaches full load in about 30 min (SoftInWay). No Natrium-specific figure is published. | C3, C4; open question R-1b |
| Exciter sensitivity (SEXS TA/TB 0.08 → 1) | All seven exciter-sensitive collapse cases hold: h10 c5/c9 S7a 72.4/72.7; h11 c1/c10/c14/c18 S7a 63.4/63.8/61.2/62.1; h11 c1 S6 65.0. Earlier: h10 c1 S7a 72.9. | C1; requirement: fast static excitation |
| R-17 AC round-trip efficiency | Megapack 2 XL datasheet: 93.7 % (4 h, 979 kW / 3,916 kWh) and 92.0 % (2 h, 1,927 kW / 3,854 kWh), both including auxiliary and thermal losses. The model's 93.5 % stands. TENER and Naxtra are still unverified. | catalogue |
| R-17 NuScale inertia (H = 6 s assumed) | ×0.6: failing 8-hall cases fall a further 0.08–0.27 Hz; the passing 8-hall S1 cases c20 (59.327 → 59.143) and c24 (59.340 → 59.172) shed; the zero-fail cases h6 c1 S7a (59.348 → 59.245) and h7 c24 S7a (59.313 → 59.216) shed. ×0.8: h6 c1 S7a 59.280 and h7 c24 S7a 59.263 both still shed (UFLS stage 1, 17.8 / 20.8 MW). **The 74 zero-fail designs depend on the unsourced H.** | C3, C10, zero-fail count; new open question R-17b |
| R-14 rack battery pricing (assumed $/kW; IT 217 MW; CRF 0.1327 at 8 %, 12 yr; 1.77 TWh/yr) | Rack BBU $100–250/kW = $22–54 M, +$1.6–4.1/MWh, 0.3–0.6 % of CAPEX. Central Li-ion UPS $400–700/kW = $87–152 M, +$6.5–11.4/MWh, 1.0–1.8 %. The D1 $15–20 M/MW benchmark already includes a conventional UPS. | Track D |
| Rack BBU as the fast layer (217 MW, 5.4 MWh), S1, 8 halls | NuScale 59.384 Hz with no UFLS (supercap 59.234 and flywheel 59.275 both shed); BWRX-300 59.305 Hz with no UFLS (59.137 / 59.195 shed); 0.5 MWh drawn. The BWRX-300 margin is only 5 mHz. | C2, C9, R-14 |
| Conclusion 8 voltage recount (stored traces, runs that hold, nine buses) | Grid-following: worst bus 0.900 pu at 8 halls (GPU bus 0.932, BWRX S6); 0.801 pu across all sizes (GPU bus 0.834, BWRX S6, 10 halls); 6–7 halls ≥ 0.927. Grid-forming single-machine trips: GPU bus 0.554 (BWRX 11 halls S7a); Natrium S7a 0.69–0.81. Maximum 1.086 pu (NuScale 11 halls S7a). This replaces the old 0.966 / "voltage never a concern". | C8, Findings |

## Code (committed to the PC; backups `_backup_pre_R_20261024/*_R3b.py`; md5 verified)

- `smr_bess_sim_v13.py`: env hook `NATRIUM_TURBINE_RESTART_MIN`, default None, so published behaviour is unchanged.
- `andes_v13.py`: `_solver_stop_detail` classifies solver stops as voltage, frequency or numerical; the classification is attached to TDSFailed.
- `v13_full_pipeline.py`:
  - the relay sidecar carries `physics_fp`, `andes_version` and `collapse_detail`;
  - resume refuses a sidecar from other physics;
  - `Q_BAL_LAST` is excluded from the fingerprint.
- `arch_v13.py`: the config guard reports `andes_version`.
- `run_v13_regression.py`:
  - missing evidence now FAILs; override with `REGRESSION_ALLOW_NO_STORE=1`;
  - new `end_to_end_rescore` re-runs (1,S3), (28,S2) and (55,S6) from `full/runs`;
  - new `relay_sidecar_stamped`;
  - 61 checks in total.
- Scripts: `Track R/sensitivity_20261026/` (`r1b_restart.sh`, `bbu_fast_layer.py`, `single_case.py`; env HSCALE, TATB, CAMPUS_HALLS).

## To do

- Suite run on the PC: **61/61**, fingerprint aee83053b6, ANDES 2.0.0. The end-to-end re-score reproduces exactly (83.4, 75.0, 77.8). Its first run left four storage ratings changed; it now restores them (confirmed). R-20 is finished. Map: Rev 93.
- Decisions:
  - R-17b: **decided (26 Oct): option A.** Keep H = 6 s as a stated assumption with the sensitivity published beside it; no re-sweep. Alternatives were a central ~4 s value with a re-sweep, an H range sweep, a minimum-H requirement study, and a vendor request. Revisit if a value below 6 s is sourced or a reviewer requires a central value. Map Rev 94.
  - R-1b: **decided (26 Oct): no restart time modelled** (none is published; a generic steam-turbine figure would be speculation). The turbine stays off for the island as published, and the trial runs are withdrawn.
  - R-17: **decided (26 Oct):** TENER and Naxtra keep their catalogue efficiencies (95 % / 92 %). No AC figure is published, and the effect on scores is negligible.
- R-15 (life safety and siting) and R-16b (unplanned islanding) **closed as out of scope (26 Oct)**; both stated as scope limits on the map (Rev 95).
- R-11 **on the dashboard (26 Oct):** an Operator view card on the campus-size page (both final dashboards), built by `Track G/gen_trackG_dash.py` from `Track R/r_rescore.json`. The ALL_SIZES banner was corrected to the Track R re-sweep. Backups: `Final Products/_pre_R11_20261026/`, `Track G/*_pre_R11.*`.
- R-14 N-1 case: out of scope.
- Still open: git (R-19), deferred until after the senior presentation. Map: Rev 98.

Map: Rev 92.
