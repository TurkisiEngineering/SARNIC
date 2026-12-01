#!/usr/bin/env python3
"""SARNIÇ S1 (SRN-S1) — Phase 4 Hazne Distro Plate + Reservoir + DDC Mount (Issue #7)

Builds native Siemens NX 2206 parts and assembly in cad/nx/hazne/:
  1. SRN-S1-HAZNE-001_manifold_body.prt / .stp  (20 mm cast PMMA manifold + reservoir + DDC volute)
  2. SRN-S1-HAZNE-002_front_cover.prt / .stp    (8 mm crystal-clear cast PMMA cover + 16x M4 c'bore)
  3. SRN-S1-HAZNE-003_assembly.prt / .stp       (HAZNE-001 + HAZNE-002 + ENV-08_ddc_pump)

Also runs full NX Clearance Analysis against ENV-08_ddc_pump, ENV-06_rad_st30_280,
and ENV-03_sfx_l_psu at their exact #4 skeleton placements, verifying 0 Hard clashes.

Launch via PowerShell:
    $env:NXJ_MAX_PARALLEL = '3'
    & C:\\Users\\marya\\.claude\\skills\\nx-journal-core\\scripts\\run_journal.ps1 `
        -Script cad\\nx\\hazne\\build_hazne.py -WorkDir _work\\hazne `
        -JArgs D:\\NX_MCP_WORKSPACE\\sarnic_wt\\issue-7-hazne -TimeoutSec 900
"""

import json
import math
import os
import sys
import traceback

sys.path.insert(0, os.environ.get("NXH_DIR", r"C:\Users\marya\.claude\skills\nx-journal-core\scripts"))

import NXOpen
import NXOpen.Features
import nxh
import nxf
import nxa


REPO = sys.argv[1] if len(sys.argv) > 1 else r"D:\NX_MCP_WORKSPACE\sarnic_wt\issue-7-hazne"
OUT_DIR = os.path.join(REPO, "cad", "nx", "hazne")
ENV_DIR = os.path.join(REPO, "ref", "envelopes")
WORK_DIR = os.path.join(REPO, "_work", "hazne")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(WORK_DIR, exist_ok=True)

RESULT_JSON = os.path.join(WORK_DIR, "nx_build_result.json")

# Global envelope coordinates (from #4 skeleton, spec/params.yaml)
Y_REAR = 344.0       # DATUM_HAZNE_MOUNT
T_BODY = 20.0        # HAZNE-001 cast PMMA thickness
T_COVER = 8.0        # HAZNE-002 cast PMMA cover thickness
Y_SEAL = Y_REAR + T_BODY          # 364.0 mm (O-ring sealing plane)
Y_FRONT = Y_SEAL + T_COVER        # 372.0 mm

X_MIN = -42.0
X_MAX = 48.0         # Main plate width = 90.0 mm
Z_MIN = 12.0
Z_MAX = 224.0        # Main plate height = 212.0 mm

# Integrated lower-right DDC mount flange extension (supports full 62x62 mm DDC + 4x M4 50x50 bolts)
# Clears DATUM_SHELL_A_INNER (X=+74.75) by 4.75 mm!
DDC_X = 37.0
DDC_Z = 55.0
DDC_FLANGE_XMAX = 70.0
DDC_FLANGE_ZMIN = 22.0
DDC_FLANGE_ZMAX = 88.0

# Channel & reservoir parameters (verified <= 1.5 kPa @ 2.0 L/min in hazne_hydraulics.py)
CH_W = 10.0          # mm (>= 10 mm binding #5 rule)
CH_D = 8.0           # mm (>= 8 mm binding #5 rule, A = 80 mm^2)
RES_D = 14.0         # mm deep reservoir cavity (Y = 350.0..364.0, 6 mm rear wall)
GROOVE_W = 2.65      # mm (Parker/ISO 3601-2 for Ø2.0 mm EPDM cord: 79.0% gland fill)
GROOVE_D = 1.50      # mm (25.0% compression)
G14_TAP = 11.8       # mm (ISO 228-1 G1/4 tap drill from spec/params.yaml)
M4_TAP = 3.3         # mm (ISO 2306 M4x0.7 tap drill)
M4_CLR = 4.5         # mm (ISO 273 medium clearance)
M4_CBORE_D = 8.0     # mm (DIN 912 M4 socket head clearance)
M4_CBORE_H = 4.5     # mm (recesses 4.0 mm head by 0.5 mm)

