#!/usr/bin/env python3
"""Build SARNIC S1 reference envelopes ENV-01 through ENV-07 in Siemens NX 2206.

Re-runnable headless NXOpen Python journal. Reads all master dimensions from
``spec/params.yaml`` (using PyYAML when available, or a built-in pure-Python
subset parser for NX 2206's embedded Python 3.10), creates parametric native
``.prt`` files with named NX expressions, exports AP242 ``.stp`` files via
``nxf.step_export``, and writes a machine-readable ``result.json``.

Usage (via nx-journal-core launcher):
    $env:NXJ_MAX_PARALLEL = '3'
    & C:/Users/marya/.claude/skills/nx-journal-core/scripts/run_journal.ps1 `
        -Script cad/nx/env/build_env_01_07.py `
        -WorkDir _work/env_01_07 `
        -JArgs 'D:/NX_MCP_WORKSPACE/sarnic_wt/issue-3-env-part1/spec/params.yaml','D:/NX_MCP_WORKSPACE/sarnic_wt/issue-3-env-part1/ref/envelopes','D:/NX_MCP_WORKSPACE/sarnic_wt/issue-3-env-part1/_work/env_01_07' `
        -TimeoutSec 900
"""

import math
import os
import re
import sys
import traceback

sys.path.insert(0, os.environ.get("NXH_DIR", r"C:\Users\marya\.claude\skills\nx-journal-core\scripts"))
import NXOpen
import NXOpen.Features
import nxh
import nxf


# ---------------------------------------------------------------------------
# Pure-Python YAML loader for spec/params.yaml (no PyYAML required in NX)
# ---------------------------------------------------------------------------
def _parse_scalar(raw):
    s = raw.strip()
    if not s or s.lower() == "null" or s == "~":
        return None
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        return s[1:-1]
    # Strip trailing inline comment outside quotes
    if "#" in s:
        s = s.split("#", 1)[0].strip()
    if not s or s.lower() == "null":
        return None
    if s.lower() == "true":
        return True
    if s.lower() == "false":
        return False
    try:
        if "." in s or "e" in s.lower():
            return float(s)
        return int(s)
    except ValueError:
        return s


def load_params(yaml_path):
    """Load spec/params.yaml into a nested dict."""
    try:
        import yaml  # type: ignore
        with open(yaml_path, "r", encoding="utf-8") as fh:
            return yaml.safe_load(fh)
    except Exception:
        pass

    root = {}
    stack = [(-1, root)]
    with open(yaml_path, "r", encoding="utf-8") as fh:
        for raw_line in fh:
            stripped = raw_line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            indent = len(raw_line) - len(raw_line.lstrip(" "))
            if ":" not in stripped:
                continue
            key, rest = stripped.split(":", 1)
            key = key.strip()
            rest_stripped = rest.strip()
            while len(stack) > 1 and indent <= stack[-1][0]:
                stack.pop()
            parent = stack[-1][1]
            if not rest_stripped or rest_stripped.startswith("#"):
                child = {}
                parent[key] = child
                stack.append((indent, child))
            else:
                parent[key] = _parse_scalar(rest)
    return root


def pget(params, dot_path, default=None):
    cur = params
    for k in dot_path.split("."):
        if not isinstance(cur, dict) or k not in cur:
            if default is not None:
                return default
            raise KeyError("Missing parameter path: %s" % dot_path)
        cur = cur[k]
    if isinstance(cur, dict) and "value" in cur:
        val = cur["value"]
        return default if val is None else val
    return cur


