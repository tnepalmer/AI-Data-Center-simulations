#!/usr/bin/env python3
"""
f11_tie_credit.py — decision F-11 (Nathan, 2026-09-28): S7b credits the grid tie
PARTIALLY, AS A REGIONAL PARAMETER.

WHAT THE CREDIT IS
    c = expected fraction of an S7b outage's import requirement the tie can
        actually deliver.  An EXPECTED-ENERGY basis, chosen because the S7b
        term it feeds (`ad_unserved`) is itself an expected-energy measure.
        It is NOT a firmness guarantee -- on a firm-capacity basis a non-firm
        service is worth zero, and that end is reported as the conservative
        bound for the one region where it matters (PJM interim).

        c = 1 - u_phys - kappa * h_curt / 8760

    u_phys  physical unavailability of the 138 kV tie itself       ASSUMED
    h_curt  hours/yr the regional service may curtail THIS load    per region
    kappa   how much more likely a reactor outage is to overlap a  ASSUMED
            grid emergency than an independent draw would be --
            weather drives both.  Evidence it is > 1: South Texas
            Project Unit 1 tripped at 05:37 on 15 Feb 2021, four
            hours into ERCOT's firm load shed (sourced).

    Arm B (permanently islanded) has no tie: c = 0 by construction.

PROVENANCE: sourced / derived / assumed on every input, below.
"""
import json, os, itertools

U_PHYS = {"value": 0.001, "band": (0.0002, 0.005), "prov": "assumed",
          "why": "single 138 kV tie, ~9 h/yr forced + unplanned; not from TADS"}
KAPPA = {"value": 10.0, "band": (1.0, 30.0), "prov": "assumed",
         "why": "weather common cause; STP-1 trip inside the Uri load shed (sourced) "
                "shows kappa > 1, its size is not measured"}

REGIONS = {
    "ERCOT": dict(
        service="new large load (>=75 MW, interconnected after 31 Dec 2025), "
                "curtailable ONLY during firm load shed (SB 6, PURA 39.170)",
        h_curt=3.0, band=(2.4, 3.3), prov="sourced-partial",
        why="rotating outages 4x in ERCOT history (1989, 2006, 2011, 2021); Uri "
            "EEA3 01:20 15 Feb to normal 10:36 19 Feb 2021 dominates (~70-105 h); "
            "~87-122 h over 37 yr. 2006/2011/1989 durations not individually sourced.",
        firm=True),
    "PJM_interim": dict(
        service="Interim NITS (FERC Dec 2025 co-location order): non-firm, "
                "curtailed IN ADVANCE OF system emergency conditions until "
                "network upgrades are in service",
        h_curt=80.0, band=(40.0, 150.0), prov="assumed (anchored)",
        why="anchor: PJM ran six load-management events in summer 2025 "
            "(~30 h of emergency operation); pre-emergency curtailment on alert "
            "days extends it. Terms still in FERC paper hearing.",
        firm=False),
    "PJM_firm": dict(
        service="NITS / Firm Contract Demand after upgrades",
        h_curt=0.5, band=(0.1, 2.0), prov="assumed (anchored)",
        why="PJM firm load shed is rare and local (Aug 2025: ~20 MW for 28 min)",
        firm=True),
    "Other_ISO": dict(
        service="firm network service (MISO / SPP class)",
        h_curt=1.0, band=(0.5, 4.0), prov="assumed (anchored)",
        why="MISO and SPP shed load for a few hours in Feb 2021; otherwise rare",
        firm=True),
}

# The region the SWEEP OF RECORD is scored at.  A CHOSEN POLICY, not a result:
# the lowest-credit region among the STEADY-STATE (firm) services, so the
# published figure is the conservative end of what architecture A would get
# for its life.  PJM interim is a transitional state -- like architecture C's
# islanded interim -- and is reported as its own case, not as the basis.
PUBLISHED_REGION = "ERCOT"


def credit(h, kappa=KAPPA["value"], u=U_PHYS["value"]):
    return max(0.0, 1.0 - u - kappa * h / 8760.0)


def table():
    out = {}
    for r, d in REGIONS.items():
        lo = credit(d["band"][1], KAPPA["band"][1], U_PHYS["band"][1])
        hi = credit(d["band"][0], KAPPA["band"][0], U_PHYS["band"][0])
        out[r] = dict(credit=round(credit(d["h_curt"]), 4),
                      credit_band=(round(lo, 4), round(hi, 4)),
                      firm_capacity_basis=(round(credit(d["h_curt"]), 4) if d["firm"] else 0.0),
                      **{k: d[k] for k in ("service", "h_curt", "band", "prov", "why", "firm")})
    return out


if __name__ == "__main__":
    t = table()
    # Guard: the constants the scorer carries must equal this derivation.
    import smr_bess_sim_v13 as sim
    for r, v in t.items():
        assert abs(sim.S7B_TIE_CREDIT[r] - v["credit"]) < 1e-9, (r, sim.S7B_TIE_CREDIT[r], v["credit"])
    assert sim.S7B_TIE_REGION == PUBLISHED_REGION
    for r, v in t.items():
        print(f"{r:12s} c={v['credit']:.4f}  band {v['credit_band'][0]:.4f}-{v['credit_band'][1]:.4f}"
              f"  firm-basis {v['firm_capacity_basis']:.4f}  h={v['h_curt']}")
    json.dump(dict(u_phys=U_PHYS, kappa=KAPPA, published_region=PUBLISHED_REGION,
                   regions=t), open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "Track F", "f11_tie_credit.json"), "w"), indent=1)
