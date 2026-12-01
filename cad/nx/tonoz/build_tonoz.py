#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1) — Phase 4 Tonoz Sheet Metal Chassis (Issue #6)

Builds all 8 sheet metal parts natively in Siemens NX 2206 Sheet Metal
(AL5052-H32, t=1.5 mm, R_in=1.5 mm, K=0.42, relief=1.5x3.0 mm):

  1. SRN-S1-TONOZ-001_spine           (2 bends: top + split bottom 12 mm flanges, riser arch, ITX PEMs)
  2. SRN-S1-TONOZ-002_front_plate     (0 bends: 15 mm GP44 chamfers, PV6 16mm, USB-C, Hazne view window)
  3. SRN-S1-TONOZ-003_rear_plate      (0 bends: 15 mm GP44 chamfers, ITX I/O, 1-slot GPU + 6-32, C14)
  4. SRN-S1-TONOZ-004_shell_a         (2 bends: Top + Side A + 12 mm return flange, >=60% OAR vents, fill)
  5. SRN-S1-TONOZ-005_shell_b         (2 bends: Bottom + Side B + 12 mm return flange, >=60% OAR rad intake)
  6. SRN-S1-TONOZ-006_psu_bracket     (1 bend:  SFX/SFX-L slotted L-bracket, 113x51.5 mm 6-32 pattern)
  7. SRN-S1-TONOZ-007_rad_bracket     (2 bends: 280 mm rad/fan rail bracket, 124.5/125.0 mm slotted pitch)
  8. SRN-S1-TONOZ-008_small_brackets  (1 bend:  PCIe riser clamp 112 mm + SFF-8223 SSD + cable/ground lug)

Exports per part:
  - cad/nx/tonoz/<part>.prt  (native NX Sheet Metal with Flat Solid + Flat Pattern)
  - cad/nx/tonoz/<part>.stp  (AP242 formed body in exact Case Frame coordinates)
  - _work/tonoz_dxf_raw/<part>_flat.dxf (raw NX Flat Pattern DXF -> post-processed to release/dxf/)
  - _work/tonoz/result.json  (full verification, flat blank sizes, bend tables, OAR report)

Run via:
  $env:NXJ_MAX_PARALLEL = '3'
  & C:\\Users\\marya\\.claude\\skills\\nx-journal-core\\scripts\\run_journal.ps1 `
      -Script cad\\nx\\tonoz\\build_tonoz.py -WorkDir _work\\tonoz `
      -JArgs <repo_root> -TimeoutSec 900
