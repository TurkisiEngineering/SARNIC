# SARNIÇ S1 (`SRN-S1`) — Layout & Packaging Skeleton Assembly (`#4`)

> **Master CAD:** [`cad/nx/asm/SRN-S1-ASM-000_skeleton.prt`](../cad/nx/asm/SRN-S1-ASM-000_skeleton.prt) + AP242 [`SRN-S1-ASM-000_skeleton.stp`](../cad/nx/asm/SRN-S1-ASM-000_skeleton.stp)  
> **Reproducible NX 2206 Journal:** [`cad/nx/asm/build_skeleton.py`](../cad/nx/asm/build_skeleton.py)  
> **NX Clearance Analysis:** **0 Hard clashes** across all 11 placed envelope components (3 expected mating `Touch` pairs: Radiator ↔ Rear/Front 140 mm fans, Rear Fan ↔ Front Fan).

---

## 1. Locked Outer Envelope & Volume

| Parameter (`spec/params.yaml → envelope`) | Value | Notes |
|---|---:|---|
| **Outer Width (`X`)** | **183.5 mm** | `74.0` (Ch A) + `1.5` (Spine) + `105.0` (Ch B) + `2 × 1.5` (Shells A/B) |
| **Outer Depth (`Y`)** | **379.0 mm** | `376.0` internal + `2 × 1.5` (Front & Rear end plates) |
| **Outer Height (`Z`)** | **235.0 mm** | `232.0` internal + `2 × 1.5` (Top & Bottom shells); **247.0 mm** with `12 mm` feet |
| **Outer Volume** | **16.34 L** | `183.5 × 379.0 × 235.0 mm³` (fixed vertical orientation, gravity = `-Z`) |
| **Chamber A Internal Width (`+X`)** | **74.0 mm** | Mini-ITX + Sütun + rotary 90° (`5.75 mm` margin) + SFX/SFX-L PSU (`6.5 mm` fan intake gap) |
| **Chamber B Internal Width (`-X`)** | **105.0 mm** | `4.0 mm` spine gap + `20.32 mm` 1-slot Kemer + `20.0 mm` exhaust plenum + `30.0 mm` ST30 280 + `25.0 mm` fans + `5.68 mm` intake standoff |

---

## 2. Views of the Packaging Skeleton

### Isometric Overview
![SARNIÇ S1 Skeleton Isometric](img/layout_iso.png)

### Four Orthographic Views (Chamber B, Chamber A, Rear, Top)
![SARNIÇ S1 Skeleton Orthographic Views](img/layout_views.png)

---

## 3. Global Coordinate System & WAVE-Link Interface Datums

Every downstream module (**Tonoz `#6`**, **Hazne `#7`**, **Sütun `#8`**, **Kemer `#10`**, **Cabling `#11`**) references these 11 named datum planes inside `SRN-S1-ASM-000_skeleton.prt`:

- **Origin `(0, 0, 0)`:** Spine mid-plane (`X=0`), Rear End Plate inner face (`Y=0`), Bottom Shell inner face (`Z=0`).
- **`+X`:** Toward Chamber A (`Board + Sütun + PSU`); **`-X`:** Toward Chamber B (`GPU + Kemer + ST30 280 + 2×140 Fans`).
- **`+Y`:** Rear End Plate (`0`) → Front End Plate (`376.0`); **`+Z`:** Bottom (`0`) → Top (`232.0`), fixed vertical gravity = `-Z`.

| Named Datum Plane | Coordinate (mm) | Normal | Downstream Consumers |
|---|---:|---|---|
| `DATUM_SPINE_MID` | `X = 0.00` | `+X` | `TONOZ-001` Spine center |
| `DATUM_SPINE_CH_A` | `X = +0.75` | `+X` | `TONOZ-001` PEM `SOA-632-8` standoffs (`ENV-01`), PSU bracket (`TONOZ-006`) |
| `DATUM_SPINE_CH_B` | `X = -0.75` | `-X` | `TONOZ-001` riser clamp, GPU support (`TONOZ-008`) |
| `DATUM_SHELL_A_INNER` | `X = +74.75` | `+X` | `TONOZ-004` Shell A inner face (PSU independent intake perf) |
| `DATUM_SHELL_B_INNER` | `X = -105.75` | `-X` | `TONOZ-005` Shell B inner face (**≥ 60% OAR** radiator intake perf) |
| `DATUM_REAR_PLATE_INNER` | `Y = 0.00` | `+Y` | `TONOZ-003` Rear End Plate (ITX I/O, 1-slot GPU bracket, C14 inlet) |
| `DATUM_FRONT_PLATE_INNER` | `Y = 376.00` | `+Y` | `TONOZ-002` Front End Plate (16 mm vandal switch, USB-C, Hazne view/fill) |
| `DATUM_HAZNE_MOUNT` | `Y = 344.00` | `+Y` | `HAZNE` rear mounting plane on spine front edge + `ENV-08` DDC mount |
| `DATUM_RAD_MOUNT` | `X = -75.07` | `-X` | `TONOZ-007` Radiator/fan bracket (`ENV-06` outer face / `ENV-07` inner face) |
| `DATUM_BOTTOM_INNER` | `Z = 0.00` | `+Z` | `TONOZ-005` Bottom floor, feet, 2.5" SSD (`ENV-12b`), drain access |
| `DATUM_TOP_INNER` | `Z = 232.00` | `+Z` | `TONOZ-004` Top exhaust perf (`>120 cm²`), Hazne top G1/4 fill port access |

---

## 4. Airflow, Hydraulic & Riser Routing

