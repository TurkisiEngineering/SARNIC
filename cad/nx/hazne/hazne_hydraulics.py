#!/usr/bin/env python3
"""SARNIÇ S1 (SRN-S1) — Hazne (#7) Exact Hydraulic ΔP & O-Ring Verification.

Computes Darcy-Weisbach + minor-loss pressure drop of the exact milled channel
geometry in SRN-S1-HAZNE-001_manifold_body at 2.0 L/min (binding #5 bench flow)
and 3.70 L/min (quiet 3000 RPM operating flow), plus Parker/ISO 3601-2 static
face-seal O-ring compression and gland fill.
"""

from __future__ import annotations

import json
import math
from pathlib import Path


# Coolant properties at 35 C (matching docs/thermal.md & tools/loop_calc/loop_calc.py)
RHO = 994.0        # kg/m^3
MU = 0.720e-3      # Pa*s
EPS_PMMA = 2.0e-6  # m (CNC milled & vapor/flame-polished cast PMMA)


def darcy_f(re: float, rel_rough: float) -> float:
    """Haaland explicit approximation to Colebrook-White with laminar blend."""
    re_s = max(re, 1e-6)
    f_lam = 64.0 / re_s
    inv_sqrt_f = -1.8 * math.log10((rel_rough / 3.7) ** 1.11 + 6.9 / re_s)
    f_turb = 1.0 / (inv_sqrt_f ** 2)
    w = min(max((re_s - 2100.0) / (3500.0 - 2100.0), 0.0), 1.0)
    return (1.0 - w) * f_lam + w * f_turb


def segment_dp_kpa(
    q_lpm: float,
    width_mm: float,
    depth_mm: float,
    length_mm: float,
    k_minor: float,
    circular_dia_mm: float | None = None,
) -> dict[str, float]:
    """Return velocity, Re, f, major/minor/total dP (kPa) for one channel segment."""
    q_m3s = q_lpm / 60000.0
    if circular_dia_mm is not None:
        dh_m = circular_dia_mm / 1000.0
        area_m2 = math.pi * (dh_m ** 2) / 4.0
    else:
        w_m = width_mm / 1000.0
        d_m = depth_mm / 1000.0
        area_m2 = w_m * d_m
        dh_m = 2.0 * w_m * d_m / (w_m + d_m)

    v = q_m3s / area_m2
    re = RHO * v * dh_m / MU
    f = darcy_f(re, EPS_PMMA / dh_m)
    l_m = length_mm / 1000.0
    q_dyn = 0.5 * RHO * (v ** 2)
    dp_major = (f * (l_m / dh_m) * q_dyn) / 1000.0
    dp_minor = (k_minor * q_dyn) / 1000.0
    return {
        "area_mm2": round(area_m2 * 1e6, 2),
        "dh_mm": round(dh_m * 1000.0, 3),
        "v_m_s": round(v, 4),
        "re": round(re, 1),
        "f": round(f, 5),
        "dp_major_kpa": round(dp_major, 5),
        "dp_minor_kpa": round(dp_minor, 5),
        "dp_total_kpa": round(dp_major + dp_minor, 5),
    }