# ---------------------------------------------------------------------------
# Common part finalization & verification helper
# ---------------------------------------------------------------------------
def finalize_part(part, prt_path, stp_path, expected_solids=None):
    nxh.update()
    errs = nxh.feature_errors(part)
    solids = nxh.solids(part)
    body_reports = []
    all_ok = (len(errs) == 0)
    if expected_solids is not None and len(solids) != expected_solids:
        all_ok = False

    overall_min = [1e9, 1e9, 1e9]
    overall_max = [-1e9, -1e9, -1e9]
    total_vol = 0.0

    for idx, b in enumerate(solids):
        bb = nxh.bbox(b)
        vol = nxh.volume(part, b)
        ok = nxh.body_ok(part, b)
        if not ok:
            all_ok = False
        total_vol += vol
        for i in range(3):
            overall_min[i] = min(overall_min[i], bb[i])
            overall_max[i] = max(overall_max[i], bb[i + 3])
        body_reports.append({
            "index": idx,
            "name": b.Name or ("BODY_%d" % idx),
            "bbox": [round(v, 4) for v in bb],
            "size": [round(bb[3] - bb[0], 4), round(bb[4] - bb[1], 4), round(bb[5] - bb[2], 4)],
            "volume_mm3": round(vol, 3),
            "body_ok": ok,
        })

    nxh.save(part)
    if os.path.exists(stp_path):
        os.remove(stp_path)
    nxf.step_export(part, stp_path, ap242=True, save=True, timeout=180)
    stp_size = os.path.getsize(stp_path) if os.path.exists(stp_path) else 0
    if stp_size < 1024:
        all_ok = False

    overall_bbox = [round(v, 4) for v in (overall_min + overall_max)]
    overall_size = [round(overall_max[i] - overall_min[i], 4) for i in range(3)]

    return {
        "prt": prt_path,
        "stp": stp_path,
        "stp_bytes": stp_size,
        "solid_count": len(solids),
        "feature_errors": errs,
        "overall_bbox": overall_bbox,
        "overall_size": overall_size,
        "total_volume_mm3": round(total_vol, 3),
        "bodies": body_reports,
        "pass": all_ok,
    }


def make_block_body(part, name, origin, size):
    before = set(b.Tag for b in nxh.solids(part))
    nxh.block(part, origin, size)
    after = [b for b in nxh.solids(part) if b.Tag not in before]
    body = after[-1]
    body.SetName(name)
    return body


