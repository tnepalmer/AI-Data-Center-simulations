"""A5.1-a: audit saved S7 evidence and compare two utility operating cases.

Standard library only. This is an energy accounting study, not an ANDES or
pandapower simulation. It never imports or modifies production model modules.
Run from any directory; writes a51a_duration_study.json beside this script.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import math

HERE = Path(__file__).resolve().parent
# 2026-09-23: this study is stdlib-only and imports no model module, so it
# lives in Track A/ with its own record.  Its inputs are the run store and the
# Track C record in the folder root.  It previously resolved
# ROOT / "Current V12", which broke the moment that folder was archived.
ROOT = HERE.parent
RUNS_DIR = ROOT / "full" / "runs"
C3_JSON = ROOT / "Track C" / "c3_enforce.json"
HORIZONS_MIN = (0, 5, 15, 26, 60, 115, 120, 240)


def energy_mwh(minutes, phases, mode, hold_mw):
    """Integrate phase-average campus load; partial phases use that average.

    Clock starts at the reactor trip / initiation of the shutdown sequence.
    The first-minute dynamics are NOT resolved by this approximation.
    """
    if not math.isfinite(minutes) or minutes < 0:
        raise ValueError("minutes must be finite and nonnegative")
    remaining_s = minutes * 60.0
    energy = 0.0
    for phase in phases:
        served_s = min(remaining_s, phase["seconds"])
        energy += served_s * phase[f"mw_{mode}"] / 3600.0
        remaining_s -= served_s
    return energy + remaining_s * hold_mw / 3600.0


def audit_saved_runs():
    files = sorted(RUNS_DIR.glob("*S7*.json"))
    groups = {}
    source_digest = sha256()
    for file in files:
        raw = file.read_bytes()
        source_digest.update(file.name.encode() + b"\0" + raw)
        run = json.loads(raw)
        group = groups.setdefault(run["smr"], {
            "runs": 0, "verdicts": Counter(), "timelines_min": Counter(),
            "blocked_flag_true": 0, "blocked_flag_missing": 0,
            "grid_closed_at_150_min": 0, "grid_status_at_150_missing": 0,
            "pretrip_gpu_mean_mw": [],
        })
        group["runs"] += 1
        group["verdicts"][run.get("verdict", "MISSING")] += 1
        timeline = tuple(run.get(k) for k in ("scram_min", "island_min", "reconnect_min"))
        group["timelines_min"][str(timeline)] += 1
        metrics = run.get("metrics", {})
        blocked = metrics.get("andes_reconnect_blocked", run.get("andes_reconnect_blocked"))
        group["blocked_flag_true"] += int(blocked is True)
        group["blocked_flag_missing"] += int(blocked is None)
        times = run.get("time_min", [])
        states = run.get("breaker_status", {}).get("CB_GRID", [])
        at150 = next((i for i, t in enumerate(times) if abs(t - 150.0) < 1e-9), None)
        if at150 is None or at150 >= len(states):
            group["grid_status_at_150_missing"] += 1
        else:
            group["grid_closed_at_150_min"] += int(states[at150] > 0.5)
        gpu = [p for t, p in zip(times, run.get("gpu_mw", [])) if t < 30.0]
        if gpu:
            group["pretrip_gpu_mean_mw"].append(sum(gpu) / len(gpu))
    for group in groups.values():
        means = group.pop("pretrip_gpu_mean_mw")
        group["pretrip_gpu_mean_range_mw"] = [round(min(means), 3), round(max(means), 3)] if means else None
    return {"count": len(files), "combined_sha256": source_digest.hexdigest(), "by_reactor": groups}


def main():
    c3_path = C3_JSON
    c3 = json.loads(c3_path.read_text(encoding="utf-8"))
    phases = c3["staircase"]["rows"]
    # Hold rates are the explicit A1.5/C3 design assumptions, not vendor data.
    hold = {"held": 18.4, "shed": 3.7}
    safe_min = sum(row["seconds"] for row in phases) / 60.0
    checks = {}
    for mode in hold:
        measured = energy_mwh(safe_min, phases, mode, hold[mode])
        expected = c3["staircase"][f"total_{mode}_mwh"]
        if abs(measured - expected) > 0.001:
            raise AssertionError(f"C3 staircase mismatch: {mode}, {measured}, {expected}")
        if energy_mwh(0, phases, mode, hold[mode]) != 0:
            raise AssertionError("zero-duration energy must be zero")
        checks[f"c3_{mode}_at_safe_state"] = round(measured, 6)
    rows = []
    for minutes in HORIZONS_MIN:
        values = {mode: energy_mwh(minutes, phases, mode, hold[mode]) for mode in hold}
        if values["shed"] > values["held"] + 1e-9:
            raise AssertionError("shedding fabric cannot increase this load integral")
        rows.append({
            "post_trip_minutes": minutes,
            "campus_held_mwh": round(values["held"], 4),
            "campus_shed_mwh": round(values["shed"], 4),
            "safe_state_reached_if_sequence_completed": minutes >= safe_min,
            # A5.2-a: boundary addition only if campus storage supplies it.
            "station_service_addition_mwh": {
                str(mw): round(mw * minutes / 60.0, 4) for mw in (5, 7, 10)
            },
        })
    result = {
        "method": "phase-average energy accounting and read-only evidence audit; no new dynamic simulation",
        "decision": "Nathan selected evaluation of both utility operating cases",
        "clock": "elapsed minutes after reactor trip and start of shutdown; excludes pre-trip island setup",
        "source": {"path": str(c3_path), "sha256": sha256(c3_path.read_bytes()).hexdigest()},
        "source_phases": phases, "hold_mw": hold,
        "safe_state_min": safe_min,
        "cases": {
            "S7-U": {
                "utility": "unavailable; no import credited during assumed outage",
                "duration_basis": "115 min retained only as a sensitivity/reference point, not a sourced restoration requirement",
                "operating_policy": "safe shutdown then hold, consistent with C-P1",
                "dynamic_survival": "conditional; existing Track C constraints still apply",
            },
            "S7-H": {
                "utility": "healthy",
                "tie_stays_closed": "no intentional island; grid supplies post-trip deficit subject to import capability",
                "tie_is_open": "island must survive until a permitted, synchronized reclose succeeds",
                "earliest_permitted_reconnect_min": None,
                "missing_evidence": ["site/operator permission and service conditions", "active synchronization and dwell", "breaker closing time and POI import capability", "coupled dynamic/dispatch implementation"],
                "duration_rows_mean": "conditional bridge energy to an assumed successful reclose; these are not proven closure times",
            },
        },
        "rows": rows,
        "limitations": [
            "No new nadir, relay, synchronization, reactor ranking, or storage-rating result is claimed.",
            "Campus energy is AC load energy; no generation credit, SOC reserve, discharge efficiency, degradation, or fleet nameplate conversion.",
            "Station service is separate and added only if this storage boundary supplies it; 7 MW with 5-10 MW band remains an assumption.",
            "Partial-phase energy is a phase-average interpolation, not an exact transient integral.",
            "Old dispatch 35->150 min is 115 min islanded but 120 min after its 30 min trip.",
        ],
        "checks": checks,
        "saved_s7_audit": audit_saved_runs(),
    }
    destination = HERE / "a51a_duration_study.json"
    destination.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(destination), "safe_state_min": safe_min,
                      "rows": rows, "saved_s7_audit": result["saved_s7_audit"]}, indent=2))


if __name__ == "__main__":
    main()