def evaluate_hazne() -> dict:
    """Evaluate all 4 milled circuits in SRN-S1-HAZNE-001."""
    # Exact centerline lengths & minor-loss K-factors from SRN-S1-HAZNE-001 geometry:
    #   All milled channels: 10.0 mm wide x 8.0 mm deep (A = 80.0 mm^2, D_h = 8.889 mm)
    #   Internal turns: R = 5.0..6.0 mm filleted 90-deg turns (K_bend = 0.55 per Idelchik/MLL)
    #   G1/4 port right-angle transitions into 10x8 channel: K_port = 0.50 each
    circuits = [
        {
            "id": "C1",
            "name": "DDC Volute Discharge -> P1 (Kemer GPU Inlet)",
            "width_mm": 10.0,
            "depth_mm": 8.0,
            "length_mm": 48.0,  # Volute exit (37,46) -> transfer (20,45) -> straight to P1 (-10,46)
            "n_bends_90": 1,    # Transfer step from rear volute to front channel
            "n_ports": 1,       # P1 G1/4 exit transition
            "k_minor": 1 * 0.55 + 1 * 0.50,
        },
        {
            "id": "C2",
            "name": "P2 (Kemer GPU Outlet) -> P3 (Sütun CPU Inlet)",
            "width_mm": 10.0,
            "depth_mm": 8.0,
            "length_mm": 40.0,  # P2 (-10,128) -> (+16,128) [26 mm] -> (+16,142) [14 mm]
            "n_bends_90": 1,    # 1x R6 filleted 90-deg bend at (+16,128)
            "n_ports": 2,       # P2 inlet + P3 outlet G1/4 transitions
            "k_minor": 1 * 0.55 + 2 * 0.50,
        },
        {
            "id": "C3",
            "name": "P4 (Sütun CPU Outlet) -> P5 (ST30 280 Rad Inlet)",
            "width_mm": 10.0,
            "depth_mm": 8.0,
            "length_mm": 87.0,  # P4 (+16,102) -> (-30,102) [46 mm] -> (-30,61) [41 mm]
            "n_bends_90": 1,    # 1x R6 filleted 90-deg bend at (-30,102)
            "n_ports": 2,       # P4 inlet + P5 outlet G1/4 transitions
            "k_minor": 1 * 0.55 + 2 * 0.50,
        },
        {
            "id": "C4a",
            "name": "P6 (ST30 280 Rad Outlet) -> Top Reservoir Entry",
            "width_mm": 10.0,
            "depth_mm": 8.0,
            "length_mm": 31.0,  # P6 (-30,131) straight up to reservoir floor Z=162
            "n_bends_90": 0,
            "n_ports": 1,       # P6 inlet + sudden expansion into reservoir (K=0.50 + 0.50)
            "k_minor": 1.00,
        },
        {
            "id": "C4b",
            "name": "Top Reservoir Under-Baffle -> Flooded Downcomer -> DDC Suction",
            "width_mm": 10.0,
            "depth_mm": 8.0,
            "length_mm": 107.0, # Reservoir floor Z=162 straight down at X=+37 to DDC eye Z=55
            "n_bends_90": 1,    # Smooth entry into DDC central suction eye (Ø12 mm bore)
            "n_ports": 1,       # Reservoir exit contraction (K=0.35) + DDC eye turn (K=0.55)
            "k_minor": 0.90,
        },
    ]

    flows = [2.0, 3.70, 3.785, 5.68]
    results_by_flow = {}
    for q in flows:
        seg_out = []
        tot_dp = 0.0
        tot_len = 0.0
        for c in circuits:
            s = segment_dp_kpa(q, c["width_mm"], c["depth_mm"], c["length_mm"], c["k_minor"])
            s["id"] = c["id"]
            s["name"] = c["name"]
            s["length_mm"] = c["length_mm"]
            s["k_minor"] = c["k_minor"]
            seg_out.append(s)
            tot_dp += s["dp_total_kpa"]
            tot_len += c["length_mm"]
        results_by_flow[f"{q:.3f}_lpm"] = {
            "flow_lpm": q,
            "total_channel_length_mm": round(tot_len, 1),
            "total_dp_kpa": round(tot_dp, 4),
            "total_dp_psi": round(tot_dp * 0.1450377, 4),
            "segments": seg_out,
        }

    # O-ring static face-seal sizing (Parker O-Ring Handbook / ISO 3601-2)
    cord_d = 2.00          # mm EPDM 70 Shore A
    groove_w = 2.65        # mm (+0.10 / -0.00)
    groove_d = 1.50        # mm (+/- 0.05)
    corner_r = 0.25        # mm bottom groove corner radius
    a_cord = math.pi * (cord_d / 2.0) ** 2
    a_groove_rect = groove_w * groove_d
    a_groove_fillet = a_groove_rect - 2.0 * (1.0 - math.pi / 4.0) * (corner_r ** 2)
    compression_pct = (cord_d - groove_d) / cord_d * 100.0
    fill_rect_pct = a_cord / a_groove_rect * 100.0
    fill_fillet_pct = a_cord / a_groove_fillet * 100.0

    # Reservoir clear volume calculation
    # Main chamber X in [-35, +42] (77 mm), Z in [162, 216] (54 mm), depth 12 mm (Y in [352, 364])
    # Minus air-trap baffle X in [+21, +26] (5 mm), Z in [174, 216] (42 mm), depth 12 mm
    # Minus 4x R6 corner fillets: 4 * (1 - pi/4) * 6^2 * 12
    res_gross_mm3 = (77.0 * 54.0 - 5.0 * 42.0 - 4.0 * (1.0 - math.pi / 4.0) * 36.0) * 12.0
    downcomer_mm3 = 10.0 * 8.0 * 107.0
    riser_mm3 = 10.0 * 8.0 * 31.0

    dp_2lpm = results_by_flow["2.000_lpm"]["total_dp_kpa"]
    budget_2lpm = 1.50

    summary = {
        "budget_2lpm_kpa": budget_2lpm,
        "dp_2lpm_kpa": dp_2lpm,
        "margin_vs_budget_pct": round((1.0 - dp_2lpm / budget_2lpm) * 100.0, 1),
        "verdict_hydraulics": "PASS" if dp_2lpm <= budget_2lpm else "FAIL",
        "flows": results_by_flow,
        "oring": {
            "material": "EPDM 70 Shore A (peroxide-cured, distilled water / glycol compatible)",
            "cord_dia_mm": cord_d,
            "groove_width_mm": groove_w,
            "groove_depth_mm": groove_d,
            "bottom_fillet_mm": corner_r,
            "compression_pct": round(compression_pct, 2),
            "compression_limit_pct": "20.0 - 30.0 (Parker static face seal)",
            "gland_fill_rect_pct": round(fill_rect_pct, 2),
            "gland_fill_fillet_pct": round(fill_fillet_pct, 2),
            "gland_fill_limit_pct": "<= 85.0 (Parker static face seal)",
            "verdict_oring": "PASS" if (20.0 <= compression_pct <= 30.0 and fill_fillet_pct <= 85.0) else "FAIL",
        },
        "reservoir": {
            "chamber_clear_ml": round(res_gross_mm3 / 1000.0, 2),
            "with_downcomer_and_riser_ml": round((res_gross_mm3 + downcomer_mm3 + riser_mm3) / 1000.0, 2),
            "z_span_mm": [162.0, 216.0],
            "rad_z_max_mm": 168.0,
            "highest_point_margin_mm": 48.0,
        },
    }
    return summary