# 6x Rear G1/4 BSPP loop ports on Y = 344.0 (all pairwise distances >= 20.2 mm for Ø20 mm seal bosses)
PORTS = {
    "P1_DDC_TO_KEMER": (-10.0, 38.0),
    "P2_KEMER_TO_HAZNE": (-10.0, 128.0),
    "P3_HAZNE_TO_SUTUN": (12.0, 142.0),
    "P4_SUTUN_TO_HAZNE": (12.0, 102.0),
    "P5_HAZNE_TO_RAD": (-30.0, 61.0),
    "P6_RAD_TO_RES": (-30.0, 131.0),
}

# 16x Front-cover M4 clamping screws (X, Z) — strictly clear of all channels & O-ring grooves, spacing <= 35 mm
COVER_SCREWS = [
    # Top row (Z = 219.0, outside reservoir O-ring groove Z <= 215.15)
    (-36.0, 219.0),
    (-10.0, 219.0),
    (16.0, 219.0),
    (43.5, 219.0),
    # Right edge (X = 43.5, outside reservoir & downcomer O-ring groove X <= 40.15)
    (43.5, 186.0),
    (43.5, 154.0),
    (43.5, 120.0),
    (43.5, 86.0),
    # Bottom row (Z = 18.0, outside lower channels)
    (43.5, 18.0),
    (16.0, 18.0),
    (-10.0, 18.0),
    (-36.0, 18.0),
    # Left & internal web clamping screws (uniform O-ring compression around all 4 circuits)
    (-36.0, 186.0),   # Left of reservoir
    (-14.0, 154.0),   # Web between Reservoir and P2->P3
    (-10.0, 115.0),   # Web between P2->P3 and P4->P5
    (-10.0, 75.0),    # Web between P4->P5 and P1
]

# 4x DDC M4 mounting bolts on rear face Y = 344.0 (50.0 x 50.0 mm square around (37, 55))
DDC_BOLTS = [
    (DDC_X - 25.0, DDC_Z - 25.0),  # (12, 30)
    (DDC_X + 25.0, DDC_Z - 25.0),  # (62, 30)
    (DDC_X + 25.0, DDC_Z + 25.0),  # (62, 80)
    (DDC_X - 25.0, DDC_Z + 25.0),  # (12, 80)
]

# 4x Spine mounting M4 tapped holes on rear face Y = 344.0 along X = 0.0 (depth 8 mm, behind front channels)
SPINE_HOLES = [
    (0.0, 18.0),
    (0.0, 75.0),
    (0.0, 115.0),
    (0.0, 154.0),
]

# Exact #4 skeleton rotation matrices
R_IDENT = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
R_DDC = [[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]]
R_RAD = [[0.0, 0.0, -1.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0]]
R_PSU = [[0.0, 0.0, 1.0], [-1.0, 0.0, 0.0], [0.0, -1.0, 0.0]]


