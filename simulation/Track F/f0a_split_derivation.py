"""F0-a — derive the S7a / S7b probability mass split from NRC primary data.

WHAT THIS CLOSES
    F0-a established the SHAPE of the restart distribution (trimodal) and the
    scram RATE (0.43/0.56 per reactor-critical-year, INL/RPT-24-79433) from open
    literature, but the open literature does not publish the prompt-vs-extended
    SPLIT.  It was recorded UNESTIMATED, with the consequence named: F1 must run
    as a sensitivity rather than take a point value, and A6.0-a stays blocked.

    This script derives the split from primary data instead: the NRC Power
    Reactor Status Reports, which give a daily power level for every US unit.

SOURCE
    https://www.nrc.gov/documents-reports/document-collections/events-reports-
    associated-with/power-reactor-status-reports/<YYYY>/<YYYY>PowerStatus.txt
    Format CONFIRMED 2026-09-24 for 2026: pipe-delimited, `ReportDt|Unit|Power`,
    one row per unit per day, Power in percent.  The URL pattern for earlier
    years is ASSUMED to match and is verified at runtime, not taken on trust.

    Run this on a machine with ordinary network egress.  The Claude sandbox
    proxy refuses nrc.gov (403 on CONNECT) and the fetch tool truncates a
    ~34,000-row file, which is why this is a script rather than a finished
    result.

WHAT IT CAN AND CANNOT MEASURE  -- read before quoting any number it prints
    CAN:  the duration distribution of outages at day resolution, and therefore
          the mass in the extended mode (S7b, 24-72 h) against the mass in
          everything shorter.
    CANNOT: resolve S7a itself.  S7a is minutes to ~1-2 h; the power-ascension
          floors alone are 1.42 h (BWRX-300) and 2.0 h (NuScale).  A restart
          that fast may not produce a single zero-power daily sample.  So the
          "<= 1 day" bucket is an UPPER BOUND on prompt restarts, not a
          measurement of them.
    CANNOT: separate an unplanned scram from a planned shutdown without a
          licensee-event cross-reference.  Refuelling outages are excluded by
          the duration rule below, which is a stated convention, not a fact.

METHOD
    1. For each unit, build a daily power series.
    2. An OUTAGE is a maximal run of consecutive days at Power == 0.
    3. Outages longer than REFUEL_MIN_DAYS are classed refuelling/extended
       planned and reported separately -- they are not scram recoveries.
    4. A DIP is a day where power falls below DIP_THRESHOLD without reaching 0
       and recovers within 2 days.  Dips are reported because a prompt restart
       may appear as a dip rather than an outage -- they bound the S7a mass.
    5. Report counts, the split, and every exclusion.

Provenance classes follow the other Track F notes: `sourced` = published figure,
`derived` = arithmetic on sourced inputs, `measured` = computed here from
primary data, `assumed` = a stated convention.
"""
import json, sys, urllib.request, urllib.error
from collections import defaultdict
from datetime import datetime

YEARS            = [2021, 2022, 2023, 2024, 2025]   # full years only
REFUEL_MIN_DAYS  = 15      # assumed: outages >= this are refuelling/planned
DIP_THRESHOLD    = 90      # percent; below this counts as a dip
BASE = ("https://www.nrc.gov/documents-reports/document-collections/"
        "events-reports-associated-with/power-reactor-status-reports")


def fetch_year(y):
    url = f"{BASE}/{y}/{y}PowerStatus.txt"
    try:
        with urllib.request.urlopen(url, timeout=120) as r:
            raw = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        print(f"  {y}: HTTP {e.code} — URL pattern does not hold for this year")
        return None
    except Exception as e:
        print(f"  {y}: {type(e).__name__}: {e}")
        return None
    lines = [l for l in raw.splitlines() if l.strip()]
    if not lines or "|" not in lines[0]:
        print(f"  {y}: unexpected format, first line: {lines[:1]}")
        return None
    print(f"  {y}: {len(lines)-1} rows")
    return lines


def parse(lines, series):
    hdr = [h.strip().lower() for h in lines[0].split("|")]
    try:
        i_dt, i_u, i_p = hdr.index("reportdt"), hdr.index("unit"), hdr.index("power")
    except ValueError:
        print(f"  !! unexpected header: {hdr}"); return
    for line in lines[1:]:
        f = line.split("|")
        if len(f) <= max(i_dt, i_u, i_p):
            continue
        try:
            d = datetime.strptime(f[i_dt].split()[0], "%m/%d/%Y").date()
            p = float(f[i_p])
        except ValueError:
            continue
        series[f[i_u].strip()][d] = p


