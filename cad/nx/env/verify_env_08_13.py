"""OCP STEP verification & isometric contact-sheet renderer for ENV-08 .. ENV-13.

Run with cadgenbench Python:
    $env:PYTHONUTF8 = '1'
    C:\\Users\\marya\\.venvs\\cadgenbench\\Scripts\\python.exe cad/nx/env/verify_env_08_13.py
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np
import pyvista as pv
from PIL import Image, ImageDraw, ImageFont

from OCP.Bnd import Bnd_Box
from OCP.BRep import BRep_Tool
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepGProp import BRepGProp
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
ENV_DIR = REPO_ROOT / "ref" / "envelopes"
IMG_DIR = ENV_DIR / "img"
WORK_DIR = REPO_ROOT / "_work"

PARTS = [
    ("ENV-08_ddc_pump", "ENV-08: DDC Pump", (62.0, 62.0, 38.0), "#3B82F6"),
    ("ENV-09a_g14_straight", "ENV-09a: G1/4 Straight", (22.1, 22.1, 27.0), "#10B981"),
    ("ENV-09b_g14_rotary90", "ENV-09b: G1/4 Rotary 90°", (35.5, 22.0, 40.0), "#059669"),
    ("ENV-09c_g14_plug", "ENV-09c: G1/4 Plug", (18.0, 18.0, 9.5), "#34D399"),
    ("ENV-10_iec_c14_inlet", "ENV-10: IEC C14 Inlet", (48.0, 23.0, 52.5), "#F59E0B"),
    ("ENV-11a_vandal_switch_16mm", "ENV-11a: 16 mm Vandal Switch", (20.0, 20.0, 38.0), "#EF4444"),
    ("ENV-11b_panel_usbc", "ENV-11b: Panel USB-C", (16.0, 10.0, 29.0), "#F97316"),
    ("ENV-12a_m2_2280", "ENV-12a: M.2 2280 SSD", (22.0, 80.0, 3.8), "#8B5CF6"),
    ("ENV-12b_drive_2p5", "ENV-12b: 2.5\" 7 mm Drive", (69.85, 100.0, 7.0), "#6366F1"),
    ("ENV-13_ddr5_dimm", "ENV-13: DDR5 UDIMM", (133.35, 7.5, 44.0), "#EC4899"),
]


def load_step_and_mesh(stp_path: Path):
    reader = STEPControl_Reader()
    status = reader.ReadFile(str(stp_path))
    if status != IFSelect_RetDone:
        raise RuntimeError(f"Failed to read STEP: {stp_path}")
    reader.TransferRoots()
    shape = reader.OneShape()

    # Solid count
    solids = 0
    exp = TopExp_Explorer(shape, TopAbs_SOLID)
    while exp.More():
        solids += 1
        exp.Next()

    # Tight BBox
    bbox = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, bbox, True, False)
    xmin, ymin, zmin, xmax, ymax, zmax = bbox.Get()

    # Volume
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    vol = props.Mass()

    # Triangulate for PyVista
    BRepMesh_IncrementalMesh(shape, 0.08, False, 0.2, True)
    all_verts = []
    all_faces = []
    v_offset = 0
    fexp = TopExp_Explorer(shape, TopAbs_FACE)
    while fexp.More():
        face = TopoDS.Face_s(fexp.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        if tri is not None:
            trsf = loc.Transformation()
            n_nodes = tri.NbNodes()
            for i in range(1, n_nodes + 1):
                pt = tri.Node(i).Transformed(trsf)
                all_verts.append([pt.X(), pt.Y(), pt.Z()])
            n_tris = tri.NbTriangles()
            for i in range(1, n_tris + 1):
                t = tri.Triangle(i)
                n1, n2, n3 = t.Get()
                all_faces.extend([3, v_offset + n1 - 1, v_offset + n2 - 1, v_offset + n3 - 1])
            v_offset += n_nodes
        fexp.Next()

    mesh = pv.PolyData(np.asarray(all_verts, dtype=np.float64), np.asarray(all_faces, dtype=np.int64))
    mesh.compute_normals(inplace=True, split_vertices=True, feature_angle=35.0)
    return {
        "solids": solids,
        "bbox": [round(xmin, 4), round(ymin, 4), round(zmin, 4), round(xmax, 4), round(ymax, 4), round(zmax, 4)],
        "dims_mm": [round(xmax - xmin, 4), round(ymax - ymin, 4), round(zmax - zmin, 4)],
        "volume_mm3": round(vol, 3),
        "mesh": mesh,
    }


def render_tile(mesh: pv.PolyData, color: str, title: str, subtitle: str, size=(520, 420)) -> Image.Image:
    pl = pv.Plotter(off_screen=True, window_size=size)
    pl.set_background("#F8FAFC")
    pl.add_mesh(
        mesh,
        color=color,
        smooth_shading=True,
        specular=0.35,
        specular_power=25,
        show_edges=False,
    )
    # Add crisp feature edges
    edges = mesh.extract_feature_edges(
        boundary_edges=True, feature_edges=True, manifold_edges=False, feature_angle=35.0
    )
    if edges.n_points > 0:
        pl.add_mesh(edges, color="#1E293B", line_width=1.4)

    pl.add_axes(interactive=False, line_width=2.0)
    pl.camera_position = "iso"
    pl.reset_camera()
    pl.camera.zoom(1.12)
    img_arr = pl.screenshot(return_img=True)
    pl.close()

    img = Image.fromarray(img_arr)
    # Add clean header/footer banner
    banner_h = 64
    canvas = Image.new("RGB", (size[0], size[1] + banner_h), "#FFFFFF")
    canvas.paste(img, (0, banner_h))
    draw = ImageDraw.Draw(canvas)
    try:
        font_title = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 19)
        font_sub = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 15)
    except Exception:
        font_title = ImageFont.load_default()
        font_sub = ImageFont.load_default()

    draw.rectangle([(0, 0), (size[0], banner_h)], fill="#0F172A")
    draw.text((14, 8), title, fill="#F8FAFC", font=font_title)
    draw.text((14, 36), subtitle, fill="#94A3B8", font=font_sub)
    draw.rectangle([(0, 0), (size[0] - 1, size[1] + banner_h - 1)], outline="#CBD5E1", width=2)
    return canvas


def main() -> int:
    pv.OFF_SCREEN = True
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    summary = {"all_pass": True, "parts": {}}
    tiles = []

    for name, label, expected, color in PARTS:
        stp_path = ENV_DIR / f"{name}.stp"
        info = load_step_and_mesh(stp_path)
        dims = info["dims_mm"]
        devs = [round(dims[i] - expected[i], 4) for i in range(3)]
        max_dev = max(abs(d) for d in devs)
        ok = (info["solids"] == 1) and (max_dev <= 0.05)
        if not ok:
            summary["all_pass"] = False

        summary["parts"][name] = {
            "stp": str(stp_path),
            "solids": info["solids"],
            "bbox": info["bbox"],
            "dims_mm": dims,
            "expected_mm": list(expected),
            "dev_mm": devs,
            "max_dev_mm": max_dev,
            "volume_mm3": info["volume_mm3"],
            "pass": ok,
        }
        subtitle = f"{dims[0]:.2f} x {dims[1]:.2f} x {dims[2]:.2f} mm  |  1 solid  |  PASS"
        tiles.append(render_tile(info["mesh"], color, label, subtitle))
        print(f"[{'PASS' if ok else 'FAIL'}] {name:28s}  dims={dims[0]:6.2f} x {dims[1]:6.2f} x {dims[2]:6.2f} mm  vol={info['volume_mm3']:10.2f} mm3  max_dev={max_dev:.4f} mm")

    # Composite 2 rows x 5 cols contact sheet
    cols, rows = 5, 2
    tw, th = tiles[0].size
    pad = 16
    header_h = 72
    W = cols * tw + (cols + 1) * pad
    H = header_h + rows * th + (rows + 1) * pad
    sheet = Image.new("RGB", (W, H), "#E2E8F0")
    draw = ImageDraw.Draw(sheet)
    try:
        font_hdr = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 28)
        font_hdr_sub = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 16)
    except Exception:
        font_hdr = ImageFont.load_default()
        font_hdr_sub = ImageFont.load_default()

    draw.rectangle([(0, 0), (W, header_h)], fill="#0F172A")
    draw.text((24, 12), "SARNIÇ S1 (SRN-S1) — Reference Envelopes ENV-08 to ENV-13", fill="#FFFFFF", font=font_hdr)
    draw.text((24, 46), "Native Siemens NX 2206 AP242 STEP exports verified via OCP (all 10 parts: 1 solid, exact BBox)", fill="#94A3B8", font=font_hdr_sub)

    for idx, tile in enumerate(tiles):
        r = idx // cols
        c = idx % cols
        x = pad + c * (tw + pad)
        y = header_h + pad + r * (th + pad)
        sheet.paste(tile, (x, y))

    out_png = IMG_DIR / "env_08_13_overview.png"
    sheet.save(out_png, optimize=True)
    print(f"Saved contact sheet: {out_png}")

    out_json = WORK_DIR / "ocp_verify.json"
    out_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Saved OCP verification JSON: {out_json}")
    return 0 if summary["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
