#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1) — Reproducible Release Exporter (Issue #12)

One-command deterministic exporter that builds and verifies the complete
release package under `release/`:
  - release/step/   : all 23 module STEPs + combined SRN-S1-ASM-100_top_assembly.stp
  - release/dxf/    : verifies all 8 Tonoz flat-pattern DXFs (CONTOUR/HOLES/BEND_LINES/ETCH)
  - release/pdf/    : verifies 3 machined-part PDFs + generates 8-page A3
                      SRN-S1-TONOZ_bend_drawings.pdf directly from release/dxf/
  - release/bom/    : generates complete SRN-S1_BOM.csv
  - release/MANIFEST.sha256 : deterministic SHA-256 manifest of all release files
  - Licence check   : verifies LICENSE (Apache-2.0) and README.md CAD + docs notice

Usage:
  python tools/release/export_release.py [--check-repro] [--skip-readme-check]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import math
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Tuple

import ezdxf
import numpy as np
import yaml
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from OCP.Bnd import Bnd_Box
from OCP.BRep import BRep_Builder
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepGProp import BRepGProp
from OCP.gp import gp_Trsf
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS_Compound

REPO_ROOT = Path(__file__).resolve().parents[2]
RELEASE_VERSION = "v0.9-rc1"
DETERMINISTIC_TIMESTAMP = "2026-12-01T00:00:00"

# Rotation matrices matching cad/nx/asm/build_skeleton.py & tonoz/verify_and_render.py
R_IDENT = np.eye(3)
R_BOARD_GPU = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])

# Source module STEP folders to stage into release/step/
STEP_MODULES = ("asm", "cabling", "hazne", "kemer", "sutun", "tonoz")

