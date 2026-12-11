# v11 Physics & Dashboard Review

Reviewed: `andes_v11.py`, `cooling_model.py`, `run_v11_native_batch.py`, `run_v11_full_dashboard.py`, sprint summaries, `dashboard_v11.html` (189-run batch), `batch_v11_7scenarios.csv`. Claims below were verified against the ANDES 1.10.1 source code (the version your environment installs) and against your own CSV outputs.

---

## Part 1 — Physics validity concerns, ranked by severity

### 1. CRITICAL: The ESD1 BESS and TES almost certainly inject zero active power during under-frequency events

This is the big one, and it invalidates the central storyline of Sprints 2–3a.

In ANDES, `ESD1` inherits its frequency response from `PVD1`. The actual implementation (`andes/models/distributed/pvd1.py`):

```python
self.Fdev = Algeb(v_str='fn - fHz', unit='Hz')          # +0.6 Hz when f = 59.4
self.DB = DeadBand1(u=self.Fdev, center=0.0,
                    lower=self.fdbd, upper=999.0, gain=self.ddn)
```

`DeadBand1` outputs zero **inside** the band `[fdbd, 999]`. Under-frequency makes `Fdev` *positive* (e.g. +0.6 Hz at 59.4 Hz), which is inside `[-0.0006, 999]` — so the droop output is **zero for every under-frequency event in the project**. The `ddn` parameter in ANDES's PVD1 is the WECC *down-regulation* gain: it curtails output during **over**-frequency only. Since your devices initialize at `pref0 = 0` (the attached PV has `p0=0`) and the output limiter is `[0, pmx]`, over-frequency curtailment can't go below zero either. Net: **the BESS and TES are electrically inert on the P axis in every scenario.** (Note the dashboard's "Honest limitations" has this exactly backwards — it claims ESD1 "injects when frequency is below the deadband but doesn't absorb during over-frequency.")

Your own data confirms it:

- In `batch_v11_7scenarios.csv`, sweeping slow BESS 100→200 MW changes the S7 nadir by **0.000–0.001 Hz** (e.g. Natrium 59.402 / 59.402 / 59.402). Tripling a 100 MW frequency-response asset and seeing zero change is not physically possible if the asset is responding.
- Sprint 3a's droop sweep (ddn = 25→100, settled frequency frozen at 59.157 Hz) was interpreted as "bridge-capacity-limited." The simpler explanation: changing the gain of a controller that never activates does nothing.

**Where the "bridge" power actually came from: the SCRAMed reactor itself** (see #2).

Additionally, even if the droop did fire, the ESD1 frequency ride-through defaults were never overridden: `ft0 = 59.5 Hz`. ANDES linearly derates DER output to **zero below 59.5 Hz** — precisely when you need the bridge. IEEE 1547-2018 Cat III requires ride-through to far lower frequencies; the trip setpoints quoted in SPRINT2_SUMMARY (59.5/59.7/60.3/60.5) are legacy 1547-2003-style values and were never actually set in the code anyway.

**Fix:** Use a model with genuine under-frequency response — WECC `REGCA1` + `REEC` + `REPCA` (which has true bidirectional primary frequency response), or grid-forming `REGF1` for islanded operation. At minimum, extract and plot `ESD1.Ipout` / `Psum` time series in every run to prove the device is doing what the narrative says. A 5-minute falsification test: run S7 with `ddn=0` vs `ddn=50` — I predict identical traces.

### 2. CRITICAL: The "realistic SCRAM" leaves the governor in service, so the scrammed reactor re-dispatches itself

`_apply_scram_v11` lowers `TGOV1.wref0` so that steady-state output → 30% **at ω = 1.0**. But TGOV1's droop law is `P = pref0 + (wref0 − ω)/R`, and the governor stays fully responsive. When the island settles below 60 Hz, the frequency error commands the "scrammed" turbine to re-open:

For Natrium S7 (pref0 = 0.5 pu, R = 0.045, wref_target = 0.98425), at the observed settled ω ≈ 0.9897:

```
P = 0.5 + (0.98425 − 0.9897)/0.045 = 0.379 pu = 190 MW
```

That is **76% of pre-event load** from a reactor that is supposed to be at 30% stored-steam power — control rods don't care about grid frequency. The post-SCRAM system survives because the SCRAM effectively un-does itself, not because the bridge works.

The cross-check is damning: the settled frequency predicted by pure governor droop arithmetic (load 190 MW after the 60 MW GPU shed) reproduces your CSV nadirs almost exactly:

| SMR | R | Droop-equation settle | CSV worst nadir |
|---|---|---|---|
| NuScale | 0.040 | 59.45 Hz | 59.48 Hz |
| Natrium | 0.045 | 59.38 Hz | 59.39–59.40 Hz |
| BWRX-300 | 0.050 | 59.31 Hz | 58.80–59.13 Hz (transient undershoot, slowest T3) |

**The entire S7 ranking — including "NuScale wins" — is just the ordering of the three R values.** It contains no information about TES, BESS sizing, or SMR design beyond the droop constant you assigned each one.

**Fix:** At SCRAM time, `Alter` the governor's `VMAX` down to the decay/stored-steam fraction (caps mechanical power regardless of frequency), ideally with a scheduled two-stage decay. Then the bridge resources have to actually carry the deficit, and the UFLS question becomes real again.

### 3. HIGH: Natrium's synthetic inertia (`kw=0.3`) is silently discarded

ANDES's `GENROU` (and stock `GENCLS`) has **no `kw` parameter** — I grepped the 1.10.1 source; it does not exist. `ModelData.add()` drops unknown kwargs with a `logger.warning("unused data ...")`, and your batch scripts call `logging.disable(logging.CRITICAL)`, so the warning is invisible. The Sprint 1 summary's claim that "GENROU exposes the same kw parameter... no fudge needed" is wrong, and it contradicts the module docstring (which says kw was folded into D — also not done; D=2.0 for all machines). Natrium has been simulated without its claimed virtual-inertia feature since v11 began — and possibly since v10.

### 4. HIGH: Machine MVA base inflates inertia and governor capability by ~45–60%

`GENROU Sn = 500 MVA` for every SMR, but H (M = 2H) values are reactor-machine-base numbers (H = 5.2–6.0 s for 300–345 MW units). ANDES converts inertia on `Sn`, so effective system inertia is overstated by 500/345 ≈ 1.45× (Natrium) to 500/308 ≈ 1.6× (NuScale). This systematically suppresses ROCOF and nadir in every run. Same problem on the governor: `TGOV1 VMAX = 1.10` on a 500 MVA base allows **550 MW of mechanical power from a 308–345 MW reactor**, and R on the wrong base makes the governor ~1.5× stiffer than the per-unit value implies. Set `Sn` to each machine's actual MVA rating.

### 5. HIGH: TDS failures go undetected and corrupt rows are scored as real results

`run_tds` never checks `ss.exit_code` / TDS convergence. In `batch_v11_7scenarios.csv`, **8 of 9 Natrium S7 rows have `v_min_pu = 0.0` or `-0.0`** — a dead giveaway of a diverged/failed run or extraction misalignment, not a physical voltage. Those rows zero the VQ category (score 65.4, DEGRADED), while the single run that extracted properly (100/100, v_min = 0.969) scored 85.4 PASS. So "Natrium 100/100 ranks #10, all other Natrium combos DEGRADED" — visible in the dashboard heatmap — is **entirely a data-corruption artifact**, not a sizing insight. Add a convergence check and reject/flag any run with v_min < 0.5 pu.

### 6. MEDIUM: Droop sizing arithmetic in the comments is dimensionally wrong

The right-sizing comment claims "50 · 0.0077 · 500 MVA · 2 devices ≈ 385 MW." In ANDES, `Pdrp = ddn × Fdev` with **Fdev in Hz**, not pu, and output capped at `pmx` (0.30 + 0.15 pu = 225 MW total). ddn=50 would be 50 pu/Hz ≈ 25,000 MW/Hz on system base — not "2% droop." Similarly `fdbd = −0.0006` was intended as ±0.036 Hz in pu, but the ANDES parameter is in Hz (default −0.017), so the coded deadband is 0.6 mHz — 60× too tight. Moot today (see #1), but it means the "150/75 MW @ 2% droop" recommendation was derived from a calculation whose units don't close.

### 7. MEDIUM: TES modeled as a 20 ms inverter

The Natrium TES discharges through a steam cycle. Modeling it as an `ESD1` with WECC inverter time constants (`tip` ≈ 20 ms) gives it response speed ~100–1000× faster than a salt-loop + turbine path physically allows. Sprint 3a's headline "ROCOF reduced 74%" leans on this instantaneous response (to the extent the device responds at all — see #1). A second TGOV1-equipped machine, or at least a multi-second lag block, would be defensible. (Also: SPRINT3 says 4% droop, `ddn=25`; the code ships `TES_DROOP_DDN = 50.0` "2%". Docs and code disagree.)

### 8. MEDIUM: Cooling model initial condition is far from equilibrium, and the heat split is double-counted

At nominal S7 conditions: GPU heat in = 0.95 × 160 = 152 MW; chiller removal = 4.5 × 60 = **270 MW**. The loop is over-cooled by 118 MW at steady state — coolant would crash toward freezing at ~0.08 K/s, which is why every trajectory only "works" because the chiller is perturbed at t=10 s. The root cause: the full 61 MW cooling-plant electrical load (pumps, fans, CRAH, chillers) is fed into the COP as if it were all compressor power. Realistic compressor share for 152 MW of heat at COP 4.5 is ~34 MW. Calibrate the split so dT/dt ≈ 0 pre-event; throttle timing results will change.

Two smaller points: thermodynamically ~100% of GPU electrical power becomes heat in the loop (the "5% efficiency" framing undercounts heat — compute isn't an energy sink); and the C_th comment ("5 K in ~30 s") implies ~910 MJ/K, not the coded 1420 MJ/K.

### 9. LOWER severity, worth noting

- **Reconnection at t=50 s has no synchronism check.** Re-closing onto a 59.1–59.4 Hz island with arbitrary phase angle is a serious real event; the model treats it as a benign line toggle.
- **UFLS is detection-only.** Crossing 59.3 Hz sets a flag but sheds no load, so post-trip trajectories aren't what a real system would do.
- **No transformers.** Nine buses all at 110 kV; the "800 VDC GPU bus" and "13.8 kV ESS bus" exist only in labels. Transformer impedances dominate real voltage behavior in a campus microgrid.
- **NuScale aggregation.** VOYGR-4 is four independent 77 MW turbine-generators. Aggregating into one 308 MW machine erases its real differentiator (a SCRAM takes out 25% of plant, not 100%) — ironic given NuScale "wins" the ranking for unrelated reasons.
- **No PSS** with SEXS K=50; fine at this network scale, but undamped local modes are unchecked.
- **Loads are constant-PQ** — no induction-motor dynamics in the cooling plant (motor stall during voltage dips is a classic data-center failure path).
- **DECAY_HEAT_FRACTION=0.30 constant** over 70 s — acknowledged in your comments; fine once #2 is fixed, but consider the two-stage decay you already describe.

### What's right

For balance: GENROU + SEXS is a genuine and correctly-wired upgrade — the Sprint 1 S2 voltage result (AVR holding 0.97–0.99 pu in island vs 0.92 sagging without) is real physics and the strongest defensible result in the project. The single continuous TDS replacing v10's stitched per-step runs is methodologically correct. Killing the open-loop 195 MW shunt injections was the right instinct (the 68 Hz artifact was real). Parameter traceability and the "honest limitations" panel are better practice than most senior-design work.

---

## Part 2 — Dashboard analysis (dashboard_v11.html, 189-run batch)

**Headline stats are padded.** "91% pass, 0 fail" rests on 5 of 7 scenarios (S1, S3–S6) being no-disturbance steady-state TDS runs that score ~100 by construction. Only S2 and S7 test anything. Notably, **S4 "Black Start" is scored as a steady-state run at the post-start operating point — a black start is never simulated**, and with grid-following-only inverters and no grid-forming source, the modeled system *cannot* black start. That cell should not be green.

**The BESS sizing heatmap is a placebo.** The slow axis (100/150/200 MW) produces literally identical scores in every row; the fast axis moves nadir by 1–11 mHz (NuScale/Natrium) — consistent with #1 above (the only live pathway is Q-V droop voltage support, plus dispatch-side scoring). All nine NuScale combos tie at 97.6, so "Top combo: NuScale 100/100" is an arbitrary tie-break presented as a finding. The stated purpose of the sweep — "tells you the minimum sizing that clears UFLS S1" — is not supported by its own data.

**The Natrium column is corrupted** (see #5): every Natrium S7 DEGRADED cell is a v_min=0 extraction artifact. The dashboard's narrative ("Natrium sits ~1–2 pts behind") happens to be built on the one uncorrupted run.

**Scoring construction:** TC and EE are hardcoded to 15/15 in the native batch ("N/A"), gifting 30/100 points to every run and compressing the score range upward. The PASS threshold (≥75) plus the 30 free points means a run can lose nearly all frequency and voltage credit and still read DEGRADED rather than FAIL.

**BWRX-300 margin claims:** worst nadir 58.80 Hz with 0.09–0.2 Hz UFLS margins elsewhere — given that inertia is overstated ~1.5× (#4) and the SCRAMed reactor is self-rescuing (#2), these margins are not just uncertain, they're likely sign-flipped: a corrected model would probably show **all three SMRs tripping UFLS S1 on S7** without real bridge capacity. That is actually the more interesting (and publishable) engineering finding.

**The 567-run full dashboard** (`dashboard_v11_full.html`) inherits a deeper version of the same issue: `andes_frequency_pass()` takes no ESS sizing arguments at all — every ESS combo's frequency/voltage trace comes from the identical module-constant configuration, with only dispatch-side metrics differing across the 9 "real manufacturer" ESS options. Also, the canned S7 TDS puts the SCRAM at t=10 s regardless of where the scenario timeline places it, so event timing on the minutes-scale plots doesn't correspond to the scenario definition.

**The recommendation panel** ("150 MW/150 MWh slow + 75 MW/7.5 MWh fast, 2% droop, total 225 MW/157.5 MWh") should be treated as unsupported until #1, #2, and #4 are fixed: it was derived from a droop calculation with broken units, validated by a sweep that shows sizing doesn't matter, on a disturbance the reactor cancels itself.

---

## Part 3 — What you might have missed (project-level gaps)

1. **Grid-forming source for the island.** Everything in the island is grid-following except the SMR's synchronous machine. If the SMR trips fully (not the 30%-partial event), nothing forms the grid: total blackout regardless of stored MWh. A grid-forming inverter on the slow BESS (`REGF1`) is the standard answer and would also make S4 honest. This is arguably the single most important design question for an SMR data-center microgrid and it's currently unexamined.
2. **Fault scenarios.** No short circuits anywhere. The AVR/exciter you built in Sprint 1 earns its keep during faults and motor-start dips; a 3φ fault on the MV bus with breaker clearing would exercise GENROU+SEXS far harder than islanding does, and would test BESS ride-through (vt0=0.88 default) meaningfully.
3. **N-1 on the bridge itself.** Every scenario assumes BESS/TES are available. A SCRAM coincident with the fast BESS offline (maintenance, fire suppression trip) is the design-basis case a review committee will ask about.
4. **Protection coordination.** UFLS, V_TRIP, and 1547 trip curves are referenced but no relay actually operates in-loop; protection misoperation is the dominant real-world failure mode in microgrid islanding events.
5. **Reconnect synchronization** (angle/frequency/voltage windows per IEEE 1547 §4.10 / C37.118-class sync-check).
6. **Model validation anchor.** Nothing is benchmarked against an external reference (e.g., published NuScale FSAR load-rejection traces, EPRI/NREL microgrid studies, or even ANDES's own Kundur 2-area cases). One validated reference case would convert "the simulator runs" into "the simulator is right."
7. **Economics** — you flagged it; LCOE per nadir-Hz-of-margin is the natural framing given the sizing study.
8. **Reactor-side thermal limits on TES dispatch** — Natrium's TES discharge post-SCRAM interacts with secondary-loop temperature; the 1000 MWh figure is the *electric* equivalent only if the turbine is still available post-trip.
9. **A falsification habit.** Each sprint validated by comparing "new model vs old model" and reading the delta as improvement. None ran a null test (e.g., ddn=0 vs ddn=50; kw=0 vs kw=0.3). Two of this review's critical findings (#1, #3) would have been caught immediately by a null test that shows the knob does nothing.

## Suggested fix order

1. Cap `TGOV1.VMAX` at SCRAM (makes the deficit real) — 1-line Alter.
2. Verify/replace ESD1 frequency response (plot device P output; move to REGCA/REEC or REGF1).
3. Correct `Sn` bases on GENROU/TGOV1.
4. Add TDS convergence checks; purge v_min=0 rows and regenerate the dashboard.
5. Re-run the sizing sweep — expect UFLS results to get much worse and the BESS sizing to finally matter, which is the result worth presenting.