"""
import math
import os
import sys
import traceback

sys.path.insert(0, os.environ.get("NXH_DIR", r"C:\Users\marya\.claude\skills\nx-journal-core\scripts"))
import NXOpen
import NXOpen.Features
import NXOpen.Features.SheetMetal as SM
import NXOpen.Preferences
import nxh
import nxf

P, V = nxh.P, nxh.V

REPO = sys.argv[1] if len(sys.argv) > 1 else r"D:\NX_MCP_WORKSPACE\sarnic_wt\issue-6-tonoz"
OUT_DIR = os.path.join(REPO, "cad", "nx", "tonoz")
WORK_DIR = os.path.join(REPO, "_work", "tonoz")
RAW_DXF_DIR = os.path.join(REPO, "_work", "tonoz_dxf_raw")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(WORK_DIR, exist_ok=True)
os.makedirs(RAW_DXF_DIR, exist_ok=True)
RESULT_JSON = os.path.join(WORK_DIR, "result.json")

# Master AL5052-H32 Sheet Metal Parameters (from spec/params.yaml)
T = 1.5
R_IN = 1.5
K_FAC = 0.42
REL_W = 1.5
REL_D = 3.0
OSSB = R_IN + T
BA_90 = 0.5 * math.pi * (R_IN + K_FAC * T)

# Fastener hole diameters (mm, from spec/params.yaml)
D_M3_CLR = 3.4       # ISO 273 medium clearance for ISO 7380-1 M3
D_PEM_M3 = 4.22      # PEM CLA-M3-1 self-clinching nut
D_PEM_SOA = 5.41     # PEM SOA-632-8 Mini-ITX standoff
D_PEM_STUD = 3.0     # PEM FHA-M3-8 flush stud
D_632_CLR = 3.9      # #6-32 UNC clearance

# Locked case envelope datums (from docs/layout.md)
X_MIN_OUT = -107.25
X_MAX_OUT = 76.25
Y_MIN_OUT = -1.5
Y_MAX_OUT = 377.5
Z_MIN_OUT = -1.5
Z_MAX_OUT = 233.5


# ==============================================================================
# NX Sheet Metal Helpers
# ==============================================================================

def init_sm_part(prt_path):
    part = nxh.new_part(prt_path, template="sheet-metal-mm-template.prt", tol=0.001)
    nxh.expr_upsert(part, "t", T, "mm", "AL5052-H32 sheet thickness")
    nxh.expr_upsert(part, "r_in", R_IN, "mm", "AL5052-H32 inside bend radius")
    nxh.expr_upsert(part, "k_factor", K_FAC, None, "AL5052-H32 neutral K-factor")
    nxh.expr_upsert(part, "relief_w", REL_W, "mm", "Bend relief width")
    nxh.expr_upsert(part, "relief_d", REL_D, "mm", "Bend relief depth")
    ps = part.Preferences.PartSheetmetal
    ps.SetBendDefinitionMethodOption(
        False, NXOpen.Preferences.PartSheetmetal.BendDefinitionMethodOptions.NeutralFactorValue
    )
    ps.GetThickness().RightHandSide = "t"
    ps.GetBendRadius().RightHandSide = "r_in"
    ps.GetNeutralFactor().RightHandSide = "k_factor"
    ps.GetBendReliefDepth().RightHandSide = "relief_d"
    ps.GetBendReliefWidth().RightHandSide = "relief_w"
    nxh.update("sheet metal prefs")
    return part, ps


def _global_bend(bo, ps):
    bo.UseGlobalBendRadius = True
    bo.BendRadius.RightHandSide = ps.GetBendRadius().Name
    bo.UseGlobalNeutralFactor = True
    bo.NeutralFactor.RightHandSide = ps.GetNeutralFactor().Name
    bo.UseGlobalReliefDepth = True
    bo.BendReliefDepth.RightHandSide = ps.GetBendReliefDepth().Name
    bo.UseGlobalReliefWidth = True
    bo.BendReliefWidth.RightHandSide = ps.GetBendReliefWidth().Name
    bo.BendReliefType = SM.BendOptions.BendReliefTypeOptions.Square
    bo.CornerReliefType = SM.BendOptions.CornerReliefTypeOptions.BendOnly


def make_sketch_on_plane(part, origin, normal, x_dir, name):
    """Create a sketch on an arbitrary oriented datum plane (auto-dimensioning OFF)."""
    nxf.auto_dimensioning_off()
    _, dp = nxh.datum_plane(part, origin, normal, name=name + "_PLN")
    dat = nxh.Datums(part)
    ax_idx = max(range(3), key=lambda i: abs(x_dir[i]))
    da = (dat.x, dat.y, dat.z)[ax_idx]
    sk = nxf.new_sketch(part, dp, da, nxh.point(part, *origin), name)
    # Build orthonormal 2D->3D basis
    nx, ny, nz = normal
    nl = math.sqrt(nx * nx + ny * ny + nz * nz)
    uz = (nx / nl, ny / nl, nz / nl)
    xx, xy, xz = x_dir
    xl = math.sqrt(xx * xx + xy * xy + xz * xz)
    ux = (xx / xl, xy / xl, xz / xl)
    uy = (
        uz[1] * ux[2] - uz[2] * ux[1],
        uz[2] * ux[0] - uz[0] * ux[2],
        uz[0] * ux[1] - uz[1] * ux[0],
    )
    return sk, origin, ux, uy, uz


def _pt3(orig, ux, uy, u, v):
    return P(
        float(orig[0] + u * ux[0] + v * uy[0]),
        float(orig[1] + u * ux[1] + v * uy[1]),
        float(orig[2] + u * ux[2] + v * uy[2]),
    )


def add_poly(part, sk, orig, ux, uy, pts2d):
    lines = []
    n = len(pts2d)
    for i in range(n):
        p0 = _pt3(orig, ux, uy, pts2d[i][0], pts2d[i][1])
        p1 = _pt3(orig, ux, uy, pts2d[(i + 1) % n][0], pts2d[(i + 1) % n][1])
        ln = part.Curves.CreateLine(p0, p1)
        lines.append(ln)
    nxf.add(sk, *lines)
    return lines


def add_rect(part, sk, orig, ux, uy, u0, v0, u1, v1):
    return add_poly(part, sk, orig, ux, uy, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])


def add_circle(part, sk, orig, ux, uy, uc, vc, dia):
    c = _pt3(orig, ux, uy, uc, vc)
    arc = part.Curves.CreateArc(c, V(*ux), V(*uy), float(dia) * 0.5, 0.0, 2.0 * math.pi)
    nxf.add(sk, arc)
    return arc


def add_slot_u(part, sk, orig, ux, uy, uc, vc, length_u, width_v):
    """Stadium/obround slot along local U axis of total length_u and width_v."""
    r = float(width_v) * 0.5
    half_s = max(0.0, float(length_u) * 0.5 - r)
    if half_s < 1e-4:
        return [add_circle(part, sk, orig, ux, uy, uc, vc, width_v)]
    c_l = _pt3(orig, ux, uy, uc - half_s, vc)
    c_r = _pt3(orig, ux, uy, uc + half_s, vc)
    p_tl = _pt3(orig, ux, uy, uc - half_s, vc + r)
    p_tr = _pt3(orig, ux, uy, uc + half_s, vc + r)
    p_bl = _pt3(orig, ux, uy, uc - half_s, vc - r)
    p_br = _pt3(orig, ux, uy, uc + half_s, vc - r)
    l_top = part.Curves.CreateLine(p_tl, p_tr)
    l_bot = part.Curves.CreateLine(p_br, p_bl)
    a_r = part.Curves.CreateArc(c_r, V(*ux), V(*uy), r, -0.5 * math.pi, 0.5 * math.pi)
    a_l = part.Curves.CreateArc(c_l, V(*ux), V(*uy), r, 0.5 * math.pi, 1.5 * math.pi)
    nxf.add(sk, l_top, a_r, l_bot, a_l)
    return [l_top, a_r, l_bot, a_l]


def add_slot_v(part, sk, orig, ux, uy, uc, vc, width_u, length_v):
    """Stadium/obround slot along local V axis of width_u and total length_v."""
    r = float(width_u) * 0.5
    half_s = max(0.0, float(length_v) * 0.5 - r)
    if half_s < 1e-4:
        return [add_circle(part, sk, orig, ux, uy, uc, vc, width_u)]
    c_b = _pt3(orig, ux, uy, uc, vc - half_s)
    c_t = _pt3(orig, ux, uy, uc, vc + half_s)
    p_lb = _pt3(orig, ux, uy, uc - r, vc - half_s)
    p_lt = _pt3(orig, ux, uy, uc - r, vc + half_s)
    p_rb = _pt3(orig, ux, uy, uc + r, vc - half_s)
    p_rt = _pt3(orig, ux, uy, uc + r, vc + half_s)
    l_r = part.Curves.CreateLine(p_rb, p_rt)
    l_l = part.Curves.CreateLine(p_lt, p_lb)
    a_t = part.Curves.CreateArc(c_t, V(*ux), V(*uy), r, 0.0, math.pi)
    a_b = part.Curves.CreateArc(c_b, V(*ux), V(*uy), r, math.pi, 2.0 * math.pi)
    nxf.add(sk, l_r, a_t, l_l, a_b)
    return [l_r, a_t, l_l, a_b]


def close_sketch(sk):
    sk.Deactivate(NXOpen.Sketch.ViewReorient.FalseValue, NXOpen.Sketch.UpdateLevel.Model)
    nxh.update("sketch")


def sm_tab(part, ps, sk, name, side="normal"):
    b = part.Features.SheetmetalManager.CreateTabFeatureBuilder(nxh.NULL_FEATURE)
    try:
        b.SetApplicationContext(SM.ApplicationContext.NxSheetMetal)
        lst = b.MultiBendPropertiesList
        mb = lst.CreateMultiBendBendProperties()
        mb.SetApplicationContext(SM.ApplicationContext.NxSheetMetal)
        _global_bend(mb.BendOptions, ps)
        mb.Plane = NXOpen.Plane.Null
        lst.FeatureBendPropertiesList.Append(mb)
        b.Section = nxh.section_feature(part, [sk.Feature], curves_only=True)
        b.Sketch = NXOpen.Features.SketchFeature.Null
        b.Thickness.RightHandSide = ps.GetThickness().Name
        if side == "normal":
            b.ThicknessSide = SM.TabBuilder.ThicknessSideOptions.SectionNormalSide
        else:
            b.ThicknessSide = SM.TabBuilder.ThicknessSideOptions.SectionReverseNormalSide
        b.UpdateReferenceCurves()
        b.IsSecondary = False
        f = b.CommitFeature()
    finally:
        b.Destroy()
    f.SetName(name)
    return f


def sm_flange(part, ps, edge, length, name, angle="90", inset=None, length_ref=None):
    FB = SM.FlangeBendPropertiesBuilder
    b = part.Features.SheetmetalManager.CreateMultiFlangeBuilder(SM.MultiFlange.Null)
    try:
        b.SetApplicationContext(SM.ApplicationContext.NxSheetMetal)
        lst = b.FlangePropertiesList
        fb = lst.CreateFlangeBendProperties()
        fb.SetApplicationContext(SM.ApplicationContext.NxSheetMetal)
        _global_bend(fb.BendOptions, ps)
        lst.FeatureBendPropertiesList.Append(fb)
        fb.WidthOption = FB.WidthOptions.Full
        fb.LengthReference = FB.LengthReferences.Outside if length_ref is None else length_ref
        fb.Inset = FB.Insets.MaterialInside if inset is None else inset
        fb.Length.RightHandSide = str(length)
        fb.Angle.RightHandSide = str(angle)
        fb.Offset.RightHandSide = "0"
        opts = part.ScRuleFactory.CreateRuleOptions()
        opts.SetSelectedFromInactive(False)
        rule = part.ScRuleFactory.CreateRuleEdgeChain(edge, NXOpen.Edge.Null, True, NXOpen.Face.Null, False, opts)
        opts.Dispose()
        fb.Edges.ReplaceRules([rule], False)
        b.Plane = NXOpen.Plane.Null
        f = b.CommitFeature()
    finally:
        b.Destroy()
    f.SetName(name)
    return f


def sm_cutout(part, sk, body, name, depth="2.0", side="normal"):
    NC = SM.NormalCutoutBuilder
    b = part.Features.SheetmetalManager.CreateNormalCutoutFeatureBuilder(nxh.NULL_FEATURE)
    try:
        b.SetApplicationContext(SM.ApplicationContext.NxSheetMetal)
        b.Type = NC.TypeOptions.SketchType
        b.CutType = NC.CutTypeOptions.ThicknessCut
        if depth == "all":
            b.DepthType = NC.DepthTypeOptions.ThroughAll
        elif depth == "next":
            b.DepthType = NC.DepthTypeOptions.ThroughNext
        else:
            b.DepthType = NC.DepthTypeOptions.Finite
            b.Depth.RightHandSide = str(depth)
        if side == "normal":
            b.DepthSide = NC.DepthSideOptions.SectionNormalSide
        elif side == "reverse":
            b.DepthSide = NC.DepthSideOptions.SectionReverseNormalSide
        else:
            b.DepthSide = NC.DepthSideOptions.Symmetric
        b.SectionSide = NC.SectionSideOptions.Left
        b.Section = nxh.section_feature(part, [sk.Feature], curves_only=True)
        b.Sketch = NXOpen.Features.SketchFeature.Null
        b.TargetBody = body
        b.ParentFeatureInternal = False
        f = b.CommitFeature()
    finally:
        b.Destroy()
    f.SetName(name)
    return f


def find_linear_edge(body, coord_constraints, span_range=None, tol=0.15):
    """Find a unique linear edge whose both endpoints satisfy coord_constraints {axis_idx: val}
    and optionally whose midpoint along the free axis lies within span_range (axis_idx, lo, hi)."""
    matches = []
    for e in body.GetEdges():
        if e.SolidEdgeType != NXOpen.Edge.EdgeType.Linear:
            continue
        p1, p2 = e.GetVertices()
        a1 = (p1.X, p1.Y, p1.Z)
        a2 = (p2.X, p2.Y, p2.Z)
        ok = True
        for ax, val in coord_constraints.items():
            if abs(a1[ax] - val) > tol or abs(a2[ax] - val) > tol:
                ok = False
                break
        if not ok:
            continue
        if span_range is not None:
            sax, slo, shi = span_range
            mid = 0.5 * (a1[sax] + a2[sax])
            if not (slo <= mid <= shi):
                continue
        matches.append((e, a1, a2))
    if len(matches) != 1:
        raise RuntimeError(f"Expected 1 linear edge for {coord_constraints} span={span_range}, found {len(matches)}")
    return matches[0][0]


def find_planar_face(body, normal, axis_idx, val, tol=0.15):
    fs = nxh.faces(body, ftype=nxh.PLANE, normal=normal, at=(axis_idx, val), tol=tol)
    if not fs:
        raise RuntimeError(f"No planar face normal={normal} at axis {axis_idx}={val}")
    # Pick largest area face matching the plane
    best = max(fs, key=lambda f: nxh.bbox(f)[3] - nxh.bbox(f)[0] + nxh.bbox(f)[4] - nxh.bbox(f)[1] + nxh.bbox(f)[5] - nxh.bbox(f)[2])
    return best


def find_longest_linear_edge_on_face(face):
    best_e, best_l = None, -1.0
    for e in face.GetEdges():
        if e.SolidEdgeType == NXOpen.Edge.EdgeType.Linear:
            p1, p2 = e.GetVertices()
            L = math.sqrt((p2.X - p1.X) ** 2 + (p2.Y - p1.Y) ** 2 + (p2.Z - p1.Z) ** 2)
            if L > best_l:
                best_l = L
                best_e = e
    if best_e is None:
        raise RuntimeError("No linear edge on upward face")
    return best_e


def finalize_sm_part(part, formed_body, part_code, stat_normal, stat_axis, stat_val, vent_stats=None):
    """Verify sheet metal body, create Flat Solid & Flat Pattern, export STEP (first!) & DXF (last!)."""
    sm = part.Features.SheetmetalManager
    is_sm = sm.IsSheetmetalBody(formed_body)
    thick = sm.GetBodyThickness(formed_body)
    ferrs = nxh.feature_errors(part)
    ok_body = nxh.body_ok(part, formed_body)
    bb_formed = nxh.bbox(formed_body)

    # Read bends
    bends_info = []
    ib_tuple = sm.GetInnerBendFaces(formed_body)
    inner_faces = list(ib_tuple[0]) if isinstance(ib_tuple, tuple) else list(ib_tuple)
    for bf in inner_faces:
        bp = sm.GetBendParameters(bf)
        bends_info.append({
            "angle_deg": round(float(bp.BendAngle), 2),
            "inner_radius_mm": round(float(bp.InnerRadius), 3),
            "k_factor": round(float(bp.NeutralFactor), 3),
        })

    # Stationary face for Flat Solid & Flat Pattern
    stat_face = find_planar_face(formed_body, stat_normal, stat_axis, stat_val)
    x_edge = find_longest_linear_edge_on_face(stat_face)

    # Flat Solid
    fs_b = sm.CreateFlatSolidFeatureBuilder(nxh.NULL_FEATURE)
    try:
        fs_b.StationaryFace.Value = stat_face
        fs_feat = fs_b.CommitFeature()
    finally:
        fs_b.Destroy()
    fs_feat.SetName("FLAT_SOLID")
    flat_body = fs_feat.GetBodies()[0]
    bb_flat = nxh.bbox(flat_body)
    flat_dims = sorted([
        round(bb_flat[3] - bb_flat[0], 3),
        round(bb_flat[4] - bb_flat[1], 3),
        round(bb_flat[5] - bb_flat[2], 3),
    ])

    # Flat Pattern
    fp_b = sm.CreateFlatPatternBuilder(nxh.NULL_FEATURE)
    try:
        fp_b.UpwardFace.Value = stat_face
        fp_b.XAxisEdge.Value = x_edge
        fp_b.TransformToAbsoluteCsys = True
        fp_b.ShowInteriorFeatureCurves = True
        fp_feat = fp_b.CommitFeature()
    finally:
        fp_b.Destroy()
    fp_feat.SetName("FLAT_PATTERN")

    # Blank Flat Solid BEFORE STEP export (nx-sheet-metal Trap #8)
    flat_body.Blank()
    nxh.save(part)

    stp_path = os.path.join(OUT_DIR, f"{part_code}.stp")
    nxf.step_export(part, stp_path, ap242=True, save=True)

    # Export Flat Pattern DXF LAST
    raw_dxf = os.path.join(RAW_DXF_DIR, f"{part_code}_flat.dxf")
    if os.path.exists(raw_dxf):
        os.remove(raw_dxf)
    E = SM.ExportFlatPatternBuilder
    eb = sm.CreateExportFlatPatternBuilder()
    try:
        eb.FlatPattern.Value = fp_feat
        eb.Type = E.FileType.Dxf
        eb.DxfRevision = E.DxfRevisionType.R2000
        eb.ExportLocation = E.ExportLocationOptions.Native
        eb.OutputFile = raw_dxf
        eb.BendUp, eb.BendDown, eb.BendTangent = True, True, False
        eb.InteriorCutout, eb.InteriorFeature = True, False
        eb.OuterMold, eb.InnerMold, eb.AddedTop, eb.AddedBottom = False, False, False, False
        eb.DeviationalTolerance = 0.002
        eb.Commit()
    finally:
        eb.Destroy()

    info = {
        "part_code": part_code,
        "is_sheet_metal": bool(is_sm),
        "thickness_mm": round(float(thick), 4),
        "body_ok": bool(ok_body),
        "feature_errors": ferrs,
        "formed_bbox_mm": [round(v, 3) for v in bb_formed],
        "flat_blank_mm": {"thickness": flat_dims[0], "width": flat_dims[1], "length": flat_dims[2]},
        "bend_count": len(bends_info),
        "bends": bends_info,
        "stp": stp_path,
        "raw_dxf": raw_dxf,
    }
    if vent_stats:
        info["vent_fields"] = vent_stats

    part.Close(NXOpen.BasePart.CloseWholeTree.TrueValue, NXOpen.BasePart.CloseModified.CloseModified, None)
    return info


def add_rect_vent_grid(part, sk, orig, ux, uy, u0, u1, v0, v1, nu, nv, slot_u, slot_v, web_u=2.0, web_v=2.0):
    """Populate a centered rectangular laser-cut slot array inside [u0, u1] x [v0, v1].
    Returns exact OAR metrics dict."""
    span_u = nu * slot_u + (nu - 1) * web_u
    span_v = nv * slot_v + (nv - 1) * web_v
    u_start = 0.5 * (u0 + u1) - 0.5 * span_u
    v_start = 0.5 * (v0 + v1) - 0.5 * span_v
    for i in range(nu):
        ua = u_start + i * (slot_u + web_u)
        ub = ua + slot_u
        for j in range(nv):
            va = v_start + j * (slot_v + web_v)
            vb = va + slot_v
            add_rect(part, sk, orig, ux, uy, ua, va, ub, vb)
    n_slots = nu * nv
    open_area = n_slots * slot_u * slot_v
    win_area = (u1 - u0) * (v1 - v0)
    pat_area = span_u * span_v
    return {
        "slots": n_slots,
        "grid": f"{nu}x{nv}",
        "slot_mm": [slot_u, slot_v],
        "web_mm": [web_u, web_v],
        "window_mm": [round(u1 - u0, 2), round(v1 - v0, 2)],
        "open_area_cm2": round(open_area / 100.0, 2),
        "window_area_cm2": round(win_area / 100.0, 2),
        "oar_window": round(open_area / win_area, 4),
        "oar_pattern": round(open_area / pat_area, 4),
    }


# ==============================================================================
# 1. SRN-S1-TONOZ-001_spine
# ==============================================================================

def build_tonoz_001():
    code = "SRN-S1-TONOZ-001_spine"
    part, ps = init_sm_part(os.path.join(OUT_DIR, f"{code}.prt"))
    # Tab on X = -0.75, normal = +X (material X in [-0.75, +0.75]), U=+Y, V=+Z
    # With bottom riser cutout Y in [40.0, 160.0], Z in [0.2, 20.0]
    sk, o, ux, uy, _ = make_sketch_on_plane(part, (-0.75, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), "SK_TAB")
    pts = [
        (0.2, 0.2), (40.0, 0.2), (40.0, 20.0), (160.0, 20.0),
        (160.0, 0.2), (343.8, 0.2), (343.8, 231.8), (0.2, 231.8),
    ]
    add_poly(part, sk, o, ux, uy, pts)
    close_sketch(sk)
    tab_f = sm_tab(part, ps, sk, "TAB_SPINE", side="normal")
    body = tab_f.GetBodies()[0]

    # Top 12.0 mm stiffening flange bending +X (pick edge on X=+0.75 face at Z=231.8)
    e_top = find_linear_edge(body, {0: 0.75, 2: 231.8})
    sm_flange(part, ps, e_top, "12.0", "FLANGE_TOP")

    # Bottom-rear 12.0 mm flange (Y in [0.2, 40.0], X=+0.75, Z=0.2)
    e_br = find_linear_edge(body, {0: 0.75, 2: 0.2}, span_range=(1, 1.0, 39.0))
    sm_flange(part, ps, e_br, "12.0", "FLANGE_BOT_REAR")

    # Bottom-front 12.0 mm flange (Y in [160.0, 343.8], X=+0.75, Z=0.2)
    e_bf = find_linear_edge(body, {0: 0.75, 2: 0.2}, span_range=(1, 161.0, 343.0))
    sm_flange(part, ps, e_bf, "12.0", "FLANGE_BOT_FRONT")

    # Web holes (sketch on X=-0.75, normal +X, depth Finite 2.0 mm)
    sk_h, o, ux, uy, _ = make_sketch_on_plane(part, (-0.75, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), "SK_WEB_HOLES")
    # 4x Mini-ITX PEM SOA-632-8 (Ø5.41 mm) at exact Intel Mini-ITX v2.0 C/F/H/J
    for (hy, hz) in [(10.16, 24.35), (165.10, 24.35), (33.02, 181.83), (165.10, 181.83)]:
        add_circle(part, sk_h, o, ux, uy, hy, hz, D_PEM_SOA)
    # 4x PSU bracket PEM CLA-M3-1 (Ø4.22 mm)
    for hy in (190.0, 290.0):
        for hz in (217.5, 223.0):
            add_circle(part, sk_h, o, ux, uy, hy, hz, D_PEM_M3)
    # 4x Hazne rear-edge mounting holes (Ø3.4 mm M3 clearance)
    for hz in (40.0, 100.0, 160.0, 210.0):
        add_circle(part, sk_h, o, ux, uy, 336.0, hz, D_M3_CLR)
    # 2x PCIe riser clamp PEM CLA-M3-1 (Ø4.22 mm, 112.0 mm pitch)
    for hy in (44.0, 156.0):
        add_circle(part, sk_h, o, ux, uy, hy, 26.0, D_PEM_M3)
    # 2x TONOZ-008 SSD bracket PEM CLA-M3-1 (Ø4.22 mm)
    for hy in (200.0, 276.0):
        add_circle(part, sk_h, o, ux, uy, hy, 26.0, D_PEM_M3)
    close_sketch(sk_h)
    sm_cutout(part, sk_h, body, "CUT_WEB_HOLES", depth="2.0", side="normal")

    # Top flange 4x PEM CLA-M3-1 (Ø4.22 mm) at X=7.25 (8.0 mm from outer bend X=-0.75)
    sk_tf, o, ux, uy, _ = make_sketch_on_plane(part, (0.0, 0.0, 231.8), (0.0, 0.0, -1.0), (1.0, 0.0, 0.0), "SK_TOP_FLG_HOLES")
    for hy in (40.0, 140.0, 240.0, 320.0):
        add_circle(part, sk_tf, o, ux, uy, 7.25, -hy, D_PEM_M3)
    close_sketch(sk_tf)
    sm_cutout(part, sk_tf, body, "CUT_TOP_FLG_HOLES", depth="2.0", side="normal")

    # Bottom flanges 4x PEM CLA-M3-1 (Ø4.22 mm) at X=7.25, Y=20, 180, 260, 320
    sk_bf, o, ux, uy, _ = make_sketch_on_plane(part, (0.0, 0.0, 0.2), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), "SK_BOT_FLG_HOLES")
    for hy in (20.0, 180.0, 260.0, 320.0):
        add_circle(part, sk_bf, o, ux, uy, 7.25, hy, D_PEM_M3)
    close_sketch(sk_bf)
    sm_cutout(part, sk_bf, body, "CUT_BOT_FLG_HOLES", depth="2.0", side="normal")

    return finalize_sm_part(part, body, code, stat_normal=(1.0, 0.0, 0.0), stat_axis=0, stat_val=0.75)


# ==============================================================================
# 2. SRN-S1-TONOZ-002_front_plate
# ==============================================================================

def build_tonoz_002():
    code = "SRN-S1-TONOZ-002_front_plate"
    part, ps = init_sm_part(os.path.join(OUT_DIR, f"{code}.prt"))
    # Plane Y = 376.0, normal = +Y (material Y in [376.0, 377.5]), U=+X, V=-Z?
    # Better: normal = -Y at Y = 377.5, x_dir = +X -> uy = (0,-1,0)x(1,0,0) = (0,0,1) = +Z!
    sk, o, ux, uy, _ = make_sketch_on_plane(part, (0.0, 377.5, 0.0), (0.0, -1.0, 0.0), (1.0, 0.0, 0.0), "SK_TAB")
    c = 15.0  # GP44 corner chamfer
    pts = [
        (X_MIN_OUT + c, Z_MIN_OUT),
        (X_MAX_OUT - c, Z_MIN_OUT),
        (X_MAX_OUT,     Z_MIN_OUT + c),
        (X_MAX_OUT,     Z_MAX_OUT - c),
        (X_MAX_OUT - c, Z_MAX_OUT),
        (X_MIN_OUT + c, Z_MAX_OUT),
        (X_MIN_OUT,     Z_MAX_OUT - c),
        (X_MIN_OUT,     Z_MIN_OUT + c),
    ]
    add_poly(part, sk, o, ux, uy, pts)
    close_sketch(sk)
    tab_f = sm_tab(part, ps, sk, "TAB_FRONT_PLATE", side="normal")
    body = tab_f.GetBodies()[0]

    sk_c, o, ux, uy, _ = make_sketch_on_plane(part, (0.0, 377.5, 0.0), (0.0, -1.0, 0.0), (1.0, 0.0, 0.0), "SK_CUTOUTS")
    # E-Switch PV6 Ø16.0 mm at (-78, 205)
    add_circle(part, sk_c, o, ux, uy, -78.0, 205.0, 16.0)
    # USB-C panel cutout 12.2 x 6.2 mm at (-56, 205)
    add_rect(part, sk_c, o, ux, uy, -56.0 - 6.1, 205.0 - 3.1, -56.0 + 6.1, 205.0 + 3.1)
    # Hazne reservoir viewing window X in [-32, +38], Z in [160, 218]
    add_rect(part, sk_c, o, ux, uy, -32.0, 160.0, 38.0, 218.0)
    # 14x Perimeter Ø3.4 mm M3 mounting holes
    for hx in (-85.0, -40.0, 15.0, 55.0):
        add_circle(part, sk_c, o, ux, uy, hx, 227.0, D_M3_CLR)
        add_circle(part, sk_c, o, ux, uy, hx, 6.5, D_M3_CLR)
    for hz in (50.0, 116.0, 182.0):
        add_circle(part, sk_c, o, ux, uy, -99.25, hz, D_M3_CLR)
        add_circle(part, sk_c, o, ux, uy, 68.25, hz, D_M3_CLR)
    close_sketch(sk_c)
    sm_cutout(part, sk_c, body, "CUT_FRONT_IO_WINDOW", depth="2.0", side="normal")

    return finalize_sm_part(part, body, code, stat_normal=(0.0, 1.0, 0.0), stat_axis=1, stat_val=377.5)


# ==============================================================================
# 3. SRN-S1-TONOZ-003_rear_plate
# ==============================================================================

def build_tonoz_003():
    code = "SRN-S1-TONOZ-003_rear_plate"
    part, ps = init_sm_part(os.path.join(OUT_DIR, f"{code}.prt"))
    # Plane Y = 0.0, normal = -Y (material Y in [-1.5, 0.0]), U=+X, V=+Z
    sk, o, ux, uy, _ = make_sketch_on_plane(part, (0.0, 0.0, 0.0), (0.0, -1.0, 0.0), (1.0, 0.0, 0.0), "SK_TAB")
    c = 15.0
    pts = [
        (X_MIN_OUT + c, Z_MIN_OUT),
        (X_MAX_OUT - c, Z_MIN_OUT),
        (X_MAX_OUT,     Z_MIN_OUT + c),
        (X_MAX_OUT,     Z_MAX_OUT - c),
        (X_MAX_OUT - c, Z_MAX_OUT),
        (X_MIN_OUT + c, Z_MAX_OUT),
        (X_MIN_OUT,     Z_MAX_OUT - c),
        (X_MIN_OUT,     Z_MIN_OUT + c),
    ]
    add_poly(part, sk, o, ux, uy, pts)
    close_sketch(sk)
    tab_f = sm_tab(part, ps, sk, "TAB_REAR_PLATE", side="normal")
    body = tab_f.GetBodies()[0]

    sk_c, o, ux, uy, _ = make_sketch_on_plane(part, (0.0, 0.0, 0.0), (0.0, -1.0, 0.0), (1.0, 0.0, 0.0), "SK_REAR_CUTOUTS")
    # Exact Intel ATX/Mini-ITX Rear I/O aperture: 44.45 x 158.75 mm at X in [4.86, 49.31], Z in [31.87, 190.62]
    add_rect(part, sk_c, o, ux, uy, 4.86, 31.87, 49.31, 190.62)
    # 1-slot PCI-SIG CEM GPU bracket cutout: X in [-25.30, -6.40], Z in [3.50, 124.00]
    add_rect(part, sk_c, o, ux, uy, -25.30, 3.50, -6.40, 124.00)
    # GPU #6-32 retention PEM hole (Ø4.22 mm) above bracket opening at (-15.85, 132.0)
    add_circle(part, sk_c, o, ux, uy, -15.85, 132.0, D_PEM_M3)
    # Schurter 6100-3 IEC C14 cutout: 28.0 x 20.0 mm + 2x Ø3.4 mm at 40.0 mm pitch centered at (40, 211)
    add_rect(part, sk_c, o, ux, uy, 26.0, 201.0, 54.0, 221.0)
    add_circle(part, sk_c, o, ux, uy, 20.0, 211.0, D_M3_CLR)
    add_circle(part, sk_c, o, ux, uy, 60.0, 211.0, D_M3_CLR)
    # Perimeter Ø3.4 mm M3 mounting holes
    for hx in (-85.0, -40.0, 15.0, 55.0):
        add_circle(part, sk_c, o, ux, uy, hx, 227.0, D_M3_CLR)
        add_circle(part, sk_c, o, ux, uy, hx, 6.5, D_M3_CLR)
    for hz in (50.0, 116.0, 182.0):
        add_circle(part, sk_c, o, ux, uy, -99.25, hz, D_M3_CLR)
        add_circle(part, sk_c, o, ux, uy, 68.25, hz, D_M3_CLR)
    close_sketch(sk_c)
    sm_cutout(part, sk_c, body, "CUT_REAR_APERTURES", depth="2.0", side="normal")

    return finalize_sm_part(part, body, code, stat_normal=(0.0, -1.0, 0.0), stat_axis=1, stat_val=-1.5)


# ==============================================================================
# 4. SRN-S1-TONOZ-004_shell_a (Top + Side A + 12 mm bottom return flange)
# ==============================================================================

def build_tonoz_004():
    code = "SRN-S1-TONOZ-004_shell_a"
    part, ps = init_sm_part(os.path.join(OUT_DIR, f"{code}.prt"))
    # Top Tab: Z in [232.0, 233.5], X in [-107.25, +76.25], Y in [0.0, 376.0]
    # Plane Z = 233.5, normal = -Z, U = +X -> uy = (0,0,-1)x(1,0,0) = (0,-1,0) = -Y!
    # Simpler: Plane Z = 232.0, normal = +Z, U = +X -> uy = +Y!
    sk, o, ux, uy, _ = make_sketch_on_plane(part, (0.0, 0.0, 232.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), "SK_TAB")
    add_rect(part, sk, o, ux, uy, X_MIN_OUT, 0.0, X_MAX_OUT, 376.0)
    close_sketch(sk)
    tab_f = sm_tab(part, ps, sk, "TAB_TOP", side="normal")
    body = tab_f.GetBodies()[0]

    # Flange 1: Side A bending -Z down from X = +76.25 (pick edge on Z=232.0 face at X=+76.25)
    e_side_a = find_linear_edge(body, {0: X_MAX_OUT, 2: 232.0})
    sm_flange(part, ps, e_side_a, "233.3", "FLANGE_SIDE_A")

    # Flange 2: 12.0 mm bottom return flange bending -X inward from Z = 0.20 (pick edge on X=+74.75 face at Z=0.20)
    e_ret_a = find_linear_edge(body, {0: 74.75, 2: 0.2})
    sm_flange(part, ps, e_ret_a, "12.0", "FLANGE_RET_BOT")

    vents = {}

    # Top web cutouts: Exhaust Vent Field 1 (Ch B plenum) + Field 2 (PSU exhaust) + Hazne fill Ø24 + M3 holes
    sk_top, o, ux, uy, _ = make_sketch_on_plane(part, (0.0, 0.0, 233.5), (0.0, 0.0, -1.0), (1.0, 0.0, 0.0), "SK_TOP_VENTS")
    # Note: normal = -Z, U = +X -> uy = -Y, so Y_case = -v!
    # Vent 1 (Ch B plenum): X in [-92, -8], Y in [18, 318] -> v in [-318, -18]
    vents["top_exhaust_plenum"] = add_rect_vent_grid(
        part, sk_top, o, ux, uy, -92.0, -8.0, -318.0, -18.0, nu=3, nv=39, slot_u=26.0, slot_v=5.6, web_u=2.0, web_v=2.0
    )
    # Vent 2 (PSU exhaust): X in [10, 66], Y in [182, 300] -> v in [-300, -182]
    vents["top_exhaust_psu"] = add_rect_vent_grid(
        part, sk_top, o, ux, uy, 10.0, 66.0, -300.0, -182.0, nu=2, nv=15, slot_u=26.0, slot_v=5.8, web_u=2.0, web_v=2.0
    )
    # Hazne Top G1/4 Fill-Port access cutout Ø24.0 mm at (X=+3.0, Y=358.0 -> v=-358.0)
    add_circle(part, sk_top, o, ux, uy, 3.0, -358.0, 24.0)
    # 4x M3 clearance holes into Spine Top flange (X=+7.25) + 4x into Shell B Top return flange (X=-99.25)
    for hy in (40.0, 140.0, 240.0, 320.0):
        add_circle(part, sk_top, o, ux, uy, 7.25, -hy, D_M3_CLR)
        add_circle(part, sk_top, o, ux, uy, -99.25, -hy, D_M3_CLR)
    close_sketch(sk_top)
    sm_cutout(part, sk_top, body, "CUT_TOP_VENTS", depth="2.0", side="normal")

    # Side A PSU Independent Intake Vent Field: Y in [185, 296], Z in [85, 200]
    # Plane X = 76.25, normal = -X (pointing INTO Side A wall), U = +Y -> uy = (-1,0,0)x(0,1,0) = (0,0,-1) = -Z!
    # Use U = -Y -> uy = (-1,0,0)x(0,-1,0) = (0,0,+1) = +Z! Or normal = -X, U = +Z -> uy = (-1,0,0)x(0,0,1) = (0,+1,0) = +Y!
    sk_sa, o, ux, uy, _ = make_sketch_on_plane(part, (76.25, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0), "SK_SIDE_A_VENT")
    # U = +Z, V = +Y!
    vents["side_a_psu_intake"] = add_rect_vent_grid(
        part, sk_sa, o, ux, uy, 85.0, 200.0, 185.0, 296.0, nu=4, nv=14, slot_u=26.5, slot_v=5.8, web_u=2.0, web_v=2.0
    )
    close_sketch(sk_sa)
    sm_cutout(part, sk_sa, body, "CUT_SIDE_A_PSU_VENT", depth="2.0", side="normal")

    # Bottom return flange 4x PEM CLA-M3-1 (Ø4.22 mm) at X = 68.25, Y = 40, 140, 240, 320
    sk_ra, o, ux, uy, _ = make_sketch_on_plane(part, (0.0, 0.0, 0.2), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), "SK_RET_BOT_HOLES")
    for hy in (40.0, 140.0, 240.0, 320.0):
        add_circle(part, sk_ra, o, ux, uy, 68.25, hy, D_PEM_M3)
    close_sketch(sk_ra)
    sm_cutout(part, sk_ra, body, "CUT_RET_BOT_HOLES", depth="2.0", side="normal")

    return finalize_sm_part(part, body, code, stat_normal=(0.0, 0.0, 1.0), stat_axis=2, stat_val=233.5, vent_stats=vents)


# ==============================================================================
# 5. SRN-S1-TONOZ-005_shell_b (Bottom + Side B + 12 mm top return flange)
# ==============================================================================

def build_tonoz_005():
    code = "SRN-S1-TONOZ-005_shell_b"
    part, ps = init_sm_part(os.path.join(OUT_DIR, f"{code}.prt"))
    # Bottom Tab: Z in [-1.5, 0.0], X in [-107.25, +76.25], Y in [0.0, 376.0]
    sk, o, ux, uy, _ = make_sketch_on_plane(part, (0.0, 0.0, -1.5), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), "SK_TAB")
    add_rect(part, sk, o, ux, uy, X_MIN_OUT, 0.0, X_MAX_OUT, 376.0)
    close_sketch(sk)
    tab_f = sm_tab(part, ps, sk, "TAB_BOTTOM", side="normal")
    body = tab_f.GetBodies()[0]

    # Flange 1: Side B bending +Z up from X = -107.25 (pick edge on Z=0.0 face at X=-107.25)
    e_side_b = find_linear_edge(body, {0: X_MIN_OUT, 2: 0.0})
    sm_flange(part, ps, e_side_b, "233.3", "FLANGE_SIDE_B")

    # Flange 2: 12.0 mm top return flange bending +X inward from Z = 231.8 (pick edge on X=-105.75 face at Z=231.8)
    e_ret_b = find_linear_edge(body, {0: -105.75, 2: 231.8})
    sm_flange(part, ps, e_ret_b, "12.0", "FLANGE_RET_TOP")

    vents = {}

    # Side B BINDING >=60% OAR Radiator Intake Perforation: Y in [18, 298], Z in [26, 166]
    # Plane X = -107.25, normal = +X (pointing INTO Side B wall), U = +Y -> uy = +Z!
    sk_sb, o, ux, uy, _ = make_sketch_on_plane(part, (-107.25, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), "SK_SIDE_B_VENT")
    vents["side_b_radiator_intake"] = add_rect_vent_grid(
        part, sk_sb, o, ux, uy, 18.0, 298.0, 26.0, 166.0, nu=37, nv=5, slot_u=5.6, slot_v=26.0, web_u=2.0, web_v=2.0
    )
    close_sketch(sk_sb)
    sm_cutout(part, sk_sb, body, "CUT_SIDE_B_RAD_VENT", depth="2.0", side="normal")

    # Bottom web cutouts: 4x foot PEMs (Ø4.22) + Hazne drain Ø24 + M3 holes (Spine, Shell A, Rad bracket)
    sk_bot, o, ux, uy, _ = make_sketch_on_plane(part, (0.0, 0.0, -1.5), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), "SK_BOT_HOLES")
    # 4x Foot PEM CLA-M3-1 (Ø4.22 mm)
    for (fx, fy) in [(-85.0, 32.0), (-85.0, 344.0), (54.0, 32.0), (54.0, 344.0)]:
        add_circle(part, sk_bot, o, ux, uy, fx, fy, D_PEM_M3)
    # Hazne Bottom Drain access Ø24.0 mm at (+3.0, 358.0)
    add_circle(part, sk_bot, o, ux, uy, 3.0, 358.0, 24.0)
    # 4x M3 clearance holes into Spine Bottom flange (X=+7.25)
    for hy in (20.0, 180.0, 260.0, 320.0):
        add_circle(part, sk_bot, o, ux, uy, 7.25, hy, D_M3_CLR)
    # 4x M3 clearance holes into Shell A Bottom return flange (X=+68.25)
    for hy in (40.0, 140.0, 240.0, 320.0):
        add_circle(part, sk_bot, o, ux, uy, 68.25, hy, D_M3_CLR)
    # 4x PEM CLA-M3-1 (Ø4.22 mm) for TONOZ-007 Radiator bracket bottom flange (X=-93.77)
    for hy in (30.0, 120.0, 200.0, 290.0):
        add_circle(part, sk_bot, o, ux, uy, -93.77, hy, D_PEM_M3)
    close_sketch(sk_bot)
    sm_cutout(part, sk_bot, body, "CUT_BOT_HOLES", depth="2.0", side="normal")

    # Top return flange 4x PEM CLA-M3-1 (Ø4.22 mm) at X=-99.25, Y=40, 140, 240, 320
    sk_rb, o, ux, uy, _ = make_sketch_on_plane(part, (0.0, 0.0, 231.8), (0.0, 0.0, -1.0), (1.0, 0.0, 0.0), "SK_RET_TOP_HOLES")
    for hy in (40.0, 140.0, 240.0, 320.0):
        add_circle(part, sk_rb, o, ux, uy, -99.25, -hy, D_PEM_M3)
    close_sketch(sk_rb)
    sm_cutout(part, sk_rb, body, "CUT_RET_TOP_HOLES", depth="2.0", side="normal")

    return finalize_sm_part(part, body, code, stat_normal=(0.0, 0.0, -1.0), stat_axis=2, stat_val=-1.5, vent_stats=vents)


# ==============================================================================
# 6. SRN-S1-TONOZ-006_psu_bracket (1-bend L-bracket for SFX & SFX-L)
# ==============================================================================

def build_tonoz_006():
    code = "SRN-S1-TONOZ-006_psu_bracket"
    part, ps = init_sm_part(os.path.join(OUT_DIR, f"{code}.prt"))
    # Horizontal PSU-mount Tab: Z in [208.2, 209.7], X in [0.95, 68.25], Y in [178.0, 303.0]
    sk, o, ux, uy, _ = make_sketch_on_plane(part, (0.0, 0.0, 208.2), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), "SK_TAB")
    add_rect(part, sk, o, ux, uy, 0.95, 178.0, 68.25, 303.0)
    close_sketch(sk)
    tab_f = sm_tab(part, ps, sk, "TAB_PSU_HORIZ", side="normal")
    body = tab_f.GetBodies()[0]

    # Vertical Spine-mount Flange: bending +Z up from X = 0.95 (clears Spine top bend tangent Z=228.8)
    e_vert = find_linear_edge(body, {0: 0.95, 2: 209.7})
    sm_flange(part, ps, e_vert, "20.0", "FLANGE_SPINE_MOUNT")

    # Horizontal web cutouts: large PSU exhaust aperture + 4x #6-32 slotted holes on 113.0 x 51.5 mm span
    sk_h, o, ux, uy, _ = make_sketch_on_plane(part, (0.0, 0.0, 208.2), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), "SK_PSU_FACE")
    add_rect(part, sk_h, o, ux, uy, 16.0, 194.0, 56.0, 287.0)
    # 4x #6-32 slots (3.9 mm wide x 8.0 mm long along Y) centered at X=10.75, 62.25; Y=184.0, 297.0
    for hx in (10.75, 62.25):
        for hy in (184.0, 297.0):
            add_slot_v(part, sk_h, o, ux, uy, hx, hy, D_632_CLR, 8.0)
    close_sketch(sk_h)
    sm_cutout(part, sk_h, body, "CUT_PSU_FACE", depth="2.0", side="normal")

    # Vertical flange: 4x M3 clearance slots (3.4 mm x 6.0 mm along Y) for SFX/SFX-L alignment
    # Matching Spine PEMs at Y = 190, 290; Z = 217.5, 223.0
    sk_v, o, ux, uy, _ = make_sketch_on_plane(part, (0.95, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), "SK_SPINE_SLOTS")
    for hy in (190.0, 290.0):
        for hz in (217.5, 223.0):
            add_slot_u(part, sk_v, o, ux, uy, hy, hz, 6.0, D_M3_CLR)
    close_sketch(sk_v)
    sm_cutout(part, sk_v, body, "CUT_SPINE_SLOTS", depth="2.0", side="normal")

    return finalize_sm_part(part, body, code, stat_normal=(0.0, 0.0, 1.0), stat_axis=2, stat_val=209.7)


# ==============================================================================
# 7. SRN-S1-TONOZ-007_rad_bracket (2-bend U-rail for ST30 280 + 2x 140 mm fans)
# ==============================================================================

def build_tonoz_007():
    code = "SRN-S1-TONOZ-007_rad_bracket"
    part, ps = init_sm_part(os.path.join(OUT_DIR, f"{code}.prt"))
    # Web at X in [-101.77, -100.27] (0.20 mm outside fan frames at X=-100.07; 3.98 mm inside Shell B)
    # Y in [12.0, 303.0], Z in [0.2, 180.0]
    sk, o, ux, uy, _ = make_sketch_on_plane(part, (-101.77, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), "SK_TAB")
    add_rect(part, sk, o, ux, uy, 12.0, 0.2, 303.0, 180.0)
    close_sketch(sk)
    tab_f = sm_tab(part, ps, sk, "TAB_RAD_RAIL", side="normal")
    body = tab_f.GetBodies()[0]

    # Bottom 12.0 mm mounting flange bending +X (pick edge on X=-100.27 face at Z=0.2)
    e_bot = find_linear_edge(body, {0: -100.27, 2: 0.2})
    sm_flange(part, ps, e_bot, "12.0", "FLANGE_BOT")

    # Top 12.0 mm stiffening flange bending +X (pick edge on X=-100.27 face at Z=180.0)
    e_top = find_linear_edge(body, {0: -100.27, 2: 180.0})
    sm_flange(part, ps, e_top, "12.0", "FLANGE_TOP")

    # Web cutouts: 2x open 124 x 124 mm fan flow windows + 8x slotted Ø4.5 / 5.5 mm holes (124.5 & 125.0 mm pitch)
    sk_w, o, ux, uy, _ = make_sketch_on_plane(part, (-101.77, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), "SK_RAD_WEB")
    for yc in (87.5, 227.5):
        # Central fan opening (120 x 120 mm, clears 124.5 mm corner bosses)
        add_rect(part, sk_w, o, ux, uy, yc - 56.0, 96.0 - 56.0, yc + 56.0, 96.0 + 56.0)
        # 4x slotted mounting holes (4.5 mm wide x 5.5 mm long along Y) accommodating 124.5 & 125.0 mm pitch
        for dy in (-62.375, 62.375):
            for dz in (-62.375, 62.375):
                add_slot_u(part, sk_w, o, ux, uy, yc + dy, 96.0 + dz, 5.5, 4.5)
    close_sketch(sk_w)
    sm_cutout(part, sk_w, body, "CUT_RAD_WEB", depth="2.0", side="normal")

    # Bottom flange: 4x Ø3.4 mm M3 mounting holes at X = -93.77 (8.0 mm from outer bend -101.77)
    sk_b, o, ux, uy, _ = make_sketch_on_plane(part, (0.0, 0.0, 0.2), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), "SK_RAD_BOT_HOLES")
    for hy in (30.0, 120.0, 200.0, 290.0):
        add_circle(part, sk_b, o, ux, uy, -93.77, hy, D_M3_CLR)
    close_sketch(sk_b)
    sm_cutout(part, sk_b, body, "CUT_RAD_BOT_HOLES", depth="2.0", side="normal")

    return finalize_sm_part(part, body, code, stat_normal=(1.0, 0.0, 0.0), stat_axis=0, stat_val=-100.27)


# ==============================================================================
# 8. SRN-S1-TONOZ-008_small_brackets (Riser clamp + SFF-8223 SSD + ground lug)
# ==============================================================================

def build_tonoz_008():
    code = "SRN-S1-TONOZ-008_small_brackets"
    part, ps = init_sm_part(os.path.join(OUT_DIR, f"{code}.prt"))
    # Unified 1-bend L-bracket mounted on Spine Chamber A via 1.6 mm spacers (X in [2.35, 3.85], clearing Spine bottom bend R1.5):
    #   - Riser clamp bar: Y in [36, 178], Z in [20.5, 32.0] (112 mm M3 pitch at Y=44, 156, Z=26)
    #   - 2.5" SSD SFF-8223 side-mount: Y in [178, 290], Z in [2.0, 34.0] (76.6 mm pitch at Y=199, 275.6, Z=5.0)
    #   - Top 12.0 mm cable-tie & grounding flange: Y in [178, 290], Z in [32.5, 34.0], X in [2.35, 14.35]
    sk, o, ux, uy, _ = make_sketch_on_plane(part, (2.35, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), "SK_TAB")
    pts = [
        (36.0, 20.5), (178.0, 20.5), (178.0, 2.0), (290.0, 2.0),
        (290.0, 34.0), (178.0, 34.0), (178.0, 32.0), (36.0, 32.0),
    ]
    add_poly(part, sk, o, ux, uy, pts)
    close_sketch(sk)
    tab_f = sm_tab(part, ps, sk, "TAB_SMALL_BRKT", side="normal")
    body = tab_f.GetBodies()[0]

    # Top 12.0 mm cable-tie & grounding flange along Z=34.0, Y in [178, 290] bending +X
    e_top = find_linear_edge(body, {0: 3.85, 2: 34.0}, span_range=(1, 180.0, 288.0))
    sm_flange(part, ps, e_top, "12.0", "FLANGE_CABLE_GROUND")

    # Web holes:
    sk_w, o, ux, uy, _ = make_sketch_on_plane(part, (2.35, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), "SK_WEB_HOLES")
    # 2x PCIe riser clamp M3 slots (112.0 mm pitch: Y=44.0, 156.0, Z=26.0)
    for hy in (44.0, 156.0):
        add_slot_u(part, sk_w, o, ux, uy, hy, 26.0, 5.0, D_M3_CLR)
    # 2x Spine mounting M3 clearance holes (Y=200.0, 276.0, Z=26.0 -> 8.0 mm from Z=34.0 bend >= 7.5 mm!)
    for hy in (200.0, 276.0):
        add_circle(part, sk_w, o, ux, uy, hy, 26.0, D_M3_CLR)
    # 2x SFF-8223 2.5" SSD side-mount M3 holes (76.60 mm pitch: Y=199.0, 275.6, Z=5.0)
    for hy in (199.0, 275.6):
        add_circle(part, sk_w, o, ux, uy, hy, 5.0, D_M3_CLR)
    close_sketch(sk_w)
    sm_cutout(part, sk_w, body, "CUT_WEB_HOLES", depth="2.0", side="normal")

    # Top flange: 3x cable-tie slots (5.0 x 3.0 mm) + 1x unpainted PEM CLA-M3-1 grounding lug (Ø4.22 mm)
    # All centered at X = 10.35 (8.0 mm from outer bend X = 2.35 >= 7.5 mm!)
    sk_f, o, ux, uy, _ = make_sketch_on_plane(part, (0.0, 0.0, 34.0), (0.0, 0.0, -1.0), (1.0, 0.0, 0.0), "SK_FLG_CABLE_GND")
    for hy in (196.0, 224.0, 252.0):
        add_rect(part, sk_f, o, ux, uy, 10.35 - 1.5, -hy - 2.5, 10.35 + 1.5, -hy + 2.5)
    # Bare-metal grounding/bonding lug PEM hole at (X=10.35, Y=278.0)
    add_circle(part, sk_f, o, ux, uy, 10.35, -278.0, D_PEM_M3)
    close_sketch(sk_f)
    sm_cutout(part, sk_f, body, "CUT_FLG_CABLE_GND", depth="2.0", side="normal")

    return finalize_sm_part(part, body, code, stat_normal=(1.0, 0.0, 0.0), stat_axis=0, stat_val=3.85)


# ==============================================================================
# Main
# ==============================================================================

def main():
    res = {"result": "FAIL", "parts": {}, "errors": []}
    builders = [
        ("TONOZ-001", build_tonoz_001),
        ("TONOZ-002", build_tonoz_002),
        ("TONOZ-003", build_tonoz_003),
        ("TONOZ-004", build_tonoz_004),
        ("TONOZ-005", build_tonoz_005),
        ("TONOZ-006", build_tonoz_006),
        ("TONOZ-007", build_tonoz_007),
        ("TONOZ-008", build_tonoz_008),
    ]
    try:
        for pid, fn in builders:
            try:
                info = fn()
                res["parts"][pid] = info
                if not info["is_sheet_metal"] or not info["body_ok"] or info["feature_errors"]:
                    res["errors"].append(f"{pid}: health check failed: {info['feature_errors']}")
            except Exception:
                res["errors"].append(f"{pid}: {traceback.format_exc()}")
        if len(res["parts"]) == 8 and not res["errors"]:
            res["result"] = "PASS"
    except Exception:
        res["errors"].append(traceback.format_exc())

    nxh.write_json(RESULT_JSON, res)


if __name__ == "__main__":
    main()