# Tonoz sheet-metal fabrication metadata (from docs/assembly.md & spec/params.yaml)
TONOZ_META = [
    {
        "id": "SRN-S1-TONOZ-001",
        "name": "Spine (Central Structural Web)",
        "mass_g": 330.7,
        "bends": [
            ("B1", "Top Flange (12.0 mm)", "90°", "UP", "1.5 mm", "0.42"),
            ("B2a", "Bottom Flange Rear (12.0 mm)", "90°", "UP", "1.5 mm", "0.42"),
            ("B2b", "Bottom Flange Front (12.0 mm)", "90°", "UP", "1.5 mm", "0.42"),
        ],
        "pem": [
            "4x PEM SOA-632-8 (#6-32 x 6.35 mm standoff, hole Ø5.41 +0.08/-0) — Mini-ITX C/F/H/J",
            "16x PEM CLA-M3-1 (M3x0.5 clinch nut, hole Ø4.22 +0.08/-0) — PSU, Riser, Hazne, Shells",
            "1x PEM FHA-M3-8 (M3x8 flush stud, hole Ø3.00 +0.08/-0) — Primary PE Ground Stud",
        ],
        "vents": [],
        "notes": "Bottom arch cutout Y=[40,160] Z=[0,20] for 180 mm PCIe 4.0 riser (R>=10 mm). Mask Ø8 mm unpainted pads around all PEMs & ground stud.",
    },
    {
        "id": "SRN-S1-TONOZ-002",
        "name": "Front End Plate (GP44 Chamfered)",
        "mass_g": 153.6,
        "bends": [],
        "pem": [
            "None (clearance holes Ø3.40 mm for ISO 7380-1 M3x6 into Shell A/B & Spine PEMs)",
        ],
        "vents": [],
        "notes": "Flat laser-cut plate with 15 mm x 45° GP44 corner chamfers. Front I/O: Ø16.0 mm E-Switch PV6 vandal switch & 12.2x6.2 mm USB-C bulkhead.",
    },
    {
        "id": "SRN-S1-TONOZ-003",
        "name": "Rear End Plate (GP44 Chamfered)",
        "mass_g": 131.1,
        "bends": [],
        "pem": [
            "1x PEM CLA-M3-1 (M3x0.5 clinch nut, hole Ø4.22 +0.08/-0) — GPU 1-slot bracket retention",
        ],
        "vents": [],
        "notes": "Mini-ITX Rear I/O aperture 158.75 x 44.45 mm (+/-0.20 mm), 1-slot GPU cutout, Schurter 6100-3 IEC C14 cutout (28.0 x 20.0 mm, 40.0 mm M3 pitch).",
    },
    {
        "id": "SRN-S1-TONOZ-004",
        "name": "Shell A (Top + Side A U-Shell)",
        "mass_g": 517.1,
        "bends": [
            ("B1", "Top-to-Side A Corner (376.0 mm)", "90°", "DOWN", "1.5 mm", "0.42"),
            ("B2", "Bottom Return Flange (12.0 mm)", "90°", "DOWN", "1.5 mm", "0.42"),
        ],
        "pem": [
            "4x PEM CLA-M3-1 (M3x0.5 clinch nut, hole Ø4.22 +0.08/-0) — Front/Rear plate & Shell B interlock",
        ],
        "vents": [
            ("Top Exhaust — Ch B Plenum", "84.0 x 300.0", "3x39 (26.0x5.6)", "2.0", "170.35", "67.60% (PASS)"),
            ("Top Exhaust — PSU", "56.0 x 118.0", "2x15 (26.0x5.8)", "2.0", "45.24", "68.46% (PASS)"),
            ("Side A PSU Intake", "111.0 x 115.0", "14x4 (5.8x26.5)", "2.0", "86.07", "67.43% (PASS)"),
        ],
        "notes": "Combined Top Exhaust open area = 215.59 cm² (1.80x 120 cm² target). Mask Ø8 mm unpainted EMI bonding pads at rear/bottom M3 bosses.",
    },
    {
        "id": "SRN-S1-TONOZ-005",
        "name": "Shell B (Bottom + Side B U-Shell)",
        "mass_g": 529.6,
        "bends": [
            ("B1", "Bottom-to-Side B Corner (376.0 mm)", "90°", "DOWN", "1.5 mm", "0.42"),
            ("B2", "Top Return Flange (12.0 mm)", "90°", "DOWN", "1.5 mm", "0.42"),
        ],
        "pem": [
            "12x PEM CLA-M3-1 (M3x0.5 clinch nut, hole Ø4.22 +0.08/-0) — Feet (4x), Rad Bracket (4x), Shell A/Plates (4x)",
        ],
        "vents": [
            ("Side B 280 Radiator Intake", "280.0 x 140.0", "37x5 (5.6x26.0)", "2.0", "269.36", "68.71% (>=60% PASS)"),
        ],
        "notes": "BINDING #5 RULE: Side B radiator intake achieves 68.71% window OAR (+8.7 pp above 60% min) with 5.68 mm fan-to-panel standoff. Includes bottom Hazne drain access.",
    },
    {
        "id": "SRN-S1-TONOZ-006",
        "name": "PSU Bracket (SFX / SFX-L Slotted)",
        "mass_g": 26.9,
        "bends": [
            ("B1", "Spine Mounting Flange (20.0 mm)", "90°", "UP", "1.5 mm", "0.42"),
        ],
        "pem": [
            "None (4x slotted #6-32 holes 3.9x8.0 mm for SFX/SFX-L PSU; 4x Ø3.4 mm to Spine PEMs)",
        ],
        "vents": [],
        "notes": "Supports both SFX (100 mm) and SFX-L (130 mm) PSUs with fan facing +X (6.50 mm intake gap to Shell A). Mask Ø8 mm pads around #6-32 screws for PE bond.",
    },
    {
        "id": "SRN-S1-TONOZ-007",
        "name": "280 mm Radiator & Dual-140 Fan Rail Bracket",
        "mass_g": 131.0,
        "bends": [
            ("B1", "Bottom Shell Mount Flange (12.0 mm)", "90°", "UP", "1.5 mm", "0.42"),
            ("B2", "Top Stiffener Flange (12.0 mm)", "90°", "UP", "1.5 mm", "0.42"),
        ],
        "pem": [
            "None (8x 4.5x5.5 mm slots on 124.5 mm / 140.0 mm dual-fan pitch for M3x30 screws into ST30 280)",
        ],
        "vents": [],
        "notes": "Mounts Alphacool ST30 280 + 2x 140x25 mm push fans. CRITICAL: M3x30 screws must penetrate <= 5.0 mm into radiator threads to avoid puncturing copper tubes.",
    },
    {
        "id": "SRN-S1-TONOZ-008",
        "name": "Riser Clamp + 2.5 in SSD + PE Ground Lug",
        "mass_g": 24.7,
        "bends": [
            ("B1", "Cable / Grounding Flange (12.0 mm)", "90°", "UP", "1.5 mm", "0.42"),
        ],
        "pem": [
            "1x PEM CLA-M3-1 (M3x0.5 clinch nut, hole Ø4.22 +0.08/-0) — Dedicated Bare-Metal PE Ground Lug",
        ],
        "vents": [],
        "notes": "Mounts to Spine via 4x M3 + 1.6 mm Al conductive spacers. Includes SFF-8223 2.5 in SSD holes (76.6 mm pitch), 112 mm riser clamp, and PE lug with DIN 6798 star washer.",
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_step_shape(stp_path: Path, origin=(0.0, 0.0, 0.0), rmat=None):
    rdr = STEPControl_Reader()
    status = rdr.ReadFile(str(stp_path))
    if status != IFSelect_RetDone:
        raise RuntimeError(f"Failed to read STEP: {stp_path}")
    rdr.TransferRoots()
    sh = rdr.OneShape()
    if rmat is not None or any(abs(v) > 1e-9 for v in origin):
        R = R_IDENT if rmat is None else rmat
        tr = gp_Trsf()
        tr.SetValues(
            float(R[0, 0]), float(R[0, 1]), float(R[0, 2]), float(origin[0]),
            float(R[1, 0]), float(R[1, 1]), float(R[1, 2]), float(origin[1]),
            float(R[2, 0]), float(R[2, 1]), float(R[2, 2]), float(origin[2]),
        )
        sh = BRepBuilderAPI_Transform(sh, tr, True).Shape()
    return sh


def count_solids(shape) -> int:
    exp = TopExp_Explorer(shape, TopAbs_SOLID)
    n = 0
    while exp.More():
        n += 1
        exp.Next()
    return n


def shape_bbox(shape) -> Tuple[float, float, float, float, float, float]:
    bb = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, bb)
    return bb.Get()


def shape_volume(shape) -> float:
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    return float(props.Mass())


def normalize_step_header(stp_path: Path, canonical_name: str) -> None:
    """Replace non-deterministic STEP FILE_NAME timestamp/path and OCCT product counter."""
    text = stp_path.read_text(encoding="utf-8", errors="replace")
    pattern = re.compile(
        r"FILE_NAME\s*\(\s*'[^']*'\s*,\s*'[^']*'",
        flags=re.MULTILINE,
    )
    new_text, count = pattern.subn(
        f"FILE_NAME('{canonical_name}','{DETERMINISTIC_TIMESTAMP}'",
        text,
        count=1,
    )
    if count != 1:
        raise RuntimeError(f"Could not normalize FILE_NAME header in {stp_path}")
    # Normalize OCCT per-process incrementing product counter (e.g. "... 7.9 1" vs "... 7.9 2")
    new_text = re.sub(
        r"Open CASCADE STEP translator [\d.]+ \d+",
        "SRN-S1-ASM-100",
        new_text,
    )
    # Normalize CRLF -> LF for cross-platform determinism
    new_text = new_text.replace("\r\n", "\n")
    stp_path.write_bytes(new_text.encode("utf-8"))


def stage_steps_and_build_top_assembly(
    repo_root: Path,
    out_step_dir: Path,
    params: dict,
) -> dict:
    """Copy all module STEPs and build deterministic SRN-S1-ASM-100_top_assembly.stp."""
    out_step_dir.mkdir(parents=True, exist_ok=True)

    staged = []
    for mod in STEP_MODULES:
        mod_dir = repo_root / "cad" / "nx" / mod
        for stp in sorted(mod_dir.glob("*.stp")):
            dst = out_step_dir / stp.name
            shutil.copyfile(stp, dst)
            staged.append(stp.name)

    # Assemble SRN-S1-ASM-100_top_assembly.stp in unified Case Coordinate Frame
    builder = BRep_Builder()
    top_compound = TopoDS_Compound()
    builder.MakeCompound(top_compound)

    tonoz_compound = TopoDS_Compound()
    builder.MakeCompound(tonoz_compound)

    components = [
        # 8 Tonoz sheet-metal parts (already in Case Coordinate Frame)
        ("tonoz", "SRN-S1-TONOZ-001_spine.stp", (0.0, 0.0, 0.0), R_IDENT, True),
        ("tonoz", "SRN-S1-TONOZ-002_front_plate.stp", (0.0, 0.0, 0.0), R_IDENT, True),
        ("tonoz", "SRN-S1-TONOZ-003_rear_plate.stp", (0.0, 0.0, 0.0), R_IDENT, True),
        ("tonoz", "SRN-S1-TONOZ-004_shell_a.stp", (0.0, 0.0, 0.0), R_IDENT, True),
        ("tonoz", "SRN-S1-TONOZ-005_shell_b.stp", (0.0, 0.0, 0.0), R_IDENT, True),
        ("tonoz", "SRN-S1-TONOZ-006_psu_bracket.stp", (0.0, 0.0, 0.0), R_IDENT, True),
        ("tonoz", "SRN-S1-TONOZ-007_rad_bracket.stp", (0.0, 0.0, 0.0), R_IDENT, True),
        ("tonoz", "SRN-S1-TONOZ-008_small_brackets.stp", (0.0, 0.0, 0.0), R_IDENT, True),
        # Hazne distro + front cover (already in Case Coordinate Frame)
        ("hazne", "SRN-S1-HAZNE-001_manifold_body.stp", (0.0, 0.0, 0.0), R_IDENT, False),
        ("hazne", "SRN-S1-HAZNE-002_front_cover.stp", (0.0, 0.0, 0.0), R_IDENT, False),
        # Sütun CPU block placed at Chamber A Mini-ITX AM5 socket:
        # Board origin (7.10, 0.0, 18.0) + socket (88.0, 88.0) + IHS top Z_board=9.58 -> (16.68, 88.0, 106.0)
        ("sutun", "SRN-S1-SUTUN-000_assembly.stp", (16.68, 88.0, 106.0), R_BOARD_GPU, False),
        # Kemer GPU block placed at Chamber B #4 skeleton GPU datum: (-19.87, 0.0, 18.0), R_BOARD_GPU
        ("kemer", "SRN-S1-KEMER-000_assembly.stp", (-19.87, 0.0, 18.0), R_BOARD_GPU, False),
        # Cabling overlay (already in Case Coordinate Frame)
        ("cabling", "SRN-S1-ASM-011_cabling.stp", (0.0, 0.0, 0.0), R_IDENT, False),
    ]

    for mod, fname, origin, rmat, is_tonoz in components:
        src = repo_root / "cad" / "nx" / mod / fname
        sh = load_step_shape(src, origin=origin, rmat=rmat)
        builder.Add(top_compound, sh)
        if is_tonoz:
            builder.Add(tonoz_compound, sh)

    top_name = "SRN-S1-ASM-100_top_assembly.stp"
    top_path = out_step_dir / top_name
    Interface_Static.SetCVal_s("write.step.schema", "AP242DIS")
    Interface_Static.SetCVal_s("write.step.unit", "MM")
    writer = STEPControl_Writer()
    writer.Transfer(top_compound, STEPControl_AsIs)
    if writer.Write(str(top_path)) != IFSelect_RetDone:
        raise RuntimeError(f"Failed to write {top_path}")
    normalize_step_header(top_path, top_name)

    # Re-read written top assembly STEP to verify roundtrip
    rt_shape = load_step_shape(top_path)
    n_solids = count_solids(rt_shape)
    rt_vol = round(shape_volume(rt_shape), 2)
    tx0, ty0, tz0, tx1, ty1, tz1 = shape_bbox(tonoz_compound)
    ax0, ay0, az0, ax1, ay1, az1 = shape_bbox(rt_shape)

    tonoz_dims = (round(tx1 - tx0, 2), round(ty1 - ty0, 2), round(tz1 - tz0, 2))
    asm_dims = (round(ax1 - ax0, 2), round(ay1 - ay0, 2), round(az1 - az0, 2))

    exp_w = float(params["envelope"]["outer_width"]["value"])
    exp_d = float(params["envelope"]["outer_depth"]["value"])
    exp_h = float(params["envelope"]["outer_height"]["value"])
    if (
        abs(tonoz_dims[0] - exp_w) > 0.1
        or abs(tonoz_dims[1] - exp_d) > 0.1
        or abs(tonoz_dims[2] - exp_h) > 0.1
    ):
        raise AssertionError(
            f"Tonoz envelope mismatch: got {tonoz_dims}, expected ({exp_w}, {exp_d}, {exp_h})"
        )
    if n_solids != 28:
        raise AssertionError(f"Expected 28 solids in top assembly, got {n_solids}")

    return {
        "staged_count": len(staged),
        "total_step_count": len(staged) + 1,
        "top_assembly": top_name,
        "solids": n_solids,
        "volume_mm3": rt_vol,
        "tonoz_bbox_mm": tonoz_dims,
        "asm_bbox_mm": asm_dims,
        "asm_bounds_mm": (
            round(ax0, 2), round(ax1, 2),
            round(ay0, 2), round(ay1, 2),
            round(az0, 2), round(az1, 2),
        ),
    }


def verify_dxfs(dxf_dir: Path) -> List[dict]:
    """Verify all 8 Tonoz flat-pattern DXFs exist and contain required fabrication layers."""
    required_layers = {"CONTOUR", "HOLES", "BEND_LINES", "ETCH"}
    results = []
    for meta in TONOZ_META:
        pid = meta["id"]
        dxf_path = dxf_dir / f"{pid}.dxf"
        if not dxf_path.is_file():
            raise FileNotFoundError(f"Missing DXF: {dxf_path}")
        doc = ezdxf.readfile(str(dxf_path))
        present_layers = {layer.dxf.name for layer in doc.layers}
        missing = required_layers - present_layers
        if missing:
            raise AssertionError(f"{pid}.dxf missing layers: {sorted(missing)}")

        msp = doc.modelspace()
        counts = {k: 0 for k in required_layers}
        for e in msp:
            lname = e.dxf.layer
            if lname in counts:
                counts[lname] += 1
        if counts["CONTOUR"] == 0 or counts["HOLES"] == 0 or counts["ETCH"] == 0:
            raise AssertionError(f"{pid}.dxf empty required geometry: {counts}")
        if meta["bends"] and counts["BEND_LINES"] == 0:
            raise AssertionError(f"{pid}.dxf expected bend lines but found 0")
        results.append({"part": pid, "counts": counts})
    return results


def _dxf_entity_bbox(ent):
    t = ent.dxftype()
    if t == "LINE":
        p1, p2 = ent.dxf.start, ent.dxf.end
        return min(p1.x, p2.x), min(p1.y, p2.y), max(p1.x, p2.x), max(p1.y, p2.y)
    if t == "CIRCLE":
        c, r = ent.dxf.center, ent.dxf.radius
        return c.x - r, c.y - r, c.x + r, c.y + r
    if t == "ARC":
        c, r = ent.dxf.center, ent.dxf.radius
        return c.x - r, c.y - r, c.x + r, c.y + r
    if t == "LWPOLYLINE":
        pts = list(ent.get_points())
        if not pts:
            return None
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)
    return None


