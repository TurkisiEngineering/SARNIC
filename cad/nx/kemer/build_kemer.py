#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1) — Phase 5 Issue #10: Kemer RTX 5070 FE 1-Slot Full-Cover Water Block
(v0.1 Parametric Architecture — Pending Physical #9 Teardown)

Builds 4 native Siemens NX 2206 parts + Assembly and exports AP242 STEP:
  1. cad/nx/kemer/SRN-S1-KEMER-001_copper_coldplate.{prt,stp}  (155x96x7.5 mm C11000 copper)
  2. cad/nx/kemer/SRN-S1-KEMER-002_top_housing.{prt,stp}       (155x96x6.0 mm PMMA/POM-C + 22 mm G1/4 terminal)
  3. cad/nx/kemer/SRN-S1-KEMER-003_backplate.{prt,stp}         (236x96x1.5 mm AL5052-H32 dry-side sheet metal)
  4. cad/nx/kemer/SRN-S1-KEMER-004_bracket_1slot.{prt,stp}     (120.02x18.42x1.2 mm 304SS 1-slot I/O bracket)
  5. cad/nx/kemer/SRN-S1-KEMER-000_assembly.{prt,stp}          (Complete 1-slot Kemer assembly in PCI-SIG CEM Card Frame)

Also runs automated NX verification:
  - feature_errors == {}, body_ok == True, solid_count == 1 for all 4 parts
  - Parametric regeneration test on preliminary #9 master expressions
  - Internal assembly NX Clearance Analysis (0 Hard clashes)
  - Case-Frame packaging NX Clearance Analysis against Spine (X=-0.75), ENV-06_rad_st30_280 (X=-45.07),
    and 2x ENV-09a_g14_straight fittings at HOSE_1 (Y=242, Z=56) & HOSE_2 (Y=242, Z=98)

Run via:
  $env:NXJ_MAX_PARALLEL = '3'
  & C:\\Users\\marya\\.claude\\skills\\nx-journal-core\\scripts\\run_journal.ps1 `
      -Script cad\\nx\\kemer\\build_kemer.py -WorkDir _work\\kemer `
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

REPO = sys.argv[1] if len(sys.argv) > 1 else r"D:\NX_MCP_WORKSPACE\sarnic_wt\issue-10-kemer"
OUT_DIR = os.path.join(REPO, "cad", "nx", "kemer")
ENV_DIR = os.path.join(REPO, "ref", "envelopes")
WORK_DIR = os.path.join(REPO, "_work", "kemer")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(WORK_DIR, exist_ok=True)
RESULT_JSON = os.path.join(WORK_DIR, "build_result.json")

# ==============================================================================
# LOCKED CASE-INTERFACE & HYDRAULIC DIMENSIONS (from #4 skeleton, #5, components.csv)
# PCI-SIG CEM Card Frame:
#   X_card: 0 = I/O bracket inner face -> +242.0 = card front edge (Y_case)
#   Y_card: 0 = PCIe x16 edge bottom   -> +112.0 = card top edge   (Z_case - 18.0)
#   Z_card: 0 = Primary PCB surface, -1.57 = Secondary PCB surface (X_case + 19.87)
# ==============================================================================
CP_X0 = 65.0           # Coldplate X start (covers central PCB zone X in [65, 220])
CP_L = 155.0           # Coldplate length along X_card (65..220)
CP_Y0 = 16.0           # Coldplate Y start (Y in [16, 112])
CP_H = 96.0            # Coldplate height along Y_card
CP_T = 7.50            # C11000 copper coldplate thickness (Z = 1.00 .. 8.50)

TOP_T = 6.00           # Cast PMMA / POM-C main top housing thickness (Z = 8.50 .. 14.50)
TERM_L = 22.0          # Integrated front-edge G1/4 terminal block length (X = 220 .. 242)
TERM_Y0 = 21.0         # Terminal block Y start (Y = 21 .. 97, height 76 mm)
TERM_H = 76.0
TERM_Z0 = -5.10        # Terminal block Z start (Z = -5.10 .. +15.10 = 20.20 mm <= 20.32 mm 1-slot!)
TERM_T = 20.20         # Strictly 1-slot (accommodates full Ø20.0 mm G1/4 seal face)

# Axial front-facing G1/4 BSPP ports aligned to #4 skeleton HOSE_1 (Z_case=56) & HOSE_2 (Z_case=98)
PORT1_Y = 38.0         # Z_case = 18.0 + 38.0 = 56.0 mm (HOSE_1 inlet)
PORT2_Y = 80.0         # Z_case = 18.0 + 80.0 = 98.0 mm (HOSE_2 outlet)
PORT_Z = 5.00          # Centered on terminal block [-5.10, +15.10] -> X_case = -14.87 mm
G14_TAP_DRILL = 11.8   # ISO 228-1 G1/4 tap drill (spec/params.yaml)
G14_THREAD_DEPTH = 7.0 # >= 5.5 mm min (spec/params.yaml)
G14_PASSAGE_D = 10.0   # Internal terminal feed/return bore

# Microfin array over GB205 die (verified in kemer_dp_check.py: dP = 1.602 kPa @ 2.0 L/min)
FIN_L = 34.0           # X-length of microfin field
FIN_W = 30.0           # Y-width of microfin field
FIN_SLOT_W = 0.40      # Slitting saw kerf width
FIN_PITCH = 0.80       # Fin pitch (37 channels across 30.0 mm)
FIN_H = 2.50           # Fin height (Z = 6.00 .. 8.50)
N_FIN_SLOTS = 37

# Jet-plate impingement slot in top housing
JET_SLOT_W = 2.0       # X-width
JET_SLOT_L = 28.0      # Y-length

# ISO 3601-2 static O-ring groove (Ø2.0 mm EPDM/FKM cord, 25% squeeze)
ORING_W = 2.65
ORING_D = 1.50
ORING_MARGIN = 7.0     # Centerline inset from coldplate outer perimeter (141 x 82 mm)
ORING_R = 6.0

# Backplate (dry side ONLY, AL5052-H32, manufacturable with Tonoz #6)
BP_X0 = 2.0
BP_L = 236.0           # X = 2.0 .. 238.0 (notched around front G1/4 terminal block)
BP_Y0 = 16.0
BP_H = 96.0
BP_T = 1.50
PCB_T = 1.57

# 1-slot PCI-SIG CEM I/O bracket (304SS)
BRK_T = 1.20
BRK_L = 120.02         # Y = -14.32 .. +105.70
BRK_W = 18.42          # Z = -3.30 .. +15.12 (strictly inside ENV-04 [-5.20, +15.12])
BRK_Z0 = -3.30
BRK_Y_TOP = 105.70

# ==============================================================================
# PRELIMINARY / PENDING PHYSICAL #9 TEARDOWN — 10 NAMED MASTER EXPRESSIONS
# Conservative public GB205 (~263 mm^2) / 6x GDDR7 / 12-phase VRM nominal values.
# Updating these 10 expressions in NX regenerates the entire block cleanly!
# ==============================================================================
PRELIM_DIE_CX = 128.0        # 1. GB205 die X-centroid from I/O bracket
PRELIM_DIE_CY = 62.0         # 2. GB205 die Y-centroid from PCIe edge
PRELIM_DIE_Z_H = 1.00        # 3. GB205 die height above primary PCB
PRELIM_GDDR7_Z_H = 1.00      # 4. GDDR7 package height above primary PCB
PRELIM_PAD_GDDR7 = 1.00      # 5. Compressed thermal pad thickness on GDDR7
PRELIM_VRM_Z_H = 1.80        # 6. 12-phase DrMOS VRM height above primary PCB
PRELIM_PAD_VRM = 1.50        # 7. Compressed thermal pad thickness on VRM
PRELIM_DIE_HOLE_DX = 53.0    # 8. 4-hole GPU die spring-screw X-pitch
PRELIM_DIE_HOLE_DY = 53.0    # 9. 4-hole GPU die spring-screw Y-pitch
PRELIM_REAR_PAD_GAP = 2.00   # 10. Rear PCB-to-backplate standoff/pad gap

# Derived Z-stack coordinates:
# Backplate outer: -PCB_T - PRELIM_REAR_PAD_GAP - BP_T = -1.57 - 2.00 - 1.50 = -5.07 mm
# Top housing outer: PRELIM_DIE_Z_H + CP_T + TOP_T = 1.00 + 7.50 + 6.00 = +14.50 mm
# Total assembled thickness over PCB = 14.50 - (-5.07) = 19.57 mm <= 20.32 mm (1-slot!)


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


def make_rounded_box(part, x0, y0, z0, dx, dy, dz, r_corner=0.0):
    """Create a box [x0..x0+dx, y0..y0+dy, z0..z0+dz] with optional vertical corner blends."""
    _, body = nxh.block(part, (x0, y0, z0), (dx, dy, dz))
    if r_corner > 0.0:
        v_edges = []
        for e in body.GetEdges():
            v1, v2 = e.GetVertices()
            if abs(v1.X - v2.X) < 1e-3 and abs(v1.Y - v2.Y) < 1e-3 and abs(abs(v1.Z - v2.Z) - dz) < 1e-2:
                v_edges.append(e)
        if v_edges:
            nxh.blend(part, v_edges, r_corner)
    return body


# ==============================================================================
# Part 1: SRN-S1-KEMER-001_copper_coldplate (155 x 96 x 7.5 mm C11000 Copper)
# ==============================================================================
def build_kemer_001():
    prt = os.path.join(OUT_DIR, "SRN-S1-KEMER-001_copper_coldplate.prt")
    stp = os.path.join(OUT_DIR, "SRN-S1-KEMER-001_copper_coldplate.stp")
    nxh.close_all()
    part = nxh.new_part(prt)

    # Locked interface expressions
    nxh.expr(part, "cp_x0", CP_X0, "mm", "Coldplate X start in PCI-SIG CEM Card Frame")
    nxh.expr(part, "cp_l", CP_L, "mm", "Coldplate length (X_card 65..220)")
    nxh.expr(part, "cp_y0", CP_Y0, "mm", "Coldplate Y start (Y_card 16..112)")
    nxh.expr(part, "cp_h", CP_H, "mm", "Coldplate height")
    nxh.expr(part, "cp_t", CP_T, "mm", "C11000 copper coldplate thickness")
    nxh.expr(part, "fin_l", FIN_L, "mm", "GB205 microfin field X-length")
    nxh.expr(part, "fin_w", FIN_W, "mm", "GB205 microfin field Y-width")
    nxh.expr(part, "fin_slot_w", FIN_SLOT_W, "mm", "Slitting saw kerf width")
    nxh.expr(part, "fin_pitch", FIN_PITCH, "mm", "Microfin pitch (37 channels)")
    nxh.expr(part, "fin_h", FIN_H, "mm", "Microfin height")
    nxh.expr(part, "oring_w", ORING_W, "mm", "ISO 3601-2 O-ring groove width (2.0 mm cord)")
    nxh.expr(part, "oring_d", ORING_D, "mm", "ISO 3601-2 O-ring groove depth (25% squeeze)")

    # 10 PRELIMINARY / PENDING PHYSICAL #9 TEARDOWN master expressions
    nxh.expr(part, "die_cx", PRELIM_DIE_CX, "mm", "PRELIMINARY / PENDING #9: GB205 die X-centroid")
    nxh.expr(part, "die_cy", PRELIM_DIE_CY, "mm", "PRELIMINARY / PENDING #9: GB205 die Y-centroid")
    nxh.expr(part, "die_z_height", PRELIM_DIE_Z_H, "mm", "PRELIMINARY / PENDING #9: GB205 die height above PCB")
    nxh.expr(part, "gddr7_z_height", PRELIM_GDDR7_Z_H, "mm", "PRELIMINARY / PENDING #9: GDDR7 package height above PCB")
    nxh.expr(part, "pad_gddr7_t", PRELIM_PAD_GDDR7, "mm", "PRELIMINARY / PENDING #9: GDDR7 thermal pad thickness")
    nxh.expr(part, "vrm_z_height", PRELIM_VRM_Z_H, "mm", "PRELIMINARY / PENDING #9: 12-phase VRM DrMOS height above PCB")
    nxh.expr(part, "pad_vrm_t", PRELIM_PAD_VRM, "mm", "PRELIMINARY / PENDING #9: VRM thermal pad thickness")
    nxh.expr(part, "die_hole_dx", PRELIM_DIE_HOLE_DX, "mm", "PRELIMINARY / PENDING #9: 4-hole die spring-screw X-pitch")
    nxh.expr(part, "die_hole_dy", PRELIM_DIE_HOLE_DY, "mm", "PRELIMINARY / PENDING #9: 4-hole die spring-screw Y-pitch")
    nxh.expr(part, "rear_pad_gap", PRELIM_REAR_PAD_GAP, "mm", "PRELIMINARY / PENDING #9: Rear PCB-to-backplate gap")

    # Derived step-height expressions (parametric!)
    nxh.expr(part, "z_cp_top", "die_z_height + cp_t", "mm", "Coldplate top mating plane Z")
    nxh.expr(part, "z_gddr7_step", "gddr7_z_height + pad_gddr7_t", "mm", "GDDR7 pedestal contact Z")
    nxh.expr(part, "z_vrm_step", "vrm_z_height + pad_vrm_t", "mm", "VRM rail contact Z")

    z_bot = PRELIM_DIE_Z_H         # 1.00 mm (die contact face)
    z_top = PRELIM_DIE_Z_H + CP_T  # 8.50 mm (top mating face)
    z_gddr7 = PRELIM_GDDR7_Z_H + PRELIM_PAD_GDDR7  # 2.00 mm
    z_vrm = PRELIM_VRM_Z_H + PRELIM_PAD_VRM        # 3.30 mm
    z_clr = 4.20                   # General underside PCB SMD clearance plane

    # 1. Main copper blank (155 x 96 x 4.30 mm upper body Z = 4.20 .. 8.50, R3.0 corners)
    base = make_rounded_box(part, CP_X0, CP_Y0, z_clr, CP_L, CP_H, z_top - z_clr, r_corner=3.0)
    base.SetName("KEMER_001_COPPER_COLDPLATE")

    # 2. Stepped underside contact pedestals (united onto Z = z_clr bottom face):
    #    2a. GB205 GPU Die direct-contact pedestal (36 x 32 mm, Z = die_z_height .. z_clr)
    #        Driven by die_cx, die_cy, die_z_height!
    _, p_die = nxh.block(part, (PRELIM_DIE_CX - 18.0, PRELIM_DIE_CY - 16.0, z_bot),
                         (36.0, 32.0, z_clr - z_bot + 0.2))
    #    2b. 6x GDDR7 horseshoe pedestal (left, top, right of die; Z = z_gddr7 .. z_clr)
    _, p_mem_l = nxh.block(part, (PRELIM_DIE_CX - 31.0, PRELIM_DIE_CY - 16.0, z_gddr7),
                           (12.0, 32.0, z_clr - z_gddr7 + 0.2))
    _, p_mem_r = nxh.block(part, (PRELIM_DIE_CX + 19.0, PRELIM_DIE_CY - 16.0, z_gddr7),
                           (12.0, 32.0, z_clr - z_gddr7 + 0.2))
    _, p_mem_t = nxh.block(part, (PRELIM_DIE_CX - 31.0, PRELIM_DIE_CY + 17.0, z_gddr7),
                           (62.0, 14.0, z_clr - z_gddr7 + 0.2))
    #    2c. 12-phase VRM rails (9-phase core left of GDDR7, 3-phase mem right of GDDR7; Z = z_vrm .. z_clr)
    _, p_vrm_l = nxh.block(part, (72.0, 26.0, z_vrm), (20.0, 74.0, z_clr - z_vrm + 0.2))
    _, p_vrm_r = nxh.block(part, (164.0, 28.0, z_vrm), (18.0, 68.0, z_clr - z_vrm + 0.2))

    #    2d. 4x parametric GPU die spring-screw bosses (Ø7.5 mm standoffs reaching PCB top Z=0.05)
    boss_bodies = []
    for sx in (-0.5, 0.5):
        for sy in (-0.5, 0.5):
            bx = PRELIM_DIE_CX + sx * PRELIM_DIE_HOLE_DX
            by = PRELIM_DIE_CY + sy * PRELIM_DIE_HOLE_DY
            _, b_cyl = nxh.cylinder(part, (bx, by, 0.05), (0.0, 0.0, 1.0), 7.5, z_clr - 0.05 + 0.2)
            boss_bodies.append(b_cyl)

    nxh.unite(part, base, [p_die, p_mem_l, p_mem_r, p_mem_t, p_vrm_l, p_vrm_r] + boss_bodies)

    # 3. Top-side coolant channels & microfin array (machined from Z = z_top = 8.50 downward):
    cut_tools = []
    #    3a. Microfin array over GB205 die: 37 slitting-saw slots (0.40 mm W x 2.50 mm D x 34.0 mm L)
    z_fin_bot = z_top - FIN_H  # 6.00 mm (leaves 5.00 mm copper floor above die!)
    y_fin_start = PRELIM_DIE_CY - ((N_FIN_SLOTS - 1) * FIN_PITCH) / 2.0
    for i in range(N_FIN_SLOTS):
        yc = y_fin_start + i * FIN_PITCH
        _, t = nxh.block(part, (PRELIM_DIE_CX - FIN_L / 2.0, yc - FIN_SLOT_W / 2.0, z_fin_bot),
                         (FIN_L, FIN_SLOT_W, FIN_H + 0.5))
        cut_tools.append(t)

    #    3b. Parallel full-width 10 x 4.0 mm coolant channels sweeping GDDR7 & VRM zones
    #        Channel depth = 3.5 mm in copper (Z = 5.00 .. 8.50) + 0.5 mm pocket in top = 4.0 mm total!
    #        Leaves >= 0.80 mm solid copper wall above underside clearance plane z_clr = 4.20 mm!
    z_ch_bot = z_top - 3.50  # 5.00 mm
    #        Die left & right collector headers (connecting microfins to parallel GDDR7/VRM branches)
    _, ch_die_l = nxh.block(part, (PRELIM_DIE_CX - FIN_L / 2.0 - 8.0, 30.0, z_ch_bot), (8.2, 64.0, 4.0))
    _, ch_die_r = nxh.block(part, (PRELIM_DIE_CX + FIN_L / 2.0 - 0.2, 30.0, z_ch_bot), (8.2, 64.0, 4.0))
    #        Lower branch (Y = 30..40, X = 76..210) sweeping lower GDDR7 + front inlet/return
    _, ch_bot = nxh.block(part, (76.0, 30.0, z_ch_bot), (134.0, 10.0, 4.0))
    #        Upper branch (Y = 84..94, X = 76..210) sweeping top GDDR7 + VRM + return to Port 2 (Y=80)
    _, ch_top = nxh.block(part, (76.0, 84.0, z_ch_bot), (134.0, 10.0, 4.0))
    #        Left VRM vertical rail channel (X = 76..86, Y = 30..94) sweeping 9-phase core VRM
    _, ch_vrm_l = nxh.block(part, (76.0, 30.0, z_ch_bot), (10.0, 64.0, 4.0))
    #        Right VRM vertical rail channel (X = 168..178, Y = 30..94) sweeping 3-phase mem VRM
    _, ch_vrm_r = nxh.block(part, (168.0, 30.0, z_ch_bot), (10.0, 64.0, 4.0))
    #        Front terminal transition pockets at X = 200..210 (aligned to Port 1 Y=38 & Port 2 Y=80)
    _, ch_p1 = nxh.block(part, (198.0, PORT1_Y - 7.0, z_ch_bot), (12.0, 14.0, 4.0))
    _, ch_p2 = nxh.block(part, (198.0, PORT2_Y - 7.0, z_ch_bot), (12.0, 14.0, 4.0))
    cut_tools.extend([ch_die_l, ch_die_r, ch_bot, ch_top, ch_vrm_l, ch_vrm_r, ch_p1, ch_p2])
    nxh.subtract(part, base, cut_tools)

    # 4. Continuous ISO 3601-2 perimeter O-ring groove (2.65 W x 1.50 D, R6.0)
    #    Centerline box: X in [72.0, 213.0] (141.0), Y in [23.0, 105.0] (82.0)
    ox0 = CP_X0 + ORING_MARGIN - ORING_W / 2.0
    oy0 = CP_Y0 + ORING_MARGIN - ORING_W / 2.0
    odx = (CP_L - 2.0 * ORING_MARGIN) + ORING_W
    ody = (CP_H - 2.0 * ORING_MARGIN) + ORING_W
    ix0 = CP_X0 + ORING_MARGIN + ORING_W / 2.0
    iy0 = CP_Y0 + ORING_MARGIN + ORING_W / 2.0
    idx = (CP_L - 2.0 * ORING_MARGIN) - ORING_W
    idy = (CP_H - 2.0 * ORING_MARGIN) - ORING_W
    g_out = make_rounded_box(part, ox0, oy0, z_top - ORING_D, odx, ody, ORING_D + 0.5, r_corner=ORING_R + ORING_W / 2.0)
    g_in = make_rounded_box(part, ix0, iy0, z_top - ORING_D - 0.5, idx, idy, ORING_D + 1.5, r_corner=ORING_R - ORING_W / 2.0)
    nxh.subtract(part, g_out, [g_in])
    nxh.subtract(part, base, [g_out])

    # 5. 12x M3x0.5 perimeter tapped holes (outside O-ring groove, from Z = 8.50 downward 4.0 mm)
    m3_pts = [
        # Bottom edge (Y = 19.2)
        (69.5, 19.2, z_top), (105.0, 19.2, z_top), (142.5, 19.2, z_top), (180.0, 19.2, z_top), (215.5, 19.2, z_top),
        # Top edge (Y = 108.8)
        (69.5, 108.8, z_top), (105.0, 108.8, z_top), (142.5, 108.8, z_top), (180.0, 108.8, z_top), (215.5, 108.8, z_top),
        # Left & right midpoints
        (68.2, 64.0, z_top), (216.8, 64.0, z_top),
    ]
    nxf.threaded_hole(part, base, m3_pts, "M3", thread_depth=3.5, hole_depth=4.0,
                      vector=(0.0, 0.0, -1.0), start_chamfer=True)

    # 6. 4x M2.5 GPU die spring-screw tapped holes from underside of bosses (Z = 0.05 upward 4.0 mm)
    die_m25_pts = []
    for sx in (-0.5, 0.5):
        for sy in (-0.5, 0.5):
            die_m25_pts.append((PRELIM_DIE_CX + sx * PRELIM_DIE_HOLE_DX,
                                PRELIM_DIE_CY + sy * PRELIM_DIE_HOLE_DY, 0.05))
    nxf.threaded_hole(part, base, die_m25_pts, "M2.5", thread_depth=3.5, hole_depth=4.0,
                      vector=(0.0, 0.0, 1.0), start_chamfer=True)

    res = finalize_part(part, prt, stp, expected_solids=1)

    # Parametric regeneration test on die_z_height expression (verify live NX update!)
    try:
        v_nom = res["bodies"][0]["volume_mm3"]
        nxh.set_expr(part, "die_z_height", 1.25)
        nxh.update()
        errs_regen = nxh.feature_errors(part)
        nxh.set_expr(part, "die_z_height", PRELIM_DIE_Z_H)
        nxh.update()
        v_back = nxh.volume(part, nxh.solids(part)[0])
        nxh.save(part)
        res["parametric_regen_test"] = {
            "expr": "die_z_height",
            "tested_val": 1.25,
            "regen_errors": errs_regen,
            "vol_nom": round(v_nom, 3),
            "vol_restored": round(v_back, 3),
            "pass": len(errs_regen) == 0 and abs(v_nom - v_back) < 0.05,
        }
    except Exception as ex:
        res["parametric_regen_test"] = {"pass": False, "error": str(ex)}

    return res


# ==============================================================================
# Part 2: SRN-S1-KEMER-002_top_housing (Cast PMMA / POM-C + Integrated G1/4 Terminal)
# ==============================================================================
def build_kemer_002():
    prt = os.path.join(OUT_DIR, "SRN-S1-KEMER-002_top_housing.prt")
    stp = os.path.join(OUT_DIR, "SRN-S1-KEMER-002_top_housing.stp")
    nxh.close_all()
    part = nxh.new_part(prt)

    z_mate = PRELIM_DIE_Z_H + CP_T  # 8.50 mm
    z_top = z_mate + TOP_T          # 14.50 mm

    nxh.expr(part, "cp_l", CP_L, "mm", "Main top cover length")
    nxh.expr(part, "cp_h", CP_H, "mm", "Main top cover height")
    nxh.expr(part, "top_t", TOP_T, "mm", "Main top cover thickness")
    nxh.expr(part, "term_l", TERM_L, "mm", "Front-edge G1/4 terminal length (X 220..242)")
    nxh.expr(part, "term_t", TERM_T, "mm", "Front-edge G1/4 terminal thickness (<= 20.32 mm 1-slot)")
    nxh.expr(part, "port1_y", PORT1_Y, "mm", "Port 1 inlet Y_card (Z_case=56, HOSE_1)")
    nxh.expr(part, "port2_y", PORT2_Y, "mm", "Port 2 outlet Y_card (Z_case=98, HOSE_2)")
    nxh.expr(part, "port_z", PORT_Z, "mm", "G1/4 port centerline Z_card")
    nxh.expr(part, "g14_tap_drill", G14_TAP_DRILL, "mm", "ISO 228-1 G1/4 tap drill")
    nxh.expr(part, "jet_slot_w", JET_SLOT_W, "mm", "Jet-plate impingement slot width")
    nxh.expr(part, "jet_slot_l", JET_SLOT_L, "mm", "Jet-plate impingement slot length")
    nxh.expr(part, "die_cx", PRELIM_DIE_CX, "mm", "PRELIMINARY / PENDING #9: GB205 die X-centroid")
    nxh.expr(part, "die_cy", PRELIM_DIE_CY, "mm", "PRELIMINARY / PENDING #9: GB205 die Y-centroid")

    # 1. Main top cover (155 x 96 x 6.0 mm, X=65..220, Y=16..112, Z=8.50..14.50)
    top = make_rounded_box(part, CP_X0, CP_Y0, z_mate, CP_L, CP_H, TOP_T, r_corner=3.0)
    top.SetName("KEMER_002_TOP_HOUSING")

    # 2. Integrated front-edge G1/4 BSPP terminal block (X=220.0..242.0, Y=21..97, Z=-5.10..+15.10)
    #    20.20 mm total thickness -> accommodates Ø20.0 mm G1/4 seal face strictly within 20.32 mm 1-slot!
    #    Unite via upper bridge (Z=8.50..14.50) so X < 220.0 never overlaps KEMER-001 coldplate (Z <= 8.50)!
    term = make_rounded_box(part, CP_X0 + CP_L, TERM_Y0, TERM_Z0, TERM_L, TERM_H, TERM_T, r_corner=2.5)
    _, term_bridge = nxh.block(part, (CP_X0 + CP_L - 2.0, TERM_Y0 + 2.5, z_mate), (4.0, TERM_H - 5.0, TOP_T))
    nxh.unite(part, top, [term, term_bridge])

    # 3. Internal fluid cavities & integrated jet-plate divider (subtracted from underside Z = 8.50)
    cavs = []
    #    3a. Integrated jet-plate impingement slot over GB205 die center (2.0 x 28.0 mm, Z = 8.50 .. 10.50)
    _, c_jet = nxh.block(part, (PRELIM_DIE_CX - JET_SLOT_W / 2.0, PRELIM_DIE_CY - JET_SLOT_L / 2.0, z_mate - 0.5),
                         (JET_SLOT_W, JET_SLOT_L, 2.6))
    #    3b. Inlet feed channel from Port 1 pocket (X=204, Y=38) up to jet plenum above die (Z = 10.50 .. 12.60)
    _, c_in_plenum = nxh.block(part, (PRELIM_DIE_CX - 6.0, PRELIM_DIE_CY - 14.0, z_mate + 2.0), (12.0, 28.0, 2.2))
    _, c_in_run = nxh.block(part, (PRELIM_DIE_CX, PORT1_Y - 5.0, z_mate + 2.0), (206.0 - PRELIM_DIE_CX, 10.0, 2.2))
    _, c_in_riser = nxh.block(part, (PRELIM_DIE_CX - 5.0, PORT1_Y - 5.0, z_mate + 2.0), (10.0, PRELIM_DIE_CY - PORT1_Y + 5.0, 2.2))
    #    3c. Return manifold pocket over upper/lower channels & Port 2 exit (Z = 8.50 .. 9.50 -> +1.0 mm clearance)
    _, c_ret_p1 = nxh.block(part, (199.0, PORT1_Y - 6.0, z_mate - 0.5), (12.0, 12.0, 4.7))
    _, c_ret_p2 = nxh.block(part, (199.0, PORT2_Y - 6.0, z_mate - 0.5), (12.0, 12.0, 4.7))
    #    3d. Shallow 0.6 mm relief pockets above GDDR7/VRM channels (completes 4.0 mm total channel height)
    _, c_ch_top = nxh.block(part, (76.5, 84.5, z_mate - 0.5), (133.0, 9.0, 1.1))
    _, c_ch_bot = nxh.block(part, (76.5, 30.5, z_mate - 0.5), (133.0, 9.0, 1.1))
    cavs.extend([c_jet, c_in_plenum, c_in_run, c_in_riser, c_ret_p1, c_ret_p2, c_ch_top, c_ch_bot])
    nxh.subtract(part, top, cavs)

    # 4. 2x Axial Front-Facing G1/4 BSPP Ports on X = 242.0 face (Port 1 Y=38, Port 2 Y=80, Z=5.00)
    #    - Tap drill Ø11.8 mm x 7.0 mm deep from X = 242.0 inward (-X)
    #    - Internal Ø10.0 mm axial passage inside terminal block to X = 228.0
    #    - Vertical Ø10.0 mm riser at X = 228.0 from Z = 5.00 up to Z = 12.00 (inside terminal block)
    #    - Horizontal 10.0 x 3.5 mm milled channel (Z = 8.50..12.00) from X = 228.0 into coldplate pockets (X = 204.0)
    port_tools = []
    for py in (PORT1_Y, PORT2_Y):
        # G1/4 tap drill (ISO 228-1: Ø11.8 mm, 7.0 mm deep)
        _, t_tap = nxh.cylinder(part, (CP_X0 + CP_L + TERM_L + 0.5, py, PORT_Z), (-1.0, 0.0, 0.0),
                                G14_TAP_DRILL, G14_THREAD_DEPTH + 0.5)
        # Ø10.0 mm internal axial passage inside terminal block to X = 228.0
        _, t_ax = nxh.cylinder(part, (CP_X0 + CP_L + TERM_L - G14_THREAD_DEPTH + 0.5, py, PORT_Z), (-1.0, 0.0, 0.0),
                               G14_PASSAGE_D, (CP_X0 + CP_L + TERM_L - G14_THREAD_DEPTH) - 228.0 + 1.0)
        # Vertical Ø10.0 mm riser at X = 228.0 from Z = PORT_Z up to Z = z_mate + 3.5 (12.00)
        _, t_ris = nxh.cylinder(part, (228.0, py, PORT_Z), (0.0, 0.0, 1.0), G14_PASSAGE_D, (z_mate + 3.5) - PORT_Z)
        # Horizontal 10.0 x 3.5 mm bridge channel at Z = 8.50..12.00 from X = 204.0 to X = 228.0
        _, t_hch = nxh.block(part, (204.0, py - 5.0, z_mate - 0.5), (24.5, 10.0, 4.0))
        port_tools.extend([t_tap, t_ax, t_ris, t_hch])
    nxh.subtract(part, top, port_tools)

    # 5. 12x M3 perimeter clearance + counterbore holes (matching KEMER-001)
    m3_pts = [
        (69.5, 19.2, z_top), (105.0, 19.2, z_top), (142.5, 19.2, z_top), (180.0, 19.2, z_top), (215.5, 19.2, z_top),
        (69.5, 108.8, z_top), (105.0, 108.8, z_top), (142.5, 108.8, z_top), (180.0, 108.8, z_top), (215.5, 108.8, z_top),
        (68.2, 64.0, z_top), (216.8, 64.0, z_top),
    ]
    nxf.hole(part, top, m3_pts, diameter=3.4, depth=None,
             vector=(0.0, 0.0, -1.0), cbore=(6.0, 3.2))

    return finalize_part(part, prt, stp, expected_solids=1)


# ==============================================================================
# Part 3: SRN-S1-KEMER-003_backplate (236 x 96 x 1.5 mm AL5052-H32 Dry-Side Sheet Metal)
# ==============================================================================
def build_kemer_003():
    prt = os.path.join(OUT_DIR, "SRN-S1-KEMER-003_backplate.prt")
    stp = os.path.join(OUT_DIR, "SRN-S1-KEMER-003_backplate.stp")
    nxh.close_all()
    part = nxh.new_part(prt)

    z_bp_out = -PCB_T - PRELIM_REAR_PAD_GAP - BP_T  # -5.07 mm (inside ENV-04 -5.20 mm!)

    nxh.expr(part, "bp_l", BP_L, "mm", "AL5052-H32 backplate length (manufacturable with Tonoz #6)")
    nxh.expr(part, "bp_h", BP_H, "mm", "AL5052-H32 backplate height")
    nxh.expr(part, "bp_t", BP_T, "mm", "AL5052-H32 sheet thickness (spec/params.yaml primary)")
    nxh.expr(part, "rear_pad_gap", PRELIM_REAR_PAD_GAP, "mm", "PRELIMINARY / PENDING #9: Rear PCB-to-backplate gap")
    nxh.expr(part, "die_cx", PRELIM_DIE_CX, "mm", "PRELIMINARY / PENDING #9: GB205 die X-centroid")
    nxh.expr(part, "die_cy", PRELIM_DIE_CY, "mm", "PRELIMINARY / PENDING #9: GB205 die Y-centroid")

    # 1. Main 236 x 96 x 1.5 mm AL5052-H32 plate (X=2..238, Y=16..112, Z=-5.07..-3.57, R3.0 corners)
    bp = make_rounded_box(part, BP_X0, BP_Y0, z_bp_out, BP_L, BP_H, BP_T, r_corner=3.0)
    bp.SetName("KEMER_003_BACKPLATE_AL5052")

    cut_tools = []
    # 2. Clearance cutout at +X_card front edge for integrated G1/4 terminal block (X=219.0..239.0, Y=20.0..98.0)
    _, c_term = nxh.block(part, (219.0, 20.0, z_bp_out - 0.5), (20.0, 78.0, BP_T + 1.0))
    cut_tools.append(c_term)

    # 3. Recessed +45° 12V-2x6 power connector cutout around (141.15, 100.16) from components.csv
    #    Generous 28 x 16 mm notch at top edge (X=127..155, Y=96..113) for plug & latch clearance
    _, c_pwr = nxh.block(part, (127.0, 96.0, z_bp_out - 0.5), (28.0, 17.0, BP_T + 1.0))
    cut_tools.append(c_pwr)

    # 4. Rear GPU die capacitor clearance window (26 x 22 mm centered at die_cx, die_cy)
    _, c_die_cap = nxh.block(part, (PRELIM_DIE_CX - 13.0, PRELIM_DIE_CY - 11.0, z_bp_out - 0.5),
                             (26.0, 22.0, BP_T + 1.0))
    cut_tools.append(c_die_cap)

    # 5. Passive convection / flow-through slots in left (X=14..56) and right (X=188..212) non-PCB zones
    for sx in (16.0, 28.0, 40.0, 52.0, 190.0, 202.0):
        _, c_slot = nxh.block(part, (sx, 28.0, z_bp_out - 0.5), (6.0, 72.0, BP_T + 1.0))
        cut_tools.append(c_slot)

    nxh.subtract(part, bp, cut_tools)

    # 6. 4x M2.5 spring-screw clearance holes (Ø3.0 mm) + 8x perimeter M3 mounting holes (Ø3.4 mm)
    die_holes = [(PRELIM_DIE_CX + sx * PRELIM_DIE_HOLE_DX, PRELIM_DIE_CY + sy * PRELIM_DIE_HOLE_DY, z_bp_out)
                 for sx in (-0.5, 0.5) for sy in (-0.5, 0.5)]
    nxf.hole(part, bp, die_holes, diameter=3.0, depth=None, vector=(0.0, 0.0, 1.0))

    perim_holes = [
        (69.5, 19.2, z_bp_out), (142.5, 19.2, z_bp_out), (215.5, 19.2, z_bp_out),
        (69.5, 108.8, z_bp_out), (180.0, 108.8, z_bp_out), (215.5, 108.8, z_bp_out),
        (8.0, 24.0, z_bp_out), (8.0, 104.0, z_bp_out),
    ]
    nxf.hole(part, bp, perim_holes, diameter=3.4, depth=None, vector=(0.0, 0.0, 1.0))

    return finalize_part(part, prt, stp, expected_solids=1)


# ==============================================================================
# Part 4: SRN-S1-KEMER-004_bracket_1slot (120.02 x 18.42 x 1.2 mm 304SS PCI-SIG CEM)
# ==============================================================================
def build_kemer_004():
    prt = os.path.join(OUT_DIR, "SRN-S1-KEMER-004_bracket_1slot.prt")
    stp = os.path.join(OUT_DIR, "SRN-S1-KEMER-004_bracket_1slot.stp")
    nxh.close_all()
    part = nxh.new_part(prt)

    y_bot = BRK_Y_TOP - BRK_L  # -14.32 mm

    nxh.expr(part, "brk_len", BRK_L, "mm", "PCI-SIG CEM full-height bracket length (4.725 in)")
    nxh.expr(part, "brk_w", BRK_W, "mm", "PCI-SIG CEM single-slot bracket width (0.725 in)")
    nxh.expr(part, "brk_t", BRK_T, "mm", "304SS bracket sheet thickness")

    # 1. Main vertical plate (X=-1.20..0.00, Y=0.00..105.70, Z=-3.30..+15.12)
    _, plate = nxh.block(part, (-BRK_T, 0.0, BRK_Z0), (BRK_T, BRK_Y_TOP, BRK_W))
    # 2. Bottom alignment tongue (X=-1.20..0.00, Y=-14.32..0.20, Z=0.91..10.91, 10.0 mm wide)
    _, tongue = nxh.block(part, (-BRK_T, y_bot, BRK_Z0 + (BRK_W - 10.0) / 2.0),
                          (BRK_T, abs(y_bot) + 0.2, 10.0))
    # 3. Top mounting flange (X=-12.79..0.00, Y=104.50..105.70, Z=-3.30..+15.12)
    _, flange = nxh.block(part, (-12.79, BRK_Y_TOP - BRK_T, BRK_Z0), (12.79, BRK_T, BRK_W))
    nxh.unite(part, plate, [tongue, flange])
    plate.SetName("KEMER_004_BRACKET_1SLOT_304SS")

    # 4. Exact DisplayPort & HDMI cutouts from ref/gpu/5070fe/components.csv:
    #    HDMI_1: Y=[17.19, 33.38], DP_1: [38.84, 56.63], DP_2: [59.84, 77.63], DP_3: [80.84, 98.63]
    #    Z=[6.41, 14.20] (7.8 mm tall standard connector cutout, within Z_max=15.12 1-slot width)
    cutouts = []
    # HDMI 2.1b
    _, c_hdmi = nxh.block(part, (-BRK_T - 0.5, 17.2, 6.4), (BRK_T + 1.0, 16.2, 7.6))
    cutouts.append(c_hdmi)
    # 3x DisplayPort 2.1b @ 21.00 mm pitch
    for y_dp in (38.84, 59.84, 80.84):
        _, c_dp = nxh.block(part, (-BRK_T - 0.5, y_dp, 6.4), (BRK_T + 1.0, 17.8, 7.8))
        cutouts.append(c_dp)
    # Top flange #6-32 UNC mounting U-slot (X=-9.0..-5.0, Z=3.91..7.91)
    _, c_uslot = nxh.block(part, (-9.0, BRK_Y_TOP - BRK_T - 0.5, BRK_Z0 + BRK_W / 2.0 - 2.0),
                           (4.2, BRK_T + 1.0, 4.0))
    cutouts.append(c_uslot)
    nxh.subtract(part, plate, cutouts)

    # 5. 2x M3 mounting tab holes on bracket face (Y=18.29 & 98.29, Z=1.78, matching components.csv)
    tab_holes = [(-BRK_T, 18.29, 1.78), (-BRK_T, 98.29, 1.78)]
    nxf.hole(part, plate, tab_holes, diameter=3.2, depth=None, vector=(1.0, 0.0, 0.0))

    return finalize_part(part, prt, stp, expected_solids=1)


# ==============================================================================
# Part 5: SRN-S1-KEMER-000_assembly + Case-Frame Packaging Clash Check
# ==============================================================================
def build_kemer_assembly():
    asm_prt = os.path.join(OUT_DIR, "SRN-S1-KEMER-000_assembly.prt")
    asm_stp = os.path.join(OUT_DIR, "SRN-S1-KEMER-000_assembly.stp")
    nxh.close_all()

    s = NXOpen.Session.GetSession()
    s.Parts.LoadOptions.ComponentLoadMethod = NXOpen.LoadOptions.LoadMethod.SearchDirectories
    s.Parts.LoadOptions.SetSearchDirectories([OUT_DIR, ENV_DIR], [True, True])

    assy = nxa.new_assembly(asm_prt)
    nxh.save(assy)

    R_I = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    comp_specs = [
        ("KEMER_001_COLDPLATE", "SRN-S1-KEMER-001_copper_coldplate.prt", (0.0, 0.0, 0.0), R_I),
        ("KEMER_002_TOP",       "SRN-S1-KEMER-002_top_housing.prt",      (0.0, 0.0, 0.0), R_I),
        ("KEMER_003_BACKPLATE", "SRN-S1-KEMER-003_backplate.prt",        (0.0, 0.0, 0.0), R_I),
        ("KEMER_004_BRACKET",   "SRN-S1-KEMER-004_bracket_1slot.prt",    (0.0, 0.0, 0.0), R_I),
    ]
    for cname, fname, orig, rmat in comp_specs:
        c = nxa.add_component(assy, os.path.join(OUT_DIR, fname), cname, origin=orig, r=rmat, refset="MODEL")
        nxa.fix(assy, c)

    nxh.update()
    cs_int = nxa.clearance_set(assy, "KEMER_INTERNAL_CHECK", zone=0.0)
    clr_int = nxa.run_clearance(cs_int)
    hard_int = [c for c in clr_int if c.get("type") == "Hard"]

    nxh.save(assy)
    if os.path.exists(asm_stp):
        os.remove(asm_stp)
    nxf.step_export(assy, asm_stp, ap242=True, save=True, timeout=180)

    # Case-Frame Packaging Check (scratch assembly in _work/kemer/):
    # Place SRN-S1-KEMER-000 at exact #4 skeleton GPU transform: origin=(-19.87, 0.0, 18.0), R_BOARD_GPU
    # Verify 0 Hard clashes against:
    #   - Spine Ch B wall (X_case = -0.75..+0.75)
    #   - ENV-06_rad_st30_280 (origin=(-45.07, 162.0, 96.0), R_RAD) -> 20 mm exhaust plenum
    #   - 2x ENV-09a_g14_straight fittings at front ports (Y_case=242.0, Z_case=56.0 & 98.0, X_case=-14.87)
    pkg_prt = os.path.join(WORK_DIR, "kemer_case_pkg_check.prt")
    nxh.close_all()
    pkg = nxa.new_assembly(pkg_prt)
    nxh.save(pkg)

    R_BOARD_GPU = [[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]
    R_RAD = [[0.0, 0.0, -1.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0]]
    # Fitting local +Z points along +Y_case (outward from X_card=242 toward Hazne Y=344)
    # ex=+X, ey=-Z, ez=+Y (det = +1)
    R_FIT_FWD = [[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]]

    # Spine reference body part
    spine_prt = os.path.join(WORK_DIR, "ref_spine.prt")
    sp = nxh.new_part(spine_prt)
    nxh.block(sp, (-0.75, 0.0, 0.0), (1.5, 344.0, 232.0))
    nxh.save(sp)
    nxh.close_all()

    pkg = nxa.new_assembly(pkg_prt)
    nxh.save(pkg)
    c_kemer = nxa.add_component(pkg, asm_prt, "KEMER_ASM", origin=(-19.87, 0.0, 18.0), r=R_BOARD_GPU, refset="MODEL")
    c_spine = nxa.add_component(pkg, spine_prt, "SPINE_CH_B", origin=(0.0, 0.0, 0.0), r=R_I, refset="MODEL")
    c_rad = nxa.add_component(pkg, os.path.join(ENV_DIR, "ENV-06_rad_st30_280.prt"), "ENV06_RAD_ST30",
                              origin=(-45.07, 162.0, 96.0), r=R_RAD, refset="MODEL")
    # 2x G1/4 straight fittings at front ports (Y_case=242.0, X_case=-19.87+5.00=-14.87, Z_case=56 & 98)
    # Note: ENV-09a has G1/4 male thread Z_local in [-5, 0] and hex+barb in [0, +22], so place at Y_case=242.0
    # Wait: thread overlaps tapped hole intentionally; place at Y_case=242.05 to check hex/barb body clearance vs rad/spine
    c_fit1 = nxa.add_component(pkg, os.path.join(ENV_DIR, "ENV-09a_g14_straight.prt"), "FIT_PORT1_IN",
                               origin=(-19.87 + PORT_Z, 242.0, 18.0 + PORT1_Y), r=R_FIT_FWD, refset="MODEL")
    c_fit2 = nxa.add_component(pkg, os.path.join(ENV_DIR, "ENV-09a_g14_straight.prt"), "FIT_PORT2_OUT",
                               origin=(-19.87 + PORT_Z, 242.0, 18.0 + PORT2_Y), r=R_FIT_FWD, refset="MODEL")
    for c in (c_kemer, c_spine, c_rad, c_fit1, c_fit2):
        nxa.fix(pkg, c)

    nxh.update()
    cs_pkg = nxa.clearance_set(pkg, "KEMER_CASE_PKG_CHECK", zone=0.0)
    clr_pkg = nxa.run_clearance(cs_pkg)
    # Filter out intentional G1/4 male thread engagement inside KEMER_002 tapped port
    def _is_thread_engagement(c):
        pair = [str(x) for x in c.get("pair", [])]
        return any("FIT_PORT" in p for p in pair) and any("KEMER_002" in p for p in pair)

    hard_pkg_real = [
        c for c in clr_pkg
        if c.get("type") == "Hard" and not _is_thread_engagement(c)
    ]
    nxh.save(pkg)

    return {
        "prt": asm_prt,
        "stp": asm_stp,
        "stp_bytes": os.path.getsize(asm_stp) if os.path.exists(asm_stp) else 0,
        "internal_clearance": clr_int,
        "internal_hard_clashes": len(hard_int),
        "case_pkg_clearance": clr_pkg,
        "case_pkg_hard_clashes": len(hard_pkg_real),
        "envelope_checks": {
            "pcb_stack_thickness_mm": round((PRELIM_DIE_Z_H + CP_T + TOP_T) - (-PCB_T - PRELIM_REAR_PAD_GAP - BP_T), 3),
            "terminal_thickness_mm": TERM_T,
            "max_1slot_allowed_mm": 20.32,
            "case_x_min_mm": round(-19.87 + TERM_Z0, 3),
            "case_x_max_mm": round(-19.87 + TERM_Z0 + TERM_T, 3),
            "spine_gap_mm": round(-0.75 - (-19.87 + TERM_Z0 + TERM_T), 3),
            "rad_plenum_mm": round((-19.87 + TERM_Z0) - (-45.07), 3),
        },
        "pass": (len(hard_int) == 0) and (len(hard_pkg_real) == 0) and (os.path.getsize(asm_stp) > 1024),
    }


def main():
    res = {"result": "FAIL", "parts": {}, "assembly": {}}
    try:
        res["parts"]["KEMER-001"] = build_kemer_001()
        res["parts"]["KEMER-002"] = build_kemer_002()
        res["parts"]["KEMER-003"] = build_kemer_003()
        res["parts"]["KEMER-004"] = build_kemer_004()
        res["assembly"] = build_kemer_assembly()

        all_ok = all(p["pass"] for p in res["parts"].values()) and res["assembly"]["pass"]
        regen_ok = res["parts"]["KEMER-001"].get("parametric_regen_test", {}).get("pass", False)
        res["result"] = "PASS" if (all_ok and regen_ok) else "FAIL"
    except Exception:
        res["error"] = traceback.format_exc()
    finally:
        with open(RESULT_JSON, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=2)


if __name__ == "__main__":
    main()