def cut_slot_xz(part, target, x0, z0, x1, z1, width, y_start, y_end):
    """Subtract a straight stadium-ended milled channel in XZ spanning Y in [y_start, y_end]."""
    dx = x1 - x0
    dz = z1 - z0
    length = math.hypot(dx, dz)
    r = width / 2.0
    depth = y_end - y_start
    tools = []
    # End cylinders (exact R = width/2 full-round ends)
    _, c0 = nxh.cylinder(part, (float(x0), float(y_start), float(z0)), (0.0, 1.0, 0.0), float(width), float(depth))
    tools.append(c0)
    if length > 1e-3:
        _, c1 = nxh.cylinder(part, (float(x1), float(y_start), float(z1)), (0.0, 1.0, 0.0), float(width), float(depth))
        tools.append(c1)
        if abs(dz) < 1e-6:
            # Horizontal slot
            xa, xb = min(x0, x1), max(x0, x1)
            _, blk = nxh.block(part, (float(xa), float(y_start), float(z0 - r)),
                               (float(xb - xa), float(depth), float(width)))
            tools.append(blk)
        elif abs(dx) < 1e-6:
            # Vertical slot
            za, zb = min(z0, z1), max(z0, z1)
            _, blk = nxh.block(part, (float(x0 - r), float(y_start), float(za)),
                               (float(width), float(depth), float(zb - za)))
            tools.append(blk)
        else:
            raise ValueError("cut_slot_xz expects axis-aligned segments")
    nxh.subtract(part, target, tools)


def cut_groove_rect_loop(part, target, x0, z0, x1, z1, w, y_bottom, y_top):
    """Subtract a continuous rectangular static O-ring face groove (width w, centered on [x0,x1]x[z0,z1])."""
    # Centerline rectangle is [x0, x1] x [z0, z1]; cut 4 overlapping straight segments with rounded corners
    cut_slot_xz(part, target, x0, z0, x1, z0, w, y_bottom, y_top)
    cut_slot_xz(part, target, x1, z0, x1, z1, w, y_bottom, y_top)
    cut_slot_xz(part, target, x1, z1, x0, z1, w, y_bottom, y_top)
    cut_slot_xz(part, target, x0, z1, x0, z0, w, y_bottom, y_top)


