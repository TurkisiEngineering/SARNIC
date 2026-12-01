#!/usr/bin/env python3
"""
Render complete SARNIÇ S1 (SRN-S1-ASM-000) skeleton assembly:
combines SRN-S1-ASM-000_skeleton.stp (Spine, Hazne, Sütun, Hoses)
with all 11 placed ref/envelopes/ENV-xx_*.stp components at their exact
NX assembly origins & rotation matrices.
"""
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

REPO = sys.argv[1] if len(sys.argv) > 1 else r"D:\NX_MCP_WORKSPACE\sarnic_wt\issue-4-skeleton"
ENV_DIR = os.path.join(REPO, "ref", "envelopes")
STP_PATH = os.path.join(REPO, "cad", "nx", "asm", "SRN-S1-ASM-000_skeleton.stp")
IMG_DIR = os.path.join(REPO, "docs", "img")
os.makedirs(IMG_DIR, exist_ok=True)

R_IDENT     = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
R_BOARD_GPU = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
R_PSU       = np.array([[0.0, 0.0, 1.0], [-1.0, 0.0, 0.0], [0.0, -1.0, 0.0]])
R_RAD       = np.array([[0.0, 0.0, -1.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0]])
R_FAN       = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
R_DDC       = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])
R_C14       = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])
R_FRONT_IO  = np.array([[-1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]])

PLACEMENTS = [
    ("ENV-01_BOARD",      "ENV-01_mini_itx_board.stp",      (7.10,   0.0,    18.0),  R_BOARD_GPU, "#2a9d8f", 0.90),
    ("ENV-03_SFX_L_PSU",  "ENV-03_sfx_l_psu.stp",           (4.75,   303.0,  208.0), R_PSU,       "#457b9d", 0.85),
    ("ENV-04_GPU_KEMER",  "ENV-04_gpu_5070fe_kemer.stp",    (-19.87, 0.0,    18.0),  R_BOARD_GPU, "#e63946", 0.90),
    ("ENV-06_RAD_ST30",   "ENV-06_rad_st30_280.stp",        (-45.07, 162.0,  96.0),  R_RAD,       "#b87333", 0.92),
    ("ENV-07_FAN_REAR",   "ENV-07_fan_140x25.stp",          (-100.07, 87.5,  96.0),  R_FAN,       "#2b2d42", 0.72),
    ("ENV-07_FAN_FRONT",  "ENV-07_fan_140x25.stp",          (-100.07, 227.5, 96.0),  R_FAN,       "#2b2d42", 0.72),
    ("ENV-08_DDC_PUMP",   "ENV-08_ddc_pump.stp",            (37.0,   344.0,  55.0),  R_DDC,       "#ff9f1c", 0.95),
    ("ENV-10_C14_INLET",  "ENV-10_iec_c14_inlet.stp",       (40.0,   0.0,    211.0), R_C14,       "#6c757d", 0.92),
    ("ENV-11a_SWITCH",    "ENV-11a_vandal_switch_16mm.stp", (-78.0,  376.0,  205.0), R_FRONT_IO,  "#adb5bd", 0.95),
    ("ENV-11b_USBC",      "ENV-11b_panel_usbc.stp",         (-56.0,  376.0,  205.0), R_FRONT_IO,  "#adb5bd", 0.95),
    ("ENV-12b_DRIVE_2P5", "ENV-12b_drive_2p5.stp",          (4.0,    185.0,  2.0),   R_IDENT,     "#6d597a", 0.90),
]


def load_step_mesh(stp_path, origin=(0, 0, 0), rmat=None, deflection=0.8):
    reader = STEPControl_Reader()
    if reader.ReadFile(stp_path) != IFSelect_RetDone:
        raise RuntimeError(f"Cannot read {stp_path}")
    reader.TransferRoots()
    shape = reader.OneShape()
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


