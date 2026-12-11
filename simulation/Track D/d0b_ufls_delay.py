#!/usr/bin/env python3
"""
D0-b -- does a standards-compliant stage-1 delay let the 250 MW inverter hold the checkpoint?

Track D · 1 Oct 2026 · decision D-6 (UFLS timing to the industry envelope).

QUESTION
  IEEE C37.117 prescribes no delay; NERC PRC-006 regional programs use 6 cycles
  typical and 30 cycles maximum.  The model's stage 1 is 59.3 Hz / 0.100 s
  (6 cycles).  Under the permitted range, does the 250 MW grid-forming inverter
  hold Track A's 58.7 MW checkpoint WITHOUT shedding -- which would reopen D-1
  (275 MW) and save 25 MW of inverter and ~50 MWh of cells?

METHOD
  c3_relay.relay_case, unchanged, with v12.UFLS_STAGES patched per case (stage-1
  delay only; stage 2 stays 6 cycles) and restored afterwards.  BWRX-300 x S7a,
  C2-a Rev C former, 20 ms transfer trip (D-2), tstep 1/240 s, tf 40 s.

PREDICTION -- written before any run in this script
  From C3-relay (17 Sep): on the no-shed trace the 250 MW checkpoint case sits
  below 59.3 Hz from t+0.253 s to t+0.478 s -- one continuous 225 ms dwell.
    P1  250 MW / 6 cycles  : stage 1 fires at t+0.353 s, 25 MW shed, recovers
                             (reproduces C3-relay; a reproduction check).
    P2  250 MW / 30 cycles : stage 1 does NOT fire (225 ms < 500 ms); nothing shed;
                             nadir 59.2869 Hz; stage 2 never approached.
    P3  250 MW / 15 cycles : does NOT fire (225 < 250 ms) -- the threshold is
                             ~13.5 cycles, so the whole 15-30 cycle band holds.
    P4  275 MW / both      : never crosses 59.3 Hz; delay irrelevant.
    P5  250 MW, 3 halls (74.97 MW retained) / 30 cycles : still fires
                             (941.7 ms dwell > 500 ms) -- the discriminator: a
                             longer delay must not hide a real deficit.
  Falsified if P2 sheds, or if P5 does not.
"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import andes_v13 as v12
import c3_relay as cr

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Track D", "d0b_ufls_delay.json")
BASE = list(v12.UFLS_STAGES)
CYC = 1 / 60.0

CASES = [
    ("P1_250_ckpt_6cyc",   250.0, cr.CKPT_MW, 6),
    ("P2_250_ckpt_30cyc",  250.0, cr.CKPT_MW, 30),
    ("P3_250_ckpt_15cyc",  250.0, cr.CKPT_MW, 15),
    ("P4a_275_ckpt_6cyc",  275.0, cr.CKPT_MW, 6),
    ("P4b_275_ckpt_30cyc", 275.0, cr.CKPT_MW, 30),
    ("P5_250_3halls_30cyc", 250.0, 74.97, 30),
]


def main():
    D = json.load(open(OUT)) if os.path.exists(OUT) else {}
    only = sys.argv[1:]
    for name, mw, ret, cyc in CASES:
        if only and name not in only:
            continue
        if name in D:
            print("skip", name); continue
        stages = [(n, p, (cyc * CYC if n == "UFLS_S1" else d), fr) for n, p, d, fr in BASE]
        v12.UFLS_STAGES[:] = stages
        try:
            t0 = time.time()
            print(f"\n=== {name}: {mw:g} MW inverter, {ret:g} MW retained, stage-1 delay {cyc} cycles ===", flush=True)
            r = cr.relay_case(retain_mw=ret, former_mw=mw)
        finally:
            v12.UFLS_STAGES[:] = BASE
        for it in r["iterations"]:      # c3_relay hard-codes the 100 ms in these two fields
            it["relay_delay_ms"] = round(cyc * CYC * 1000, 1)
            it["picks_up"] = bool(it["dwell_below_59_3_ms"] >= cyc * CYC * 1000 - 1e-9)
        r.update(stage1_delay_cycles=cyc, stage1_delay_ms=round(cyc * CYC * 1000, 1),
                 wall_s=round(time.time() - t0, 1))
        D[name] = r
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        json.dump(D, open(OUT, "w"), indent=1)
        last = r["iterations"][-1]
        print(f"  -> events={[ (e['name'], round(e['t']-cr.T_EVENT,3), e['shed_mw']) for e in r['events']]} "
              f"nadir {min(i['nadir_hz'] for i in r['iterations']):.4f} final {last['final_hz']:.4f} Hz "
              f"({r['wall_s']} s)", flush=True)
    assert v12.UFLS_STAGES == BASE


if __name__ == "__main__":
    main()
