#!/usr/bin/env python3
"""trackd_export.py — spreadsheet + figures from trackd_results.json (run trackd_model.py first)."""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "trackd_results.json")))

INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
S1, S2, S3, S4 = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.titlecolor": INK,
                     "figure.facecolor": SURF, "axes.facecolor": SURF})

LABEL = {
    "occ_NuScale": "Reactor capital, NuScale ($/kWe)", "facility_per_mw": "Data-center build ($/MW IT)",
    "bess_mwh": "BESS energy (MWh)", "dc_block": "Battery DC block ($/kWh)", "pcs_gfl": "Inverter PCS ($/kW)",
    "netupg_ERCOT": "Network upgrades, ERCOT ($/kW)", "gfm_premium": "Grid-forming premium ($/kW)",
    "line_per_mile": "138 kV line ($/mi)", "sub_138": "138 kV substation ($)", "line_miles": "Tie length (mi)",
    "sscb_unit": "Solid-state breaker ($/device)", "flywheel": "Flywheel ($/kW)", "load_factor": "Campus load factor",
    "fom_reactor": "Reactor fixed O&M ($/kW-yr)", "firm_ERCOT": "Firm backup service, ERCOT ($/kW-yr)",
    "bess_fom": "BESS fixed O&M ($/kW-yr)", "fuel_LEU": "LEU fuel ($/MWh)", "vom_reactor": "Reactor variable O&M ($/MWh)",
    "energy_ERCOT": "Import energy, ERCOT ($/MWh)", "fade": "Battery capacity fade (/yr)", "gpu_hour": "GPU time ($/GPU-h)",
    "dtt_system": "Transfer-trip system ($)", "sscb_count": "Solid-state breakers (count)", "land_ERCOT": "Land, ERCOT ($/acre)",
    "restart_h": "Cluster restart (h)", "sb6_study_fee": "SB 6 study fee ($)", "sb6_security_yr": "SB 6 security held (yr)",
}


def tornado_png(key, title, unit, scale, fname, n=8):
    T = R[key]; base = T["base"] / scale; rows = T["rows"][:n][::-1]
    fig, ax = plt.subplots(figsize=(8.2, 0.5 * len(rows) + 1.4))
    for i, r in enumerate(rows):
        lo, hi = r["low"] / scale, r["high"] / scale
        ax.barh(i, lo - base, left=base, color=S1, height=0.62, edgecolor=SURF, linewidth=2,
                label="input at its low end" if i == 0 else None)
        ax.barh(i, hi - base, left=base, color=S2, height=0.62, edgecolor=SURF, linewidth=2,
                label="input at its high end" if i == 0 else None)
        for v in (lo, hi):
            ax.text(v + (0.004 if v >= base else -0.004) * abs(base), i,
                    f"{v:,.2f}" if scale >= 1e9 else f"{v:,.0f}", va="center",
                    ha="left" if v >= base else "right", color=INK2, fontsize=8.5)
    ax.axvline(base, color=INK, linewidth=1)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([LABEL.get(r["input"], r["input"]) for r in rows])
    ax.set_xlabel(unit); ax.set_title(title, loc="left", fontsize=11)
    ax.grid(axis="x", color=GRID, linewidth=0.6); ax.set_axisbelow(True)
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    lo_all = min(min(r["low"], r["high"]) for r in rows) / scale
    hi_all = max(max(r["low"], r["high"]) for r in rows) / scale
    pad = 0.12 * (hi_all - lo_all)
    ax.set_xlim(lo_all - pad, hi_all + pad)
    ax.legend(loc="lower right", frameon=False, fontsize=8.5)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, fname), dpi=160); plt.close(fig)


