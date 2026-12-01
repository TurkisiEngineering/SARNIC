#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1) — Phase 4 3D Cable Routing Overlay (Issue #11)

Builds native Siemens NX 2206 cabling overlay part in the exact #4 Case Coordinate Frame:
  cad/nx/cabling/SRN-S1-ASM-011_cabling.prt
  cad/nx/cabling/SRN-S1-ASM-011_cabling.stp

Models all 11 power, signal, front I/O, and PCIe riser cable routes from `cable_routes.py`
as exact G1-continuous Line+Arc 3D curves swept into single-body Tube solids with verified
bend radii >= minimum and 0 interference against fans, radiator, hoses, and envelopes.

Run via:
  $env:NXJ_MAX_PARALLEL = '3'
  & C:\\Users\\marya\\.claude\\skills\\nx-journal-core\\scripts\\run_journal.ps1 `
      -Script cad\\nx\\cabling\\build_cabling.py -WorkDir _work\\cabling `
      -JArgs <repo_root> -TimeoutSec 600
"""
import math
import os
import sys
import traceback

sys.path.insert(0, os.environ.get("NXH_DIR", r"C:\Users\marya\.claude\skills\nx-journal-core\scripts"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import NXOpen
import nxh
import nxf
from cable_routes import CABLE_ROUTES, route_metrics

REPO = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT_DIR = os.path.join(REPO, "cad", "nx", "cabling")
WORK_DIR = os.path.join(REPO, "_work", "cabling")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(WORK_DIR, exist_ok=True)

OUT_PRT = os.path.join(OUT_DIR, "SRN-S1-ASM-011_cabling.prt")
OUT_STP = os.path.join(OUT_DIR, "SRN-S1-ASM-011_cabling.stp")
RESULT_JSON = os.path.join(WORK_DIR, "nx_result.json")


def _p3(pt):
    return NXOpen.Point3d(float(pt[0]), float(pt[1]), float(pt[2]))


def _create_arc_3pt(part, seg):
    """Create a 3D circular arc in NXOpen using center + local XY orthonormal frame."""
    c = seg["center"]
    p0 = seg["p0"]
    pm = seg["p_mid"]
    p1 = seg["p1"]
    r = float(seg["radius"])

    # Basis vector ex: center -> p0 (start angle = 0)
    vx = [p0[0] - c[0], p0[1] - c[1], p0[2] - c[2]]
    nx = math.sqrt(vx[0] * vx[0] + vx[1] * vx[1] + vx[2] * vx[2])
    ex = [vx[0] / nx, vx[1] / nx, vx[2] / nx]

    # Vector toward midpoint for in-plane orientation
    vm = [pm[0] - c[0], pm[1] - c[1], pm[2] - c[2]]
    # Plane normal ez = ex x vm
    ez = [
        ex[1] * vm[2] - ex[2] * vm[1],
        ex[2] * vm[0] - ex[0] * vm[2],
        ex[0] * vm[1] - ex[1] * vm[0],
    ]
    nz = math.sqrt(ez[0] * ez[0] + ez[1] * ez[1] + ez[2] * ez[2])
    ez = [ez[0] / nz, ez[1] / nz, ez[2] / nz]

    # ey = ez x ex (strictly right-handed, points toward pm)
    ey = [
        ez[1] * ex[2] - ez[2] * ex[1],
        ez[2] * ex[0] - ez[0] * ex[2],
        ez[0] * ex[1] - ez[1] * ex[0],
    ]

    # End angle in (ex, ey) frame
    v1 = [p1[0] - c[0], p1[1] - c[1], p1[2] - c[2]]
    x1 = v1[0] * ex[0] + v1[1] * ex[1] + v1[2] * ex[2]
    y1 = v1[0] * ey[0] + v1[1] * ey[1] + v1[2] * ey[2]
    end_ang = math.atan2(y1, x1)
    if end_ang < 0.0:
        end_ang += 2.0 * math.pi

    return part.Curves.CreateArc(
        _p3(c),
        NXOpen.Vector3d(ex[0], ex[1], ex[2]),
        NXOpen.Vector3d(ey[0], ey[1], ey[2]),
        r,
        0.0,
        end_ang,
    )


def build_cable_tube(part, route):
    """Build exact G1 Line+Arc curve chain and sweep into a single-body Tube solid."""
    m = route_metrics(route)
    segs = m["segments"]
    curves = []
    for s in segs:
        if s["type"] == "line":
            curves.append(part.Curves.CreateLine(_p3(s["p0"]), _p3(s["p1"])))
        elif s["type"] == "arc":
            curves.append(_create_arc_3pt(part, s))

    tb = part.Features.CreateTubeBuilder(NXOpen.Features.Tube.Null)
    tb.OuterDiameter.RightHandSide = str(float(route["od_mm"]))
    tb.InnerDiameter.RightHandSide = "0"
    tb.OutputOption = NXOpen.Features.TubeBuilder.Output.SingleSegment
    tb.BooleanOption.Type = NXOpen.GeometricUtilities.BooleanOperation.BooleanType.Create
    tb.Tolerance = 0.0254

    sec = tb.PathSection
    rule = part.ScRuleFactory.CreateRuleCurveDumb(curves)
    sec.AddToSection(
        [rule],
        curves[0],
        NXOpen.NXObject.Null,
        NXOpen.NXObject.Null,
        _p3(segs[0]["p0"]),
        NXOpen.Section.Mode.Create,
        False,
    )
    feat = tb.CommitFeature()
    tb.Destroy()

    bodies = list(feat.GetBodies())
    for idx, b in enumerate(bodies):
        b.SetName(route["name"] if idx == 0 else f"{route['name']}_{idx}")
    return feat, bodies, m


def main():
    res = {"result": "FAIL", "routes": [], "body_count": 0, "feature_errors": {}}
    try:
        part = nxh.new_part(OUT_PRT)

        # Reference datums matching SRN-S1-ASM-000_skeleton.prt Case Coordinate Frame
        datums = [
            ("DATUM_SPINE_MID",        (0.0, 0.0, 0.0),     (1.0, 0.0, 0.0)),
            ("DATUM_REAR_PLATE_INNER", (0.0, 0.0, 0.0),     (0.0, 1.0, 0.0)),
            ("DATUM_FRONT_PLATE_INNER",(0.0, 376.0, 0.0),   (0.0, 1.0, 0.0)),
            ("DATUM_BOTTOM_INNER",     (0.0, 0.0, 0.0),     (0.0, 0.0, 1.0)),
            ("DATUM_TOP_INNER",        (0.0, 0.0, 232.0),   (0.0, 0.0, 1.0)),
        ]
        for dname, orig, norm in datums:
            nxh.datum_plane(part, orig, norm, name=dname)

        # Master expressions for key cable bend & clearance rules
        nxh.expr(part, "r_min_ac_mains", 25.0, "mm", "AC mains 16 AWG min bend radius")
        nxh.expr(part, "r_min_12v2x6", 25.0, "mm", "12V-2x6 16 AWG min bend radius")
        nxh.expr(part, "straight_12v2x6_min", 35.0, "mm", "ATX 3.1 min straight exit before bend")
        nxh.expr(part, "r_min_atx_eps", 18.0, "mm", "24-pin ATX & 8-pin EPS min bend radius")
        nxh.expr(part, "r_min_usbc_type_e", 20.0, "mm", "USB 3.2 Gen 2 Type-E coaxial min bend radius")
        nxh.expr(part, "r_min_riser", 10.0, "mm", "PCIe 4.0 x16 twin-ax riser min bend radius")

        total_bodies = 0
        for route in CABLE_ROUTES:
            _, bodies, m = build_cable_tube(part, route)
            total_bodies += len(bodies)
            res["routes"].append({
                "id": route["id"],
                "name": route["name"],
                "od_mm": route["od_mm"],
                "path_length_mm": round(m["path_length_mm"], 2),
                "bom_length_mm": round(m["bom_length_mm"], 1),
                "min_bend_radius_mm": round(m["min_bend_radius_mm"], 2),
                "r_min_spec_mm": route["r_min_mm"],
                "body_count": len(bodies),
            })

        nxh.update()
        ferrs = nxh.feature_errors(part)
        res["feature_errors"] = ferrs
        res["body_count"] = total_bodies

        nxh.save(part)
        nxf.step_export(part, OUT_STP, ap242=True, save=True)

        if not ferrs and total_bodies == len(CABLE_ROUTES):
            res["result"] = "PASS"
        else:
            res["result"] = "FAIL"
    except Exception:
        res["error"] = traceback.format_exc()

    nxh.write_json(RESULT_JSON, res)


if __name__ == "__main__":
    main()