def build_manifold_body(prt_path, stp_path):
    """Build SRN-S1-HAZNE-001_manifold_body (20 mm cast PMMA)."""
    part = nxh.new_part(prt_path)

    # Master expressions
    nxh.expr(part, "t_body", T_BODY, "mm", "HAZNE-001 cast PMMA manifold thickness")
    nxh.expr(part, "ch_width", CH_W, "mm", "Milled internal channel width (>=10 mm, #5)")
    nxh.expr(part, "ch_depth", CH_D, "mm", "Milled internal channel depth (>=8 mm, #5)")
    nxh.expr(part, "res_depth", RES_D, "mm", "Top reservoir pocket depth")
    nxh.expr(part, "oring_w", GROOVE_W, "mm", "ISO 3601-2 static face groove width (79% fill)")
    nxh.expr(part, "oring_d", GROOVE_D, "mm", "ISO 3601-2 static face groove depth (25% squeeze)")
    nxh.expr(part, "g14_tap", G14_TAP, "mm", "ISO 228-1 G1/4 BSPP tap drill")
    nxh.expr(part, "m4_tap", M4_TAP, "mm", "ISO 2306 M4x0.7 tap drill")
    nxh.expr(part, "ddc_pitch", 50.0, "mm", "Laing/Xylem DDC 4-bolt square pitch")

    # 1. Base manifold slab + integrated lower-right DDC mount flange
    _, body = nxh.block(part, (X_MIN, Y_REAR, Z_MIN), (X_MAX - X_MIN, T_BODY, Z_MAX - Z_MIN))
    _, ddc_ear = nxh.block(
        part,
        (X_MAX - 2.0, Y_REAR, DDC_FLANGE_ZMIN),
        (DDC_FLANGE_XMAX - (X_MAX - 2.0), T_BODY, DDC_FLANGE_ZMAX - DDC_FLANGE_ZMIN),
    )
    nxh.unite(part, body, [ddc_ear])

    # Blend outer Y-parallel vertical corner edges (R=4.0 mm)
    outer_y_edges = []
    for e in body.GetEdges():
        bb = nxh.bbox(e)
        # Edge running purely along Y from Y_REAR to Y_SEAL
        if abs(bb[1] - Y_REAR) < 0.1 and abs(bb[4] - Y_SEAL) < 0.1 and abs(bb[0] - bb[3]) < 0.1 and abs(bb[2] - bb[5]) < 0.1:
            # Skip inner concave step corners at X=48, Z=22 and X=48, Z=88 (blend them with R=4 too!)
            outer_y_edges.append(e)
    if outer_y_edges:
        nxh.attempt("outer_corner_blends", nxf.edge_blend, part, outer_y_edges, 4.0)

    # 2. Top Reservoir Chamber (Z in [162, 211], X in [-30, +36], depth 14 mm -> Y in [350, 364])
    #    Overshoot front face to Y = 365.0 so no zero-thickness touch
    res_x0, res_x1 = -30.0, 36.0
    res_z0, res_z1 = 162.0, 211.0
    _, res_cut = nxh.block(part, (res_x0, Y_SEAL - RES_D, res_z0), (res_x1 - res_x0, RES_D + 1.0, res_z1 - res_z0))
    # Round the 4 vertical corners of the reservoir tool body (R=6 mm) before subtracting!
    res_edges = [
        e for e in res_cut.GetEdges()
        if abs(nxh.bbox(e)[0] - nxh.bbox(e)[3]) < 0.1 and abs(nxh.bbox(e)[2] - nxh.bbox(e)[5]) < 0.1
    ]
    nxh.attempt("res_corner_blends", nxf.edge_blend, part, res_edges, 6.0)
    nxh.subtract(part, body, [res_cut])

    # Air-trap baffle wall inside top reservoir (X in [+18, +23], Z in [174, 212], Y in [349, 364])
    # Leaves a 12 mm tall under-pass (Z in [162, 174]) so bubbles trap in main chamber and cannot enter downcomer
    _, baffle = nxh.block(part, (18.0, Y_SEAL - RES_D - 1.0, 174.0), (5.0, RES_D + 1.0, 212.0 - 174.0))
    nxh.unite(part, body, [baffle])

    # 3. Milled Internal Channels on Front Face (10.0 mm wide x 8.0 mm deep, Y in [356.0, 365.0])
    y_ch_bot = Y_SEAL - CH_D
    y_ch_top = Y_SEAL + 1.0

    # Circuit 4a: P6 (-30, 131) -> straight up into Top Reservoir floor (Z=162)
    cut_slot_xz(part, body, -30.0, 131.0, -30.0, 166.0, CH_W, y_ch_bot, y_ch_top)

    # Circuit 4b: Top Reservoir right bay (X=+32, Z=162) -> Flooded Downcomer -> (X=+32, Z=55)
    cut_slot_xz(part, body, 32.0, 166.0, 32.0, 55.0, CH_W, y_ch_bot, y_ch_top)

    # Circuit 1: DDC Transfer Port (+22, 38) -> straight horizontal -> P1 (-10, 38)
    cut_slot_xz(part, body, 22.0, 38.0, -10.0, 38.0, CH_W, y_ch_bot, y_ch_top)

    # Circuit 2: P2 (-10, 128) -> (+12, 128) -> P3 (+12, 142)
    cut_slot_xz(part, body, -10.0, 128.0, 12.0, 128.0, CH_W, y_ch_bot, y_ch_top)
    cut_slot_xz(part, body, 12.0, 128.0, 12.0, 142.0, CH_W, y_ch_bot, y_ch_top)

    # Circuit 3: P4 (+12, 102) -> (-30, 102) -> P5 (-30, 61)
    cut_slot_xz(part, body, 12.0, 102.0, -30.0, 102.0, CH_W, y_ch_bot, y_ch_top)
    cut_slot_xz(part, body, -30.0, 102.0, -30.0, 61.0, CH_W, y_ch_bot, y_ch_top)

    # 4. Rear-Face Laing/Xylem DDC Volute & Impeller Seat at (X=+37, Z=55, Y=344.0)
    #    - Ø46.0 x 4.0 mm O-ring / impeller mating seat (Y = 344..348)
    #    - Ø40.0 x 8.0 mm volute chamber (Y = 344..352)
    #    - Internal suction crossover from Downcomer (32, 55) to DDC eye (37, 55) at Y = 350..358
    #    - Ø10.0 mm tangential discharge transfer bore at (22, 38) connecting volute to Circuit 1 (Y = 346..358)
    _, ddc_seat = nxh.cylinder(part, (DDC_X, Y_REAR - 1.0, DDC_Z), (0.0, 1.0, 0.0), 46.0, 5.0)
    _, ddc_vol = nxh.cylinder(part, (DDC_X, Y_REAR - 1.0, DDC_Z), (0.0, 1.0, 0.0), 40.0, 9.0)
    _, ddc_suc = nxh.cylinder(part, (DDC_X, Y_REAR + 6.0, DDC_Z), (0.0, 1.0, 0.0), 12.0, 8.0)
    _, ddc_dis = nxh.cylinder(part, (22.0, Y_REAR + 2.0, 38.0), (0.0, 1.0, 0.0), 9.5, 16.0)
    nxh.subtract(part, body, [ddc_seat, ddc_vol, ddc_suc, ddc_dis])
    cut_slot_xz(part, body, 32.0, 55.0, DDC_X, DDC_Z, 10.0, Y_REAR + 6.0, Y_REAR + 13.0)
    # Internal tangential volute discharge slot (inside Ø46 seal, Y = 346..352)
    cut_slot_xz(part, body, DDC_X, 38.0, 22.0, 38.0, 8.5, Y_REAR + 2.0, Y_REAR + 8.0)

    # 5. Static Face-Seal O-Ring Grooves on Y = 364.0 (2.65 mm wide x 1.50 mm deep, Y = 362.5..365.0)
    yg_bot = Y_SEAL - GROOVE_D
    yg_top = Y_SEAL + 1.0
    # 5a. Continuous perimeter groove around Zone A (Top Reservoir + P6 riser + Flooded Downcomer)
    zone_a_pts = [
        (-33.0, 213.8),
        (39.5, 213.8),
        (39.5, 47.8),
        (24.5, 47.8),
        (24.5, 159.0),
        (-22.2, 159.0),
        (-22.2, 123.2),
        (-37.8, 123.2),
        (-37.8, 162.0),
        (-33.0, 162.0),
        (-33.0, 213.8),
    ]
    for i in range(len(zone_a_pts) - 1):
        xa, za = zone_a_pts[i]
        xb, zb = zone_a_pts[i + 1]
        cut_slot_xz(part, body, xa, za, xb, zb, GROOVE_W, yg_bot, yg_top)
    # 5b. Groove 2: Circuit 2 (P2 -> P3) isolated seal
    cut_groove_rect_loop(part, body, -17.8, 120.2, 19.8, 149.8, GROOVE_W, yg_bot, yg_top)
    # 5c. Groove 3: Circuit 3 (P4 -> P5) isolated seal
    cut_groove_rect_loop(part, body, -37.8, 53.2, 19.8, 109.8, GROOVE_W, yg_bot, yg_top)
    # 5d. Groove 4: Circuit 1 (DDC discharge -> P1) isolated seal (strictly below Downcomer Z=47.8!)
    cut_groove_rect_loop(part, body, -17.8, 30.2, 29.8, 45.2, GROOVE_W, yg_bot, yg_top)

    # 6. G1/4 BSPP Threaded Ports (Ø11.8 mm tap drill per ISO 228-1)
    # 6a. 6x Rear loop ports on Y = 344.0 (penetrate into Y = 358.0 -> cleanly open into front 8 mm channels)
    port_tools = []
    for pname, (px, pz) in PORTS.items():
        _, cyl = nxh.cylinder(part, (float(px), Y_REAR - 1.0, float(pz)), (0.0, 1.0, 0.0), G14_TAP, 15.0)
        port_tools.append(cyl)
    nxh.subtract(part, body, port_tools)

    # 6b. Top G1/4 Fill Port on Z = 224.0 at (X = -5.0, Y = 354.5) -> drops straight into Top Reservoir (Z=211)
    _, fill_cyl = nxh.cylinder(part, (-5.0, 354.5, Z_MAX + 1.0), (0.0, 0.0, -1.0), G14_TAP, 16.0)
    nxh.subtract(part, body, [fill_cyl])

    # 6c. Bottom G1/4 Drain Port on Z = 12.0 at (X = 32.0, Y = 354.5) -> 10 mm tap drill + Ø6 mm riser into downcomer bottom (Z=55)
    _, drain_tap = nxh.cylinder(part, (32.0, 354.5, Z_MIN - 1.0), (0.0, 0.0, 1.0), G14_TAP, 11.0)
    _, drain_riser = nxh.cylinder(part, (32.0, 354.5, Z_MIN + 8.0), (0.0, 0.0, 1.0), 6.0, 37.0)
    nxh.subtract(part, body, [drain_tap, drain_riser])

    # 7. M4 Tapped Holes (Ø3.3 mm ISO 2306 tap drill)
    # 7a. 16x Front-cover clamping M4 holes on Y = 364.0 (12.0 mm deep, Y = 352..364)
    screw_tools = []
    for sx, sz in COVER_SCREWS:
        _, hc = nxh.cylinder(part, (float(sx), Y_SEAL + 1.0, float(sz)), (0.0, -1.0, 0.0), M4_TAP, 13.0)
        screw_tools.append(hc)
    # 7b. 4x DDC mounting M4 holes on Y = 344.0 (10.0 mm deep, Y = 344..354, 2 mm wall to front channels)
    for bx, bz in DDC_BOLTS:
        _, hc = nxh.cylinder(part, (float(bx), Y_REAR - 1.0, float(bz)), (0.0, 1.0, 0.0), M4_TAP, 11.0)
        screw_tools.append(hc)
    # 7c. 4x Spine mounting M4 holes on Y = 344.0 (8.0 mm deep, Y = 344..352)
    for spx, spz in SPINE_HOLES:
        _, hc = nxh.cylinder(part, (float(spx), Y_REAR - 1.0, float(spz)), (0.0, 1.0, 0.0), M4_TAP, 9.0)
        screw_tools.append(hc)
    nxh.subtract(part, body, screw_tools)

    body.SetName("SRN_S1_HAZNE_001_MANIFOLD_BODY")
    nxh.update()

    # Verify geometry health & mass properties
    ferrs = nxh.feature_errors(part)
    solids = nxh.solids(part)
    ok = nxh.body_ok(part, body)
    vol_mm3 = nxh.mass(part, [body])["volume"]
    bb = nxh.bbox(body)

    nxh.save(part)
    nxf.step_export(part, stp_path, ap242=True, save=True)
    rt = nxf.step_roundtrip_check(stp_path, WORK_DIR, part=part, name="hazne001", restore=part)

    return part, {
        "prt": prt_path,
        "stp": stp_path,
        "solid_count": len(solids),
        "body_ok": ok,
        "feature_errors": ferrs,
        "volume_mm3": round(vol_mm3, 2),
        "mass_pmma_g": round(vol_mm3 * 1.19e-3, 1),  # Cast PMMA density 1.19 g/cm^3
        "bbox": [round(v, 3) for v in bb],
        "step_roundtrip": rt,
    }


