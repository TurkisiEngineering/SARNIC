#!/usr/bin/env python3
"""
RTX 5070 FE Reference Extraction & Simplified Envelope Generator (SARNIÇ S1, Issue #9).

Reads the local community STEP file (_vendor/gpu/5070FE_REV2_BY_C4TALYST.STEP),
extracts the full XCAF solid tree, transforms coordinates into the PCI-SIG CEM
card frame, writes solid_tree.csv and components.csv, renders labelled 2D/3D
inspection PNGs, and generates a clean simplified ENV-04_pcb_envelope.step from
scratch using build123d primitives (zero vendor B-rep faces copied).

Usage:
    C:\\Users\\marya\\.venvs\\cadgenbench\\Scripts\\python.exe tools/gpu_ref/inspect_5070fe.py
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
from typing import Any

import numpy as np

from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.XCAFDoc import XCAFDoc_DocumentTool

# Default paths
DEFAULT_STEP = Path(r"C:\NX_MCP_WORKSPACE\sarnic\_vendor\gpu\5070FE_REV2_BY_C4TALYST.STEP")
REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = REPO_ROOT / "ref" / "gpu" / "5070fe"

# Rigid right-handed transform from raw STEP frame to PCI-SIG CEM card frame:
#   X_card = RAW_X_BRACKET - X_raw   (+X along card length away from I/O bracket)
#   Y_card = Y_raw - RAW_Y_PCIE_BOT  (+Y along card height away from PCIe edge)
#   Z_card = RAW_Z_PCB_GPU - Z_raw   (+Z normal to GPU-side PCB surface, toward cooler/fans)
# Determinant = (-1)*(+1)*(-1) = +1 (180 deg rotation about Y + translation).
RAW_X_BRACKET = 120.50   # IO_SHIELD inner face (shroud contact datum)
RAW_Y_PCIE_BOT = -62.30  # PCIE_4.0 bottom edge of gold fingers
RAW_Z_PCB_GPU = 14.84    # PCIE_4.0 GPU/primary-side PCB planar face (1.57 mm PCB to 16.41)


def raw_bbox_to_card(
    xmin: float, ymin: float, zmin: float, xmax: float, ymax: float, zmax: float
) -> tuple[float, float, float, float, float, float]:
    """Convert raw STEP AABB to PCI-SIG CEM card-frame AABB."""
    cx_min = RAW_X_BRACKET - xmax
    cx_max = RAW_X_BRACKET - xmin
    cy_min = ymin - RAW_Y_PCIE_BOT
    cy_max = ymax - RAW_Y_PCIE_BOT
    cz_min = RAW_Z_PCB_GPU - zmax
    cz_max = RAW_Z_PCB_GPU - zmin
    return cx_min, cy_min, cz_min, cx_max, cy_max, cz_max


def raw_pt_to_card(x: float, y: float, z: float) -> tuple[float, float, float]:
    """Convert a point from raw STEP frame to PCI-SIG CEM card frame."""
    return (RAW_X_BRACKET - x, y - RAW_Y_PCIE_BOT, RAW_Z_PCB_GPU - z)


def _get_label_name(label: TDF_Label) -> str:
    attr = TDataStd_Name()
    if label.FindAttribute(TDataStd_Name.GetID_s(), attr):
        return attr.Get().ToExtString()
    return ""


def parse_step_xcaf(step_path: Path) -> list[dict[str, Any]]:
    """Parse STEP file with OCP XCAF and return every solid instance."""
    if not step_path.exists():
        raise FileNotFoundError(f"Vendor STEP file not found: {step_path}")

    doc = TDocStd_Document(TCollection_ExtendedString("MDTV-XCAF"))
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    reader.SetColorMode(False)
    reader.SetLayerMode(False)

    status = reader.ReadFile(str(step_path))
    if int(status) != 1:  # IFSelect_RetDone == 1
        raise RuntimeError(f"Failed to read STEP file ({status}): {step_path}")
    reader.Transfer(doc)

    shape_tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    rows: list[dict[str, Any]] = []

    def walk(label: TDF_Label, loc: TopLoc_Location, path_parts: list[str], top_inst: str, part_name: str) -> None:
        nm = _get_label_name(label)
        if shape_tool.IsReference_s(label):
            ref_loc = shape_tool.GetLocation_s(label)
            ref = TDF_Label()
            shape_tool.GetReferredShape_s(label, ref)
            rnm = _get_label_name(ref)
            inst_id = nm or rnm
            next_top = top_inst if top_inst else inst_id
            walk(ref, loc * ref_loc, path_parts + [f"{inst_id}:{rnm}"], next_top, rnm)
        elif shape_tool.IsAssembly_s(label):
            comps = TDF_LabelSequence()
            shape_tool.GetComponents_s(label, comps)
            next_parts = path_parts if path_parts else ([nm] if nm else [])
            for i in range(1, comps.Length() + 1):
                walk(comps.Value(i), loc, next_parts, top_inst, part_name)
        else:
            shape = shape_tool.GetShape_s(label)
            if shape.IsNull():
                return
            moved = shape.Moved(loc)
            exp = TopExp_Explorer(moved, TopAbs_SOLID)
            solid_idx = 0
            while exp.More():
                solid = exp.Current()
                box = Bnd_Box()
                BRepBndLib.AddOptimal_s(solid, box, True, False)
                rxmin, rymin, rzmin, rxmax, rymax, rzmax = box.Get()
                props = GProp_GProps()
                BRepGProp.VolumeProperties_s(solid, props)
                vol = props.Mass()
                com = props.CentreOfMass()
                cxmin, cymin, czmin, cxmax, cymax, czmax = raw_bbox_to_card(
                    rxmin, rymin, rzmin, rxmax, rymax, rzmax
                )
                ccx, ccy, ccz = raw_pt_to_card(com.X(), com.Y(), com.Z())
                rows.append(
                    {
                        "solid_id": f"{top_inst}_{solid_idx:02d}",
                        "assembly_path": "/".join(path_parts),
                        "part_name": part_name or nm,
                        "solid_index": solid_idx,
                        "raw_x_min": round(rxmin, 3),
                        "raw_x_max": round(rxmax, 3),
                        "raw_y_min": round(rymin, 3),
                        "raw_y_max": round(rymax, 3),
                        "raw_z_min": round(rzmin, 3),
                        "raw_z_max": round(rzmax, 3),
                        "card_x_min": round(cxmin, 3),
                        "card_x_max": round(cxmax, 3),
                        "card_y_min": round(cymin, 3),
                        "card_y_max": round(cymax, 3),
                        "card_z_min": round(czmin, 3),
                        "card_z_max": round(czmax, 3),
                        "dx": round(cxmax - cxmin, 3),
                        "dy": round(cymax - cymin, 3),
                        "dz": round(czmax - czmin, 3),
                        "centroid_x": round(ccx, 3),
                        "centroid_y": round(ccy, 3),
                        "centroid_z": round(ccz, 3),
                        "volume_mm3": round(vol, 2),
                    }
                )
                solid_idx += 1
                exp.Next()

    free = TDF_LabelSequence()
    shape_tool.GetFreeShapes(free)
    for i in range(1, free.Length() + 1):
        walk(free.Value(i), TopLoc_Location(), [], "", "")
    return rows


def aggregate_part(rows: list[dict[str, Any]], filter_fn) -> dict[str, float]:
    """Compute combined card-frame bbox across matching solid rows."""
    matched = [r for r in rows if filter_fn(r)]
    if not matched:
        raise ValueError("No solids matched aggregation filter")
    x_min = min(r["card_x_min"] for r in matched)
    x_max = max(r["card_x_max"] for r in matched)
    y_min = min(r["card_y_min"] for r in matched)
    y_max = max(r["card_y_max"] for r in matched)
    z_min = min(r["card_z_min"] for r in matched)
    z_max = max(r["card_z_max"] for r in matched)
    def _clean(v: float) -> float:
        r = round(v, 2)
        return 0.0 if abs(r) < 1e-9 else r

    return {
        "x_min": _clean(x_min),
        "x_max": _clean(x_max),
        "y_min": _clean(y_min),
        "y_max": _clean(y_max),
        "z_min": _clean(z_min),
        "z_max": _clean(z_max),
        "dx": _clean(x_max - x_min),
        "dy": _clean(y_max - y_min),
        "dz": _clean(z_max - z_min),
    }


def build_components_table(solid_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build normalized component table in PCI-SIG CEM card frame."""
    src_step = "community STEP (C4TALYST), unverified"
    src_absent = "ABSENT in community STEP (C4TALYST); TODO(#9) physical teardown"

    def make_row(
        cid: str,
        ctype: str,
        name: str,
        bbox: dict[str, float] | None,
        height_above_pcb: float | str,
        side: str,
        source: str,
        uncertainty_mm: float | str,
        notes: str,
    ) -> dict[str, Any]:
        if bbox is None:
            return {
                "id": cid,
                "type": ctype,
                "name": name,
                "x_min": "null",
                "x_max": "null",
                "y_min": "null",
                "y_max": "null",
                "dx": "null",
                "dy": "null",
                "height_above_pcb": height_above_pcb,
                "side": side,
                "source": source,
                "uncertainty_mm": uncertainty_mm,
                "notes": notes,
            }
        return {
            "id": cid,
            "type": ctype,
            "name": name,
            "x_min": bbox["x_min"],
            "x_max": bbox["x_max"],
            "y_min": bbox["y_min"],
            "y_max": bbox["y_max"],
            "dx": bbox["dx"],
            "dy": bbox["dy"],
            "height_above_pcb": round(height_above_pcb, 2) if isinstance(height_above_pcb, float) else height_above_pcb,
            "side": side,
            "source": source,
            "uncertainty_mm": uncertainty_mm,
            "notes": notes,
        }

    shroud = aggregate_part(solid_rows, lambda r: r["part_name"] == "5070FE_SHROUND_BY_C4TALYST")
    bracket = aggregate_part(solid_rows, lambda r: r["part_name"] == "IO_SHIELD")
    pcie = aggregate_part(solid_rows, lambda r: r["part_name"] == "PCIE_4.0")
    comp1 = aggregate_part(solid_rows, lambda r: r["part_name"] == "5070COMPONENT_1)_BY_C4TALYST")
    comp2 = aggregate_part(solid_rows, lambda r: r["part_name"] == "5070COMPONENT_2)_BY_C4TALYST")
    pwr = aggregate_part(solid_rows, lambda r: r["part_name"] == "12VHPWR")
    heatsink = aggregate_part(solid_rows, lambda r: r["part_name"] == "5070FE_HEATSINK_BY_C4TALYST")
    hs_center = aggregate_part(solid_rows, lambda r: r["solid_id"] == "NAUO7_58")
    hdmi = aggregate_part(solid_rows, lambda r: "Apple HDMI" in r["assembly_path"])
    dp1 = aggregate_part(solid_rows, lambda r: r["solid_id"].startswith("NAUO9_"))
    dp2 = aggregate_part(solid_rows, lambda r: r["solid_id"].startswith("NAUO10_"))
    dp3 = aggregate_part(solid_rows, lambda r: r["solid_id"].startswith("NAUO11_"))
    fan1 = aggregate_part(solid_rows, lambda r: r["solid_id"].startswith("NAUO16_"))
    fan2 = aggregate_part(solid_rows, lambda r: r["solid_id"].startswith("NAUO17_"))
    scr1 = aggregate_part(solid_rows, lambda r: r["solid_id"].startswith("NAUO12_"))
    scr2 = aggregate_part(solid_rows, lambda r: r["solid_id"].startswith("NAUO13_"))
    scr3 = aggregate_part(solid_rows, lambda r: r["solid_id"].startswith("NAUO14_"))
    scr4 = aggregate_part(solid_rows, lambda r: r["solid_id"].startswith("NAUO15_"))

    comps: list[dict[str, Any]] = [
        # Measured external & interface components from community STEP
        make_row(
            "SHROUD_OUTER",
            "shroud",
            "Outer shroud frame (5070FE_SHROUND_BY_C4TALYST)",
            shroud,
            shroud["z_max"],
            "both",
            src_step,
            1.5,
            f"Z=[{shroud['z_min']}, {shroud['z_max']}] mm (dz={shroud['dz']} mm); official spec 242x112x40 mm (STEP 241.0x110.8x40.0 mm incl. PCIe)",
        ),
        make_row(
            "IO_BRACKET",
            "bracket",
            "2-slot PCIe I/O bracket (IO_SHIELD)",
            bracket,
            bracket["z_max"],
            "both",
            src_step,
            0.5,
            f"Z=[{bracket['z_min']}, {bracket['z_max']}] mm (dz={bracket['dz']} mm); inner datum face X=0.00 mm; top flange Y=105.71 mm; tongue Y=-15.10 mm",
        ),
        make_row(
            "PCIE_X16_EDGE",
            "connector",
            "PCIe x16 edge connector tab (PCIE_4.0)",
            pcie,
            0.0,
            "pcb",
            src_step,
            0.5,
            f"Z=[{pcie['z_min']}, {pcie['z_max']}] mm (PCB body -1.57..0.00 mm, t=1.57 mm); starts X=45.54 mm from bracket; no main PCB attached in STEP",
        ),
        make_row(
            "CENTRAL_COVER_TOP",
            "housing",
            "Upper central X-frame cover (5070COMPONENT_1)",
            comp1,
            comp1["z_max"],
            "both",
            src_step,
            1.5,
            f"Z=[{comp1['z_min']}, {comp1['z_max']}] mm; opaque decorative block with 45 deg 12V-2x6 pocket; conceals real central PCB region",
        ),
        make_row(
            "CENTRAL_COVER_BOT",
            "housing",
            "Lower central X-frame cover (5070COMPONENT_2)",
            comp2,
            comp2["z_max"],
            "both",
            src_step,
            1.5,
            f"Z=[{comp2['z_min']}, {comp2['z_max']}] mm; opaque decorative block; no internal PCB/components modeled inside",
        ),
        make_row(
            "PWR_12V2X6",
            "connector",
            "12V-2x6 / 12VHPWR power connector (12VHPWR)",
            pwr,
            pwr["z_max"],
            "top",
            src_step,
            1.0,
            f"Z=[{pwr['z_min']}, {pwr['z_max']}] mm (center Z=14.84 mm); recessed 2.63 mm below shroud top; angled +45 deg toward (+X,+Y)",
        ),
        make_row(
            "HDMI_1",
            "display_port",
            "HDMI 2.1b port (Apple HDMI)",
            hdmi,
            hdmi["z_max"],
            "top",
            src_step,
            0.5,
            f"Z=[{hdmi['z_min']}, {hdmi['z_max']}] mm; sits within 1st PCIe slot Z-envelope",
        ),
        make_row(
            "DP_1",
            "display_port",
            "DisplayPort 2.1b #1 (bottom-most DP)",
            dp1,
            dp1["z_max"],
            "top",
            src_step,
            0.5,
            f"Z=[{dp1['z_min']}, {dp1['z_max']}] mm; 21.00 mm pitch in Y; within 1st PCIe slot",
        ),
        make_row(
            "DP_2",
            "display_port",
            "DisplayPort 2.1b #2 (middle DP)",
            dp2,
            dp2["z_max"],
            "top",
            src_step,
            0.5,
            f"Z=[{dp2['z_min']}, {dp2['z_max']}] mm; 21.00 mm pitch in Y; within 1st PCIe slot",
        ),
        make_row(
            "DP_3",
            "display_port",
            "DisplayPort 2.1b #3 (top-most DP)",
            dp3,
            dp3["z_max"],
            "top",
            src_step,
            0.5,
            f"Z=[{dp3['z_min']}, {dp3['z_max']}] mm; 21.00 mm pitch in Y; within 1st PCIe slot",
        ),
        make_row(
            "HEATSINK_STACK",
            "heatsink",
            "Double-flow-through fin stack envelope (5070FE_HEATSINK)",
            heatsink,
            heatsink["z_max"],
            "both",
            src_step,
            2.0,
            f"Z=[{heatsink['z_min']}, {heatsink['z_max']}] mm (dz={heatsink['dz']} mm); 59 solids (54 fins @ 1 mm pitch + hubs + core)",
        ),
        make_row(
            "HEATSINK_CORE",
            "heatsink",
            "Central heatsink block (NAUO7_58)",
            hs_center,
            hs_center["z_max"],
            "both",
            src_step,
            2.0,
            f"Z=[{hs_center['z_min']}, {hs_center['z_max']}] mm; simplified solid block in center of heatsink, not a real vapor chamber/coldplate",
        ),
        make_row(
            "FAN_IO_SIDE",
            "fan",
            "Axial fan #1 near I/O bracket (4070_FAN_BY_C4TALYST)",
            fan1,
            fan1["z_max"],
            "top",
            src_step,
            1.0,
            f"Z=[{fan1['z_min']}, {fan1['z_max']}] mm; D=92.00 mm, center=(49.50, 62.30) mm; protrudes 0.20 mm beyond shroud",
        ),
        make_row(
            "FAN_TAIL_SIDE",
            "fan",
            "Axial fan #2 near card tail (4070_FAN_BY_C4TALYST)",
            fan2,
            fan2["z_max"],
            "top",
            src_step,
            1.0,
            f"Z=[{fan2['z_min']}, {fan2['z_max']}] mm; D=92.00 mm, center=(191.50, 62.30) mm; protrudes 0.20 mm beyond shroud",
        ),
        make_row(
            "BRACKET_SCREW_1",
            "mounting_hardware",
            "I/O bracket screw #1 top-front (4090-bracket)",
            scr1,
            scr1["z_max"],
            "top",
            src_step,
            1.0,
            f"Center=(X=0.49, Y=98.29, Z=27.78) mm, head D=4.26 mm; generic 4090 part reused by author",
        ),
        make_row(
            "BRACKET_SCREW_2",
            "mounting_hardware",
            "I/O bracket screw #2 top-rear (4090-bracket)",
            scr2,
            scr2["z_max"],
            "bottom",
            src_step,
            1.0,
            f"Center=(X=0.49, Y=98.29, Z=1.78) mm, head D=4.26 mm; 26.00 mm Z-spacing from screw #1",
        ),
        make_row(
            "BRACKET_SCREW_3",
            "mounting_hardware",
            "I/O bracket screw #3 bot-rear (4090-bracket)",
            scr3,
            scr3["z_max"],
            "bottom",
            src_step,
            1.0,
            f"Center=(X=0.49, Y=18.29, Z=1.78) mm, head D=4.26 mm; 80.00 mm Y-spacing from screw #2",
        ),
        make_row(
            "BRACKET_SCREW_4",
            "mounting_hardware",
            "I/O bracket screw #4 bot-front (4090-bracket)",
            scr4,
            scr4["z_max"],
            "top",
            src_step,
            1.0,
            f"Center=(X=0.49, Y=18.29, Z=27.78) mm, head D=4.26 mm; 80.00 mm Y-spacing from screw #1",
        ),
        # Internal PCB & electronic components REQUIRED by Issue #9 / #10 but ABSENT in community STEP
        make_row(
            "MAIN_PCB",
            "pcb",
            "Central main GPU PCB (GB205 + GDDR7 + VRM)",
            None,
            "null",
            "pcb",
            src_absent,
            "null",
            "NOT modeled in STEP. Real 5070 FE uses compact central PCB (~94x97 mm housing zone) + separate PCIe & I/O daughterboards via flex/ribbon cables.",
        ),
        make_row(
            "PCIE_DAUGHTERBOARD",
            "pcb",
            "Detachable PCIe x16 daughterboard + flex interconnect",
            None,
            "null",
            "pcb",
            src_absent,
            "null",
            "NOT modeled in STEP (only gold-finger tab PCIE_4.0 exists). Real 5070 FE has a separate screwed PCIe PCB linked via flat cable.",
        ),
        make_row(
            "IO_DAUGHTERBOARD",
            "pcb",
            "Display I/O daughterboard + flex interconnect",
            None,
            "null",
            "pcb",
            src_absent,
            "null",
            "NOT modeled in STEP (floating HDMI/DP connectors only). Real 5070 FE uses a separate I/O PCB linked via flat ribbon cable.",
        ),
        make_row(
            "GPU_DIE_GB205",
            "gpu_die",
            "NVIDIA GB205 silicon die & substrate package",
            None,
            "null",
            "top",
            src_absent,
            "null",
            "NOT modeled in STEP. Public spec: GB205 die area ~263 mm^2 (TSMC 4N). Exact X/Y centroid, substrate size, and die Z-height MUST be measured on physical PCB.",
        ),
        make_row(
            "GDDR7_ARRAY",
            "memory",
            "6x GDDR7 memory packages (12 GB, 192-bit)",
            None,
            "null",
            "top",
            src_absent,
            "null",
            "NOT modeled in STEP. Public teardown: 6x 2 GB GDDR7 modules surrounding GB205. Exact positions and heights above PCB MUST be measured for Kemer step-heights.",
        ),
        make_row(
            "VRM_CORE_9PH",
            "vrm",
            "9-phase GPU core VRM (MPS MP87993 50A DrMOS + inductors)",
            None,
            "null",
            "top",
            src_absent,
            "null",
            "NOT modeled in STEP. Public teardown: 9-phase core VRM (MP29816 controller, MP87993 DrMOS). Positions & choke/MOSFET heights MUST be measured.",
        ),
        make_row(
            "VRM_MEM_3PH",
            "vrm",
            "3-phase GDDR7 memory VRM (MPS MP87993 DrMOS + inductors)",
            None,
            "null",
            "top",
            src_absent,
            "null",
            "NOT modeled in STEP. Public teardown: 3-phase memory VRM. Positions & heights MUST be measured.",
        ),
        make_row(
            "TALL_CAPS_CONNS",
            "keepout",
            "Polymer capacitors, fan/RGB headers, ribbon latches",
            None,
            "null",
            "both",
            src_absent,
            "null",
            "NOT modeled in STEP. Critical interference keep-outs for Kemer coldplate pocket and backplate.",
        ),
        make_row(
            "DIE_BRACKET_HOLES",
            "mounting_hole",
            "GPU die retention leaf-spring 4-hole pattern",
            None,
            "null",
            "pcb",
            src_absent,
            "null",
            "NOT modeled in STEP. Required for Kemer spring-screw mounting pressure; MUST be measured on physical PCB.",
        ),
        make_row(
            "PCB_MTG_HOLES",
            "mounting_hole",
            "Perimeter PCB & backplate mounting holes",
            None,
            "null",
            "pcb",
            src_absent,
            "null",
            "NOT modeled in STEP. Required for Kemer standoffs and backplate fastening; MUST be measured on physical PCB.",
        ),
    ]
    return comps


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def build_envelope_step(comps: list[dict[str, Any]], out_step: Path) -> None:
    """
    Generate a clean simplified ENV-04_pcb_envelope.step from scratch using
    build123d primitives (boxes/cylinders/extrusions) driven by components.csv.
    Zero vendor B-rep faces are copied.
    """
    from build123d import Axis, Box, Compound, Cylinder, Location, export_step

    by_id = {c["id"]: c for c in comps}

    def box_from_bounds(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, label: str):
        b = Box(x1 - x0, y1 - y0, z1 - z0)
        b = b.move(Location(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)))
        b.label = label
        return b

    parts = []

    # 1. Outer 2-slot air-cooled shroud envelope
    s = by_id["SHROUD_OUTER"]
    parts.append(box_from_bounds(s["x_min"], s["x_max"], s["y_min"], s["y_max"], -5.16, 34.84, "ENV04_SHROUD_2SLOT"))

    # 2. Central PCB housing zone (where unverified central PCB resides)
    c1 = by_id["CENTRAL_COVER_TOP"]
    c2 = by_id["CENTRAL_COVER_BOT"]
    parts.append(
        box_from_bounds(
            c1["x_min"],
            c1["x_max"],
            c2["y_min"],
            c1["y_max"],
            -1.57,
            0.00,
            "ENV04_CENTRAL_PCB_PLANE_ESTIMATE",
        )
    )

    # 3. PCIe x16 edge connector tab (exact 1.57 mm nominal PCB thickness)
    p = by_id["PCIE_X16_EDGE"]
    parts.append(box_from_bounds(p["x_min"], p["x_max"], p["y_min"], p["y_max"], -1.57, 0.00, "ENV04_PCIE_X16_EDGE"))

    # 4. Simplified 2-slot PCIe I/O bracket (vertical plate + top mounting flange)
    b = by_id["IO_BRACKET"]
    parts.append(box_from_bounds(-1.36, 0.00, b["y_min"], b["y_max"], -5.57, 34.84, "ENV04_IO_BRACKET_PLATE"))
    parts.append(box_from_bounds(b["x_min"], 0.00, b["y_max"] - 0.86, b["y_max"], -5.57, 34.84, "ENV04_IO_BRACKET_FLANGE"))

    # 5. Display outputs (1x HDMI + 3x DisplayPort)
    for pid, z0, z1 in [
        ("HDMI_1", 6.58, 14.58),
        ("DP_1", 6.41, 15.86),
        ("DP_2", 6.41, 15.86),
        ("DP_3", 6.41, 15.86),
    ]:
        d = by_id[pid]
        parts.append(box_from_bounds(d["x_min"], d["x_max"], d["y_min"], d["y_max"], z0, z1, f"ENV04_{pid}"))

    # 6. Angled 45 deg 12V-2x6 power connector primitive
    pw = by_id["PWR_12V2X6"]
    pw_cx = (pw["x_min"] + pw["x_max"]) / 2.0
    pw_cy = (pw["y_min"] + pw["y_max"]) / 2.0
    pw_cz = 14.84
    pwr_box = Box(13.0, 10.5, 18.85).rotate(Axis.Z, 45).move(Location((pw_cx, pw_cy, pw_cz)))
    pwr_box.label = "ENV04_PWR_12V2X6_45DEG"
    parts.append(pwr_box)

    # 7. Two 92 mm flow-through fan keep-out cylinders
    for fid in ("FAN_IO_SIDE", "FAN_TAIL_SIDE"):
        f = by_id[fid]
        fcx = (f["x_min"] + f["x_max"]) / 2.0
        fcy = (f["y_min"] + f["y_max"]) / 2.0
        cyl = Cylinder(radius=46.0, height=15.20).move(Location((fcx, fcy, 19.84 + 7.60)))
        cyl.label = f"ENV04_{fid}"
        parts.append(cyl)

    compound = Compound(label="ENV-04_RTX5070FE_ENVELOPE", children=parts)
    out_step.parent.mkdir(parents=True, exist_ok=True)
    export_step(compound, str(out_step))


