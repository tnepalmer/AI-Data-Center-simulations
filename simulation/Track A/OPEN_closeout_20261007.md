# Open questions close-out, 7 Oct 2026

Nathan: "look at all of the open questions tab and close any that are outstanding", with the work done for every row that needed it. The re-sweep for A4-d was not requested.

This note covers the rows that close on existing records, plus A5.1-b, which needed a short run. The rows that needed their own study each have a record:

| Row | Record |
|---|---|
| A2.6-c | `Track A/A2_6c_protection_scope_statement.md` |
| A4-e | `Track A/A4e_ufls_reconciliation.md` |
| A8, A8-a, A8-b | `Track A/A8_harmonic_study.md` |
| F-m3 | `Track F/F_m3_repair_outages.md` |
| F-bs | `Track F/F_bs_cold_black_start.md` |
| A6.0-c | `Track A/A6_0c_anchor_rebuild.md` |
| FAIL 2 | `Track D/FAIL2_water_option.md` |

**Still open, deliberately:**
- **G-q4**, the campus size. It is Nathan's decision (7 Oct: "leave it open for now").
- **A4-d**, `fs_settle` continuous. It needs its own full re-sweep, which was not requested.

## Q9: can anything shed in 20 ms?

**Closed by D0-c (1 Oct).**
- **Answer:** yes, on paper, with equipment that can be bought today. The path is pre-armed transfer trip → GOOSE → solid-state breaker on the row feed: about 6 ms best case, about 20 ms worst case, so a margin of 0–14 ms.
- **Ruled out:**
  - medium-voltage breakers (45–60 ms);
  - commercial fast load-shed controllers, unless their detection stage is bypassed;
  - software GPU power capping (1 s window);
  - "power-shelf disable" (no documented fast input).
- **What remains is verification, not a question:**
  - vendor RFIs: breaker remote-open latency, rack power-brake timing, reactor-protection trip-output timing;
  - a hardware-in-the-loop bench test.
- These are carried as verification actions in the protection scope statement (A2.6-c).
- ~~The D-2 amendment (solid-state shed at the row feed rather than at the rack) is recorded there as the design basis.~~ **Corrected 7 Oct:** the amendment was a proposal; Nathan did not adopt it. Q9's answer ("yes, on paper") is the row-feed path, so it holds **only if** that path is adopted. See `Track A/OPEN_audit_20261007.md` §3.

## A5.1-a: is the 115-minute island duration justified?

**Closed by F0 (24 Sep).** It was not justified, and it has been replaced.
- The restart timeline is **trimodal**: prompt, xenon-limited, and repair-limited.
- S7 was split into **S7a**, the 120-minute power-ascension floor, and **S7b**, 24–72 h assessed for adequacy.
- The 115-minute value describes neither mode and is retired.
- The third mode is priced in F-m3.

## A5.1-b: the controlled generation-loss case (run today)

**Closed.** `Track A/a51b_controlled_loss.py` → `a51b_controlled_loss.json`.

**Case:**
- 8 halls (249.97 MW), islanded;
- the **same 25 % generation loss (62.5 MW) for all three reactors**, with the machine kept online;
- no post-scram shed, Natrium's TES held static, record storage fleet;
- run with relays off and on.

| Reactor (H, R) | Nadir | Time to nadir | Max ROCOF | Settles | UFLS |
|---|---|---|---|---|---|
| NuScale (6.0 s, 4 %) | 59.415 Hz | 2.6 s | −0.45 Hz/s | 59.640 Hz | none |
| BWRX-300 (5.5 s, 5 %) | **59.507 Hz** | 2.4 s | −0.39 Hz/s | 59.639 Hz | none |
| Natrium (5.2 s, 4.5 %) | 59.348 Hz | 2.5 s | −0.52 Hz/s | 59.643 Hz | none |

**What it says:** with the architecture held out, the three reactors' dynamic responses sit within **159 mHz** of each other and settle to within 4 mHz.
- **BWRX-300 has the best nadir.** It is not dynamically inferior. Everything that separates it in S7a is architecture: a single unit with no surviving machine.
- This is the decomposition A5.1 R3 asked for. It supports the A5.1 Rev B framing (S7a is the right selection study) rather than correcting it.
- Reactor selection stays where F4/F5 settled it.

## A5.1-c: which mitigation becomes a requirement?

**Closed: answered by C2.4, D-1, D-2 and G5.**

**Grid-forming storage is required, and it is specified:**
- the inverter at the G2 minimum for the reactor and campus size, e.g. 275 MW for BWRX-300 at 8 halls (D-1);
- the ≤ 20 ms transfer-trip shed (D-2).

**G5 adds what the inverter cannot fix:** BWRX-300's two-hour island with no generation runs the battery flat in S7a at every size. That is an energy and adequacy requirement (F1: backup generation, or accepted curtailment), not a bigger inverter.

**Earlier-reconnect (R4)** is superseded by the S7a/S7b split.

## MS: the milestone dates

**Closed (Nathan, 7 Oct):**
- Assume every report date (12 Aug, 10 Oct, 4 Nov) has been met.
- **The written report is done outside this project by the team.** This project's deliverable is the best dashboard.
- The semester workflow tab is now a record of what was done when, not a schedule to defend.
- Nothing in the map gates on a course date any more.
