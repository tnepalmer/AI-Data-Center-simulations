# A5.1-a — Island duration depends on utility availability

**16 September 2026 · Track A · two operating cases selected by Nathan**

**Decision basis resolved; coupled simulation and site restoration requirements remain open.**
Nathan selected: **evaluate both as separate operating cases**. The labels
S7-U and S7-H below are study branches, not additions to the production sweep.

The 115-minute value is **not justified as a restoration requirement** by the
project evidence reviewed or the external sources below. Keep it as an
explicit reference stress-test duration, alongside duration sensitivity.
Do not substitute an equally unsupported five- or ten-minute restoration promise.

## 1. The two cases

| | S7-U: utility unavailable | S7-H: utility healthy |
|---|---|---|
| Event | Largest generating-unit trip while the campus is already islanded | Largest generating-unit trip with a healthy utility connection |
| Grid credit | None until service is actually restored and connection is permitted | If the tie stays closed, imports can cover the deficit, subject to POI capacity. If it has opened, credit starts only after a permitted, synchronized reclose |
| Duration | Exogenous outage assumption; 115 minutes is one sensitivity point | Endogenous to permission, grid quality, synchronization, protection, and breaker action; no measured closure time currently exists |
| Required service | C-P1: checkpoint, shut down safely, then hold the chosen residual tier | Ride through the transfer if isolated; recover supply when permitted. A still-connected healthy tie does not require intentional islanding |
| What it establishes | Conditional endurance and the cost of remaining isolated | The value and conditions of grid backup, rather than a mandatory 115-minute wait |

S7-U compares each plant's largest single generating-unit loss **conditional
on the utility already being unavailable**. It does not establish the probability
of those two conditions occurring together. The generation-granularity comparison
remains useful; annual availability and expected-cost rankings require exposure data.

For matched isolated cases, use one event clock: island established at
**t = -5 s**, reactor trip at **t = 0**, and report the duration **after the trip**.
The five seconds are initialization lead-in, not a derived utility outage duration.
For S7-H with the tie continuously closed, there is no island initialization.

## 2. The existing 115 minutes are not the same clock

The current dispatch definition contains `scram_min=30`, `island_min=35`,
`reconnect_min=150`. Thus it models:

- **115 minutes islanded:** minute 35 to minute 150.
- **120 minutes after the reactor trip:** minute 30 to minute 150.
- Five minutes of grid support after the trip and before islanding.

The ANDES S7 test instead islands at **5 seconds**, trips at **10 seconds**,
and optionally tries a reclose at **50 seconds**. These are separate local
transient windows; they are not a scaling of the dispatch minutes. Their event
ordering is reversed. This must be reconciled before attributing differences
between a short and long island to duration alone.

There are two further reconnection limitations:

1. `v12_full_pipeline._run_andes` calls S7 with `try_reconnect=False` and then
   sets `rb=True`. The production blocked flag means **not evaluated**, not
   that an active synchronizer or sync-check rejected a particular reclose.
2. Dispatch reconnects on its minute-150 schedule without consulting that flag.
   In the standalone reclose probe, any `TDSFailed` triggers the blocked flag;
   there is no explicit voltage/frequency/phase acceptance-and-dwell test there.

Also, the coarse frequency/voltage envelope in `v12_frequency_pass` maps the
local transient near dispatch time zero rather than offsetting it to minute 30.
Its preserved extreme may still be usable as a transient metric, but the trace
cannot establish event chronology or reconnection readiness.

Source locations: `smr_bess_sim_v10.py:2453,2540`,
`andes_v12.py:1054,1086,1092`, `v12_full_pipeline.py:60,239`.

## 3. What the external evidence supports

