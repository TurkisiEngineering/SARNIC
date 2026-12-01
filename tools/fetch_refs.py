#!/usr/bin/env python3
"""
Fetch official/open-licensed vendor reference files (STEP + PDF) into the
git-ignored _vendor/ directory and measure every STEP file with OCP to
regenerate ref/vendor_measurements.csv.

Usage:
    python tools/fetch_refs.py --measure            # Measure existing _vendor/ STEPs
    python tools/fetch_refs.py --fetch              # Download all direct-URL references
    python tools/fetch_refs.py --fetch --measure    # Download then measure
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

DEFAULT_VENDOR_DIR = Path(r"C:\NX_MCP_WORKSPACE\sarnic\_vendor")
REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CSV_OUT = REPO_ROOT / "ref" / "vendor_measurements.csv"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

# Direct-downloadable reference manifest:
# (env_id, category, filename, url, extract_zip)
SOURCES: list[tuple[str, str, str, str, bool]] = [
    # ENV-01: Mini-ITX Board (Intel Mini-ITX Addendum v2.0 + AM5 & LGA1851 ITX board manuals)
    (
        "ENV-01",
        "board",
        "Intel_Mini-ITX_Addendum_v2.0.pdf",
        "https://archive.org/download/manualzz-id-45616/45616.pdf",
        False,
    ),
    (
        "ENV-01",
        "board",
        "ASRock_B650I_Lightning_WiFi_manual.pdf",
        "https://download.asrock.com/Manual/B650I%20Lightning%20WiFi.pdf",
        False,
    ),
    (
        "ENV-01",
        "board",
        "ASRock_Z890I_Nova_WiFi_manual.pdf",
        "https://download.asrock.com/Manual/Z890I%20Nova%20WiFi.pdf",
        False,
    ),
    # ENV-02 / ENV-03: SFX & SFX-L PSU
    (
        "ENV-02",
        "psu",
        "RetroBrik_sfx_power.step",
        "https://raw.githubusercontent.com/mathieu-abati/RetroBrik/master/cad/step/sfx_power.step",
        False,
    ),
    (
        "ENV-02",
        "psu",
        "SilverStone_SX700-PT_manual.pdf",
        "https://www.silverstonetek.com/upload/downloads/Manual/power/en-sx700-pt-manual.pdf",
        False,
    ),
    (
        "ENV-02",
        "psu",
        "SilverStone_SX700-PT_datasheet.pdf",
        "https://www.silverstonetek.com/upload/sstedm/sx700-pt/SX700-PT-Product_sheet-EN.pdf",
        False,
    ),
    (
        "ENV-03",
        "psu",
        "SilverStone_SX800-LTI_manual.pdf",
        "https://www.silverstonetek.com/upload/downloads/Manual/power/en-sx800-lti-manual.pdf",
        False,
    ),
    (
        "ENV-03",
        "psu",
        "SilverStone_SX800-LTI_datasheet.pdf",
        "https://www.silverstonetek.com/upload/sstedm/sx800-lti/sx800-lti-edm-en.pdf",
        False,
    ),
    # ENV-05: PCIe 4.0 x16 Riser (Official ADT-Link R3335W STEP + PDF archive)
    (
        "ENV-05",
        "riser",
        "ADT_R3335W.zip",
        "https://www.adt.link/Uploads/download/ADT_R3335W.zip",
        True,
    ),
    # ENV-06: Radiator 280x30 (Official Alphacool NexXxoS ST30 280mm 14197 + V.2 14280)
    (
        "ENV-06",
        "radiator",
        "Alphacool_14197_NexXxoS_ST30_280mm.stp",
        "https://3dcenter.alphacool.com/stl/14197_0.stp",
        False,
    ),
    (
        "ENV-06",
        "radiator",
        "Alphacool_14197_NexXxoS_ST30_280mm_datasheet.pdf",
        "https://download.alphacool.com/datasheet/ENG_14197_Alphacool_NexXxoS_ST30_Full_Copper_280mm_radiator_datasheet.pdf",
        False,
    ),
    (
        "ENV-06",
        "radiator",
        "Alphacool_14280_NexXxoS_ST30_280mm_V2.stp",
        "https://3dcenter.alphacool.com/stl/14280_0.stp",
        False,
    ),
    # ENV-07: Fan 140x140x25 (Official Alphacool Core 140mm PWM 24853)
    (
        "ENV-07",
        "fan",
        "Alphacool_24853_Core_140mm_PWM_140x140x25.stp",
        "https://3dcenter.alphacool.com/stl/24853_0.stp",
        False,
    ),
    (
        "ENV-07",
        "fan",
        "Alphacool_24853_Core_140mm_PWM_datasheet.pdf",
        "https://download.alphacool.com/datasheet/ENG_24853_Alphacool_Core_140mm_fan_PWM_2000rpm_(140x140x25mm)_datasheet.pdf",
        False,
    ),
    # ENV-08: DDC Pump (Official Alphacool ES Laing DDC310 13991 + Core DDCzero 13867 + DDC 4.2 PWM PDF)
    (
        "ENV-08",
        "pump",
        "Alphacool_13991_Laing_DDC310.stp",
        "https://3dcenter.alphacool.com/stl/13991_0.stp",
        False,
    ),
    (
        "ENV-08",
        "pump",
        "Alphacool_13991_Laing_DDC310_datasheet.pdf",
        "https://download.alphacool.com/datasheet/ENG_13991_Alphacool_ES_Laing_DDC310_Pump_-_Single_black_plastic_bottom_datasheet.pdf",
        False,
    ),
    (
        "ENV-08",
        "pump",
        "Alphacool_13996_Laing_DDC_4.2_PWM_datasheet.pdf",
        "https://download.alphacool.com/datasheet/ENG_13996_Laing_DDC-pump_12V_DDC_4.2_PWM_datasheet.pdf",
        False,
    ),
    (
        "ENV-08",
        "pump",
        "Alphacool_13867_Core_DDCzero_PWM.stp",
        "https://3dcenter.alphacool.com/stl/13867_0.stp",
        False,
    ),
    # ENV-09: G1/4 Fittings (Official Alphacool Eiszapfen 16/10, 13/10, 90deg rotary, HF plug)
    (
        "ENV-09",
        "fitting",
        "Alphacool_17232_Eiszapfen_16-10mm_G1-4_straight.stp",
        "https://3dcenter.alphacool.com/stl/17232_0.stp",
        False,
    ),
    (
        "ENV-09",
        "fitting",
        "Alphacool_17234_Eiszapfen_16-10mm_G1-4_straight_datasheet.pdf",
        "https://download.alphacool.com/datasheet/ENG_17234_Alphacool_Eiszapfen_16-10mm_compression_fitting_G1-4_-_deep_black_sixpack_datasheet.pdf",
        False,
    ),
    (
        "ENV-09",
        "fitting",
        "Alphacool_17236_Eiszapfen_16-10mm_90deg_rotary_G1-4.stp",
        "https://3dcenter.alphacool.com/stl/17236_0.stp",
        False,
    ),
    (
        "ENV-09",
        "fitting",
        "Alphacool_17230_Eiszapfen_13-10mm_90deg_rotary_G1-4.stp",
        "https://3dcenter.alphacool.com/stl/17230_0.stp",
        False,
    ),
    (
        "ENV-09",
        "fitting",
        "Alphacool_17228_Eiszapfen_13-10mm_G1-4_straight_datasheet.pdf",
        "https://download.alphacool.com/datasheet/ENG_17228_Alphacool_Eiszapfen_13-10mm_compression_fitting_G1-4_-_deep_black_sixpack_datasheet.pdf",
        False,
    ),
    (
        "ENV-09",
        "fitting",
        "Alphacool_17198_HF_G1-4_plug.stp",
        "https://3dcenter.alphacool.com/stl/17198_0.stp",
        False,
    ),
    (
        "ENV-09",
        "fitting",
        "Alphacool_17198_HF_G1-4_plug_datasheet.pdf",
        "https://download.alphacool.com/datasheet/ENG_17198_Alphacool_HF_screw-in_seal_plug_G1-4_-_deep_black_datasheet.pdf",
        False,
    ),
    # ENV-10: IEC C14 Panel Inlet & C13 Extension Connectors (Official Schurter PDFs)
    (
        "ENV-10",
        "power",
        "Schurter_6100-3_C14_screw_inlet_datasheet.pdf",
        "https://www.schurter.com/en/datasheet/typ_6100-3.pdf",
        False,
    ),
    (
        "ENV-10",
        "power",
        "Schurter_6100-4_C14_snap_inlet_datasheet.pdf",
        "https://www.schurter.com/en/datasheet/typ_6100-4.pdf",
        False,
    ),
    (
        "ENV-10",
        "power",
        "Schurter_4781_C13_connector_datasheet.pdf",
        "https://www.schurter.com/en/datasheet/typ_4781.pdf",
        False,
    ),
    (
        "ENV-10",
        "power",
        "Schurter_4782_C13_angled_connector_datasheet.pdf",
        "https://www.schurter.com/en/datasheet/typ_4782.pdf",
        False,
    ),
    # ENV-11: Vandal Power Switch (16mm / 19mm) & USB-C Receptacle
    (
        "ENV-11",
        "io",
        "ESwitch_PV6_16mm_vandal_switch_datasheet.pdf",
        "https://configured-product-images.s3.amazonaws.com/Datasheets/PV6.pdf",
        False,
    ),
    (
        "ENV-11",
        "io",
        "ESwitch_PV6F240SS-341_2D_drawing.pdf",
        "https://configured-product-images.s3.amazonaws.com/2D/specs/PV6F240SS-341.pdf",
        False,
    ),
    (
        "ENV-11",
        "io",
        "ESwitch_PV4_19mm_vandal_switch_datasheet.pdf",
        "https://configured-product-images.s3.amazonaws.com/Datasheets/PV4.pdf",
        False,
    ),
    (
        "ENV-11",
        "io",
        "KiCad_USB_C_Receptacle_Amphenol_12401610E4-2A.step",
        "https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/master/Connector_USB.3dshapes/USB_C_Receptacle_Amphenol_12401610E4-2A.step",
        False,
    ),
    # ENV-12: Storage (M.2 2280 + 2.5" 7mm SATA SSDs — Official Kingston PDFs)
    (
        "ENV-12",
        "storage",
        "Kingston_KC3000_M2_2280_datasheet.pdf",
        "https://www.kingston.com/datasheets/KC3000_us.pdf",
        False,
    ),
    (
        "ENV-12",
        "storage",
        "Kingston_NV2_M2_2280_datasheet.pdf",
        "https://www.kingston.com/datasheets/SNV2S_us.pdf",
        False,
    ),
    (
        "ENV-12",
        "storage",
        "Kingston_A400_2.5_7mm_datasheet.pdf",
        "https://www.kingston.com/datasheets/SA400S37_us.pdf",
        False,
    ),
    (
        "ENV-12",
        "storage",
        "Kingston_DC600M_2.5_7mm_datasheet.pdf",
        "https://www.kingston.com/datasheets/SEDC600M_us.pdf",
        False,
    ),
    # ENV-13: DDR5 UDIMM (Low-profile 31.25mm + Tall heatspreader ~35-44mm — Official Kingston PDFs)
    (
        "ENV-13",
        "dimm",
        "Kingston_KVR48U40BD8K2-64_DDR5_UDIMM_datasheet.pdf",
        "https://www.kingston.com/datasheets/KVR48U40BD8K2-64.pdf",
        False,
    ),
    (
        "ENV-13",
        "dimm",
        "Kingston_KVR56U46BS8-16_DDR5_UDIMM_datasheet.pdf",
        "https://www.kingston.com/datasheets/KVR56U46BS8-16.pdf",
        False,
    ),
    (
        "ENV-13",
        "dimm",
        "Kingston_FURY_Beast_DDR5_KF560C36BBEK2-32_datasheet.pdf",
        "https://www.kingston.com/datasheets/KF560C36BBEK2-32.pdf",
        False,
    ),
    (
        "ENV-13",
        "dimm",
        "Kingston_FURY_Renegade_DDR5_KF564C32RSK2-32_datasheet.pdf",
        "https://www.kingston.com/datasheets/KF564C32RSK2-32.pdf",
        False,
    ),
    # CPU (ENV-01 / Sütun): AM5 + LGA1700/1851 Official Alphacool Apex 1 STEPs + mounting frame PDFs
    (
        "ENV-01",
        "cpu",
        "Alphacool_13893_Apex1_AM5_CPU_Cooler.stp",
        "https://3dcenter.alphacool.com/stl/13893_0.stp",
        False,
    ),
    (
        "ENV-01",
        "cpu",
        "Alphacool_13893_Apex1_AM5_datasheet.pdf",
        "https://download.alphacool.com/datasheet/ENG_13893_Alphacool_Apex_1_CPU_cooler_AM5_datasheet.pdf",
        False,
    ),
    (
        "ENV-01",
        "cpu",
        "Alphacool_10217_AM4-AM5_Mounting_Frame_datasheet.pdf",
        "https://download.alphacool.com/datasheet/ENG_10217_Alphacool_Mounting_Frame_Core_CPU_cooler_AM4-AM5_datasheet.pdf",
        False,
    ),
    (
        "ENV-01",
        "cpu",
        "Alphacool_13851_Apex1_LGA1700-1851_CPU_Cooler.stp",
        "https://3dcenter.alphacool.com/stl/13851_0.stp",
        False,
    ),
    (
        "ENV-01",
        "cpu",
        "Alphacool_13851_Apex1_LGA1700-1851_datasheet.pdf",
        "https://download.alphacool.com/datasheet/ENG_13851_Alphacool_Apex_1_CPU_Cooler_LGA_1700-1851_datasheet.pdf",
        False,
    ),
    (
        "ENV-01",
        "cpu",
        "Alphacool_10216_LGA1700-1851_Mounting_Frame_datasheet.pdf",
        "https://download.alphacool.com/datasheet/ENG_10216_Alphacool_Mounting_Frame_Core_CPU_cooler_LGA_1700_datasheet.pdf",
        False,
    ),
]

CATEGORY_TO_ENV = {
    "board": "ENV-01",
    "psu": "ENV-02",
    "gpu": "ENV-04",
    "riser": "ENV-05",
    "radiator": "ENV-06",
    "fan": "ENV-07",
    "pump": "ENV-08",
    "fitting": "ENV-09",
    "power": "ENV-10",
    "io": "ENV-11",
    "storage": "ENV-12",
    "dimm": "ENV-13",
    "cpu": "ENV-01",
}

# Expected maximum dimension range [min_mm, max_mm] per category for scale sanity check
EXPECTED_MAX_DIM_MM = {
    "board": (150.0, 220.0),
    "psu": (90.0, 160.0),
    "gpu": (180.0, 360.0),
    "riser": (80.0, 450.0),
    "radiator": (270.0, 360.0),
    "fan": (135.0, 150.0),
    "pump": (55.0, 120.0),
    "fitting": (12.0, 60.0),
    "power": (20.0, 80.0),
    "io": (5.0, 60.0),
    "storage": (65.0, 120.0),
    "dimm": (120.0, 150.0),
    "cpu": (50.0, 140.0),
}


def fetch_all(vendor_dir: Path, force: bool = False) -> None:
    def _download(item: tuple[str, str, str, str, bool]) -> str:
        _, cat, fname, url, extract_zip = item
        dest_dir = vendor_dir / cat
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / fname
        if dest.exists() and not force:
            status = f"[SKIP exists] {cat}/{fname}"
        else:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=180) as r:
                    data = r.read()
                dest.write_bytes(data)
                status = f"[OK] {cat}/{fname} ({len(data):,} B)"
            except Exception as exc:
                return f"[ERR] {cat}/{fname}: {exc}"
        if extract_zip and dest.exists():
            try:
                with zipfile.ZipFile(dest, "r") as zf:
                    zf.extractall(dest_dir)
                status += f" [extracted {len(zf.namelist())} files]"
            except Exception as exc:
                status += f" [extract ERR: {exc}]"
        return status

    with ThreadPoolExecutor(max_workers=4) as pool:
        for line in pool.map(_download, SOURCES):
            print(line, flush=True)


def measure_step_file(step_path: Path) -> dict[str, Any]:
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPControl import STEPControl_Reader
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer

    reader = STEPControl_Reader()
    status = reader.ReadFile(str(step_path))
    if status != IFSelect_RetDone:
        raise RuntimeError(f"STEPControl_Reader failed (status={status})")
    reader.TransferRoots()
    shape = reader.OneShape()

    bbox = Bnd_Box()
    if step_path.stat().st_size <= 5_000_000:
        BRepBndLib.AddOptimal_s(shape, bbox, True, False)
    else:
        BRepBndLib.Add_s(shape, bbox, True)
    xmin, ymin, zmin, xmax, ymax, zmax = bbox.Get()

    solids = 0
    exp = TopExp_Explorer(shape, TopAbs_SOLID)
    while exp.More():
        solids += 1
        exp.Next()

    dx = xmax - xmin
    dy = ymax - ymin
    dz = zmax - zmin
    return {
        "solids": solids,
        "dx_mm": round(dx, 3),
        "dy_mm": round(dy, 3),
        "dz_mm": round(dz, 3),
        "xmin": round(xmin, 3),
        "ymin": round(ymin, 3),
        "zmin": round(zmin, 3),
        "xmax": round(xmax, 3),
        "ymax": round(ymax, 3),
        "zmax": round(zmax, 3),
    }


def check_scale(category: str, dx: float, dy: float, dz: float) -> tuple[bool, str]:
    max_dim = max(dx, dy, dz)
    min_exp, max_exp = EXPECTED_MAX_DIM_MM.get(category, (5.0, 500.0))
    if max_dim < 1.0:
        return False, f"max_dim={max_dim:.3f}mm (likely meters, x1000)"
    if min_exp <= max_dim <= max_exp:
        return True, "mm scale OK"
    if min_exp <= max_dim * 25.4 <= max_exp:
        return False, f"max_dim={max_dim:.3f} (likely inches, x25.4)"
    if min_exp <= max_dim * 1000.0 <= max_exp:
        return False, f"max_dim={max_dim:.3f} (likely meters, x1000)"
    return False, f"max_dim={max_dim:.3f}mm outside expected [{min_exp:.0f}, {max_exp:.0f}]mm"


def measure_all(vendor_dir: Path, csv_out: Path) -> None:
    step_files = sorted(
        p
        for p in vendor_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in {".step", ".stp"}
    )
    rows: list[dict[str, Any]] = []
    for sp in step_files:
        rel = sp.relative_to(vendor_dir)
        category = rel.parts[0] if len(rel.parts) > 1 else "unknown"
        env_id = CATEGORY_TO_ENV.get(category, "ENV-??")
        if category == "psu" and ("sfx-l" in sp.name.lower() or "130" in sp.name.lower()):
            env_id = "ENV-03"
        try:
            m = measure_step_file(sp)
            scale_ok, note = check_scale(category, m["dx_mm"], m["dy_mm"], m["dz_mm"])
            row = {
                "ENV": env_id,
                "category": category,
                "filename": rel.as_posix(),
                **m,
                "scale_ok": str(scale_ok).lower(),
                "notes": note,
            }
            print(
                f"[MEASURED] {rel.as_posix()}: solids={m['solids']}, "
                f"{m['dx_mm']:.2f} x {m['dy_mm']:.2f} x {m['dz_mm']:.2f} mm ({note})",
                flush=True,
            )
        except Exception as exc:
            row = {
                "ENV": env_id,
                "category": category,
                "filename": rel.as_posix(),
                "solids": -1,
                "dx_mm": "",
                "dy_mm": "",
                "dz_mm": "",
                "xmin": "",
                "ymin": "",
                "zmin": "",
                "xmax": "",
                "ymax": "",
                "zmax": "",
                "scale_ok": "false",
                "notes": f"READ ERROR: {exc}",
            }
            print(f"[ERR] {rel.as_posix()}: {exc}", flush=True)
        rows.append(row)

    csv_out.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "ENV",
        "category",
        "filename",
        "solids",
        "dx_mm",
        "dy_mm",
        "dz_mm",
        "xmin",
        "ymin",
        "zmin",
        "xmax",
        "ymax",
        "zmax",
        "scale_ok",
        "notes",
    ]
    with csv_out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nWrote {len(rows)} STEP measurements to {csv_out}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--vendor-dir",
        type=Path,
        default=DEFAULT_VENDOR_DIR,
        help="Path to git-ignored _vendor directory (default: C:\\NX_MCP_WORKSPACE\\sarnic\\_vendor)",
    )
    parser.add_argument(
        "--csv-out",
        type=Path,
        default=DEFAULT_CSV_OUT,
        help="Output CSV path (default: ref/vendor_measurements.csv)",
    )
    parser.add_argument("--fetch", action="store_true", help="Download direct-URL references")
    parser.add_argument("--force", action="store_true", help="Re-download existing files")
    parser.add_argument("--measure", action="store_true", help="Measure all STEP files with OCP")
    args = parser.parse_args()

    if not args.fetch and not args.measure:
        args.measure = True

    if args.fetch:
        fetch_all(args.vendor_dir, force=args.force)
    if args.measure:
        measure_all(args.vendor_dir, args.csv_out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
