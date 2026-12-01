#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1) — 2-Panel Hero Assembly Renderer (Issue #12)

Reads the unified top assembly STEP `release/step/SRN-S1-ASM-100_top_assembly.stp`
(28 solids in Case Coordinate Frame) and renders a high-resolution 2-panel hero PNG:
  - Left Panel:  Closed Exterior (Front / Side B / Top 3/4 isometric)
  - Right Panel: Internal Cutaway (Shell A & Front Plate hidden, Shell B ghosted)
                 highlighting Tonoz Spine, Hazne, Sütun, Kemer, and Cabling

Output: docs/img/sarnic_s1_hero.png
"""
from __future__ import annotations

import os
from pathlib import Path
import numpy as np
import pyvista as pv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
from OCP.TopoDS import TopoDS
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location

REPO_ROOT = Path(__file__).resolve().parents[2]
TOP_STEP = REPO_ROOT / "release" / "step" / "SRN-S1-ASM-100_top_assembly.stp"
OUT_PNG = REPO_ROOT / "docs" / "img" / "sarnic_s1_hero.png"


def shape_to_pv_mesh(shape, linear_deflection=0.45, angular_deflection=0.35):
    BRepMesh_IncrementalMesh(shape, linear_deflection, False, angular_deflection, True)
    pts = []
    faces = []
    offset = 0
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
                pts.append((p.X(), p.Y(), p.Z()))
            n_tris = tri.NbTriangles()
            for i in range(1, n_tris + 1):
                t = tri.Triangle(i)
                n1, n2, n3 = t.Get()
                faces.append([3, offset + n1 - 1, offset + n2 - 1, offset + n3 - 1])
            offset += n_nodes
        exp.Next()
    if not pts:
        return None
    arr_pts = np.asarray(pts, dtype=np.float32)
    arr_faces = np.asarray(faces, dtype=np.int32).ravel()
    return pv.PolyData(arr_pts, arr_faces)


def load_solids(step_path: Path):
    rdr = STEPControl_Reader()
    if rdr.ReadFile(str(step_path)) != IFSelect_RetDone:
        raise RuntimeError(f"Cannot read {step_path}")
    rdr.TransferRoots()
    root = rdr.OneShape()
    solids = []
    exp = TopExp_Explorer(root, TopAbs_SOLID)
    while exp.More():
        solids.append(TopoDS.Solid_s(exp.Current()))
        exp.Next()
    return solids


def classify_solid(idx: int, mesh: pv.PolyData):
    """Map deterministic solid index in SRN-S1-ASM-100_top_assembly.stp to role, color, opacity."""
    # 0..7: TONOZ-001..008
    if idx == 0:
        return ("TONOZ_SPINE", "#475569", 1.0, 0.95)
    if idx == 1:
        return ("TONOZ_FRONT", "#cbd5e1", 1.0, 0.0)   # hidden in cutaway
    if idx == 2:
        return ("TONOZ_REAR", "#94a3b8", 1.0, 0.90)
    if idx == 3:
        return ("TONOZ_SHELL_A", "#b0bac9", 1.0, 0.0) # hidden in cutaway
    if idx == 4:
        return ("TONOZ_SHELL_B", "#64748b", 1.0, 0.10) # ghosted in cutaway
    if idx == 5:
        return ("TONOZ_PSU_BRK", "#334155", 1.0, 0.95)
    if idx == 6:
        return ("TONOZ_RAD_BRK", "#0f766e", 1.0, 0.90)
    if idx == 7:
        return ("TONOZ_SMALL_BRK", "#ea580c", 1.0, 0.95)
    # 8..9: HAZNE-001, HAZNE-002
    if idx == 8:
        return ("HAZNE_BODY", "#0284c7", 0.72, 0.78)
    if idx == 9:
        return ("HAZNE_COVER", "#7dd3fc", 0.40, 0.35)
    # 10..12: SUTUN-000 (3 solids: base, top, bracket)
    if 10 <= idx <= 12:
        b = mesh.bounds  # x_min, x_max, y_min, y_max, z_min, z_max
        dx = b[1] - b[0]
        if dx < 3.0:
            return ("SUTUN_BRK", "#cbd5e1", 1.0, 1.0)
        if b[0] < 20.0:
            return ("SUTUN_CU", "#c87533", 1.0, 1.0)
        return ("SUTUN_TOP", "#1e293b", 1.0, 1.0)
    # 13..16: KEMER-000 (4 solids: coldplate, top, backplate, bracket)
    if 13 <= idx <= 16:
        b = mesh.bounds
        dy = b[3] - b[2]
        if b[2] < -1.0:
            return ("KEMER_BRK", "#e2e8f0", 1.0, 1.0)
        if dy > 220.0:
            return ("KEMER_BP", "#334155", 1.0, 0.95)
        if (b[1] - b[0]) > 14.0:
            return ("KEMER_TOP", "#38bdf8", 0.65, 0.65)
        return ("KEMER_CU", "#d97706", 1.0, 1.0)
    # 17..27: ASM-011 cabling (11 solids)
    return ("CABLING", "#f59e0b", 0.95, 0.95)


def render_panel(meshes_info, cutaway: bool, cam_pos, focal, view_up) -> np.ndarray:
    pv.OFF_SCREEN = True
    pl = pv.Plotter(off_screen=True, window_size=(1280, 960))
    pl.set_background("#f8fafc")
    pl.enable_anti_aliasing("ssaa")

    for role, mesh, col, op_closed, op_cut in meshes_info:
        op = op_cut if cutaway else op_closed
        if op <= 0.01:
            continue
        metallic = 0.35 if role.startswith(("TONOZ", "SUTUN_CU", "KEMER_CU", "KEMER_BRK", "SUTUN_BRK")) else 0.08
        rough = 0.45 if role.startswith("TONOZ") else 0.25
        pl.add_mesh(
            mesh,
            color=col,
            opacity=op,
            smooth_shading=True,
            specular=0.45,
            specular_power=24,
            metallic=metallic,
            roughness=rough,
            show_edges=False,
        )

    pl.camera_position = [cam_pos, focal, view_up]
    pl.camera.zoom(0.90)
    img = pl.screenshot(return_img=True)
    pl.close()
    return img


def main():
    if not TOP_STEP.is_file():
        raise FileNotFoundError(f"Top assembly STEP not found: {TOP_STEP}")
    solids = load_solids(TOP_STEP)
    print(f"Loaded {len(solids)} solids from {TOP_STEP.name}")

    meshes_info = []
    for idx, sol in enumerate(solids):
        m = shape_to_pv_mesh(sol)
        if m is None:
            continue
        role, col, op_c, op_k = classify_solid(idx, m)
        meshes_info.append((role, m, col, op_c, op_k))

    focal = (-15.0, 188.0, 115.0)
    # Panel 1: Closed exterior from Front + Side B + Top 3/4 view
    img_closed = render_panel(
        meshes_info,
        cutaway=False,
        cam_pos=(-420.0, 620.0, 340.0),
        focal=focal,
        view_up=(0.0, 0.0, 1.0),
    )
    # Panel 2: Internal cutaway from Front + Side A/B 3/4 view (slightly elevated)
    img_cut = render_panel(
        meshes_info,
        cutaway=True,
        cam_pos=(370.0, 610.0, 330.0),
        focal=focal,
        view_up=(0.0, 0.0, 1.0),
    )

    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(16, 7.2), dpi=180, facecolor="#ffffff")
    fig.subplots_adjust(left=0.015, right=0.985, top=0.87, bottom=0.10, wspace=0.03)

    axes[0].imshow(img_closed)
    axes[0].set_title(
        "CLOSED EXTERIOR — Side B 280 mm Intake (68.7% OAR) & Top Exhaust",
        fontsize=11,
        fontweight="bold",
        color="#0f172a",
        pad=8,
    )
    axes[0].axis("off")

    axes[1].imshow(img_cut)
    axes[1].set_title(
        "INTERNAL CUTAWAY — Tonoz Spine, Hazne Distro, Sütun CPU, Kemer GPU & Cabling",
        fontsize=11,
        fontweight="bold",
        color="#0f172a",
        pad=8,
    )
    axes[1].axis("off")

    fig.suptitle(
        "SARNIÇ S1 (SRN-S1) — Open-Source Liquid-Cooled Mini-ITX CAD Workstation (v0.9-rc1)",
        fontsize=14,
        fontweight="bold",
        color="#0f172a",
        y=0.96,
    )
    fig.text(
        0.5,
        0.915,
        "183.5 × 379.0 × 235.0 mm (16.34 L)  ·  1.84 kg AL5052-H32 Sheet Metal  ·  3.59 L/min Quiet Loop  ·  420 W Continuous  ·  Apache-2.0",
        ha="center",
        fontsize=9.5,
        color="#334155",
    )

    legend_handles = [
        Patch(facecolor="#94a3b8", edgecolor="#334155", label="Tonoz Chassis (AL5052-H32)"),
        Patch(facecolor="#0284c7", edgecolor="#0369a1", label="Hazne Distro / Reservoir (Cast PMMA)"),
        Patch(facecolor="#c87533", edgecolor="#7c2d12", label="Sütun CPU & Kemer GPU Blocks (C11000 Cu)"),
        Patch(facecolor="#0f766e", edgecolor="#134e4a", label="280 mm Rad / Fan Rail (TONOZ-007)"),
        Patch(facecolor="#f59e0b", edgecolor="#b45309", label="Verified 3D Cable Harness (ASM-011)"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="lower center",
        ncol=5,
        frameon=True,
        facecolor="#f8fafc",
        edgecolor="#cbd5e1",
        fontsize=8.5,
        bbox_to_anchor=(0.5, 0.015),
    )

    fig.savefig(str(OUT_PNG), dpi=180, facecolor="#ffffff")
    plt.close(fig)
    print(f"Wrote hero render: {OUT_PNG} ({OUT_PNG.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
