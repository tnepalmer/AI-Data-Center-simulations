# D-2-b — Vendor request for rack power-brake latency (13 Oct 2026)

**Decision (Nathan, 13 Oct):** "let's get the latency from a vendor." D-2 (a post-scram shed within 20 ms of the reactor trip signal) stays as worded; the device that delivers it waits on a vendor answer.

## What the published record says (searched 13 Oct)
- **No latency is published** by NVIDIA, the GB200/GB300 NVL72 rack OEMs, or the ORv3 power-shelf vendors. D0-c (1 Oct) reached the same result: software power capping works on a 1 s window, the ORv3 PSKILL pin is a hot-swap pin, and NVIDIA documents a power-brake chain between GB200 shelves with no timing.
- **Depth is published, indirectly.** A hardware power brake cuts clocks rather than removing load:
  - NVIDIA's NVML throttle reason "HW Power Brake Slowdown" is described as cutting core clocks by 2x or more (secondary source: Netdata guide).
  - Graphcore's C600 PCIe card under PWRBRK#: 185 W at 1500 MHz → under 100 W at 550 MHz (vendor doc).
- **Consequence (derived):** even an instant brake removes roughly **half** of each rack's power. Of the 152.7 MW the shed must remove (D0-c), a brake on the non-checkpoint racks would take ~70–80 MW. The rest would come from inverter (about 140 MW per 20 ms of latency, C2.4) or from a breaker on the row feed. GB200/GB300 power smoothing (a power floor up to 90 % of TDP, ramp-down limits) may also hold the floor up — the request asks whether the brake overrides it.

## The request (send to: NVIDIA data-center sales / partner engineering; the rack OEM's sales engineer — Supermicro, HPE, Dell; the power-shelf vendor — Delta, Lite-On, Flex)

Subject: Technical question — GB300 NVL72 power-brake response time (university design study)

> I'm a senior electrical engineering student at Arizona State University working on a design study of a 250 MW AI campus powered by a small modular reactor. When the reactor trips, the design has to remove about 150 MW of GPU load within 20 ms of the trip signal, and I'm trying to find out whether the rack's hardware power brake can do part of that.
>
> I couldn't find these figures in the published documentation. Could you tell me, or point me to someone who can:
> 1. Where the power-brake input enters the GB300 NVL72 rack (compute tray, power shelf, or BMC), and whether it can be driven by an external contact or solid-state output from site protection equipment.
> 2. The time from brake assertion to the start of the power reduction, and to 90 % of the final reduction — typical and worst case.
> 3. How far rack power falls under the brake (as a share of the rack's power before the brake), and whether the power-smoothing floor or ramp-down limits apply while the brake is asserted.
> 4. How fast the AC (or 800 VDC) input current at the power shelf follows, given the shelf's bulk capacitance.
> 5. Whether there is a documented way to take a whole rack or power shelf to zero output quickly, and its latency.
>
> Measured test data would be ideal, and I'm happy to work under an NDA or receive ranges rather than exact figures.
>
> Thank you,
> Nathan Palmer — Arizona State University, ECE senior design (Team 22)

## What the answer decides
- Latency ≤ ~15 ms and depth ≥ ~50 %: the brake handles part of the shed; size the inverter for the remainder (C2.4: ~140 MW per 20 ms).
- No fast path, or depth well under 50 %: the shed needs a breaker path (D0-c's row-feed solid-state breaker, the amendment not adopted 7 Oct) or more inverter.
- Companion questions D0-c already listed (not in this request): ABB SACE Infinitus remote-open latency; the reactor-protection trip-output timing.