### 4.1 Airflow Architecture (Independent Dual-Zone)
1. **Radiator Zone (Chamber B):** 2× `140 × 25 mm` fans (`X ∈ [-100.07, -75.07]`) draw ambient air through Shell B (`X = -105.75`, **`5.68 mm` blade standoff**, **≥ 60% OAR** hex/slotted perforation per `#5`) → push through the Alphacool ST30 280 (`X ∈ [-75.07, -45.07]`) → enter the **`20.0 mm` exhaust plenum** (`X ∈ [-45.07, -25.07]`) between the radiator and Kemer → exhaust vertically upward (`+Z`) through the perforated Top Shell (`>123 cm²` combined exhaust cross-section over the plenum + space above the 112 mm GPU).
2. **PSU Zone (Chamber A):** SFX/SFX-L PSU (`X ∈ [4.75, 68.25]`) faces Shell A (`X = +74.75`, **`6.50 mm` intake gap**), drawing cool ambient air independently and exhausting straight upward (`+Z`) out the Top Shell (`Z = 208 → 232`).
3. **Board VRM / RAM:** Natural convection + gentle negative-pressure draw through Shell A perf exhausting out the Top Shell.

### 4.2 Loop Order, Gravity Air-Trap & Hose Paths
- **Loop order (`#1`):** `Reservoir (Hazne top, Z=155..224) → DDC (Hazne rear-bottom, Z=55) → Kemer (GPU) → Sütun (CPU) → ST30 280 Radiator → Reservoir (Hazne top)`.
- **Gravity air-trap:** Hazne's integrated reservoir spans `Z = 155..224 mm` — strictly above the radiator (`Z_max = 168 mm`), Sütun (`Z_max = 148 mm`), and Kemer (`Z_max = 130 mm`). Top G1/4 fill port at `Z = 224 mm` (`8 mm` below Top Shell); lowest-point G1/4 drain port at `Z = 12 mm`. DDC sits flooded at `Z = 55 mm` directly on Hazne's rear face (`Y = 344 mm`).
- **Hose runs (`Ø13/10 mm` EPDM, all bend radii `R ≥ 45 mm`):**
  - **Hose 1 & 2 (Chamber B):** Straight/gentle runs (`~105 mm` each) from Hazne Chamber-B face (`Y=344`) to Kemer front ports (`Y=242`).
  - **Hose 3 & 4 (Chamber A):** Upper run (`~265 mm`, over PSU top at `Z=216`) and lower run (`~285 mm`, under PSU modular zone at `Z=34`) between Hazne Chamber-A face (`Y=344`) and Sütun (`Y=102`).
  - **Radiator jumpers (2×):** Ultra-short `~38 mm` runs from ST30 280 front ports (`Y=307.25, Z=96±35`) directly into Hazne Chamber-B (`Y=344`).
  - **Total hose length:** `~0.85 m` (matches `#5` `0.70–0.85 m` hydraulic budget cleanly).

### 4.3 PCIe 4.0 Riser & Power Cabling
- **Riser (`ENV-05`, `180 mm` length, `R ≥ 10 mm`):** Loops cleanly under the Spine's bottom cutout (`Y ∈ [40, 160], Z ∈ [0, 20]`) from the Mini-ITX PCIe x16 slot (`Z = 30.25`) to the GPU PCIe fingers (`Z = 18.0`).
- **12V-2x6:** Recessed `+45°` GPU connector points up-and-forward (`+Y, +Z`) straight toward the PSU modular face (`Z = 48..78, Y = 178..303`), keeping the `35 mm` straight zone completely clear of the radiator (`X = -45.07`).
- **Note on RTX 5070 FE handedness (`#9`):** Because `ENV-04` is a symmetric 1-slot `20.32 mm` envelope (`X ∈ [-25.07, -4.75]`) with `4.0 mm` spine clearance and `20.0 mm` radiator plenum, the case packaging is invariant to whether physical teardown confirms GPU-die facing `+X` or `-X` in the PCIe-down orientation.

---

## 5. Comparison of Alternative Layouts

| Criterion | **Chosen: Horizontal 280 in Ch B, PSU Beside Board (GP44 Proportions)** | **Alt A: Vertical 280 Tower (Rad Vertical along Z)** | **Alt B: 280 Rad in Ch A, PSU at Rear** |
|---|---|---|---|
| **Outer Dims (W×D×H)** | **`183.5 × 379.0 × 235.0 mm`** | `184.0 × 282.0 × 342.0 mm` | `198.0 × 382.0 × 246.0 mm` |
| **Volume** | **`16.34 L`** | `17.75 L` (+8.6%) | `18.61 L` (+13.9%) |
| **Desk Footprint** | `695 cm²` (low-profile, fits under monitor) | `519 cm²` (tall tower) | `756 cm²` |
| **Radiator Exhaust** | **Excellent:** `20 mm` plenum + `>123 cm²` top exhaust | Good, but GPU sits directly in hot rad exhaust stream | **Poor:** rad clashes with CPU block fittings & DIMMs, forcing `+15 mm` width |
| **Hazne & Gravity Air-Trap** | **Optimal:** Full-height front distro; reservoir (`Z=224`) strictly above rad (`Z=168`), rad ports `24 mm` from Hazne | Harder: vertical rad top (`Z=330`) ties with reservoir height — risk of trapping air in rad upper tank | Same as chosen, but longer cross-spine hoses |
| **PSU Air & Cables** | **Independent** side intake + top exhaust; short modular runs to board & GPU | PSU stacked above/below ITX → blocks top exhaust or lengthens C14/24-pin runs | Rear PSU conflicts with Rear I/O + GPU bracket on Rear End Plate |
| **Verdict** | **WINNER** — smallest volume, best air-trap, cleanest GP44 sheet-metal U-shells | Rejected (+1.4 L, air-trap risk in vertical rad top tank) | Rejected (+2.3 L, rear-plate I/O conflict & hot CPU zone) |
