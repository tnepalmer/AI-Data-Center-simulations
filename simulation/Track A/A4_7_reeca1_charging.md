# A4.7 — The Storage Could Not Charge

**Track A · 2026-09-09 · found while sizing A4.6, and it supersedes A4.6**

---

## Headline

> **For three sprints the storage fleet supported under-frequency and was
> electrically inert on over-frequency.** ANDES's REECA1 hard-codes the lower
> limit on its active-current command to zero. It is a wind and PV model. It
> cannot consume real power.

| | Before | After |
|---|---|---|
| S7 storage output (under-frequency, 59.24 Hz) | +91.42 MW | +91.42 MW |
| **S6 storage output (over-frequency, 62.07 Hz)** | **0.00 MW** | **−87.20 MW** |
| **S6 peak frequency** | **62.0740 Hz** | **61.2586 Hz** |

**The excursion falls by 0.815 Hz** — and lands **below the IEEE 1547-2018
Cat III OF2 threshold of 62.0 Hz.** The 27 BWRX-300 inverter trips that A4.6
spent its length investigating **do not happen at all** once the storage can
charge.

---

## How it was found

A4.6 asked whether the over-frequency trip should be scored, and concluded it
should not, because the element is scanned post-hoc rather than actuated. In
support of that, A4.6 reported that four separate actuation handles — toggling
the plant tie line, toggling REGCA1, toggling the PV, and altering REECA1's
`PMAX`/`PMIN` to zero — all left the trace bit-identical.

**That conclusion was right for the wrong reason.** Before recommending the
sweep, the obvious next question was *how much* storage the trip would remove.
The measurement came back **0.00 MW**.

The handles were not broken. **There was nothing to remove.**

---

## Diagnosis

Instrumenting REPCA1's internals through the S6 event:

| Variable | t = 10 s | t = 14 s | t = 14.65 s | t = 15 s |
|---|---|---|---|---|
| `ferr` | +0.000228 | −0.029817 | −0.033935 | −0.034642 |
| `fdbd_y` | 0.000000 | −0.029217 | −0.033335 | −0.034042 |
| `Pext` | 0.000000 | **−0.081493** | **−0.097451** | **−0.106618** |
| f (Hz) | 59.9872 | 61.8251 | 62.0526 | 62.0722 |

**The plant controller was working correctly the whole time.** At 62.05 Hz it
commanded `Pext = −0.0975 pu = −48.7 MW of absorption`. The frequency error
cleared the ±0.036 Hz deadband, routed through `Ddn` as designed, and produced
exactly the right sign.

The command died between REPCA1 and REGCA1. In `andes/models/renewable/reeca1.py`:

```python
self.Ipmin = ConstService(v_str='0.0', tex_name='I_{pmin}', ...)
self.IpHL  = GainLimiter(u='s5_y / vp', lower=self.Ipmin, upper=self.Ipmax, ...)
```

`Ipmin` is the lower limit on the **active current command**, hard-coded to
zero. It is a `ConstService`, not a parameter — it cannot be set through
`ss.add()`, and nothing in the model card advertises it.

**REECA1 is a wind/PV model. Generators never consume real power, so the limit
is correct for its intended use and wrong for a battery.**

### Why the configuration looked right

`_add_storage_plant` sets:

```python
PMAX=1.0, PMIN=-1.0,        # discharge AND charge
```

**That comment was wrong.** `PMIN` limits the **power order**. The **current**
limiter downstream pins at zero regardless. The model was configured for
charging in the only place a reader would look, and could not charge.

---

## This is the same defect FIX 2 was written to remove

The `andes_v12.py` header states the reason for FIX 2 verbatim:

> *"ANDES's ESD1/PVD1 `ddn` is WECC down-regulation: it only curtails on
> OVER-frequency … Verified by null test: ddn=50 vs ddn=0 changed the S7 nadir
> by 0.0015 Hz."*

v11's ESD1 acted only on over-frequency. **The REGCA1 stack that replaced it
acts only on under-frequency.** The project traded a one-directional model for
its mirror image, and the reason it went unnoticed for three sprints is that the
guard written to catch exactly this tests one direction.

`storage_null` asserts that zeroing the droop moves the **S7 under-frequency
nadir** by more than 0.3 Hz. It passes with an **8.03 Hz** margin. It is
structurally incapable of seeing a device that works in one direction only.

**This is the sixth validation in this project that could not see the defect it
was written for.** The others: the guard whose regex stopped early on nested
parentheses; the A4-b check sharing one accumulator across two tolerances; the
inert-run screen that could not distinguish "never fires" from "cannot fire";
`sfr_anchor` computing `rocof_pred` from the same H it was validating; and the
`feeder_sync` case where a branch was absent rather than wrong.

---

## The fix