def main() -> None:
    out_dir = Path(__file__).resolve().parents[3] / "_work" / "hazne"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = evaluate_hazne()
    out_json = out_dir / "hazne_hydraulics.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("=== SARNIC S1 — HAZNE (#7) HYDRAULIC & O-RING VERIFICATION ===")
    print(f"dP @ 2.00 L/min (bench): {summary['dp_2lpm_kpa']:.4f} kPa  (Budget <= {summary['budget_2lpm_kpa']:.2f} kPa) -> {summary['verdict_hydraulics']} ({summary['margin_vs_budget_pct']}% margin)")
    print(f"dP @ 3.70 L/min (3000 RPM quiet): {summary['flows']['3.700_lpm']['total_dp_kpa']:.4f} kPa")
    print(f"dP @ 3.785 L/min (1.0 GPM):       {summary['flows']['3.785_lpm']['total_dp_kpa']:.4f} kPa")
    print(f"dP @ 5.68 L/min (4500 RPM max):   {summary['flows']['5.680_lpm']['total_dp_kpa']:.4f} kPa")
    print(f"O-ring: {summary['oring']['compression_pct']}% compression, {summary['oring']['gland_fill_rect_pct']}% rect / {summary['oring']['gland_fill_fillet_pct']}% fillet gland fill -> {summary['oring']['verdict_oring']}")
    print(f"Reservoir clear volume: {summary['reservoir']['chamber_clear_ml']} mL (total column: {summary['reservoir']['with_downcomer_and_riser_ml']} mL)")
    print(f"Saved: {out_json}")


if __name__ == "__main__":
    main()
