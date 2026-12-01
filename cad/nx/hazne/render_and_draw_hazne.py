#!/usr/bin/env python3
"""SARNIÇ S1 (SRN-S1) — Hazne (#7) STEP Renders & ISO A3 Manufacturing Drawing PDF.

Reads exported AP242 STEP files in cad/nx/hazne/:
  - SRN-S1-HAZNE-001_manifold_body.stp
  - SRN-S1-HAZNE-002_front_cover.stp
  - SRN-S1-HAZNE-003_assembly.stp

Produces:
  1. docs/img/hazne_iso.png       (3D shaded isometric render of HAZNE-003 assembly)
  2. docs/img/hazne_channels.png  (Front channel/O-ring map + exploded side/rear views)
  3. release/pdf/SRN-S1-HAZNE-001_drawing.pdf (ISO A3 landscape manufacturing drawing)
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("PYVISTA_OFF_SCREEN", "true")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import pyvista as pv

from OCP.STEPControl import STEPControl_Reader
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location

from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib import colors


REPO = Path(__file__).resolve().parents[3]
CAD_DIR = REPO / "cad" / "nx" / "hazne"
IMG_DIR = REPO / "docs" / "img"
PDF_DIR = REPO / "release" / "pdf"
WORK_DIR = REPO / "_work" / "hazne"
IMG_DIR.mkdir(parents=True, exist_ok=True)
PDF_DIR.mkdir(parents=True, exist_ok=True)


def step_to_pv_meshes(step_path: Path, lin_deflection: float = 0.25) -> list[pv.PolyData]:
    """Read an AP242 STEP file via OCP and return one PyVista PolyData per solid."""
    reader = STEPControl_Reader()
    status = reader.ReadFile(str(step_path))
    if status != 1:
        raise RuntimeError(f"Failed to read STEP: {step_path} (status={status})")
    reader.TransferRoots()
    shape = reader.OneShape()

    meshes: list[pv.PolyData] = []
    exp_s = TopExp_Explorer(shape, TopAbs_SOLID)
    while exp_s.More():
        solid = TopoDS.Solid_s(exp_s.Current())
        BRepMesh_IncrementalMesh(solid, lin_deflection, False, 0.3, True)
        pts = []
        faces = []
        offset = 0
        exp_f = TopExp_Explorer(solid, TopAbs_FACE)
        while exp_f.More():
            face = TopoDS.Face_s(exp_f.Current())
            loc = TopLoc_Location()
            tri = BRep_Tool.Triangulation_s(face, loc)
            if tri is not None:
                trsf = loc.Transformation()
                n_nodes = tri.NbNodes()
                for i in range(1, n_nodes + 1):
                    p = tri.Node(i).Transformed(trsf)
                    pts.append((p.X(), p.Y(), p.Z()))
                n_tris = tri.NbTriangles()
                for i in range(1, n_tris + 1):
                    t = tri.Triangle(i)
                    i1, i2, i3 = t.Get()
                    faces.append([3, offset + i1 - 1, offset + i2 - 1, offset + i3 - 1])
                offset += n_nodes
            exp_f.Next()
        if pts and faces:
            pd = pv.PolyData(np.array(pts, dtype=float), np.hstack(faces))
            meshes.append(pd)
        exp_s.Next()
    return meshes


def render_hazne_iso() -> None:
    """Render 3D isometric + rear-3/4 view of SRN-S1-HAZNE-003_assembly.stp."""
    m1 = step_to_pv_meshes(CAD_DIR / "SRN-S1-HAZNE-001_manifold_body.stp", 0.20)
    m2 = step_to_pv_meshes(CAD_DIR / "SRN-S1-HAZNE-002_front_cover.stp", 0.20)
    m_ddc = step_to_pv_meshes(REPO / "ref" / "envelopes" / "ENV-08_ddc_pump.stp", 0.25)

    # Transform DDC to its exact #4 skeleton pose: origin=(37, 344, 55), R_DDC=[[1,0,0],[0,0,-1],[0,1,0]]
    T_ddc = np.array([
        [1.0, 0.0, 0.0, 37.0],
        [0.0, 0.0, -1.0, 344.0],
        [0.0, 1.0, 0.0, 55.0],
        [0.0, 0.0, 0.0, 1.0],
    ])
    m_ddc_t = [m.transform(T_ddc, inplace=False) for m in m_ddc]

    pl = pv.Plotter(shape=(1, 2), off_screen=True, window_size=(1800, 1000))
    pl.set_background("#f6f8fa")

    # Left subplot: Front-Right Isometric (showing crystal-clear cover + milled channels + DDC behind)
    pl.subplot(0, 0)
    for m in m1:
        pl.add_mesh(m, color="#8ecae6", opacity=0.88, smooth_shading=False, show_edges=False, specular=0.4)
    for m in m2:
        pl.add_mesh(m, color="#e0f7fa", opacity=0.32, smooth_shading=False, show_edges=False, specular=0.6)
    for m in m_ddc_t:
        pl.add_mesh(m, color="#2b2d42", opacity=1.0, smooth_shading=False, show_edges=False, specular=0.3)
    pl.camera_position = [(290.0, 680.0, 260.0), (14.0, 350.0, 118.0), (0.0, 0.0, 1.0)]
    pl.reset_camera()
    pl.camera.zoom(0.95)
    pl.add_text("Front Isometric (HAZNE-001 + HAZNE-002 + ENV-08 DDC)", position="upper_left", font_size=12, color="#1b263b")

    # Right subplot: Rear-Left Isometric (showing 6x G1/4 ports + DDC direct volute mount)
    pl.subplot(0, 1)
    for m in m1:
        pl.add_mesh(m, color="#8ecae6", opacity=0.95, smooth_shading=False, show_edges=False, specular=0.4)
    for m in m2:
        pl.add_mesh(m, color="#d8f3dc", opacity=0.50, smooth_shading=False, show_edges=False, specular=0.5)
    for m in m_ddc_t:
        pl.add_mesh(m, color="#2b2d42", opacity=1.0, smooth_shading=False, show_edges=False, specular=0.3)
    pl.camera_position = [(-290.0, 50.0, 250.0), (14.0, 344.0, 118.0), (0.0, 0.0, 1.0)]
    pl.reset_camera()
    pl.camera.zoom(0.95)
    pl.add_text("Rear Isometric (6x G1/4 Loop Ports + Direct DDC Mount)", position="upper_left", font_size=12, color="#1b263b")

    out_path = IMG_DIR / "hazne_iso.png"
    pl.screenshot(str(out_path))
    pl.close()
    print(f"Saved: {out_path}")


def render_hazne_channels() -> None:
    """Render annotated 2D front channel map + exploded 3D channel view."""
    fig = plt.figure(figsize=(15, 8.5), dpi=180)
    fig.patch.set_facecolor("white")

    # Left panel: Annotated front-face channel & O-ring map (exact coordinates)
    ax = fig.add_subplot(1, 2, 1)
    ax.set_aspect("equal")
    ax.set_facecolor("#f8fafc")

    # Main slab + DDC ear outline
    main_poly = patches.Polygon(
        [(-42, 12), (48, 12), (48, 22), (70, 22), (70, 88), (48, 88), (48, 224), (-42, 224)],
        closed=True, facecolor="#dbeafe", edgecolor="#1e3a8a", linewidth=2.0, zorder=1
    )
    ax.add_patch(main_poly)

    # Top reservoir (14 mm deep)
    res_rect = patches.FancyBboxPatch(
        (-30, 162), 66, 49, boxstyle="round,pad=0,rounding_size=6",
        facecolor="#38bdf8", edgecolor="#0369a1", linewidth=1.5, alpha=0.85, zorder=2
    )
    ax.add_patch(res_rect)
    # Air-trap baffle
    baffle = patches.Rectangle((18, 174), 5, 38, facecolor="#dbeafe", edgecolor="#1e3a8a", linewidth=1.3, zorder=3)
    ax.add_patch(baffle)
    ax.text(-5, 195, "TOP RESERVOIR\n47.0 mL (Z=162..211)\nHIGHEST POINT", ha="center", va="center",
            fontsize=8.5, fontweight="bold", color="#0c4a6e", zorder=6)
    ax.annotate("Air-trap\nbaffle", xy=(20.5, 188), xytext=(4, 172),
                arrowprops=dict(arrowstyle="->", color="#0c4a6e", lw=1.0),
                fontsize=7.5, fontweight="bold", color="#0c4a6e", zorder=7)

    # Milled 10x8 mm channels
    def draw_ch(pts, color, label=None, lpos=None):
        xs = [p[0] for p in pts]
        zs = [p[1] for p in pts]
        ax.plot(xs, zs, color=color, linewidth=11.5, solid_capstyle="round", solid_joinstyle="round", alpha=0.88, zorder=2)
        ax.plot(xs, zs, color="#0f172a", linewidth=0.7, linestyle="--", zorder=4)
        if label and lpos:
            ax.text(lpos[0], lpos[1], label, fontsize=7.5, fontweight="bold", color="#0f172a",
                    ha="center", va="center", bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=color, alpha=0.9), zorder=8)

    draw_ch([(-30, 131), (-30, 162)], "#0ea5e9", "C4a\nRad->Res", (-30, 148))
    draw_ch([(32, 162), (32, 55)], "#0284c7", "C4b\nDowncomer", (32, 118))
    draw_ch([(22, 38), (-10, 38)], "#f97316", "C1: DDC->P1", (6, 38))
    draw_ch([(-10, 128), (12, 128), (12, 142)], "#a855f7", "C2: P2->P3", (1, 133))
    draw_ch([(12, 102), (-30, 102), (-30, 61)], "#10b981", "C3: P4->P5", (-8, 102))

    # Rear DDC volute dashed circle
    ddc_c = patches.Circle((37, 55), 23.0, fill=False, edgecolor="#dc2626", linestyle="--", linewidth=1.6, zorder=5)
    ax.add_patch(ddc_c)
    ax.text(53, 55, "DDC\nVolute\nØ46\n(Rear)", ha="center", va="center", fontsize=7.5, fontweight="bold", color="#991b1b", zorder=7)

    # O-ring grooves (red thin outline)
    grooves = [
        [(-33.0, 213.8), (39.5, 213.8), (39.5, 47.8), (24.5, 47.8), (24.5, 159.0),
         (-22.2, 159.0), (-22.2, 123.2), (-37.8, 123.2), (-37.8, 162.0), (-33.0, 162.0), (-33.0, 213.8)],
        [(-17.8, 120.2), (19.8, 120.2), (19.8, 149.8), (-17.8, 149.8), (-17.8, 120.2)],
        [(-37.8, 53.2), (19.8, 53.2), (19.8, 109.8), (-37.8, 109.8), (-37.8, 53.2)],
        [(-17.8, 30.2), (29.8, 30.2), (29.8, 45.2), (-17.8, 45.2), (-17.8, 30.2)],
    ]
    for g in grooves:
        ax.plot([p[0] for p in g], [p[1] for p in g], color="#e11d48", linewidth=1.6, zorder=5)

    # 6x G1/4 rear ports
    ports = [
        ("P1", -10, 38), ("P2", -10, 128), ("P3", 12, 142),
        ("P4", 12, 102), ("P5", -30, 61), ("P6", -30, 131),
    ]
    for pname, px, pz in ports:
        ax.add_patch(patches.Circle((px, pz), 5.9, facecolor="#fef08a", edgecolor="#854d0e", linewidth=1.2, zorder=6))
        ax.text(px, pz, pname, ha="center", va="center", fontsize=7.5, fontweight="bold", color="#713f12", zorder=7)

    # Top fill & bottom drain
    ax.annotate("Top Fill G1/4\n(X=-5, Z=224)", xy=(-5, 224), xytext=(-30, 234),
                arrowprops=dict(arrowstyle="->", color="#0369a1", lw=1.4),
                fontsize=8, fontweight="bold", color="#0369a1")
    ax.annotate("Bottom Drain G1/4\n(X=+32, Z=12)", xy=(32, 12), xytext=(4, -2),
                arrowprops=dict(arrowstyle="->", color="#0369a1", lw=1.4),
                fontsize=8, fontweight="bold", color="#0369a1")

    # 16x M4 front cover screws
    screws = [
        (-36, 219), (-10, 219), (16, 219), (43.5, 219),
        (43.5, 186), (43.5, 154), (43.5, 120), (43.5, 86),
        (43.5, 18), (16, 18), (-10, 18), (-36, 18),
        (-36, 186), (-14, 154), (-10, 115), (-10, 75),
    ]
    for sx, sz in screws:
        ax.add_patch(patches.Circle((sx, sz), 2.2, facecolor="#475569", edgecolor="black", linewidth=0.7, zorder=7))

    # 4x DDC M4 bolts (rear)
    for bx, bz in [(12, 30), (62, 30), (62, 80), (12, 80)]:
        ax.add_patch(patches.Circle((bx, bz), 2.0, facecolor="white", edgecolor="#dc2626", linewidth=1.2, zorder=7))

    ax.set_xlim(-50, 78)
    ax.set_ylim(-10, 246)
    ax.set_xlabel("Global X (mm)  [Chamber B (-) | Spine X=0 | Chamber A (+)]", fontsize=9)
    ax.set_ylabel("Global Z (mm)  [Gravity = -Z]", fontsize=9)
    ax.set_title("SRN-S1-HAZNE-001 Front Channel & O-Ring Map\n(Red = Ø2.0 EPDM 2.65×1.50 mm Grooves, Dots = 16× M4)", fontsize=10.5, fontweight="bold")
    ax.grid(True, linestyle=":", alpha=0.45)

    # Right panel: Exploded 3D render from STEP using PyVista embedded in figure
    m1 = step_to_pv_meshes(CAD_DIR / "SRN-S1-HAZNE-001_manifold_body.stp", 0.25)
    m2 = step_to_pv_meshes(CAD_DIR / "SRN-S1-HAZNE-002_front_cover.stp", 0.25)
    m_ddc = step_to_pv_meshes(REPO / "ref" / "envelopes" / "ENV-08_ddc_pump.stp", 0.25)
    T_ddc = np.array([
        [1.0, 0.0, 0.0, 37.0],
        [0.0, 0.0, -1.0, 308.0],  # Exploded -36 mm in Y
        [0.0, 1.0, 0.0, 55.0],
        [0.0, 0.0, 0.0, 1.0],
    ])
    T_cov = np.array([
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 36.0],    # Exploded +36 mm in Y
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ])
    pl = pv.Plotter(off_screen=True, window_size=(900, 1000))
    pl.set_background("white")
    for m in m1:
        pl.add_mesh(m, color="#60a5fa", opacity=0.95, show_edges=False, specular=0.4)
    for m in m2:
        pl.add_mesh(m.transform(T_cov, inplace=False), color="#bae6fd", opacity=0.45, show_edges=False, specular=0.6)
    for m in m_ddc:
        pl.add_mesh(m.transform(T_ddc, inplace=False), color="#334155", opacity=1.0, show_edges=False, specular=0.3)
    pl.camera_position = [(340.0, 650.0, 240.0), (15.0, 355.0, 118.0), (0.0, 0.0, 1.0)]
    pl.reset_camera()
    pl.camera.zoom(0.95)
    img_exp = pl.screenshot(return_img=True)
    pl.close()

    ax2 = fig.add_subplot(1, 2, 2)
    ax2.imshow(img_exp)
    ax2.axis("off")
    ax2.set_title("Exploded Assembly (ENV-08 DDC | HAZNE-001 20mm | HAZNE-002 8mm)", fontsize=10.5, fontweight="bold")

    fig.tight_layout()
    out_path = IMG_DIR / "hazne_channels.png"
    fig.savefig(str(out_path), dpi=180)
    plt.close(fig)
    print(f"Saved: {out_path}")


def draw_engineering_pdf() -> None:
    """Generate ISO A3 landscape manufacturing drawing PDF for SRN-S1-HAZNE-001."""
    pdf_path = PDF_DIR / "SRN-S1-HAZNE-001_drawing.pdf"
    W, H = landscape(A3)  # 420 x 297 mm
    c = canvas.Canvas(str(pdf_path), pagesize=(W, H))

    # Outer border & inner drawing frame (ISO 5457 A3: 20 mm left, 10 mm other sides)
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.7 * mm)
    c.rect(20 * mm, 10 * mm, W - 30 * mm, H - 20 * mm)
    c.setLineWidth(0.25 * mm)
    c.rect(15 * mm, 5 * mm, W - 20 * mm, H - 10 * mm)

    # ISO 7200 Title Block (180 x 45 mm bottom-right)
    tb_x = W - 10 * mm - 180 * mm
    tb_y = 10 * mm
    c.setLineWidth(0.5 * mm)
    c.rect(tb_x, tb_y, 180 * mm, 45 * mm)
    c.setLineWidth(0.25 * mm)
    c.line(tb_x, tb_y + 15 * mm, tb_x + 180 * mm, tb_y + 15 * mm)
    c.line(tb_x, tb_y + 30 * mm, tb_x + 180 * mm, tb_y + 30 * mm)
    c.line(tb_x + 95 * mm, tb_y, tb_x + 95 * mm, tb_y + 45 * mm)
    c.line(tb_x + 140 * mm, tb_y, tb_x + 140 * mm, tb_y + 30 * mm)

    c.setFont("Helvetica-Bold", 11)
    c.drawString(tb_x + 3 * mm, tb_y + 37 * mm, "HAZNE MANIFOLD BODY (DISTRO + RES + DDC)")
    c.setFont("Helvetica", 7.5)
    c.drawString(tb_x + 3 * mm, tb_y + 32 * mm, "PROJECT: SARNIC S1 (SRN-S1) — ISSUE #7")
    c.setFont("Helvetica-Bold", 9)
    c.drawString(tb_x + 98 * mm, tb_y + 37 * mm, "DWG NO: SRN-S1-HAZNE-001")
    c.setFont("Helvetica", 7.5)
    c.drawString(tb_x + 98 * mm, tb_y + 32 * mm, "REV: A   |   SHEET: 1 / 1   |   A3")

    c.drawString(tb_x + 3 * mm, tb_y + 23 * mm, "MATERIAL: CAST PMMA (GS) — NO EXTRUDED!")
    c.drawString(tb_x + 3 * mm, tb_y + 17.5 * mm, "FINISH: SEALING FACE Ra 0.8 um / FLAT 0.05")
    c.drawString(tb_x + 98 * mm, tb_y + 23 * mm, "UNITS: mm")
    c.drawString(tb_x + 98 * mm, tb_y + 17.5 * mm, "SCALE: 1:1.5 (DETAIL 8:1)")
    c.drawString(tb_x + 143 * mm, tb_y + 23 * mm, "GEN TOL:")
    c.drawString(tb_x + 143 * mm, tb_y + 17.5 * mm, "ISO 2768-mK")

    c.drawString(tb_x + 3 * mm, tb_y + 8 * mm, "DRAWN: TURKISI ENG. / SARNIC S1")
    c.drawString(tb_x + 3 * mm, tb_y + 2.5 * mm, "DATE: 2026-12-01   |   WETTED: ZERO AL")
    c.drawString(tb_x + 98 * mm, tb_y + 8 * mm, "ISO FIRST-ANGLE")
    c.drawString(tb_x + 98 * mm, tb_y + 2.5 * mm, "PROJECTION")
    # First-angle projection symbol
    px0, py0 = tb_x + 150 * mm, tb_y + 7.5 * mm
    c.circle(px0 + 18 * mm, py0, 4.2 * mm)
    c.circle(px0 + 18 * mm, py0, 2.2 * mm)
    p = c.beginPath()
    p.moveTo(px0, py0 - 4.2 * mm)
    p.lineTo(px0 + 10 * mm, py0 - 2.2 * mm)
    p.lineTo(px0 + 10 * mm, py0 + 2.2 * mm)
    p.lineTo(px0, py0 + 4.2 * mm)
    p.close()
    c.drawPath(p)

    # Scale for main orthographic views: 1:1.5 -> 1 model mm = 0.6667 sheet mm
    S = 1.0 / 1.5

    def dim_h(x1, x2, y, text, offset=8):
        c.setLineWidth(0.2 * mm)
        c.setStrokeColor(colors.HexColor("#1e293b"))
        c.line(x1, y, x1, y + offset * mm)
        c.line(x2, y, x2, y + offset * mm)
        yd = y + (offset - 2) * mm
        c.line(x1, yd, x2, yd)
        c.setFont("Helvetica", 7)
        c.drawCentredString((x1 + x2) / 2.0, yd + 1.2 * mm, text)

    def dim_v(x, y1, y2, text, offset=8):
        c.setLineWidth(0.2 * mm)
        c.setStrokeColor(colors.HexColor("#1e293b"))
        c.line(x, y1, x + offset * mm, y1)
        c.line(x, y2, x + offset * mm, y2)
        xd = x + (offset - 2) * mm
        c.line(xd, y1, xd, y2)
        c.saveState()
        c.translate(xd - 1.5 * mm, (y1 + y2) / 2.0)
        c.rotate(90)
        c.setFont("Helvetica", 7)
        c.drawCentredString(0, 0, text)
        c.restoreState()

    # =========================================================================
    # VIEW 1: FRONT VIEW (Milled Channel & O-Ring Sealing Face Y=364.0, Datum A)
    # Origin on sheet: X_model = 0 -> x_sh = 72 mm, Z_model = 0 -> y_sh = 82 mm
    # =========================================================================
    ox1, oz1 = 75 * mm, 82 * mm
    def fx(xm): return ox1 + xm * S * mm
    def fz(zm): return oz1 + zm * S * mm

    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(35 * mm, 246 * mm, "FRONT VIEW (SEALING FACE Y=364.0, DATUM A) — SCALE 1:1.5")

    # Outer outline
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.45 * mm)
    p = c.beginPath()
    pts_out = [(-42, 12), (48, 12), (48, 22), (70, 22), (70, 88), (48, 88), (48, 224), (-42, 224)]
    p.moveTo(fx(pts_out[0][0]), fz(pts_out[0][1]))
    for xm, zm in pts_out[1:]:
        p.lineTo(fx(xm), fz(zm))
    p.close()
    c.drawPath(p)

    # Reservoir & baffle
    c.setLineWidth(0.35 * mm)
    c.roundRect(fx(-30), fz(162), 66 * S * mm, 49 * S * mm, 6 * S * mm)
    c.rect(fx(18), fz(174), 5 * S * mm, 37 * S * mm)

    # Channels (10 mm wide)
    c.setLineWidth(0.30 * mm)
    c.rect(fx(-35), fz(131), 10 * S * mm, 31 * S * mm)          # P6 riser
    c.rect(fx(27), fz(55), 10 * S * mm, 107 * S * mm)           # Downcomer
    c.roundRect(fx(-15), fz(33), 42 * S * mm, 10 * S * mm, 5 * S * mm)   # C1
    c.roundRect(fx(-15), fz(123), 32 * S * mm, 10 * S * mm, 5 * S * mm)  # C2 horiz
    c.roundRect(fx(7), fz(123), 10 * S * mm, 24 * S * mm, 5 * S * mm)    # C2 vert
    c.roundRect(fx(-35), fz(97), 52 * S * mm, 10 * S * mm, 5 * S * mm)   # C3 horiz
    c.roundRect(fx(-35), fz(56), 10 * S * mm, 51 * S * mm, 5 * S * mm)   # C3 vert

    # O-ring grooves (dashed crimson)
    c.setStrokeColor(colors.HexColor("#be123c"))
    c.setLineWidth(0.22 * mm)
    c.setDash(2, 1.5)
    c.rect(fx(-33), fz(159), 72.5 * S * mm, 54.8 * S * mm)
    c.rect(fx(-17.8), fz(120.2), 37.6 * S * mm, 29.6 * S * mm)
    c.rect(fx(-37.8), fz(53.2), 57.6 * S * mm, 56.6 * S * mm)
    c.rect(fx(-17.8), fz(30.2), 47.6 * S * mm, 15.0 * S * mm)
    c.setDash()

    # 16x M4 tapped holes
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.22 * mm)
    for sx, sz in [
        (-36, 219), (-10, 219), (16, 219), (43.5, 219),
        (43.5, 186), (43.5, 154), (43.5, 120), (43.5, 86),
        (43.5, 18), (16, 18), (-10, 18), (-36, 18),
        (-36, 186), (-14, 154), (-10, 115), (-10, 75),
    ]:
        c.circle(fx(sx), fz(sz), 1.65 * S * mm)

    # Dimensions on Front View
    dim_h(fx(-42), fx(48), fz(224), "90.00 ±0.10", offset=9)
    dim_h(fx(-42), fx(70), fz(12), "112.00 ±0.10 (OVERALL W/ DDC FLANGE)", offset=-12)
    dim_v(fx(-42), fz(12), fz(224), "212.00 ±0.10", offset=-12)
    c.setFont("Helvetica", 6.8)
    c.drawString(fx(50), fz(160), "ALL CHANNELS: 10.0 ±0.05 W × 8.0 ±0.05 D")
    c.drawString(fx(50), fz(152), "TURN FILLETS: R5.0 MIN (TYP)")
    c.drawString(fx(50), fz(144), "16× M4×0.7-6H × 12.0 DEEP (Ø3.3 DRILL)")

    # =========================================================================
    # VIEW 2: RIGHT SIDE / SECTION A-A VIEW (Thickness Y=344..364)
    # =========================================================================
    ox2 = 165 * mm
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(ox2 - 8 * mm, 246 * mm, "SECTION A-A (Y=344..364)")

    c.setStrokeColor(colors.black)
    c.setLineWidth(0.45 * mm)
    c.rect(ox2, fz(12), 20 * S * mm, 212 * S * mm)
    # Reservoir 14 mm deep from right (Y=364)
    c.setLineWidth(0.30 * mm)
    c.rect(ox2 + 6 * S * mm, fz(162), 14 * S * mm, 49 * S * mm)
    # Channel 8 mm deep from right
    c.rect(ox2 + 12 * S * mm, fz(55), 8 * S * mm, 107 * S * mm)
    # Rear DDC seat 4 mm deep + volute 8 mm deep from left (Y=344)
    c.rect(ox2, fz(32), 4 * S * mm, 46 * S * mm)
    c.rect(ox2, fz(35), 8 * S * mm, 40 * S * mm)

    dim_h(ox2, ox2 + 20 * S * mm, fz(224), "20.0 ±0.1", offset=9)
    dim_h(ox2 + 6 * S * mm, ox2 + 20 * S * mm, fz(162), "14.0", offset=-8)
    c.setFont("Helvetica", 6.8)
    c.drawString(ox2 + 16 * mm, fz(220), "TOP FILL: G1/4 BSPP")
    c.drawString(ox2 - 6 * mm, fz(0), "BOT DRAIN: G1/4 BSPP")

    # =========================================================================
    # VIEW 3: REAR VIEW (DDC Mount & 6x G1/4 Ports on Y=344.0)
    # =========================================================================
    ox3 = 260 * mm
    def rx(xm): return ox3 - xm * S * mm  # Mirrored X when looking from rear (+Y)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(ox3 - 48 * mm, 246 * mm, "REAR VIEW (Y=344.0 MOUNT FACE) — SCALE 1:1.5")

    c.setStrokeColor(colors.black)
    c.setLineWidth(0.45 * mm)
    p3 = c.beginPath()
    p3.moveTo(rx(pts_out[0][0]), fz(pts_out[0][1]))
    for xm, zm in pts_out[1:]:
        p3.lineTo(rx(xm), fz(zm))
    p3.close()
    c.drawPath(p3)

    # DDC seat Ø46 + volute Ø40 + 4x M4 50x50 bolts
    c.setLineWidth(0.35 * mm)
    c.circle(rx(37), fz(55), 23.0 * S * mm)
    c.circle(rx(37), fz(55), 20.0 * S * mm)
    c.circle(rx(37), fz(55), 6.0 * S * mm)
    for bx, bz in [(12, 30), (62, 30), (62, 80), (12, 80)]:
        c.circle(rx(bx), fz(bz), 1.65 * S * mm)
    dim_h(rx(62), rx(12), fz(30), "50.00 ±0.05", offset=-10)
    dim_v(rx(62), fz(30), fz(80), "50.00 ±0.05", offset=-10)

    # 6x G1/4 ports + Ø20 mm flat seal boss dashed ring
    for pname, px, pz in [
        ("P1", -10, 38), ("P2", -10, 128), ("P3", 12, 142),
        ("P4", 12, 102), ("P5", -30, 61), ("P6", -30, 131),
    ]:
        c.setLineWidth(0.30 * mm)
        c.circle(rx(px), fz(pz), 5.9 * S * mm)
        c.setDash(1.5, 1.5)
        c.setLineWidth(0.18 * mm)
        c.circle(rx(px), fz(pz), 10.0 * S * mm)
        c.setDash()
        c.setFont("Helvetica-Bold", 6.5)
        c.drawCentredString(rx(px), fz(pz) - 2, pname)

    c.setFont("Helvetica", 6.8)
    c.drawString(ox3 - 66 * mm, fz(232), "6× G1/4 BSPP (ISO 228-1): Ø11.8 DRILL, MIN 5.5 THREAD, Ø20 FLAT BOSS")
    c.drawString(ox3 - 66 * mm, fz(-2), "DDC SEAT: Ø46.0 +0.10/-0.00 × 4.0 ±0.05 | 4× M4×0.7-6H × 10.0 DEEP ON 50×50 SQ")

    # =========================================================================
    # DETAIL B (SCALE 8:1): STATIC FACE-SEAL O-RING GROOVE (PARKER / ISO 3601-2)
    # =========================================================================
    dx0, dy0 = 322 * mm, 165 * mm
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.35 * mm)
    c.rect(dx0 - 4 * mm, dy0 - 12 * mm, 82 * mm, 68 * mm)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(dx0, dy0 + 48 * mm, "DETAIL B — O-RING GROOVE (SCALE 8:1)")

    # Draw 8:1 groove profile (2.65 mm wide x 1.50 mm deep -> 21.2 mm x 12.0 mm on sheet)
    gx, gy = dx0 + 26 * mm, dy0 + 18 * mm
    gw, gd = 2.65 * 8 * mm, 1.50 * 8 * mm
    c.setLineWidth(0.5 * mm)
    p_g = c.beginPath()
    p_g.moveTo(gx - 12 * mm, gy + gd)
    p_g.lineTo(gx, gy + gd)
    p_g.lineTo(gx, gy)
    p_g.lineTo(gx + gw, gy)
    p_g.lineTo(gx + gw, gy + gd)
    p_g.lineTo(gx + gw + 12 * mm, gy + gd)
    c.drawPath(p_g)
    # Compressed Ø2.0 mm EPDM cord ellipse inside groove
    c.setFillColor(colors.HexColor("#94a3b8"))
    c.setStrokeColor(colors.HexColor("#334155"))
    c.ellipse(gx + 1.5 * mm, gy + 0.3 * mm, gx + gw - 1.5 * mm, gy + gd - 0.3 * mm, fill=1, stroke=1)
    c.setFillColor(colors.black)
    dim_h(gx, gx + gw, gy + gd, "2.65 +0.10/-0.00", offset=7)
    dim_v(gx + gw, gy, gy + gd, "1.50 ±0.05", offset=10)
    c.setFont("Helvetica", 6.8)
    c.drawString(dx0, dy0 + 6 * mm, "CORD: Ø2.00 mm EPDM 70A (ISO 3601-1)")
    c.drawString(dx0, dy0 - 0.5 * mm, "SQUEEZE: 25.0% (LIMIT 20-30%) | FILL: 79.0% (<=85%)")
    c.drawString(dx0, dy0 - 7.0 * mm, "BOTTOM CORNER: R0.25 MAX | SEAL FACE: Ra 0.8 um")

    # =========================================================================
    # MANUFACTURING & INSPECTION NOTES
    # =========================================================================
    nx0, ny0 = 318 * mm, 66 * mm
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(nx0, ny0 + 72 * mm, "MANUFACTURING & QC NOTES:")
    notes = [
        "1. MATERIAL: CAST PMMA (GS) ONLY. EXTRUDED PMMA PROHIBITED.",
        "2. ANNEAL 80 C x 2 HR AFTER CNC; COOL <= 15 C/HR TO PREVENT CRAZING.",
        "3. DATUM A (Y=364.0): FLATNESS 0.05 mm, Ra <= 0.8 um.",
        "4. THREADS: G1/4 BSPP ISO 228-1 (8x TOTAL); M4x0.7-6H (24x TOTAL).",
        "5. WETTED PATH: CAST PMMA + EPDM/FKM ONLY. ZERO ALUMINIUM.",
        "6. HYDRAULIC BUDGET: MEASURED dP = 0.64 kPa @ 2.0 L/min (<=1.50).",
        "7. PRESSURE TEST: 0.50 BAR DRY AIR, 15 MIN HOLD, dP <= 0.01 BAR.",
        "8. TORQUE 16x M4 COVER SCREWS IN STAR PATTERN TO 0.70 N*m MAX.",
    ]
    c.setFont("Helvetica", 6.6)
    for i, line in enumerate(notes):
        c.drawString(nx0, ny0 + (64 - i * 7.2) * mm, line)

    c.showPage()
    c.save()
    print(f"Saved: {pdf_path}")


def main() -> None:
    render_hazne_iso()
    render_hazne_channels()
    draw_engineering_pdf()


if __name__ == "__main__":
    main()