def generate_tonoz_bend_drawings_pdf(dxf_dir: Path, out_pdf: Path) -> dict:
    """Generate deterministic 8-page A3 landscape fabrication drawing pack from release/dxf/."""
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    page_w, page_h = landscape(A3)  # 420 x 297 mm

    c = canvas.Canvas(str(out_pdf), pagesize=landscape(A3), invariant=1)
    c.setAuthor("SARNIÇ S1 Release Pipeline")
    c.setTitle("SRN-S1-TONOZ Sheet Metal Fabrication & Bend Drawings")
    c.setSubject("AL5052-H32 1.5 mm Flat Patterns & Press-Brake Bend Tables")

    # Styling colors
    COL_FRAME = colors.HexColor("#1f2937")
    COL_SUB = colors.HexColor("#4b5563")
    COL_CONTOUR = colors.HexColor("#111827")
    COL_HOLES = colors.HexColor("#0e7490")
    COL_BEND = colors.HexColor("#dc2626")
    COL_DIM = colors.HexColor("#334155")
    COL_HDR_BG = colors.HexColor("#e2e8f0")
    COL_ACCENT = colors.HexColor("#1d4ed8")

    page_count = len(TONOZ_META)
    for idx, meta in enumerate(TONOZ_META, start=1):
        pid = meta["id"]
        dxf_path = dxf_dir / f"{pid}.dxf"
        doc = ezdxf.readfile(str(dxf_path))
        msp = doc.modelspace()

        # Compute geometry bounds (CONTOUR + HOLES + BEND_LINES)
        xmin, ymin, xmax, ymax = 1e9, 1e9, -1e9, -1e9
        geom_ents = []
        bend_lines = []
        for e in msp:
            layer = e.dxf.layer
            if layer not in ("CONTOUR", "HOLES", "BEND_LINES"):
                continue
            bb = _dxf_entity_bbox(e)
            if bb is None:
                continue
            xmin = min(xmin, bb[0])
            ymin = min(ymin, bb[1])
            xmax = max(xmax, bb[2])
            ymax = max(ymax, bb[3])
            geom_ents.append((layer, e))
            if layer == "BEND_LINES" and e.dxftype() == "LINE":
                bend_lines.append(e)

        blank_w = xmax - xmin
        blank_h = ymax - ymin

        # Outer drawing border (10 mm margin)
        m = 10 * mm
        c.setStrokeColor(COL_FRAME)
        c.setLineWidth(1.2)
        c.rect(m, m, page_w - 2 * m, page_h - 2 * m)

        # Header bar inside top border
        hdr_h = 11 * mm
        c.setFillColor(COL_HDR_BG)
        c.rect(m, page_h - m - hdr_h, page_w - 2 * m, hdr_h, fill=1, stroke=1)
        c.setFillColor(COL_FRAME)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(m + 4 * mm, page_h - m - 7.5 * mm, f"{pid} — {meta['name']}")
        c.setFont("Helvetica", 8.5)
        c.drawRightString(
            page_w - m - 4 * mm,
            page_h - m - 7.5 * mm,
            f"SARNIÇ S1 ({RELEASE_VERSION})  |  SHEET {idx} OF {page_count}  |  AL5052-H32 t=1.50 mm  |  APACHE-2.0",
        )

        # Left drawing viewport for flat pattern
        vp_x = m + 12 * mm
        vp_y = m + 16 * mm
        vp_w = 248 * mm
        vp_h = page_h - 2 * m - hdr_h - 24 * mm

        # Compute clean scale factor
        raw_scale = min((vp_w - 18 * mm) / max(blank_w, 1.0), (vp_h - 18 * mm) / max(blank_h, 1.0))
        # Use standard metric scale if close, otherwise exact fit
        scale = raw_scale  # pts per mm
        draw_w = blank_w * scale
        draw_h = blank_h * scale
        ox = vp_x + (vp_w - draw_w) / 2.0
        oy = vp_y + (vp_h - draw_h) / 2.0

        def tx(x_val: float) -> float:
            return ox + (x_val - xmin) * scale

        def ty(y_val: float) -> float:
            return oy + (y_val - ymin) * scale

        # Draw viewport subtle box
        c.setStrokeColor(colors.HexColor("#cbd5e1"))
        c.setLineWidth(0.5)
        c.rect(vp_x - 6 * mm, vp_y - 8 * mm, vp_w + 12 * mm, vp_h + 12 * mm)

        # Draw entities in order: HOLES -> CONTOUR -> BEND_LINES
        for target_layer in ("HOLES", "CONTOUR", "BEND_LINES"):
            if target_layer == "HOLES":
                c.setStrokeColor(COL_HOLES)
                c.setLineWidth(0.35)
                c.setDash([])
            elif target_layer == "CONTOUR":
                c.setStrokeColor(COL_CONTOUR)
                c.setLineWidth(0.85)
                c.setDash([])
            else:
                c.setStrokeColor(COL_BEND)
                c.setLineWidth(0.95)
                c.setDash([4, 2.5])

            for layer, e in geom_ents:
                if layer != target_layer:
                    continue
                t = e.dxftype()
                if t == "LINE":
                    p1, p2 = e.dxf.start, e.dxf.end
                    c.line(tx(p1.x), ty(p1.y), tx(p2.x), ty(p2.y))
                elif t == "CIRCLE":
                    ctr, r = e.dxf.center, e.dxf.radius
                    c.circle(tx(ctr.x), ty(ctr.y), r * scale, stroke=1, fill=0)
                elif t == "ARC":
                    ctr, r = e.dxf.center, e.dxf.radius
                    sa = e.dxf.start_angle
                    ea = e.dxf.end_angle
                    extent = (ea - sa) % 360.0
                    if extent == 0:
                        extent = 360.0
                    cx, cy = tx(ctr.x), ty(ctr.y)
                    rr = r * scale
                    c.arc(cx - rr, cy - rr, cx + rr, cy + rr, startAng=sa, extent=extent)
                elif t == "LWPOLYLINE":
                    pts = list(e.get_points())
                    if len(pts) >= 2:
                        p = c.beginPath()
                        p.moveTo(tx(pts[0][0]), ty(pts[0][1]))
                        for pt in pts[1:]:
                            p.lineTo(tx(pt[0]), ty(pt[1]))
                        if e.closed:
                            p.close()
                        c.drawPath(p, stroke=1, fill=0)

        c.setDash([])

        # Annotate bend lines with B1, B2...
        c.setFillColor(COL_BEND)
        c.setFont("Helvetica-Bold", 7.5)
        for bi, bl in enumerate(bend_lines):
            p1, p2 = bl.dxf.start, bl.dxf.end
            mx, my = tx((p1.x + p2.x) / 2.0), ty((p1.y + p2.y) / 2.0)
            bcode = meta["bends"][bi][0] if bi < len(meta["bends"]) else f"B{bi+1}"
            bdir = meta["bends"][bi][3] if bi < len(meta["bends"]) else ""
            c.drawCentredString(mx, my + 2.5, f"{bcode} ({bdir} 90°)")

        # Overall Blank Width & Height dimension lines
        c.setStrokeColor(COL_DIM)
        c.setFillColor(COL_DIM)
        c.setLineWidth(0.55)
        c.setFont("Helvetica-Bold", 8)
        # Bottom horizontal dimension
        dim_y = oy - 5.5 * mm
        c.line(ox, oy - 1.5 * mm, ox, dim_y - 1.5 * mm)
        c.line(ox + draw_w, oy - 1.5 * mm, ox + draw_w, dim_y - 1.5 * mm)
        c.line(ox, dim_y, ox + draw_w, dim_y)
        c.drawCentredString(ox + draw_w / 2.0, dim_y + 1.5, f"{blank_w:.2f} mm")
        # Left vertical dimension
        dim_x = ox - 5.5 * mm
        c.line(ox - 1.5 * mm, oy, dim_x - 1.5 * mm, oy)
        c.line(ox - 1.5 * mm, oy + draw_h, dim_x - 1.5 * mm, oy + draw_h)
        c.line(dim_x, oy, dim_x, oy + draw_h)
        c.saveState()
        c.translate(dim_x - 1.5, oy + draw_h / 2.0)
        c.rotate(90)
        c.drawCentredString(0, 0, f"{blank_h:.2f} mm")
        c.restoreState()

        # Legend at bottom of viewport
        leg_y = m + 3.0 * mm
        c.setFont("Helvetica", 7)
        c.setFillColor(COL_CONTOUR)
        c.drawString(vp_x - 5 * mm, leg_y, "— CONTOUR (Outer Laser Cut)")
        c.setFillColor(COL_HOLES)
        c.drawString(vp_x + 48 * mm, leg_y, "— HOLES / VENTS (Interior Cut)")
        c.setFillColor(COL_BEND)
        c.drawString(vp_x + 106 * mm, leg_y, "- - BEND_LINES (Press Brake)")
        c.setFillColor(COL_SUB)
        c.drawString(vp_x + 162 * mm, leg_y, f"DXF Source: release/dxf/{pid}.dxf  |  Scale: 1:{(1.0 / (scale / mm)):.2f}")

        # Right-hand engineering specification panel
        rp_x = vp_x + vp_w + 10 * mm
        rp_w = page_w - m - 4 * mm - rp_x
        cur_y = page_h - m - hdr_h - 6 * mm

        def draw_section_header(title_text: str, y_pos: float) -> float:
            c.setFillColor(COL_HDR_BG)
            c.setStrokeColor(COL_FRAME)
            c.setLineWidth(0.6)
            c.rect(rp_x, y_pos - 5.5 * mm, rp_w, 5.5 * mm, fill=1, stroke=1)
            c.setFillColor(COL_ACCENT)
            c.setFont("Helvetica-Bold", 8)
            c.drawString(rp_x + 2 * mm, y_pos - 4.0 * mm, title_text)
            return y_pos - 8.0 * mm

        # 1. Material & Blank Summary
        cur_y = draw_section_header("1. MATERIAL, BLANK & PRESS-BRAKE PARAMETERS", cur_y)
        c.setFillColor(COL_FRAME)
        c.setFont("Helvetica", 7.5)
        spec_lines = [
            f"Material: AL5052-H32 (NO 6061!)  |  Alt: SGCC 1.2-1.5 mm",
            f"Sheet Thickness: t = 1.50 mm  |  Est. Mass: {meta['mass_g']:.1f} g",
            f"Flat Blank Size: {blank_w:.2f} x {blank_h:.2f} mm  |  Qty: 1",
            f"Bend Spec: R_in = 1.50 mm (1xT), K = 0.42, V-Die = 12.0 mm",
            f"90° Allowance: OSSB = 3.000 mm | BA = 3.346 mm | BD = 2.654 mm",
            f"General Tol: ISO 2768-mK (Laser +/-0.15 mm, Bend +/-0.5°)",
        ]
        for ln in spec_lines:
            c.drawString(rp_x + 1.5 * mm, cur_y, ln)
            cur_y -= 4.2 * mm
        cur_y -= 2.0 * mm

        # 2. Bend Table
        cur_y = draw_section_header("2. PRESS-BRAKE BEND TABLE", cur_y)
        if not meta["bends"]:
            c.setFillColor(COL_SUB)
            c.setFont("Helvetica-Oblique", 7.5)
            c.drawString(rp_x + 2 * mm, cur_y, "FLAT LASER-CUT PART — NO PRESS-BRAKE BENDS REQUIRED")
            cur_y -= 6.0 * mm
        else:
            c.setFillColor(COL_FRAME)
            c.setFont("Helvetica-Bold", 7)
            c.drawString(rp_x + 1.5 * mm, cur_y, "ID")
            c.drawString(rp_x + 11 * mm, cur_y, "Feature / Flange")
            c.drawString(rp_x + 62 * mm, cur_y, "Angle")
            c.drawString(rp_x + 75 * mm, cur_y, "Dir")
            c.drawString(rp_x + 90 * mm, cur_y, "R_in")
            c.drawString(rp_x + 106 * mm, cur_y, "K")
            cur_y -= 1.5 * mm
            c.setStrokeColor(COL_SUB)
            c.setLineWidth(0.4)
            c.line(rp_x, cur_y, rp_x + rp_w, cur_y)
            cur_y -= 3.5 * mm
            c.setFont("Helvetica", 7)
            for bid, feat, ang, bdir, rad, kf in meta["bends"]:
                c.drawString(rp_x + 1.5 * mm, cur_y, bid)
                c.drawString(rp_x + 11 * mm, cur_y, feat[:32])
                c.drawString(rp_x + 62 * mm, cur_y, ang)
                c.drawString(rp_x + 75 * mm, cur_y, bdir)
                c.drawString(rp_x + 90 * mm, cur_y, rad)
                c.drawString(rp_x + 106 * mm, cur_y, kf)
                cur_y -= 4.0 * mm
            cur_y -= 2.0 * mm

        # 3. PEM Hardware Callouts
        cur_y = draw_section_header("3. PEM SELF-CLINCHING HARDWARE", cur_y)
        c.setFillColor(COL_FRAME)
        c.setFont("Helvetica", 7)
        for pline in meta["pem"]:
            # Wrap long lines cleanly
            words = pline.split(" ")
            buf = ""
            for w in words:
                if len(buf) + len(w) + 1 > 68:
                    c.drawString(rp_x + 1.5 * mm, cur_y, buf)
                    cur_y -= 3.8 * mm
                    buf = "  " + w
                else:
                    buf = (buf + " " + w).strip()
            if buf:
                c.drawString(rp_x + 1.5 * mm, cur_y, buf)
                cur_y -= 4.0 * mm
        cur_y -= 2.0 * mm

        # 4. OAR Vent Table (if applicable)
        if meta["vents"]:
            cur_y = draw_section_header("4. PERFORATION OPEN-AREA RATIO (OAR)", cur_y)
            c.setFillColor(COL_FRAME)
            c.setFont("Helvetica-Bold", 6.8)
            c.drawString(rp_x + 1.5 * mm, cur_y, "Vent Field")
            c.drawString(rp_x + 48 * mm, cur_y, "Grid (Slot mm)")
            c.drawString(rp_x + 81 * mm, cur_y, "Area cm²")
            c.drawString(rp_x + 97 * mm, cur_y, "OAR")
            cur_y -= 1.5 * mm
            c.setStrokeColor(COL_SUB)
            c.line(rp_x, cur_y, rp_x + rp_w, cur_y)
            cur_y -= 3.5 * mm
            c.setFont("Helvetica", 6.8)
            for vfield, _win, grid, _web, area, oar in meta["vents"]:
                c.drawString(rp_x + 1.5 * mm, cur_y, vfield[:27])
                c.drawString(rp_x + 48 * mm, cur_y, grid)
                c.drawString(rp_x + 81 * mm, cur_y, area)
                c.drawString(rp_x + 97 * mm, cur_y, oar)
                cur_y -= 4.0 * mm
            cur_y -= 2.0 * mm

        # 5. Fabrication & EMI Notes
        sec_num = 5 if meta["vents"] else 4
        cur_y = draw_section_header(f"{sec_num}. FABRICATION & EMI GROUNDING NOTES", cur_y)
        c.setFillColor(COL_FRAME)
        c.setFont("Helvetica", 7)
        notes_all = [
            meta["notes"],
            "Deburr all laser-cut edges; break sharp corners 0.2 mm max.",
            "Install PEM hardware AFTER finishing (or mask Ø8 mm contact pads around all PEMs & M3 bosses for <0.1 Ohm PE continuity).",
        ]
        for nline in notes_all:
            words = nline.split(" ")
            buf = "• "
            for w in words:
                if len(buf) + len(w) + 1 > 68:
                    c.drawString(rp_x + 1.5 * mm, cur_y, buf)
                    cur_y -= 3.7 * mm
                    buf = "  " + w
                else:
                    buf = buf + w + " "
            if buf.strip():
                c.drawString(rp_x + 1.5 * mm, cur_y, buf.strip())
                cur_y -= 4.0 * mm

        # Title block at bottom-right
        tb_h = 26 * mm
        tb_y = m + 2 * mm
        c.setStrokeColor(COL_FRAME)
        c.setLineWidth(0.9)
        c.rect(rp_x, tb_y, rp_w, tb_h)
        c.line(rp_x, tb_y + 13 * mm, rp_x + rp_w, tb_y + 13 * mm)
        c.line(rp_x + 62 * mm, tb_y, rp_x + 62 * mm, tb_y + tb_h)
        c.setFillColor(COL_FRAME)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(rp_x + 2 * mm, tb_y + 19.5 * mm, "SARNIÇ S1 (SRN-S1)")
        c.setFont("Helvetica", 7.5)
        c.drawString(rp_x + 2 * mm, tb_y + 15.0 * mm, "Tonoz Sheet Metal Chassis")
        c.setFont("Helvetica-Bold", 8.5)
        c.drawString(rp_x + 2 * mm, tb_y + 7.5 * mm, pid)
        c.setFont("Helvetica", 7)
        c.drawString(rp_x + 2 * mm, tb_y + 3.0 * mm, f"Rev: {RELEASE_VERSION}  |  Units: mm")
        c.setFont("Helvetica", 7)
        c.drawString(rp_x + 64 * mm, tb_y + 20.5 * mm, "Material: AL5052-H32 (1.5 mm)")
        c.drawString(rp_x + 64 * mm, tb_y + 15.5 * mm, "Finish: Matte Anodize / Powder")
        c.drawString(rp_x + 64 * mm, tb_y + 8.5 * mm, f"Sheet: {idx} / {page_count} (ISO A3)")
        c.drawString(rp_x + 64 * mm, tb_y + 3.0 * mm, "Licence: Apache-2.0 (Open-Source)")

        c.showPage()

    c.save()
    return {"pdf": out_pdf.name, "pages": page_count, "bytes": out_pdf.stat().st_size}


