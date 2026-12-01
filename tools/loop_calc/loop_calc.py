"""SARNIÇ S1 (SRN-S1) — Loop Hydraulics & Thermal Budget Calculator.

Reads structured YAML parameters (either `tools/loop_calc/inputs_draft.yaml` or
the `loop:` section of `spec/params.yaml` via `--params`), solves:
  1. Pump H-Q curves (100%, quiet, ultra-quiet RPM via affinity laws)
  2. Component-by-component hydraulic pressure drop (nominal & worst-case budget)
  3. Operating point (flow rate Q, head H, coolant delta-T across loop)
  4. Radiator coolant-to-ambient delta-T vs fan RPM and case perforation OAR

Generates high-DPI plots in `docs/img/` and prints a full engineering summary.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq
import yaml


def val(node: Any) -> Any:
    """Extract `.value` from a params.yaml schema node, or return raw value."""
    if isinstance(node, dict) and "value" in node:
        return node["value"]
    return node


def load_loop_params(yaml_path: Path) -> dict[str, Any]:
    """Load the `loop:` section from inputs_draft.yaml or spec/params.yaml.

    When passed `spec/params.yaml` (which stores scalar targets/budgets rather than
    full curve tables), loads the model curves from sibling `inputs_draft.yaml` and
    overrides every matching scalar parameter from `spec/params.yaml`.
    """
    with yaml_path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if "loop" not in data:
        raise KeyError(f"Expected top-level 'loop:' key in {yaml_path}")
    loop = data["loop"]

    # Full model config (inputs_draft.yaml) already has coolant + heat_load + dp_budgets
    if "coolant" in loop and "heat_load" in loop and "dp_budgets" in loop:
        return loop

    # Otherwise overlay spec/params.yaml scalars onto the sibling model-curve baseline
    baseline_path = Path(__file__).resolve().parent / "inputs_draft.yaml"
    with baseline_path.open("r", encoding="utf-8") as f:
        base = yaml.safe_load(f)["loop"]

    if "design_heat_total" in loop:
        base["heat_load"]["design_total_w"] = loop["design_heat_total"]
    if "design_heat_gpu" in loop:
        base["heat_load"]["gpu_tgp_w"] = loop["design_heat_gpu"]
    if "design_heat_cpu" in loop:
        base["heat_load"]["cpu_sustained_w"] = loop["design_heat_cpu"]
    if "flow_target_min" in loop:
        base["pump"]["target_min_flow_lpm"] = loop["flow_target_min"]
    if "delta_t_coolant_ambient_max" in loop:
        base["heat_load"]["target_dt_revised_420w_c"] = loop["delta_t_coolant_ambient_max"]

    hyd = loop.get("hydraulics", {})
    if "dp_sutun_cpu" in hyd:
        base["dp_budgets"]["sutun_max_dp_kpa"] = hyd["dp_sutun_cpu"]
    if "dp_kemer_gpu" in hyd:
        base["dp_budgets"]["kemer_max_dp_kpa"] = hyd["dp_kemer_gpu"]
    if "dp_hazne_distro" in hyd:
        base["dp_budgets"]["hazne_max_dp_kpa"] = hyd["dp_hazne_distro"]

    clr = data.get("clearance", {})
    if "hose_id" in clr:
        base["hydraulics"]["tubing"]["id_mm"] = clr["hose_id"]

    return base


def darcy_friction_factor(re: np.ndarray, rel_roughness: float) -> np.ndarray:
    """Compute Darcy friction factor across laminar and turbulent regimes (Haaland)."""
    re_safe = np.maximum(re, 1e-6)
    f_lam = 64.0 / re_safe
    # Haaland explicit approximation to Colebrook-White
    inv_sqrt_f = -1.8 * np.log10((rel_roughness / 3.7) ** 1.11 + 6.9 / re_safe)
    f_turb = 1.0 / (inv_sqrt_f ** 2)
    # Smooth blend across transition Re in [2100, 3500]
    w = np.clip((re_safe - 2100.0) / (3500.0 - 2100.0), 0.0, 1.0)
    return (1.0 - w) * f_lam + w * f_turb


def dp_duct_kpa(
    q_lpm: np.ndarray,
    area_m2: float,
    dh_m: float,
    length_m: float,
    k_minor: float,
    roughness_m: float,
    rho: float,
    mu: float,
) -> np.ndarray:
    """Pressure drop (kPa) for a duct/channel/pipe with major + minor losses."""
    q_m3s = np.asarray(q_lpm, dtype=float) / 60000.0
    v = q_m3s / area_m2
    re = rho * v * dh_m / mu
    f = darcy_friction_factor(re, roughness_m / dh_m)
    dp_pa = (f * (length_m / dh_m) + k_minor) * 0.5 * rho * (v ** 2)
    return dp_pa / 1000.0


def dp_poly_kpa(q_lpm: np.ndarray, a: float, b: float) -> np.ndarray:
    """Quadratic + linear component restriction curve: dP = a*Q^2 + b*Q (kPa)."""
    q = np.asarray(q_lpm, dtype=float)
    return a * (q ** 2) + b * q


def build_pump_interpolator(
    q_pts: list[float], h_pts: list[float], rpm: float, max_rpm: float
) -> tuple[PchipInterpolator, float]:
    """Return PCHIP interpolator H(Q) [kPa] and free-flow Q_max [L/min] at given RPM."""
    scale = rpm / max_rpm
    q_scaled = np.asarray(q_pts, dtype=float) * scale
    h_scaled = np.asarray(h_pts, dtype=float) * (scale ** 2)
    interp = PchipInterpolator(q_scaled, h_scaled, extrapolate=False)
    return interp, float(q_scaled[-1])


def component_dp_breakdown(
    q_lpm: np.ndarray | float, loop: dict[str, Any], use_budget_limits: bool = False
) -> dict[str, np.ndarray]:
    """Compute per-component and total pressure drop (kPa) at flow rate(s) q_lpm."""
    q = np.asarray(q_lpm, dtype=float)
    rho = float(val(loop["coolant"]["density_kg_m3"]))
    mu = float(val(loop["coolant"]["viscosity_pa_s"]))

    # 1. Radiator (Alphacool ST30 280)
    rad = loop["radiator"]
    dp_rad = dp_poly_kpa(q, float(val(rad["dp_quad_a"])), float(val(rad["dp_lin_b"])))

    # 2. Sütun CPU block (#8)
    sut = loop["hydraulics"]["sutun_nominal"]
    dp_sutun = dp_poly_kpa(q, float(val(sut["dp_quad_a"])), float(val(sut["dp_lin_b"])))

    # 3. Kemer GPU block (#10)
    kem = loop["hydraulics"]["kemer_nominal"]
    dp_kemer = dp_poly_kpa(q, float(val(kem["dp_quad_a"])), float(val(kem["dp_lin_b"])))

    # 4. Hazne distro channels (#7)
    haz = loop["hydraulics"]["hazne_channels"]
    w_m = float(val(haz["width_mm"])) / 1000.0
    d_m = float(val(haz["depth_mm"])) / 1000.0
    area_haz = w_m * d_m
    dh_haz = 2.0 * w_m * d_m / (w_m + d_m)
    k_haz = (
        float(val(haz["n_90deg_bends"])) * float(val(haz["k_per_bend"]))
        + float(val(haz["n_port_transitions"])) * float(val(haz["k_per_port"]))
    )
    dp_hazne = dp_duct_kpa(
        q, area_haz, dh_haz, float(val(haz["length_m"])), k_haz, 2e-6, rho, mu
    )

    if use_budget_limits:
        # Scale Sütun, Kemer, and Hazne so each hits its exact max allowed dP at ref flow
        q_ref = float(val(loop["dp_budgets"]["reference_flow_lpm"]))
        b_sut = float(val(loop["dp_budgets"]["sutun_max_dp_kpa"]))
        b_kem = float(val(loop["dp_budgets"]["kemer_max_dp_kpa"]))
        b_haz = float(val(loop["dp_budgets"]["hazne_max_dp_kpa"]))

        nom_ref = component_dp_breakdown(q_ref, loop, use_budget_limits=False)
        dp_sutun = dp_sutun * (b_sut / float(nom_ref["sutun"]))
        dp_kemer = dp_kemer * (b_kem / float(nom_ref["kemer"]))
        dp_hazne = dp_hazne * (b_haz / float(nom_ref["hazne"]))

    # 5. Fittings (G1/4 straight + 90-degree rotary)
    fit = loop["hydraulics"]["fittings"]
    d_fit = float(val(fit["bore_id_mm"])) / 1000.0
    area_fit = np.pi * (d_fit ** 2) / 4.0
    k_fit = (
        float(val(fit["n_straight"])) * float(val(fit["k_straight"]))
        + float(val(fit["n_rotary_90"])) * float(val(fit["k_rotary_90"]))
    )
    q_m3s = q / 60000.0
    v_fit = q_m3s / area_fit
    dp_fittings = (k_fit * 0.5 * rho * (v_fit ** 2)) / 1000.0

    # 6. EPDM Tubing
    tub = loop["hydraulics"]["tubing"]
    d_tub = float(val(tub["id_mm"])) / 1000.0
    area_tub = np.pi * (d_tub ** 2) / 4.0
    dp_tubing = dp_duct_kpa(
        q,
        area_tub,
        d_tub,
        float(val(tub["length_m"])),
        0.0,
        float(val(tub["roughness_mm"])) / 1000.0,
        rho,
        mu,
    )

    dp_total = dp_rad + dp_sutun + dp_kemer + dp_hazne + dp_fittings + dp_tubing
    return {
        "radiator": dp_rad,
        "sutun": dp_sutun,
        "kemer": dp_kemer,
        "hazne": dp_hazne,
        "fittings": dp_fittings,
        "tubing": dp_tubing,
        "total": dp_total,
    }


def solve_operating_point(
    loop: dict[str, Any], rpm: float, use_budget_limits: bool = False
) -> dict[str, float]:
    """Find intersection of DDC pump curve at `rpm` with system resistance curve."""
    pump = loop["pump"]
    max_rpm = float(val(pump["max_rpm"]))
    pump_fn, q_max = build_pump_interpolator(
        val(pump["hq_curve_flow_lpm"]), val(pump["hq_curve_head_kpa"]), rpm, max_rpm
    )

    def residual(q: float) -> float:
        h_pump = float(pump_fn(q))
        dp_sys = float(component_dp_breakdown(q, loop, use_budget_limits)["total"])
        return h_pump - dp_sys

    q_op = float(brentq(residual, 1e-4, q_max - 1e-4))
    h_op = float(pump_fn(q_op))

    rho = float(val(loop["coolant"]["density_kg_m3"]))
    cp = float(val(loop["coolant"]["specific_heat_j_kgk"]))
    q_heat = float(val(loop["heat_load"]["design_total_w"]))
    m_dot = (q_op / 60000.0) * rho
    dt_loop = q_heat / (m_dot * cp)

    return {
        "rpm": rpm,
        "q_lpm": q_op,
        "q_gpm": q_op / 3.78541,
        "q_lph": q_op * 60.0,
        "head_kpa": h_op,
        "head_psi": h_op / 6.89476,
        "head_m_h2o": h_op / (rho * 9.80665 / 1000.0),
        "dt_loop_c": dt_loop,
    }


def plot_operating_point(loop: dict[str, Any], out_path: Path) -> None:
    """Generate 2-panel hydraulic operating point and dP breakdown chart."""
    pump = loop["pump"]
    max_rpm = float(val(pump["max_rpm"]))
    quiet_rpm = float(val(pump["quiet_rpm"]))
    uquiet_rpm = float(val(pump["ultra_quiet_rpm"]))
    min_flow = float(val(pump["target_min_flow_lpm"]))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4), dpi=300)
    fig.patch.set_facecolor("white")

    # --- Left Panel: Pump H-Q vs System Curves ---
    q_grid = np.linspace(0.0, 10.0, 300)
    sys_nom = component_dp_breakdown(q_grid, loop, use_budget_limits=False)["total"]
    sys_bud = component_dp_breakdown(q_grid, loop, use_budget_limits=True)["total"]

    pump_configs = [
        (max_rpm, "DDC 4.2 @ 4500 RPM (100%)", "#1f77b4", "-"),
        (quiet_rpm, "DDC 4.2 @ 3000 RPM (Quiet 67%)", "#2ca02c", "-"),
        (uquiet_rpm, "DDC 4.2 @ 2500 RPM (Ultra-Quiet 56%)", "#17becf", "--"),
    ]

    for rpm, label, color, ls in pump_configs:
        pfn, q_max = build_pump_interpolator(
            val(pump["hq_curve_flow_lpm"]), val(pump["hq_curve_head_kpa"]), rpm, max_rpm
        )
        q_p = np.linspace(0.0, min(q_max, 10.0), 200)
        ax1.plot(q_p, pfn(q_p), color=color, linestyle=ls, linewidth=2.0, label=label)

    ax1.plot(q_grid, sys_nom, color="#d62728", linewidth=2.3, label="System Curve (Nominal)")
    ax1.plot(
        q_grid,
        sys_bud,
        color="#ff7f0e",
        linewidth=2.0,
        linestyle="-.",
        label="System Curve (Max dP Budget)",
    )

    # Mark operating points with explicit non-overlapping annotation offsets
    op_specs = [
        (max_rpm, False, "o", "#1f77b4", (0.25, -6.0)),
        (quiet_rpm, False, "s", "#2ca02c", (0.45, 2.8)),
        (quiet_rpm, True, "D", "#ff7f0e", (-1.85, 5.0)),
        (uquiet_rpm, False, "^", "#17becf", (0.45, -5.2)),
    ]
    for rpm, use_bud, marker, color, (dx, dy) in op_specs:
        op = solve_operating_point(loop, rpm, use_bud)
        ax1.scatter([op["q_lpm"]], [op["head_kpa"]], color=color, marker=marker, s=65, zorder=6, edgecolor="black", linewidth=0.7)
        tag = f"{op['q_lpm']:.2f} L/min\n({op['head_kpa']:.1f} kPa)"
        ax1.annotate(
            tag,
            xy=(op["q_lpm"], op["head_kpa"]),
            xytext=(op["q_lpm"] + dx, op["head_kpa"] + dy),
            fontsize=7.8,
            fontweight="bold" if (rpm == quiet_rpm and not use_bud) else "normal",
            color="#222222",
            bbox={"boxstyle": "round,pad=0.2", "facecolor": "white", "edgecolor": "none", "alpha": 0.8},
            arrowprops={"arrowstyle": "->", "color": "#555555", "lw": 0.8},
        )

    ax1.axvline(min_flow, color="#555555", linestyle=":", linewidth=1.5, label=f"Min Target ({min_flow:.1f} L/min / 0.5 GPM)")
    ax1.axvspan(0, min_flow, color="#d62728", alpha=0.06)

    ax1.set_xlim(0, 9.0)
    ax1.set_ylim(0, 56)
    ax1.set_xlabel("Volumetric Flow Rate, Q (L/min)", fontsize=10, fontweight="bold")
    ax1.set_ylabel("Pressure Head / Drop, ΔP (kPa)", fontsize=10, fontweight="bold")
    ax1.set_title("DDC 4.2 PWM Pump Curve vs. SARNIÇ S1 System Curve", fontsize=11, fontweight="bold")
    ax1.grid(True, linestyle="--", alpha=0.35)
    ax1.legend(loc="upper right", fontsize=7.6, framealpha=0.92)

    # Secondary x-axis for GPM
    ax1_top = ax1.secondary_xaxis("top", functions=(lambda x: x / 3.78541, lambda x: x * 3.78541))
    ax1_top.set_xlabel("Flow Rate (GPM)", fontsize=9)

    # --- Right Panel: Component dP Breakdown ---
    op_quiet = solve_operating_point(loop, quiet_rpm, False)
    q_ref = float(val(loop["dp_budgets"]["reference_flow_lpm"]))

    bd_ref_nom = component_dp_breakdown(q_ref, loop, False)
    bd_ref_bud = component_dp_breakdown(q_ref, loop, True)
    bd_quiet_nom = component_dp_breakdown(op_quiet["q_lpm"], loop, False)

    labels = [
        f"Design Ref\n({q_ref:.1f} L/min)\nNominal",
        f"Design Ref\n({q_ref:.1f} L/min)\nMax Budget",
        f"Quiet Op Pt\n({op_quiet['q_lpm']:.2f} L/min)\nNominal",
    ]
    fit = loop["hydraulics"]["fittings"]
    tub = loop["hydraulics"]["tubing"]
    n_str = int(val(fit["n_straight"]))
    n_r90 = int(val(fit["n_rotary_90"]))
    tub_len = float(val(tub["length_m"]))
    tub_id = float(val(tub["id_mm"]))
    comps = [
        ("sutun", "Sütun CPU Block (#8)", "#e15759"),
        ("kemer", "Kemer GPU Block (#10)", "#f28e2b"),
        ("fittings", f"G1/4 Fittings ({n_str} str + {n_r90}×90°)", "#edc948"),
        ("hazne", "Hazne Distro Channels (#7)", "#4e79a7"),
        ("radiator", "Alphacool ST30 280 Rad", "#59a14f"),
        ("tubing", f"EPDM Tubing ({tub_len:.2f} m, {tub_id:.0f} mm ID)", "#b07aa1"),
    ]

    x = np.arange(len(labels))
    bottoms = np.zeros(len(labels))
    for key, cname, color in comps:
        vals = np.array([float(bd_ref_nom[key]), float(bd_ref_bud[key]), float(bd_quiet_nom[key])])
        ax2.bar(x, vals, width=0.52, bottom=bottoms, label=cname, color=color, edgecolor="white", linewidth=0.6)
        bottoms += vals

    for idx, tot in enumerate(bottoms):
        ax2.text(idx, tot + 0.45, f"{tot:.2f} kPa\n({tot/6.89476:.2f} PSI)", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=9)
    ax2.set_ylim(0, max(bottoms) * 1.20)
    ax2.set_ylabel("Component Pressure Drop, ΔP (kPa)", fontsize=10, fontweight="bold")
    ax2.set_title("Hydraulic Pressure Drop Breakdown", fontsize=11, fontweight="bold")
    ax2.grid(True, axis="y", linestyle="--", alpha=0.35)
    ax2.legend(loc="upper left", fontsize=7.8, framealpha=0.92)

    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def plot_radiator_thermal(loop: dict[str, Any], out_path: Path) -> None:
    """Generate 2-panel radiator delta-T vs RPM and acoustic/coolant temp chart."""
    rad = loop["radiator"]
    hl = loop["heat_load"]

    rpms = np.asarray(val(rad["thermal_curve_rpm"]), dtype=float)
    w10k = np.asarray(val(rad["thermal_curve_w_per_10k"]), dtype=float)
    dba = np.asarray(val(rad["fan_noise_dba"]), dtype=float)

    q_design = float(val(hl["design_total_w"]))
    q_cad = float(val(hl["typical_cad_w"]))
    t_amb = float(val(hl["ambient_c"]))
    t_max = float(val(hl["max_coolant_c"]))

    oar = rad["oar_derating"]
    f_100 = float(val(oar["open_bench_100pct"]))
    f_60 = float(val(oar["mesh_60pct"]))
    f_45 = float(val(oar["perf_45pct"]))
    f_35 = float(val(oar["restricted_35pct"]))

    rpm_fine = np.linspace(rpms[0], rpms[-1], 250)
    w10k_fn = PchipInterpolator(rpms, w10k)
    dba_fn = PchipInterpolator(rpms, dba)

    dt_100 = (q_design / (w10k_fn(rpm_fine) * f_100)) * 10.0
    dt_60 = (q_design / (w10k_fn(rpm_fine) * f_60)) * 10.0
    dt_45 = (q_design / (w10k_fn(rpm_fine) * f_45)) * 10.0
    dt_35 = (q_design / (w10k_fn(rpm_fine) * f_35)) * 10.0
    dt_cad_60 = (q_cad / (w10k_fn(rpm_fine) * f_60)) * 10.0

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4), dpi=300)
    fig.patch.set_facecolor("white")

    # --- Left Panel: Delta-T vs RPM ---
    ax1.plot(rpm_fine, dt_100, color="#1f77b4", linewidth=2.2, label="420 W — Open Bench (100% OAR)")
    ax1.plot(rpm_fine, dt_60, color="#2ca02c", linewidth=2.4, label="420 W — Mesh Panel (≥60% OAR, Rec.)")
    ax1.plot(rpm_fine, dt_45, color="#ff7f0e", linewidth=2.0, linestyle="--", label="420 W — Standard Perf (45% OAR)")
    ax1.plot(rpm_fine, dt_35, color="#d62728", linewidth=2.0, linestyle=":", label="420 W — Restrictive Panel (35% OAR)")
    ax1.plot(rpm_fine, dt_cad_60, color="#9467bd", linewidth=2.0, linestyle="-.", label="200 W Typical CAD (60% OAR)")

    ax1.axhline(10.0, color="#2ca02c", linestyle="--", linewidth=1.2, alpha=0.8)
    ax1.text(1980, 10.4, "Initial #5 Target (ΔT = 10 °C) — unreachable at 420 W", ha="right", va="bottom", fontsize=7.6, color="#1e7a1e", fontweight="bold")

    ax1.axhline(20.0, color="#ff7f0e", linestyle="--", linewidth=1.2, alpha=0.8)
    ax1.text(620, 19.4, "Recommended 420 W Target (ΔT ≤ 20 °C → 45 °C coolant)", ha="left", va="top", fontsize=7.6, color="#c45c00", fontweight="bold")

    ax1.axhline(t_max - t_amb, color="#d62728", linestyle="-", linewidth=1.3, alpha=0.85)
    ax1.text(1980, (t_max - t_amb) + 0.5, f"Max Safe Limit (ΔT = {t_max - t_amb:.0f} °C → {t_max:.0f} °C coolant)", ha="right", va="bottom", fontsize=7.6, color="#b01e1e", fontweight="bold")
    ax1.axhspan(t_max - t_amb, 48, color="#d62728", alpha=0.07)

    ax1.set_xlim(600, 2000)
    ax1.set_ylim(5, 42)
    ax1.set_xlabel("2× 140×25 mm Fan Speed (RPM)", fontsize=10, fontweight="bold")
    ax1.set_ylabel("Coolant-to-Ambient ΔT (°C)", fontsize=10, fontweight="bold")
    ax1.set_title("Alphacool NexXxoS ST30 280mm: ΔT vs. Fan RPM", fontsize=11, fontweight="bold")
    ax1.grid(True, linestyle="--", alpha=0.35)
    ax1.legend(loc="upper right", fontsize=7.6, framealpha=0.92)

    # --- Right Panel: Coolant Temp (25 C amb) & Fan Noise (dBA) ---
    t_cool_60 = t_amb + dt_60
    t_cool_cad_60 = t_amb + dt_cad_60
    noise_fine = dba_fn(rpm_fine)

    l1, = ax2.plot(rpm_fine, t_cool_60, color="#2ca02c", linewidth=2.3, label="Coolant Temp @ 420 W (60% OAR, 25 °C amb)")
    l2, = ax2.plot(rpm_fine, t_cool_cad_60, color="#9467bd", linewidth=2.0, linestyle="-.", label="Coolant Temp @ 200 W CAD (60% OAR)")
    ax2.axhline(60.0, color="#8c1515", linestyle="-", linewidth=1.3)
    ax2.text(620, 60.5, "DDC Pump / PMMA Hard Limit (60 °C)", fontsize=7.8, color="#8c1515", fontweight="bold")
    ax2.axhline(50.0, color="#d62728", linestyle="--", linewidth=1.2)
    ax2.text(620, 50.5, "Design Coolant Ceiling (50 °C)", fontsize=7.8, color="#b01e1e")

    ax2.set_xlim(600, 2000)
    ax2.set_ylim(30, 65)
    ax2.set_xlabel("2× 140×25 mm Fan Speed (RPM)", fontsize=10, fontweight="bold")
    ax2.set_ylabel("Steady-State Coolant Temperature (°C)", fontsize=10, fontweight="bold", color="#1e7a1e")
    ax2.tick_params(axis="y", labelcolor="#1e7a1e")
    ax2.grid(True, linestyle="--", alpha=0.35)

    ax2_r = ax2.twinx()
    l3, = ax2_r.plot(rpm_fine, noise_fine, color="#333333", linewidth=2.0, linestyle="--", label="Est. 2×140 mm Fan Noise (dBA @ 1 m)")
    ax2_r.set_ylabel("Estimated Acoustic Output (dBA @ 1 m)", fontsize=10, fontweight="bold", color="#333333")
    ax2_r.set_ylim(15, 50)

    # Highlight quiet acoustic zone
    ax2.axvspan(800, 1200, color="#2ca02c", alpha=0.08)
    ax2.text(1000, 31.2, "Quiet Zone\n(≤28 dBA)", ha="center", va="bottom", fontsize=8, color="#1e7a1e", fontweight="bold")

    ax2.set_title("Coolant Temperature & Acoustic Trade-off (60% OAR)", fontsize=11, fontweight="bold")
    lines = [l1, l2, l3]
    ax2.legend(lines, [l.get_label() for l in lines], loc="upper right", fontsize=7.6, framealpha=0.92)

    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def print_summary(loop: dict[str, Any]) -> None:
    """Print full verified engineering summary table to stdout."""
    pump = loop["pump"]
    rad = loop["radiator"]
    hl = loop["heat_load"]

    max_rpm = float(val(pump["max_rpm"]))
    quiet_rpm = float(val(pump["quiet_rpm"]))
    uquiet_rpm = float(val(pump["ultra_quiet_rpm"]))
    q_ref = float(val(loop["dp_budgets"]["reference_flow_lpm"]))

    print("=== SARNIC S1 LOOP HYDRAULICS & THERMAL SUMMARY ===\n")

    print("--- 1. Operating Points ---")
    for label, rpm, use_bud in [
        ("100% PWM (4500 RPM) - Nominal", max_rpm, False),
        ("Quiet (3000 RPM) - Nominal", quiet_rpm, False),
        ("Quiet (3000 RPM) - Max dP Budget", quiet_rpm, True),
        ("Ultra-Quiet (2500 RPM) - Nominal", uquiet_rpm, False),
        ("Ultra-Quiet (2500 RPM) - Max dP Budget", uquiet_rpm, True),
    ]:
        op = solve_operating_point(loop, rpm, use_bud)
        print(
            f"  {label:40s}: Q = {op['q_lpm']:5.2f} L/min ({op['q_gpm']:4.2f} GPM, {op['q_lph']:5.0f} L/h) | "
            f"H = {op['head_kpa']:5.2f} kPa ({op['head_psi']:4.2f} PSI, {op['head_m_h2o']:4.2f} m) | "
            f"dT_loop(420W) = {op['dt_loop_c']:4.2f} C"
        )

    print(f"\n--- 2. Component dP Breakdown at {q_ref:.1f} L/min & Quiet Op Point ---")
    op_q = solve_operating_point(loop, quiet_rpm, False)
    bd_2 = component_dp_breakdown(q_ref, loop, False)
    bd_2b = component_dp_breakdown(q_ref, loop, True)
    bd_op = component_dp_breakdown(op_q["q_lpm"], loop, False)
    bd_1gpm = component_dp_breakdown(3.78541, loop, False)
    for k in ["sutun", "kemer", "hazne", "radiator", "fittings", "tubing", "total"]:
        pct = 100.0 * float(bd_op[k]) / float(bd_op["total"])
        print(
            f"  {k:10s}: @2.0L/min nom={float(bd_2[k]):5.2f} kPa | @2.0L/min bud={float(bd_2b[k]):5.2f} kPa | "
            f"@1.0GPM nom={float(bd_1gpm[k]):5.2f} kPa ({float(bd_1gpm[k])/6.89476:4.2f} PSI) | "
            f"@QuietOp({op_q['q_lpm']:.2f})={float(bd_op[k]):5.2f} kPa ({pct:4.1f}%)"
        )

    print("\n--- 3. Radiator Thermal Performance (Alphacool ST30 280mm) ---")
    rpms = val(rad["thermal_curve_rpm"])
    w10k = val(rad["thermal_curve_w_per_10k"])
    dba = val(rad["fan_noise_dba"])
    q_des = float(val(hl["design_total_w"]))
    q_des_pump = q_des + float(val(hl["pump_heat_quiet_w"]))
    q_cad = float(val(hl["typical_cad_w"]))
    f_60 = float(val(rad["oar_derating"]["mesh_60pct"]))
    f_45 = float(val(rad["oar_derating"]["perf_45pct"]))
    f_35 = float(val(rad["oar_derating"]["restricted_35pct"]))

    print(
        f"  {'RPM':>5s} | {'W/10K':>5s} | {'dBA':>4s} | {'dT@420W(100%)':>13s} | "
        f"{'dT@420W(60%)':>12s} | {'dT@430W(60%)':>12s} | {'dT@420W(45%)':>12s} | {'dT@420W(35%)':>12s} | {'dT@200W(60%)':>12s}"
    )
    for r, w, n in zip(rpms, w10k, dba):
        dt100 = (q_des / w) * 10.0
        dt60 = (q_des / (w * f_60)) * 10.0
        dt60p = (q_des_pump / (w * f_60)) * 10.0
        dt45 = (q_des / (w * f_45)) * 10.0
        dt35 = (q_des / (w * f_35)) * 10.0
        dtcad = (q_cad / (w * f_60)) * 10.0
        print(
            f"  {r:5.0f} | {w:5.1f} | {n:4.1f} | {dt100:11.1f} C | "
            f"{dt60:10.1f} C | {dt60p:10.1f} C | {dt45:10.1f} C | {dt35:10.1f} C | {dtcad:10.1f} C"
        )

    # Solve RPM needed for dT = 20 C at 420 W (100% and 60% OAR) and dT = 10 C at 200 W (60% OAR)
    w_fn = PchipInterpolator(np.asarray(rpms, dtype=float), np.asarray(w10k, dtype=float))
    for label, heat, oar_f, dt_tgt in [
        ("dT=20 C @ 420 W (100% OAR)", q_des, 1.0, 20.0),
        ("dT=20 C @ 420 W (60% OAR)", q_des, f_60, 20.0),
        ("dT=20 C @ 420 W (45% OAR)", q_des, f_45, 20.0),
        ("dT=10 C @ 200 W (60% OAR)", q_cad, f_60, 10.0),
    ]:
        req_w10k = heat / (dt_tgt / 10.0) / oar_f
        if req_w10k <= w10k[-1] and req_w10k >= w10k[0]:
            r_req = float(brentq(lambda r: float(w_fn(r)) - req_w10k, rpms[0], rpms[-1]))
            print(f"  Required RPM for {label:30s}: {r_req:6.0f} RPM")
        else:
            print(f"  Required RPM for {label:30s}: UNREACHABLE in [600, 2000] RPM (needs {req_w10k:.0f} W/10K)")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="SARNIÇ S1 loop hydraulics & thermal calculator.")
    parser.add_argument(
        "--params",
        type=Path,
        default=Path(__file__).resolve().parent / "inputs_draft.yaml",
        help="Path to YAML file containing top-level `loop:` block (default: inputs_draft.yaml).",
    )
    parser.add_argument(
        "--img-dir",
        type=Path,
        default=repo_root / "docs" / "img",
        help="Output directory for PNG plots (default: docs/img).",
    )
    args = parser.parse_args()

    loop = load_loop_params(args.params)
    print_summary(loop)

    plot_operating_point(loop, args.img_dir / "loop_operating_point.png")
    plot_radiator_thermal(loop, args.img_dir / "radiator_dt_vs_rpm.png")
    print(f"\nSaved plots to:\n  {args.img_dir / 'loop_operating_point.png'}\n  {args.img_dir / 'radiator_dt_vs_rpm.png'}")


if __name__ == "__main__":
    main()
