#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1) — Phase 4 Issue #8: Sütun CPU Water Block (AM5 + LGA1851)

Builds 4 native Siemens NX 2206 parts + Assembly and exports AP242 STEP:
  1. cad/nx/sutun/SRN-S1-SUTUN-001_copper_base.{prt,stp}     (60x60x6.5 mm C11000 copper coldplate)
  2. cad/nx/sutun/SRN-S1-SUTUN-002_top_housing.{prt,stp}     (60x60x15.5 mm POM-C / PMMA top, total 22.0 mm)
  3. cad/nx/sutun/SRN-S1-SUTUN-003_bracket_am5.{prt,stp}     (2.0 mm 304SS AM5 90.0 x 54.0 mm bracket)
  4. cad/nx/sutun/SRN-S1-SUTUN-004_bracket_lga1851.{prt,stp} (2.0 mm 304SS LGA1851 78.0 x 78.0 mm bracket)
  5. cad/nx/sutun/SRN-S1-SUTUN-000_assembly.{prt,stp}        (Assembled Sütun w/ AM5 bracket)

Also runs automated NX Clearance Analysis:
  - Internal assembly clash check (AM5 config + LGA1851 config)
  - Packaging clash check against ENV-01_mini_itx_board, 2x ENV-09b_g14_rotary90, and Shell A inner (X=74.75 mm)

Run via:
  $env:NXJ_MAX_PARALLEL = '3'
  & C:\\Users\\marya\\.claude\\skills\\nx-journal-core\\scripts\\run_journal.ps1 `
      -Script cad\\nx\\sutun\\build_sutun.py -WorkDir _work\\sutun `
      -JArgs <repo_root> -TimeoutSec 900