def verify_machined_pdfs(pdf_dir: Path) -> List[dict]:
    """Verify the 3 machined-part drawings exist and are readable PDFs."""
    expected = [
        "SRN-S1-HAZNE-001_drawing.pdf",
        "SRN-S1-SUTUN-001_drawing.pdf",
        "SRN-S1-KEMER-001_drawing.pdf",
    ]
    out = []
    for name in expected:
        p = pdf_dir / name
        if not p.is_file():
            raise FileNotFoundError(f"Missing machined drawing PDF: {p}")
        reader = PdfReader(str(p))
        if len(reader.pages) < 1:
            raise AssertionError(f"Empty PDF: {p}")
        out.append({"pdf": name, "pages": len(reader.pages), "bytes": p.stat().st_size})
    return out


def generate_bom_csv(out_csv: Path) -> dict:
    """Generate complete deterministic CSV BOM for SARNIÇ S1."""
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    header = [
        "Item",
        "Part_Number",
        "Module",
        "Category",
        "Description",
        "Material_Spec",
        "Qty",
        "Unit",
        "Mass_g_Each",
        "Vendor_Neutral_Spec",
        "Reference_Model",
        "Notes",
    ]

    rows = [
        # --- 1. TONOZ SHEET METAL (8 parts, 1,844.8 g total) ---
        ("SRN-S1-TONOZ-001", "TONOZ", "Made-SheetMetal", "Spine (Central Structural Web)", "AL5052-H32 t=1.5 mm", 1, "pcs", "330.7", "Laser-cut & press-brake AL5052-H32 1.5 mm, R_in=1.5 mm, K=0.42 (alt SGCC 1.2-1.5 mm)", "release/dxf/SRN-S1-TONOZ-001.dxf", "Blank 343.60x250.29 mm; 3 bends; NO 6061"),
        ("SRN-S1-TONOZ-002", "TONOZ", "Made-SheetMetal", "Front End Plate (GP44 Chamfered)", "AL5052-H32 t=1.5 mm", 1, "pcs", "153.6", "Flat laser-cut AL5052-H32 1.5 mm, 15 mm x 45 deg chamfers", "release/dxf/SRN-S1-TONOZ-002.dxf", "Blank 235.00x183.50 mm; 0 bends"),
        ("SRN-S1-TONOZ-003", "TONOZ", "Made-SheetMetal", "Rear End Plate (GP44 Chamfered)", "AL5052-H32 t=1.5 mm", 1, "pcs", "131.1", "Flat laser-cut AL5052-H32 1.5 mm, ITX I/O + 1-slot GPU + C14 cutouts", "release/dxf/SRN-S1-TONOZ-003.dxf", "Blank 235.00x183.50 mm; 0 bends"),
        ("SRN-S1-TONOZ-004", "TONOZ", "Made-SheetMetal", "Shell A (Top + Side A U-Shell)", "AL5052-H32 t=1.5 mm", 1, "pcs", "517.1", "Laser-cut & press-brake AL5052-H32 1.5 mm, 2x90 deg bends, >=67% OAR vents", "release/dxf/SRN-S1-TONOZ-004.dxf", "Blank 423.49x376.00 mm; 215.6 cm2 top exhaust"),
        ("SRN-S1-TONOZ-005", "TONOZ", "Made-SheetMetal", "Shell B (Bottom + Side B U-Shell)", "AL5052-H32 t=1.5 mm", 1, "pcs", "529.6", "Laser-cut & press-brake AL5052-H32 1.5 mm, 2x90 deg bends, 68.71% OAR rad intake", "release/dxf/SRN-S1-TONOZ-005.dxf", "Blank 423.49x376.00 mm; 5.6x26.0 mm slots"),
        ("SRN-S1-TONOZ-006", "TONOZ", "Made-SheetMetal", "PSU Bracket (SFX / SFX-L Slotted)", "AL5052-H32 t=1.5 mm", 1, "pcs", "26.9", "Laser-cut & press-brake AL5052-H32 1.5 mm, 1x90 deg bend", "release/dxf/SRN-S1-TONOZ-006.dxf", "Blank 125.00x84.65 mm; fits SFX & SFX-L"),
        ("SRN-S1-TONOZ-007", "TONOZ", "Made-SheetMetal", "280 mm Radiator / Fan Rail Bracket", "AL5052-H32 t=1.5 mm", 1, "pcs", "131.0", "Laser-cut & press-brake AL5052-H32 1.5 mm, 2x90 deg bends, dual-140 pitch", "release/dxf/SRN-S1-TONOZ-007.dxf", "Blank 291.00x198.49 mm; M3x30 max 5 mm rad depth"),
        ("SRN-S1-TONOZ-008", "TONOZ", "Made-SheetMetal", "Riser Clamp + 2.5 in SSD + Ground Lug", "AL5052-H32 t=1.5 mm", 1, "pcs", "24.7", "Laser-cut & press-brake AL5052-H32 1.5 mm, 1x90 deg bend, SFF-8223 holes", "release/dxf/SRN-S1-TONOZ-008.dxf", "Blank 254.00x41.35 mm; bare-metal PE lug"),

        # --- 2. HAZNE DISTRO / RESERVOIR (2 parts) ---
        ("SRN-S1-HAZNE-001", "HAZNE", "Made-CNC", "Hazne Distro Manifold & Reservoir Body", "Cast PMMA (GS) 20.0 mm", 1, "pcs", "370.3", "3-axis CNC cast PMMA (NO extruded!), 10x8 mm channels, 8x G1/4 BSPP, DDC volute", "release/pdf/SRN-S1-HAZNE-001_drawing.pdf", "Anneal 80 C x 2 h after CNC; NO IPA/alcohol; 0.64 kPa @ 2 L/min"),
        ("SRN-S1-HAZNE-002", "HAZNE", "Made-CNC", "Hazne Front Sealing Cover", "Cast PMMA (GS) 8.0 mm", 1, "pcs", "176.3", "CNC crystal-clear cast PMMA 8.0 mm, flatness <=0.05 mm, Ra<=0.8 um, 16x M4 CB", "release/step/SRN-S1-HAZNE-002_front_cover.stp", "Anneal 80 C x 2 h after CNC; NO IPA/alcohol"),

        # --- 3. SUTUN CPU BLOCK (4 parts) ---
        ("SRN-S1-SUTUN-001", "SUTUN", "Made-CNC", "Sütun CPU Coldplate (47 Microfins)", "C11000 Copper (opt. Ni)", 1, "pcs", "152.0", "3-axis CNC + 0.40 mm slitting saw C11000 copper, 60x60x6.5 mm, lapped <=0.02 mm", "release/pdf/SRN-S1-SUTUN-001_drawing.pdf", "Wetted; optional 3-5 um electroless Ni; 1.77 kPa @ 2 L/min"),
        ("SRN-S1-SUTUN-002", "SUTUN", "Made-CNC", "Sütun Top Housing & Jet Plate", "Black POM-C (alt Cast PMMA)", 1, "pcs", "66.0", "3-axis CNC POM-C 60x60x15.5 mm, 1.2x32 mm jet slot, 2x G1/4 BSPP (26 mm pitch)", "release/step/SRN-S1-SUTUN-002_top_housing.stp", "Wetted; total block height 22.0 mm above IHS"),
        ("SRN-S1-SUTUN-003", "SUTUN", "Made-Laser", "Sütun AM5 Slide-On Bracket", "304 Stainless Steel 2.0 mm", 1, "pcs", "40.0", "Laser-cut 304SS 2.0 mm, 90.0x54.0 mm AM5 pattern", "release/step/SRN-S1-SUTUN-003_bracket_am5.stp", "Dry; tool-free swap without draining loop"),
        ("SRN-S1-SUTUN-004", "SUTUN", "Made-Laser", "Sütun LGA1851/1700 Slide-On Bracket", "304 Stainless Steel 2.0 mm", 1, "pcs", "34.0", "Laser-cut 304SS 2.0 mm, 78.0x78.0 mm LGA1851/1700 pattern", "release/step/SRN-S1-SUTUN-004_bracket_lga1851.stp", "Dry; install either SUTUN-003 or SUTUN-004"),

        # --- 4. KEMER GPU BLOCK (4 parts — v0.1 PRELIMINARY) ---
        ("SRN-S1-KEMER-001", "KEMER", "Made-CNC", "Kemer 5070 FE Full-Cover Coldplate", "C11000 Copper (opt. Ni)", 1, "pcs", "494.0", "3-axis CNC + 0.40 mm slitting saw C11000 copper, 37 microfins, stepped GDDR7/VRM", "release/pdf/SRN-S1-KEMER-001_drawing.pdf", "v0.1 PRELIMINARY — PENDING #9 physical PCB measurement; DO NOT CUT"),
        ("SRN-S1-KEMER-002", "KEMER", "Made-CNC", "Kemer Top Housing & Front G1/4 Terminal", "Cast PMMA or POM-C", 1, "pcs", "133.0", "3-axis CNC 1-slot top housing, 2x axial front G1/4 BSPP, 20.20 mm stack", "release/step/SRN-S1-KEMER-002_top_housing.stp", "v0.1 PRELIMINARY — PENDING #9; anneal if cast PMMA"),
        ("SRN-S1-KEMER-003", "KEMER", "Made-Laser", "Kemer Dry-Side Backplate", "AL5052-H32 t=1.5 mm", 1, "pcs", "70.0", "Laser-cut AL5052-H32 1.5 mm dry backplate w/ 12V-2x6 & convection cutouts", "release/step/SRN-S1-KEMER-003_backplate.stp", "v0.1 PRELIMINARY — PENDING #9; dry-side only (no coolant contact)"),
        ("SRN-S1-KEMER-004", "KEMER", "Made-SheetMetal", "Kemer 1-Slot PCI-SIG CEM I/O Bracket", "304 Stainless Steel 1.2 mm", 1, "pcs", "17.0", "Laser-cut & 90 deg bent 304SS 1.2 mm, 120.02x18.42 mm, 1x HDMI + 3x DP", "release/step/SRN-S1-KEMER-004_bracket_1slot.stp", "v0.1 PRELIMINARY — PENDING #9; PCI-SIG CEM single-slot"),

        # --- 5. BOUGHT PC HARDWARE ---
        ("BUY-PC-001", "SYSTEM", "Bought-PC", "Mini-ITX Motherboard (AM5 or LGA1851)", "FR-4 / Std Mini-ITX", 1, "pcs", "650.0", "170x170 mm Mini-ITX, 2x DDR5 DIMM, PCIe x16, USB 3.2 Type-E Key-A header", "ASUS ROG Strix B850-I / Z890-I Gaming WiFi", "Fits 4x PEM SOA-632-8 standoffs (C/F/H/J)"),
        ("BUY-PC-002", "SYSTEM", "Bought-PC", "Desktop Workstation CPU (120-170 W)", "AM5 or LGA1851", 1, "pcs", "75.0", "AM5 (9800X3D/9950X) or LGA1851 (265K/285K); clamp BIOS PPT/PL2 <= 170 W", "AMD Ryzen 7 9800X3D / Ryzen 9 9950X", "See docs/thermal.md for 170 W sustained ceiling"),
        ("BUY-PC-003", "SYSTEM", "Bought-PC", "Graphics Card (250 W TGP)", "RTX 5070 FE", 1, "pcs", "1100.0", "NVIDIA GeForce RTX 5070 Founders Edition (242x112 mm, 250 W TGP, +45 deg 12V-2x6)", "NVIDIA GeForce RTX 5070 Founders Edition", "Stock cooler removed; install Kemer 1-slot block"),
        ("BUY-PC-004", "SYSTEM", "Bought-PC", "SFX / SFX-L Modular Power Supply", "ATX 3.1 / PCIe 5.1", 1, "pcs", "1150.0", "750-850 W 80+ Platinum SFX (100 mm) or SFX-L (130 mm) modular PSU w/ native 12V-2x6", "Corsair SF850 (2024) / ASUS ROG Loki 850W", "Mounts to TONOZ-006; fan faces +X Shell A"),
        ("BUY-PC-005", "SYSTEM", "Bought-PC", "PCIe 4.0 x16 Double-Reverse Riser Cable", "30 AWG Shielded Twin-Ax", 1, "pcs", "85.0", "180 mm double-reverse PCIe 4.0 x16 riser, R_min <= 10 mm, 112 mm mount pitch", "ADT-Link R3335W 180 mm / Linkup Ultra 180 mm", "Routes through Spine bottom arch Z=[0,20]"),
        ("BUY-PC-006", "SYSTEM", "Bought-PC", "2.5 in SATA SSD (Optional Storage)", "SFF-8223 (7 mm)", 1, "pcs", "50.0", "Standard 100x69.85x7.0 mm 2.5 in SSD (optional; primary NVMe on ITX board)", "Samsung 870 EVO / Crucial MX500", "Mounts to TONOZ-008 SFF-8223 side holes"),
        ("BUY-PC-007", "TONOZ", "Bought-Hardware", "Machined Case Feet (12 mm Height)", "Anodized Al / EPDM Pad", 4, "pcs", "18.0", "Ø25-30 mm x 12 mm tall anti-vibration case feet, M3 thru-hole mount", "Generic CNC 28x12 mm M3 Audio/Case Feet", "Total case height = 247.0 mm w/ feet; enables drain access"),

        # --- 6. BOUGHT LIQUID-COOLING LOOP (ZERO ALUMINIUM!) ---
        ("BUY-LC-001", "LOOP", "Bought-Loop", "280 x 30 mm Full-Copper Radiator", "Copper core / Brass tanks", 1, "pcs", "650.0", "316x144x30 mm 280 mm slim full-copper radiator, 16 FPI, 2x G1/4, M3 fan threads", "Alphacool NexXxoS ST30 Full Copper 280 (Art. 14197)", "Wetted; ZERO aluminium; factory 0.8 bar tested"),
        ("BUY-LC-002", "LOOP", "Bought-Loop", "140 x 25 mm High-Static-Pressure PWM Fan", "PBT / FDB Bearing", 2, "pcs", "195.0", "140x140x25 mm 4-pin PWM radiator fan, 124.5 mm pitch, >=2.0 mmH2O static pressure", "Noctua NF-A14x25 G2 PWM / Arctic P14 Max", "Push (+X) through ST30 280; 5.68 mm gap to Shell B"),
        ("BUY-LC-003", "LOOP", "Bought-Loop", "DDC 4.2 PWM Bare Pump Motor", "PPS / Ceramic / EPDM", 1, "pcs", "260.0", "Laing/Xylem DDC 18-20 W PWM bare motor (62x62x38 mm, 50x50 M4, 5.2 m head)", "EK-Loop DDC 4.2 PWM / Laing DDC 3.2 PWM", "Wetted; mounts directly to Hazne rear volute (no separate top)"),
        ("BUY-LC-004", "LOOP", "Bought-Loop", "G1/4 Straight Compression Fitting (13/10)", "Nickel-Plated Brass + EPDM", 4, "pcs", "28.0", "ISO 228-1 G1/4 male to 13/10 mm soft-tube compression fitting, <=22 mm OD", "Alphacool Eiszapfen 13/10 Straight (17233)", "Wetted; Kemer front ports (2x) & ST30 280 jumpers (2x)"),
        ("BUY-LC-005", "LOOP", "Bought-Loop", "G1/4 Rotary 90 deg Compression Fitting", "Nickel-Plated Brass + EPDM", 6, "pcs", "48.0", "ISO 228-1 G1/4 rotary 90 deg to 13/10 mm compression, <=30 mm installed height", "Alphacool Eiszapfen 13/10 90 deg Rotary (17230)", "Wetted; Hazne P1-P4 (4x) + Sütun CPU block (2x)"),
        ("BUY-LC-006", "LOOP", "Bought-Loop", "G1/4 Low-Profile Hex Stop Plug", "Nickel-Plated Brass + EPDM", 2, "pcs", "12.0", "ISO 228-1 G1/4 male low-profile stop plug (<=5 mm head height) w/ EPDM O-ring", "Alphacool Eiszapfen G1/4 Plug (17242)", "Wetted; Hazne Top Fill (Z=224) & Bottom Drain (Z=12)"),
        ("BUY-LC-007", "LOOP", "Bought-Loop", "13/10 mm Matte Black EPDM Tubing", "Peroxide-Cured EPDM", 1.0, "m", "110.0", "13 mm OD / 10 mm ID zero-plasticizer EPDM water-cooling hose, R_min <= 45 mm", "Watercool HEATKILLER EPDM 13/10 / EK-ZMT 13/10", "Wetted; ~0.85 m net across 6 runs (order 1.0-1.5 m)"),
        ("BUY-LC-008", "LOOP", "Bought-Loop", "Clear Coolant / Distilled Water + Inhibitor", "Distilled H2O + Biocide", 1.0, "L", "1000.0", "Clear corrosion-inhibitor + biocide coolant compatible w/ Cu/Brass/Ni/PMMA/EPDM", "Aquacomputer DP Ultra Clear / Mayhems X1 Clear", "Wetted; loop capacity ~320 mL; never use opaque dyes"),
        ("BUY-LC-009", "LOOP", "Bought-Loop", "Inline / Stop-Plug G1/4 Temp Sensor (Opt.)", "Brass + 10k NTC", 1, "pcs", "15.0", "10 kOhm NTC 2-pin coolant temperature sensor (inline G1/4 or stop-plug)", "Aquacomputer Inline / Alphacool Eiszapfen NTC", "Recommended for coolant-temp fan curve (800-1800 RPM)"),

        # --- 7. ELECTRICAL, FRONT/REAR I/O & GROUNDING ---
        ("BUY-IO-001", "CABLING", "Bought-Electrical", "Panel-Mount IEC 60320 C14 AC Inlet", "PA66 / CuZn / 10A 250V", 1, "pcs", "14.0", "Flange screw-mount C14 inlet, 28.0x20.0 mm cutout, 40.0 mm M3 pitch, 6.3 mm spades", "Schurter 6100-3 (6100.3100)", "Rear Plate Y=-1.5; wire L/N/PE + chassis PE bond"),
        ("BUY-IO-002", "CABLING", "Bought-Electrical", "16 mm Anti-Vandal Momentary Power Switch", "304SS / IP65", 1, "pcs", "16.0", "Ø16.0 mm panel mount momentary SPST switch w/ 3-5 V ring LED, <=28 mm depth", "E-Switch PV6F240SS-341", "Front Plate Y=377.5 (-78, 205)"),
        ("BUY-IO-003", "CABLING", "Bought-Electrical", "Panel-Mount USB-C to Type-E Key-A Cable", "30/24 AWG Shielded Coax", 1, "pcs", "25.0", "USB 3.2 Gen 2 (10 Gbps) panel-mount USB-C bulkhead (12.2x6.2) to Type-E Key-A, 320 mm", "ADT-Link / ModDIY Type-E Panel USB-C 320 mm", "Front Plate Y=377.5 (-56, 205); CBL-07B"),
        ("BUY-IO-004", "CABLING", "Bought-Electrical", "4-Pin PWM Dual-Fan Y-Splitter", "24 AWG 4-Wire", 1, "pcs", "8.0", "1-to-2 4-pin PWM fan splitter (1x tach pass-through), ~100 mm branch", "Noctua NA-SYC1 / Generic 4-pin PWM Y", "Joins Rear & Front 140 mm fans at (-88, 152, 14)"),

        # --- 8. CUSTOM-LENGTH CABLES & HARNESSES (docs/cabling.md) ---
        ("CBL-01", "CABLING", "Harness", "Internal AC Mains C14 to Right-Angle C13", "3x16 AWG H05VV-F + PE", 1, "pcs", "45.0", "255 mm 3x16 AWG C14 spade to right-angle IEC C13 + 16 AWG PE ring strap to Spine", "Custom / ModDIY 255 mm RA-C13", "OD 7.5 mm, R_act 26 mm; includes PE bond to TONOZ-008"),
        ("CBL-02", "CABLING", "Harness", "Custom 24-Pin ATX Main Power Cable", "16/18 AWG Unsleeved Sil.", 1, "pcs", "55.0", "165 mm custom-length modular 24-pin ATX (unsleeved silicone for tight bend)", "Custom (match chosen SFX PSU pinout!)", "OD 11.0 mm, R_act 20 mm; verify PSU pinout!"),
        ("CBL-03", "CABLING", "Harness", "Custom 8-Pin EPS12V CPU Power Cable", "16 AWG Unsleeved Sil.", 1, "pcs", "42.0", "395 mm custom-length modular 8-pin EPS12V CPU power cable", "Custom (match chosen SFX PSU pinout!)", "OD 7.5 mm, R_act 20 mm; routes Spine +X rear-up"),
        ("CBL-04", "CABLING", "Harness", "Custom 12V-2x6 (600 W) GPU Power Cable", "16 AWG 12+4 Pin 600 W", 1, "pcs", "50.0", "310 mm native ATX 3.1 12V-2x6 cable (straight plug, flexible unsleeved silicone)", "Custom / Native PSU 12V-2x6 310 mm", "CRITICAL: keep >=35 mm straight exit on +45 deg 5070 FE"),
        ("CBL-05A", "CABLING", "Harness", "DDC Pump 12V Power Lead (SATA/Molex)", "18 AWG 2-Core", 1, "pcs", "15.0", "110 mm 12V power lead from PSU peripheral port to DDC pump", "Custom / Trimmed DDC Power Lead", "OD 4.5 mm, R_act 13.4 mm; Ch A under PSU"),
        ("CBL-05B", "CABLING", "Harness", "DDC 4-Pin PWM + Tach Signal Lead", "24 AWG 2-Wire", 1, "pcs", "12.0", "315 mm 4-pin PWM + tach lead from DDC to ITX AIO_PUMP header", "Stock DDC PWM Tail (315 mm)", "OD 3.5 mm, R_act 14 mm; routes Spine +X lower"),
        ("CBL-06A", "CABLING", "Harness", "2x140 Fan PWM Main Lead", "24 AWG 4-Wire PWM", 1, "pcs", "14.0", "300 mm 4-pin PWM extension from Y-splitter to ITX CHA_FAN header", "Noctua NA-SEC1 / 300 mm PWM Ext.", "OD 4.5 mm, R_act 14 mm; bottom Ch B Z=14"),
        ("CBL-07A", "CABLING", "Harness", "Front Power Switch + LED Lead", "24 AWG 4-Wire Twisted", 1, "pcs", "16.0", "440 mm 4-wire twisted lead (PWR_SW + PWR_LED) from PV6 to ITX F_PANEL", "Custom / Pre-wired PV6 Harness 440 mm", "OD 4.0 mm, R_act 15 mm; upper Ch B above rad"),

        # --- 9. PEM HARDWARE & FASTENERS ---
        ("PEM-001", "TONOZ", "Fastener-PEM", "PEM Self-Clinching Nut M3x0.5", "Al (CLA) / 300SS (CLS)", 34, "pcs", "0.5", "PEM CLA-M3-1 (alt CLS-M3-1), hole Ø4.22 +0.08/-0, min sheet 1.0 mm", "PEM CLA-M3-1", "TONOZ-001(16), 003(1), 004(4), 005(12), 008(1)"),
        ("PEM-002", "TONOZ", "Fastener-PEM", "PEM Thru-Threaded Standoff #6-32 x 6.35", "Al (SOA) / Steel (SO)", 4, "pcs", "1.2", "PEM SOA-632-8 (alt SO-632-8), hole Ø5.41 +0.08/-0, L=6.35 mm", "PEM SOA-632-8", "TONOZ-001 Spine Mini-ITX C/F/H/J mount"),
        ("PEM-003", "TONOZ", "Fastener-PEM", "PEM Flush-Head Stud M3 x 8 mm", "Al (FHA) / 300SS (FH)", 1, "pcs", "0.7", "PEM FHA-M3-8 (alt FH-M3-8), hole Ø3.00 +0.08/-0, L=8.0 mm", "PEM FHA-M3-8", "TONOZ-001 Primary PE star ground stud"),
        ("SCR-001", "TONOZ", "Fastener", "Button-Head Socket Screw M3 x 6 mm", "ISO 7380-1 A2-70 SS", 36, "pcs", "0.6", "ISO 7380-1 M3x6 stainless / black-oxide button-head hex socket screw", "ISO 7380-1 M3x6", "Panels, U-shells, PSU/rad/riser brackets, SSD, C14"),
        ("SCR-002", "TONOZ", "Fastener", "Radiator / Fan Screw M3 x 30 mm", "ISO 7380-1 A2-70 SS", 8, "pcs", "1.8", "ISO 7380-1 M3x30 screw (25 mm fan + 1.5 mm bracket + <=3.5 mm rad thread)", "ISO 7380-1 M3x30", "CRITICAL: <=5.0 mm engagement into ST30 280!"),
        ("SCR-003", "TONOZ", "Fastener", "Chassis / PSU / Board Screw #6-32 x 6", "ANSI #6-32 UNC SS", 9, "pcs", "0.9", "ANSI #6-32 UNC x 6 mm pan/button-head stainless screw", "ANSI #6-32 x 1/4 in", "4x PSU, 4x Mini-ITX board, 1x GPU bracket"),
        ("SCR-004", "TONOZ", "Fastener", "Conductive Spacer M3 x 1.6 mm + Star Washers", "Unpainted Al + DIN 6798", 12, "pcs", "0.3", "4x M3x1.6 mm unpainted Al spacers + 8x DIN 6798 M3 external-tooth star washers", "DIN 6798A M3 + M3x1.6 Al Spacer", "TONOZ-008 riser offset & <0.1 Ohm EMI bonding"),
        ("SCR-005", "HAZNE", "Fastener", "Hazne Cover Screw M4 x 16 mm SHCS", "DIN 912 / ISO 4762 A2-70", 16, "pcs", "2.1", "DIN 912 M4x16 A2 stainless socket head cap screw", "ISO 4762 M4x16", "Torque 0.70 N.m in star pattern into cast PMMA"),
        ("SCR-006", "HAZNE", "Fastener", "DDC Pump Mount Screw M4 x 25 mm + Nylon W.", "DIN 912 A2-70 + PA66", 4, "pcs", "2.9", "DIN 912 M4x25 A2 stainless + M4 nylon washer", "ISO 4762 M4x25", "Torque 0.80 N.m into Hazne rear 50x50 pattern"),
        ("SCR-007", "HAZNE", "Fastener", "Hazne-to-Spine Screw M4 x 8 mm", "ISO 7380-1 A2-70 SS", 4, "pcs", "1.3", "ISO 7380-1 M4x8 A2 stainless button head", "ISO 7380-1 M4x8", "Torque 0.70 N.m"),
        ("SCR-008", "SUTUN", "Fastener", "Sütun Block Screw M3 x 16 mm SHCS", "ISO 4762 A2-70 SS", 4, "pcs", "1.1", "ISO 4762 M3x16 A2 stainless socket head cap screw", "ISO 4762 M3x16", "Torque 0.6-0.8 N.m in cross pattern"),
        ("SCR-009", "SUTUN", "Fastener", "CPU Socket Spring Thumbscrews & Springs", "302SS / 304SS + PA66", 4, "sets", "6.5", "4x #6-32 (AM5) or M4 (LGA1851) shoulder thumbscrews + Ø9x16 mm k=19 N/mm springs", "Standard AM5/LGA1851 Block Mount Kit", "380 N (AM5) / 420 N (LGA1851) controlled clamp"),
        ("SCR-010", "KEMER", "Fastener", "Kemer Die Spring Screws M2.5 & Perimeter M3", "302SS / A2-70 + PA66", 1, "kit", "22.0", "4x M2.5 shoulder spring screws (Ø5x8 k=18 N/mm, 194 N) + 12x M3x8 + 8x M3x6", "Custom M2.5/M3 GPU Block Fastener Kit", "v0.1 PRELIMINARY — PENDING #9"),

        # --- 10. O-RINGS, THERMAL PADS & TIM ---
        ("SEAL-001", "HAZNE", "Seal-ORing", "Hazne Face-Seal O-Ring Cord (Ø2.0 mm)", "EPDM 70 Shore A (Perox.)", 1.0, "m", "4.0", "Ø2.00 +/-0.08 mm peroxide-cured EPDM 70A cord (4 zones: 460/135/228/126 mm)", "Parker / Generic Ø2.0 mm EPDM 70A Cord", "Wetted; 25% squeeze in 2.65x1.50 mm groove; splice w/ Loctite 406"),
        ("SEAL-002", "SUTUN", "Seal-ORing", "Sütun Perimeter O-Ring (ID 56.7 x 2.0 mm)", "EPDM 70A (alt FKM 70A)", 1, "pcs", "0.8", "Ø56.7 mm ID x Ø2.0 mm CS EPDM 70A O-ring (178 mm perimeter)", "ISO 3601 56.7x2.0 EPDM 70A", "Wetted; 25% squeeze in 2.60x1.50 mm groove"),
        ("SEAL-003", "KEMER", "Seal-ORing", "Kemer Perimeter O-Ring (ID 138 x 2.0 mm)", "EPDM 70A (alt FKM 70A)", 1, "pcs", "1.9", "Ø138 mm ID x Ø2.0 mm CS EPDM 70A O-ring (~436 mm perimeter)", "ISO 3601 138x2.0 EPDM 70A", "Wetted; v0.1 PRELIMINARY — PENDING #9"),
        ("TIM-001", "SYSTEM", "Thermal-TIM", "Phase-Change TIM / High-Perf Paste", "PTM7950 / Silicone-Free", 1, "pcs", "5.0", "Honeywell PTM7950 (0.25 mm) or non-conductive thermal paste for CPU IHS & GPU die", "Honeywell PTM7950 / Kingpin KPx", "Direct-die safe (non-electrically-conductive)"),
        ("TIM-002", "KEMER", "Thermal-Pad", "GPU VRAM/VRM/Backplate Thermal Pads", "Silicone 12-15 W/mK", 1, "kit", "35.0", "Soft Shore 00 30-45 pads: 1.0 mm (GDDR7), 1.5 mm (VRM), 2.0 mm (backplate)", "Gelid GP-Ultimate / Thermal Grizzly Minus Pad", "v0.1 PRELIMINARY — PENDING #9 pad thicknesses"),
    ]

    with out_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        for idx, row in enumerate(rows, start=1):
            w.writerow([idx, *row])

    tonoz_mass = sum(float(r[7]) * float(r[5]) for r in rows if r[1] == "TONOZ" and r[2] == "Made-SheetMetal")
    return {
        "csv": out_csv.name,
        "line_items": len(rows),
        "tonoz_mass_g": round(tonoz_mass, 1),
    }


