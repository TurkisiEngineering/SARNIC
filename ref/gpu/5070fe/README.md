# RTX 5070 Founders Edition — Community STEP Reference Extraction (Issue #9)

> **Executive Engineering Verdict (Kemer #10):** **NO — the Kemer full-cover water block (#10) CANNOT be designed directly from `5070FE_REV2_BY_C4TALYST.STEP`.**
>
> Full XCAF B-rep inspection reveals that `5070FE_REV2_BY_C4TALYST.STEP` is an **external packaging mock-up** (16 unique `PRODUCT` definitions, 72 `MANIFOLD_SOLID_BREP`s, 95 solid instances, 0 open shells). It models the **outer shroud, 2-slot I/O bracket, 4 display ports, PCIe x16 gold-finger tab, recessed 45° 12V-2x6 connector, heatsink fin stack, and two Ø92 mm fans**, but contains **ZERO internal PCB geometry** — no central main PCB, no GB205 GPU die/package, no 6× GDDR7 modules, no 12-phase VRM stages/inductors, no capacitors, no flex/ribbon interconnects, and no PCB/die-bracket mounting holes.
>
> - **Usable now (with ±0.5–2.0 mm uncertainty):** Case packaging (#3, #4, #6, #11) — outer 2-slot envelope (`241.0 × 110.8 × 40.0 mm` vs official `242 × 112 × 40 mm`), PCIe edge datum, 2-slot I/O bracket interface, display port Z-zone (confirming all 4 ports fit inside a **1-slot** bracket), and recessed 45° 12V-2x6 cable exit direction.
> - **Blocked until physical teardown (#9):** Kemer (#10) coldplate step-heights, microfin placement, thermal pad thicknesses, keep-out pockets, leaf-spring die-bracket 4-hole pattern, backplate mounting holes, and multi-PCB daughterboard retention.

---

## 1. Source File & Extraction Provenance

- **Vendor/community STEP (git-ignored, never committed):** `C:\NX_MCP_WORKSPACE\sarnic\_vendor\gpu\5070FE_REV2_BY_C4TALYST.STEP` (SolidWorks 2024 `SwSTEP 2.0` export, timestamp `2025-11-03T11:15:10`, STEP AP214, 25.7 MB).
- **Reproducible extraction script:** [`tools/gpu_ref/inspect_5070fe.py`](../../../tools/gpu_ref/inspect_5070fe.py) (uses `OCP` `STEPCAFControl_Reader` + `XCAFDoc_DocumentTool`, `build123d`, `matplotlib`, `pyvista`).
- **Generated deliverables in this folder:**
  - [`solid_tree.csv`](solid_tree.csv) — complete 95-solid XCAF inventory (raw STEP and normalized card-frame bounding boxes, dimensions, centroids, volumes).
  - [`components.csv`](components.csv) — normalized component table in PCI-SIG CEM card frame (`18` measured external/interface entries marked `community STEP (C4TALYST), unverified` + `10` absent internal PCB entries marked `null` / `TODO(#9)`).
  - [`ENV-04_pcb_envelope.step`](ENV-04_pcb_envelope.step) — clean simplified packaging envelope generated **from scratch** via `build123d` primitives (boxes & cylinders driven by `components.csv`; zero vendor B-rep faces copied).
  - [`img/`](img/) — labelled top, bottom, side/rear elevation, and 3D isometric PNGs.

---

## 2. Coordinate Frame Normalization (PCI-SIG CEM)

All normalized coordinates in `components.csv`, `solid_tree.csv`, and `ENV-04_pcb_envelope.step` use a right-handed **PCI-SIG CEM card coordinate frame**:

| Datum / Axis | Definition | Raw STEP Reference |
|---|---|---|
| **Origin `(0, 0, 0)`** | Intersection of I/O bracket inner face (`X=0`), PCIe x16 edge connector bottom (`Y=0`), and GPU/primary-side PCB surface (`Z=0`) | `(X_raw = +120.50, Y_raw = -62.30, Z_raw = +14.84)` mm |
| **`+X_card`** | Along card length, away from I/O bracket toward card tail | `-X_raw` (`X_card = 120.50 - X_raw`) |
| **`+Y_card`** | Along card height, away from PCIe edge toward top / 12V-2x6 edge | `+Y_raw` (`Y_card = Y_raw + 62.30`) |
| **`+Z_card`** | Normal to primary (GPU-die / cooler) PCB surface, pointing toward fans/cooler | `-Z_raw` (`Z_card = 14.84 - Z_raw`) |

### Exact Rigid Transform Matrix (Raw STEP → Card Frame)

$$\begin{bmatrix} X_{\text{card}} \\ Y_{\text{card}} \\ Z_{\text{card}} \\ 1 \end{bmatrix} = \begin{bmatrix} -1 & 0 & 0 & 120.50 \\ 0 & 1 & 0 & 62.30 \\ 0 & 0 & -1 & 14.84 \\ 0 & 0 & 0 & 1 \end{bmatrix} \begin{bmatrix} X_{\text{raw}} \\ Y_{\text{raw}} \\ Z_{\text{raw}} \\ 1 \end{bmatrix}$$

Determinant $= (-1)(1)(-1) = +1$ (pure 180° proper rotation about Y plus translation; no handedness inversion).

- **PCB Z-plane check:** `PCIE_4.0` has planar PCB faces at `Z_raw = 14.84 mm` (primary/GPU side → `Z_card = 0.00 mm`) and `Z_raw = 16.41 mm` (secondary/backplate side → `Z_card = -1.57 mm`), giving an exact **1.57 mm** PCI-SIG CEM nominal PCB thickness (1.65 mm over gold fingers).
- **Secondary-side (backplate) clearance:** Shroud backplate outer plane is at `Z_card = -5.16 mm`, i.e., **3.59 mm** behind the secondary PCB face (`Z = -1.57 mm`), matching PCI-SIG CEM secondary-side keep-out.
- **Primary-side (cooler) stack:** Shroud front outer plane is at `Z_card = +34.84 mm` (fan blades protrude to `+35.04 mm`), giving **40.00 mm** total 2-slot shroud thickness (`-5.16` to `+34.84 mm`).

---

## 3. Visual Inspection

### Top View (GPU / Fan Side, `+Z`)
![Top View — GPU / Fan Side](img/top_gpu_side.png)

### Bottom View (Backplate Side, `-Z`)
![Bottom View — Backplate Side](img/bottom_backplate_side.png)

### Side Elevation (`X–Z`) & Rear I/O View (`Z–Y`)
![Side Elevation and Rear I/O View](img/side_elevation.png)

### Simplified `ENV-04_pcb_envelope.step` (Generated from Scratch via `build123d`)
![ENV-04 3D Isometric](img/env04_3d_iso.png)

---

## 4. Multi-PCB Architecture Check & Public Teardown Cross-Check

Public teardowns of the retail **NVIDIA GeForce RTX 5070 Founders Edition** (TechPowerUp, GamersNexus, Tom's Hardware, Igor's Lab) establish that NVIDIA carried over the **3-PCB double-flow-through architecture** from the RTX 5090/5080 FE:
1. **Central Main PCB** (housing GB205 GPU, 6× GDDR7, 12-phase VRM, and recessed angled 12V-2x6).
2. **Detachable PCIe x16 Daughterboard** (separate screwed PCB at the bottom edge, linked to the main PCB via flat/ribbon interconnect).
3. **Display I/O Daughterboard** (separate rear PCB carrying 3× DP 2.1b + 1× HDMI 2.1b, linked via flat ribbon cable).

### Cross-Check Table: Community STEP vs. Public RTX 5070 FE Facts

| Feature | Public RTX 5070 FE Fact | C4TALYST Community STEP | Delta / Match Quality |
|---|---|---|---|
| **Overall length** | 242 mm (NVIDIA spec; 242–245 mm reported) | **241.00 mm** (shroud; 253.79 mm incl. bracket flange) | **−1.0 mm** (good for case packaging with ±1.5 mm margin) |
| **Overall height** | 112 mm (NVIDIA spec, PCIe edge to top) | **110.80 mm** (PCIe bottom to shroud top; 97.00 mm shroud body) | **−1.2 mm** (good for case packaging with ±1.5 mm margin) |
| **Overall thickness** | 40 mm (2-slot SFF-Ready; 40–41 mm) | **40.00 mm** shroud (40.20 mm fans, 40.41 mm bracket) | **0.0 mm** (exact match) |
| **Double-flow-through fans** | 2× axial fans flanking central PCB | **2× Ø92.00 mm fans** (`4070_FAN_BY_C4TALYST`, centers X=49.5 / 191.5 mm) | Representative external envelope (reused 4070 fan mesh) |
| **12V-2x6 power connector** | Recessed, angled 16-pin 12V-2x6 (250 W TGP) | **Present (`12VHPWR`), angled +45°** toward `(+X, +Y)`, recessed 2.63 mm below shroud top (`X=[134.3, 148.0]`, `Z=[5.4, 24.3]`) | Good packaging reference (±1.0 mm); note Z-span exceeds 1-slot (`24.3 mm`) — verify physical connector Z-clearance for 1-slot Kemer |
| **Display outputs** | 3× DisplayPort 2.1b + 1× HDMI 2.1b | **3× DP + 1× HDMI** at `Y=[17.2..98.6]`, `Z=[6.41..15.86] mm` (21.0 mm DP pitch) | **All 4 ports lie within the 1st PCIe slot (`Z ≤ 15.86 mm`)** — confirms 1-slot bracket feasibility |
| **PCIe x16 edge connector** | PCIe 5.0 x16 on detachable daughterboard | **Gold-finger tab only (`PCIE_4.0`)**, `99.70 × 15.00 × 1.57 mm`, starting `X=45.54 mm` from bracket | Good PCI-SIG CEM datum; **no daughterboard PCB or flex cable modeled** |
| **Multi-PCB / flex interconnects** | 3 PCBs (central main + PCIe daughterboard + I/O daughterboard) with flat ribbon cables | **NOT MODELED** — central region `X=[73.4, 167.6]` (`94.2 × 97.0 mm`) is two opaque cover blocks (`5070COMPONENT_1/2`) | **CRITICAL GAP** for Kemer (#10) |
| **GPU Die (GB205)** | TSMC 4N, ~263 mm² die area | **ABSENT** | **CRITICAL GAP** — must measure physically |
| **GDDR7 Memory** | 6× 2 GB GDDR7 (12 GB, 192-bit, 28 Gbps) | **ABSENT** | **CRITICAL GAP** — must measure physically |
| **VRM** | 12-phase (9 core + 3 memory), MPS MP29816 controller, MP87993 50 A DrMOS | **ABSENT** | **CRITICAL GAP** — must measure physically |
| **Mounting holes (PCB & die)** | 4-hole GPU leaf-spring bracket + perimeter PCB/daughterboard screws | **ABSENT** (only 4× generic `4090-bracket (1)` I/O bracket screws at `X=0.49 mm`) | **CRITICAL GAP** — must measure physically |

---

## 5. Mounting Hole & Fastener Summary

Only the 4 external I/O-bracket fasteners (`4090-bracket (1)`) exist in the STEP file; **zero PCB or GPU-die mounting holes exist**.

| ID | Location in Card Frame `(X, Y, Z)` [mm] | Head Ø [mm] | Source | Uncertainty | Notes |
|---|---|---|---|---|---|
| `BRACKET_SCREW_1` | `(0.49, 98.29, 27.78)` | 4.26 | community STEP (C4TALYST), unverified | ±1.0 mm | Top-front I/O bracket screw (reused 4090 part) |
| `BRACKET_SCREW_2` | `(0.49, 98.29, 1.78)` | 4.26 | community STEP (C4TALYST), unverified | ±1.0 mm | Top-rear I/O bracket screw (26.0 mm Z-pitch) |
| `BRACKET_SCREW_3` | `(0.49, 18.29, 1.78)` | 4.26 | community STEP (C4TALYST), unverified | ±1.0 mm | Bot-rear I/O bracket screw (80.0 mm Y-pitch) |
| `BRACKET_SCREW_4` | `(0.49, 18.29, 27.78)` | 4.26 | community STEP (C4TALYST), unverified | ±1.0 mm | Bot-front I/O bracket screw (80.0 mm Y-pitch) |
| `DIE_BRACKET_HOLES` | `null` | `null` | ABSENT — `TODO(#9)` | `null` | 4-hole GPU die retention pattern; must measure on physical PCB |
| `PCB_MTG_HOLES` | `null` | `null` | ABSENT — `TODO(#9)` | `null` | Main PCB, PCIe daughterboard & I/O daughterboard mounting holes |

---

## 6. Thermal Pad Zone Summary (For Kemer #10)

Because the community STEP has no internal PCB components, all thermal pad thicknesses and step-heights remain `null` (`TODO(#9)`) until a physical RTX 5070 FE teardown is measured:

| Thermal Zone | Expected Component (Public Teardown) | Target Interface | Measured Height Above PCB | Pad Thickness | Status |
|---|---|---|---|---|---|
| **GPU Die** | NVIDIA GB205 (~263 mm²) | Direct-contact microfin copper coldplate (TIM / PTM7950) | `null` | 0 mm (paste/PTM) | **BLOCKED — `TODO(#9)`** |
| **VRAM** | 6× GDDR7 packages | Stepped copper pedestal + thermal pad | `null` | `null` (typ. 1.0–1.5 mm) | **BLOCKED — `TODO(#9)`** |
| **VRM Core** | 9× MPS MP87993 DrMOS + inductors | Stepped copper rail + thermal pad | `null` | `null` (typ. 1.0–2.0 mm) | **BLOCKED — `TODO(#9)`** |
| **VRM Memory** | 3× MPS MP87993 DrMOS + inductors | Stepped copper rail + thermal pad | `null` | `null` (typ. 1.0–2.0 mm) | **BLOCKED — `TODO(#9)`** |
| **Backplate** | Rear of GPU/VRAM/VRM | Sheet-metal backplate + rear pads | `null` | `null` (typ. 1.5–2.0 mm) | **BLOCKED — `TODO(#9)`** |

---

## 7. Detailed Engineering Verdict for Kemer (#10) & Case Packaging (#3/#4/#6)

1. **Case Packaging (#3, #4, #6, #11) — PROCEED with margins:**
   - Use `ENV-04_pcb_envelope.step` and the official `242 × 112 × 40 mm` air-cooled envelope (plus ≥2 mm clearance around the STEP's `241.0 × 110.8 × 40.0 mm`) to lay out Chamber B, the PCIe 4.0 riser, and the 280×30 radiator clearance.
   - **1-slot Kemer feasibility check (positive):** All 4 display outputs (`1× HDMI + 3× DP`) lie at `Z_card = [6.41, 15.86] mm`, inside a single PCIe slot (~16–18 mm primary-side envelope). However, the stock angled `12V-2x6` connector spans `Z_card = [5.42, 24.27] mm` in the STEP (centered in the 2-slot shroud) — verify on the physical card whether the 12V-2x6 header is soldered directly on the main PCB (so it actually sits lower in Z when stripped) or on a riser/sub-board, and reserve angled cable bend clearance toward `(+X, +Y)`.
   - **Multi-PCB mechanical support warning:** Because the retail RTX 5070 FE uses a detachable PCIe daughterboard and detachable I/O daughterboard tied together by the stock cast-metal midframe/shroud, **Kemer's coldplate + backplate assembly MUST act as the structural spine** holding all three PCBs rigid relative to the 1-slot I/O bracket and PCIe riser slot.

2. **Kemer Full-Cover Water Block (#10) — BLOCKED on physical teardown (#9):**
   - Do **not** cut copper or freeze Kemer internal pocket geometry from `5070FE_REV2_BY_C4TALYST.STEP`.
   - Physical measurement required (flatbed scan ≥1200 dpi + height gauge/calipers per #9):
     1. Main PCB outline, thickness, and X/Y offset relative to PCIe x16 edge & I/O bracket.
     2. PCIe daughterboard and I/O daughterboard outlines, screw bosses, and flex-cable keep-outs.
     3. GB205 die centroid, outline, substrate outline, and exact Z-height above PCB (±0.05 mm).
     4. All 6× GDDR7 package positions and Z-heights (±0.1 mm).
     5. All 12 VRM DrMOS stages, inductors, and tall polymer capacitors/headers (±0.1 mm).
     6. Exact 4-hole GPU die bracket pattern and perimeter mounting hole coordinates & diameters (±0.05 mm).
   - Note: Commercial water-block vendors (Alphacool, EKWB, Corsair) explicitly exclude the RTX 5070 FE from reference blocks because of this proprietary 3-PCB layout, confirming that physical measurement of an actual 5070 FE board is unavoidable.

---

## 8. Proposed `gpu:` Parameters for `spec/params.yaml`

```yaml
gpu:
  model: "NVIDIA GeForce RTX 5070 Founders Edition"
  tgp_w: 250  # source: NVIDIA official spec
  # Overall air-cooled card envelope (official spec cross-checked vs C4TALYST STEP)
  length_mm: 242.0  # source: NVIDIA spec (community STEP: 241.0 ± 1.5 mm)
  height_mm: 112.0  # source: NVIDIA spec (community STEP: 110.8 ± 1.5 mm incl. PCIe edge)
  thickness_air_mm: 40.0  # source: NVIDIA spec & community STEP (2-slot)
  shroud_body_height_mm: 97.0  # source: community STEP (C4TALYST), unverified (±1.5 mm)
  pcb_thickness_mm: 1.57  # source: PCI-SIG CEM & community STEP PCIE_4.0 (±0.13 mm)
  secondary_side_clearance_mm: 3.59  # source: community STEP (C4TALYST), unverified (±0.5 mm)
  pcie_edge_x_start_mm: 45.54  # source: community STEP (C4TALYST), unverified (±0.5 mm)
  pcie_edge_length_mm: 99.70  # source: community STEP (C4TALYST), unverified (±0.5 mm)
  pwr_12v2x6_x_center_mm: 141.15  # source: community STEP (C4TALYST), unverified (±1.0 mm)
  pwr_12v2x6_y_center_mm: 100.16  # source: community STEP (C4TALYST), unverified (±1.0 mm)
  pwr_12v2x6_angle_deg: 45.0  # source: community STEP (C4TALYST), unverified (+45 deg toward +X,+Y)
  display_ports_z_max_mm: 15.86  # source: community STEP (C4TALYST), unverified (±0.5 mm, fits 1-slot)
  central_housing_x_min_mm: 73.41  # source: community STEP (C4TALYST), unverified (±1.5 mm)
  central_housing_x_max_mm: 167.59  # source: community STEP (C4TALYST), unverified (±1.5 mm)
  # Internal PCB / Kemer critical dimensions — ABSENT in community STEP
  main_pcb_outline_mm: null  # TODO(#9) physical teardown required
  gpu_die_xy_mm: null  # TODO(#9) physical teardown required (GB205 ~263 mm^2)
  gpu_die_height_mm: null  # TODO(#9) physical teardown required
  gddr7_height_mm: null  # TODO(#9) physical teardown required (6x GDDR7)
  vrm_height_mm: null  # TODO(#9) physical teardown required (9+3 phase MPS MP87993)
  die_bracket_hole_pattern_mm: null  # TODO(#9) physical teardown required
```
