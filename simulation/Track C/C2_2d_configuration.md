# C2.2-d: Two Parallel Formers Work — C1's Configuration Result Was the Per-Unit Base Again

**Track C · 2026-09-12 · C2.2 step 4 · withdraws C1 §4 · answers Q4**

C1 measured three grid-forming configurations and reported that **the largest fleet was the one that
failed**: slow-only 150 MW held, fast-only 75 MW collapsed, and both together — 225 MW — collapsed. It
recorded this as an observation rather than a claim, and flagged it for C2 to sweep. Good call.

> **Re-tested with each former on 2 % of its own rating, two parallel formers hold the island. C1's
> "both collapse" was the same per-unit base defect as C1-b: on the system base, `wdrp = 0.02` meant
> 0.6 % droop for the 150 MW unit and 0.3 % for the 75 MW one. Paralleling two voltage sources with
> mismatched droop is the textbook way to make them fight. They were never a fair comparison.**

---

## 1 · The three arms, re-run

BWRX-300 S7 scram, machine out, shed at t + 20 ms, 0 MW retained, as-built plant gains, C2-a Rev B
(`rf = 0.06`, ±3 Hz limiter). Non-forming devices stay grid-following, exactly as C1 had them.

| Configuration | Total GFM | Nadir | Settle | Peak per former | Verdict |
|---|---:|---:|---:|---|---|
| Slow only, 150 MW | 150 MW | 59.567 | 59.958 | 1.692 pu | survives, **fails on current** |
| Fast only, 75 MW | 75 MW | — | — | — | **collapses** (as C1 found) |
| **Both, 150 + 75** | 225 MW | **59.664** | 59.968 | **1.110 / 1.453 pu** | **survives** — C1 said it collapsed |
| Slow only, 250 MW | 250 MW | 59.704 | 59.950 | **1.016 pu** | **HELD** |

**What changes:** "the largest fleet is the one that fails" is withdrawn. With matched droop the two
formers share the island and the nadir is *better* than either alone. **What does not change:** the
requirement. Two formers totalling 225 MW still fail the current verdict, because the 75 MW unit is
driven to 1.45 pu. A single 250 MW former is still the configuration that holds.

## 2 · Sharing follows electrical position first, droop second

With equal droop on each rating, the two formers should split the transfer in proportion to rating —
2:1. They do not, at the peak: the 150 MW unit reaches **1.110 pu (166 MW)** and the 75 MW unit
**1.453 pu (109 MW)**, a 1.5:1 split. The fast unit sits at bus 8, the GPU bus; the slow one sits at
bus 5 behind a tie line.

**In the first instant, the transfer is allocated by electrical distance, not by control.** Droop acts
through a measurement and a filter; the network does not wait for either. This is the same reason the
200 ms pre-shed window is inertialess (C2.1) and it says something for C2.2's sweep: **where a former
sits matters as much as how big it is**, and the unit nearest the load is the one that saturates first.

## 3 · What it answers, and what it costs

* **Q4 — why two parallel formers diverged — is answered:** mismatched per-unit droop, not a fundamental
  power-sharing problem. **Parallel grid-forming is not the risk C1 thought it was.**
* **Q4's real successor:** whether a deliberately *unequal* split — a large former at the ESS bus and a
  small one at the GPU bus — can be made to share by position rather than fight. That is a C2.2 sweep
  axis now, not a footnote.
* **Sixth withdrawn C1 claim**, and the third traceable to one per-unit base error. The base was wrong
  once; it produced a wrong settle (C2.0), a wrong "not sufficient" (C2.0), and a wrong configuration
  ranking (here). **One defect, three published conclusions.**

## 4 · Status of the C1 claim set

| C1 claim | Status after C2.2-d |
|---|---|
| Grid-following null test collapses in every arm | stands |
| Grid-forming is necessary | stands |
| Slow-only 150 MW holds | **stands** — survives, though it fails the current verdict |
| Fast-only 75 MW collapses | **stands** — reproduced |
| Both together collapse; the largest fleet fails | **withdrawn** — holds, with a better nadir than either alone |

## Files

`c2_2d_config.py`, `c2_2d_config.json`