def d3_png(fname):
    lad = R["D3"]["mid"]["ladder"]; lo = R["D3"]["low"]["ladder"]; hi = R["D3"]["high"]["ladder"]
    mins = list(range(0, 61, 2))
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    picks = [(2, S1), (1, S2), (4, S3), (0, S4)]          # 275, 250, 350, 212
    for idx, col in picks:
        t, tl, th = lad[idx], lo[idx], hi[idx]
        y = [(t["inverter_usd"] + m * t["marginal_usd_per_min"]) / 1e6 for m in mins]
        yl = [(tl["inverter_usd"] + m * tl["marginal_usd_per_min"]) / 1e6 for m in mins]
        yh = [(th["inverter_usd"] + m * th["marginal_usd_per_min"]) / 1e6 for m in mins]
        ax.plot(mins, y, color=col, linewidth=2)
        short = {212: "212 MW · holds the fabric only", 250: "250 MW · holds 2 halls",
                 275: "275 MW · holds the checkpoint (D-1)", 350: "350 MW · holds 3 halls"}[t["mw"]]
        ax.text(mins[-1] + 0.8, y[-1], short, color=INK2,
                fontsize=8.3, va="center")
    ax.axvline(4, color=INK2, linewidth=1, linestyle=(0, (3, 3)))
    ax.text(4.4, ax.get_ylim()[1] * 0.96, "240 s checkpoint window", color=INK2, fontsize=8.3, va="top")
    ax.set_xlim(0, 60); ax.set_xlabel("minutes of ride-through at the held load (right-sized energy, no catalogue surplus)")
    ax.set_ylabel("inverter + battery energy, $M")
    ax.set_title("D3 — what each minute of safe-shutdown margin costs (mid inputs; low–high in the workbook)",
                 loc="left", fontsize=10.5)
    ax.grid(color=GRID, linewidth=0.6); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    fig.subplots_adjust(right=0.70, left=0.09, bottom=0.12)
    fig.savefig(os.path.join(HERE, fname), dpi=160); plt.close(fig)


