#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1) — 3D Cable Routing Overlay Render (Issue #11)

Renders `docs/img/cabling_routes.png` showing all 11 colour-coded cable paths
inside the wireframe SARNIÇ S1 case with ghosted envelopes & hoses (Isometric +
Chamber A + Chamber B views) using PyVista + OCP.

Run with:
  C:\\Users\\marya\\.venvs\\cadgenbench\\Scripts\\python.exe cad\\nx\\cabling\\render_cabling.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pyvista as pv
from OCP.BRep import BRep_Tool
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cable_routes import CABLE_ROUTES, route_metrics
from check_cabling import build_cable_pipe_shape

REPO = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[3]
ENV_DIR = REPO / "ref" / "envelopes"
SKEL_STP = REPO / "cad" / "nx" / "asm" / "SRN-S1-ASM-000_skeleton.stp"
OUT_PNG = REPO / "docs" / "img" / "cabling_routes.png"

R_IDENT     = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
R_BOARD_GPU = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
R_PSU       = np.array([[0.0, 0.0, 1.0], [-1.0, 0.0, 0.0], [0.0, -1.0, 0.0]])
R_RAD       = np.array([[0.0, 0.0, -1.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0]])
R_FAN       = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
R_DDC       = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])
R_C14       = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])
R_FRONT_IO  = np.array([[-1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]])

GHOST_ENVS = [
    ("ENV-01_mini_itx_board.stp",      (7.10,   0.0,    18.0),  R_BOARD_GPU, "#64748b", 0.14),
    ("ENV-03_sfx_l_psu.stp",           (4.75,   303.0,  208.0), R_PSU,       "#475569", 0.14),
    ("ENV-04_gpu_5070fe_kemer.stp",    (-19.87, 0.0,    18.0),  R_BOARD_GPU, "#94a3b8", 0.14),
    ("ENV-06_rad_st30_280.stp",        (-45.07, 162.0,  96.0),  R_RAD,       "#b87333", 0.16),
    ("ENV-07_fan_140x25.stp",          (-100.07, 87.5,  96.0),  R_FAN,       "#334155", 0.12),
    ("ENV-07_fan_140x25.stp",          (-100.07, 227.5, 96.0),  R_FAN,       "#334155", 0.12),
    ("ENV-08_ddc_pump.stp",            (37.0,   344.0,  55.0),  R_DDC,       "#94a3b8", 0.18),
    ("ENV-10_iec_c14_inlet.stp",       (40.0,   0.0,    211.0), R_C14,       "#475569", 0.35),
    ("ENV-11a_vandal_switch_16mm.stp", (-78.0,  376.0,  205.0), R_FRONT_IO,  "#64748b", 0.35),
    ("ENV-11b_panel_usbc.stp",         (-56.0,  376.0,  205.0), R_FRONT_IO,  "#64748b", 0.35),
    ("ENV-12b_drive_2p5.stp",          (4.0,    185.0,  2.0),   R_IDENT,     "#64748b", 0.16),
]


def shape_to_pv(shape, origin=(0, 0, 0), rmat=None, deflection=0.6):
    BRepMesh_IncrementalMesh(shape, deflection, False, 0.5, True)
    verts, faces = [], []
    v_offset = 0
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    while exp.More():
        face = TopoDS.Face_s(exp.Current())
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
                faces.extend([3, v_offset + n1 - 1, v_offset + n2 - 1, v_offset + n3 - 1])
            v_offset += n_nodes
        exp.Next()
    if not verts:
        return None
    v = np.array(verts, dtype=np.float64)
    if rmat is not None:
        v = (v @ rmat.T) + np.array(origin, dtype=np.float64)
    return pv.PolyData(v, np.array(faces, dtype=np.int64))


