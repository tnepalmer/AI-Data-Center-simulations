# A3.2 — Does the A2 Architecture Survive 5× Density?

**Track A · 2026-09-11 · post-gate · closes Track A's last budgeted item**

5× the reference rack is **710 kW nominal, 775 kW peak**. NVIDIA has shown
600 kW and 1 MW rack targets, so this is a roadmap question rather than a
thought experiment.

**Answer: 11 of 13 A2 decisions survive unchanged. Both failures are at or
below the rack connection, and the first one to bind is thermal.**

---

## 1 · The rule that decides every row

> **Anything A2 defined in MW survives. Anything defined in racks does not.**

That is not a coincidence of this design — it is a consequence of holding the
campus at 199.9 MW IT. The electrical architecture is a hierarchy of power
blocks: a 24.99 MW hall, a 3000 kVA unit substation, a ~1.3 MW pod. Density
changes how many racks sit inside each block; it does not change the block.

| Element | Today | At 5× |
|---|---:|---:|
| Halls per campus | 8 | **8** |
| Racks per 24.99 MW hall | 176 | 35 |
| Racks per 3000 kVA substation | 16 | 3.5 |
| Racks per in-row CDU | 8 | **1.7** |
| Racks per 2000 A busway run | 8 | **1.7** |
| Rack whip current, peak ×1.25 | 233 A | **1,165 A** |

## 2 · Decision by decision

| A2 decision | At 5× | Why |
|---|---|---|
| **A2.1-a** 34.5 kV distribution | **Survives** | Fault duty is source-driven — the SMR and the grid tie. Density does not move it, so the 86 kA / 63 kA argument that decided 34.5 kV is unaffected |
| **A2.2** 3000 kVA unit substation | **Survives** | Defined in kVA. Serves ~3 racks instead of 16, same MW |
| **A2.2** one substation per 2 pods | **Survives** | The pod stays ~1.3 MW, so 2 pods stays ~2.6 MW |
| **A2.3** LV fault duty 58.7 kA | **Survives\*** | \*Only while the 3000 kVA block is kept. Consolidating to larger transformers to keep rack counts up would raise LV duty — and A2.7 already records only **4 % AIC margin** |
| **A2.4-a** 480 VAC LV plane | **Survives to ~170 kW/rack** | Then the *whip*, not the plane, is what fails. Raising the plane is not the fix |
| **A2.4-b** no UPS, ride-through only | **Survives** | A topology choice, independent of density |
| **A2.5** 2 × 2000 A busway per substation | **Survives as a 1.33 MW cap** | The cap is real and density-invariant; racks per run falls 8 → 2 |
| **A2.5** 250 kcmil rack whip | **BREAKS at 170 kW/rack** | At 5× it needs ~1,165 A — a bolted busbar, not a whip |
| **A1.2** 8-rack pod on a 1.3 MW CDU | **BREAKS at 162 kW/rack** | **The binding constraint, and it is thermal** |
| **A2.6** device 27 / 49 / 81 settings | **Survives** | All per-device or per-cent-of-load. None is per-rack |
| **A2.9-a** secondary frequency restoration | **Survives** | A control decision on the SMR speed reference |
| **A2.10-a** constant-power load model | **Survives** | A load-*class* property. Denser GPUs are still power electronics |
| **A1.2** 24.99 MW hall = one UFLS block | **Survives** | Defined in MW; 176 racks becomes 35 |

**The protection scheme survives entirely**, which is worth stating plainly
because it is the part a reviewer would most expect to break. Device 81 sheds a
percentage of load, device 49 is a thermal replica of a transformer that has not
changed, and device 27 watches a bus voltage. None of them knows what a rack is.

## 3 · What actually breaks, and the order it breaks in

**162 kW/rack — the CDU.** An 8-rack pod exceeds a 1.3 MW in-row CDU. The fix is
fewer racks per CDU, or in-rack CDUs, and it is a mechanical decision.

**170 kW/rack — the rack whip.** 250 kcmil Cu on NEC 310.16 runs out. Parallel
conductors buy roughly 2×; past ~400 kW/rack the connection is a busbar.

**Past ~600 kW/rack — the rack stops being pluggable.** A bolted busbar at
~1,000 A is not a connection a technician makes during a rack swap. That changes
commissioning, maintenance and the failure-isolation story, and **none of those
are electrical-engineering problems.** This is the point in the study where the
project should say plainly that it needs a **mechanical/thermal engineer and a
data-centre construction specialist**, not more power-systems analysis.

## 4 · The second-order cost: racks are lumpy

| kW/rack | Racks/pod | Pod MW | CDU capacity used |
|---:|---:|---:|---:|
| 142 | 8 | 1.136 | **95 %** |
| 200 | 5 | 1.000 | 84 % |
| 300 | 3 | 0.900 | 76 % |
| 400 | 2 | 0.800 | 67 % |
| 600 | 1 | 0.600 | **50 %** |
| 1000 | 1 | 1.000 | 84 % |

At the reference density the 8-rack pod fills **95 %** of its CDU — the design is
well matched, and that is a point in A1.2's favour that nobody had measured.
Above it, **quantisation strands capacity**: at 600 kW/rack a 1.3 MW CDU serves
one rack and half the plant is bought and not used.

> **Higher density does not automatically improve plant utilisation.** It
> improves it only where rack power divides cleanly into the 1.3 MW block. That
> is a CAPEX argument Track D can use, and it runs against the usual
> "density is always cheaper" intuition.

## 5 · The recommendation

**Do not design past ~160 kW/rack on this architecture.** The campus is at 95 %
of its binding constraint today, and the constraint is a catalogue CDU.

If a future generation forces higher density, the change is **not** an electrical
redesign. It is:

1. **In-rack CDUs** instead of in-row — the first and largest change.
2. **Busbar rack connections** instead of whips, above ~400 kW/rack.
3. **Re-mapping racks per block** — the blocks themselves are fine.

And it should be entered as a **design decision with a trigger**, not discovered:
*if the selected rack platform exceeds 162 kW peak, the pod and CDU architecture
is reopened.* GB200 → GB300 was +10 kW nominal. One more step of that size clears
the limit.

## 6 · What this does not cover

* **No dynamic re-run.** Density moves the inertia-less load fraction and
  cold-load pickup; neither is modelled here.
* **The peak factor is held at 1.09** with no basis for assuming it holds at
  700 kW/rack. If it grows, every breakpoint moves down.
* **Fault withstand is not checked**, only ampacity — A2.5 records the same gap.
* **Floor loading, seismic, and coolant distribution pressure** at 700 kW/rack
  are outside this project's competence and are named rather than estimated.

## References

* `a3_density_scaling.py` · `A3_model_output.txt`
* `A3_1_density_scaling.md` — the tier-ratio half
* `A2_2_unit_substation.md`, `A2_5_busway_ampacity.md`, `A2_4_ups_topology.md`
* `A1_1_A1_2_rack_and_campus.md` — the pod and hall definitions
