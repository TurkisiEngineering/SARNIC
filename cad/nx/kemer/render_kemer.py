#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1) — Kemer RTX 5070 FE Water Block OCP Verification & PyVista Renders (#10)

Verifies all 4 part AP242 STEPs + assembly STEP independently in OCP and renders:
  - docs/img/kemer_iso.png       (2-panel: Assembled 1-slot card + Translucent PMMA cutaway revealing
                                  GB205 microfins, GDDR7/VRM channels, O-ring groove & G1/4 terminal)
  - docs/img/kemer_exploded.png  (Exploded 1-slot stack: AL5052 Backplate + Mock PCB + C11000 Coldplate +
                                  PMMA Top Housing w/ G1/4 Terminal + 304SS 1-slot Bracket + 2x ENV-09a)

Run with:
  C:\\Users\\marya\\.venvs\\cadgenbench\\Scripts\\python.exe cad/nx/kemer/render_kemer.py
"""
import json
import os
import sys
import numpy as np
import pyvista as pv
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID, TopAbs_FACE
from OCP.TopoDS import TopoDS
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps

REPO = sys.argv[1] if len(sys.argv) > 1 else r"D:\NX_MCP_WORKSPACE\sarnic_wt\issue-10-kemer"
KEMER_DIR = os.path.join(REPO, "cad", "nx", "kemer")
ENV_DIR = os.path.join(REPO, "ref", "envelopes")
IMG_DIR = os.path.join(REPO, "docs", "img")
WORK_DIR = os.path.join(REPO, "_work", "kemer")
os.makedirs(IMG_DIR, exist_ok=True)
os.makedirs(WORK_DIR, exist_ok=True)

# Fitting orientation: ENV-09a local +Z points along +X_card (front-facing axial G1/4 port)
# ex=-Z, ey=+Y, ez=+X (det = +1)
R_FIT_X = np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]])


def inspect_and_mesh(stp_path, origin=(0.0, 0.0, 0.0), rmat=None, deflection=0.18):
    reader = STEPControl_Reader()
    if reader.ReadFile(stp_path) != IFSelect_RetDone:
        raise RuntimeError(f"Failed to read STEP: {stp_path}")
    reader.TransferRoots()
    shape = reader.OneShape()

    solids = 0
    exp_s = TopExp_Explorer(shape, TopAbs_SOLID)
    while exp_s.More():
        solids += 1
        exp_s.Next()

    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box, True, False)
    xmin, ymin, zmin, xmax, ymax, zmax = box.Get()

    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    vol = props.Mass()

    BRepMesh_IncrementalMesh(shape, deflection, False, 0.3, True)
    verts, faces = [], []
    v_off = 0
    exp_f = TopExp_Explorer(shape, TopAbs_FACE)
    while exp_f.More():
        face = TopoDS.Face_s(exp_f.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        if tri is not None:
            trsf = loc.Transformation()
            n_nodes = tri.NbNodes()
            for i in range(1, n_nodes + 1):
                p = tri.Node(i).Transformed(trsf)
                verts.append((p.X(), p.Y(), p.Z()))
            n_tris = tri.NbTriangles()
            for i in range(1, n_tris + 1):
                n1, n2, n3 = tri.Triangle(i).Get()
                faces.extend([3, v_off + n1 - 1, v_off + n2 - 1, v_off + n3 - 1])
            v_off += n_nodes
        exp_f.Next()

    v = np.array(verts, dtype=np.float64)
    if rmat is not None:
        v = (v @ rmat.T) + np.array(origin, dtype=np.float64)
    else:
        v = v + np.array(origin, dtype=np.float64)
    mesh = pv.PolyData(v, np.array(faces, dtype=np.int64))

    info = {
        "file": os.path.basename(stp_path),
        "solids": solids,
        "bbox": [round(x, 3) for x in (xmin, ymin, zmin, xmax, ymax, zmax)],
        "size": [round(xmax - xmin, 3), round(ymax - ymin, 3), round(zmax - zmin, 3)],
        "volume_mm3": round(vol, 2),
    }
    return info, mesh


def main():
    pv.OFF_SCREEN = True
    parts = [
        ("KEMER-001", "SRN-S1-KEMER-001_copper_coldplate.stp"),
        ("KEMER-002", "SRN-S1-KEMER-002_top_housing.stp"),
        ("KEMER-003", "SRN-S1-KEMER-003_backplate.stp"),
        ("KEMER-004", "SRN-S1-KEMER-004_bracket_1slot.stp"),
        ("KEMER-000", "SRN-S1-KEMER-000_assembly.stp"),
    ]

    ocp_report = {}
    meshes = {}
    print("OCP Independent AP242 STEP Verification (Kemer v0.1):")
    for key, fname in parts:
        info, mesh = inspect_and_mesh(os.path.join(KEMER_DIR, fname))
        ocp_report[key] = info
        meshes[key] = mesh
        print(f"  {key:10s} | solids={info['solids']} | size={info['size']} mm | vol={info['volume_mm3']:.2f} mm^3")

    with open(os.path.join(WORK_DIR, "ocp_verify.json"), "w", encoding="utf-8") as fh:
        json.dump(ocp_report, fh, indent=2)

    # Load 2x ENV-09a G1/4 straight fittings at front-edge axial ports (X=242, Y=38 & 80, Z=5.0)
    _, fit1 = inspect_and_mesh(os.path.join(ENV_DIR, "ENV-09a_g14_straight.stp"),
                               origin=(242.0, 38.0, 5.0), rmat=R_FIT_X, deflection=0.2)
    _, fit2 = inspect_and_mesh(os.path.join(ENV_DIR, "ENV-09a_g14_straight.stp"),
                               origin=(242.0, 80.0, 5.0), rmat=R_FIT_X, deflection=0.2)

    # Reference central PCB visual placeholder (PRELIMINARY #9 envelope: X=68..214, Y=18..108, Z=-1.57..0)
    pcb_ref = pv.Box(bounds=(68.0, 214.0, 18.0, 108.0, -1.57, 0.0))

    # =========================================================================
    # 1. Isometric View (2-panel: Assembled 1-Slot + Translucent PMMA Cutaway)
    # =========================================================================
    pl = pv.Plotter(shape=(1, 2), off_screen=True, window_size=(1920, 920))
    pl.set_background("white")

    # Left: Assembled 1-slot Kemer block + 2x G1/4 fittings
    pl.subplot(0, 0)
    pl.add_mesh(meshes["KEMER-001"], color="#c87533", metallic=0.6, roughness=0.35, show_edges=True, edge_color="#4a2511", line_width=0.25)
    pl.add_mesh(meshes["KEMER-002"], color="#2b2d42", roughness=0.45, show_edges=True, edge_color="#111111", line_width=0.3)
    pl.add_mesh(meshes["KEMER-003"], color="#6c757d", metallic=0.55, roughness=0.4, show_edges=True, edge_color="#212529", line_width=0.3)
    pl.add_mesh(meshes["KEMER-004"], color="#ced4da", metallic=0.75, roughness=0.25, show_edges=True, edge_color="#343a40", line_width=0.35)
    pl.add_mesh(fit1, color="#d4af37", metallic=0.7, roughness=0.3, show_edges=True, edge_color="#5c4813", line_width=0.25)
    pl.add_mesh(fit2, color="#d4af37", metallic=0.7, roughness=0.3, show_edges=True, edge_color="#5c4813", line_width=0.25)
    pl.camera_position = [(370, -270, 210), (125, 62, 5), (0, 0, 1)]
    pl.add_axes(line_width=2)
    pl.add_text("SRN-S1-KEMER-000 Assembled (v0.1 Parametric)\n"
                "1-Slot Stack: 19.57 mm PCB / 20.20 mm Terminal (<= 20.32 mm)\n"
                "Front Axial G1/4 Ports: Y=38 & 80 mm (HOSE_1 & HOSE_2)",
                position="upper_left", font_size=10, color="black")

    # Right: Translucent Cast PMMA Top Cutaway revealing 37 microfins & GDDR7/VRM channels
    pl.subplot(0, 1)
    pl.add_mesh(meshes["KEMER-001"], color="#c87533", metallic=0.6, roughness=0.35, show_edges=True, edge_color="#4a2511", line_width=0.3)
    pl.add_mesh(meshes["KEMER-002"], color="#4cc9f0", opacity=0.30, show_edges=True, edge_color="#1d3557", line_width=0.35)
    pl.add_mesh(meshes["KEMER-003"], color="#6c757d", opacity=0.55, show_edges=True, edge_color="#212529", line_width=0.25)
    pl.add_mesh(meshes["KEMER-004"], color="#ced4da", metallic=0.75, roughness=0.25, show_edges=True, edge_color="#343a40", line_width=0.35)
    pl.camera_position = [(275, -165, 185), (145, 62, 6), (0, 0, 1)]
    pl.add_axes(line_width=2)
    pl.add_text("Internal Flow Cutaway (Cast PMMA / POM-C Top)\n"
                "37 GB205 Microfins (0.40/0.80 mm, 2.5 mm H) + 2x 10x4 mm GDDR7/VRM\n"
                "dP = 1.602 kPa @ 2.0 L/min (<= 2.20 kPa #5 Budget) | PENDING #9",
                position="upper_left", font_size=10, color="black")

    iso_path = os.path.join(IMG_DIR, "kemer_iso.png")
    pl.screenshot(iso_path)
    pl.close()

    # =========================================================================
    # 2. Exploded Assembly View
    # =========================================================================
    pl2 = pv.Plotter(off_screen=True, window_size=(1680, 1050))
    pl2.set_background("white")

    m_bp = meshes["KEMER-003"].copy().translate((0.0, 0.0, -45.0))
    m_pcb = pcb_ref.copy().translate((0.0, 0.0, -20.0))
    m_cp = meshes["KEMER-001"].copy().translate((0.0, 0.0, 10.0))
    m_top = meshes["KEMER-002"].copy().translate((0.0, 0.0, 50.0))
    m_brk = meshes["KEMER-004"].copy().translate((-30.0, 0.0, 10.0))
    m_f1 = fit1.copy().translate((28.0, 0.0, 50.0))
    m_f2 = fit2.copy().translate((28.0, 0.0, 50.0))

    pl2.add_mesh(m_bp, color="#6c757d", metallic=0.55, roughness=0.4, show_edges=True, edge_color="#212529", line_width=0.35)
    pl2.add_mesh(m_pcb, color="#1b4332", opacity=0.80, show_edges=True, edge_color="#081c15", line_width=0.4)
    pl2.add_mesh(m_cp, color="#c87533", metallic=0.6, roughness=0.35, show_edges=True, edge_color="#4a2511", line_width=0.35)
    pl2.add_mesh(m_top, color="#4cc9f0", opacity=0.42, show_edges=True, edge_color="#1d3557", line_width=0.4)
    pl2.add_mesh(m_brk, color="#ced4da", metallic=0.75, roughness=0.25, show_edges=True, edge_color="#343a40", line_width=0.4)
    pl2.add_mesh(m_f1, color="#d4af37", metallic=0.7, roughness=0.3, show_edges=True, edge_color="#5c4813", line_width=0.3)
    pl2.add_mesh(m_f2, color="#d4af37", metallic=0.7, roughness=0.3, show_edges=True, edge_color="#5c4813", line_width=0.3)

    pl2.camera_position = [(350, -250, 175), (120, 62, 10), (0, 0, 1)]
    pl2.add_axes(line_width=2)
    pl2.add_text("SRN-S1-KEMER-000 Exploded Stack (v0.1 — Pending Physical #9 Teardown)\n"
                 "Top -> Bottom: PMMA Top + Front G1/4 Terminal (w/ 2x ENV-09a) | C11000 Copper Coldplate |\n"
                 "Ref Central PCB (Preliminary #9) | AL5052-H32 Dry Backplate | Left: 304SS 1-Slot I/O Bracket",
                 position="upper_left", font_size=11, color="black")

    exp_path = os.path.join(IMG_DIR, "kemer_exploded.png")
    pl2.screenshot(exp_path)
    pl2.close()
    print(f"Saved renders:\n  {iso_path}\n  {exp_path}")


if __name__ == "__main__":
    main()
