"""SARNIÇ S1 (SRN-S1) — NX 2206 Parametric Envelope Builder (ENV-08 .. ENV-13).

Re-runnable NXOpen Python journal that reads master dimensions from
``spec/params.yaml`` and builds native Siemens NX 2206 ``.prt`` and AP242
``.stp`` reference envelopes in ``ref/envelopes/`` for Issue #3 (Part 2):

  - ENV-08_ddc_pump
  - ENV-09a_g14_straight
  - ENV-09b_g14_rotary90
  - ENV-09c_g14_plug
  - ENV-10_iec_c14_inlet
  - ENV-11a_vandal_switch_16mm
  - ENV-11b_panel_usbc
  - ENV-12a_m2_2280
  - ENV-12b_drive_2p5
  - ENV-13_ddr5_dimm

Launch via PowerShell:
    $env:NXJ_MAX_PARALLEL = '3'
    & C:\\Users\\marya\\.claude\\skills\\nx-journal-core\\scripts\\run_journal.ps1 `
        -Script <repo>/cad/nx/env/build_env_08_13.py `
        -WorkDir <repo>/_work `
        -JArgs <repo>,<repo>/ref/envelopes,<repo>/_work `
        -TimeoutSec 900
"""

import json
import os
import re
import sys
import traceback

sys.path.insert(0, os.environ.get("NXH_DIR", r"C:\Users\marya\.claude\skills\nx-journal-core\scripts"))

import NXOpen
import NXOpen.Features
import nxh
import nxf


# ---------------------------------------------------------------------------
# Pure-Python spec/params.yaml loader (works in NX embedded Python 3.10)
# ---------------------------------------------------------------------------
def _parse_scalar(raw):
    s = raw.strip()
    if not s:
        return None
    # Strip inline comment outside quotes
    if s[0] in ('"', "'"):
        q = s[0]
        end = s.find(q, 1)
        if end != -1:
            return s[1:end]
        return s.strip(q)
    if "#" in s:
        s = s.split("#", 1)[0].strip()
    if s in ("null", "Null", "NULL", "~", ""):
        return None
    if s in ("true", "True"):
        return True
    if s in ("false", "False"):
        return False
    try:
        if "." in s or "e" in s.lower():
            return float(s)
        return int(s)
    except ValueError:
        return s


def load_params_yaml(yaml_path):
    """Load spec/params.yaml using PyYAML if available, else stdlib parser."""
    try:
        import yaml  # type: ignore
        with open(yaml_path, "r", encoding="utf-8") as fh:
            return yaml.safe_load(fh)
    except ImportError:
        pass

    root = {}
    stack = [(-1, root)]
    with open(yaml_path, "r", encoding="utf-8") as fh:
        for raw_line in fh:
            stripped = raw_line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            indent = len(raw_line) - len(raw_line.lstrip(" "))
            if ":" not in stripped:
                continue
            key, val_part = stripped.split(":", 1)
            key = key.strip()
            val_part = val_part.strip()
            while len(stack) > 1 and stack[-1][0] >= indent:
                stack.pop()
            parent = stack[-1][1]
            if not val_part or val_part.startswith("#"):
                child = {}
                parent[key] = child
                stack.append((indent, child))
            else:
                parent[key] = _parse_scalar(val_part)
    return root


def pget(params, dot_path, default=None):
    cur = params
    for k in dot_path.split("."):
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    if isinstance(cur, dict) and "value" in cur:
        v = cur["value"]
        return default if v is None else v
    return default if cur is None else cur


# ---------------------------------------------------------------------------
# Common sketch-rect-extrude helper (fully constrained, associative)
# ---------------------------------------------------------------------------
def centered_box_extrude(part, d, plane, haxis, center_xyz, w_expr, h_expr,
                         vec, start_expr, end_expr, op=None, target=None, name="sk_rect"):
    ctr = nxh.point(part, float(center_xyz[0]), float(center_xyz[1]), float(center_xyz[2]))
    sk = nxf.new_sketch(part, plane, haxis, ctr, name=name)
    nxf.sketch_rect_centered(part, sk, ctr, w_expr, h_expr)
    st = nxf.finish_sketch(sk)
    if st["dof"] != 0 or st["auto_dims"] != 0:
        raise RuntimeError(f"Sketch {name} not fully constrained: {st}")
    sec = nxh.section_feature(part, [sk.Feature], curves_only=True)
    feat = nxh.extrude(part, sec, vec, start_expr, end_expr, op=op, target=target, origin=center_xyz)
    return feat, (target if (op is not None and op != nxh.BOOL.Create and target is not None) else feat.GetBodies()[0])