DOE's SMR resilience study, PDF page 37, ties backup duration
to facility threats and the restoration time associated with those threats.
It does not supply a universal 115-minute requirement. **Inference for this
project:** a site, outage basis, or customer service requirement is needed to
turn a study duration into a design obligation. [DOE resilience study](https://www.energy.gov/documents/small-modular-reactors-adding-resilience-federal-facilities-pdf)

NREL/Sandia's intentional-island guidance, section 4.4, describes restoration of
stable external service followed by synchronization, controller transition,
and reconnection. **A healthy external grid is necessary but does not by itself
prove an open tie is ready to close.** The report discusses distribution
interconnection requirements; it is used for the operational sequence here,
not to impose distribution settings on this project's 138 kV connection.
[NREL/Sandia, December 2022](https://docs.nlr.gov/docs/fy23osti/83301.pdf)

The FERC/NERC restoration study, section on synchronizing coordination,
describes transmission-operator authorization and coordination of island
interconnections. That supports requiring a site operating agreement rather
than deriving permission from elapsed time. It is a practices report, not a
project-specific restoration guarantee. [FERC/NERC restoration report](https://www.ferc.gov/sites/default/files/2020-05/01-29-16-FERC-NERC-Report_0.pdf)

## 4. Duration sensitivity under the chosen safe-shutdown product

Computed by `a51a_duration_study.py` from the phase powers and durations in
`Current V12/c3_enforce.json`, with A1.5/C3 residual hold rates. **These are
analytical campus AC-load energy requirements, not new dynamic simulations or
battery nameplate ratings.** No surviving generation is credited. Applying
the staircase assumes the island survives the initial transfer and the
shutdown sequence can complete.

| Time after trip | Fabric held, MWh | Fabric shed, MWh | Meaning |
|---:|---:|---:|---|
| 5 min | 6.405 | 6.405 | Conditional bridge to an assumed early reclose; shutdown incomplete |
| 15 min | 9.637 | 7.432 | Thermal-decay phase still running |
| **26 min** | **13.157** | **8.257** | Safe-state sequence complete |
| 60 min | 23.583 | 10.353 | Shutdown plus residual hold |
| **115 min** | **40.450** | **13.745** | Reference post-trip stress duration |
| **120 min** | **41.983** | **14.053** | Same elapsed post-trip horizon as the old minute-150 reclose |
| 240 min | 78.783 | 21.453 | Four-hour sensitivity |

The first 26 minutes use 240 s at 90.8 MW, 120 s at 21.1 MW, and 1,200 s at
19.2 MW with the fabric held or 4.5 MW with it shed. Thereafter the rates are
18.4 / 3.7 MW. Partial-phase values use phase-average interpolation, which
does not resolve first-minute dynamics. The C3 transient integral is not added
on top of the staircase: that would count the same interval twice.

After safe shutdown, **each additional hour costs 18.4 MWh held or 3.7 MWh
shed**, before auxiliary-boundary additions. Therefore 115 minutes is relevant
to endurance, but it does not require 115 minutes of reduced GPU training.
The old 316.5 MWh claim describes an earlier generation-replacement scenario
with superseded BWRX output assumptions. It is not this shutdown product's
energy requirement and is not a current storage procurement basis.

**Boundary check — reactor house load.** The C3 staircase is campus load.
The inspected C2.1 builder trips the BWRX generator but does not add a separate
7 MW station-service load. If the same storage must also carry the A5.2-a
house-load assumption, add `P_house × elapsed_hours` separately: at 115 minutes,
**13.417 MWh** for 7 MW, or **9.583–19.167 MWh** over the 5–10 MW band. The
combined 7 MW-boundary totals are **53.867 / 27.162 MWh**. If another system
supplies station service, do not add it here. This allocation remains an
interface assumption; these figures do not certify reactor safety systems.

Energy available for this duty must account for initial SOC, minimum SOC,
discharge efficiency, reserves and aging before comparison with nameplate MWh.
The arithmetic above deliberately stops at required delivered energy.

## 5. What this means for the reactor comparison

- **BWRX-300, grid-following baseline:** shortening an outage measured in
  minutes cannot repair the loss of the island's voltage/frequency source
  at the trip. An already connected healthy utility is a different topology.
- **BWRX-300, proposed grid-forming mitigation:** duration sets the energy
  horizon after the initial power/current/frequency constraints are met.
  C2/C3 results are conditional on their controls, shedding response and load
  boundary; this arithmetic does not revalidate them.
- **NuScale and Natrium:** a later reclose cannot retroactively remove the
  first-seconds islanded response. Their longer-term adequacy can change with
  duration; Natrium also needs a documented TES energy state and power path.
  Existing seven-scenario means cannot quantify the two new operating cases.

**A6.0-a stays open.** Selecting on the conditional islanded contingency is a
service-policy choice. A healthy-utility branch and a conditional islanded
branch should be reported separately before a new overall recommendation.
No revised reactor ranking is asserted here.

## 6. Completion state and implementation handoff

**Done:** two-case scope selected; 115 minutes classified as an assumption;
clocks audited; shutdown-duration accounting reproduced; station-service
boundary made explicit. Results and source fingerprints are saved in
`a51a_duration_study.json`.

**Still required before A5.1-a can be marked fully closed:**

1. Put each operating case on one event sequence shared by dispatch and TDS;
   keep a continuously connected S7-H case separate from a reclose case.
2. Represent grid availability, reclose request, permission, synchronization,
   and actual breaker closure separately. Unknown or untested must remain
   unknown; solver failure must not be relabeled as sync-check rejection.
3. Feed actual closure into dispatch, load restoration, traces and metrics;
   use the corrected effective timestep and event offset. A blocked request
   must leave the grid open and continue accumulating island energy.
4. Verify paired cases using the same load, reactor and storage assumptions:
   U with no grid credit; H with continuous connection; H isolated with a
   successful reclose; and H with a request blocked. Report failure timing,
   delivered/unserved energy, and actual closure separately from request time.
5. Establish site/operator restoration and import constraints if a guaranteed
   duration or earliest reclose is to be claimed. Until then, show conditional
   sensitivities and leave actual closure time unspecified.

These are consequences of the chosen comparison, not permission to declare
an unsynchronized reclose successful. The present study does not change the
production scenario, cached dynamics, saved runs, frozen load inputs, or rankings.
ANDES and pandapower are absent from the inspected local runtime; the new
standard-library energy study ran successfully without them.

## Reproduce

Run `python a51a_duration_study.py` from this folder (Python 3, standard library
only). It checks the zero-duration boundary and both 26-minute totals against
the stored C3 output, then writes the sensitivity and saved-run audit to JSON.

The loose `Current V12/full/runs` S7 records have a pre-trip GPU mean of
160.637 MW, the earlier profile rather than the current 211.4 MW declaration.
Their timeline audit is useful, but they must not be silently treated as a
current-model duration sweep or used to recompute a new reactor recommendation.