# ---------------------------------------------------------------------------
# ENV-01: Mini-ITX Motherboard
# ---------------------------------------------------------------------------
def build_env_01(params, out_dir):
    name = "ENV-01_mini_itx_board"
    prt_path = os.path.join(out_dir, name + ".prt")
    stp_path = os.path.join(out_dir, name + ".stp")
    nxh.close_all()
    part = nxh.new_part(prt_path)

    bw = float(pget(params, "board.width_x"))
    bd = float(pget(params, "board.depth_y"))
    pt = float(pget(params, "board.pcb_thickness"))
    hd = float(pget(params, "board.mounting_holes.pcb_hole_dia"))
    hc = (float(pget(params, "board.mounting_holes.hole_c_x")), float(pget(params, "board.mounting_holes.hole_c_y")))
    hf = (float(pget(params, "board.mounting_holes.hole_f_x")), float(pget(params, "board.mounting_holes.hole_f_y")))
    hh = (float(pget(params, "board.mounting_holes.hole_h_x")), float(pget(params, "board.mounting_holes.hole_h_y")))
    hj = (float(pget(params, "board.mounting_holes.hole_j_x")), float(pget(params, "board.mounting_holes.hole_j_y")))
    io_w = float(pget(params, "board.io_aperture.width_y"))
    io_h = float(pget(params, "board.io_aperture.height_z"))
    io_y0 = hc[1] + 7.52  # Intel Mini-ITX Addendum v2.0 Fig 3/4: 7.52 mm from Hole C
    io_z0 = -2.24         # Intel Mini-ITX Addendum v2.0 Fig 4: 2.24 mm below PCB bottom
    io_depth = 28.0

    # Master expressions
    nxh.expr(part, "board_width_x", bw, "mm", "board.width_x")
    nxh.expr(part, "board_depth_y", bd, "mm", "board.depth_y")
    nxh.expr(part, "pcb_thickness", pt, "mm", "board.pcb_thickness")
    nxh.expr(part, "mtg_hole_dia", hd, "mm", "board.mounting_holes.pcb_hole_dia")
    nxh.expr(part, "hole_c_x", hc[0], "mm", "board.mounting_holes.hole_c_x")
    nxh.expr(part, "hole_c_y", hc[1], "mm", "board.mounting_holes.hole_c_y")
    nxh.expr(part, "hole_f_x", hf[0], "mm", "board.mounting_holes.hole_f_x")
    nxh.expr(part, "hole_f_y", hf[1], "mm", "board.mounting_holes.hole_f_y")
    nxh.expr(part, "hole_h_x", hh[0], "mm", "board.mounting_holes.hole_h_x")
    nxh.expr(part, "hole_h_y", hh[1], "mm", "board.mounting_holes.hole_h_y")
    nxh.expr(part, "hole_j_x", hj[0], "mm", "board.mounting_holes.hole_j_x")
    nxh.expr(part, "hole_j_y", hj[1], "mm", "board.mounting_holes.hole_j_y")
    nxh.expr(part, "io_aperture_w", io_w, "mm", "board.io_aperture.width_y")
    nxh.expr(part, "io_aperture_h", io_h, "mm", "board.io_aperture.height_z")
    nxh.expr(part, "io_shroud_depth", io_depth, "mm", "rear I/O shroud depth along +X")
    nxh.expr(part, "cpu_keepout_xy", 95.0, "mm", "covers AM5 90x54 and LGA1851 78x78")
    nxh.expr(part, "cpu_keepout_h", 10.0, "mm", "CPU socket base keep-out height")
    nxh.expr(part, "dimm_zone_l", 135.0, "mm", "2x DDR5 DIMM slot length")
    nxh.expr(part, "dimm_zone_w", 20.0, "mm", "2x DDR5 DIMM slot width")
    nxh.expr(part, "dimm_zone_h", 45.0, "mm", "tall DDR5 heatspreader height")

    # Solid 1: PCB with 4x mounting holes
    pcb = make_block_body(part, "PCB_SUBSTRATE", (0.0, 0.0, 0.0), ("board_width_x", "board_depth_y", "pcb_thickness"))
    for (hx, hy) in [hc, hf, hh, hj]:
        nxh.cylinder(part, (hx, hy, -1.0), (0.0, 0.0, 1.0), "mtg_hole_dia", pt + 2.0, op=nxh.BOOL.Subtract, target=pcb)

    # Solid 2: Rear I/O aperture / shroud keep-out (exact 158.75 x 44.45 mm aperture)
    make_block_body(part, "REAR_IO_SHROUD", (0.0, io_y0, io_z0), ("io_shroud_depth", "io_aperture_w", "io_aperture_h"))

    # Solid 3: CPU socket keep-out zone (centered at X=88, Y=88)
    make_block_body(part, "CPU_SOCKET_KEEPOUT", (88.0 - 47.5, 88.0 - 47.5, pt), ("cpu_keepout_xy", "cpu_keepout_xy", "cpu_keepout_h"))

    # Solid 4: 2x DDR5 DIMM slot keep-out zone
    make_block_body(part, "DDR5_DIMM_ZONE", (30.0, 138.0, pt), ("dimm_zone_l", "dimm_zone_w", "dimm_zone_h"))

    # Solid 5: PCIe x16 slot body near Y=10..15 mm
    make_block_body(part, "PCIE_X16_SLOT", (45.5, 8.0, pt), (89.0, 8.5, 11.5))

    # Solid 6: 24-pin ATX header keep-out
    make_block_body(part, "ATX_24PIN_HEADER", (158.0, 75.0, pt), (10.0, 52.0, 14.0))

    # Solid 7: 8-pin EPS header keep-out
    make_block_body(part, "EPS_8PIN_HEADER", (32.0, 158.0, pt), (19.0, 10.0, 14.0))

    return finalize_part(part, prt_path, stp_path, expected_solids=7)