# ---------------------------------------------------------------------------
# Envelope builders
# ---------------------------------------------------------------------------
def build_env_08_ddc_pump(part, params):
    """ENV-08: Laing / Xylem DDC pump motor envelope.
    Origin: XY center at mounting flange / O-ring mating face (Z=0).
    +Z: motor body (0 .. +38 mm). Z=0 face carries Ø46 x 4 mm impeller/O-ring seat recess.
    4x Ø4.5 mm M4 clearance mounting holes on 50 x 50 mm square.
    """
    d = nxh.Datums(part)
    w = float(pget(params, "loop.pump.body_width", 62.0))
    dep = float(pget(params, "loop.pump.body_depth", 62.0))
    h = float(pget(params, "loop.pump.body_height", 38.0))
    pitch = float(pget(params, "loop.pump.mounting_hole_spacing", 50.0))

    nxh.expr(part, "pump_w", w, "mm", "params.yaml: loop.pump.body_width")
    nxh.expr(part, "pump_d", dep, "mm", "params.yaml: loop.pump.body_depth")
    nxh.expr(part, "pump_h", h, "mm", "params.yaml: loop.pump.body_height (DDC 4.2 PWM / heatsink worst-case)")
    nxh.expr(part, "bolt_pitch", pitch, "mm", "params.yaml: loop.pump.mounting_hole_spacing")
    nxh.expr(part, "bolt_dia", 4.5, "mm", "M4 clearance hole dia (4x corner mounting)")
    nxh.expr(part, "oring_seat_dia", 46.0, "mm", "DDC O-ring / impeller mating seat indicator dia")
    nxh.expr(part, "oring_seat_depth", 4.0, "mm", "DDC O-ring / impeller mating seat indicator depth")

    _, body = centered_box_extrude(
        part, d, d.xy, d.x, (0.0, 0.0, 0.0),
        "pump_w", "pump_d", (0, 0, 1), "0", "pump_h", name="sk_ddc_body"
    )

    # Ø46 x 4 mm impeller / O-ring seat indicator on Z=0 mating face (recessed into +Z)
    nxh.cylinder(
        part, (0.0, 0.0, 0.0), (0, 0, 1),
        "oring_seat_dia", "oring_seat_depth",
        op=nxh.BOOL.Subtract, target=body
    )

    # 4x Ø4.5 mm through mounting holes on 50 x 50 mm square
    pts = [
        ("bolt_pitch/2", "bolt_pitch/2", 0.0),
        ("-bolt_pitch/2", "bolt_pitch/2", 0.0),
        ("-bolt_pitch/2", "-bolt_pitch/2", 0.0),
        ("bolt_pitch/2", "-bolt_pitch/2", 0.0),
    ]
    nxf.hole(part, body, pts, "bolt_dia", depth=None, vector=(0, 0, 1))
    return body


