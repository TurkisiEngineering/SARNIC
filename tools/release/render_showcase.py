#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1 / SARNIC-01) — High-Quality PBR Studio Showcase Renderer

Generates 4 publication-grade studio renders under docs/img/showcase/ directly
from the native Siemens NX AP242 STEP exports and reference envelopes:
  1. 01_hero_exterior.png         — Closed anodized-graphite chassis 3/4 hero
  2. 02_cutaway_internals.png     — Ghosted-shell cutaway showing full loop & hardware
  3. 03_exploded_architecture.png — Architectural exploded view of all custom modules
  4. 04_cnc_modules_closeup.png   — 3-panel close-up of Hazne, Sütun, and Kemer

Run with cadgenbench Python:
  $env:PYTHONUTF8 = '1'
  C:\\Users\\marya\\.venvs\\cadgenbench\\Scripts\\python.exe tools\\release\\render_showcase.py
"""
import os
import sys
import numpy as np
import pyvista as pv
from PIL import Image, ImageDraw, ImageFont
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE
from OCP.TopoDS import TopoDS
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
STEP_DIR = os.path.join(REPO, "release", "step")
ENV_DIR = os.path.join(REPO, "ref", "envelopes")
OUT_DIR = os.path.join(REPO, "docs", "img", "showcase")
os.makedirs(OUT_DIR, exist_ok=True)

# Exact Case-Frame placement transforms (matching SRN-S1-ASM-000 & export_release.py)
R_IDENT     = np.eye(3)
R_BOARD_GPU = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
R_PSU       = np.array([[0.0, 0.0, 1.0], [-1.0, 0.0, 0.0], [0.0, -1.0, 0.0]])
R_RAD       = np.array([[0.0, 0.0, -1.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0]])
R_FAN       = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
R_DDC       = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])
R_C14       = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]])
R_FRONT_IO  = np.array([[-1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]])
# Sütun local Z (+height) -> +X_case, local X -> +Y_case, local Y -> +Z_case
R_SUTUN     = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])

# PBR Material Library (color, metallic, roughness, opacity)
MAT = {
    "anodized_dark":  ("#48505c", 0.72, 0.30, 1.00),
    "anodized_mid":   ("#5c6675", 0.70, 0.32, 1.00),
    "anodized_spine": ("#3a4454", 0.74, 0.30, 1.00),
    "anodized_brkt":  ("#4d5869", 0.72, 0.33, 1.00),
    "copper":         ("#c87544", 0.90, 0.24, 1.00),
    "copper_rad":     ("#a85d32", 0.84, 0.34, 1.00),
    "pmma_clear":     ("#5bd4f0", 0.12, 0.08, 0.48),
    "pmma_cover":     ("#9ee8fa", 0.10, 0.06, 0.34),
    "pom_black":      ("#1f2328", 0.10, 0.42, 1.00),
    "steel_304":      ("#c4cbd4", 0.88, 0.22, 1.00),
    "fan_matte":      ("#1c2026", 0.15, 0.52, 1.00),
    "pcb_dark":       ("#1c3b36", 0.18, 0.48, 1.00),
    "psu_slate":      ("#2c3847", 0.45, 0.42, 1.00),
    "ddc_motor":      ("#23272e", 0.55, 0.36, 1.00),
    "cable_sleeve":   ("#d9822b", 0.15, 0.55, 1.00),
    "ghost_shell":    ("#cfd8e3", 0.20, 0.25, 0.14),
    "rubber_foot":    ("#181a1d", 0.05, 0.80, 1.00),
}

_MESH_CACHE = {}


def load_step(path, origin=(0.0, 0.0, 0.0), rmat=None, deflection=0.22):
    """Load STEP file with fine tessellation and compute sharp-feature split normals."""
    key = (path, deflection)
    if key not in _MESH_CACHE:
        reader = STEPControl_Reader()
        if reader.ReadFile(path) != IFSelect_RetDone:
            raise RuntimeError(f"Failed to read STEP: {path}")
        reader.TransferRoots()
        shape = reader.OneShape()
        BRepMesh_IncrementalMesh(shape, deflection, False, 0.35, True)

        verts, faces = [], []
        v_off = 0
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
                for i in range(1, tri.NbTriangles() + 1):
                    n1, n2, n3 = tri.Triangle(i).Get()
                    faces.extend([3, v_off + n1 - 1, v_off + n2 - 1, v_off + n3 - 1])
                v_off += n_nodes
            exp.Next()
        if not verts:
            _MESH_CACHE[key] = None
        else:
            m = pv.PolyData(np.array(verts, dtype=np.float64), np.array(faces, dtype=np.int64))
            m = m.compute_normals(cell_normals=False, point_normals=True, split_vertices=True, feature_angle=35.0)
            _MESH_CACHE[key] = m

    base = _MESH_CACHE[key]
    if base is None:
        return None
    m = base.copy(deep=True)
    if rmat is not None or any(origin):
        pts = m.points
        if rmat is not None:
            pts = pts @ rmat.T
        m.points = pts + np.array(origin, dtype=np.float64)
        m = m.compute_normals(cell_normals=False, point_normals=True, split_vertices=True, feature_angle=35.0)
    return m


def setup_studio(pl, dark=False):
    """Configure 3-point studio lighting, SSAO, anti-aliasing, and subtle background gradient."""
    if dark:
        pl.set_background("#12161c", top="#1f2733")
    else:
        pl.set_background("#eef1f5", top="#ffffff")
    pl.remove_all_lights()

    # Key light (warm-white high front-left)
    key = pv.Light(position=(-650, 750, 700), focal_point=(-15, 188, 116),
                   color="#fff8ee", intensity=1.15)
    # Fill light (cool-white soft right)
    fill = pv.Light(position=(750, 400, 350), focal_point=(-15, 188, 116),
                    color="#d8e8ff", intensity=0.65)
    # Rim light (crisp rear-top separation)
    rim = pv.Light(position=(200, -700, 550), focal_point=(-15, 188, 116),
                   color="#ffffff", intensity=0.80)
    # Soft under-fill to keep dark anodized faces legible
    under = pv.Light(position=(-200, 200, -500), focal_point=(-15, 188, 116),
                     color="#dce4ef", intensity=0.28)
    for lt in (key, fill, rim, under):
        pl.add_light(lt)

    try:
        pl.enable_anti_aliasing("ssaa")
    except Exception:
        try:
            pl.enable_anti_aliasing("fxaa")
        except Exception:
            pass
    try:
        pl.enable_ssao(radius=18.0, bias=0.08, kernel_size=128, blur=True)
    except Exception:
        pass


def add_pbr(pl, mesh, mat_name, shift=(0.0, 0.0, 0.0), override_opacity=None):
    if mesh is None:
        return
    col, met, rough, opa = MAT[mat_name]
    if override_opacity is not None:
        opa = override_opacity
    m = mesh
    if any(shift):
        m = mesh.copy(deep=True)
        m.points = m.points + np.array(shift, dtype=np.float64)
    pl.add_mesh(
        m,
        color=col,
        pbr=True,
        metallic=met,
        roughness=rough,
        opacity=opa,
        smooth_shading=True,
        show_edges=False,
    )


def add_feet(pl, shift=(0.0, 0.0, 0.0)):
    """Add 4 machined cylindrical feet (Ø22 x 12 mm) under Shell B bottom."""
    for fx in (-85.0, 54.0):
        for fy in (32.0, 344.0):
            cyl = pv.Cylinder(center=(fx + shift[0], fy + shift[1], -7.5 + shift[2]),
                              direction=(0, 0, 1), radius=11.0, height=12.0, resolution=48)
            add_pbr(pl, cyl, "rubber_foot")


def add_studio_floor(pl, z=-13.5, dark=False):
    floor = pv.Plane(center=(-15, 188, z), direction=(0, 0, 1), i_size=1600, j_size=1600)
    col = "#171c24" if dark else "#e3e8ef"
    pl.add_mesh(floor, color=col, pbr=True, metallic=0.05, roughness=0.72, opacity=0.92)


def stamp_caption(img_path, title, subtitle, dark=False):
    """Add a clean, minimal studio typography header/footer bar using Pillow."""
    im = Image.open(img_path).convert("RGBA")
    w, h = im.size
    draw = ImageDraw.Draw(im)

    # Try Segoe UI / Arial on Windows
    font_paths = [
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ]
    f_bold = ImageFont.truetype(font_paths[1], 40) if os.path.exists(font_paths[1]) else ImageFont.load_default()
    f_reg  = ImageFont.truetype(font_paths[0], 24) if os.path.exists(font_paths[0]) else ImageFont.load_default()

    fg = (242, 246, 252, 255) if dark else (22, 28, 38, 255)
    sub_fg = (165, 180, 200, 255) if dark else (82, 95, 114, 255)
    accent = (0, 180, 216, 255)

    # Subtle accent bar on top-left
    draw.rectangle([(48, 38), (56, 116)], fill=accent)
    draw.text((74, 34), title, fill=fg, font=f_bold)
    draw.text((74, 86), subtitle, fill=sub_fg, font=f_reg)

    # Subtle top-right badge (never collides with panel labels at bottom)
    badge = "SARNIC-01  ·  TurkisiEngineering/SARNIC  ·  Apache-2.0"
    bbox = draw.textbbox((0, 0), badge, font=f_reg)
    bw = bbox[2] - bbox[0]
    draw.text((w - bw - 48, 46), badge, fill=sub_fg, font=f_reg)

    im.convert("RGB").save(img_path, quality=95)


def load_all_parts():
    """Load all module STEPs and reference envelopes into Case Coordinate Frame."""
    parts = {}
    # Tonoz (already in Case Frame!)
    for i, name in [
        (1, "SRN-S1-TONOZ-001_spine.stp"),
        (2, "SRN-S1-TONOZ-002_front_plate.stp"),
        (3, "SRN-S1-TONOZ-003_rear_plate.stp"),
        (4, "SRN-S1-TONOZ-004_shell_a.stp"),
        (5, "SRN-S1-TONOZ-005_shell_b.stp"),
        (6, "SRN-S1-TONOZ-006_psu_bracket.stp"),
        (7, "SRN-S1-TONOZ-007_rad_bracket.stp"),
        (8, "SRN-S1-TONOZ-008_small_brackets.stp"),
    ]:
        parts[f"tonoz_{i}"] = load_step(os.path.join(STEP_DIR, name), deflection=0.20)

    # Hazne (already in Case Frame!)
    parts["hazne_body"]  = load_step(os.path.join(STEP_DIR, "SRN-S1-HAZNE-001_manifold_body.stp"), deflection=0.20)
    parts["hazne_cover"] = load_step(os.path.join(STEP_DIR, "SRN-S1-HAZNE-002_front_cover.stp"), deflection=0.20)

    # Sütun (placed at Chamber A CPU socket IHS top X=16.68, Y=88, Z=106)
    sutun_orig = (16.68, 88.0, 106.0)
    parts["sutun_base"] = load_step(os.path.join(STEP_DIR, "SRN-S1-SUTUN-001_copper_base.stp"), sutun_orig, R_SUTUN, 0.18)
    parts["sutun_top"]  = load_step(os.path.join(STEP_DIR, "SRN-S1-SUTUN-002_top_housing.stp"), sutun_orig, R_SUTUN, 0.18)
    parts["sutun_am5"]  = load_step(os.path.join(STEP_DIR, "SRN-S1-SUTUN-003_bracket_am5.stp"), sutun_orig, R_SUTUN, 0.18)

    # Kemer (placed at Chamber B GPU frame (-19.87, 0.0, 18.0))
    kemer_orig = (-19.87, 0.0, 18.0)
    parts["kemer_cu"]   = load_step(os.path.join(STEP_DIR, "SRN-S1-KEMER-001_copper_coldplate.stp"), kemer_orig, R_BOARD_GPU, 0.18)
    parts["kemer_top"]  = load_step(os.path.join(STEP_DIR, "SRN-S1-KEMER-002_top_housing.stp"), kemer_orig, R_BOARD_GPU, 0.18)
    parts["kemer_bp"]   = load_step(os.path.join(STEP_DIR, "SRN-S1-KEMER-003_backplate.stp"), kemer_orig, R_BOARD_GPU, 0.18)
    parts["kemer_brkt"] = load_step(os.path.join(STEP_DIR, "SRN-S1-KEMER-004_bracket_1slot.stp"), kemer_orig, R_BOARD_GPU, 0.18)

    # Cabling overlay (already in Case Frame!)
    parts["cabling"] = load_step(os.path.join(STEP_DIR, "SRN-S1-ASM-011_cabling.stp"), deflection=0.25)

    # Bought-component envelopes (for realistic interior fill!)
    parts["env_board"] = load_step(os.path.join(ENV_DIR, "ENV-01_mini_itx_board.stp"), (7.10, 0.0, 18.0), R_BOARD_GPU, 0.30)
    parts["env_psu"]   = load_step(os.path.join(ENV_DIR, "ENV-03_sfx_l_psu.stp"), (4.75, 303.0, 208.0), R_PSU, 0.30)
    parts["env_rad"]   = load_step(os.path.join(ENV_DIR, "ENV-06_rad_st30_280.stp"), (-45.07, 162.0, 96.0), R_RAD, 0.25)
    parts["env_fan1"]  = load_step(os.path.join(ENV_DIR, "ENV-07_fan_140x25.stp"), (-100.07, 87.5, 96.0), R_FAN, 0.25)
    parts["env_fan2"]  = load_step(os.path.join(ENV_DIR, "ENV-07_fan_140x25.stp"), (-100.07, 227.5, 96.0), R_FAN, 0.25)
    parts["env_ddc"]   = load_step(os.path.join(ENV_DIR, "ENV-08_ddc_pump.stp"), (37.0, 344.0, 55.0), R_DDC, 0.25)
    parts["env_c14"]   = load_step(os.path.join(ENV_DIR, "ENV-10_iec_c14_inlet.stp"), (40.0, 0.0, 211.0), R_C14, 0.25)
    parts["env_sw"]    = load_step(os.path.join(ENV_DIR, "ENV-11a_vandal_switch_16mm.stp"), (-78.0, 376.0, 205.0), R_FRONT_IO, 0.25)
    parts["env_usbc"]  = load_step(os.path.join(ENV_DIR, "ENV-11b_panel_usbc.stp"), (-56.0, 376.0, 205.0), R_FRONT_IO, 0.25)
    return parts


def render_01_hero_exterior(parts):
    pl = pv.Plotter(off_screen=True, window_size=(2400, 1400))
    setup_studio(pl, dark=True)
    add_studio_floor(pl, z=-13.5, dark=True)
    add_feet(pl)

    # Exterior Tonoz shells
    add_pbr(pl, parts["tonoz_1"], "anodized_spine")
    add_pbr(pl, parts["tonoz_2"], "anodized_dark")
    add_pbr(pl, parts["tonoz_3"], "anodized_dark")
    add_pbr(pl, parts["tonoz_4"], "anodized_mid")
    add_pbr(pl, parts["tonoz_5"], "anodized_dark")
    add_pbr(pl, parts["tonoz_7"], "anodized_brkt")

    # Visible internals through perf & front window
    add_pbr(pl, parts["hazne_body"], "pmma_clear", override_opacity=0.68)
    add_pbr(pl, parts["hazne_cover"], "pmma_cover", override_opacity=0.35)
    add_pbr(pl, parts["env_rad"], "copper_rad")
    add_pbr(pl, parts["env_fan1"], "fan_matte")
    add_pbr(pl, parts["env_fan2"], "fan_matte")
    add_pbr(pl, parts["env_sw"], "steel_304")
    add_pbr(pl, parts["env_usbc"], "steel_304")

    # Dramatic 3/4 Front-Chamber-B studio hero camera with clean framing margin
    pl.camera_position = [(-545, 760, 325), (-12, 185, 118), (0, 0, 1)]
    pl.camera.view_angle = 28.0
    out = os.path.join(OUT_DIR, "01_hero_exterior.png")
    pl.screenshot(out)
    pl.close()
    stamp_caption(
        out,
        "SARNIÇ S1  (SARNIC-01)",
        "16.34 L Open-Source Sheet-Metal Mini-ITX Workstation  ·  AL5052-H32 (1.84 kg)  ·  280 mm Custom Copper Loop (68.7% OAR)",
        dark=True,
    )
    print(f"Saved {out}")


def render_02_cutaway_internals(parts):
    pl = pv.Plotter(off_screen=True, window_size=(2400, 1400))
    setup_studio(pl, dark=False)
    add_studio_floor(pl, z=-13.5, dark=False)
    add_feet(pl)

    # Solid structure + ghosted outer shells
    add_pbr(pl, parts["tonoz_1"], "anodized_spine")
    add_pbr(pl, parts["tonoz_3"], "anodized_dark")
    add_pbr(pl, parts["tonoz_6"], "anodized_brkt")
    add_pbr(pl, parts["tonoz_7"], "anodized_brkt", override_opacity=0.35)
    add_pbr(pl, parts["tonoz_8"], "anodized_brkt")
    add_pbr(pl, parts["tonoz_2"], "ghost_shell", override_opacity=0.12)
    add_pbr(pl, parts["tonoz_4"], "ghost_shell", override_opacity=0.12)
    add_pbr(pl, parts["tonoz_5"], "ghost_shell", override_opacity=0.14)

    # Custom liquid-cooling modules
    add_pbr(pl, parts["hazne_body"], "pmma_clear", override_opacity=0.58)
    add_pbr(pl, parts["hazne_cover"], "pmma_cover", override_opacity=0.28)
    add_pbr(pl, parts["sutun_base"], "copper")
    add_pbr(pl, parts["sutun_top"], "pom_black")
    add_pbr(pl, parts["sutun_am5"], "steel_304")
    add_pbr(pl, parts["kemer_cu"], "copper")
    add_pbr(pl, parts["kemer_top"], "pmma_clear", override_opacity=0.55)
    add_pbr(pl, parts["kemer_bp"], "anodized_mid")
    add_pbr(pl, parts["kemer_brkt"], "steel_304")

    # Hardware envelopes & cabling
    add_pbr(pl, parts["env_board"], "pcb_dark", override_opacity=0.88)
    add_pbr(pl, parts["env_psu"], "psu_slate", override_opacity=0.82)
    add_pbr(pl, parts["env_rad"], "copper_rad", override_opacity=0.88)
    add_pbr(pl, parts["env_ddc"], "ddc_motor")
    add_pbr(pl, parts["cabling"], "cable_sleeve")

    # Clear 3/4 view showing Chamber A + Chamber B + Hazne + Spine + Cabling (clear of header)
    pl.camera_position = [(530, 670, 370), (-5, 185, 122), (0, 0, 1)]
    pl.camera.view_angle = 30.0
    out = os.path.join(OUT_DIR, "02_cutaway_internals.png")
    pl.screenshot(out)
    pl.close()
    stamp_caption(
        out,
        "DUAL-CHAMBER INTERNAL ARCHITECTURE",
        "Chamber A: Mini-ITX + Sütun + SFX/SFX-L PSU + DDC  |  Chamber B: 1-Slot Kemer + 20 mm Plenum + ST30 280  |  Front: Hazne Air-Trap",
        dark=False,
    )
    print(f"Saved {out}")


def render_03_exploded_architecture(parts):
    pl = pv.Plotter(off_screen=True, window_size=(2400, 1400))
    setup_studio(pl, dark=False)

    # Architectural explosion along natural assembly vectors
    add_pbr(pl, parts["tonoz_1"], "anodized_spine", shift=(0, 0, 0))
    add_pbr(pl, parts["tonoz_2"], "anodized_dark",  shift=(0, +135, 0))
    add_pbr(pl, parts["tonoz_3"], "anodized_dark",  shift=(0, -110, 0))
    add_pbr(pl, parts["tonoz_4"], "anodized_mid",   shift=(+125, 0, +85))
    add_pbr(pl, parts["tonoz_5"], "anodized_dark",  shift=(-145, 0, -75))
    add_pbr(pl, parts["tonoz_6"], "anodized_brkt",  shift=(+65, 0, +45))
    add_pbr(pl, parts["tonoz_7"], "anodized_brkt",  shift=(-95, 0, 0))
    add_pbr(pl, parts["tonoz_8"], "anodized_brkt",  shift=(+45, 0, -45))

    # Hazne exploded forward (+Y)
    add_pbr(pl, parts["hazne_body"],  "pmma_clear",  shift=(0, +55, 0), override_opacity=0.65)
    add_pbr(pl, parts["hazne_cover"], "pmma_cover",  shift=(0, +88, 0), override_opacity=0.38)

    # Sütun exploded +X
    add_pbr(pl, parts["sutun_base"], "copper",    shift=(+60, 0, 0))
    add_pbr(pl, parts["sutun_top"],  "pom_black", shift=(+78, 0, 0))
    add_pbr(pl, parts["sutun_am5"],  "steel_304", shift=(+48, 0, 0))

    # Kemer exploded -X
    add_pbr(pl, parts["kemer_bp"],   "anodized_mid", shift=(-35, 0, 0))
    add_pbr(pl, parts["kemer_cu"],   "copper",       shift=(-55, 0, 0))
    add_pbr(pl, parts["kemer_top"],  "pmma_clear",   shift=(-72, 0, 0), override_opacity=0.58)
    add_pbr(pl, parts["kemer_brkt"], "steel_304",    shift=(-55, -25, 0))

    pl.camera_position = [(-740, 1040, 560), (-10, 195, 128), (0, 0, 1)]
    pl.camera.view_angle = 30.0
    out = os.path.join(OUT_DIR, "03_exploded_architecture.png")
    pl.screenshot(out)
    pl.close()
    stamp_caption(
        out,
        "MODULAR EXPLODED ARCHITECTURE",
        "Tonoz (8× AL5052-H32 Sheet Metal)  ·  Hazne (Cast PMMA Distro)  ·  Sütun (AM5/LGA1851 Copper)  ·  Kemer (1-Slot RTX 5070 FE v0.1)",
        dark=False,
    )
    print(f"Saved {out}")


def render_04_cnc_modules_closeup():
    """3-panel studio close-up of Hazne, Sütun, and Kemer in their native frames."""
    pl = pv.Plotter(shape=(1, 3), off_screen=True, window_size=(2400, 920), border=False)

    # Panel 1: Hazne
    pl.subplot(0, 0)
    setup_studio(pl, dark=True)
    h1 = load_step(os.path.join(STEP_DIR, "SRN-S1-HAZNE-001_manifold_body.stp"), deflection=0.14)
    h2 = load_step(os.path.join(STEP_DIR, "SRN-S1-HAZNE-002_front_cover.stp"), shift_or := (0, 14, 0), deflection=0.14)
    add_pbr(pl, h1, "pmma_clear", override_opacity=0.68)
    add_pbr(pl, h2, "pmma_cover", override_opacity=0.35)
    pl.camera_position = [(-265, 690, 250), (5, 358, 122), (0, 0, 1)]
    pl.add_text("HAZNE — Distro + Reservoir + DDC\nCast PMMA · 0.64 kPa @ 2 L/min", position="lower_left", font_size=11, color="#eef4ff")

    # Panel 2: Sütun
    pl.subplot(0, 1)
    setup_studio(pl, dark=True)
    s1 = load_step(os.path.join(STEP_DIR, "SRN-S1-SUTUN-001_copper_base.stp"), deflection=0.12)
    s2 = load_step(os.path.join(STEP_DIR, "SRN-S1-SUTUN-002_top_housing.stp"), (0, 0, 10), deflection=0.12)
    s3 = load_step(os.path.join(STEP_DIR, "SRN-S1-SUTUN-003_bracket_am5.stp"), (0, 0, -4), deflection=0.12)
    add_pbr(pl, s1, "copper")
    add_pbr(pl, s2, "pom_black")
    add_pbr(pl, s3, "steel_304")
    pl.camera_position = [(145, -155, 120), (0, 0, 14), (0, 0, 1)]
    pl.add_text("SÜTUN — CPU Block (AM5 + LGA1851)\nC11000 Cu + POM · 1.77 kPa @ 2 L/min", position="lower_left", font_size=11, color="#eef4ff")

    # Panel 3: Kemer
    pl.subplot(0, 2)
    setup_studio(pl, dark=True)
    k1 = load_step(os.path.join(STEP_DIR, "SRN-S1-KEMER-001_copper_coldplate.stp"), deflection=0.14)
    k2 = load_step(os.path.join(STEP_DIR, "SRN-S1-KEMER-002_top_housing.stp"), (0, 0, 12), deflection=0.14)
    k3 = load_step(os.path.join(STEP_DIR, "SRN-S1-KEMER-003_backplate.stp"), (0, 0, -14), deflection=0.14)
    k4 = load_step(os.path.join(STEP_DIR, "SRN-S1-KEMER-004_bracket_1slot.stp"), deflection=0.14)
    add_pbr(pl, k1, "copper")
    add_pbr(pl, k2, "pmma_clear", override_opacity=0.62)
    add_pbr(pl, k3, "anodized_mid")
    add_pbr(pl, k4, "steel_304")
    pl.camera_position = [(420, -240, 235), (120, 58, 6), (0, 0, 1)]
    pl.add_text("KEMER — 1-Slot RTX 5070 FE (v0.1)\nC11000 Cu + PMMA · 1.60 kPa @ 2 L/min", position="lower_left", font_size=11, color="#eef4ff")

    out = os.path.join(OUT_DIR, "04_cnc_modules_closeup.png")
    pl.screenshot(out)
    pl.close()
    stamp_caption(
        out,
        "CUSTOM CNC LIQUID-COOLING MODULES  (ZERO ALUMINIUM IN LOOP)",
        "All wetted surfaces: C11000 Copper · Cast PMMA · POM-C · Nickel-Plated Brass · EPDM 70A (ISO 3601-2)",
        dark=True,
    )
    print(f"Saved {out}")


def main():
    pv.OFF_SCREEN = True
    print("Loading CAD modules & envelopes...")
    parts = load_all_parts()
    render_01_hero_exterior(parts)
    render_02_cutaway_internals(parts)
    render_03_exploded_architecture(parts)
    render_04_cnc_modules_closeup()
    print("All 4 studio showcase renders complete.")


if __name__ == "__main__":
    main()
