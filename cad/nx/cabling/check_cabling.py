#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1) — Automated 3D Cable Clearance & Bend-Radius Verification (Issue #11)

Builds exact OCP B-Rep swept tube solids for every cable in `cable_routes.py` (or loads
the NX-exported `SRN-S1-ASM-011_cabling.stp` when `--from-step` is passed) and verifies:
  1. Every cable satisfies R_min_actual >= R_min_spec (0 bend-radius violations).
  2. 12V-2x6 (CBL-04) satisfies >= 35.0 mm straight exit along the +45 deg connector axis.
  3. 0 interference (distance > 0.0 mm) between ANY cable and:
     - Rear & Front 140 mm fans (ENV-07_FAN_REAR, ENV-07_FAN_FRONT)
     - Alphacool ST30 280 radiator (ENV-06_RAD_ST30)
     - All 6 EPDM coolant hoses in SRN-S1-ASM-000_skeleton.stp
     - Hazne distro/reservoir & Sütun CPU block & 2.5" SSD (ENV-12b)

Writes JSON report to `_work/cabling/clearance_report.json`.
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from OCP.BRepBuilderAPI import (
    BRepBuilderAPI_MakeEdge,
    BRepBuilderAPI_MakeFace,
    BRepBuilderAPI_MakeWire,
    BRepBuilderAPI_Transform,
)
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
from OCP.GC import GC_MakeArcOfCircle
from OCP.gp import gp_Ax2, gp_Circ, gp_Dir, gp_Pnt, gp_Trsf
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cable_routes import CABLE_ROUTES, route_metrics

REPO = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3]
ENV_DIR = REPO / "ref" / "envelopes"
SKEL_STP = REPO / "cad" / "nx" / "asm" / "SRN-S1-ASM-000_skeleton.stp"
OUT_JSON = REPO / "_work" / "cabling" / "clearance_report.json"

R_IDENT     = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
R_BOARD_GPU = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
R_PSU       = np.array([[0.0, 0.0, 1.0], [-1.0, 0.0, 0.0], [0.0, -1.0, 0.0]])
R_RAD       = np.array([[0.0, 0.0, -1.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0]])
R_FAN       = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
R_DDC       = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])

KEEPOUT_ENVS = [
    ("ENV-06_RAD_ST30",   "ENV-06_rad_st30_280.stp",   (-45.07, 162.0,  96.0), R_RAD),
    ("ENV-07_FAN_REAR",   "ENV-07_fan_140x25.stp",     (-100.07, 87.5,  96.0), R_FAN),
    ("ENV-07_FAN_FRONT",  "ENV-07_fan_140x25.stp",     (-100.07, 227.5, 96.0), R_FAN),
    ("ENV-12b_DRIVE_2P5", "ENV-12b_drive_2p5.stp",     (4.0,    185.0,  2.0),  R_IDENT),
]


def load_transformed_step(path: Path, origin, R):
    reader = STEPControl_Reader()
    if reader.ReadFile(str(path)) != IFSelect_RetDone:
        raise RuntimeError(f"Failed to read {path}")
    reader.TransferRoots()
    shape = reader.OneShape()
    t = gp_Trsf()
    t.SetValues(
        float(R[0, 0]), float(R[0, 1]), float(R[0, 2]), float(origin[0]),
        float(R[1, 0]), float(R[1, 1]), float(R[1, 2]), float(origin[1]),
        float(R[2, 0]), float(R[2, 1]), float(R[2, 2]), float(origin[2]),
    )
    return BRepBuilderAPI_Transform(shape, t, True).Shape()


def load_skeleton_keepouts(skel_path: Path):
    """Extract Hazne (Solid 1), Sütun (Solid 2), and all 6 Hoses (Solids 3..16) from skeleton STEP."""
    reader = STEPControl_Reader()
    if reader.ReadFile(str(skel_path)) != IFSelect_RetDone:
        raise RuntimeError(f"Failed to read {skel_path}")
    reader.TransferRoots()
    shape = reader.OneShape()

    solids = []
    exp = TopExp_Explorer(shape, TopAbs_SOLID)
    while exp.More():
        solids.append(exp.Current())
        exp.Next()

    keepouts = []
    if len(solids) >= 3:
        keepouts.append(("SKEL_HAZNE", solids[1]))
        keepouts.append(("SKEL_SUTUN", solids[2]))
    for idx in range(3, len(solids)):
        keepouts.append((f"SKEL_HOSE_SEG_{idx - 2:02d}", solids[idx]))
    return keepouts