def build_env_09a_g14_straight(part, params):
    """ENV-09a: G1/4 straight compression fitting (Alphacool Eiszapfen 16/10 & 13/10 worst-case).
    Origin: XY center at G1/4 O-ring sealing face (Z=0).
    -Z: G1/4 thread (-5 .. 0 mm). +Z: body/compression collar (0 .. +22 mm, Ø22.1 mm).
    """
    g14_d = float(pget(params, "loop.g14_thread.major_dia", 13.157))

    nxh.expr(part, "g14_major_dia", g14_d, "mm", "params.yaml: loop.g14_thread.major_dia (ISO 228-1)")
    nxh.expr(part, "thread_len", 5.0, "mm", "Alphacool Eiszapfen 17232 G1/4 thread length")
    nxh.expr(part, "collar_od", 22.1, "mm", "Alphacool Eiszapfen 17232 compression collar OD (16/10 worst-case)")
    nxh.expr(part, "body_h", 22.0, "mm", "Height above Z=0 sealing face (total 27.0 mm incl. 5 mm thread)")
    nxh.expr(part, "base_h", 5.0, "mm", "Base knurl/seal collar height")
    nxh.expr(part, "waist_od", 18.0, "mm", "Mid-body waist diameter")
    nxh.expr(part, "waist_h", 5.0, "mm", "Mid-body waist height")
    nxh.expr(part, "ring_h", "body_h - base_h - waist_h", "mm", "Upper compression ring height")

    # Main body base collar (0 .. 5 mm)
    _, body = nxh.cylinder(part, (0.0, 0.0, 0.0), (0, 0, 1), "collar_od", "base_h")
    # Thread below Z=0 (0 .. -5 mm)
    nxh.cylinder(part, (0.0, 0.0, 0.0), (0, 0, -1), "g14_major_dia", "thread_len",
                 op=nxh.BOOL.Unite, target=body)
    # Waist (5 .. 10 mm)
    nxh.cylinder(part, (0.0, 0.0, 5.0), (0, 0, 1), "waist_od", "waist_h",
                 op=nxh.BOOL.Unite, target=body)
    # Upper compression ring (10 .. 22 mm)
    nxh.cylinder(part, (0.0, 0.0, 10.0), (0, 0, 1), "collar_od", "ring_h",
                 op=nxh.BOOL.Unite, target=body)
    return body


def build_env_09b_g14_rotary90(part, params):
    """ENV-09b: G1/4 90-degree rotary compression fitting (Alphacool Eiszapfen 17236).
    Origin: XY center at G1/4 O-ring sealing face (Z=0), 90 deg outlet along +X.
    -Z: G1/4 thread (-5 .. 0 mm).
    +Z: rotary tower (0 .. +35 mm, Ø22.0 mm collar).
    +X: horizontal side branch (center at Z=24.0 mm, X=0 .. +24.5 mm -> total X span 35.5 mm).
    """
    g14_d = float(pget(params, "loop.g14_thread.major_dia", 13.157))

    nxh.expr(part, "g14_major_dia", g14_d, "mm", "params.yaml: loop.g14_thread.major_dia (ISO 228-1)")
    nxh.expr(part, "thread_len", 5.0, "mm", "G1/4 male thread length below Z=0")
    nxh.expr(part, "collar_od", 22.0, "mm", "Rotary collar & compression nut OD (Alphacool 17236)")
    nxh.expr(part, "height_above_seat", 35.0, "mm", "Total height above Z=0 sealing face")
    nxh.expr(part, "side_reach", 35.5, "mm", "Total X envelope from back of collar (-11) to outlet face (+24.5)")
    nxh.expr(part, "elbow_z", "height_above_seat - collar_od/2", "mm", "Horizontal branch axis Z height (24.0 mm)")
    nxh.expr(part, "branch_len", "side_reach - collar_od/2", "mm", "Branch protrusion from Z axis along +X (24.5 mm)")

    # Vertical rotary tower (0 .. +35 mm)
    _, body = nxh.cylinder(part, (0.0, 0.0, 0.0), (0, 0, 1), "collar_od", "height_above_seat")
    # G1/4 male thread (0 .. -5 mm)
    nxh.cylinder(part, (0.0, 0.0, 0.0), (0, 0, -1), "g14_major_dia", "thread_len",
                 op=nxh.BOOL.Unite, target=body)
    # Horizontal 90-deg side branch along +X at Z=24.0 mm
    nxh.cylinder(part, (0.0, 0.0, 24.0), (1, 0, 0), "collar_od", "branch_len",
                 op=nxh.BOOL.Unite, target=body)
    return body