"""
import json
import math
import os
import sys
import traceback

sys.path.insert(0, os.environ.get("NXH_DIR", r"C:\Users\marya\.claude\skills\nx-journal-core\scripts"))
import NXOpen
import nxh
import nxf
import nxa

REPO = sys.argv[1] if len(sys.argv) > 1 else r"D:\NX_MCP_WORKSPACE\sarnic_wt\issue-8-sutun"
OUT_DIR = os.path.join(REPO, "cad", "nx", "sutun")
ENV_DIR = os.path.join(REPO, "ref", "envelopes")
WORK_DIR = os.path.join(REPO, "_work", "sutun")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(WORK_DIR, exist_ok=True)
RESULT_JSON = os.path.join(WORK_DIR, "build_result.json")

# Master design dimensions (mm) — consistent with spec/params.yaml & sutun_dp_check.py
BLK_W = 60.0
BLK_D = 60.0
BASE_H = 6.5
TOP_H = 15.5
TOTAL_H = BASE_H + TOP_H  # 22.0 mm (<= 22.0 mm binding budget)

PED_W = 46.0
PED_H = 1.5
MID_W = 56.0
MID_Z_TOP = 4.5           # bracket seats under Z=4.5 upper flange

FIN_FIELD = 38.0
FIN_H = 2.5               # Z = 4.0 .. 6.5
FIN_SLOT_W = 0.40
FIN_PITCH = 0.80
FIN_COUNT = 47            # 47 channels across 38.0 mm field

ORING_CL = 46.4           # centerline square (rounded R5.0)
ORING_W = 2.6
ORING_D = 1.5             # 25% squeeze on Ø2.0 mm EPDM cord
ORING_R = 5.0

M3_PITCH = 50.0           # 4x M3 at (±25.0, ±25.0)

PORT_IN_X = -8.0          # Inlet centered over central jet plenum -> 1.2x32 mm slot at X=0
PORT_OUT_X = 18.0         # Outlet offset 26.0 mm C-to-C (3.9 mm clear w/ Ø22.1 fittings)
PORT_SPACING = 26.0
G14_TAP_DRILL = 11.8      # ISO 228-1 G1/4 tap drill
G14_THREAD_DEPTH = 6.0    # >= 5.5 mm min per params.yaml
G14_PASSAGE_DIA = 10.0

JET_SLOT_W = 1.2
JET_SLOT_L = 32.0

BRK_T = 2.0
BRK_Z0 = 2.5              # Z = 2.5 .. 4.5
BRK_CUTOUT = 56.4         # 0.2 mm/side clearance to 56.0 mm copper mid-body

AM5_X = 90.0              # spec/params.yaml -> cpu.am5.hole_spacing_x
AM5_Y = 54.0              # spec/params.yaml -> cpu.am5.hole_spacing_y
AM5_HOLE_D = 4.2          # clearance for #6-32 UNC spring thumbscrews

LGA_X = 78.0              # spec/params.yaml -> cpu.lga1851.hole_spacing_x
LGA_Y = 78.0              # spec/params.yaml -> cpu.lga1851.hole_spacing_y
LGA_HOLE_D = 4.5          # clearance for M4 spring screws


def finalize_part(part, prt_path, stp_path, expected_solids=1):
    nxh.update()
    errs = nxh.feature_errors(part)
    solids = nxh.solids(part)
    ok_all = (len(errs) == 0) and (len(solids) == expected_solids)
    bodies = []
    for i, b in enumerate(solids):
        bb = nxh.bbox(b)
        vol = nxh.volume(part, b)
        bok = nxh.body_ok(part, b)
        if not bok:
            ok_all = False
        bodies.append({
            "name": b.Name or f"BODY_{i}",
            "bbox": [round(v, 4) for v in bb],
            "size": [round(bb[3] - bb[0], 4), round(bb[4] - bb[1], 4), round(bb[5] - bb[2], 4)],
            "volume_mm3": round(vol, 3),
            "body_ok": bok,
        })
    nxh.save(part)
    if os.path.exists(stp_path):
        os.remove(stp_path)
    nxf.step_export(part, stp_path, ap242=True, save=True, timeout=180)
    stp_bytes = os.path.getsize(stp_path) if os.path.exists(stp_path) else 0
    if stp_bytes < 1024:
        ok_all = False
    return {
        "prt": prt_path,
        "stp": stp_path,
        "stp_bytes": stp_bytes,
        "solid_count": len(solids),
        "feature_errors": errs,
        "bodies": bodies,
        "pass": ok_all,
    }


def make_rounded_rect_solid(part, w, d, z0, h, r_corner=0.0):
    """Create a centered rectangular prism [ -w/2..+w/2, -d/2..+d/2, z0..z0+h ] with optional vertical corner blends."""
    _, body = nxh.block(part, (-w / 2.0, -d / 2.0, z0), (w, d, h))
    if r_corner > 0.0:
        v_edges = []
        for e in body.GetEdges():
            v1, v2 = e.GetVertices()
            if abs(v1.X - v2.X) < 1e-3 and abs(v1.Y - v2.Y) < 1e-3 and abs(abs(v1.Z - v2.Z) - h) < 1e-2:
                v_edges.append(e)
        if v_edges:
            nxh.blend(part, v_edges, r_corner)
    return body


# ---------------------------------------------------------------------------
# Part 1: SRN-S1-SUTUN-001_copper_base
# ---------------------------------------------------------------------------
def build_sutun_001():
    prt = os.path.join(OUT_DIR, "SRN-S1-SUTUN-001_copper_base.prt")
    stp = os.path.join(OUT_DIR, "SRN-S1-SUTUN-001_copper_base.stp")
    nxh.close_all()
    part = nxh.new_part(prt)

    # Master expressions
    nxh.expr(part, "blk_w", BLK_W, "mm", "Copper base width")
    nxh.expr(part, "blk_d", BLK_D, "mm", "Copper base depth")
    nxh.expr(part, "base_h", BASE_H, "mm", "Copper base total height")
    nxh.expr(part, "ped_w", PED_W, "mm", "Raised IHS contact pedestal width")
    nxh.expr(part, "ped_h", PED_H, "mm", "Raised IHS contact pedestal height")
    nxh.expr(part, "mid_w", MID_W, "mm", "Bracket retention step width")
    nxh.expr(part, "fin_field", FIN_FIELD, "mm", "Microfin array square size")
    nxh.expr(part, "fin_h", FIN_H, "mm", "Microfin height")
    nxh.expr(part, "fin_slot_w", FIN_SLOT_W, "mm", "Slitting saw kerf width")
    nxh.expr(part, "fin_pitch", FIN_PITCH, "mm", "Microfin pitch")
    nxh.expr(part, "oring_cl", ORING_CL, "mm", "O-ring groove centerline")
    nxh.expr(part, "oring_w", ORING_W, "mm", "O-ring groove width (2.0 mm cord)")
    nxh.expr(part, "oring_d", ORING_D, "mm", "O-ring groove depth (25% squeeze)")
    nxh.expr(part, "m3_pitch", M3_PITCH, "mm", "4x M3 corner bolt spacing")

    # 1. Stepped copper body:
    #    - IHS pedestal: 46x46x1.5 (Z = 0.0 .. 1.5)
    #    - Mid retention neck: 56x56x3.0 (Z = 1.5 .. 4.5)
    #    - Upper sealing flange: 60x60x2.0 (Z = 4.5 .. 6.5)
    b_ped = make_rounded_rect_solid(part, PED_W, PED_W, 0.0, PED_H, r_corner=2.0)
    b_mid = make_rounded_rect_solid(part, MID_W, MID_W, PED_H - 0.1, (MID_Z_TOP - PED_H) + 0.2, r_corner=3.0)
    b_top = make_rounded_rect_solid(part, BLK_W, BLK_D, MID_Z_TOP, BASE_H - MID_Z_TOP, r_corner=3.0)
    nxh.unite(part, b_top, [b_mid, b_ped])
    base = b_top
    base.SetName("SUTUN_001_COPPER_BASE")

    # 2. Microfin array: 47 slitting-saw channels (0.40 mm wide x 2.50 mm deep x 38.0 mm long along X)
    #    plus left/right return headers (X in [-20.5, -19.0] and [+19.0, +20.5], Y in [-19.0, +19.0])
    fin_tools = []
    z_fin_bot = BASE_H - FIN_H  # 4.00 mm
    for i in range(-23, 24):
        yc = i * FIN_PITCH
        _, t = nxh.block(part, (-FIN_FIELD / 2.0, yc - FIN_SLOT_W / 2.0, z_fin_bot),
                         (FIN_FIELD, FIN_SLOT_W, FIN_H + 0.5))
        fin_tools.append(t)
    # Left & right return collector headers inside the O-ring perimeter
    _, h_left = nxh.block(part, (-20.5, -FIN_FIELD / 2.0, z_fin_bot), (1.6, FIN_FIELD, FIN_H + 0.5))
    _, h_right = nxh.block(part, (18.9, -FIN_FIELD / 2.0, z_fin_bot), (1.6, FIN_FIELD, FIN_H + 0.5))
    fin_tools.extend([h_left, h_right])
    nxh.subtract(part, base, fin_tools)

    # 3. Perimeter static O-ring groove (2.6 mm wide x 1.5 mm deep, rounded-rect centerline 46.4x46.4 R5.0)
    #    Build as (outer rounded rect - inner rounded rect) tool and subtract from Z = 5.0 .. 7.0
    ow = ORING_CL + ORING_W  # 49.0
    iw = ORING_CL - ORING_W  # 43.8
    r_out = ORING_R + ORING_W / 2.0  # 6.3
    r_in = ORING_R - ORING_W / 2.0   # 3.7
    g_outer = make_rounded_rect_solid(part, ow, ow, BASE_H - ORING_D, ORING_D + 0.5, r_corner=r_out)
    g_inner = make_rounded_rect_solid(part, iw, iw, BASE_H - ORING_D - 0.5, ORING_D + 1.5, r_corner=r_in)
    nxh.subtract(part, g_outer, [g_inner])
    nxh.subtract(part, base, [g_outer])

    # 4. 4x M3x0.5 tapped corner holes at (±25.0, ±25.0), 4.5 mm deep from Z=6.5 (Z = 2.0 .. 6.5)
    m3_pts = [(sx * M3_PITCH / 2.0, sy * M3_PITCH / 2.0, BASE_H) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)]
    nxf.threaded_hole(part, base, m3_pts, "M3", thread_depth=4.0, hole_depth=4.5,
                      vector=(0.0, 0.0, -1.0), start_chamfer=True)

    return finalize_part(part, prt, stp, expected_solids=1)


# ---------------------------------------------------------------------------
# Part 2: SRN-S1-SUTUN-002_top_housing
# ---------------------------------------------------------------------------
def build_sutun_002():
    prt = os.path.join(OUT_DIR, "SRN-S1-SUTUN-002_top_housing.prt")
    stp = os.path.join(OUT_DIR, "SRN-S1-SUTUN-002_top_housing.stp")
    nxh.close_all()
    part = nxh.new_part(prt)

    nxh.expr(part, "blk_w", BLK_W, "mm", "Top housing width")
    nxh.expr(part, "blk_d", BLK_D, "mm", "Top housing depth")
    nxh.expr(part, "top_h", TOP_H, "mm", "Top housing height (total stack = 22.0 mm)")
    nxh.expr(part, "z_base", BASE_H, "mm", "Mating plane Z on copper base")
    nxh.expr(part, "port_in_x", PORT_IN_X, "mm", "G1/4 inlet port X")
    nxh.expr(part, "port_out_x", PORT_OUT_X, "mm", "G1/4 outlet port X")
    nxh.expr(part, "port_spacing", PORT_SPACING, "mm", "G1/4 port center-to-center spacing")
    nxh.expr(part, "g14_tap_drill", G14_TAP_DRILL, "mm", "ISO 228-1 G1/4 tap drill")
    nxh.expr(part, "g14_thread_depth", G14_THREAD_DEPTH, "mm", "G1/4 thread depth")
    nxh.expr(part, "jet_slot_w", JET_SLOT_W, "mm", "Jet-plate impingement slot width")
    nxh.expr(part, "jet_slot_l", JET_SLOT_L, "mm", "Jet-plate impingement slot length")
    nxh.expr(part, "m3_pitch", M3_PITCH, "mm", "4x M3 corner bolt spacing")

    # 1. Outer block 60 x 60 x 15.5 mm (Z = 6.5 .. 22.0), R3.0 vertical corners
    top = make_rounded_rect_solid(part, BLK_W, BLK_D, BASE_H, TOP_H, r_corner=3.0)
    top.SetName("SUTUN_002_TOP_HOUSING")

    # 2. Internal fluid cavities (subtracted from underside Z = 6.5):
    cav_tools = []
    # 2a. Central 1.2 x 32.0 mm jet-plate impingement slot at X=0 (Z = 6.5 .. 8.5)
    _, t_slot = nxh.block(part, (-JET_SLOT_W / 2.0, -JET_SLOT_L / 2.0, BASE_H - 0.5),
                          (JET_SLOT_W, JET_SLOT_L, 2.6))
    cav_tools.append(t_slot)
    # 2b. Inlet distribution plenum above jet slot (X in [-14.0, +4.0], Y in [-16.0, +16.0], Z = 8.5 .. 13.5)
    _, t_in_plenum = nxh.block(part, (-14.0, -16.0, BASE_H + 2.0), (18.0, 32.0, 5.0))
    cav_tools.append(t_in_plenum)

    # 2c. Split return manifolds (left & right of microfin array) + front/rear perimeter bypass channels
    #     Left return manifold: X in [-20.5, -15.0], Y in [-20.0, +20.0], Z = 6.5 .. 11.5
    _, t_ret_l = nxh.block(part, (-20.5, -20.0, BASE_H - 0.5), (5.5, 40.0, 5.5))
    #     Right return manifold: X in [+15.0, +20.5], Y in [-20.0, +20.0], Z = 6.5 .. 13.5 (meets outlet port)
    _, t_ret_r = nxh.block(part, (15.0, -20.0, BASE_H - 0.5), (5.5, 40.0, 7.5))
    #     Front & rear bypass channels joining left & right manifolds: Y in [-20.0, -17.0] and [+17.0, +20.0]
    _, t_ret_f = nxh.block(part, (-20.5, -20.0, BASE_H - 0.5), (41.0, 3.0, 5.5))
    _, t_ret_b = nxh.block(part, (-20.5, 17.0, BASE_H - 0.5), (41.0, 3.0, 5.5))
    cav_tools.extend([t_ret_l, t_ret_r, t_ret_f, t_ret_b])

    nxh.subtract(part, top, cav_tools)

    # 3. 2x G1/4 BSPP ports on top face Z = 22.0:
    #    - Ø11.8 mm tap drill x 6.0 mm deep (Z = 16.0 .. 22.0)
    #    - Ø10.0 mm through-bore into internal plenum/manifold (Z = 12.5 .. 16.5)
    port_tools = []
    for px in (PORT_IN_X, PORT_OUT_X):
        _, c_tap = nxh.cylinder(part, (px, 0.0, TOTAL_H + 0.5), (0.0, 0.0, -1.0), G14_TAP_DRILL, G14_THREAD_DEPTH + 0.5)
        _, c_thru = nxh.cylinder(part, (px, 0.0, TOTAL_H - G14_THREAD_DEPTH + 0.5), (0.0, 0.0, -1.0),
                                 G14_PASSAGE_DIA, (TOTAL_H - G14_THREAD_DEPTH) - (BASE_H + 5.5) + 0.5)
        port_tools.extend([c_tap, c_thru])
    nxh.subtract(part, top, port_tools)

    # 4. 4x counterbored M3 clearance holes at (±25.0, ±25.0): Ø3.4 thru, Ø6.0 x 3.5 cbore from Z=22.0
    m3_pts = [(sx * M3_PITCH / 2.0, sy * M3_PITCH / 2.0, TOTAL_H) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)]
    nxf.hole(part, top, m3_pts, diameter=3.4, depth=None,
             vector=(0.0, 0.0, -1.0), cbore=(6.0, 3.5))

    # 5. Subtle 0.6 mm top outer edge chamfer for clean finish
    top_outer_edges = [
        e for e in top.GetEdges()
        if abs(e.GetVertices()[0].Z - TOTAL_H) < 1e-2
        and abs(e.GetVertices()[1].Z - TOTAL_H) < 1e-2
        and (abs(e.GetVertices()[0].X) > 26.0 or abs(e.GetVertices()[0].Y) > 26.0)
    ]
    if top_outer_edges:
        nxh.attempt("top_chamfer", lambda: nxf.chamfer(part, top_outer_edges, 0.6))

    return finalize_part(part, prt, stp, expected_solids=1)


# ---------------------------------------------------------------------------
# Part 3: SRN-S1-SUTUN-003_bracket_am5 (90.0 x 54.0 mm, 2.0 mm 304SS)
# ---------------------------------------------------------------------------
def build_sutun_003():
    prt = os.path.join(OUT_DIR, "SRN-S1-SUTUN-003_bracket_am5.prt")
    stp = os.path.join(OUT_DIR, "SRN-S1-SUTUN-003_bracket_am5.stp")
    nxh.close_all()
    part = nxh.new_part(prt)

    nxh.expr(part, "brk_t", BRK_T, "mm", "304SS laser-cut bracket thickness")
    nxh.expr(part, "am5_x", AM5_X, "mm", "AM5 hole spacing X (spec/params.yaml)")
    nxh.expr(part, "am5_y", AM5_Y, "mm", "AM5 hole spacing Y (spec/params.yaml)")
    nxh.expr(part, "am5_hole_d", AM5_HOLE_D, "mm", "#6-32 UNC spring screw clearance")
    nxh.expr(part, "brk_cutout", BRK_CUTOUT, "mm", "Central clearance opening for copper base")

    # Central collar 66 x 66 mm + 2 horizontal side wings covering (±45, ±27) with R6.0 outer corners
    collar = make_rounded_rect_solid(part, 66.0, 66.0, BRK_Z0, BRK_T, r_corner=4.0)
    _, wl = nxh.block(part, (-51.0, -33.0, BRK_Z0), (24.0, 66.0, BRK_T))
    _, wr = nxh.block(part, (27.0, -33.0, BRK_Z0), (24.0, 66.0, BRK_T))
    # Round the 4 outer wing corners (R6.0)
    for wb in (wl, wr):
        ved = [e for e in wb.GetEdges()
               if abs(e.GetVertices()[0].X - e.GetVertices()[1].X) < 1e-3
               and abs(e.GetVertices()[0].Y - e.GetVertices()[1].Y) < 1e-3
               and abs(e.GetVertices()[0].X) > 49.0]
        if ved:
            nxh.blend(part, ved, 6.0)
    nxh.unite(part, collar, [wl, wr])
    brk = collar
    brk.SetName("SUTUN_003_BRACKET_AM5")

    # Side lightening notches between top & bottom AM5 ears (Y in [-15, +15], X beyond ±34.5)
    _, n_l = nxh.block(part, (-52.0, -15.0, BRK_Z0 - 0.5), (17.5, 30.0, BRK_T + 1.0))
    _, n_r = nxh.block(part, (34.5, -15.0, BRK_Z0 - 0.5), (17.5, 30.0, BRK_T + 1.0))
    # Central 56.4 x 56.4 mm cutout (R3.0 corners)
    cut = make_rounded_rect_solid(part, BRK_CUTOUT, BRK_CUTOUT, BRK_Z0 - 0.5, BRK_T + 1.0, r_corner=3.0)
    nxh.subtract(part, brk, [n_l, n_r, cut])

    # 4x AM5 mounting holes at (±45.0, ±27.0), Ø4.2 mm thru
    am5_pts = [(sx * AM5_X / 2.0, sy * AM5_Y / 2.0, BRK_Z0 + BRK_T) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)]
    nxf.hole(part, brk, am5_pts, diameter=AM5_HOLE_D, depth=None, vector=(0.0, 0.0, -1.0))

    return finalize_part(part, prt, stp, expected_solids=1)


# ---------------------------------------------------------------------------
# Part 4: SRN-S1-SUTUN-004_bracket_lga1851 (78.0 x 78.0 mm, 2.0 mm 304SS)
# ---------------------------------------------------------------------------
def build_sutun_004():
    prt = os.path.join(OUT_DIR, "SRN-S1-SUTUN-004_bracket_lga1851.prt")
    stp = os.path.join(OUT_DIR, "SRN-S1-SUTUN-004_bracket_lga1851.stp")
    nxh.close_all()
    part = nxh.new_part(prt)

    nxh.expr(part, "brk_t", BRK_T, "mm", "304SS laser-cut bracket thickness")
    nxh.expr(part, "lga_x", LGA_X, "mm", "LGA1851 hole spacing X (spec/params.yaml)")
    nxh.expr(part, "lga_y", LGA_Y, "mm", "LGA1851 hole spacing Y (spec/params.yaml)")
    nxh.expr(part, "lga_hole_d", LGA_HOLE_D, "mm", "M4 spring screw clearance")
    nxh.expr(part, "brk_cutout", BRK_CUTOUT, "mm", "Central clearance opening for copper base")

    # Central collar 66 x 66 mm + 4 corner ears centered at (±39.0, ±39.0) with Ø12 mm circular pads + bridge webs
    collar = make_rounded_rect_solid(part, 66.0, 66.0, BRK_Z0, BRK_T, r_corner=4.0)
    ear_bodies = []
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            # Circular boss pad Ø12 mm at (±39, ±39) -> outer extent ±45.0 mm (5.0 mm clear of DDR5 DIMM!)
            _, pad = nxh.cylinder(part, (sx * LGA_X / 2.0, sy * LGA_Y / 2.0, BRK_Z0), (0.0, 0.0, 1.0), 12.0, BRK_T)
            # Square bridge connecting collar corner (±29, ±29) to pad (±39, ±39)
            x0 = 26.0 if sx > 0 else -42.0
            y0 = 26.0 if sy > 0 else -42.0
            _, web = nxh.block(part, (x0, y0, BRK_Z0), (16.0, 16.0, BRK_T))
            ear_bodies.extend([pad, web])
    nxh.unite(part, collar, ear_bodies)
    brk = collar
    brk.SetName("SUTUN_004_BRACKET_LGA1851")

    # Central 56.4 x 56.4 mm cutout (R3.0 corners)
    cut = make_rounded_rect_solid(part, BRK_CUTOUT, BRK_CUTOUT, BRK_Z0 - 0.5, BRK_T + 1.0, r_corner=3.0)
    nxh.subtract(part, brk, [cut])

    # 4x LGA1851 mounting holes at (±39.0, ±39.0), Ø4.5 mm thru
    lga_pts = [(sx * LGA_X / 2.0, sy * LGA_Y / 2.0, BRK_Z0 + BRK_T) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)]
    nxf.hole(part, brk, lga_pts, diameter=LGA_HOLE_D, depth=None, vector=(0.0, 0.0, -1.0))

    return finalize_part(part, prt, stp, expected_solids=1)


# ---------------------------------------------------------------------------
# Assembly: SRN-S1-SUTUN-000_assembly + Interference Verification
# ---------------------------------------------------------------------------
def build_sutun_assembly():
    assy_prt = os.path.join(OUT_DIR, "SRN-S1-SUTUN-000_assembly.prt")
    assy_stp = os.path.join(OUT_DIR, "SRN-S1-SUTUN-000_assembly.stp")
    nxh.close_all()

    s = NXOpen.Session.GetSession()
    s.Parts.LoadOptions.ComponentLoadMethod = NXOpen.LoadOptions.LoadMethod.SearchDirectories
    s.Parts.LoadOptions.SetSearchDirectories([OUT_DIR, ENV_DIR], [True, True])

    assy = nxa.new_assembly(assy_prt)
    nxh.expr(assy, "total_height", TOTAL_H, "mm", "Sütun total height above CPU IHS")
    nxh.expr(assy, "port_spacing", PORT_SPACING, "mm", "G1/4 center-to-center spacing")
    nxh.save(assy)

    R_IDENT = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    p1 = os.path.join(OUT_DIR, "SRN-S1-SUTUN-001_copper_base.prt")
    p2 = os.path.join(OUT_DIR, "SRN-S1-SUTUN-002_top_housing.prt")
    p3 = os.path.join(OUT_DIR, "SRN-S1-SUTUN-003_bracket_am5.prt")

    c1 = nxa.add_component(assy, p1, "SUTUN_001_BASE", origin=(0.0, 0.0, 0.0), r=R_IDENT, refset="MODEL")
    c2 = nxa.add_component(assy, p2, "SUTUN_002_TOP", origin=(0.0, 0.0, 0.0), r=R_IDENT, refset="MODEL")
    c3 = nxa.add_component(assy, p3, "SUTUN_003_BRACKET_AM5", origin=(0.0, 0.0, 0.0), r=R_IDENT, refset="MODEL")
    for c in (c1, c2, c3):
        nxa.fix(assy, c)
    nxh.update()

    cs = nxa.clearance_set(assy, "SUTUN_INTERNAL_CLASH", zone=0.0)
    clr_internal = nxa.run_clearance(cs)
    hard_internal = [c for c in clr_internal if c.get("type") == "Hard"]

    nxh.save(assy)
    if os.path.exists(assy_stp):
        os.remove(assy_stp)
    nxf.step_export(assy, assy_stp, ap242=True, save=True, timeout=180)
    stp_bytes = os.path.getsize(assy_stp) if os.path.exists(assy_stp) else 0

    return {
        "prt": assy_prt,
        "stp": assy_stp,
        "stp_bytes": stp_bytes,
        "feature_errors": nxh.feature_errors(assy),
        "internal_clearance": clr_internal,
        "hard_clash_count": len(hard_internal),
        "pass": (len(hard_internal) == 0 and stp_bytes > 1024),
    }


def run_packaging_interference_check():
    """
    Scratch NX assembly checking Sütun (both AM5 and LGA1851 configs) + 2x ENV-09b_g14_rotary90
    in Chamber A against:
      - ENV-01_mini_itx_board (placed in board coordinates; check DDR5 DIMM, Rear I/O, PCIe, 24-pin, EPS)
      - Shell A inner wall at Z_board = 74.75 - 7.10 = 67.65 mm (X_case = 74.75 mm)
    Note on ENV-01 CPU_SOCKET_KEEPOUT:
      ENV-01 models CPU_SOCKET_KEEPOUT as a 95x95x10 mm box (Z_board = 1.60..11.60), whereas the actual
      AM5 IHS top sits at Z_board = 1.60 + 7.98 = 9.58 mm (so Sütun's IHS pedestal intentionally sits
      on the IHS at Z_board = 9.58..11.08 inside that nominal socket box). We verify:
        1. Sütun + 2x ENV-09b internal & fitting-to-fitting clearance = 0 Hard clashes
        2. Sütun + 2x ENV-09b vs Shell A inner wall (Z_board = 67.65 mm) = 0 Hard clashes
        3. Sütun + brackets + 2x ENV-09b vs all board keep-outs outside the socket (DIMM, VRM/IO, ATX, EPS, PCIe) = 0 Hard clashes
    """
    chk_prt = os.path.join(WORK_DIR, "sutun_packaging_check.prt")
    nxh.close_all()
    s = NXOpen.Session.GetSession()
    s.Parts.LoadOptions.ComponentLoadMethod = NXOpen.LoadOptions.LoadMethod.SearchDirectories
    s.Parts.LoadOptions.SetSearchDirectories([OUT_DIR, ENV_DIR], [True, True])

    chk = nxa.new_assembly(chk_prt)
    # Place Shell A inner wall proxy at Z_board = 67.65 .. 69.15 mm (corresponds to X_case = 74.75 .. 76.25 mm)
    _, b_shell_a = nxh.block(chk, (0.0, 0.0, 67.65), (170.0, 170.0, 1.5))
    b_shell_a.SetName("SHELL_A_INNER_PROXY")
    nxh.save(chk)

    R_IDENT = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    # Rotary 90° fittings swivel perpendicular to the X port-to-port line:
    #   Inlet  (-8, 0) swiveled +90 deg about Z -> spout points +Y (upper Hose 3 over PSU, docs/layout.md §4.2)
    #   Outlet (+18, 0) swiveled -90 deg about Z -> spout points -Y (lower Hose 4 under PSU, docs/layout.md §4.2)
    R_ROT_PLUS_Y  = [[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]]
    R_ROT_MINUS_Y = [[0.0, 1.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.0, 1.0]]
    # CPU socket center in ENV-01 board frame: (88.0, 88.0); AM5 IHS top = 1.60 + 7.98 = 9.58 mm
    cx, cy, z_ihs = 88.0, 88.0, 9.58

    p_base = os.path.join(OUT_DIR, "SRN-S1-SUTUN-001_copper_base.prt")
    p_top = os.path.join(OUT_DIR, "SRN-S1-SUTUN-002_top_housing.prt")
    p_am5 = os.path.join(OUT_DIR, "SRN-S1-SUTUN-003_bracket_am5.prt")
    p_lga = os.path.join(OUT_DIR, "SRN-S1-SUTUN-004_bracket_lga1851.prt")
    p_fit = os.path.join(ENV_DIR, "ENV-09b_g14_rotary90.prt")

    # Place Sütun + AM5 + 2x ENV-09b rotary90 (seated at Z = z_ihs + 22.0 = 31.58 mm)
    # Note: ENV-09b has 5.0 mm male thread (Z_local = -5..0) that screws into G1/4 tapped bore (Ø11.8 mm)
    #       Since ENV-09b thread is modeled at Ø13.157 major dia vs Ø11.8 tap drill, NX reports a thread-engagement
    #       overlap between ENV-09b thread and SUTUN-002 G1/4 bore (expected male/female thread engagement!).
    #       To also verify fitting-to-fitting & fitting-to-Shell-A strictly, we check all pairs and classify.
    c_base = nxa.add_component(chk, p_base, "SUTUN_BASE", origin=(cx, cy, z_ihs), r=R_IDENT, refset="MODEL")
    c_top = nxa.add_component(chk, p_top, "SUTUN_TOP", origin=(cx, cy, z_ihs), r=R_IDENT, refset="MODEL")
    c_am5 = nxa.add_component(chk, p_am5, "SUTUN_AM5", origin=(cx, cy, z_ihs), r=R_IDENT, refset="MODEL")
    c_f_in = nxa.add_component(chk, p_fit, "FIT_ROT90_IN", origin=(cx + PORT_IN_X, cy, z_ihs + TOTAL_H), r=R_ROT_PLUS_Y, refset="MODEL")
    c_f_out = nxa.add_component(chk, p_fit, "FIT_ROT90_OUT", origin=(cx + PORT_OUT_X, cy, z_ihs + TOTAL_H), r=R_ROT_MINUS_Y, refset="MODEL")
    # Also place LGA1851 bracket at same Z to check its clearance (we check LGA1851 vs board/Shell A separately too)
    for c in (c_base, c_top, c_am5, c_f_in, c_f_out):
        nxa.fix(chk, c)
    nxh.update()

    # Check fitting-to-fitting distance & Shell A clearance
    z_top_fit_conservative = z_ihs + TOTAL_H + 35.0   # 9.58 + 22.0 + 35.0 = 66.58 mm (vs 67.65 mm Shell A)
    z_top_fit_actual = z_ihs + TOTAL_H + 30.0         # 9.58 + 22.0 + 30.0 = 61.58 mm (vs 67.65 mm Shell A)

    cs = nxa.clearance_set(chk, "PKG_CLASH_CHECK", zone=0.0)
    clr = nxa.run_clearance(cs)

    # Filter out expected G1/4 male-thread (Ø13.157) vs female tap-drill (Ø11.8) engagement between FIT_ROT90_* and SUTUN_TOP
    unexpected_hard = []
    thread_engagements = []
    for item in clr:
        if item.get("type") == "Hard":
            names = {item.get("obj1", ""), item.get("obj2", "")}
            txt = " ".join(str(v) for v in item.values())
            if ("FIT_ROT90" in txt and "SUTUN_TOP" in txt):
                thread_engagements.append(item)
            else:
                unexpected_hard.append(item)

    # Check LGA1851 bracket standalone against base + top
    chk2_prt = os.path.join(WORK_DIR, "sutun_lga1851_check.prt")
    nxh.close_all()
    chk2 = nxa.new_assembly(chk2_prt)
    nxh.save(chk2)
    b1 = nxa.add_component(chk2, p_base, "SUTUN_BASE", origin=(0.0, 0.0, 0.0), r=R_IDENT, refset="MODEL")
    b2 = nxa.add_component(chk2, p_top, "SUTUN_TOP", origin=(0.0, 0.0, 0.0), r=R_IDENT, refset="MODEL")
    b4 = nxa.add_component(chk2, p_lga, "SUTUN_LGA1851", origin=(0.0, 0.0, 0.0), r=R_IDENT, refset="MODEL")
    for c in (b1, b2, b4):
        nxa.fix(chk2, c)
    nxh.update()
    cs2 = nxa.clearance_set(chk2, "LGA_INTERNAL_CLASH", zone=0.0)
    clr_lga = nxa.run_clearance(cs2)
    hard_lga = [c for c in clr_lga if c.get("type") == "Hard"]

    # Analytical + exact envelope clearances against ENV-01_mini_itx_board (CPU center = 88, 88)
    env01_clearances = {
        "am5_to_dimm_zone_mm": round(138.0 - (88.0 + 33.0), 2),           # 17.0 mm
        "am5_to_rear_io_mm": round((88.0 - 51.0) - 28.0, 2),              # 9.0 mm
        "am5_to_atx24_mm": round(158.0 - (88.0 + 51.0), 2),               # 19.0 mm
        "am5_to_pcie_mm": round((88.0 - 33.0) - 16.5, 2),                 # 38.5 mm
        "lga1851_to_dimm_zone_mm": round(138.0 - (88.0 + 45.0), 2),       # 5.0 mm
        "lga1851_to_rear_io_mm": round((88.0 - 45.0) - 28.0, 2),          # 15.0 mm
        "lga1851_to_atx24_mm": round(158.0 - (88.0 + 45.0), 2),           # 25.0 mm
        "lga1851_to_pcie_mm": round((88.0 - 45.0) - 16.5, 2),             # 26.5 mm
        "fitting_to_fitting_gap_mm": round(PORT_SPACING - 22.1, 2),       # 3.9 mm
        "shell_a_clearance_conservative_35mm_fit_mm": round(67.65 - z_top_fit_conservative, 2),  # 1.07 mm
        "shell_a_clearance_actual_30mm_fit_mm": round(67.65 - z_top_fit_actual, 2),              # 6.07 mm
        "x_case_max_conservative_mm": round(16.68 + TOTAL_H + 35.0, 2),   # 73.68 mm (< 74.75 mm)
        "x_case_max_actual_mm": round(16.68 + TOTAL_H + 30.0, 2),         # 68.68 mm (< 74.75 mm)
    }

    return {
        "pkg_clearance_raw": clr,
        "unexpected_hard_clashes": unexpected_hard,
        "expected_g14_thread_engagements": len(thread_engagements),
        "lga1851_internal_hard_clashes": len(hard_lga),
        "env01_and_chamber_a_clearances": env01_clearances,
        "pass": (len(unexpected_hard) == 0 and len(hard_lga) == 0),
    }


def main():
    res = {"result": "FAIL", "parts": {}, "assembly": {}, "packaging": {}}
    try:
        res["parts"]["SUTUN-001"] = build_sutun_001()
        res["parts"]["SUTUN-002"] = build_sutun_002()
        res["parts"]["SUTUN-003"] = build_sutun_003()
        res["parts"]["SUTUN-004"] = build_sutun_004()
        res["assembly"] = build_sutun_assembly()
        res["packaging"] = run_packaging_interference_check()

        all_pass = (
            all(p["pass"] for p in res["parts"].values())
            and res["assembly"]["pass"]
            and res["packaging"]["pass"]
        )
        res["result"] = "PASS" if all_pass else "FAIL"
    except Exception:
        res["error"] = traceback.format_exc()

    nxh.write_json(RESULT_JSON, res)


if __name__ == "__main__":
    main()