def render_2d_views(comps: list[dict[str, Any]], img_dir: Path) -> None:
    """Render labelled top (GPU side), bottom (backplate side), and side elevation PNGs."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.patches as patches
    import matplotlib.pyplot as plt

    img_dir.mkdir(parents=True, exist_ok=True)
    by_id = {c["id"]: c for c in comps}

    def add_rect(ax, x0, y0, w, h, **kwargs):
        r = patches.Rectangle((x0, y0), w, h, **kwargs)
        ax.add_patch(r)
        return r

    def dim_arrow(ax, p1, p2, text, offset=(0, 0), color="#111111", fontsize=8):
        ax.annotate(
            "",
            xy=p2,
            xytext=p1,
            arrowprops=dict(arrowstyle="<->", color=color, lw=0.9),
        )
        mx = (p1[0] + p2[0]) / 2.0 + offset[0]
        my = (p1[1] + p2[1]) / 2.0 + offset[1]
        ax.text(mx, my, text, color=color, fontsize=fontsize, ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))

    # --- 1. TOP VIEW (GPU / Fan Side, +Z looking down toward PCB) ---
    fig, ax = plt.subplots(figsize=(12, 6.2), dpi=200)
    s = by_id["SHROUD_OUTER"]
    b = by_id["IO_BRACKET"]
    p = by_id["PCIE_X16_EDGE"]
    c1 = by_id["CENTRAL_COVER_TOP"]
    c2 = by_id["CENTRAL_COVER_BOT"]
    pw = by_id["PWR_12V2X6"]

    # Outer shroud
    add_rect(ax, s["x_min"], s["y_min"], s["dx"], s["dy"], fc="#e8edf2", ec="#1f2937", lw=2.0, label="Shroud (241.0 x 97.0 mm)")
    # Heatsink region
    hs = by_id["HEATSINK_STACK"]
    add_rect(ax, hs["x_min"], hs["y_min"], hs["dx"], hs["dy"], fc="none", ec="#64748b", lw=0.8, ls="--", label="Heatsink fin stack")
    # Two 92 mm fans
    for fid, flbl in [("FAN_IO_SIDE", "Fan 1\nØ92 mm"), ("FAN_TAIL_SIDE", "Fan 2\nØ92 mm")]:
        f = by_id[fid]
        cx, cy = (f["x_min"] + f["x_max"]) / 2.0, (f["y_min"] + f["y_max"]) / 2.0
        circ = patches.Circle((cx, cy), 46.0, fc="#dbeafe", ec="#2563eb", lw=1.4, alpha=0.65)
        ax.add_patch(circ)
        hub = patches.Circle((cx, cy), 12.5, fc="#93c5fd", ec="#1d4ed8", lw=1.0)
        ax.add_patch(hub)
        ax.text(cx, cy, flbl, ha="center", va="center", fontsize=8.5, fontweight="bold", color="#1e3a8a")

    # Central opaque cover blocks (no internal PCB in STEP!)
    add_rect(ax, c1["x_min"], c2["y_min"], c1["dx"], c1["y_max"] - c2["y_min"],
             fc="#fef3c7", ec="#d97706", lw=1.6, hatch="///", alpha=0.85,
             label="Central cover (NO PCB/die/GDDR7/VRM in STEP)")
    ax.text((c1["x_min"] + c1["x_max"]) / 2.0, 62.3,
            "CENTRAL HOUSING\n(94.2 x 97.0 mm)\nNO INTERNAL PCB,\nDIE, GDDR7, OR VRM\nIN COMMUNITY STEP",
            ha="center", va="center", fontsize=8.5, fontweight="bold", color="#92400e",
            bbox=dict(boxstyle="round,pad=0.35", fc="#fffbeb", ec="#d97706", lw=1.0))

    # PCIe x16 edge connector
    add_rect(ax, p["x_min"], p["y_min"], p["dx"], p["dy"], fc="#bbf7d0", ec="#15803d", lw=1.5, label="PCIe x16 edge tab (t=1.57 mm)")
    ax.text((p["x_min"] + p["x_max"]) / 2.0, 7.5, "PCIe x16 Edge Connector (99.7 x 15.0 mm)",
            ha="center", va="center", fontsize=8, fontweight="bold", color="#14532d")

    # I/O Bracket
    add_rect(ax, b["x_min"], b["y_min"], b["dx"], b["dy"], fc="#cbd5e1", ec="#334155", lw=1.4, alpha=0.75, label="2-slot I/O bracket")
    ax.axvline(0.0, color="#dc2626", lw=1.0, ls=":")
    ax.axhline(0.0, color="#dc2626", lw=1.0, ls=":")

    # Display ports
    for pid, col in [("HDMI_1", "#ef4444"), ("DP_1", "#7c3aed"), ("DP_2", "#7c3aed"), ("DP_3", "#7c3aed")]:
        d = by_id[pid]
        add_rect(ax, d["x_min"], d["y_min"], d["dx"], d["dy"], fc=col, ec="#111827", lw=0.9, alpha=0.75)
        ax.text(d["x_max"] + 2.0, (d["y_min"] + d["y_max"]) / 2.0, pid, fontsize=7.5, va="center", fontweight="bold", color=col)

    # 12V-2x6 angled connector
    add_rect(ax, pw["x_min"], pw["y_min"], pw["dx"], pw["dy"], fc="#f97316", ec="#7c2d12", lw=1.5, alpha=0.9, label="12V-2x6 (angled +45°)")
    ax.annotate("12V-2x6\n(+45° recessed)", xy=(146, 105), xytext=(178, 117),
                arrowprops=dict(arrowstyle="->", color="#9a3412", lw=1.2),
                fontsize=8.5, fontweight="bold", color="#9a3412",
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))

    # Bracket screws
    for sid in ("BRACKET_SCREW_1", "BRACKET_SCREW_4"):
        sc = by_id[sid]
        ax.plot((sc["x_min"] + sc["x_max"]) / 2.0, (sc["y_min"] + sc["y_max"]) / 2.0, "ko", ms=4.5)

    # Dimensions
    dim_arrow(ax, (0, 129), (241.0, 129), "241.0 mm (spec: 242 mm)", offset=(0, 4.5))
    dim_arrow(ax, (252, 0), (252, 110.8), "110.8 mm\n(spec: 112)", offset=(13, 0))
    dim_arrow(ax, (252, 13.8), (252, 110.8), "97.0 mm", offset=(-11, 0), color="#475569", fontsize=7.5)
    dim_arrow(ax, (0, -22), (45.54, -22), "45.5 mm", offset=(0, -4.5), fontsize=7.5)
    dim_arrow(ax, (73.41, -10), (167.59, -10), "94.2 mm central housing", offset=(0, -5), color="#b45309", fontsize=7.5)

    # Origin marker
    ax.plot(0, 0, "r+", ms=12, mew=2.0)
    ax.text(-2, -6, "Origin (0,0)\nBracket / PCIe datum", color="#dc2626", fontsize=7.5, ha="right", va="top")

    ax.set_xlim(-30, 282)
    ax.set_ylim(-32, 138)
    ax.set_aspect("equal")
    ax.set_xlabel("X_card [mm] (+X along card length away from I/O bracket)")
    ax.set_ylabel("Y_card [mm] (+Y along card height away from PCIe edge)")
    ax.set_title("RTX 5070 FE (C4TALYST Community STEP) — Top View (GPU / Fan Side, +Z)\nAll dimensions unverified community STEP; NO internal PCB/die/GDDR7/VRM present", fontsize=10.5, fontweight="bold")
    ax.grid(True, ls=":", alpha=0.4)
    ax.legend(loc="lower right", fontsize=7.5, framealpha=0.92)
    fig.tight_layout()
    fig.savefig(img_dir / "top_gpu_side.png", dpi=200)
    plt.close(fig)

    # --- 2. BOTTOM VIEW (Backplate Side, -Z looking up toward PCB) ---
    fig, ax = plt.subplots(figsize=(12, 6.0), dpi=200)
    add_rect(ax, s["x_min"], s["y_min"], s["dx"], s["dy"], fc="#e2e8f0", ec="#1e293b", lw=2.0, label="Backplate / Shroud (Z = -5.16 mm)")
    # Flow-through fin openings on backplate side
    for fid, flbl in [("FAN_IO_SIDE", "Flow-through\nZone 1 (Ø92)"), ("FAN_TAIL_SIDE", "Flow-through\nZone 2 (Ø92)")]:
        f = by_id[fid]
        cx, cy = (f["x_min"] + f["x_max"]) / 2.0, (f["y_min"] + f["y_max"]) / 2.0
        circ = patches.Circle((cx, cy), 46.0, fc="#f1f5f9", ec="#64748b", lw=1.2, ls="--")
        ax.add_patch(circ)
        ax.text(cx, cy, flbl, ha="center", va="center", fontsize=8, color="#475569")
    add_rect(ax, c1["x_min"], c2["y_min"], c1["dx"], c1["y_max"] - c2["y_min"],
             fc="#fef3c7", ec="#d97706", lw=1.5, hatch="\\\\\\", alpha=0.8,
             label="Central backplate cover (NO back-side SMD/holes in STEP)")
    ax.text((c1["x_min"] + c1["x_max"]) / 2.0, 62.3,
            "CENTRAL BACKPLATE COVER\nZ = -5.16 mm (3.59 mm behind PCB)\nNO PCB MOUNTING HOLES OR\nBACK-SIDE COMPONENTS IN STEP",
            ha="center", va="center", fontsize=8, fontweight="bold", color="#92400e",
            bbox=dict(boxstyle="round,pad=0.35", fc="#fffbeb", ec="#d97706"))
    add_rect(ax, p["x_min"], p["y_min"], p["dx"], p["dy"], fc="#bbf7d0", ec="#15803d", lw=1.5, label="PCIe x16 edge (Z = -1.57..0.00 mm)")
    add_rect(ax, b["x_min"], b["y_min"], b["dx"], b["dy"], fc="#cbd5e1", ec="#334155", lw=1.4, alpha=0.75, label="I/O bracket")
    for sid in ("BRACKET_SCREW_2", "BRACKET_SCREW_3"):
        sc = by_id[sid]
        ax.plot((sc["x_min"] + sc["x_max"]) / 2.0, (sc["y_min"] + sc["y_max"]) / 2.0, "ko", ms=4.5)
    ax.plot(0, 0, "r+", ms=12, mew=2.0)
    ax.set_xlim(-30, 270)
    ax.set_ylim(-25, 130)
    ax.set_aspect("equal")
    ax.set_xlabel("X_card [mm] (projected in card X-Y frame)")
    ax.set_ylabel("Y_card [mm]")
    ax.set_title("RTX 5070 FE (C4TALYST Community STEP) — Bottom View (Backplate Side, -Z)\nBackplate outer surface at Z = -5.16 mm (3.59 mm secondary-side clearance)", fontsize=10.5, fontweight="bold")
    ax.grid(True, ls=":", alpha=0.4)
    ax.legend(loc="lower right", fontsize=7.5, framealpha=0.92)
    fig.tight_layout()
    fig.savefig(img_dir / "bottom_backplate_side.png", dpi=200)
    plt.close(fig)

    # --- 3. SIDE ELEVATION (X-Z) & REAR I/O VIEW (Z-Y) ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), dpi=200, gridspec_kw={"width_ratios": [2.2, 1.0]})

    # Left panel: X-Z Side Elevation
    add_rect(ax1, 0.0, -5.16, 241.0, 40.0, fc="#e8edf2", ec="#1f2937", lw=1.8, label="2-slot shroud (40.0 mm)")
    add_rect(ax1, 45.54, -1.57, 99.70, 1.57, fc="#16a34a", ec="#14532d", lw=1.2, label="PCIe PCB plane (Z=-1.57..0.00)")
    add_rect(ax1, -12.79, -5.57, 12.79, 40.41, fc="#cbd5e1", ec="#334155", lw=1.2, label="I/O bracket (40.41 mm)")
    add_rect(ax1, 134.31, 5.41, 13.67, 18.85, fc="#f97316", ec="#7c2d12", lw=1.3, alpha=0.85, label="12V-2x6 (Z=5.41..24.27)")
    add_rect(ax1, -0.86, 6.41, 15.68, 9.45, fc="#7c3aed", ec="#1e1b4b", lw=1.0, alpha=0.75, label="DP/HDMI ports (Z=6.41..15.86)")
    add_rect(ax1, 3.5, 19.84, 92.0, 15.20, fc="#93c5fd", ec="#2563eb", lw=1.1, alpha=0.7, label="2x Fans (Z=19.84..35.04)")
    add_rect(ax1, 145.5, 19.84, 92.0, 15.20, fc="#93c5fd", ec="#2563eb", lw=1.1, alpha=0.7)

    # Datum & 1-slot target lines
    ax1.axhline(0.0, color="#dc2626", lw=1.2, ls="--")
    ax1.text(245, 0.0, "Z=0.00\nGPU PCB datum", color="#dc2626", fontsize=7.5, va="center",
             bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))
    ax1.axhline(16.0, color="#059669", lw=1.1, ls="-.")
    ax1.text(245, 16.0, "Z≈16 mm\n1-slot target\n(Kemer)", color="#059669", fontsize=7.5, va="center",
             bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))

    dim_arrow(ax1, (-22, -5.16), (-22, 34.84), "40.0 mm\n(2-slot)", offset=(-14, 0), fontsize=7.5)
    dim_arrow(ax1, (200, -5.16), (200, 0.0), "5.16", offset=(11, 0), fontsize=7)
    dim_arrow(ax1, (200, 0.0), (200, 34.84), "34.84", offset=(12, 0), fontsize=7)

    ax1.set_xlim(-42, 285)
    ax1.set_ylim(-14, 46)
    ax1.set_xlabel("X_card [mm]")
    ax1.set_ylabel("Z_card [mm] (+Z toward GPU die / fans)")
    ax1.set_title("Side Elevation (X–Z Plane): Z-Stack & 1-Slot Target", fontsize=10, fontweight="bold")
    ax1.grid(True, ls=":", alpha=0.4)
    ax1.legend(loc="lower right", fontsize=7, ncol=2, framealpha=0.92)

    # Right panel: Rear I/O End View (Z-Y)
    add_rect(ax2, -5.57, -15.10, 40.41, 120.81, fc="#e2e8f0", ec="#334155", lw=1.5, label="I/O Bracket")
    add_rect(ax2, -5.16, 13.80, 40.0, 97.0, fc="none", ec="#1f2937", lw=1.4, ls="--", label="Shroud outline")
    add_rect(ax2, -1.57, 0.0, 1.57, 15.0, fc="#16a34a", ec="#14532d", lw=1.2, label="PCIe PCB")
    for pid, z0, z1, col in [
        ("HDMI_1", 6.58, 14.58, "#ef4444"),
        ("DP_1", 6.41, 15.86, "#7c3aed"),
        ("DP_2", 6.41, 15.86, "#7c3aed"),
        ("DP_3", 6.41, 15.86, "#7c3aed"),
    ]:
        d = by_id[pid]
        add_rect(ax2, z0, d["y_min"], z1 - z0, d["dy"], fc=col, ec="#111827", lw=0.9, alpha=0.8)
        ax2.text(z1 + 1.5, (d["y_min"] + d["y_max"]) / 2.0, pid, fontsize=7, va="center", color=col, fontweight="bold")
    ax2.axvline(0.0, color="#dc2626", lw=1.0, ls="--")
    ax2.axvline(16.0, color="#059669", lw=1.0, ls="-.")
    ax2.set_xlim(-14, 44)
    ax2.set_ylim(-22, 120)
    ax2.set_aspect("equal")
    ax2.set_xlabel("Z_card [mm]")
    ax2.set_ylabel("Y_card [mm]")
    ax2.set_title("Rear I/O View (Z–Y)\nAll 4 ports in 1st slot", fontsize=10, fontweight="bold")
    ax2.grid(True, ls=":", alpha=0.4)

    fig.tight_layout()
    fig.savefig(img_dir / "side_elevation.png", dpi=200)
    plt.close(fig)


def render_3d_envelope_iso(step_path: Path, out_png: Path) -> None:
    """Render isometric 3D preview of our freshly generated ENV-04_pcb_envelope.step using PyVista."""
    import pyvista as pv
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRep import BRep_Tool
    from OCP.STEPControl import STEPControl_Reader
    from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS

    reader = STEPControl_Reader()
    reader.ReadFile(str(step_path))
    reader.TransferRoots()
    shape = reader.OneShape()
    BRepMesh_IncrementalMesh(shape, 0.3, False, 0.3, True).Perform()

    pv.OFF_SCREEN = True
    pl = pv.Plotter(off_screen=True, window_size=(1200, 800))
    pl.set_background("white")

    colors = [
        "#cbd5e1",  # shroud
        "#f59e0b",  # central PCB estimate
        "#16a34a",  # PCIe edge
        "#64748b",  # bracket plate
        "#64748b",  # bracket flange
        "#ef4444",  # HDMI
        "#7c3aed",  # DP1
        "#7c3aed",  # DP2
        "#7c3aed",  # DP3
        "#f97316",  # 12V-2x6
        "#3b82f6",  # fan1
        "#3b82f6",  # fan2
    ]
    opacities = [0.22, 0.85, 0.95, 0.90, 0.90, 0.95, 0.95, 0.95, 0.95, 0.95, 0.35, 0.35]

    exp_s = TopExp_Explorer(shape, TopAbs_SOLID)
    sidx = 0
    while exp_s.More():
        solid = exp_s.Current()
        pts = []
        faces = []
        pt_offset = 0
        exp_f = TopExp_Explorer(solid, TopAbs_FACE)
        while exp_f.More():
            f = TopoDS.Face_s(exp_f.Current())
            loc = TopLoc_Location()
            tri = BRep_Tool.Triangulation_s(f, loc)
            if tri is not None:
                trsf = loc.Transformation()
                for i in range(1, tri.NbNodes() + 1):
                    p = tri.Node(i).Transformed(trsf)
                    pts.append((p.X(), p.Y(), p.Z()))
                for i in range(1, tri.NbTriangles() + 1):
                    t = tri.Triangle(i)
                    n1, n2, n3 = t.Get()
                    faces.extend([3, pt_offset + n1 - 1, pt_offset + n2 - 1, pt_offset + n3 - 1])
                pt_offset += tri.NbNodes()
            exp_f.Next()
        if pts and faces:
            mesh = pv.PolyData(np.array(pts), np.array(faces))
            col = colors[sidx] if sidx < len(colors) else "#94a3b8"
            opa = opacities[sidx] if sidx < len(opacities) else 0.7
            pl.add_mesh(mesh, color=col, opacity=opa, show_edges=True, edge_color="#1e293b", line_width=0.6)
        sidx += 1
        exp_s.Next()

    pl.add_axes(xlabel="X_card", ylabel="Y_card", zlabel="Z_card")
    pl.add_text("ENV-04 Simplified RTX 5070 FE Envelope (build123d primitives, PCI-SIG CEM frame)", font_size=11, color="black")
    pl.camera_position = [(340, -180, 220), (115, 55, 15), (0, 0, 1)]
    out_png.parent.mkdir(parents=True, exist_ok=True)
    pl.screenshot(str(out_png))
    pl.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract RTX 5070 FE reference data from community STEP.")
    parser.add_argument("--step", type=Path, default=DEFAULT_STEP, help="Path to vendor/community STEP file.")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT, help="Output directory (ref/gpu/5070fe).")
    parser.add_argument("--skip-3d-render", action="store_true", help="Skip PyVista 3D screenshot.")
    args = parser.parse_args()

    print(f"[1/5] Parsing XCAF tree from {args.step} ...")
    solid_rows = parse_step_xcaf(args.step)
    print(f"      Extracted {len(solid_rows)} solid instances.")

    solid_csv = args.out_dir / "solid_tree.csv"
    write_csv(solid_csv, solid_rows)
    print(f"[2/5] Wrote {solid_csv}")

    comps = build_components_table(solid_rows)
    comp_csv = args.out_dir / "components.csv"
    write_csv(comp_csv, comps)
    print(f"[3/5] Wrote {comp_csv} ({len(comps)} rows)")

    env_step = args.out_dir / "ENV-04_pcb_envelope.step"
    build_envelope_step(comps, env_step)
    print(f"[4/5] Generated {env_step} from scratch via build123d")

    img_dir = args.out_dir / "img"
    render_2d_views(comps, img_dir)
    if not args.skip_3d_render:
        render_3d_envelope_iso(env_step, img_dir / "env04_3d_iso.png")
    print(f"[5/5] Rendered PNGs to {img_dir}")


if __name__ == "__main__":
    main()