def build_env_09c_g14_plug(part, params):
    """ENV-09c: G1/4 low-profile seal plug (Alphacool HF 17198).
    Origin: XY center at G1/4 O-ring sealing face (Z=0).
    -Z: G1/4 thread (-5 .. 0 mm). +Z: head (0 .. +4.5 mm, Ø18.0 mm).
    """
    g14_d = float(pget(params, "loop.g14_thread.major_dia", 13.157))

    nxh.expr(part, "g14_major_dia", g14_d, "mm", "params.yaml: loop.g14_thread.major_dia (ISO 228-1)")
    nxh.expr(part, "thread_len", 5.0, "mm", "Alphacool 17198 G1/4 thread length")
    nxh.expr(part, "head_od", 18.0, "mm", "Alphacool 17198 plug head OD (STEP measured 18.00 mm)")
    nxh.expr(part, "head_h", 4.5, "mm", "Alphacool 17198 head height above Z=0 (total 9.5 mm)")

    _, body = nxh.cylinder(part, (0.0, 0.0, 0.0), (0, 0, 1), "head_od", "head_h")
    nxh.cylinder(part, (0.0, 0.0, 0.0), (0, 0, -1), "g14_major_dia", "thread_len",
                 op=nxh.BOOL.Unite, target=body)
    return body


def build_env_10_iec_c14_inlet(part, params):
    """ENV-10: IEC 60320 C14 screw-on panel inlet + rear C13/wire keep-out (Schurter 6100-3).
    Origin: XY center at panel front mounting face (Z=0).
    +Z: mounting flange (48 x 23 x 2.5 mm) with 2x Ø3.4 mm holes at 40.0 mm X-pitch.
    -Z: panel body (27.5 x 19.5 mm, Z=[-23.5, 0]) + rear C13 extension keep-out (28.7 x 21.0 mm, Z=[-50.0, -23.5]).
    """
    d = nxh.Datums(part)
    pitch = float(pget(params, "psu.iec_c14_inlet.screw_pitch", 40.0))
    hole_d = float(pget(params, "psu.iec_c14_inlet.screw_hole_dia", 3.4))

    nxh.expr(part, "flange_w", 48.0, "mm", "Schurter 6100-3 datasheet p.3 flange width")
    nxh.expr(part, "flange_h", 23.0, "mm", "Schurter 6100-3 datasheet p.3 flange height")
    nxh.expr(part, "flange_t", 2.5, "mm", "Schurter 6100-3 datasheet p.3 flange thickness")
    nxh.expr(part, "screw_pitch", pitch, "mm", "params.yaml: psu.iec_c14_inlet.screw_pitch")
    nxh.expr(part, "screw_hole_dia", hole_d, "mm", "params.yaml: psu.iec_c14_inlet.screw_hole_dia")
    nxh.expr(part, "body_w", 27.5, "mm", "Schurter 6100-3 body width (cutout 28.0 +0.2/-0 front)")
    nxh.expr(part, "body_h", 19.5, "mm", "Schurter 6100-3 body height (cutout 20.0 +0.2/-0 front)")
    nxh.expr(part, "body_depth", 23.5, "mm", "Schurter 6100-3 rear depth E (quick-connect terminals)")
    nxh.expr(part, "rear_keepout_w", 28.7, "mm", "Schurter 4781/4782 C13 connector width keep-out")
    nxh.expr(part, "rear_keepout_h", 21.0, "mm", "Schurter 4781/4782 C13 connector height keep-out")
    nxh.expr(part, "rear_keepout_total_depth", 50.0, "mm", "Total rear clearance behind panel Z=0 (terminals + wire bend)")

    # Front flange (Z = 0 .. +2.5)
    _, body = centered_box_extrude(
        part, d, d.xy, d.x, (0.0, 0.0, 0.0),
        "flange_w", "flange_h", (0, 0, 1), "0", "flange_t", name="sk_c14_flange"
    )
    # Inlet body behind panel (Z = 0 .. -23.5)
    centered_box_extrude(
        part, d, d.xy, d.x, (0.0, 0.0, 0.0),
        "body_w", "body_h", (0, 0, -1), "0", "body_depth",
        op=nxh.BOOL.Unite, target=body, name="sk_c14_body"
    )
    # Rear C13 extension / wire bend keep-out (Z = -23.5 .. -50.0)
    centered_box_extrude(
        part, d, d.xy, d.x, (0.0, 0.0, 0.0),
        "rear_keepout_w", "rear_keepout_h", (0, 0, -1), "body_depth", "rear_keepout_total_depth",
        op=nxh.BOOL.Unite, target=body, name="sk_c14_keepout"
    )
    # 2x Ø3.4 mm flange mounting holes at X = ±20.0 mm
    pts = [
        ("screw_pitch/2", 0.0, 2.5),
        ("-screw_pitch/2", 0.0, 2.5),
    ]
    nxf.hole(part, body, pts, "screw_hole_dia", depth=None, vector=(0, 0, -1))
    return body


