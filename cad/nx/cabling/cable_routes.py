#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1) — Master 3D Cable Route Definitions (Issue #11)

Single source of truth for:
  - cad/nx/cabling/build_cabling.py (Siemens NX 2206 native .prt / AP242 .stp)
  - cad/nx/cabling/check_cabling.py (OCP/BRep clearance & bend-radius verification)
  - cad/nx/cabling/render_cabling.py (PyVista 3D render -> docs/img/cabling_routes.png)

All coordinates are in the locked #4 Skeleton Assembly Case Coordinate Frame (mm):
  Origin (0, 0, 0) = Spine mid-plane (X=0), Rear Plate inner (Y=0), Bottom inner (Z=0)
  +X = Chamber A (Board + Sütun + PSU + DDC)
  -X = Chamber B (GPU/Kemer + ST30 280 Rad + 2x140 Fans)
  +Y = Rear (0) -> Front (376)
  +Z = Bottom (0) -> Top (232)

Each route is defined by control waypoints and an explicit fillet radius R_bend >= R_min
at every interior corner, producing an exact G1-continuous Line+Arc 3D path with
analytically guaranteed bend radii and exact straight sections (e.g. >=35 mm 12V-2x6 exit).
"""
from __future__ import annotations

import math
from typing import Any


CABLE_ROUTES: list[dict[str, Any]] = [
    {
        "id": "CBL-01",
        "name": "CBL-01_AC_MAINS",
        "signal": "AC Mains 230V/115V (L/N/PE)",
        "od_mm": 7.5,
        "r_min_mm": 25.0,
        "r_bend_mm": 26.0,
        "awg": "3x16 AWG (H05VV-F)",
        "color": "#e63946",
        "conn_a": "Schurter 6100-3 C14 (Rear Plate)",
        "conn_b": "Right-Angle IEC C13 (SFX-L PSU Top)",
        "zone": "Upper Chamber A spine channel (Z~219, X~14, clears HOSE_3 X>=30)",
        # Exits rear C14 boot at (40, 50, 211), sweeps cleanly into Spine-side upper channel (X=14, Z=219),
        # runs straight above ITX board (Z_max=190.6) & PSU (Z_max=208), enters right-angle C13 hood at (18, 240, 219)
        # (PSU top C14 socket is directly beneath at (18, 240, 208)).
        "waypoints": [
            (40.0, 50.0, 211.0),
            (14.0, 100.0, 219.0),
            (14.0, 212.0, 219.0),
            (18.0, 240.0, 219.0),
        ],
        "extra_terminations_mm": 55.0,  # C14 rear boot + right-angle C13 hood + strain relief
    },
    {
        "id": "CBL-02",
        "name": "CBL-02_ATX_24PIN",
        "signal": "24-pin ATX Main Power",
        "od_mm": 11.0,
        "r_min_mm": 18.0,
        "r_bend_mm": 20.0,
        "awg": "16/18 AWG Silicone Unsleeved",
        "color": "#f4a261",
        "conn_a": "PSU Modular 24-pin (18+10)",
        "conn_b": "Mini-ITX 24-pin ATX Header",
        "zone": "PSU modular zone -> Spine +X forward-to-rear (X=15..22, Z=44->110)",
        # Stays at X<=22 to clear HOSE_4 (X>=29.55), Z>=44 to clear ENV-12b (Z<=9)
        "waypoints": [
            (22.0, 215.0, 78.0),
            (22.0, 215.0, 44.0),
            (15.0, 162.0, 44.0),
            (12.0, 162.0, 110.0),
        ],
        "extra_terminations_mm": 25.0,
    },
    {
        "id": "CBL-03",
        "name": "CBL-03_EPS_8PIN",
        "signal": "8-pin EPS12V CPU Power",
        "od_mm": 7.5,
        "r_min_mm": 18.0,
        "r_bend_mm": 20.0,
        "awg": "16 AWG Silicone Unsleeved",
        "color": "#e9c46a",
        "conn_a": "PSU Modular 8-pin CPU",
        "conn_b": "Mini-ITX 8-pin EPS12V Header",
        "zone": "PSU modular zone -> Spine +X upper channel (X=11, Z=202) -> ITX top-rear",
        "waypoints": [
            (16.0, 200.0, 78.0),
            (16.0, 200.0, 36.0),
            (11.0, 156.0, 36.0),
            (11.0, 156.0, 202.0),
            (11.0, 48.0, 202.0),
            (12.0, 22.0, 175.0),
        ],
        "extra_terminations_mm": 20.0,
    },
    {
        "id": "CBL-04",
        "name": "CBL-04_GPU_12V2X6",
        "signal": "12V-2x6 (16-pin GPU 600W)",
        "od_mm": 9.0,
        "r_min_mm": 25.0,
        "r_bend_mm": 26.0,
        "awg": "16 AWG 600W (12+4 pin)",
        "color": "#2a9d8f",
        "conn_a": "RTX 5070 FE Recessed +45° 12V-2x6",
        "conn_b": "PSU Modular 12V-2x6 (ATX 3.1)",
        "zone": "Ch B (>=35 mm straight +45 deg exit) -> Spine lower pass-through -> PSU mod",
        # Strictly straight along +45 deg (0, +0.7071, +0.7071) from (-15, 141, 118) to (-15, 180, 157) = 55.2 mm
        # Gentle 45-deg bend into (-15, 226, 157) -> drops at Y=226 (11.5 mm clear of HOSE_1/2 Y>=242, 25.5 mm clear of Rad)
        # Crosses Spine lower cable slot at Z=28 into Ch A (X=22, Y=266) -> PSU modular face (22, 266, 78).
        "waypoints": [
            (-15.0, 141.0, 118.0),
            (-15.0, 180.0, 157.0),
            (-15.0, 226.0, 132.0),
            (-15.0, 226.0, 28.0),
            (22.0, 266.0, 28.0),
            (22.0, 266.0, 78.0),
        ],
        "extra_terminations_mm": 25.0,
        "straight_exit_check": {
            "start": (-15.0, 141.0, 118.0),
            "axis": (0.0, math.sqrt(0.5), math.sqrt(0.5)),
            "min_straight_mm": 35.0,
        },
    },
    {
        "id": "CBL-05A",
        "name": "CBL-05A_DDC_PWR",
        "signal": "DDC Pump 12V Power (SATA/Molex)",
        "od_mm": 4.5,
        "r_min_mm": 12.0,
        "r_bend_mm": 15.0,
        "awg": "18 AWG 2-core",
        "color": "#ff9f1c",
        "conn_a": "DDC 4.2 Motor Rear (SATA/Molex)",
        "conn_b": "PSU Modular 6-pin Peripheral",
        "zone": "Chamber A lower-front under PSU (Z~46, Y=306->248)",
        "waypoints": [
            (37.0, 306.0, 55.0),
            (24.0, 276.0, 46.0),
            (24.0, 248.0, 46.0),
            (24.0, 248.0, 78.0),
        ],
        "extra_terminations_mm": 20.0,
    },
    {
        "id": "CBL-05B",
        "name": "CBL-05B_DDC_PWM",
        "signal": "DDC Pump 4-pin PWM + Tach",
        "od_mm": 3.5,
        "r_min_mm": 10.0,
        "r_bend_mm": 14.0,
        "awg": "24 AWG 2-wire",
        "color": "#fb8500",
        "conn_a": "DDC 4.2 4-pin PWM Tail",
        "conn_b": "Mini-ITX AIO_PUMP 4-pin Header",
        "zone": "DDC rear -> Spine +X lower channel (X=11, Z=22) -> ITX pump header",
        "waypoints": [
            (32.0, 306.0, 48.0),
            (11.0, 286.0, 22.0),
            (11.0, 150.0, 22.0),
            (12.0, 150.0, 155.0),
        ],
        "extra_terminations_mm": 15.0,
    },
    {
        "id": "CBL-06A",
        "name": "CBL-06A_FAN_PWM_MAIN",
        "signal": "2x140 mm Fan PWM Splitter (Main + Rear Fan)",
        "od_mm": 4.5,
        "r_min_mm": 12.0,
        "r_bend_mm": 14.0,
        "awg": "24 AWG 4-wire PWM",
        "color": "#457b9d",
        "conn_a": "Rear 140 mm Fan (ENV-07 Rear)",
        "conn_b": "Mini-ITX CHA_FAN 4-pin Header",
        "zone": "Bottom Chamber B channel (Z=14, below fans Z>=26 & rad Z>=24) -> Spine cutout -> ITX",
        "waypoints": [
            (-88.0, 87.5, 22.5),
            (-88.0, 118.0, 14.0),
            (-88.0, 152.0, 14.0),
            (12.0, 152.0, 14.0),
            (12.0, 152.0, 140.0),
        ],
        "extra_terminations_mm": 20.0,
    },
    {
        "id": "CBL-06B",
        "name": "CBL-06B_FAN_PWM_FRONT",
        "signal": "Front 140 mm Fan PWM Branch (to Splitter Y-node)",
        "od_mm": 3.5,
        "r_min_mm": 12.0,
        "r_bend_mm": 14.0,
        "awg": "24 AWG 4-wire PWM",
        "color": "#1d3557",
        "conn_a": "Front 140 mm Fan (ENV-07 Front)",
        "conn_b": "PWM Splitter Y-Junction (-88, 152, 14)",
        "zone": "Bottom Chamber B channel (Z=14, X=-88)",
        "waypoints": [
            (-88.0, 227.5, 22.5),
            (-88.0, 197.0, 14.0),
            (-88.0, 152.0, 14.0),
        ],
        "extra_terminations_mm": 15.0,
    },
    {
        "id": "CBL-07A",
        "name": "CBL-07A_FIO_SWITCH",
        "signal": "Front Power Switch + Ring LED (4-wire)",
        "od_mm": 4.0,
        "r_min_mm": 12.0,
        "r_bend_mm": 15.0,
        "awg": "24 AWG 4-wire Twisted",
        "color": "#9b5de5",
        "conn_a": "E-Switch PV6 16 mm Vandal Switch (Front Plate)",
        "conn_b": "Mini-ITX F_PANEL Header (PWR_SW + PWR_LED)",
        "zone": "Upper Chamber B above rad (Z=205, X=-78) -> Spine upper slot (Y=173) -> ITX F_PANEL",
        "waypoints": [
            (-78.0, 340.0, 205.0),
            (-78.0, 173.0, 205.0),
            (12.0, 173.0, 205.0),
            (12.0, 165.0, 36.0),
        ],
        "extra_terminations_mm": 25.0,
    },
    {
        "id": "CBL-07B",
        "name": "CBL-07B_FIO_USBC",
        "signal": "Front USB-C 10Gbps (USB 3.2 Gen 2 Type-E)",
        "od_mm": 6.0,
        "r_min_mm": 20.0,
        "r_bend_mm": 22.0,
        "awg": "30/24 AWG Shielded Coaxial",
        "color": "#00bbf9",
        "conn_a": "Panel-Mount USB-C Bulkhead (Front Plate)",
        "conn_b": "Mini-ITX USB 3.2 Gen 2 Type-E (Key-A 20-pin)",
        "zone": "Upper Chamber B above rad (Z=192, X=-56) -> Spine upper slot (Y=174) -> ITX Type-E",
        "waypoints": [
            (-56.0, 348.0, 205.0),
            (-56.0, 315.0, 192.0),
            (-56.0, 174.0, 192.0),
            (12.0, 174.0, 192.0),
            (12.0, 164.0, 132.0),
        ],
        "extra_terminations_mm": 30.0,
    },
    {
        "id": "CBL-08",
        "name": "CBL-08_PCIE_RISER",
        "signal": "PCIe 4.0 x16 Twin-Ax Riser (180 mm)",
        "od_mm": 6.0,
        "r_min_mm": 10.0,
        "r_bend_mm": 10.0,
        "awg": "30 AWG Shielded Twin-Ax Ribbon",
        "color": "#6c757d",
        "conn_a": "Mini-ITX PCIe 4.0 x16 Slot (Z=30.25)",
        "conn_b": "RTX 5070 FE PCIe x16 Edge (Z=18.0)",
        "zone": "Spine bottom cutout (Y in [40, 160], Z in [0, 20], R=10.0 mm retention clamp)",
        # 180 mm commercial double-reverse riser folds cleanly under Spine bottom cutout (Z=7.5)
        "waypoints": [
            (12.0, 100.0, 30.25),
            (12.0, 100.0, 7.5),
            (-15.0, 100.0, 7.5),
            (-15.0, 100.0, 18.0),
        ],
        "extra_terminations_mm": 125.0,  # Commercial 180 mm overall length incl. twin-ax slack + PCB headers
    },
]


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _norm(a):
    return math.sqrt(_dot(a, a))


def _unit(a):
    n = _norm(a)
    if n < 1e-9:
        return (0.0, 0.0, 0.0)
    return (a[0] / n, a[1] / n, a[2] / n)


def build_filleted_segments(waypoints: list[tuple[float, float, float]], r_bend: float):
    """Convert 3D polyline waypoints into exact G1-continuous Line + Circular Arc segments."""
    n = len(waypoints)
    if n < 2:
        return []
    if n == 2:
        L = _norm(_sub(waypoints[1], waypoints[0]))
        return [{"type": "line", "p0": waypoints[0], "p1": waypoints[1], "length": L}]

    cutbacks = [0.0] * n
    radii = [0.0] * n
    seg_lens = [_norm(_sub(waypoints[i + 1], waypoints[i])) for i in range(n - 1)]

    for i in range(1, n - 1):
        u_in = _unit(_sub(waypoints[i - 1], waypoints[i]))
        u_out = _unit(_sub(waypoints[i + 1], waypoints[i]))
        cos_theta = max(-0.999999, min(0.999999, _dot(u_in, u_out)))
        theta = math.acos(cos_theta)
        if math.pi - theta < 1e-3:
            continue
        tan_half = math.tan(theta / 2.0)
        t_req = r_bend / tan_half
        # Endpoint segments have only 1 fillet (up to 96% usable); interior segments share 2 fillets (48% each)
        lim_in = (0.96 if i == 1 else 0.48) * seg_lens[i - 1]
        lim_out = (0.96 if i == n - 2 else 0.48) * seg_lens[i]
        t_eff = min(t_req, lim_in, lim_out)
        r_eff = t_eff * tan_half
        cutbacks[i] = t_eff
        radii[i] = r_eff

    segments = []
    cur_pt = waypoints[0]

    for i in range(1, n - 1):
        p_prev = waypoints[i - 1]
        p_cur = waypoints[i]
        p_next = waypoints[i + 1]
        t_eff = cutbacks[i]
        r_eff = radii[i]

        if t_eff < 1e-4 or r_eff < 1e-4:
            L = _norm(_sub(p_cur, cur_pt))
            if L > 1e-4:
                segments.append({"type": "line", "p0": cur_pt, "p1": p_cur, "length": L})
            cur_pt = p_cur
            continue

        u_in = _unit(_sub(p_prev, p_cur))
        u_out = _unit(_sub(p_next, p_cur))
        p_start = _add(p_cur, _scale(u_in, t_eff))
        p_end = _add(p_cur, _scale(u_out, t_eff))

        L = _norm(_sub(p_start, cur_pt))
        if L > 1e-4:
            segments.append({"type": "line", "p0": cur_pt, "p1": p_start, "length": L})

        bis = _unit(_add(u_in, u_out))
        cos_theta = max(-0.999999, min(0.999999, _dot(u_in, u_out)))
        theta = math.acos(cos_theta)
        sin_half = math.sin(theta / 2.0)
        dist_center = r_eff / sin_half
        center = _add(p_cur, _scale(bis, dist_center))
        p_mid = _add(center, _scale(bis, -r_eff))
        sweep_angle = math.pi - theta
        arc_len = r_eff * sweep_angle

        segments.append({
            "type": "arc",
            "p0": p_start,
            "p_mid": p_mid,
            "p1": p_end,
            "center": center,
            "radius": r_eff,
            "length": arc_len,
        })
        cur_pt = p_end

    L = _norm(_sub(waypoints[-1], cur_pt))
    if L > 1e-4:
        segments.append({"type": "line", "p0": cur_pt, "p1": waypoints[-1], "length": L})

    return segments


def route_metrics(route: dict[str, Any]) -> dict[str, Any]:
    """Compute total path length, BOM length (incl. terminations), min bend radius, straight exit."""
    segs = build_filleted_segments(route["waypoints"], route["r_bend_mm"])
    path_len = sum(s["length"] for s in segs)
    bom_len = path_len + float(route.get("extra_terminations_mm", 0.0))
    arc_radii = [s["radius"] for s in segs if s["type"] == "arc"]
    min_r = min(arc_radii) if arc_radii else float("inf")
    first_straight = segs[0]["length"] if segs and segs[0]["type"] == "line" else 0.0
    return {
        "segments": segs,
        "path_length_mm": path_len,
        "bom_length_mm": bom_len,
        "min_bend_radius_mm": min_r,
        "first_straight_mm": first_straight,
    }


if __name__ == "__main__":
    all_pass = True
    for r in CABLE_ROUTES:
        m = route_metrics(r)
        ok_r = m["min_bend_radius_mm"] >= r["r_min_mm"] - 1e-3
        ok_s = True
        if "straight_exit_check" in r:
            ok_s = m["first_straight_mm"] >= r["straight_exit_check"]["min_straight_mm"]
        if not (ok_r and ok_s):
            all_pass = False
        print(f"{r['id']:7s} {r['name']:22s} | Path={m['path_length_mm']:5.1f} mm (BOM~{m['bom_length_mm']:5.0f} mm) | "
              f"R_act={m['min_bend_radius_mm']:5.1f} mm (min {r['r_min_mm']:4.1f}) {'PASS' if ok_r else 'FAIL'} | "
              f"1st_str={m['first_straight_mm']:5.1f} mm {'PASS' if ok_s else 'FAIL'}")
    print("\nOVERALL BEND & STRAIGHT CHECK:", "PASS" if all_pass else "FAIL")