def build_front_cover(prt_path, stp_path):
    """Build SRN-S1-HAZNE-002_front_cover (8 mm crystal-clear cast PMMA)."""
    part = nxh.new_part(prt_path)

    nxh.expr(part, "t_cover", T_COVER, "mm", "HAZNE-002 cast PMMA front cover thickness")
    nxh.expr(part, "m4_clr", M4_CLR, "mm", "ISO 273 medium clearance hole for M4")
    nxh.expr(part, "m4_cbore_d", M4_CBORE_D, "mm", "DIN 912 M4 socket head counterbore dia")
    nxh.expr(part, "m4_cbore_h", M4_CBORE_H, "mm", "DIN 912 M4 counterbore depth")

    # 1. Base cover plate (90 x 212 x 8 mm, Y in [364.0, 372.0])
    _, body = nxh.block(part, (X_MIN, Y_SEAL, Z_MIN), (X_MAX - X_MIN, T_COVER, Z_MAX - Z_MIN))

    # Match R=4.0 mm outer vertical corners
    outer_y_edges = [
        e for e in body.GetEdges()
        if abs(nxh.bbox(e)[0] - nxh.bbox(e)[3]) < 0.1 and abs(nxh.bbox(e)[2] - nxh.bbox(e)[5]) < 0.1
    ]
    nxh.attempt("cover_corner_blends", nxf.edge_blend, part, outer_y_edges, 4.0)

    # 2. 16x Counterbored M4 clearance holes matching HAZNE-001
    hole_tools = []
    for sx, sz in COVER_SCREWS:
        _, thru = nxh.cylinder(part, (float(sx), Y_SEAL - 1.0, float(sz)), (0.0, 1.0, 0.0), M4_CLR, T_COVER + 2.0)
        _, cb = nxh.cylinder(part, (float(sx), Y_FRONT + 1.0, float(sz)), (0.0, -1.0, 0.0), M4_CBORE_D, M4_CBORE_H + 1.0)
        hole_tools.append(thru)
        hole_tools.append(cb)
    nxh.subtract(part, body, hole_tools)

    body.SetName("SRN_S1_HAZNE_002_FRONT_COVER")
    nxh.update()

    ferrs = nxh.feature_errors(part)
    solids = nxh.solids(part)
    ok = nxh.body_ok(part, body)
    vol_mm3 = nxh.mass(part, [body])["volume"]
    bb = nxh.bbox(body)

    nxh.save(part)
    nxf.step_export(part, stp_path, ap242=True, save=True)
    rt = nxf.step_roundtrip_check(stp_path, WORK_DIR, part=part, name="hazne002", restore=part)

    return part, {
        "prt": prt_path,
        "stp": stp_path,
        "solid_count": len(solids),
        "body_ok": ok,
        "feature_errors": ferrs,
        "volume_mm3": round(vol_mm3, 2),
        "mass_pmma_g": round(vol_mm3 * 1.19e-3, 1),
        "bbox": [round(v, 3) for v in bb],
        "step_roundtrip": rt,
    }


