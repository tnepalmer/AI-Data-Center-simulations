# A2.3-d — The most conservative fault-duty basis (13 Oct 2026)

**Question (Nathan, 13 Oct):** "what's the most conservative one? as in worst case scenario." — for the main-transformer impedance / MV bus arrangement against the utility short-circuit level.

**Script:** `Track A/a23d_worst_case.py` → `a23d_worst_case.json`. Same network reduction as `a23d_bus4_aic.py` (copied, not imported); reproduces its 500 MVA row exactly (27.6 / 25.1 / 17.2 kA).

## Worst case = strongest source, every input at its high-current end
- Utility: (a) 15.06 GVA = 63 kA at 138 kV, the top standard rating of the utility's own 138 kV breakers; (b) infinite bus.
- Transformer impedance at −7.5 % (IEEE C57.12.00 tolerance), GSU and main transformers.
- Inverter fleet 300 MW (largest G2/G5 minimum) at 1.5 pu (carried value 1.2 pu).
- X/R = 40 (assumed, large transformers + generator): asymmetry at 2-cycle contact parting expressed as an equivalent symmetrical rating on a standard X/R-17 breaker, ×1.191.

## Bus-4 duty, kA (X/R-equivalent, worst case)
| Arrangement | 500 MVA | 15.06 GVA | infinite bus |
|---|---|---|---|
| 1 × 400 MVA, 8 %Z | 35.4 | 87.2 | 111.3 |
| 1 × 400 MVA, 12 %Z (= 2 × 200 tied) | 32.5 | 66.4 | 78.3 |
| 2 × 200 MVA, 10 %Z, split | 23.8 | 41.9 | 46.7 |
| 2 × 200 MVA, 12 %Z, split | 22.2 | 36.4 | 39.8 |
| 2 × 200 MVA, 15 %Z, split | 20.3 | 30.6 | 32.8 |

## Answer
- **Only a normally-open split bus fits 40 kA (top-tier 38 kV metal-clad) gear in the worst case.** The duty depends only on the per-section main-transformer reactance: **≥ 0.30 pu on 500 MVA** keeps it ≤ 40 kA (12 %Z on 200 MVA, 18 %Z on 300 MVA).
- **Most conservative arrangement: 2 × 200 MVA at 15 %Z, split — 32.8 kA, 18 % margin in 40 kA gear.** (Proposal; adoption is Nathan's.)
- Costs of it: about 4 % voltage drop per section at 8 halls, 5–6 % at 11 halls (inside OLTC range; the grid-forming inverter supports the bus); and no N-1 transformer capacity — one 200 MVA unit cannot carry the whole campus. N-1 needs 2 × 300 MVA at 18–22.5 %Z (22.5 % gives the same 32.8 kA).
- The other side of the bound: the weakest source (islanded) still gives 14.9 kA at the 12 %Z split, so protection pickup is not a problem.
- Not included, stated: induction-motor contribution from the cooling plant (mostly VFD-fed, small); a utility X/R figure (interconnection-study input).

## Decision A2.3-d — adopted (Nathan, 15 Oct 2026)

**Adopted: 2 × 200 MVA 138/34.5 kV main transformers at 15 %Z, normally-open split bus. Worst-case bus-4 duty 32.8 kA (X/R-equivalent), 18 % margin in 40 kA, 38 kV metal-clad switchgear.**

- **Alternatives considered:** 1 × 400 MVA at 8 or 12 %Z (87–111 kA and 66–78 kA worst case — no standard MV gear); 2 × 200 MVA split at 10 or 12 %Z (46.7 / 39.8 kA — over or on the 40 kA line); 2 × 300 MVA at 18–22.5 %Z split (same duty, adds N-1 transformer capacity at higher cost).
- **Reason selected:** the only arrangement that stays inside the top standard MV breaker tier against an infinite utility bus with every input at its high-current end.
- **Requirements it creates:**
  1. **The bus tie is normally open and interlocked** (main-tie-main, two-out-of-three): it may close only with one main incomer open. Tied with both mains in, the duty is 66–78 kA worst case.
  2. **No N-1 transformer capacity.** One 200 MVA unit cannot carry the 237.29 MW campus (~250 MVA at 0.95 pf, ~125 %). Loss of a main transformer takes that section's halls out until it is repaired, or restores them through the tie only up to the survivor's rating. Normal loading per section at 8 halls: 118.6 MW, ~62 % of 200 MVA; at 11 halls ~86 %.
  3. **On-load tap changers** on both units: about 4 % voltage drop per section at 8 halls, 5–6 % at 11.
  4. **The utility short-circuit level and X/R** are interconnection-study inputs to confirm; the design does not depend on them, since it holds against an infinite bus.
- **Revisit if:** transformer N-1 becomes a requirement (move to 2 × 300 MVA at 22.5 %Z — same 32.8 kA), a 50 kA MV breaker tier becomes a procurement option, or the campus grows past 11 halls.
- **Model status:** the ANDES 9-bus still carries the placeholder main-transformer branch (L_MV x = 0.008 pu on 500 MVA). The adopted arrangement is equivalent to x ≈ 0.1875 pu. A2.5-b (`a25b_upstream_z_sens.py`, 7 Oct) ran the closest case, 0.150 pu (2 × 200 at 12 %Z), on 24 grid-forming G5 runs and moved no verdict (≤ 0.6 points, ≤ 20 mHz). The 15 %Z value itself has not been run.