def build_env_11a_vandal_switch_16mm(part, params):
    """ENV-11a: 16 mm anti-vandal power switch (E-Switch PV6 Series).
    Origin: XY center at panel front mounting face (Z=0).
    +Z: Ø18 mm bezel (0 .. +2.0 mm).
    -Z: Ø16 mm M16x1.0 threaded barrel (0 .. -16.5 mm), Ø20 mm locknut (-3 .. -7 mm),
        Ø14 mm rear terminal/wire keep-out (-16.5 .. -36.0 mm).
    """
    nxh.expr(part, "bezel_od", 18.0, "mm", "E-Switch PV6 datasheet p.2 bezel OD")
    nxh.expr(part, "bezel_h", 2.0, "mm", "Bezel protrusion above panel Z=0 (1.5 flat + 0.5 actuator margin)")
    nxh.expr(part, "barrel_od", 16.0, "mm", "E-Switch PV6 M16x1.0 threaded barrel / panel cutout dia")
    nxh.expr(part, "barrel_len", 16.5, "mm", "E-Switch PV6 datasheet p.2 threaded body depth")
    nxh.expr(part, "nut_od", 20.0, "mm", "M16 hex mounting nut circumscribed OD envelope")
    nxh.expr(part, "nut_t", 4.0, "mm", "M16 mounting nut thickness (at Z=-3..-7 mm behind panel)")
    nxh.expr(part, "term_od", 14.0, "mm", "Rear solder/wire-lead terminal & heatshrink keep-out OD")
    nxh.expr(part, "rear_total_depth", 36.0, "mm", "Total rear depth behind Z=0 (20 mm body+tabs + 16 mm wire bend)")
    nxh.expr(part, "term_len", "rear_total_depth - barrel_len", "mm", "Terminal & wire bend zone behind barrel")

    # Bezel (Z = 0 .. +2.0)
    _, body = nxh.cylinder(part, (0.0, 0.0, 0.0), (0, 0, 1), "bezel_od", "bezel_h")
    # Threaded barrel (Z = 0 .. -16.5)
    nxh.cylinder(part, (0.0, 0.0, 0.0), (0, 0, -1), "barrel_od", "barrel_len",
                 op=nxh.BOOL.Unite, target=body)
    # Locknut envelope (Z = -3.0 .. -7.0)
    nxh.cylinder(part, (0.0, 0.0, -3.0), (0, 0, -1), "nut_od", "nut_t",
                 op=nxh.BOOL.Unite, target=body)
    # Rear terminal / wire-lead keep-out (Z = -16.5 .. -36.0)
    nxh.cylinder(part, (0.0, 0.0, -16.5), (0, 0, -1), "term_od", "term_len",
                 op=nxh.BOOL.Unite, target=body)
    return body