def load_step_pv(stp_path: Path, origin=(0, 0, 0), rmat=None, deflection=0.8):
    reader = STEPControl_Reader()
    if reader.ReadFile(str(stp_path)) != IFSelect_RetDone:
        raise RuntimeError(f"Cannot read {stp_path}")
    reader.TransferRoots()
    return shape_to_pv(reader.OneShape(), origin=origin, rmat=rmat, deflection=deflection)


def main():
    pv.OFF_SCREEN = True
    ghosts = []

    skel_m = load_step_pv(SKEL_STP, deflection=1.0)
    if skel_m is not None:
        ghosts.append((skel_m, "#00b4d8", 0.14))

    for fname, orig, rmat, col, opa in GHOST_ENVS:
        m = load_step_pv(ENV_DIR / fname, origin=orig, rmat=rmat, deflection=1.0)
        if m is not None:
            ghosts.append((m, col, opa))

    cables = []
    for r in CABLE_ROUTES:
        m = route_metrics(r)
        pipe = build_cable_pipe_shape(m["segments"], r["od_mm"])
        mesh = shape_to_pv(pipe, deflection=0.45)
        if mesh is not None:
            cables.append((mesh, r["color"], f"{r['id']} {r['name'].split('_', 1)[1]}"))

    outer_box = pv.Box(bounds=(-107.25, 76.25, -1.5, 377.5, -1.5, 233.5))

    def populate(pl, show_legend=False):
        for m, col, opa in ghosts:
            pl.add_mesh(m, color=col, opacity=opa, smooth_shading=False, show_edges=False)
        for m, col, lbl in cables:
            pl.add_mesh(m, color=col, opacity=0.98, smooth_shading=True, show_edges=False, label=lbl)
        pl.add_mesh(outer_box, style="wireframe", color="#1e293b", line_width=1.8, opacity=0.75)
        pl.add_axes(line_width=2)
        if show_legend:
            pl.add_legend(
                bcolor=(1.0, 1.0, 1.0),
                border=True,
                size=(0.24, 0.34),
                loc="lower right",
                face="circle",
            )

    # 3-panel layout: Large Isometric on left + Chamber A & Chamber B ortho on right
    pl = pv.Plotter(shape="1|2", off_screen=True, window_size=(1920, 1100))
    pl.set_background("white")

    # Panel 0: Isometric Overview
    pl.subplot(0)
    populate(pl, show_legend=True)
    pl.camera_position = [(380, -340, 310), (-10, 188, 116), (0, 0, 1)]
    pl.add_text(
        "SARNIÇ S1 (SRN-S1-ASM-011) — 3D Cable Routing Overlay\n"
        "11 Routes | All R >= R_min | 12V-2x6 Straight = 35.7 mm (>=35 mm)\n"
        "0 Interference vs. Fans (ENV-07), Rad (ENV-06), & 6 EPDM Hoses",
        position="upper_left",
        font_size=11,
        color="black",
    )

    # Panel 1: Chamber A (+X looking -X)
    pl.subplot(1)
    populate(pl, show_legend=False)
    pl.camera_position = [(680, 188, 116), (-10, 188, 116), (0, 0, 1)]
    pl.enable_parallel_projection()
    pl.camera.parallel_scale = 175
    pl.add_text("Chamber A (+X): AC Mains, 24-pin, EPS 8-pin, DDC, Spine Channels", font_size=10, color="black")

    # Panel 2: Chamber B (-X looking +X)
    pl.subplot(2)
    populate(pl, show_legend=False)
    pl.camera_position = [(-680, 188, 116), (-10, 188, 116), (0, 0, 1)]
    pl.enable_parallel_projection()
    pl.camera.parallel_scale = 175
    pl.add_text("Chamber B (-X): 12V-2x6 (+45°), Fan PWM (Z=14), Front I/O (Z=192..205)", font_size=10, color="black")

    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    pl.screenshot(str(OUT_PNG))
    pl.close()
    print(f"Rendered {len(cables)} cables + {len(ghosts)} ghost solids -> {OUT_PNG}")


if __name__ == "__main__":
    main()
