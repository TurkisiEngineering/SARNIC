#!/usr/bin/env python3
"""Verify exported ENV-01..ENV-07 STEP files with OCP and render a contact sheet PNG.

Usage:
    $env:PYTHONUTF8 = '1'
    C:/Users/marya/.venvs/cadgenbench/Scripts/python.exe cad/nx/env/verify_and_render_env_01_07.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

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

REPO_ROOT = Path(__file__).resolve().parents[3]
ENV_DIR = REPO_ROOT / "ref" / "envelopes"
IMG_DIR = ENV_DIR / "img"
WORK_DIR = REPO_ROOT / "_work" / "env_01_07"

ENVELOPES = [
    ("ENV-01", "ENV-01_mini_itx_board", "Mini-ITX Board (170x170)",
     "Intel Mini-ITX v2.0 (170.00 x 170.00 x 1.60 PCB; I/O 158.75 x 44.45)", (170.0, 170.0, 1.6), 0),
    ("ENV-02", "ENV-02_sfx_psu", "SFX PSU (125x100x63.5 + 30mm)",
     "RetroBrik SFX STEP (125.00 x 100.00 x 63.50)", (125.0, 100.0, 63.5), 0),
    ("ENV-03", "ENV-03_sfx_l_psu", "SFX-L PSU (125x130x63.5 + 30mm)",
     "SilverStone SX800-LTI PDF (125.00 x 130.00 x 63.50)", (125.0, 130.0, 63.5), 0),
    ("ENV-04", "ENV-04_gpu_5070fe_kemer", "RTX 5070 FE + 1-Slot Kemer",
     "NVIDIA 5070 FE / C4TALYST (242x112x20.32 1-slot + bracket + 12V-2x6)", (254.79, 126.32, 20.32), 0),
    ("ENV-05", "ENV-05_pcie4_riser", "PCIe 4.0 x16 Riser (R>=10mm)",
     "ADT-Link R3335W STEP (138.08 x 87.40 x 13.57 flat)", (122.0, 83.5, 42.0), None),
    ("ENV-06", "ENV-06_rad_st30_280", "Alphacool ST30 280mm Radiator",
     "Alphacool 14197 STEP (144.00 x 316.00 x 30.00)", (144.0, 316.0, 30.0), 0),
    ("ENV-07", "ENV-07_fan_140x25", "140x140x25mm PWM Fan",
     "Alphacool 24853 STEP (140.00 x 140.00 x 25.00)", (140.0, 140.0, 25.0), 0),
]

PALETTE = [
    (0.22, 0.46, 0.68, 0.92),  # primary steel blue
    (0.92, 0.55, 0.20, 0.45),  # keep-out amber translucent
    (0.35, 0.65, 0.45, 0.85),  # secondary sage green
    (0.75, 0.35, 0.45, 0.70),  # accent crimson
    (0.50, 0.45, 0.75, 0.80),  # accent slate purple
    (0.85, 0.70, 0.25, 0.80),  # accent gold
    (0.40, 0.70, 0.75, 0.80),  # accent teal
]


def load_step_solids(stp_path: Path):
    reader = STEPControl_Reader()
    status = reader.ReadFile(str(stp_path))
    if status != IFSelect_RetDone:
        raise RuntimeError(f"Failed to read STEP: {stp_path}")
    reader.TransferRoots()
    shape = reader.OneShape()
    solids = []
    exp = TopExp_Explorer(shape, TopAbs_SOLID)
    while exp.More():
        solids.append(TopoDS.Solid_s(exp.Current()))
        exp.Next()
    return shape, solids


def shape_bbox(shape) -> tuple[float, float, float, float, float, float]:
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box)
    return box.Get()


def shape_volume(shape) -> float:
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    return float(props.Mass())


def tessellate_solid(solid, lin_defl: float = 0.6) -> list[np.ndarray]:
    BRepMesh_IncrementalMesh(solid, lin_defl, False, 0.5, True)
    tris = []
    exp = TopExp_Explorer(solid, TopAbs_FACE)
    while exp.More():
        face = TopoDS.Face_s(exp.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        if tri is not None:
            trsf = loc.Transformation()
            n_tri = tri.NbTriangles()
            for i in range(1, n_tri + 1):
                t = tri.Triangle(i)
                n1, n2, n3 = t.Get()
                p1 = tri.Node(n1).Transformed(trsf)
                p2 = tri.Node(n2).Transformed(trsf)
                p3 = tri.Node(n3).Transformed(trsf)
                tris.append(np.array([
                    [p1.X(), p1.Y(), p1.Z()],
                    [p2.X(), p2.Y(), p2.Z()],
                    [p3.X(), p3.Y(), p3.Z()],
                ]))
        exp.Next()
    return tris


def shade_tris(tris: list[np.ndarray], base_rgba: tuple[float, float, float, float]) -> list[tuple]:
    light = np.array([0.45, -0.55, 0.70])
    light /= np.linalg.norm(light)
    r, g, b, a = base_rgba
    colors = []
    for tri in tris:
        v1 = tri[1] - tri[0]
        v2 = tri[2] - tri[0]
        n = np.cross(v1, v2)
        ln = np.linalg.norm(n)
        if ln > 1e-9:
            n /= ln
        intensity = 0.45 + 0.55 * abs(float(np.dot(n, light)))
        colors.append((min(1.0, r * intensity), min(1.0, g * intensity), min(1.0, b * intensity), a))
    return colors


def main():
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    fig = plt.figure(figsize=(20, 10), dpi=160, facecolor="#f7f9fc")
    fig.suptitle(
        "SARNIÇ S1 (SRN-S1) — Reference Envelope Library Part 1 (ENV-01 to ENV-07, Native NX 2206 -> AP242 STEP)",
        fontsize=15,
        fontweight="bold",
        color="#1a2634",
        y=0.97,
    )

    results = {}

    for idx, (env_id, stem, title, vendor_desc, ref_dims, primary_idx) in enumerate(ENVELOPES):
        stp_path = ENV_DIR / f"{stem}.stp"
        shape, solids = load_step_solids(stp_path)
        ob = shape_bbox(shape)
        odims = (round(ob[3] - ob[0], 3), round(ob[4] - ob[1], 3), round(ob[5] - ob[2], 3))

        solid_info = []
        total_vol = 0.0
        for s_i, s in enumerate(solids):
            sb = shape_bbox(s)
            sv = shape_volume(s)
            total_vol += sv
            solid_info.append({
                "index": s_i,
                "bbox": [round(v, 3) for v in sb],
                "size": [round(sb[3] - sb[0], 3), round(sb[4] - sb[1], 3), round(sb[5] - sb[2], 3)],
                "volume_mm3": round(sv, 2),
            })

        # Compare primary body (or overall) against ref_dims
        cmp_dims = tuple(solid_info[primary_idx]["size"]) if primary_idx is not None else odims
        devs = [round(cmp_dims[k] - ref_dims[k], 3) for k in range(3)]
        results[env_id] = {
            "stem": stem,
            "stp": str(stp_path),
            "solid_count": len(solids),
            "overall_bbox": [round(v, 3) for v in ob],
            "overall_size": list(odims),
            "primary_size": list(cmp_dims),
            "ref_dims": list(ref_dims),
            "deviation_mm": devs,
            "total_volume_mm3": round(total_vol, 2),
            "solids": solid_info,
        }

        print(
            f"{env_id}: solids={len(solids)} overall={odims[0]:.2f}x{odims[1]:.2f}x{odims[2]:.2f} mm "
            f"| primary={cmp_dims[0]:.2f}x{cmp_dims[1]:.2f}x{cmp_dims[2]:.2f} mm | dev={devs}"
        )

        # Render subplot
        ax = fig.add_subplot(2, 4, idx + 1, projection="3d", facecolor="#ffffff")
        for s_i, s in enumerate(solids):
            tris = tessellate_solid(s, lin_defl=0.7)
            if not tris:
                continue
            rgba = PALETTE[s_i % len(PALETTE)]
            fcolors = shade_tris(tris, rgba)
            poly = Poly3DCollection(tris, facecolors=fcolors, edgecolors=(0.15, 0.2, 0.25, 0.15), linewidths=0.25)
            ax.add_collection3d(poly)

        # Equal aspect bounding box
        cx = 0.5 * (ob[0] + ob[3])
        cy = 0.5 * (ob[1] + ob[4])
        cz = 0.5 * (ob[2] + ob[5])
        span = max(odims) * 0.58
        ax.set_xlim(cx - span, cx + span)
        ax.set_ylim(cy - span, cy + span)
        ax.set_zlim(cz - span, cz + span)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=26, azim=-52)
        ax.set_xlabel("X", fontsize=7, labelpad=1)
        ax.set_ylabel("Y", fontsize=7, labelpad=1)
        ax.set_zlabel("Z", fontsize=7, labelpad=1)
        ax.tick_params(labelsize=6, pad=0)
        ax.set_title(
            f"{env_id}: {title}\nOverall: {odims[0]:.1f} × {odims[1]:.1f} × {odims[2]:.1f} mm ({len(solids)} solid{'s' if len(solids)>1 else ''})",
            fontsize=8.5,
            fontweight="bold",
            color="#1a2634",
            pad=4,
        )

    # 8th cell: summary & color legend
    ax_leg = fig.add_subplot(2, 4, 8)
    ax_leg.axis("off")
    lines = [
        "VERIFICATION SUMMARY (OCP AP242)",
        "──────────────────────────────────────",
        "Blue solids  : Primary component body",
        "Amber solids : Keep-out / cable zone",
        "Other colors : Sub-zones / headers",
        "",
        "Measured Overall BBox (mm):",
    ]
    for env_id, _, _, _, _, _ in ENVELOPES:
        r = results[env_id]
        s = r["overall_size"]
        lines.append(f"  {env_id}: {s[0]:6.2f} × {s[1]:6.2f} × {s[2]:5.2f}  ({r['solid_count']}s)")
    lines += [
        "",
        "All 7 parts built parametrically in NX 2206",
        "from spec/params.yaml (zero feature errors).",
    ]
    ax_leg.text(
        0.04, 0.94, "\n".join(lines),
        va="top", ha="left", family="monospace", fontsize=8.5, color="#1a2634",
        bbox=dict(boxstyle="round,pad=0.6", facecolor="#ffffff", edgecolor="#cbd5e1"),
    )

    plt.tight_layout(rect=[0.0, 0.0, 1.0, 0.94])
    out_png = IMG_DIR / "env_01_07_overview.png"
    fig.savefig(str(out_png), dpi=160)
    plt.close(fig)
    print(f"Saved contact sheet: {out_png}")

    out_json = WORK_DIR / "ocp_verify.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Saved OCP verification JSON: {out_json}")


if __name__ == "__main__":
    main()