def build_env_11b_panel_usbc(part, params):
    """ENV-11b: Panel-mount USB Type-C bulkhead/receptacle envelope.
    Cross-checked against KiCad Amphenol 12401610E4-2A STEP (9.2 x 10.5 x 4.18 mm).
    Origin: XY center at panel front face (Z=0).
    Front cutout/bezel: 12.0 x 6.0 mm (Z = [-2.0, +1.0]).
    Rear bulkhead body & strain-relief keep-out: 16.0 x 10.0 mm (Z = [-28.0, -2.0]).
    """
    d = nxh.Datums(part)

    nxh.expr(part, "cutout_w", 12.0, "mm", "Panel-mount USB-C aperture width (receptacle 9.2 mm + shroud)")
    nxh.expr(part, "cutout_h", 6.0, "mm", "Panel-mount USB-C aperture height (receptacle 4.18 mm + shroud)")
    nxh.expr(part, "bezel_protrusion", 1.0, "mm", "Front bezel lip protrusion (+Z)")
    nxh.expr(part, "panel_pass_depth", 2.0, "mm", "Panel thickness pass-through zone (-Z)")
    nxh.expr(part, "rear_body_w", 16.0, "mm", "Rear bulkhead housing / PCB overmold width")
    nxh.expr(part, "rear_body_h", 10.0, "mm", "Rear bulkhead housing / PCB overmold height")
    nxh.expr(part, "rear_total_depth", 28.0, "mm", "Total rear depth behind Z=0 (body + cable strain-relief)")

    # Front bezel / panel pass-through (Z = -2.0 .. +1.0)
    _, body = centered_box_extrude(
        part, d, d.xy, d.x, (0.0, 0.0, 0.0),
        "cutout_w", "cutout_h", (0, 0, 1), "-panel_pass_depth", "bezel_protrusion",
        name="sk_usbc_front"
    )
    # Rear housing + strain-relief keep-out (Z = -2.0 .. -28.0)
    centered_box_extrude(
        part, d, d.xy, d.x, (0.0, 0.0, 0.0),
        "rear_body_w", "rear_body_h", (0, 0, -1), "panel_pass_depth", "rear_total_depth",
        op=nxh.BOOL.Unite, target=body, name="sk_usbc_rear"
    )
    return body


def build_env_12a_m2_2280(part, params):
    """ENV-12a: M.2 2280 double-sided NVMe SSD max envelope (Kingston KC3000 / PCI-SIG M.2).
    Origin: X centered (X = [-11, +11]), Y=0 at edge connector, Y=+80 at mounting notch,
            Z=0 at bottom face, Z=+3.8 mm top.
    """
    nxh.expr(part, "m2_w", 22.0, "mm", "PCI-SIG M.2 2280 width (Kingston KC3000: 22.0 mm)")
    nxh.expr(part, "m2_l", 80.0, "mm", "PCI-SIG M.2 2280 length (Kingston KC3000: 80.0 mm)")
    nxh.expr(part, "m2_t", 3.8, "mm", "Double-sided M.2 max envelope height (KC3000 2TB/4TB: 3.5 mm)")
    nxh.expr(part, "notch_dia", 3.5, "mm", "M.2 rear semicircular standoff mounting notch dia (at Y=80)")

    _, body = nxh.block(part, (-11.0, 0.0, 0.0), ("m2_w", "m2_l", "m2_t"))
    # Semicircular mounting notch at (X=0, Y=80)
    nxh.cylinder(
        part, (0.0, 80.0, -0.5), (0, 0, 1),
        "notch_dia", "m2_t + 1.0",
        op=nxh.BOOL.Subtract, target=body
    )
    return body


