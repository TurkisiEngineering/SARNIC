#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1) — Kemer RTX 5070 FE GPU Water Block Hydraulic Verification (Issue #10)

Computes pressure drop (ΔP) across Kemer v0.1 from 0.5 to 6.0 L/min using:
  1. Front-edge G1/4 BSPP terminal block (2x axial ISO 228-1 G1/4 ports, Ø10 mm internal
     feed/return passages, 90° manifold turns into coldplate)
  2. Integrated jet-plate divider over GB205 die (2.0 x 28.0 mm impingement slot, Cd = 0.72)
  3. Developing laminar rectangular microfin array over GB205 die (Shah & London 1978,
     37 channels x 0.40 mm wide x 2.50 mm tall across 30.0 mm width, split-flow L_half = 17.0 mm
     over 34.0 mm fin length)
  4. Parallel full-width 10.0 x 4.0 mm coolant channels sweeping 6x GDDR7 horseshoe and
     12-phase VRM zones (Darcy-Weisbach + bend/merge minor losses)

Verifies binding #5 acceptance budget:
  - ΔP <= 2.20 kPa (0.32 PSI) at 2.0 L/min bench flow
  - ΔP <= 6.50 kPa (0.94 PSI) at 1.0 GPM (3.785 L/min)

Usage:
  C:\\Users\\marya\\.venvs\\cadgenbench\\Scripts\\python.exe cad/nx/kemer/kemer_dp_check.py