```python
def _unblock_reeca1_charging(ss):
    imax = np.asarray(ss.REECA1.Imax.v, dtype=float)
    ss.REECA1.Ipmin.v = -imax          # symmetric with the discharge limit
```

Two things about *where* it goes:

1. **It must run after `ss.TDS.init()`, not after `ss.setup()`.** `Ipmin` is a
   `ConstService`, and `TDS.init()` recomputes it — an assignment made after
   `setup()` is silently reverted, which is exactly what the first attempt did.
   The failure mode is a fix that appears applied and does nothing.
2. `Imax` post-init is the **converted** value (0.3557 / 0.072, not the 1.2 /
   1.5 passed in), so mirroring it keeps the limit symmetric on whatever base
   ANDES has settled on rather than re-deriving it.

---

## New guard — `storage_bidirectional`

Asserts that during S6's over-frequency excursion the storage fleet **absorbs at
least 20 MW**. It also bypasses the disk cache, which would otherwise hide the
defect by returning a stale trace.

**Falsified before being trusted.** With the fix reverted:

```
[FAIL] storage_bidirectional: S6 f_max 62.0740 Hz; storage fleet absorbs -0.00 MW
       (need <= -20); REECA1 Ipmin [0.0, 0.0]  -- STORAGE IS ONE-DIRECTIONAL
```

Restored:

```
[PASS] storage_bidirectional: S6 f_max 61.2586 Hz; storage fleet absorbs -87.20 MW
       (need <= -20); REECA1 Ipmin [-0.3557, -0.072]
```

Regression suite: **13/13**.

---

## What this invalidates

| Result | Status |
|---|---|
| **81 over-frequency crossings, all S6** | Expected to **largely or entirely disappear** — the single case tested drops from 62.074 to 61.259 Hz, below OF2 |
| **27 BWRX-300 × S6 inverter trips** | Expected to **vanish**. A4.6's entire subject no longer occurs |
| **A4.6's decision (do not score `andes_of_trips`)** | **Still correct, and now moot.** There is nothing to score |
| **A4.5 — "storage utilisation only 20–26 %"** | **Must be re-derived.** Utilisation measured on a fleet that could not charge is not utilisation. This is the number steering Track C's sizing |
| **A4.5 — "retuning beats adding MW by 13×"** | **Unsafe to quote** until the sweep is re-run |
| **A4.4 — design-axis spreads** | Slow-ESS axis 2.80 → 0.33 was the headline surprise. Part of that collapse may be this defect |
| **S6 peak deviation 1347.6–2069.7 mHz** | Overstated |

**A4.5's conclusion is the one that matters commercially.** "Bandwidth, not MW"
currently tells Track C not to buy more battery. If that finding is partly an
artifact of a fleet that could only discharge, the recommendation changes. It
must not be quoted again until the sweep re-runs.

---

## Design Decision Log

### A4.7-a · REECA1 active-current lower limit

| | |
|---|---|
| **Decision** | Override `REECA1.Ipmin` to `−Imax` after `TDS.init()`, making the active-current limiter symmetric so storage can charge. |
| **Alternatives** | Leave it and document (rejected — it silently deletes half the storage's function and corrupts every over-frequency result). Move to a different ANDES model, e.g. ESD1 (rejected — that is the model FIX 2 replaced, for the mirror-image reason). Set `Ipmin` to a smaller magnitude than `Imax` (rejected — no physical basis for an asymmetric inverter). |
| **Key assumptions** | The storage inverters are symmetric in charge and discharge current, which is true of grid-scale four-quadrant BESS inverters. `Imax` post-init is the correct base to mirror. |
| **Reason selected** | It is the minimal change that makes the model represent a battery rather than a generator, and it is verifiable by a guard that fails when reverted. |
| **Risks** | (1) `Ipmin` is a `ConstService`, so this override depends on ANDES internals and could break on upgrade — `storage_bidirectional` is what catches that. (2) The TES is a thermal asset and may not be symmetric; it was absent from the case tested (BWRX-300 has no TES) and needs its own check. (3) SOC is not tracked in the REGC stack, so sustained charging is not energy-limited in the model. |
| **Revisit if** | ANDES changes REECA1; or the TES is shown to have an asymmetric charge path. |

---

## Next engineering step

**Now run the 567-run sweep.** It carries five reasons: A2.3's impedances,
A2.6's dispatch feeders, the T6 correction, the `UV_TRIP_T_S` re-basing, and
this. All five are in the code and the regression is green at 13/13.

The results to watch: whether the 81 over-frequency crossings survive, and what
happens to the slow-ESS design axis — because that is where A4.5's conclusion
lives.

**Sweeping before this was found would have produced 567 internally consistent
runs on a fleet that could not charge**, and the freeze package would have
carried the number that tells Track C not to buy battery.