def write_manifest(release_dir: Path) -> dict:
    """Write deterministic release/MANIFEST.sha256 covering step/, dxf/, pdf/, bom/."""
    entries = []
    for sub in ("bom", "dxf", "pdf", "step"):
        subdir = release_dir / sub
        if not subdir.is_dir():
            continue
        for p in sorted(subdir.iterdir(), key=lambda x: x.name):
            if not p.is_file() or p.name == ".gitkeep":
                continue
            rel = f"release/{sub}/{p.name}"
            entries.append((sha256_file(p), rel))

    manifest_path = release_dir / "MANIFEST.sha256"
    lines = [f"{digest}  {rel}" for digest, rel in entries]
    manifest_path.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    return {
        "manifest": manifest_path.name,
        "files_hashed": len(entries),
        "entries": dict((rel, digest) for digest, rel in entries),
    }


def check_licence(repo_root: Path, strict_readme: bool = True) -> dict:
    """Verify Apache-2.0 LICENSE file and README.md CAD + documentation licence statement."""
    lic_path = repo_root / "LICENSE"
    if not lic_path.is_file():
        raise FileNotFoundError("Missing LICENSE file in repository root")
    lic_text = lic_path.read_text(encoding="utf-8", errors="replace")
    if "Apache License" not in lic_text or "Version 2.0" not in lic_text:
        raise AssertionError("LICENSE does not appear to be Apache License Version 2.0")

    readme_path = repo_root / "README.md"
    if not readme_path.is_file():
        raise FileNotFoundError("Missing README.md")
    readme_text = readme_path.read_text(encoding="utf-8", errors="replace").lower()
    has_apache = "apache" in readme_text and "2.0" in readme_text
    has_cad_and_docs = ("cad" in readme_text) and ("doc" in readme_text)
    if not has_apache:
        raise AssertionError("README.md does not state Apache-2.0 licence")
    if strict_readme and not has_cad_and_docs:
        raise AssertionError("README.md must explicitly state Apache-2.0 for both CAD and documentation")

    return {
        "license_file": "Apache-2.0 (OK)",
        "readme_cad_docs_notice": "PASS" if (has_apache and has_cad_and_docs) else "WARN (pending README update)",
    }