# ---------------------------------------------------------------------------
# ENV-02 & ENV-03: SFX and SFX-L Power Supplies
# ---------------------------------------------------------------------------
def _build_psu(params, out_dir, name, length_key, fan_dia):
    prt_path = os.path.join(out_dir, name + ".prt")
    stp_path = os.path.join(out_dir, name + ".stp")
    nxh.close_all()
    part = nxh.new_part(prt_path)

    w = float(pget(params, "psu.width"))
    l = float(pget(params, length_key))
    h = float(pget(params, "psu.height"))
    eo = float(pget(params, "psu.mounting.edge_offset"))
    hspan = float(pget(params, "psu.mounting.horizontal_span"))
    vspan = float(pget(params, "psu.mounting.vertical_span"))
    cz = float(pget(params, "clearance.cable_psu_harness_zone"))

    nxh.expr(part, "psu_width", w, "mm", "psu.width")
    nxh.expr(part, "psu_length", l, "mm", length_key)
    nxh.expr(part, "psu_height", h, "mm", "psu.height")
    nxh.expr(part, "mtg_edge_offset", eo, "mm", "psu.mounting.edge_offset")
    nxh.expr(part, "mtg_h_span", hspan, "mm", "psu.mounting.horizontal_span")
    nxh.expr(part, "mtg_v_span", vspan, "mm", "psu.mounting.vertical_span")
    nxh.expr(part, "mtg_hole_dia", 3.5, "mm", "#6-32 UNC mounting hole indicator")
    nxh.expr(part, "fan_grill_dia", float(fan_dia), "mm", "fan intake grill recess dia")
    nxh.expr(part, "cable_keepout_len", cz, "mm", "clearance.cable_psu_harness_zone")

    # Solid 1: Exact PSU chassis body
    body = make_block_body(part, "PSU_CHASSIS", (0.0, 0.0, 0.0), ("psu_width", "psu_length", "psu_height"))

    # 4x mounting holes on Y=0 face
    for (mx, mz) in [
        (eo, eo),
        (eo + hspan, eo),
        (eo, eo + vspan),
        (eo + hspan, eo + vspan),
    ]:
        nxh.cylinder(part, (mx, -0.5, mz), (0.0, 1.0, 0.0), "mtg_hole_dia", 8.5, op=nxh.BOOL.Subtract, target=body)

    # C14 inlet cutout zone indicator on Y=0 face (28 x 20 x 3 mm recess)
    nxh.block(part, (18.0, -0.5, (h - 20.0) / 2.0), (28.0, 3.5, 20.0), op=nxh.BOOL.Subtract, target=body)

    # Fan intake grill recess on Z=height face (1.5 mm deep)
    nxh.cylinder(part, (w / 2.0, l / 2.0, h - 1.5), (0.0, 0.0, 1.0), "fan_grill_dia", 2.0, op=nxh.BOOL.Subtract, target=body)

    # Solid 2: 30 mm modular connector cable keep-out zone on Y=[l, l+cz]
    make_block_body(part, "PSU_MODULAR_CABLE_ZONE", (0.0, l, 0.0), ("psu_width", "cable_keepout_len", "psu_height"))

    return finalize_part(part, prt_path, stp_path, expected_solids=2)


def build_env_02(params, out_dir):
    return _build_psu(params, out_dir, "ENV-02_sfx_psu", "psu.length_sfx", 92.0)


def build_env_03(params, out_dir):
    return _build_psu(params, out_dir, "ENV-03_sfx_l_psu", "psu.length_sfx_l", 120.0)