def build_env_12b_drive_2p5(part, params):
    """ENV-12b: 2.5-inch 7 mm SATA/NVMe drive envelope (SFF-8223 / Kingston A400 & DC600M).
    Origin: bottom-front-left corner (X=[0, 69.85], Y=[0, 100.0] with Y=0 at SATA connector, Z=[0, 7.0]).
    Includes standard SFF-8223 4x bottom M3 + 4x side M3 blind mounting holes.
    """
    nxh.expr(part, "drive_w", 69.85, "mm", "SFF-8223 2.5-inch width (Kingston A400/DC600M: 69.9 mm)")
    nxh.expr(part, "drive_l", 100.0, "mm", "SFF-8223 2.5-inch length (Kingston A400/DC600M: 100.0 mm)")
    nxh.expr(part, "drive_h", 7.0, "mm", "SFF-8223 7 mm Z-height (Kingston A400/DC600M: 7.0 mm)")
    nxh.expr(part, "hole_dia", 3.0, "mm", "SFF-8223 M3 mounting hole nominal dia")
    nxh.expr(part, "hole_depth", 3.0, "mm", "SFF-8223 M3 blind mounting hole depth")
    nxh.expr(part, "bot_x1", 4.07, "mm", "SFF-8223 bottom hole X1 from left edge")
    nxh.expr(part, "bot_x_span", 61.72, "mm", "SFF-8223 bottom hole X center-to-center span")
    nxh.expr(part, "hole_y1", 14.0, "mm", "SFF-8223 first hole Y from SATA connector edge")
    nxh.expr(part, "hole_y_span", 76.6, "mm", "SFF-8223 hole Y center-to-center span (14.0 -> 90.6 mm)")
    nxh.expr(part, "side_z", 3.0, "mm", "SFF-8223 side hole Z height from bottom face")

    _, body = nxh.block(part, (0.0, 0.0, 0.0), ("drive_w", "drive_l", "drive_h"))

    # 4x bottom M3 holes on Z=0 face (drilling +Z)
    bot_pts = [
        ("bot_x1", "hole_y1", 0.0),
        ("bot_x1 + bot_x_span", "hole_y1", 0.0),
        ("bot_x1", "hole_y1 + hole_y_span", 0.0),
        ("bot_x1 + bot_x_span", "hole_y1 + hole_y_span", 0.0),
    ]
    nxf.hole(part, body, bot_pts, "hole_dia", depth="hole_depth", tip=0, vector=(0, 0, 1))

    # 2x left-side M3 holes on X=0 face (drilling +X)
    left_pts = [
        (0.0, "hole_y1", "side_z"),
        (0.0, "hole_y1 + hole_y_span", "side_z"),
    ]
    nxf.hole(part, body, left_pts, "hole_dia", depth="hole_depth", tip=0, vector=(1, 0, 0))

    # 2x right-side M3 holes on X=69.85 face (drilling -X)
    right_pts = [
        ("drive_w", "hole_y1", "side_z"),
        ("drive_w", "hole_y1 + hole_y_span", "side_z"),
    ]
    nxf.hole(part, body, right_pts, "hole_dia", depth="hole_depth", tip=0, vector=(-1, 0, 0))
    return body


def build_env_13_ddr5_dimm(part, params):
    """ENV-13: DDR5 UDIMM envelope (JEDEC 31.25 mm low-profile step + 44.0 mm tall heatspreader).
    Origin: XY centered (X=[-66.675, +66.675], Y=[-3.75, +3.75]), Z=0 at bottom of gold fingers.
    Lower zone (0 .. 31.25 mm): 133.35 x 7.5 mm (JEDEC height marker).
    Upper tall-heatspreader zone (31.25 .. 44.0 mm): 133.35 x 7.0 mm (0.25 mm/side step at Z=31.25).
    Also creates a named Datum Plane JEDEC_31p25mm at Z=31.25 mm.
    """
    d = nxh.Datums(part)

    nxh.expr(part, "dimm_l", 133.35, "mm", "JEDEC DDR5 UDIMM length (Kingston ValueRAM / FURY)")
    nxh.expr(part, "dimm_t_max", 7.5, "mm", "Worst-case DDR5 UDIMM heatspreader thickness envelope")
    nxh.expr(part, "dimm_t_upper", 7.0, "mm", "Upper heatspreader thickness (visual step at JEDEC 31.25 mm)")
    nxh.expr(part, "dimm_h_jedec", 31.25, "mm", "JEDEC low-profile PCB height (Kingston ValueRAM KVR48U40)")
    nxh.expr(part, "dimm_h_tall", 44.0, "mm", "Worst-case tall heatspreader height (Kingston FURY Renegade RGB)")

    # Lower JEDEC zone (Z = 0 .. 31.25 mm)
    _, body = centered_box_extrude(
        part, d, d.xy, d.x, (0.0, 0.0, 0.0),
        "dimm_l", "dimm_t_max", (0, 0, 1), "0", "dimm_h_jedec",
        name="sk_dimm_jedec"
    )
    # Upper tall-heatspreader zone (Z = 31.25 .. 44.0 mm)
    centered_box_extrude(
        part, d, d.xy, d.x, (0.0, 0.0, 0.0),
        "dimm_l", "dimm_t_upper", (0, 0, 1), "dimm_h_jedec", "dimm_h_tall",
        op=nxh.BOOL.Unite, target=body, name="sk_dimm_tall"
    )
    # Named datum plane at JEDEC 31.25 mm reference height
    nxh.datum_plane(part, (0.0, 0.0, 31.25), (0, 0, 1), name="JEDEC_31p25mm")
    return body