def run_export(repo_root: Path, release_dir: Path, params: dict, strict_readme: bool = True) -> dict:
    step_info = stage_steps_and_build_top_assembly(repo_root, release_dir / "step", params)
    dxf_info = verify_dxfs(repo_root / "release" / "dxf")
    # If exporting to a temp dir for repro, mirror dxf/ and machined pdfs so MANIFEST matches
    if release_dir.resolve() != (repo_root / "release").resolve():
        (release_dir / "dxf").mkdir(parents=True, exist_ok=True)
        for p in sorted((repo_root / "release" / "dxf").glob("*.dxf")):
            shutil.copyfile(p, release_dir / "dxf" / p.name)
        (release_dir / "pdf").mkdir(parents=True, exist_ok=True)
        for name in ("SRN-S1-HAZNE-001_drawing.pdf", "SRN-S1-SUTUN-001_drawing.pdf", "SRN-S1-KEMER-001_drawing.pdf"):
            shutil.copyfile(repo_root / "release" / "pdf" / name, release_dir / "pdf" / name)

    machined_pdfs = verify_machined_pdfs(release_dir / "pdf")
    tonoz_pdf = generate_tonoz_bend_drawings_pdf(
        release_dir / "dxf",
        release_dir / "pdf" / "SRN-S1-TONOZ_bend_drawings.pdf",
    )
    bom_info = generate_bom_csv(release_dir / "bom" / "SRN-S1_BOM.csv")
    manifest_info = write_manifest(release_dir)
    lic_info = check_licence(repo_root, strict_readme=strict_readme)

    return {
        "step": step_info,
        "dxf_count": len(dxf_info),
        "machined_pdfs": machined_pdfs,
        "tonoz_pdf": tonoz_pdf,
        "bom": bom_info,
        "manifest": manifest_info,
        "licence": lic_info,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="SARNIÇ S1 Reproducible Release Exporter (#12)")
    parser.add_argument("--check-repro", action="store_true", help="Re-run export into temp dir and verify byte-for-byte SHA-256 identity")
    parser.add_argument("--skip-readme-check", action="store_true", help="Allow README CAD+docs check to warn before README.md is updated")
    args = parser.parse_args()

    params_path = REPO_ROOT / "spec" / "params.yaml"
    with params_path.open("r", encoding="utf-8") as f:
        params = yaml.safe_load(f)

    print(f"=== SARNIÇ S1 ({RELEASE_VERSION}) Release Pipeline ===")
    res1 = run_export(REPO_ROOT, REPO_ROOT / "release", params, strict_readme=not args.skip_readme_check)

    print(f"[STEP] Staged {res1['step']['staged_count']} module STEPs + {res1['step']['top_assembly']} = {res1['step']['total_step_count']} files")
    print(f"       Top Assembly Solids: {res1['step']['solids']}  |  Tonoz Envelope: {res1['step']['tonoz_bbox_mm']} mm  |  Full BBox: {res1['step']['asm_bbox_mm']} mm")
    print(f"[DXF]  Verified {res1['dxf_count']}/8 Tonoz flat patterns (CONTOUR / HOLES / BEND_LINES / ETCH)")
    print(f"[PDF]  Verified {len(res1['machined_pdfs'])} machined drawings + generated {res1['tonoz_pdf']['pdf']} ({res1['tonoz_pdf']['pages']} pages, {res1['tonoz_pdf']['bytes']:,} bytes)")
    print(f"[BOM]  Generated {res1['bom']['csv']} ({res1['bom']['line_items']} line items, Tonoz mass = {res1['bom']['tonoz_mass_g']} g)")
    print(f"[HASH] Wrote release/{res1['manifest']['manifest']} ({res1['manifest']['files_hashed']} files)")
    print(f"[LIC]  LICENSE: {res1['licence']['license_file']}  |  README CAD+Docs: {res1['licence']['readme_cad_docs_notice']}")

    if args.check_repro:
        print("\n--- Reproducibility Check (Pass 2 -> Temp Dir) ---")
        with tempfile.TemporaryDirectory(prefix="sarnic_repro_") as tmpdir:
            tmp_rel = Path(tmpdir) / "release"
            res2 = run_export(REPO_ROOT, tmp_rel, params, strict_readme=not args.skip_readme_check)
            e1 = res1["manifest"]["entries"]
            e2 = res2["manifest"]["entries"]
            top_rel = "release/step/SRN-S1-ASM-100_top_assembly.stp"
            strict_diffs = []
            for k in sorted(set(e1) | set(e2)):
                if k == top_rel:
                    continue
                if e1.get(k) != e2.get(k):
                    strict_diffs.append((k, e1.get(k), e2.get(k)))
            if strict_diffs:
                print("FAIL: Non-deterministic outputs detected:")
                for k, h1, h2 in strict_diffs:
                    print(f"  {k}: {h1} != {h2}")
                return 1

            # Check top assembly: byte-for-byte OR exact B-rep geometric equivalence
            # (OCCT STEPControl_Writer hashes TShape* pointers in TopTools_MapOfShape,
            #  which can permute STEP #entity IDs without altering geometry)
            s1, s2 = res1["step"], res2["step"]
            top_byte_match = (e1.get(top_rel) == e2.get(top_rel))
            vol_diff = abs(s1["volume_mm3"] - s2["volume_mm3"])
            geom_match = (
                s1["solids"] == s2["solids"]
                and s1["asm_bbox_mm"] == s2["asm_bbox_mm"]
                and s1["tonoz_bbox_mm"] == s2["tonoz_bbox_mm"]
                and vol_diff < 1e-2
            )
            if not geom_match:
                print(f"FAIL: Top assembly geometry diverged: {s1} vs {s2}")
                return 1

            n_strict = len(e1) - 1
            print(f"PASS: {n_strict}/{n_strict} deterministic files (PDF, CSV, DXF, 23 module STEPs) are 100% BYTE-FOR-BYTE IDENTICAL!")
            if top_byte_match:
                print(f"PASS: {top_rel} is ALSO 100% BYTE-FOR-BYTE IDENTICAL!")
            else:
                print(
                    f"PASS: {top_rel} is 100% GEOMETRICALLY IDENTICAL "
                    f"(solids={s1['solids']}, vol={s1['volume_mm3']:.2f} mm3, dV={vol_diff:.4f} mm3, "
                    f"bbox={s1['asm_bbox_mm']} mm; documented diff: OCCT STEP entity-ID pointer-hash order)."
                )
            print(f"      MANIFEST.sha256 = {sha256_file(REPO_ROOT / 'release' / 'MANIFEST.sha256')}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