# ---------------------------------------------------------------------------
# ENV-04: RTX 5070 FE + 1-Slot Kemer Water-Cooled Envelope
# ---------------------------------------------------------------------------
def build_env_04(params, out_dir):
    name = "ENV-04_gpu_5070fe_kemer"
    prt_path = os.path.join(out_dir, name + ".prt")
    stp_path = os.path.join(out_dir, name + ".stp")
    nxh.close_all()
    part = nxh.new_part(prt_path)

    gpu_len = float(pget(params, "gpu.air_cooled_length"))
    gpu_h = float(pget(params, "gpu.air_cooled_height"))
    slot_t = float(pget(params, "gpu.water_cooled_max_thickness"))
    brk_len = float(pget(params, "gpu.bracket.full_height_length"))
    brk_w = float(pget(params, "gpu.bracket.width_single_slot"))
    pwr_straight = float(pget(params, "clearance.cable_12v_2x6_straight_min"))

    z_back = -5.20
    z_front = round(z_back + slot_t, 4)  # +15.12 mm -> exact 20.32 mm 1-slot thickness
    pcb_t = 1.57

    nxh.expr(part, "gpu_length", gpu_len, "mm", "gpu.air_cooled_length")
    nxh.expr(part, "gpu_height", gpu_h, "mm", "gpu.air_cooled_height")
    nxh.expr(part, "slot_thickness", slot_t, "mm", "gpu.water_cooled_max_thickness (1-slot)")
    nxh.expr(part, "bracket_length", brk_len, "mm", "gpu.bracket.full_height_length")
    nxh.expr(part, "bracket_width", brk_w, "mm", "gpu.bracket.width_single_slot")
    nxh.expr(part, "pwr_cable_straight", pwr_straight, "mm", "clearance.cable_12v_2x6_straight_min")
    nxh.expr(part, "pcie_tab_t", pcb_t, "mm", "PCIe x16 gold-finger PCB thickness")

    # Solid 1: 1-slot water-cooled card body (X=[0, 242], Y=[13.8, 112.0], Z=[-5.2, +15.12])
    card = make_block_body(part, "GPU_KEMER_1SLOT_CARD", (0.0, 13.8, z_back), ("gpu_length", gpu_h - 13.8, "slot_thickness"))

    # Unite PCIe x16 edge connector tab (X=[45.54, 145.24], Y=[0, 15.0], Z=[-1.57, 0])
    nxh.block(part, (45.54, 0.0, -pcb_t), (99.70, 15.0, "pcie_tab_t"), op=nxh.BOOL.Unite, target=card)

    # Unite 1-slot PCIe I/O bracket vertical plate (X=[-1.36, 0], Y=[105.70-120.02, 105.70], Z=[-5.2, -5.2+18.42])
    y_brk_bot = 105.70 - brk_len
    nxh.block(part, (-1.36, y_brk_bot, z_back), (1.36, "bracket_length", "bracket_width"), op=nxh.BOOL.Unite, target=card)

    # Unite 1-slot PCIe I/O bracket top flange (X=[-12.79, 0], Y=[104.84, 105.70], Z=[-5.2, -5.2+18.42])
    nxh.block(part, (-12.79, 104.84, z_back), (12.79, 0.86, "bracket_width"), op=nxh.BOOL.Unite, target=card)

    # Solid 2: Recessed +45 deg 12V-2x6 connector + 35 mm straight cable keep-out zone
    # Connector center from components.csv: (141.15, 100.16), angled +45 deg toward (+X, +Y)
    cx, cy = 141.15, 100.16
    ux, uy = math.sqrt(0.5), math.sqrt(0.5)   # +45 deg unit vector along cable exit
    nx, ny = -uy, ux                          # perpendicular unit vector
    hw = 9.0                                  # half-width of 12V-2x6 plug keep-out (18 mm total width)
    l_back = 6.0                              # recessed socket depth inside shroud
    l_fwd = pwr_straight                      # 35.0 mm straight cable clearance

    pts = [
        (cx - l_back * ux - hw * nx, cy - l_back * uy - hw * ny, 0.0),
        (cx + l_fwd * ux - hw * nx,  cy + l_fwd * uy - hw * ny,  0.0),
        (cx + l_fwd * ux + hw * nx,  cy + l_fwd * uy + hw * ny,  0.0),
        (cx - l_back * ux + hw * nx, cy - l_back * uy + hw * ny, 0.0),
    ]
    curves = nxh.polyline(part, pts, closed=True)
    sec = nxh.section(part, curves=curves, help_point=pts[0])
    before = set(b.Tag for b in nxh.solids(part))
    nxh.extrude(part, sec, (0.0, 0.0, 1.0), 0.0, z_front)
    after = [b for b in nxh.solids(part) if b.Tag not in before]
    after[-1].SetName("PWR_12V2X6_CABLE_KEEPOUT")

    return finalize_part(part, prt_path, stp_path, expected_solids=2)


