# D0-c — Can the post-scram shed land within 20 ms? (1 Oct 2026)

**Gate item D0-c (Q9).** Research: `research/D0c_shed_mechanism_research.md`, with 27 mechanisms tabled, each with a source URL, date and provenance. Pricing: `trackd_model.py` (D3).

## Answer

**Achievable on paper with equipment you can buy today, but unproven. The margin is somewhere between about 14 ms and zero.** The terms that decide it are not published by any vendor. The time budget below counts from t = 0, the reactor trip signal.

| Term | Best | Worst | Basis |
|---|---:|---:|---|
| Reactor protection output → transfer-trip relay input | 2 ms | 5 ms | `assumed`: no reactor-protection interface timing is published |
| Relay logic (fixed shed table, nothing computed) | 1 ms | 4 ms | 2 ms logic cycle `sourced` (SEL POWERMAX); range `assumed` |
| IEC 61850 GOOSE Type 1A message | 3 ms | 5 ms | ≤ 3 ms class `sourced`; ≤ 5 ms measured relay-to-relay `sourced` (SEL) |
| Row I/O output → breaker trip input | 0.1 ms | 5 ms | relay contact < 5 ms `sourced`; solid-state output `assumed` |
| Solid-state breaker command latency | 0.1 ms | 1 ms | `assumed`: ABB publishes no remote-open time |
| Solid-state breaker interruption | 0.025 ms | 0.05 ms | `sourced`: ABB SACE Infinitus, 1000 VDC / 2.5 kA, < 25 µs |
| **Total** | **≈ 6 ms** | **≈ 20 ms** | `derived` |

**Making the worst case comfortable.** Replace the electromechanical contact with a solid-state output, or send GOOSE straight into the breaker controller. The worst case then drops to about 15 ms, a 5 ms margin.

## What the research ruled out

- **Medium-voltage breakers.** 45 ms to open and 60 ms total break (ABB VD4 36 kV) uses the whole budget three times over before any signal time is added. No commercial MV solid-state breaker exists.
- **Commercial fast load-shed controllers** (GE Vernova PowerNode < 15 ms, ABB PML630 ≤ 20 ms, SEL ICLT < 20 ms). These are times to *issue* the command, so they use the whole budget before anything opens. They are only usable with their detection stage bypassed by a pre-armed trip, which is what the path above does.
- **Software GPU power capping.** NVIDIA's own power service works on a 1 s compliance window, and says outright that it does not establish a 50 ms result. It is 2–3 orders of magnitude too slow.
- **"Power-shelf disable."** No fast, documented external input exists:
  - The OCP ORv3 PSKILL pin is a hot-swap pin.
  - The shelf's emergency shutdown is a network command scheduled by Unix time.
  - NVIDIA documents a power-brake chain between GB200 shelves but publishes no timing.
  - GB200/GB300 power smoothing (a power floor up to 90 % of TDP, plus ramp-down limits) is designed to *prevent* fast power drops.

## What this changes in the project

1. **D-2 needs one amendment (proposed, Nathan's call).** The shed must be **solid-state**, but it does not have to be **at the rack**.
   - A solid-state breaker on each 800 VDC (or 415 VAC) row feed removes 100 % of the load.
   - It needs about **60–90 devices** instead of ~1,400 racks (`derived`: about 2 MW per 2.5 kA device at 800 VDC).
   - Mechanical breakers stay as the backup layer.
2. **Scope correction.** The 20 ms shed removes the GPU load *above* the 58.7 MW checkpoint, about **152.7 MW** (211.4 − 58.7), not "25 MW blocks". 25 MW is one hall, which is the size of one under-frequency (UFLS) stage. The gate text is corrected in Rev C.
3. **What latency is worth.** Track C measured that each 20 ms of extra latency costs about 140 MW of inverter, so **each millisecond is worth about $1.2–2.7 M of inverter** (`derived`, D3; mid $2.0 M). The shed system itself is a **$2–18 M placeholder**, `assumed` until vendor quotes arrive. At those prices, buying milliseconds is cheap compared with buying inverter.
4. **New risks to carry.**
   - The converter input-current lag is unmeasured: how fast rack power actually falls after the command. Cutting upstream with the solid-state breaker avoids it; any throttle-based path inherits it.
   - A load rejection of more than 100 MW in microseconds needs its own overvoltage check on the inverter. C2.3 only studied a 33 ms step.
   - A spurious trip would shed more than 100 MW at once, so the trip signal needs redundant GOOSE (PRP) and 2-of-3 voting.
   - Taking a signal out of the reactor protection system needs qualified safety-to-non-safety isolation.
   - **Shed blocks must line up with NVL72 and job boundaries,** so that no rack writing the checkpoint sits on a shed feeder.

## Status

**Achievable, unproven, margin 0–14 ms.** D0-c closes as a *finding*, and the requirement stays open until two things are measured:

1. **Vendor answers (RFIs).** Remote-open latency of the ABB Infinitus breaker. NVIDIA/OEM power-brake input timing, and the current response that follows. Trip-output timing from the reactor protection vendor.
2. **A hardware-in-the-loop bench test.** Contact input → GOOSE → solid-state breaker opening, time-stamped end to end.

**Portfolio deliverable:** a sourced time budget like this one, with a named weakest term and a bench test that would close it, is how protection engineers argue feasibility in a design review.