def build_hazne_assembly(asm_prt, asm_stp, p1_path, p2_path):
    """Build SRN-S1-HAZNE-003_assembly + full interference check against ENV-08, ENV-06, ENV-03."""
    s = NXOpen.Session.GetSession()
    s.Parts.LoadOptions.ComponentLoadMethod = NXOpen.LoadOptions.LoadMethod.SearchDirectories
    s.Parts.LoadOptions.SetSearchDirectories([OUT_DIR, ENV_DIR], [True, True])

    # A. Build deliverable assembly: HAZNE-001 + HAZNE-002 + ENV-08_ddc_pump
    assy = nxa.new_assembly(asm_prt)
    nxh.save(assy)

    c1 = nxa.add_component(assy, p1_path, "HAZNE-001_MANIFOLD", origin=(0.0, 0.0, 0.0), r=R_IDENT, refset="MODEL")
    c2 = nxa.add_component(assy, p2_path, "HAZNE-002_COVER", origin=(0.0, 0.0, 0.0), r=R_IDENT, refset="MODEL")
    c3 = nxa.add_component(
        assy,
        os.path.join(ENV_DIR, "ENV-08_ddc_pump.prt"),
        "ENV-08_DDC_PUMP",
        origin=(DDC_X, Y_REAR, DDC_Z),
        r=R_DDC,
        refset="MODEL",
    )
    for c in (c1, c2, c3):
        nxa.fix(assy, c)
    nxh.update()

    cs_asm = nxa.clearance_set(assy, "HAZNE_ASM_CLASH", zone=0.0)
    clr_asm = nxa.run_clearance(cs_asm)
    hard_asm = [c for c in clr_asm if c.get("type") == "Hard"]

    nxh.save(assy)
    nxf.step_export(assy, asm_stp, ap242=True, save=True)

    # B. Build temporary envelope-interference verification assembly with ENV-06_rad_st30_280 & ENV-03_sfx_l_psu
    chk_prt = os.path.join(WORK_DIR, "hazne_env_check.prt")
    chk = nxa.new_assembly(chk_prt)
    nxh.save(chk)
    env_comps = [
        ("HAZNE-001", p1_path, (0.0, 0.0, 0.0), R_IDENT),
        ("HAZNE-002", p2_path, (0.0, 0.0, 0.0), R_IDENT),
        ("ENV-08_DDC_PUMP", os.path.join(ENV_DIR, "ENV-08_ddc_pump.prt"), (DDC_X, Y_REAR, DDC_Z), R_DDC),
        ("ENV-06_RAD_ST30", os.path.join(ENV_DIR, "ENV-06_rad_st30_280.prt"), (-45.07, 162.0, 96.0), R_RAD),
        ("ENV-03_SFX_L_PSU", os.path.join(ENV_DIR, "ENV-03_sfx_l_psu.prt"), (4.75, 303.0, 208.0), R_PSU),
    ]
    for cname, fpath, orig, rmat in env_comps:
        comp = nxa.add_component(chk, fpath, cname, origin=orig, r=rmat, refset="MODEL")
        nxa.fix(chk, comp)
    nxh.update()

    cs_env = nxa.clearance_set(chk, "HAZNE_ENV_CLASH", zone=0.0)
    clr_env = nxa.run_clearance(cs_env)
    hard_env = [c for c in clr_env if c.get("type") == "Hard"]
    nxh.save(chk)

    return {
        "prt": asm_prt,
        "stp": asm_stp,
        "asm_clearance": clr_asm,
        "asm_hard_clash_count": len(hard_asm),
        "env_clearance": clr_env,
        "env_hard_clash_count": len(hard_env),
        "env_hard_clashes": hard_env,
    }