"""
import json
import math
import os
import sys

# Coolant properties: distilled water + biocide/inhibitor at 35 °C (matches docs/thermal.md §3.2)
RHO = 994.0       # kg/m^3
MU = 7.20e-4      # Pa*s (0.720 mPa*s)
CP = 4178.0       # J/(kg*K)

# Kemer microfin geometry over GB205 die (exact match to SRN-S1-KEMER-001)
# 34.0 mm (along X_card) x 30.0 mm (along Y_card) fin field, 0.40 mm slots @ 0.80 mm pitch
N_CHANNELS = 37        # 37 slitting-saw slots across 30.0 mm Y-width (37 * 0.80 = 29.6 mm)
W_CH = 0.40e-3         # m (0.40 mm slitting saw kerf)
H_FIN = 2.50e-3        # m (2.50 mm fin height)
L_FIELD = 34.0e-3      # m (34.0 mm fin length along X_card)
L_HALF = L_FIELD / 2.0 # m (17.0 mm split-flow half-length from center jet divider)

# Integrated jet-plate impingement slot (in SRN-S1-KEMER-002)
W_JET = 2.00e-3        # m (2.0 mm slot width for low-restriction GPU block)
L_JET = 28.0e-3        # m (28.0 mm slot length across microfins)
CD_JET = 0.72          # chamfered rectangular slot discharge coefficient

# Parallel full-width GDDR7 + VRM sweeping channels (2 parallel branches after die exit)
# Each branch: 10.0 mm wide x 4.0 mm deep (A = 40 mm^2), L_branch = 135 mm average path
N_BRANCHES = 2
W_BR = 10.0e-3         # m
H_BR = 4.0e-3          # m
L_BR = 0.135           # m (sweeps GDDR7 horseshoe + VRM rail to front return header)
K_BR_MINOR = 2.2       # split (0.5) + 2x filleted 90° turns (2*0.55) + merge (0.6)

# Front-edge G1/4 BSPP terminal block & internal passages
D_PORT = 9.0e-3        # m (effective ID of G1/4 fitting bore & Ø10 mm terminal passage)
K_TERMINAL = 2.4       # inlet entry (0.5) + turn into jet feed (0.7) + return merge (0.7) + exit (0.5)

# Binding #5 budgets
DP_BUDGET_2LPM_KPA = 2.20
DP_BUDGET_1GPM_KPA = 6.50


def shah_london_f_re(alpha: float) -> float:
    """Fully-developed laminar Darcy (f * Re) for rectangular duct, alpha = min(w,h)/max(w,h)."""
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
    """Hagenbach incremental pressure-drop factor K(inf) for developing laminar rectangular duct."""
    return 0.674 + 1.35 * alpha - 0.59 * alpha**2


def darcy_friction_haaland(re: float, eps_over_d: float = 0.0005) -> float:
    """Haaland explicit approximation to Colebrook-White Darcy friction factor."""
    if re < 2300.0:
        return 64.0 / max(re, 1e-6)
    inv_sqrt_f = -1.8 * math.log10((eps_over_d / 3.7) ** 1.11 + 6.9 / re)
    return 1.0 / (inv_sqrt_f**2)


def calc_dp(q_lpm: float) -> dict:
    """Compute pressure drop breakdown at volumetric flow rate q_lpm [L/min]."""
    q_m3s = q_lpm / 60000.0

    # 1. Jet-plate impingement slot over GB205 die
    a_jet = W_JET * L_JET
    v_jet = q_m3s / a_jet
    dp_jet_pa = 0.5 * RHO * (v_jet / CD_JET) ** 2

    # 2. GB205 microfin array (center impingement splits flow 50/50 into two halves of length L_HALF)
    q_half = q_m3s / 2.0
    a_ch = W_CH * H_FIN
    v_ch = q_half / (N_CHANNELS * a_ch)
    d_h_fin = 2.0 * W_CH * H_FIN / (W_CH + H_FIN)
    re_fin = RHO * v_ch * d_h_fin / MU
    alpha_fin = min(W_CH, H_FIN) / max(W_CH, H_FIN)

    if re_fin < 2300.0:
        f_re = shah_london_f_re(alpha_fin)
        k_inf = shah_london_k_inf(alpha_fin)
        x_plus = L_HALF / (d_h_fin * max(re_fin, 1e-6))
        c_dev = 3.44 / math.sqrt(x_plus)
        f_fan_re = f_re / 4.0
        f_app_fan_re = (
            c_dev
            + (f_fan_re + k_inf / (4.0 * x_plus) - c_dev) / (1.0 + 0.00021 / (x_plus**2))
        )
        f_darcy_app = 4.0 * f_app_fan_re / max(re_fin, 1e-6)
        regime_fin = "laminar-dev"
    else:
        f_darcy_app = 0.3164 / (re_fin**0.25)
        regime_fin = "turbulent"

    dp_fin_fric_pa = f_darcy_app * (L_HALF / d_h_fin) * 0.5 * RHO * v_ch**2
    dp_fin_io_pa = 1.2 * 0.5 * RHO * v_ch**2
    dp_fin_pa = dp_fin_fric_pa + dp_fin_io_pa

    # 3. Parallel GDDR7 + VRM sweeping channels (2 parallel 10x4 mm channels)
    q_br = q_m3s / N_BRANCHES
    a_br = W_BR * H_BR
    v_br = q_br / a_br
    d_h_br = 2.0 * W_BR * H_BR / (W_BR + H_BR)
    re_br = RHO * v_br * d_h_br / MU
    if re_br < 2300.0:
        alpha_br = min(W_BR, H_BR) / max(W_BR, H_BR)
        f_br = shah_london_f_re(alpha_br) / max(re_br, 1e-6)
    else:
        f_br = darcy_friction_haaland(re_br, eps_over_d=5e-6 / d_h_br)
    dp_chan_pa = (f_br * (L_BR / d_h_br) + K_BR_MINOR) * 0.5 * RHO * v_br**2

    # 4. Front-edge G1/4 terminal block & port transitions
    a_port = math.pi * (D_PORT / 2.0) ** 2
    v_port = q_m3s / a_port
    dp_term_pa = K_TERMINAL * 0.5 * RHO * v_port**2

    dp_tot_pa = dp_jet_pa + dp_fin_pa + dp_chan_pa + dp_term_pa
    return {
        "flow_lpm": round(q_lpm, 3),
        "flow_gpm": round(q_lpm / 3.78541, 3),
        "v_jet_ms": round(v_jet, 3),
        "v_ch_ms": round(v_ch, 3),
        "re_fin": round(re_fin, 1),
        "re_br": round(re_br, 1),
        "regime_fin": regime_fin,
        "dp_jet_kpa": round(dp_jet_pa / 1000.0, 4),
        "dp_fin_kpa": round(dp_fin_pa / 1000.0, 4),
        "dp_chan_kpa": round(dp_chan_pa / 1000.0, 4),
        "dp_term_kpa": round(dp_term_pa / 1000.0, 4),
        "dp_total_kpa": round(dp_tot_pa / 1000.0, 4),
        "dp_total_psi": round(dp_tot_pa / 6894.757, 4),
    }


def main():
    flows = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.59, 3.785, 4.0, 4.5, 5.0, 5.5, 6.0]
    rows = [calc_dp(q) for q in flows]

    print("SARNIÇ S1 — Kemer RTX 5070 FE GPU Water Block Hydraulic Verification (#10)")
    print(f"Microfins: {N_CHANNELS} ch x {W_CH*1e3:.2f} mm w x {H_FIN*1e3:.2f} mm h, L_half={L_HALF*1e3:.1f} mm | "
          f"Jet: {W_JET*1e3:.1f}x{L_JET*1e3:.0f} mm (Cd={CD_JET}) | "
          f"GDDR7/VRM: {N_BRANCHES}x {W_BR*1e3:.0f}x{H_BR*1e3:.0f} mm")
    print("-" * 116)
    print(f"{'Q (L/min)':>9} {'Q (GPM)':>8} {'v_jet':>7} {'Re_fin':>7} {'Re_br':>7} "
          f"{'dP_jet':>8} {'dP_fin':>8} {'dP_chan':>8} {'dP_term':>8} {'dP_tot(kPa)':>12} {'dP(PSI)':>9}")
    print("-" * 116)
    for r in rows:
        print(f"{r['flow_lpm']:9.3f} {r['flow_gpm']:8.3f} {r['v_jet_ms']:7.3f} {r['re_fin']:7.1f} {r['re_br']:7.1f} "
              f"{r['dp_jet_kpa']:8.4f} {r['dp_fin_kpa']:8.4f} {r['dp_chan_kpa']:8.4f} {r['dp_term_kpa']:8.4f} "
              f"{r['dp_total_kpa']:12.4f} {r['dp_total_psi']:9.4f}")
    print("-" * 116)

    r_2 = calc_dp(2.0)
    r_op = calc_dp(3.59)
    r_1gpm = calc_dp(3.78541)
    pass_2 = r_2["dp_total_kpa"] <= DP_BUDGET_2LPM_KPA
    pass_1gpm = r_1gpm["dp_total_kpa"] <= DP_BUDGET_1GPM_KPA

    print(f"Bench Check @ 2.0 L/min : {r_2['dp_total_kpa']:.3f} kPa  (budget <= {DP_BUDGET_2LPM_KPA:.2f} kPa) -> {'PASS' if pass_2 else 'FAIL'}")
    print(f"Quiet Loop  @ 3.59 L/min: {r_op['dp_total_kpa']:.3f} kPa ({r_op['dp_total_psi']:.3f} PSI)")
    print(f"Ref   Check @ 1.0 GPM   : {r_1gpm['dp_total_kpa']:.3f} kPa ({r_1gpm['dp_total_psi']:.3f} PSI, budget <= {DP_BUDGET_1GPM_KPA:.2f} kPa) -> {'PASS' if pass_1gpm else 'FAIL'}")

    out_dir = os.path.dirname(os.path.abspath(__file__))
    summary = {
        "pass": bool(pass_2 and pass_1gpm),
        "dp_2lpm_kpa": r_2["dp_total_kpa"],
        "budget_2lpm_kpa": DP_BUDGET_2LPM_KPA,
        "margin_2lpm_pct": round((1.0 - r_2["dp_total_kpa"] / DP_BUDGET_2LPM_KPA) * 100.0, 1),
        "dp_359lpm_kpa": r_op["dp_total_kpa"],
        "dp_1gpm_kpa": r_1gpm["dp_total_kpa"],
        "dp_1gpm_psi": r_1gpm["dp_total_psi"],
        "budget_1gpm_kpa": DP_BUDGET_1GPM_KPA,
        "margin_1gpm_pct": round((1.0 - r_1gpm["dp_total_kpa"] / DP_BUDGET_1GPM_KPA) * 100.0, 1),
        "table": rows,
    }
    work_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(out_dir))), "_work", "kemer")
    os.makedirs(work_dir, exist_ok=True)
    with open(os.path.join(work_dir, "dp_result.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)

    if not (pass_2 and pass_1gpm):
        sys.exit(1)


if __name__ == "__main__":
    main()