def main():
    print("Downloading NRC Power Reactor Status Reports")
    series = defaultdict(dict)
    got = []
    for y in YEARS:
        lines = fetch_year(y)
        if lines:
            parse(lines, series); got.append(y)
    if not got:
        print("\nNo data retrieved. Check network, then re-run.")
        sys.exit(1)

    outages, dips = [], []
    for unit, days in series.items():
        ds = sorted(days)
        run = []
        for d in ds:
            if days[d] == 0:
                run.append(d)
            else:
                if run:
                    outages.append((unit, run[0], len(run)))
                run = []
        if run:
            outages.append((unit, run[0], len(run)))
        for i, d in enumerate(ds[1:-1], 1):
            prev, nxt = days[ds[i-1]], days[ds[i+1]]
            if 0 < days[d] < DIP_THRESHOLD <= min(prev, nxt):
                dips.append((unit, d, days[d]))

    short   = [o for o in outages if o[2] == 1]
    two_3   = [o for o in outages if 2 <= o[2] <= 3]
    four_7  = [o for o in outages if 4 <= o[2] <= 7]
    eight14 = [o for o in outages if 8 <= o[2] <= 14]
    refuel  = [o for o in outages if o[2] >= REFUEL_MIN_DAYS]
    scram_like = short + two_3 + four_7 + eight14
    n = len(scram_like)

    print(f"\n{'='*66}\nF0-a — S7a / S7b SPLIT, derived from NRC primary data")
    print(f"{'='*66}")
    print(f"Years                 : {got}")
    print(f"Units seen            : {len(series)}")
    print(f"Unit-years (approx)   : {len(series)*len(got)}")
    print(f"\nOutage durations at DAY resolution (zero-power runs):")
    for lbl, grp in (("1 day", short), ("2-3 days", two_3), ("4-7 days", four_7),
                     ("8-14 days", eight14),
                     (f">={REFUEL_MIN_DAYS} days (refuelling/planned, EXCLUDED)", refuel)):
        pct = f"{100*len(grp)/n:5.1f}%" if n and "EXCLUDED" not in lbl else "   -- "
        print(f"  {lbl:<52} {len(grp):5d}  {pct}")
    print(f"\n  scram-like total (excl. refuelling)              {n:5d}")
    print(f"  dips below {DIP_THRESHOLD}% not reaching zero            "
          f"       {len(dips):5d}")

    if n:
        s7b = len(two_3) + len(four_7) + len(eight14)
        print(f"\n  UPPER BOUND on prompt mode (<=1 day)  : {100*len(short)/n:5.1f}%")
        print(f"  Extended mode (>=2 days, S7b)         : {100*s7b/n:5.1f}%")
        print("\n  The prompt figure is an UPPER BOUND, not a measurement: a true")
        print("  S7a restart (1.4-2.0 h) may leave no zero-power daily sample at all.")
        print("  Treat the extended figure as the defensible one, and carry the")
        print("  prompt figure into F1 as the optimistic end of a sensitivity.")

    out = {
        "record": "f0a_split_derivation",
        "method": "daily zero-power runs in NRC Power Reactor Status Reports",
        "source_url_pattern": f"{BASE}/<YYYY>/<YYYYY>PowerStatus.txt".replace("<YYYYY>", "<YYYY>"),
        "years": got, "units": len(series), "unit_years_approx": len(series) * len(got),
        "conventions_assumed": {"refuel_min_days": REFUEL_MIN_DAYS,
                                "dip_threshold_pct": DIP_THRESHOLD},
        "counts": {"1_day": len(short), "2_3_days": len(two_3), "4_7_days": len(four_7),
                   "8_14_days": len(eight14), "refuelling_excluded": len(refuel),
                   "scram_like_total": n, "dips_not_reaching_zero": len(dips)},
        "split": ({"prompt_upper_bound_pct": round(100*len(short)/n, 1),
                   "extended_pct": round(100*(n-len(short))/n, 1)} if n else None),
        "limitations": [
            "Day resolution cannot resolve S7a (1.42-2.0 h power-ascension floor alone).",
            "The <=1 day bucket is an UPPER BOUND on prompt restarts, not a measurement.",
            "Scram vs planned shutdown is not separable without an LER cross-reference.",
            f"Refuelling excluded by an assumed >= {REFUEL_MIN_DAYS} day rule, not by cause.",
        ],
        "provenance": "measured (primary NRC data) with assumed classification conventions",
    }
    with open("f0a_split_derivation.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print("\nwrote f0a_split_derivation.json")


if __name__ == "__main__":
    main()