# ---------------------------------------------------------------------------
# ENV-05: PCIe 4.0 x16 Riser Cable
# ---------------------------------------------------------------------------
def build_env_05(params, out_dir):
    name = "ENV-05_pcie4_riser"
    prt_path = os.path.join(out_dir, name + ".prt")
    stp_path = os.path.join(out_dir, name + ".stp")
    nxh.close_all()
    part = nxh.new_part(prt_path)

    bend_r = float(pget(params, "gpu.riser.min_bend_radius"))
    fem_l, fem_w, fem_h = 108.0, 14.0, 15.0
    male_l, male_w, male_h = 90.0, 20.0, 6.0
    cable_w = 62.0
    cable_t = 3.5

    nxh.expr(part, "riser_min_bend_r", bend_r, "mm", "gpu.riser.min_bend_radius")
    nxh.expr(part, "female_socket_l", fem_l, "mm", "GPU-side PCIe x16 female socket length")
    nxh.expr(part, "female_socket_w", fem_w, "mm", "GPU-side PCIe x16 female socket width")
    nxh.expr(part, "female_socket_h", fem_h, "mm", "GPU-side PCIe x16 female socket height")
    nxh.expr(part, "male_plug_l", male_l, "mm", "motherboard-side PCIe x16 male plug length")
    nxh.expr(part, "male_plug_w", male_w, "mm", "motherboard-side PCIe x16 male plug width")
    nxh.expr(part, "male_plug_h", male_h, "mm", "motherboard-side PCIe x16 male plug height")
    nxh.expr(part, "ribbon_width", cable_w, "mm", "PCIe 4.0 shielded ribbon cable width")
    nxh.expr(part, "ribbon_thick", cable_t, "mm", "PCIe 4.0 shielded ribbon cable thickness")

    # Solid 1: GPU-side PCIe x16 female socket with mounting ears & M3 holes
    fem = make_block_body(part, "RISER_FEMALE_SOCKET", (-fem_l / 2.0, -fem_w / 2.0, 0.0),
                          ("female_socket_l", "female_socket_w", "female_socket_h"))
    # Mounting ears (total span 122 mm, hole pitch 112 mm, Ø3.4 mm M3 clearance)
    nxh.block(part, (-61.0, -fem_w / 2.0, 0.0), (122.0, "female_socket_w", 3.0), op=nxh.BOOL.Unite, target=fem)
    for hx in (-56.0, 56.0):
        nxh.cylinder(part, (hx, 0.0, -0.5), (0.0, 0.0, 1.0), 3.4, 4.0, op=nxh.BOOL.Subtract, target=fem)

    # Solid 2: Ribbon cable + R>=10 mm 180-deg bend keep-out envelope (YZ profile extruded along X)
    # Centerline exits female socket at (Y=0, Z=0), curves through R=10 mm down to Z=-2*bend_r, runs to Y=+50
    r_in = bend_r
    r_out = bend_r + cable_t
    yc, zc = 0.0, -r_out  # center of U-bend arc in YZ plane
    # Build closed YZ loop at X = -cable_w/2:
    # Outer arc from top (0, 0) around -Y to bottom (0, -2*r_out), then straight to Y=50,
    # up to Z=-2*r_out+cable_t, straight back to Y=0, inner arc back to (0, -cable_t), straight to (0,0)
    x0 = -cable_w / 2.0
    p_top_out = (x0, 0.0, 0.0)
    p_bot_out = (x0, 0.0, -2.0 * r_out)
    p_far_bot = (x0, 50.0, -2.0 * r_out)
    p_far_top = (x0, 50.0, -2.0 * r_out + cable_t)
    p_bot_in = (x0, 0.0, -2.0 * r_out + cable_t)
    p_top_in = (x0, 0.0, -cable_t)

    c1 = nxh.arc(part, (x0, yc, zc), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0), r_out, 0.0, math.pi)
    c2 = nxh.line(part, p_bot_out, p_far_bot)
    c3 = nxh.line(part, p_far_bot, p_far_top)
    c4 = nxh.line(part, p_far_top, p_bot_in)
    c5 = nxh.arc(part, (x0, yc, zc), (0.0, 0.0, -1.0), (0.0, -1.0, 0.0), r_in, 0.0, math.pi)
    c6 = nxh.line(part, p_top_in, p_top_out)
    sec = nxh.section(part, curves=[c1, c2, c3, c4, c5, c6], help_point=p_top_out)
    before = set(b.Tag for b in nxh.solids(part))
    nxh.extrude(part, sec, (1.0, 0.0, 0.0), 0.0, "ribbon_width")
    after = [b for b in nxh.solids(part) if b.Tag not in before]
    after[-1].SetName("RISER_RIBBON_BEND_KEEPOUT")

    # Solid 3: Motherboard-side male PCIe x16 PCB plug
    make_block_body(part, "RISER_MALE_PLUG",
                    (-male_l / 2.0, 50.0, -2.0 * r_out - (male_h - cable_t) / 2.0),
                    ("male_plug_l", "male_plug_w", "male_plug_h"))

    return finalize_part(part, prt_path, stp_path, expected_solids=3)