def xlsx(fname):
    wb = Workbook(); hdr = Font(bold=True); fill = PatternFill("solid", fgColor="EDEDEA")

    def sheet(name, header, rows, widths=None):
        ws = wb.create_sheet(name)
        ws.append(header)
        for c in ws[1]: c.font = hdr; c.fill = fill
        for r in rows: ws.append(r)
        for i, w in enumerate(widths or [18] * len(header), 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = "A2"
        return ws

    wb.remove(wb.active)
    sheet("README", ["Track D economics model — read me"], [
        ["Source: trackd_model.py (Track D, 1 Oct 2026). Every input is a low–high range with a provenance class."],
        ["Ranges: stack-low/high = every input at one end at once (envelope); P10/P50/P90 = Monte Carlo, 4,000 draws, inputs independent and uniform (both assumptions)."],
        ["POLICY rows are chosen numbers, not model outputs: 8% discount rate, 60-yr reactor life, 30-yr gas life (F1 basis)."],
        ["Dollar basis: mixed source years, mostly 2024–2026 nominal; not escalated to a common year (see the research notes)."],
        ["IT equipment is NOT in the CAPEX totals; it is shown separately as a scale reference."],
    ], [140])
    sheet("Inputs", ["input", "low", "high", "unit", "provenance", "note"],
          [[k, v["low"], v["high"], v["unit"], v["prov"], v["note"]] for k, v in R["inputs"].items()],
          [18, 12, 12, 12, 16, 120])
    sheet("Policy", ["parameter", "value"], [[k, v] for k, v in R["policy"].items()], [20, 10])
    rows = []
    for k, v in R["D1b_capex"].items():
        d, a, rg = k.split("|"); t = v["total"]
        rows.append([d, a, rg, t["stack_low"] / 1e9, t["p10"] / 1e9, t["mid"] / 1e9, t["p90"] / 1e9, t["stack_high"] / 1e9,
                     v["per_unit_p10"]["per_mw_it"] / 1e6, v["per_unit_p90"]["per_mw_it"] / 1e6,
                     v["per_unit_p10"]["per_rack"] / 1e6, v["per_unit_p90"]["per_rack"] / 1e6,
                     v["per_unit_p10"]["per_gpu"], v["per_unit_p90"]["per_gpu"]])
    sheet("D1b CAPEX", ["reactor", "arch", "region", "stack-low $B", "P10 $B", "mid $B", "P90 $B", "stack-high $B",
                        "P10 $M/MW-IT", "P90 $M/MW-IT", "P10 $M/rack", "P90 $M/rack", "P10 $/GPU", "P90 $/GPU"],
          rows, [11, 6, 8] + [12] * 11)
    rows = [[k] + [round(vv / 1e6, 1) for vv in v["items_mid"].values()] for k, v in R["D1b_capex"].items()]
    sheet("D1b items (mid, $M)", ["case"] + list(next(iter(R["D1b_capex"].values()))["items_mid"].keys()), rows,
          [22] + [12] * 9)
    rows = []
    for k, v in R["D1c_interim"].items():
        for m, q in v.items():
            rows.append([k, m, q["p10"], q["mid"], q["p90"]])
    sheet("D1c interim (C)", ["reactor|region", "term", "P10", "mid", "P90"], rows, [20, 24, 16, 16, 16])
    rows = [[t["input"], t["low"], t["high"], t["swing"]] for t in R["D1d_tornado_capex"]["rows"]]
    sheet("D1d tornado CAPEX", ["input (NuScale, A, ERCOT)", "total at input low $", "total at input high $", "swing $"],
          rows, [30, 20, 20, 18])
    rows = [[t["input"], t["low"], t["high"], t["swing"]] for t in R["D1d_tornado_allin"]["rows"]]
    sheet("D1d tornado $-MWh", ["input (NuScale, A, ERCOT)", "$/MWh at low", "$/MWh at high", "swing"], rows, [30, 16, 16, 12])
    rows = []
    for d, v in R["D2a_lcoe"].items():
        for b, q in v.items():
            rows.append([d, b, q["p10"], q["mid"], q["p90"], q["stack_low"], q["stack_high"]])
    sheet("D2a LCOE", ["reactor", "basis", "P10", "mid", "P90", "stack-low", "stack-high"], rows, [11, 20, 10, 10, 10, 10, 10])
    rows = []
    for k, v in R["D2_allin"].items():
        e = v["energy_cost"]; g = v["lost_gpu_per_mwh"]
        rows.append([k, e["p10"], e["mid"], e["p90"], g["p10"], g["mid"], g["p90"]])
    sheet("D2 all-in $-MWh", ["reactor|region (arch A)", "energy P10", "energy mid", "energy P90",
                              "lost GPU P10", "lost GPU mid", "lost GPU P90"], rows, [20] + [12] * 6)
    rows = [[k] + [round(vv, 2) for vv in v["items_mid_per_mwh"].values()] for k, v in R["D2_allin"].items()]
    sheet("D2 items (mid, $-MWh)", ["case"] + list(next(iter(R["D2_allin"].values()))["items_mid_per_mwh"].keys()),
          rows, [18] + [12] * 11)
    rows = [[k, v["p10"], v["mid"], v["p90"]] for k, v in R["D2d_lost_gpu"].items()]
    sheet("D2d lost GPU $-yr", ["reactor|arch|checkpoint", "P10", "mid", "P90"], rows, [30, 16, 16, 16])
    rows = [[k, v["hot_spot_c"], v["V"], v["extra_equiv_h_per_yr"], v["life_fraction_per_yr"]] for k, v in R["D2c_t6"].items()]
    sheet("D2c T6 ageing", ["S6 frequency", "hot spot C (K=1.10, steady state)", "relative ageing V",
                            "extra equivalent h/yr", "life fraction/yr"], rows, [14, 28, 16, 20, 16])
    rows = []
    for which in ("low", "mid", "high"):
        for t in R["D3"][which]["ladder"]:
            rows.append([which, t["mw"], t["what"], t["inverter_usd"], t["held_facility_mw"],
                         t["marginal_usd_per_min"], t["minutes_on_installed"]])
    ws = sheet("D3 ride-through", ["inputs", "inverter MW", "what it holds", "inverter $", "held facility MW",
                                   "$ per extra minute", "minutes on installed energy"], rows, [8, 11, 60, 14, 14, 16, 18])
    ws.append([]); ws.append(["shed latency $ per ms (mid)", R["D3"]["mid"]["latency_usd_per_ms"]])
    ws.append(["rollback avoided per islanded event $ (mid)", R["D3"]["mid"]["rollback_value_per_event"]])
    for wsx in wb.worksheets:
        for row in wsx.iter_rows(min_row=2):
            for c in row:
                if isinstance(c.value, float):
                    c.number_format = "#,##0.00" if abs(c.value) < 1000 else "#,##0"
    wb.save(os.path.join(HERE, fname))


if __name__ == "__main__":
    tornado_png("D1d_tornado_capex", "D1-d — what moves total CAPEX (NuScale, architecture A, ERCOT)",
                "total CAPEX, $B (IT excluded)", 1e9, "trackd_tornado_capex.png")
    tornado_png("D1d_tornado_allin", "D1-d — what moves the all-in energy cost (NuScale, A, ERCOT)",
                "$/MWh consumed by the campus", 1.0, "trackd_tornado_allin.png")
    d3_png("trackd_d3_curve.png")
    xlsx("trackd_model.xlsx")
    print("written: trackd_model.xlsx, trackd_tornado_capex.png, trackd_tornado_allin.png, trackd_d3_curve.png")