def main():
    res = {"result": "FAIL", "parts": {}, "assembly": {}}
    try:
        # Clean scratch check files so journal is 100% re-runnable
        for fn in os.listdir(WORK_DIR):
            if fn.endswith("_check.prt") or fn.endswith("_check_tmp.prt") or fn == "hazne_env_check.prt":
                try:
                    os.remove(os.path.join(WORK_DIR, fn))
                except OSError:
                    pass
        p1_prt = os.path.join(OUT_DIR, "SRN-S1-HAZNE-001_manifold_body.prt")
        p1_stp = os.path.join(OUT_DIR, "SRN-S1-HAZNE-001_manifold_body.stp")
        p2_prt = os.path.join(OUT_DIR, "SRN-S1-HAZNE-002_front_cover.prt")
        p2_stp = os.path.join(OUT_DIR, "SRN-S1-HAZNE-002_front_cover.stp")
        asm_prt = os.path.join(OUT_DIR, "SRN-S1-HAZNE-003_assembly.prt")
        asm_stp = os.path.join(OUT_DIR, "SRN-S1-HAZNE-003_assembly.stp")

        _, r1 = build_manifold_body(p1_prt, p1_stp)
        res["parts"]["HAZNE-001"] = r1

        _, r2 = build_front_cover(p2_prt, p2_stp)
        res["parts"]["HAZNE-002"] = r2

        r3 = build_hazne_assembly(asm_prt, asm_stp, p1_prt, p2_prt)
        res["assembly"] = r3

        ok_all = (
            r1["solid_count"] == 1
            and r1["body_ok"]
            and not r1["feature_errors"]
            and r2["solid_count"] == 1
            and r2["body_ok"]
            and not r2["feature_errors"]
            and r3["asm_hard_clash_count"] == 0
            and r3["env_hard_clash_count"] == 0
        )
        res["result"] = "PASS" if ok_all else "FAIL"
    except Exception:
        res["error"] = traceback.format_exc()

    nxh.write_json(RESULT_JSON, res)


if __name__ == "__main__":
    main()