def build_cable_pipe_shape(segs, od_mm: float):
    """Sweep a circular cross-section of diameter od_mm along the G1 Line+Arc path."""
    wb = BRepBuilderAPI_MakeWire()
    for s in segs:
        if s["type"] == "line":
            p0 = gp_Pnt(*s["p0"])
            p1 = gp_Pnt(*s["p1"])
            edge = BRepBuilderAPI_MakeEdge(p0, p1).Edge()
            wb.Add(edge)
        elif s["type"] == "arc":
            p0 = gp_Pnt(*s["p0"])
            pm = gp_Pnt(*s["p_mid"])
            p1 = gp_Pnt(*s["p1"])
            arc = GC_MakeArcOfCircle(p0, pm, p1).Value()
            edge = BRepBuilderAPI_MakeEdge(arc).Edge()
            wb.Add(edge)
    wire = wb.Wire()

    # Initial tangent direction for profile circle
    s0 = segs[0]
    p0 = s0["p0"]
    p1 = s0["p1"] if s0["type"] == "line" else s0["p_mid"]
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    norm = math.sqrt(dx * dx + dy * dy + dz * dz)
    ax = gp_Ax2(gp_Pnt(*p0), gp_Dir(dx / norm, dy / norm, dz / norm))
    circ = gp_Circ(ax, od_mm / 2.0)
    prof_wire = BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(circ).Edge()).Wire()
    prof_face = BRepBuilderAPI_MakeFace(prof_wire).Face()

    pipe = BRepOffsetAPI_MakePipe(wire, prof_face)
    pipe.Build()
    return pipe.Shape()


def min_dist_mm(shape_a, shape_b) -> float:
    ex = BRepExtrema_DistShapeShape(shape_a, shape_b)
    ex.Perform()
    if not ex.IsDone():
        return -1.0
    return float(ex.Value())


def main() -> int:
    keepouts = []
    for name, fname, orig, R in KEEPOUT_ENVS:
        keepouts.append((name, load_transformed_step(ENV_DIR / fname, orig, R)))
    keepouts.extend(load_skeleton_keepouts(SKEL_STP))

    report = {"routes": [], "all_pass": True}
    print(f"Loaded {len(keepouts)} keep-out solids (Fans, Rad, SSD, Hazne, Sütun, Hoses).\n")
    print(f"{'ID':7s} {'Name':22s} | {'Path':>6s} | {'BOM':>5s} | {'R_act/min':>11s} | "
          f"{'MinFan':>7s} | {'MinRad':>7s} | {'MinHose':>7s} | {'MinOth':>7s} | Status")
    print("-" * 108)

    for r in CABLE_ROUTES:
        m = route_metrics(r)
        pipe_shape = build_cable_pipe_shape(m["segments"], r["od_mm"])

        dists = {}
        for kname, kshape in keepouts:
            dists[kname] = min_dist_mm(pipe_shape, kshape)

        min_fan = min(dists["ENV-07_FAN_REAR"], dists["ENV-07_FAN_FRONT"])
        min_rad = dists["ENV-06_RAD_ST30"]
        hose_keys = [k for k in dists if k.startswith("SKEL_HOSE_")]
        min_hose = min(dists[k] for k in hose_keys)
        other_keys = ["ENV-12b_DRIVE_2P5", "SKEL_HAZNE", "SKEL_SUTUN"]
        min_other = min(dists[k] for k in other_keys)

        ok_r = m["min_bend_radius_mm"] >= r["r_min_mm"] - 1e-3
        ok_s = True
        if "straight_exit_check" in r:
            ok_s = m["first_straight_mm"] >= r["straight_exit_check"]["min_straight_mm"]
        # Note: CBL-06A/B exit directly from the fan frame bottom face (Z=24 vs Z=26 -> 2 mm clearance),
        # so ALL cables must have > 0.0 mm clearance to fans, rad, hoses, and rigid keepouts!
        ok_clr = (min_fan > 0.0) and (min_rad > 0.0) and (min_hose > 0.0) and (min_other > 0.0)
        passed = ok_r and ok_s and ok_clr
        if not passed:
            report["all_pass"] = False

        status = "PASS" if passed else "FAIL"
        print(f"{r['id']:7s} {r['name']:22s} | {m['path_length_mm']:6.1f} | {m['bom_length_mm']:5.0f} | "
              f"{m['min_bend_radius_mm']:5.1f}/{r['r_min_mm']:4.1f} | "
              f"{min_fan:6.2f}  | {min_rad:6.2f}  | {min_hose:6.2f}  | {min_other:6.2f}  | {status}")

        if not ok_clr:
            worst = sorted(dists.items(), key=lambda kv: kv[1])[:3]
            print(f"    -> Closest keep-outs: {[(k, round(v, 3)) for k, v in worst]}")

        report["routes"].append({
            "id": r["id"],
            "name": r["name"],
            "path_length_mm": round(m["path_length_mm"], 2),
            "bom_length_mm": round(m["bom_length_mm"], 1),
            "min_bend_radius_mm": round(m["min_bend_radius_mm"], 2),
            "r_min_spec_mm": r["r_min_mm"],
            "first_straight_mm": round(m["first_straight_mm"], 2),
            "min_clearance_fan_mm": round(min_fan, 3),
            "min_clearance_rad_mm": round(min_rad, 3),
            "min_clearance_hose_mm": round(min_hose, 3),
            "min_clearance_other_mm": round(min_other, 3),
            "pass": passed,
        })

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\nOVERALL CLEARANCE & BEND-RADIUS CHECK:", "PASS (0 interferences)" if report["all_pass"] else "FAIL")
    print(f"Report saved to: {OUT_JSON}")
    return 0 if report["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