# ---------------------------------------------------------------------------
# ENV-06: Alphacool NexXxoS ST30 Full Copper 280mm Radiator (SKU 14197)
# ---------------------------------------------------------------------------
def build_env_06(params, out_dir):
    name = "ENV-06_rad_st30_280"
    prt_path = os.path.join(out_dir, name + ".prt")
    stp_path = os.path.join(out_dir, name + ".stp")
    nxh.close_all()
    part = nxh.new_part(prt_path)

    rad_w = float(pget(params, "loop.radiator.outer_width"))
    rad_l = float(pget(params, "loop.radiator.outer_length"))
    rad_t = float(pget(params, "loop.radiator.outer_thickness"))
    fan_pitch = float(pget(params, "loop.fans.mounting_hole_spacing"))
    fan_to_fan = float(pget(params, "loop.fans.fan_to_fan_pitch"))
    screw_depth = float(pget(params, "loop.radiator.fan_screw_max_depth"))
    g14_dia = float(pget(params, "loop.g14_thread.major_dia"))
    g14_seal = float(pget(params, "loop.g14_thread.oring_seal_face_od_min"))

    # Exact Alphacool ST30 280mm (SKU 14197) STEP proportions:
    # Total length 316 mm = 13.5 mm return tank + 280.0 mm shroud/core + 22.5 mm port tank
    core_shroud_l = 280.0
    tank_ret_l = 13.5
    tank_port_l = 22.5
    port_spacing = 70.0   # exact from SKU 14197 STEP (X=36 and X=106 -> 70.0 mm)
    port_from_tip = 12.75 # exact from SKU 14197 STEP (27.5 - 14.75 = 12.75 mm)

    nxh.expr(part, "rad_width", rad_w, "mm", "loop.radiator.outer_width")
    nxh.expr(part, "rad_length", rad_l, "mm", "loop.radiator.outer_length")
    nxh.expr(part, "rad_thickness", rad_t, "mm", "loop.radiator.outer_thickness")
    nxh.expr(part, "core_shroud_l", core_shroud_l, "mm", "280 mm fan shroud / core section")
    nxh.expr(part, "tank_ret_l", tank_ret_l, "mm", "return brass end tank length (SKU 14197 STEP)")
    nxh.expr(part, "tank_port_l", tank_port_l, "mm", "port brass end tank length (SKU 14197 STEP)")
    nxh.expr(part, "port_spacing", port_spacing, "mm", "G1/4 port center-to-center spacing (SKU 14197 STEP)")
    nxh.expr(part, "g14_major_dia", g14_dia, "mm", "loop.g14_thread.major_dia")
    nxh.expr(part, "g14_seal_od", g14_seal, "mm", "loop.g14_thread.oring_seal_face_od_min")
    nxh.expr(part, "fan_hole_pitch", fan_pitch, "mm", "loop.fans.mounting_hole_spacing")
    nxh.expr(part, "fan_to_fan_pitch", fan_to_fan, "mm", "loop.fans.fan_to_fan_pitch")
    nxh.expr(part, "fan_screw_depth", screw_depth, "mm", "loop.radiator.fan_screw_max_depth")

    # Origin at center of bottom face: X=[-72, +72], Y=[-158, +158], Z=[0, 30]
    y_min = -rad_l / 2.0               # -158.0
    y_core_min = y_min + tank_ret_l    # -144.5
    y_core_max = y_core_min + core_shroud_l  # +135.5
    y_port = (rad_l / 2.0) - port_from_tip   # +145.25
    y_fc = (y_core_min + y_core_max) / 2.0   # -4.5 (center of 280 mm fan array)

    # Main 280 mm shroud/core block (144 x 280 x 30 mm)
    rad = make_block_body(part, "RAD_ST30_280", (-rad_w / 2.0, y_core_min, 0.0),
                          ("rad_width", "core_shroud_l", "rad_thickness"))

    # Unite return brass end tank (140 x 13.5 x 26 mm, centered in X and Z)
    nxh.block(part, (-70.0, y_min, 2.0), (140.0, "tank_ret_l", 26.0), op=nxh.BOOL.Unite, target=rad)

    # Unite port-side brass end tank (140 x 22.5 x 26 mm, centered in X and Z)
    nxh.block(part, (-70.0, y_core_max, 2.0), (140.0, "tank_port_l", 26.0), op=nxh.BOOL.Unite, target=rad)

    # Unite 2x G1/4 seal bosses on Z=0 face (Ø20 mm from Z=0 to Z=2.5) and subtract G1/4 ports (Ø13.157 mm, 6 mm deep)
    for px in (-port_spacing / 2.0, port_spacing / 2.0):
        nxh.cylinder(part, (px, y_port, 0.0), (0.0, 0.0, 1.0), "g14_seal_od", 2.5, op=nxh.BOOL.Unite, target=rad)
        nxh.cylinder(part, (px, y_port, -0.5), (0.0, 0.0, 1.0), "g14_major_dia", 6.5, op=nxh.BOOL.Subtract, target=rad)

    # Subtract 8x M3 fan mounting holes on Z=30 top face (max depth 5.0 mm) and 8x on Z=0 bottom face
    fan_centers_y = (y_fc - fan_to_fan / 2.0, y_fc + fan_to_fan / 2.0)
    for fcy in fan_centers_y:
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                hx = sx * fan_pitch / 2.0
                hy = fcy + sy * fan_pitch / 2.0
                nxh.cylinder(part, (hx, hy, rad_t - screw_depth), (0.0, 0.0, 1.0), 3.0, screw_depth + 0.5,
                             op=nxh.BOOL.Subtract, target=rad)
                nxh.cylinder(part, (hx, hy, -0.5), (0.0, 0.0, 1.0), 3.0, screw_depth + 0.5,
                             op=nxh.BOOL.Subtract, target=rad)

    return finalize_part(part, prt_path, stp_path, expected_solids=1)


