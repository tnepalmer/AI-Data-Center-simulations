# A4.6 — The Over-Frequency Element Is Measured, Not Actuated

**Track A · 2026-09-09 · answers the "should we score the OF trip?" decision**

---

## The question that was asked, and why it was the wrong one

A4.4 left a gap open deliberately: `andes_of_trips` reaches every run record, but
nothing in the scoring function reads it. The 27 runs where storage inverters
trip are scored DEGRADED — identical to the 54 S6 runs where nothing tripped.
The open decision was **"should the over-frequency trip be scored?"**

Investigating it produced a different answer.

> **The over-frequency element is scanned post-hoc and never actuated. Scoring
> its output would have painted a penalty onto a trace that is already
> physically impossible.**

---

## What the code actually does

`v12_full_pipeline.py` calls the scan **after** the time-domain simulation has
finished:

```python
of_ev, of_mg = of_prot.scan(t_a, f_a)          # a completed trace
res.update(andes_of_trips=len(of_ev), ...)
```

The UFLS stages and the GPU undervoltage element are handled differently — they
sit inside `run_with_relays`, a fixed-point loop that **re-runs the TDS** with
latching shed actions until no new relay picks up. The over-frequency element is
not in that loop.

So in all 27 BWRX-300 × S6 runs, the storage inverters trip **in the report**
while the **simulation carries on with the storage still connected and still
regulating frequency.** Every sample after the trip instant describes a system
that cannot exist.

This is the same shape as the defects this project has already found four times
— a protection element that is *observed* rather than *in the loop*, exactly
like the 405 runs that "simulated nothing" and the guard that could not fail.

---

## It is not marginal

The obvious defence is that the excursion might be too brief to trip anyway.
Measured on the S6 × BWRX-300 trace:

| | |
|---|---|
| Excursion above 62.0 Hz | **t = 14.433 s → 15.633 s** |
| **Dwell** | **1.200 s** |
| IEEE 1547-2018 Cat III OF2 requirement | 0.16 s + 50 ms measurement window = **0.21 s** |
| **Margin** | **5.7× over** |

For context, the trace also sits above the **OF1** threshold (61.2 Hz) for
**31.3 s** continuously. OF1's 300 s delay is longer than any TDS horizon here,
so it never fires inside the window — but it is worth recording that an ordinary
training-to-inference transition parks the island above an IEEE 1547 threshold
for half a minute.

**The trip is unambiguous.** There is no reading of the standard under which
this excursion is ignorable.

---

## Detection works. Actuation does not.

The element was wired into `run_with_relays` and **detects correctly**:

```
relay events per iteration: [[{'name': 'OF_STORAGE', 't': 14.6434, 'shed_mw': 0.0}], []]
```

It picks up at **t = 14.643 s** and latches properly — the second fixed-point
iteration finds nothing new, which is the correct behaviour.

Actuation is where it stops. Four handles were tried:

| Handle | Result |
|---|---|
| `Toggle` the plant tie line `L_<tag>` | **TDS fails.** Opening the tie islands the plant bus, and the run returns no trace at all. |
| `Toggle` the `REGCA1` converter | Trace **bit-identical** to no actuation |
| `Toggle` the `PV` device behind it | TDS fails when the device is absent; no effect when present |
| `Alter` `REECA1` `PMAX`/`PMIN` → 0 | Trace **bit-identical** |

The tie-line result is the informative one: it confirms the actuation *is* being
scheduled and *is* reaching ANDES — it is the other three that silently do
nothing to the converter's injection.

Finding the handle that genuinely blocks a REGCA1 converter mid-TDS is a
modelling task inside ANDES's renewable-plant stack, not a scoring change and
not an afternoon.

---

## Why nothing was shipped

The detection code was **removed again**, not left in place.

A relay that detects an event and schedules an action that does nothing is worse
than no relay at all: it looks wired in, it would pass a "does the event appear
in the log" check, and the next person to read the file would reasonably believe
the physics were represented. That is precisely the failure mode this project
has spent four separate sessions unwinding.

What remains in `andes_v12.py` is a comment block stating the finding, the 1.2 s
dwell measurement, and the four handles that were tried and did not work — so
whoever picks this up starts from the end of this investigation rather than the
beginning.

Regression: **12/12 pass** on the reverted tree.

---

## Consequence, and it may be large

The direction of the error is worth stating precisely, because it is not
obviously conservative.

An over-frequency excursion means **surplus generation**. During it, storage
under REPCA1 droop control is **absorbing** — charging, acting as load. Removing
that absorbing load at t = 14.64 s takes away part of what is holding the
frequency down.

**So actuating the trip would plausibly make the excursion worse, not better** —
a positive feedback, not a damped one. The 27 runs currently scored DEGRADED may
be considerably worse than DEGRADED once the physics are represented.

This is not a claim, because it has not been simulated. It is the reason the
item should not be quietly deprioritised.

---

## Decision

| | |
|---|---|
| **Decision** | **Do not score `andes_of_trips`.** The scan output describes a trip the simulation does not perform; weighting it would encode a penalty against a trace that is already wrong. Actuating the element is the correct fix and is deferred as a modelling task. |
| **Alternatives** | Add a discrete penalty to `score_result_weighted` (rejected — see above; it also double-counts against the existing continuous `fs_over` term). Actuate before the freeze (rejected on schedule — no working handle found, and the freeze gate governs *load inputs*, which this is not). Do nothing and leave the gap unnamed (rejected — the 1.2 s dwell makes it material). |
| **Key assumptions** | IEEE 1547-2018 Cat III OF2 at 62.0 Hz / 0.16 s applies to the storage inverters; the 50 ms measurement window from `andes_of.py` is retained. |
| **Reason selected** | The scoring question was downstream of a physics question. Answering the physics question honestly is worth more than answering the scoring question quickly. |
| **Risks** | (1) The 27 S6 × BWRX-300 runs are **optimistic by an unknown margin**, and the margin may be large because the feedback is positive. (2) Any conclusion drawn from S6 on BWRX-300 inherits that. (3) The sweep will have to be re-run again once actuation lands. |
| **Revisit if** | A working REGCA1 blocking handle is found; or the design moves away from BWRX-300, which is the only reactor that reaches 62.0 Hz. |

---

## What this means for the report

The S6 result must be stated with its limitation attached. Suggested wording:

> On BWRX-300, an ordinary training-to-inference transition drives the island
> above 62.0 Hz for 1.2 s — 5.7× the IEEE 1547-2018 Cat III OF2 trip time. The
> storage inverters would disconnect. **The transient model detects this
> crossing but does not actuate it**, so the reported traces for these 27 runs
> continue to include storage that would in reality have tripped off. The
> reported frequency excursion is therefore a lower bound.

"Lower bound" is defensible and honest. "The inverters trip" is not, because the
model does not show what happens next.

---

## Next engineering step

**Run the 567-run sweep**, on the A2.3 / A2.6 corrections, with the OF element
in its current scan-only state and this limitation documented. It sweeps once.

OF actuation goes on the post-freeze list with the 1.2 s dwell as the evidence
that it matters — and it belongs with the **secondary frequency restoration**
requirement (REQ 1 from A4.0c), since a plant that restored frequency after a
load rejection would not reach 62.0 Hz in the first place. **Those two are one
piece of work, not two.**
