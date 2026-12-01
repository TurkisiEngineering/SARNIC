#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1) — Sütun CPU Water Block OCP Verification & PyVista Renders (#8)

Verifies all 4 part AP242 STEPs + assembly STEP independently in OCP and renders:
  - docs/img/sutun_iso.png       (Assembled isometric + semi-transparent top cutaway)
  - docs/img/sutun_exploded.png  (Exploded stack: 2x ENV-09b + Top + Copper Base + AM5 & LGA1851 brackets)

Run with:
  C:\\Users\\marya\\.venvs\\cadgenbench\\Scripts\\python.exe cad/nx/sutun/render_sutun.py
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

REPO = sys.argv[1] if len(sys.argv) > 1 else r"D:\NX_MCP_WORKSPACE\sarnic_wt\issue-8-sutun"
SUTUN_DIR = os.path.join(REPO, "cad", "nx", "sutun")
ENV_DIR = os.path.join(REPO, "ref", "envelopes")
IMG_DIR = os.path.join(REPO, "docs", "img")
WORK_DIR = os.path.join(REPO, "_work", "sutun")
os.makedirs(IMG_DIR, exist_ok=True)
os.makedirs(WORK_DIR, exist_ok=True)

R_IDENT = np.eye(3)
R_ROT_PLUS_Y = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
R_ROT_MINUS_Y = np.array([[0.0, 1.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])


def inspect_and_mesh(stp_path, origin=(0.0, 0.0, 0.0), rmat=None, deflection=0.15):
    reader = STEPControl_Reader()
    if reader.ReadFile(stp_path) != IFSelect_RetDone:
        raise RuntimeError(f"Failed to read STEP: {stp_path}")
    reader.TransferRoots()
    shape = reader.OneShape()

    # Count solids
    solids = 0
    exp_s = TopExp_Explorer(shape, TopAbs_SOLID)
    while exp_s.More():
        solids += 1
        exp_s.Next()

    # Exact bounding box
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box, True, False)
    xmin, ymin, zmin, xmax, ymax, zmax = box.Get()

    # Volume
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    vol = props.Mass()

    # Triangulate for PyVista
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
        ("SUTUN-001", "SRN-S1-SUTUN-001_copper_base.stp"),
        ("SUTUN-002", "SRN-S1-SUTUN-002_top_housing.stp"),
        ("SUTUN-003", "SRN-S1-SUTUN-003_bracket_am5.stp"),
        ("SUTUN-004", "SRN-S1-SUTUN-004_bracket_lga1851.stp"),
        ("SUTUN-000", "SRN-S1-SUTUN-000_assembly.stp"),
    ]

    ocp_report = {}
    meshes = {}
    print("OCP Independent AP242 STEP Verification:")
    for key, fname in parts:
        info, mesh = inspect_and_mesh(os.path.join(SUTUN_DIR, fname))
        ocp_report[key] = info
        meshes[key] = mesh
        print(f"  {key:10s} | solids={info['solids']} | size={info['size']} mm | vol={info['volume_mm3']:.2f} mm^3")

    with open(os.path.join(WORK_DIR, "ocp_verify.json"), "w", encoding="utf-8") as fh:
        json.dump(ocp_report, fh, indent=2)

    # Load ENV-09b rotary 90° fittings for assembled & exploded context
    _, fit_in_asm = inspect_and_mesh(os.path.join(ENV_DIR, "ENV-09b_g14_rotary90.stp"),
                                     origin=(-8.0, 0.0, 22.0), rmat=R_ROT_PLUS_Y, deflection=0.2)
    _, fit_out_asm = inspect_and_mesh(os.path.join(ENV_DIR, "ENV-09b_g14_rotary90.stp"),
                                      origin=(18.0, 0.0, 22.0), rmat=R_ROT_MINUS_Y, deflection=0.2)

    # 1. Isometric view (2-panel: opaque assembled + translucent top cutaway revealing microfins & jet plenum)
    pl = pv.Plotter(shape=(1, 2), off_screen=True, window_size=(1800, 900))
    pl.set_background("white")

    # Left: Assembled with AM5 bracket + 2x ENV-09b rotary 90°
    pl.subplot(0, 0)
    pl.add_mesh(meshes["SUTUN-001"], color="#c87533", metallic=0.6, roughness=0.35, show_edges=True, edge_color="#4a2511", line_width=0.3)
    pl.add_mesh(meshes["SUTUN-002"], color="#2b2d42", roughness=0.5, show_edges=True, edge_color="#111111", line_width=0.35)
    pl.add_mesh(meshes["SUTUN-003"], color="#adb5bd", metallic=0.7, roughness=0.3, show_edges=True, edge_color="#343a40", line_width=0.4)
    pl.add_mesh(fit_in_asm, color="#d4af37", opacity=0.85, show_edges=True, edge_color="#5c4813", line_width=0.3)
    pl.add_mesh(fit_out_asm, color="#d4af37", opacity=0.85, show_edges=True, edge_color="#5c4813", line_width=0.3)
    pl.camera_position = [(145, -145, 115), (0, 0, 20), (0, 0, 1)]
    pl.add_axes(line_width=2)
    pl.add_text("SRN-S1-SUTUN-000 Assembled (AM5 + 2x ENV-09b)\n"
                "60 x 60 x 22.0 mm | G1/4 Pitch 26.0 mm (3.9 mm gap)",
                position="upper_left", font_size=11, color="black")

    # Right: Translucent POM-C / PMMA top revealing 47 C11000 microfins & internal jet slot
    pl.subplot(0, 1)
    pl.add_mesh(meshes["SUTUN-001"], color="#c87533", metallic=0.6, roughness=0.35, show_edges=True, edge_color="#4a2511", line_width=0.35)
    pl.add_mesh(meshes["SUTUN-002"], color="#4cc9f0", opacity=0.32, show_edges=True, edge_color="#1d3557", line_width=0.4)
    pl.add_mesh(meshes["SUTUN-003"], color="#adb5bd", metallic=0.7, roughness=0.3, show_edges=True, edge_color="#343a40", line_width=0.4)
    pl.camera_position = [(105, -105, 85), (0, 0, 10), (0, 0, 1)]
    pl.add_axes(line_width=2)
    pl.add_text("Internal Flow Cutaway (Cast PMMA / POM-C Top)\n"
                "47 Microfins (0.40 mm slot / 0.80 mm pitch / 2.5 mm H)\n"
                "1.2 x 32 mm Center Jet Slot | dP = 1.77 kPa @ 2.0 L/min",
                position="upper_left", font_size=11, color="black")

    iso_path = os.path.join(IMG_DIR, "sutun_iso.png")
    pl.screenshot(iso_path)
    pl.close()

    # 2. Exploded assembly view (all 4 custom parts + 2x ENV-09b)
    pl2 = pv.Plotter(off_screen=True, window_size=(1600, 1050))
    pl2.set_background("white")

    m_base = meshes["SUTUN-001"].copy()
    m_top = meshes["SUTUN-002"].copy().translate((0.0, 0.0, 26.0))
    m_am5 = meshes["SUTUN-003"].copy().translate((0.0, 0.0, -22.0))
    m_lga = meshes["SUTUN-004"].copy().translate((105.0, 0.0, -22.0))
    m_fin = fit_in_asm.copy().translate((0.0, 0.0, 44.0))
    m_fout = fit_out_asm.copy().translate((0.0, 0.0, 44.0))

    pl2.add_mesh(m_base, color="#c87533", metallic=0.6, roughness=0.35, show_edges=True, edge_color="#4a2511", line_width=0.35)
    pl2.add_mesh(m_top, color="#2b2d42", roughness=0.5, show_edges=True, edge_color="#111111", line_width=0.4)
    pl2.add_mesh(m_am5, color="#adb5bd", metallic=0.7, roughness=0.3, show_edges=True, edge_color="#343a40", line_width=0.4)
    pl2.add_mesh(m_lga, color="#8d99ae", metallic=0.7, roughness=0.3, show_edges=True, edge_color="#2b2d42", line_width=0.4)
    pl2.add_mesh(m_fin, color="#d4af37", opacity=0.88, show_edges=True, edge_color="#5c4813", line_width=0.35)
    pl2.add_mesh(m_fout, color="#d4af37", opacity=0.88, show_edges=True, edge_color="#5c4813", line_width=0.35)

    # Dashed explosion guide lines along the 4x M3 bolt axes
    for sx in (-25.0, 25.0):
        for sy in (-25.0, 25.0):
            line = pv.Line((sx, sy, -20.0), (sx, sy, 48.0))
            pl2.add_mesh(line, color="#e63946", line_width=1.2, opacity=0.55)

    pl2.camera_position = [(275, -310, 185), (42, 0, 20), (0, 0, 1)]
    pl2.add_axes(line_width=2)
    pl2.add_text("SARNIÇ S1 — Sütun CPU Water Block (Exploded View)\n"
                 "Top: 2x ENV-09b G1/4 Rotary 90° | SUTUN-002 POM-C Top (15.5 mm)\n"
                 "Mid: SUTUN-001 C11000 Copper Base (6.5 mm, 47 Microfins, EPDM O-Ring Groove)\n"
                 "Bot-Left: SUTUN-003 AM5 Bracket (90x54 mm) | Bot-Right: SUTUN-004 LGA1851 Bracket (78x78 mm)",
                 position="upper_left", font_size=11, color="black")

    exp_path = os.path.join(IMG_DIR, "sutun_exploded.png")
    pl2.screenshot(exp_path)
    pl2.close()
    print(f"Rendered:\n  {iso_path}\n  {exp_path}")


if __name__ == "__main__":
    main()