def main():
    pv.OFF_SCREEN = True
    scene = []

    # Skeleton control solids (Spine, Hazne, Sütun, Hoses)
    skel_m = load_step_mesh(STP_PATH)
    if skel_m is not None:
        scene.append((skel_m, "#00b4d8", 0.42))

    # All 11 placed envelopes
    for cname, fname, orig, rmat, col, opa in PLACEMENTS:
        m = load_step_mesh(os.path.join(ENV_DIR, fname), origin=orig, rmat=rmat)
        if m is not None:
            scene.append((m, col, opa))

    outer_box = pv.Box(bounds=(-107.25, 76.25, -1.5, 377.5, -1.5, 233.5))

    def populate(pl):
        for m, col, opa in scene:
            pl.add_mesh(m, color=col, opacity=opa, smooth_shading=False, show_edges=True, edge_color="#111111", line_width=0.35)
        pl.add_mesh(outer_box, style="wireframe", color="#1d3557", line_width=2.2, opacity=0.75)
        pl.add_axes(line_width=2)

    # 1. Isometric overview
    pl = pv.Plotter(off_screen=True, window_size=(1600, 1100))
    pl.set_background("white")
    populate(pl)
    pl.camera_position = [(-440, 620, 390), (-15, 188, 116), (0, 0, 1)]
    pl.add_text("SARNIÇ S1 (SRN-S1-ASM-000) — Packaging Skeleton Assembly\n"
                "183.5 × 379.0 × 235.0 mm (16.34 L) | NX Clearance: 0 Hard Clashes\n"
                "Teal=ITX | Blue=SFX-L | Red=5070FE+Kemer | Copper=ST30 280 | Orange=DDC | Cyan=Hazne/Spine",
                position="upper_left", font_size=11, color="black")
    iso_path = os.path.join(IMG_DIR, "layout_iso.png")
    pl.screenshot(iso_path)
    pl.close()

    # 2. Four orthographic views (2x2 grid) with proper parallel_scale
    pl = pv.Plotter(shape=(2, 2), off_screen=True, window_size=(1800, 1300))
    pl.set_background("white")

    # (0,0) Chamber B Side (-X looking +X)
    pl.subplot(0, 0)
    populate(pl)
    pl.camera_position = [(-700, 188, 116), (-15, 188, 116), (0, 0, 1)]
    pl.enable_parallel_projection()
    pl.camera.parallel_scale = 175
    pl.add_text("Chamber B (-X): 2×140 Fans + ST30 280 Rad + 5070 FE + Hazne", font_size=10, color="black")

    # (0,1) Chamber A Side (+X looking -X)
    pl.subplot(0, 1)
    populate(pl)
    pl.camera_position = [(700, 188, 116), (-15, 188, 116), (0, 0, 1)]
    pl.enable_parallel_projection()
    pl.camera.parallel_scale = 175
    pl.add_text("Chamber A (+X): Mini-ITX + Sütun + SFX-L PSU + DDC + Hazne", font_size=10, color="black")

    # (1,0) Rear View (-Y looking +Y)
    pl.subplot(1, 0)
    populate(pl)
    pl.camera_position = [(-15, -600, 116), (-15, 188, 116), (0, 0, 1)]
    pl.enable_parallel_projection()
    pl.camera.parallel_scale = 165
    pl.add_text("Rear View (Y=0): Chamber B (105 mm) | Spine | Chamber A (74 mm)", font_size=10, color="black")

    # (1,1) Top View (+Z looking -Z)
    pl.subplot(1, 1)
    populate(pl)
    pl.camera_position = [(-15, 188, 800), (-15, 188, 116), (1, 0, 0)]
    pl.enable_parallel_projection()
    pl.camera.parallel_scale = 175
    pl.add_text("Top View (+Z): 20 mm Rad Exhaust Plenum | Front Hazne Reservoir", font_size=10, color="black")

    views_path = os.path.join(IMG_DIR, "layout_views.png")
    pl.screenshot(views_path)
    pl.close()
    print(f"Rendered {len(scene)} assemblies/parts ->\n  {iso_path}\n  {views_path}")


if __name__ == "__main__":
    main()