# ---------------------------------------------------------------------------
# ENV-07: 140 x 140 x 25 mm Fan
# ---------------------------------------------------------------------------
def build_env_07(params, out_dir):
    name = "ENV-07_fan_140x25"
    prt_path = os.path.join(out_dir, name + ".prt")
    stp_path = os.path.join(out_dir, name + ".stp")
    nxh.close_all()
    part = nxh.new_part(prt_path)

    fs = float(pget(params, "loop.fans.size"))
    ft = float(pget(params, "loop.fans.thickness"))
    fp = float(pget(params, "loop.fans.mounting_hole_spacing"))
    fd = float(pget(params, "loop.fans.mounting_hole_dia"))
    bore = 132.0

    nxh.expr(part, "fan_size", fs, "mm", "loop.fans.size")
    nxh.expr(part, "fan_thickness", ft, "mm", "loop.fans.thickness")
    nxh.expr(part, "fan_hole_pitch", fp, "mm", "loop.fans.mounting_hole_spacing")
    nxh.expr(part, "fan_hole_dia", fd, "mm", "loop.fans.mounting_hole_dia")
    nxh.expr(part, "rotor_bore_dia", bore, "mm", "central rotor bore diameter")

    # Origin centered in XY on bottom face: X=[-70,+70], Y=[-70,+70], Z=[0,25]
    fan = make_block_body(part, "FAN_140X25_FRAME", (-fs / 2.0, -fs / 2.0, 0.0),
                          ("fan_size", "fan_size", "fan_thickness"))

    # Central Ø132 mm rotor bore through-cut
    nxh.cylinder(part, (0.0, 0.0, -1.0), (0.0, 0.0, 1.0), "rotor_bore_dia", ft + 2.0,
                 op=nxh.BOOL.Subtract, target=fan)

    # 4x Ø4.3 mm corner mounting holes at 124.5 x 124.5 mm pitch
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            nxh.cylinder(part, (sx * fp / 2.0, sy * fp / 2.0, -1.0), (0.0, 0.0, 1.0),
                         "fan_hole_dia", ft + 2.0, op=nxh.BOOL.Subtract, target=fan)

    return finalize_part(part, prt_path, stp_path, expected_solids=1)


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------
def main():
    if len(sys.argv) < 4:
        raise RuntimeError("Usage: build_env_01_07.py <params.yaml> <out_dir> <work_dir>")
    params_path = sys.argv[1]
    out_dir = sys.argv[2]
    work_dir = sys.argv[3]
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(work_dir, exist_ok=True)

    res = {"result": "FAIL", "params_path": params_path, "out_dir": out_dir, "envelopes": {}}
    try:
        params = load_params(params_path)
        builders = [
            ("ENV-01", build_env_01),
            ("ENV-02", build_env_02),
            ("ENV-03", build_env_03),
            ("ENV-04", build_env_04),
            ("ENV-05", build_env_05),
            ("ENV-06", build_env_06),
            ("ENV-07", build_env_07),
        ]
        all_pass = True
        for env_id, fn in builders:
            info = fn(params, out_dir)
            res["envelopes"][env_id] = info
            if not info["pass"]:
                all_pass = False
        nxh.close_all()
        res["result"] = "PASS" if all_pass else "FAIL"
    except Exception:
        res["error"] = traceback.format_exc()

    nxh.write_json(os.path.join(work_dir, "result.json"), res)


if __name__ == "__main__":
    main()
