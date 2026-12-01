#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1) — Sütun CPU Water Block Hydraulic Verification (Issue #8)

Computes pressure drop (ΔP) across Sütun from 0.5 to 6.0 L/min using:
  1. Jet-plate impingement slot orifice loss (1.2 x 32.0 mm slot, Cd = 0.68)
  2. Developing laminar rectangular microfin channel loss (Shah & London 1978,
     47 channels x 0.40 mm wide x 2.50 mm tall, split center-impingement L_half = 19.0 mm)
  3. G1/4 BSPP inlet/outlet port + return manifold minor losses (ID = 9.0 mm)

Verifies binding #5 acceptance budget:
  - ΔP <= 2.50 kPa at 2.0 L/min bench flow
  - ΔP <= 7.50 kPa (1.09 PSI) at 1.0 GPM (3.785 L/min)

Usage:
  C:\\Users\\marya\\.venvs\\cadgenbench\\Scripts\\python.exe cad/nx/sutun/sutun_dp_check.py
"""
import json
import math
import os
import sys

# Coolant properties: distilled water + biocide/inhibitor at 35 °C (matches docs/thermal.md §3.2)
RHO = 994.0       # kg/m^3
MU = 7.20e-4      # Pa*s (0.720 mPa*s)
CP = 4178.0       # J/(kg*K)

# Sütun geometry (exact match to SRN-S1-SUTUN-001 & SRN-S1-SUTUN-002)
N_CHANNELS = 47        # 47 slitting-saw passes @ 0.80 mm pitch across 38.0 mm field
W_CH = 0.40e-3         # m (0.40 mm slitting saw kerf)
H_FIN = 2.50e-3        # m (2.50 mm fin height)
L_FIELD = 38.0e-3      # m (38.0 mm microfin length)
L_HALF = L_FIELD / 2.0 # m (19.0 mm split-flow half-length from center impingement)

# Jet-plate impingement slot (in SUTUN-002 / 304SS jet insert)
W_JET = 1.20e-3        # m (1.20 mm slot width)
L_JET = 32.0e-3        # m (32.0 mm slot length)
CD_JET = 0.68          # sharp-edged rectangular slot discharge coefficient

# G1/4 BSPP ports & return manifolds
D_PORT = 9.0e-3        # m (effective ID of G1/4 fitting bore)
K_PORTS_MANIFOLD = 3.2 # inlet entry (0.5) + impingement turn (1.0) + return merge/bends (1.2) + exit (0.5)

# Binding #5 budgets
DP_BUDGET_2LPM_KPA = 2.50
DP_BUDGET_1GPM_KPA = 7.50


def shah_london_f_re(alpha: float) -> float:
    """Fully-developed laminar Poiseuille number (f_Darcy * Re) for rectangular duct, alpha = min(w,h)/max(w,h)."""
    a = alpha
    return 96.0 * (
        1.0
        - 1.3553 * a
        + 1.9467 * a**2
        - 1.7012 * a**3
        + 0.9564 * a**4
        - 0.2537 * a**5
    )


def shah_london_k_inf(alpha: float) -> float:
    """Hagenbach incremental pressure-drop factor K(inf) for developing laminar flow in rectangular duct."""
    # Interpolated from Shah & London (1978) Table 42 (alpha=0: 0.674, 0.2: 0.931, 0.5: 1.28, 1.0: 1.43)
    return 0.674 + 1.35 * alpha - 0.59 * alpha**2


def calc_dp(q_lpm: float) -> dict:
    """Compute pressure drop breakdown at volumetric flow rate q_lpm [L/min]."""
    q_m3s = q_lpm / 60000.0

    # 1. Jet-plate impingement slot (orifice / sudden contraction + expansion into fin crest)
    a_jet = W_JET * L_JET
    v_jet = q_m3s / a_jet
    # Orifice head loss: dP = (rho / 2) * (v_jet / Cd)^2 * (1 - beta^4), beta^4 << 1
    dp_jet_pa = 0.5 * RHO * (v_jet / CD_JET) ** 2

    # 2. Microfin channels (center impingement splits flow 50/50 into two halves of length L_HALF)
    q_half = q_m3s / 2.0
    a_ch = W_CH * H_FIN
    a_tot_half = N_CHANNELS * a_ch
    v_ch = q_half / a_tot_half
    d_h = 2.0 * W_CH * H_FIN / (W_CH + H_FIN)
    re_ch = RHO * v_ch * d_h / MU
    alpha = min(W_CH, H_FIN) / max(W_CH, H_FIN)

    if re_ch < 2300.0:
        f_re = shah_london_f_re(alpha)
        k_inf = shah_london_k_inf(alpha)
        x_plus = L_HALF / (d_h * max(re_ch, 1e-6))
        # Shah (1978) apparent friction factor in developing laminar region
        c_dev = 3.44 / math.sqrt(x_plus)
        f_app_re = (
            c_dev
            + (f_re + k_inf / (4.0 * x_plus) - c_dev) / (1.0 + 0.00021 / (x_plus**2))
        )
        # Note: Shah (1978) uses Fanning f -> Darcy f = 4 * f_Fanning; f_re above is Darcy (96 for plates)
        # Convert f_re to Fanning (divide by 4), compute f_app_Fanning, then multiply by 4:
        f_fan_re = f_re / 4.0
        f_app_fan_re = (
            c_dev
            + (f_fan_re + k_inf / (4.0 * x_plus) - c_dev) / (1.0 + 0.00021 / (x_plus**2))
        )
        f_darcy_app = 4.0 * f_app_fan_re / max(re_ch, 1e-6)
        regime = "laminar-developing"
    else:
        # Blasius smooth turbulent fallback if high flow
        f_darcy_app = 0.3164 / (re_ch**0.25)
        regime = "turbulent"

    # Microchannel friction + entry/exit minor loss (K_io = 1.2 for fin array entry/exit)
    dp_fin_fric_pa = f_darcy_app * (L_HALF / d_h) * 0.5 * RHO * v_ch**2
    dp_fin_io_pa = 1.2 * 0.5 * RHO * v_ch**2
    dp_fin_pa = dp_fin_fric_pa + dp_fin_io_pa

    # 3. G1/4 ports & split return manifolds
    a_port = math.pi * (D_PORT / 2.0) ** 2
    v_port = q_m3s / a_port
    dp_port_pa = K_PORTS_MANIFOLD * 0.5 * RHO * v_port**2

    dp_tot_pa = dp_jet_pa + dp_fin_pa + dp_port_pa
    return {
        "flow_lpm": round(q_lpm, 3),
        "flow_gpm": round(q_lpm / 3.78541, 3),
        "v_jet_ms": round(v_jet, 3),
        "v_ch_ms": round(v_ch, 3),
        "re_ch": round(re_ch, 1),
        "regime": regime,
        "dp_jet_kpa": round(dp_jet_pa / 1000.0, 4),
        "dp_fin_kpa": round(dp_fin_pa / 1000.0, 4),
        "dp_port_kpa": round(dp_port_pa / 1000.0, 4),
        "dp_total_kpa": round(dp_tot_pa / 1000.0, 4),
        "dp_total_psi": round(dp_tot_pa / 6894.757, 4),
    }


def main():
    flows = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 3.70, 3.785, 4.0, 4.5, 5.0, 5.5, 6.0]
    rows = [calc_dp(q) for q in flows]

    print("SARNIÇ S1 — Sütun CPU Water Block Hydraulic Verification (#8)")
    print(f"Microfins: {N_CHANNELS} ch x {W_CH*1e3:.2f} mm w x {H_FIN*1e3:.2f} mm h, L_half={L_HALF*1e3:.1f} mm | "
          f"Jet slot: {W_JET*1e3:.2f} x {L_JET*1e3:.1f} mm (Cd={CD_JET})")
    print("-" * 102)
    print(f"{'Q (L/min)':>9} {'Q (GPM)':>8} {'v_jet':>7} {'v_ch':>7} {'Re_ch':>7} "
          f"{'dP_jet':>8} {'dP_fin':>8} {'dP_port':>8} {'dP_tot(kPa)':>12} {'dP(PSI)':>9}")
    print("-" * 102)
    for r in rows:
        print(f"{r['flow_lpm']:9.3f} {r['flow_gpm']:8.3f} {r['v_jet_ms']:7.3f} {r['v_ch_ms']:7.3f} {r['re_ch']:7.1f} "
              f"{r['dp_jet_kpa']:8.4f} {r['dp_fin_kpa']:8.4f} {r['dp_port_kpa']:8.4f} {r['dp_total_kpa']:12.4f} {r['dp_total_psi']:9.4f}")
    print("-" * 102)

    r_2 = calc_dp(2.0)
    r_1gpm = calc_dp(3.78541)
    pass_2 = r_2["dp_total_kpa"] <= DP_BUDGET_2LPM_KPA
    pass_1gpm = r_1gpm["dp_total_kpa"] <= DP_BUDGET_1GPM_KPA

    print(f"Bench Check @ 2.0 L/min : {r_2['dp_total_kpa']:.3f} kPa  (budget <= {DP_BUDGET_2LPM_KPA:.2f} kPa) -> {'PASS' if pass_2 else 'FAIL'}")
    print(f"Ref   Check @ 1.0 GPM   : {r_1gpm['dp_total_kpa']:.3f} kPa ({r_1gpm['dp_total_psi']:.3f} PSI, budget <= {DP_BUDGET_1GPM_KPA:.2f} kPa) -> {'PASS' if pass_1gpm else 'FAIL'}")

    out_dir = os.path.dirname(os.path.abspath(__file__))
    summary = {
        "pass": bool(pass_2 and pass_1gpm),
        "dp_2lpm_kpa": r_2["dp_total_kpa"],
        "budget_2lpm_kpa": DP_BUDGET_2LPM_KPA,
        "margin_2lpm_pct": round((1.0 - r_2["dp_total_kpa"] / DP_BUDGET_2LPM_KPA) * 100.0, 1),
        "dp_1gpm_kpa": r_1gpm["dp_total_kpa"],
        "dp_1gpm_psi": r_1gpm["dp_total_psi"],
        "budget_1gpm_kpa": DP_BUDGET_1GPM_KPA,
        "table": rows,
    }
    work_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(out_dir))), "_work", "sutun")
    os.makedirs(work_dir, exist_ok=True)
    with open(os.path.join(work_dir, "dp_result.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)

    if not (pass_2 and pass_1gpm):
        sys.exit(1)


if __name__ == "__main__":
    main()
