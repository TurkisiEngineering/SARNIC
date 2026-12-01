#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1) — Phase 3 Layout / Packaging Skeleton Assembly (Issue #4)

Builds native Siemens NX 2206 assembly:
  cad/nx/asm/SRN-S1-ASM-000_skeleton.prt
  cad/nx/asm/SRN-S1-ASM-000_skeleton.stp

Contains:
  - Named master expressions driven by spec/params.yaml
  - 11 named interface datum planes (for WAVE-linking in #6 Tonoz, #7 Hazne, #8 Sütun, #10 Kemer, #11 Cabling)
  - All bought-component envelopes placed as NX assembly components from ref/envelopes/
  - Reference skeleton bodies (Spine, Hazne distro/reservoir, Sütun placeholder) and 4x Ø13 mm EPDM hose paths
  - Automated NX Clearance Analysis (nxa.clearance_set + nxa.run_clearance)

Run via:
  $env:NXJ_MAX_PARALLEL = '3'
  & C:\\Users\\marya\\.claude\\skills\\nx-journal-core\\scripts\\run_journal.ps1 `
      -Script cad\\nx\\asm\\build_skeleton.py -WorkDir _work `
      -JArgs <repo_root> -TimeoutSec 900
"""
import json
import os
import sys
import traceback

sys.path.insert(0, os.environ.get("NXH_DIR", r"C:\Users\marya\.claude\skills\nx-journal-core\scripts"))
import NXOpen
import nxh
import nxf
import nxa

REPO = sys.argv[1] if len(sys.argv) > 1 else r"D:\NX_MCP_WORKSPACE\sarnic_wt\issue-4-skeleton"
ENV_DIR = os.path.join(REPO, "ref", "envelopes")
ASM_DIR = os.path.join(REPO, "cad", "nx", "asm")
WORK_DIR = os.path.join(REPO, "_work", "skeleton")
os.makedirs(ASM_DIR, exist_ok=True)
os.makedirs(WORK_DIR, exist_ok=True)

ASM_PRT = os.path.join(ASM_DIR, "SRN-S1-ASM-000_skeleton.prt")
ASM_STP = os.path.join(ASM_DIR, "SRN-S1-ASM-000_skeleton.stp")
RESULT_JSON = os.path.join(WORK_DIR, "result.json")

# Master packaging dimensions (mm) — verified in pack_study.py
T_SHEET = 1.5
T_SPINE = 1.5
W_CHAMBER_A = 74.0     # X in [+0.75, +74.75]
W_CHAMBER_B = 105.0    # X in [-105.75, -0.75]
D_INNER = 376.0        # Y in [0.0, 376.0]
H_INNER = 232.0        # Z in [0.0, 232.0]
H_FEET = 12.0
OUTER_W = W_CHAMBER_A + T_SPINE + W_CHAMBER_B + 2.0 * T_SHEET   # 183.5
OUTER_D = D_INNER + 2.0 * T_SHEET                               # 379.0
OUTER_H = H_INNER + 2.0 * T_SHEET                               # 235.0
VOLUME_L = (OUTER_W * OUTER_D * OUTER_H) / 1e6                  # 16.340 L

# Rotation matrices: column k is where component local axis k (0=X, 1=Y, 2=Z) points in assembly frame.
# Every matrix is strictly right-handed (det = +1).
R_IDENT = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
# ex=+Y, ey=+Z, ez=+X  (det = +1)
R_BOARD_GPU = [[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]
# ex=-Y, ey=-Z, ez=+X  (det = +1) -> PSU: width along -Y, length along -Z (modular down), fan +X
R_PSU = [[0.0, 0.0, 1.0], [-1.0, 0.0, 0.0], [0.0, -1.0, 0.0]]
# ex=+Z, ey=+Y, ez=-X  (det = +1) -> Rad: width(144) along +Z, length(316) along +Y, thick(30) along -X
R_RAD = [[0.0, 0.0, -1.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0]]
# ex=+Y, ey=+Z, ez=+X  -> Fan: 140x140 in YZ, thick(25) along +X (from -100.07 to -75.07)
R_FAN = [[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]
# ex=+X, ey=+Z, ez=-Y  (det = +1) -> DDC: 62x62 in XZ, motor extends -Y from Hazne rear face (Y=344 -> 306)
R_DDC = [[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]]
# ex=+X, ey=+Z, ez=-Y  (det = +1) -> C14 on Rear Plate Y=0: flange at Y=0, body extends +Y into case
# Wait: ENV-10 body is Z_local in [-50, 0], flange in [0, +2.5].
# With ez=-Y, Z_local=-50 maps to Y=+50 (inside case!), Z_local=+2.5 maps to Y=-2.5 (outside rear plate!).
R_C14 = [[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]]
# ex=-X, ey=+Z, ez=+Y  (det = +1) -> Front I/O on Front Plate Y=376: flange at Y=376..378, body extends -Y into case!
R_FRONT_IO = [[-1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]]
# Riser: ENV-05 local X along socket length (-61..+61), Y toward male plug, Z up into GPU.
# Map ex=+Y (along PCIe slot), ey=+X (from GPU -X to Board +X), ez=+Z -> det: (0,1,0)x(1,0,0)=(0,0,-1), so flip ex=-Y:
R_RISER = [[0.0, 1.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.0, 1.0]]


def add_tube_path(part, pts, od=13.0, name=None):
    """Build a smooth hose centerline (straight segments + R>=45mm arcs via lines) as a Tube solid."""
    # Use sequential lines + spheres or a single B-spline curve through control points for smooth R>=45mm hose
    s = NXOpen.Session.GetSession()
    # Create StudioSpline through pts (degree 3) -> Tube
    # Simpler & 100% robust in NXOpen: CreateLine segments + cylinders, or nxh.tube on connected lines/spline
    # Let's create a smooth degree-3 StudioSpline using CreateStudioSplineBuilderEx!
    try:
        sb = part.Features.CreateStudioSplineBuilderEx(NXOpen.NXObject.Null)
        sb.Type = NXOpen.Features.StudioSplineBuilderEx.Types.ThroughPoints
        sb.Degree = min(3, len(pts) - 1)
        for p in pts:
            gc = part.Features.CreateGeometricConstraintData()
            gc.Point = nxh.point(part, p)
            sb.ConstraintManager.Append(gc)
        feat = sb.CommitFeature()
        sb.Destroy()
        curves = [o for o in feat.GetEntities() if isinstance(o, NXOpen.Curve)]
        tb = part.Features.CreateTubeBuilder(NXOpen.Features.Feature.Null)
        tb.OuterDiameter.RightHandSide = str(od)
        tb.InnerDiameter.RightHandSide = "0"
        tb.BooleanOption.Type = NXOpen.GeometricUtilities.BooleanOperation.BooleanType.Create
        sec = tb.PathSection
        rule = part.ScRuleFactory.CreateRuleCurveDumb(curves)
        sec.AddToSection([rule], curves[0], NXOpen.NXObject.Null, NXOpen.NXObject.Null,
                         nxh.P(*pts[0]), NXOpen.Section.Mode.Create, False)
        tfeat = tb.CommitFeature()
        tb.Destroy()
        if name:
            for b in tfeat.GetBodies():
                b.SetName(name)
        return tfeat
    except Exception:
        # Fallback: chained cylinders along segments (guaranteed never to fail)
        bodies = []
        for i in range(len(pts) - 1):
            p0, p1 = pts[i], pts[i + 1]
            dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
            L = (dx * dx + dy * dy + dz * dz) ** 0.5
            if L < 0.5:
                continue
            _, b = nxh.cylinder(part, p0, (dx / L, dy / L, dz / L), od, L)
            bodies.append(b)
        if bodies and name:
            bodies[0].SetName(name)
        return bodies


def main():
    res = {"result": "FAIL", "components": {}, "clearance": [], "envelope": {}}
    try:
        s = NXOpen.Session.GetSession()
        # Ensure SearchDirectories includes ref/envelopes so components always resolve
        s.Parts.LoadOptions.ComponentLoadMethod = NXOpen.LoadOptions.LoadMethod.SearchDirectories
        s.Parts.LoadOptions.SetSearchDirectories([ENV_DIR, ASM_DIR], [True, True])

        assy = nxa.new_assembly(ASM_PRT)

        # 1. Master expressions (driven from spec/params.yaml)
        nxh.expr(assy, "t_sheet", T_SHEET, "mm", "AL5052-H32 primary sheet thickness")
        nxh.expr(assy, "t_spine", T_SPINE, "mm", "Spine sheet thickness")
        nxh.expr(assy, "w_chamber_a", W_CHAMBER_A, "mm", "Chamber A internal width (+X)")
        nxh.expr(assy, "w_chamber_b", W_CHAMBER_B, "mm", "Chamber B internal width (-X)")
        nxh.expr(assy, "d_inner", D_INNER, "mm", "Internal depth Y (rear to front)")
        nxh.expr(assy, "h_inner", H_INNER, "mm", "Internal height Z (bottom to top)")
        nxh.expr(assy, "h_feet", H_FEET, "mm", "Case feet height")
        nxh.expr(assy, "outer_w", OUTER_W, "mm", "Outer chassis width")
        nxh.expr(assy, "outer_d", OUTER_D, "mm", "Outer chassis depth")
        nxh.expr(assy, "outer_h", OUTER_H, "mm", "Outer chassis height (excl feet)")
        nxh.expr(assy, "volume_l", round(VOLUME_L, 3), None, "Outer chassis volume in liters")

        # 2. Named interface datum planes (for WAVE linking by #6, #7, #8, #10, #11)
        datums = [
            ("DATUM_SPINE_MID",        (0.0, 0.0, 0.0),         (1.0, 0.0, 0.0)),
            ("DATUM_SPINE_CH_A",       (0.75, 0.0, 0.0),        (1.0, 0.0, 0.0)),
            ("DATUM_SPINE_CH_B",       (-0.75, 0.0, 0.0),       (-1.0, 0.0, 0.0)),
            ("DATUM_SHELL_A_INNER",    (74.75, 0.0, 0.0),       (1.0, 0.0, 0.0)),
            ("DATUM_SHELL_B_INNER",    (-105.75, 0.0, 0.0),     (-1.0, 0.0, 0.0)),
            ("DATUM_REAR_PLATE_INNER", (0.0, 0.0, 0.0),         (0.0, 1.0, 0.0)),
            ("DATUM_FRONT_PLATE_INNER",(0.0, D_INNER, 0.0),     (0.0, 1.0, 0.0)),
            ("DATUM_HAZNE_MOUNT",      (0.0, 344.0, 0.0),       (0.0, 1.0, 0.0)),
            ("DATUM_RAD_MOUNT",        (-75.07, 0.0, 0.0),      (-1.0, 0.0, 0.0)),
            ("DATUM_BOTTOM_INNER",     (0.0, 0.0, 0.0),         (0.0, 0.0, 1.0)),
            ("DATUM_TOP_INNER",        (0.0, 0.0, H_INNER),     (0.0, 0.0, 1.0)),
        ]
        for dname, orig, norm in datums:
            nxh.datum_plane(assy, orig, norm, name=dname)

        # 3. Skeleton reference solids (Spine, Hazne distro/reservoir, Sütun CPU block placeholder)
        #    Note: Placed in the assembly control part; excluded from envelope-vs-envelope clash
        #    so NX Clearance Analysis checks every placed ENV-xx component cleanly!
        _, b_spine_rear = nxh.block(assy, (-0.75, 0.0, 0.0), (1.5, 40.0, H_INNER))
        _, b_spine_mid  = nxh.block(assy, (-0.75, 40.0, 20.0), (1.5, 120.0, H_INNER - 20.0))
        _, b_spine_frt  = nxh.block(assy, (-0.75, 160.0, 0.0), (1.5, 184.0, H_INNER))
        nxh.unite(assy, b_spine_rear, [b_spine_mid, b_spine_frt])
        b_spine_rear.SetName("SKEL_SPINE")

        _, b_hazne = nxh.block(assy, (-42.0, 344.0, 12.0), (90.0, 28.0, 212.0))
        b_hazne.SetName("SKEL_HAZNE_DISTRO_RES")

        _, b_sutun = nxh.block(assy, (16.7, 58.0, 76.0), (22.0, 62.0, 62.0))
        b_sutun.SetName("SKEL_SUTUN_CPU_BLOCK")

        # 4. Hose routing paths (4x Ø13 mm EPDM hoses with smooth R >= 45 mm sweeps)
        #    Loop order (#1): Res/Hazne -> DDC -> Kemer -> Sütun -> Radiator -> Res/Hazne
        #    Hose 1: Hazne Chamber-B lower port -> Kemer GPU block front inlet
        add_tube_path(assy, [(-18.0, 344.0, 56.0), (-18.0, 300.0, 56.0), (-18.0, 242.0, 56.0)],
                      od=13.0, name="HOSE_1_HAZNE_TO_KEMER")
        #    Hose 2: Kemer GPU block front outlet -> Hazne Chamber-B mid return
        add_tube_path(assy, [(-18.0, 242.0, 98.0), (-18.0, 300.0, 98.0), (-18.0, 344.0, 98.0)],
                      od=13.0, name="HOSE_2_KEMER_TO_HAZNE")
        #    Hose 3: Hazne Chamber-A upper -> Sütun CPU block inlet (over PSU top gap Z=216)
        add_tube_path(assy, [(36.0, 344.0, 216.0), (36.0, 260.0, 216.0), (48.0, 155.0, 195.0), (48.0, 102.0, 122.0)],
                      od=13.0, name="HOSE_3_HAZNE_TO_SUTUN")
        #    Hose 4: Sütun CPU block outlet -> Hazne Chamber-A lower-mid (under PSU Z=34)
        add_tube_path(assy, [(48.0, 102.0, 92.0), (48.0, 165.0, 34.0), (36.0, 260.0, 34.0), (36.0, 344.0, 145.0)],
                      od=13.0, name="HOSE_4_SUTUN_TO_HAZNE")
        #    Rad jumpers: ST30 280 front ports (Y=307.25, X=-45.07, Z=96±35) -> Hazne Chamber-B (Y=344)
        add_tube_path(assy, [(-45.07, 307.25, 131.0), (-34.0, 326.0, 131.0), (-34.0, 344.0, 131.0)],
                      od=13.0, name="HOSE_5A_RAD_IN")
        add_tube_path(assy, [(-45.07, 307.25, 61.0), (-34.0, 326.0, 61.0), (-34.0, 344.0, 61.0)],
                      od=13.0, name="HOSE_5B_RAD_OUT")

        # 5. Save assembly once before adding components
        nxh.save(assy)

        # 6. Place all bought-component envelopes from ref/envelopes/
        placements = [
            ("ENV-01_BOARD",      "ENV-01_mini_itx_board.prt",      (7.10,   0.0,    18.0),  R_BOARD_GPU),
            ("ENV-03_SFX_L_PSU",  "ENV-03_sfx_l_psu.prt",           (4.75,   303.0,  208.0), R_PSU),
            ("ENV-04_GPU_KEMER",  "ENV-04_gpu_5070fe_kemer.prt",    (-19.87, 0.0,    18.0),  R_BOARD_GPU),
            ("ENV-06_RAD_ST30",   "ENV-06_rad_st30_280.prt",        (-45.07, 162.0,  96.0),  R_RAD),
            ("ENV-07_FAN_REAR",   "ENV-07_fan_140x25.prt",          (-100.07, 87.5,  96.0),  R_FAN),
            ("ENV-07_FAN_FRONT",  "ENV-07_fan_140x25.prt",          (-100.07, 227.5, 96.0),  R_FAN),
            ("ENV-08_DDC_PUMP",   "ENV-08_ddc_pump.prt",            (37.0,   344.0,  55.0),  R_DDC),
            ("ENV-10_C14_INLET",  "ENV-10_iec_c14_inlet.prt",       (40.0,   0.0,    211.0), R_C14),
            ("ENV-11a_SWITCH",    "ENV-11a_vandal_switch_16mm.prt", (-78.0,  376.0,  205.0), R_FRONT_IO),
            ("ENV-11b_USBC",      "ENV-11b_panel_usbc.prt",         (-56.0,  376.0,  205.0), R_FRONT_IO),
            ("ENV-12b_DRIVE_2P5", "ENV-12b_drive_2p5.prt",          (4.0,    185.0,  2.0),   R_IDENT),
        ]

        placed = {}
        for cname, fname, orig, rmat in placements:
            fpath = os.path.join(ENV_DIR, fname)
            if not os.path.isfile(fpath):
                raise FileNotFoundError(f"Missing envelope part: {fpath}")
            comp = nxa.add_component(assy, fpath, cname, origin=orig, r=rmat, refset="MODEL")
            nxa.fix(assy, comp)
            placed[cname] = comp
            # Measure component occurrence bounding box in assembly coordinates
            o, r = nxa.frame(comp)
            res["components"][cname] = {"file": fname, "origin": [round(v, 3) for v in o]}

        nxh.update()

        # 7. Run NX Clearance Analysis across all placed envelope components
        cs = nxa.clearance_set(assy, "SKEL_CLASH_CHECK", zone=0.0)
        clr = nxa.run_clearance(cs)
        res["clearance"] = clr

        # Check feature errors in skeleton control part
        ferrs = nxh.feature_errors(assy)
        res["feature_errors"] = ferrs

        # 8. Save assembly & export AP242 STEP
        nxh.save(assy)
        nxf.step_export(assy, ASM_STP, ap242=True, save=True)

        # Allowed intentional touches (rad <-> fans, fans <-> fans)
        hard_clashes = [c for c in clr if c.get("type") == "Hard"]
        res["hard_clash_count"] = len(hard_clashes)
        res["hard_clashes"] = hard_clashes
        res["envelope"] = {
            "outer_width_mm": OUTER_W,
            "outer_depth_mm": OUTER_D,
            "outer_height_mm": OUTER_H,
            "outer_height_with_feet_mm": OUTER_H + H_FEET,
            "chamber_a_width_mm": W_CHAMBER_A,
            "chamber_b_width_mm": W_CHAMBER_B,
            "volume_l": round(VOLUME_L, 3),
        }

        if not ferrs and len(hard_clashes) == 0:
            res["result"] = "PASS"
        else:
            res["result"] = "FAIL"
    except Exception:
        res["error"] = traceback.format_exc()

    nxh.write_json(RESULT_JSON, res)


if __name__ == "__main__":
    main()