# ---------------------------------------------------------------------------
# Main runner
# ---------------------------------------------------------------------------
BUILDERS = [
    ("ENV-08_ddc_pump", build_env_08_ddc_pump),
    ("ENV-09a_g14_straight", build_env_09a_g14_straight),
    ("ENV-09b_g14_rotary90", build_env_09b_g14_rotary90),
    ("ENV-09c_g14_plug", build_env_09c_g14_plug),
    ("ENV-10_iec_c14_inlet", build_env_10_iec_c14_inlet),
    ("ENV-11a_vandal_switch_16mm", build_env_11a_vandal_switch_16mm),
    ("ENV-11b_panel_usbc", build_env_11b_panel_usbc),
    ("ENV-12a_m2_2280", build_env_12a_m2_2280),
    ("ENV-12b_drive_2p5", build_env_12b_drive_2p5),
    ("ENV-13_ddr5_dimm", build_env_13_ddr5_dimm),
]


def main():
    if len(sys.argv) < 3:
        raise SystemExit("Usage: build_env_08_13.py <repo_root> <out_dir> [work_dir]")
    repo_root = sys.argv[1]
    out_dir = sys.argv[2]
    work_dir = sys.argv[3] if len(sys.argv) >= 4 else os.path.join(repo_root, "_work")

    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(work_dir, exist_ok=True)
    scratch_dir = os.path.join(work_dir, "step_rt")
    os.makedirs(scratch_dir, exist_ok=True)

    result_path = os.path.join(work_dir, "result.json")
    log = nxh.Log(os.path.join(work_dir, "build_env_08_13.log"))
    res = {"result": "FAIL", "parts": {}, "errors": []}

    try:
        params_path = os.path.join(repo_root, "spec", "params.yaml")
        params = load_params_yaml(params_path)
        log(f"Loaded params from {params_path}")

        all_ok = True
        for name, fn in BUILDERS:
            log(f"=== Building {name} ===")
            prt_path = os.path.join(out_dir, f"{name}.prt")
            stp_path = os.path.join(out_dir, f"{name}.stp")
            for old in (prt_path, stp_path):
                if os.path.exists(old):
                    os.remove(old)

            nxh.close_all()
            part = nxh.new_part(prt_path)
            body = fn(part, params)
            nxh.update()

            ferrs = nxh.feature_errors(part)
            solids = nxh.solids(part)
            bok = nxh.body_ok(part, body)
            bb = nxh.bbox(body)
            dx = round(bb[3] - bb[0], 4)
            dy = round(bb[4] - bb[1], 4)
            dz = round(bb[5] - bb[2], 4)
            vol = round(nxh.volume(part, body), 3)

            nxh.save(part)
            nxf.step_export(part, stp_path)
            rt = nxf.step_roundtrip_check(
                stp_path, scratch_dir, name=f"rt_{name}",
                restore=part, part=part, bodies=[body], rel_tol=1e-4
            )

            exprs = {e.Name: e.RightHandSide for e in nxh.user_expressions(part)}
            part_ok = (
                (not ferrs)
                and (len(solids) == 1)
                and bool(bok)
                and bool(rt.get("healthy", False))
                and bool(rt.get("match", False))
            )
            if not part_ok:
                all_ok = False
                res["errors"].append(f"{name}: ferrs={ferrs}, solids={len(solids)}, body_ok={bok}, rt={rt}")

            res["parts"][name] = {
                "ok": part_ok,
                "prt": prt_path,
                "stp": stp_path,
                "solids": len(solids),
                "feature_errors": ferrs,
                "body_ok": bool(bok),
                "bbox": [round(v, 4) for v in bb],
                "dims_mm": [dx, dy, dz],
                "volume_mm3": vol,
                "step_roundtrip": rt,
                "expressions": exprs,
            }
            log(f"  {name}: dims={dx}x{dy}x{dz} mm, vol={vol} mm3, ok={part_ok}")
            nxh.close_all()

        res["result"] = "PASS" if all_ok else "FAIL"
    except Exception:
        tb = traceback.format_exc()
        res["errors"].append(tb)
        log(tb)
    finally:
        nxh.write_json(result_path, res)
        log(f"Wrote {result_path} (result={res['result']})")


if __name__ == "__main__":
    main()
