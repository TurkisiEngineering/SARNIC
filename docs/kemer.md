# SARNIÇ S1 (`SRN-S1`) — Kemer RTX 5070 FE 1-Slot Full-Cover Water Block (`#10`, v0.1 Parametric)

> **Status:** **v0.1 Parametric Architecture — PRELIMINARY / PENDING PHYSICAL `#9` TEARDOWN** (`Part of #10`; do **NOT** cut copper until physical RTX 5070 FE PCB measurements from `#9` are entered into the 10 NX master expressions in Section 7!)  
> **Master CAD (Siemens NX 2206):** [`cad/nx/kemer/SRN-S1-KEMER-000_assembly.prt`](../cad/nx/kemer/SRN-S1-KEMER-000_assembly.prt) + AP242 [`SRN-S1-KEMER-000_assembly.stp`](../cad/nx/kemer/SRN-S1-KEMER-000_assembly.stp)  
> **Reproducible NX Journal:** [`cad/nx/kemer/build_kemer.py`](../cad/nx/kemer/build_kemer.py)  
> **Hydraulic Verification:** [`cad/nx/kemer/kemer_dp_check.py`](../cad/nx/kemer/kemer_dp_check.py) (**1.602 kPa @ 2.0 L/min** ≤ `2.20 kPa` `#5` binding budget, **27.2% margin**)  
> **Manufacturing Drawing (A3 PDF):** [`release/pdf/SRN-S1-KEMER-001_drawing.pdf`](../release/pdf/SRN-S1-KEMER-001_drawing.pdf)

---

## 1. Engineering Honesty & `#9` Dependency Scope

Per [`ref/gpu/5070fe/README.md`](../ref/gpu/5070fe/README.md) (`#9`), the community STEP file `5070FE_REV2_BY_C4TALYST.STEP` is an **external packaging mock-up** containing **zero internal PCB, GB205 die, GDDR7, VRM, or mounting-hole geometry**. Accordingly, **Kemer v0.1** cleanly separates:

1. **100% Locked Case-Interface & Hydraulic Geometry** (frozen to `#4` skeleton, `#5` thermal/hydraulic budget, and `ref/gpu/5070fe/components.csv`):
   - **1-Slot Envelope:** `19.57 mm` over PCB (`20.20 mm` at front G1/4 terminal) ≤ **`20.32 mm`** PCI-SIG CEM 1-slot pitch (`ENV-04_gpu_5070fe_kemer`).
   - **Case-Frame Placement (`#4`):** `X_case ∈ [-24.97, -4.77] mm` → **`4.02 mm`** Spine clearance (`X = -0.75`) and **`20.10 mm`** exhaust plenum to Alphacool ST30 280 (`X = -45.07`).
   - **Axial Front-Edge `G1/4 BSPP` Ports:** `Y_case = 242.0 mm`, `Z_case = 56.0 mm` (`Y_card = 38.0`, `HOSE_1` inlet) and `Z_case = 98.0 mm` (`Y_card = 80.0`, `HOSE_2` outlet), `ISO 228-1` (`Ø11.8 mm` tap drill, `Ø20.0 mm` flat seal face).
   - **1-Slot I/O Bracket (`SRN-S1-KEMER-004`):** `120.02 × 18.42 × 1.2 mm` 304SS with `1× HDMI + 3× DP` cutouts aligned to `components.csv` (`Z_card ≤ 15.86 mm`).
   - **Wetted Material Policy:** **100% copper / cast PMMA or POM-C / EPDM-FKM** — **zero aluminium** in the coolant path.
2. **Parametric Internal PCB Contact Geometry** (`PRELIMINARY / PENDING PHYSICAL #9 TEARDOWN`):
   - All GB205 die (`~263 mm²`), `6× GDDR7`, `12-phase VRM` (`9+3` MPS MP87993), 4-hole die spring-screw pattern, and rear pad gap dimensions are driven by **10 named NX master expressions** (Section 7) with verified live parametric regeneration (`feature_errors == {}`).

---

## 2. Architecture & Views

### Isometric & Internal Flow Cutaway
![Kemer Isometric and Internal Flow Cutaway](img/kemer_iso.png)

### Exploded 1-Slot Stack
![Kemer Exploded Assembly](img/kemer_exploded.png)

### Part Inventory & Measured NX 2206 Verification

| Part Number | Description | Material | Wetted? | Dimensions (mm) | Volume (mm³) | Mass (g) | NX Health |
|---|---|---|---|---|---:|---:|---|
| `SRN-S1-KEMER-001` | Full-cover copper coldplate (37 microfins, GDDR7/VRM channels, O-ring groove, stepped pedestals) | **C11000 Copper** (opt. 5–8 µm Ni) | **Yes** | `155.0 × 96.0 × 8.45` (7.50 from die) | `55,269.72` | ~494 g | `body_ok=True`, `0` errors |
| `SRN-S1-KEMER-002` | Top housing + integrated jet-plate divider + front `G1/4` terminal (`20.20 mm` 1-slot) | **Cast PMMA** or **POM-C** | **Yes** | `177.0 × 96.0 × 20.20` (6.00 main) | `111,894.39` | ~133 g (PMMA) | `body_ok=True`, `0` errors |
| `SRN-S1-KEMER-003` | Dry-side backplate w/ `12V-2x6` + terminal cutouts & convection slots (manufacturable w/ Tonoz `#6`) | **AL5052-H32** (1.5 mm sheet) | **No (Dry)** | `236.0 × 96.0 × 1.50` | `26,180.05` | ~70 g | `body_ok=True`, `0` errors |
| `SRN-S1-KEMER-004` | Single-slot PCI-SIG CEM I/O bracket (`1× HDMI + 3× DP`) | **304 Stainless Steel** (1.2 mm) | **No (Dry)** | `12.79 × 120.02 × 18.42` | `2,077.39` | ~17 g | `body_ok=True`, `0` errors |
| `SRN-S1-KEMER-000` | Complete Kemer 1-slot assembly (4 parts) | — | — | `19.57 mm` PCB / `20.20 mm` term | — | ~714 g | **0 Hard clashes** (internal & Case Frame) |

### 1-Slot Z-Stack Budget (PCI-SIG CEM Card Frame)

| Layer | Z_card Range (mm) | Thickness (mm) | Status |
|---|---:|---:|---|
| AL5052-H32 Backplate (`KEMER-003`) | `-5.07 .. -3.57` | `1.50` | Locked (Tonoz primary gauge) |
| Rear Standoff & Thermal Pad Gap | `-3.57 .. -1.57` | `2.00` | *Preliminary (`rear_pad_gap`, `#9`)* |
| RTX 5070 FE Main PCB (nominal CEM) | `-1.57 .. 0.00` | `1.57` | Locked nominal (`components.csv`) |
| GB205 GPU Die Height above PCB | `0.00 .. +1.00` | `1.00` | *Preliminary (`die_z_height`, `#9`)* |
| C11000 Copper Coldplate (`KEMER-001`) | `+1.00 .. +8.50` | `7.50` | Locked hydraulic/mechanical stack |
| Cast PMMA / POM-C Top Housing (`KEMER-002`) | `+8.50 .. +14.50` | `6.00` | Locked |
| **Total Over-PCB Stack** | **`-5.07 .. +14.50`** | **`19.57`** | **PASS** (`0.75 mm` under `20.32 mm` 1-slot) |
| **Front-Edge G1/4 Terminal Boss (`X=220..242`)** | **`-5.10 .. +15.10`** | **`20.20`** | **PASS** (`0.12 mm` under `20.32 mm`, fits `Ø20 mm` seal face) |

---

## 3. Thermal Pad Thickness Table per Zone

> **WARNING:** All component heights and pad thicknesses below are **PRELIMINARY nominal placeholders** pending physical `#9` teardown of the retail RTX 5070 FE 3-PCB assembly.

| Thermal Zone | Target Component | Interface Type | Preliminary Component Height (`#9`) | Coldplate / Backplate Plane (`Z_card`) | Nominal Pad Thickness (Compressed) | Recommended Pad Spec | Status |
|---|---|---|---:|---:|---:|---|---|
| **Zone 1 — GPU Die** | NVIDIA GB205 (`~263 mm²`) | Direct copper contact | `1.00 mm` (`die_z_height`) | `+1.00 mm` (Datum A, flatness `0.02 mm`) | **0 mm** (TIM paste / PTM7950) | Honeywell PTM7950 (0.25 mm) or KPx | **PENDING `#9`** |
| **Zone 2 — VRAM** | `6×` 2 GB GDDR7 horseshoe | Stepped copper pedestal | `1.00 mm` (`gddr7_z_height`) | `+2.00 mm` (`+1.00 mm` step) | **1.0 mm** (`pad_gddr7_t`) | 12–15 W/m·K soft silicone (Shore 00 35–45) | **PENDING `#9`** |
| **Zone 3 — VRM Core** | `9×` MPS MP87993 50A DrMOS + chokes | Stepped copper rail (`-X`) | `1.80 mm` (`vrm_z_height`) | `+3.30 mm` (`+2.30 mm` step) | **1.5 mm** (`pad_vrm_t`) | 12 W/m·K soft silicone (Shore 00 30–40) | **PENDING `#9`** |
| **Zone 4 — VRM Mem** | `3×` MPS MP87993 DrMOS + chokes | Stepped copper rail (`+X`) | `1.80 mm` (`vrm_z_height`) | `+3.30 mm` (`+2.30 mm` step) | **1.5 mm** (`pad_vrm_t`) | 12 W/m·K soft silicone (Shore 00 30–40) | **PENDING `#9`** |
| **Zone 5 — Rear Backplate** | Rear PCB behind GDDR7 & VRM | Dry-side AL5052-H32 | `0.00 mm` (`-1.57 mm` PCB back) | `-3.57 mm` | **2.0 mm** (`rear_pad_gap`) | 6–8 W/m·K compressible pad (2.0 mm → 1.7 mm) | **PENDING `#9`** |

---

## 4. GPU Die Mounting Pressure & Spring-Screw Specification

Per NVIDIA direct-die mounting guidance for bare-silicon GPUs (`GB205`, `~263 mm²`), total clamping force over the die must lie in the **`150–250 N`** (`~34–56 lbf`, `~0.57–0.95 MPa` die contact pressure) window while preventing PCB bow or die corner cracking:

- **Fasteners:** `4× M2.5 × 0.45` stainless steel shoulder spring screws (threaded into `KEMER-001` underside bosses from the backplate side through insulated nylon washers).
- **Target Force per Screw:** **`45–55 N`** → **`180–220 N` total die load** (dead-center of the `150–250 N` specification).
- **Compression Spring Spec:** `OD 5.0 mm`, `wire Ø0.70 mm` 302SS, free length `8.0 mm`, spring rate `k ≈ 18 N/mm`, compressed `2.7 mm` to shoulder hard-stop (`F = 48.6 N/screw` → **`194 N` total load**).
- **Assembly Sequence:** Tighten diagonally (`1 → 3 → 2 → 4`) in `1/2`-turn increments until shoulder screws bottom softly against the `KEMER-001` boss standoffs (`Z = +0.05 mm`). Do **not** over-torque past shoulder stop.

---

## 5. Hydraulic Performance (`ΔP` vs. Flow Rate)

Computed via [`cad/nx/kemer/kemer_dp_check.py`](../cad/nx/kemer/kemer_dp_check.py) (distilled water @ 35 °C: `ρ = 994 kg/m³`, `μ = 0.720 mPa·s`) modeling:
1. Front-edge `G1/4` axial terminal (`Ø9.0 mm` effective bore, `K = 2.4`),
2. Integrated `2.0 × 28.0 mm` jet-plate slot (`Cd = 0.72`),
3. `37×` developing laminar rectangular microfins (`0.40 × 2.50 mm` @ `0.80 mm` pitch, split-flow `L_half = 17.0 mm`, Shah & London 1978),
4. `2×` parallel `10.0 × 4.0 mm` GDDR7 + VRM sweeping channels (`L = 135 mm` each, Darcy-Weisbach + minor losses).

| Flow Rate `Q` (L/min) | Flow Rate (GPM) | Jet Vel. (m/s) | Fin `Re` | Branch `Re` | `ΔP_jet` (kPa) | `ΔP_fin` (kPa) | `ΔP_chan` (kPa) | `ΔP_term` (kPa) | **Total `ΔP` (kPa)** | **Total `ΔP` (PSI)** |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.50 | 0.132 | 0.149 | 107.2 | 821.8 | 0.021 | 0.128 | 0.022 | 0.021 | **0.192** | 0.028 |
| 1.00 | 0.264 | 0.298 | 214.4 | 1643.5 | 0.085 | 0.280 | 0.068 | 0.082 | **0.515** | 0.075 |
| 1.50 | 0.396 | 0.446 | 321.7 | 2465.3 | 0.191 | 0.457 | 0.162 | 0.184 | **0.994** | 0.144 |
| **2.00 (Bench)** | **0.528** | **0.595** | **428.9** | **3287.0** | **0.340** | **0.656** | **0.279** | **0.328** | **1.602** | **0.232** |
| 2.50 | 0.660 | 0.744 | 536.1 | 4108.8 | 0.531 | 0.880 | 0.427 | 0.512 | **2.348** | 0.341 |
| 3.00 | 0.793 | 0.893 | 643.3 | 4930.6 | 0.764 | 1.126 | 0.604 | 0.737 | **3.232** | 0.469 |
| **3.59 (Quiet Op)** | **0.948** | **1.068** | **769.8** | **5900.2** | **1.095** | **1.447** | **0.853** | **1.055** | **4.450** | **0.645** |
| **3.785 (1.0 GPM)** | **1.000** | **1.126** | **811.7** | **6220.7** | **1.217** | **1.561** | **0.944** | **1.173** | **4.895** | **0.710** |
| 4.50 | 1.189 | 1.339 | 965.0 | 7395.8 | 1.720 | 2.007 | 1.318 | 1.658 | **6.702** | 0.972 |
| 5.00 | 1.321 | 1.488 | 1072.2 | 8217.6 | 2.123 | 2.348 | 1.615 | 2.047 | **8.132** | 1.180 |
| 6.00 | 1.585 | 1.786 | 1286.6 | 9861.1 | 3.057 | 3.101 | 2.298 | 2.947 | **11.403** | 1.654 |

- **Bench Acceptance (`#5`):** `1.602 kPa ≤ 2.20 kPa` → **PASS (27.2% margin)**
- **1.0 GPM Reference (`#5`):** `4.895 kPa (0.710 PSI) ≤ 6.50 kPa (0.94 PSI)` → **PASS (24.7% margin)**

---

## 6. CAM, Machining & Sealing Notes

- **`SRN-S1-KEMER-001` (C11000 Copper):**
  - **OP10 (Coolant Side):** Machine from `160 × 100 × 10 mm` C11000 plate. Rough `10 × 3.5 mm` channels with Ø6 mm 2-flute ZrN-coated carbide endmill (flood coolant). Mill `37×` microfin slots with `Ø40 × 0.40 mm` carbide slitting saw (`1200 RPM`, `45 mm/min`, `0.50 mm` axial step-down). Finish `2.65 × 1.50 mm` ISO 3601-2 O-ring groove (`Ra ≤ 1.6 µm`, `0.2 mm × 45°` top deburr). Form-tap `12× M3×0.5-6H × 3.5 mm`.
  - **OP20 (PCB Contact Side):** Hold on top perimeter flange in soft jaws. Rough PCB clearance pocket (`Z = 4.20 mm`), stepped VRM rails, GDDR7 horseshoe, and `4×` boss standoffs. Single-point fly-cut GB205 die pedestal (Datum A) to **flatness ≤ `0.02 mm`** and **`Ra ≤ 0.4 µm`**. Form-tap `4× M2.5×0.45-6H × 3.5 mm`.
  - **Optional Plating:** `5–8 µm` electroless nickel (mask or lap Datum A post-plate).
- **`SRN-S1-KEMER-002` (Cast PMMA / POM-C):**
  - **Cast PMMA only** (never extruded) if transparent; anneal at `80 °C` for `2 h` after milling/tapping to prevent stress crazing around the `G1/4 BSPP` threads! POM-C (acetal) requires no annealing and offers superior thread durability.
  - Machine `G1/4 BSPP` (`ISO 228-1`, `Ø11.8 mm` tap drill, `7.0 mm` thread depth) on `X = 242.0` front face; verify `Ø20.0 mm` flat O-ring seal face perpendicularity (`≤ 0.05 mm`).
- **O-Ring Seal:** Continuous `Ø2.00 mm` cord EPDM 70A (or FKM 70A), `~436 mm` perimeter length (custom spliced or molded `ID ≈ 138 mm × 2.0 mm` stretched `< 2%`), `25%` static squeeze (`1.50 mm` groove depth × `2.65 mm` width, `77%` gland fill).
- **`SRN-S1-KEMER-003` & `004` (Sheet Metal):** Laser-cut `1.5 mm` AL5052-H32 backplate alongside Tonoz `#6` chassis batch (matte anodize or powder coat). Laser-cut + 90° bend `1.2 mm` 304SS 1-slot I/O bracket (`R1.2` inner bend radius).

---

## 7. Checklist: 10 NX Master Expressions to Update After Physical `#9` Teardown

Once a physical RTX 5070 FE is disassembled and measured (`#9`: 1200 dpi flatbed scan + height gauge/calipers), update these **10 named expressions** in `cad/nx/kemer/build_kemer.py` (and `SRN-S1-KEMER-001.prt` / `002.prt` / `003.prt`), re-run `build_kemer.py`, verify `feature_errors == {}` & `0` clashes, and remove the `PRELIMINARY` stamp from `SRN-S1-KEMER-001_drawing.pdf`:

| # | NX Master Expression | Current Preliminary Value | Physical `#9` Measurement Required | Driven Features |
|---:|---|---:|---|---|
| 1 | `die_cx` | `128.0 mm` | GB205 silicon die X-centroid from I/O bracket inner face (`±0.05 mm`) | Die pedestal, 37-fin array, jet-plate slot, rear cap window |
| 2 | `die_cy` | `62.0 mm` | GB205 silicon die Y-centroid from PCIe x16 bottom edge (`±0.05 mm`) | Die pedestal, 37-fin array, jet-plate slot, rear cap window |
| 3 | `die_z_height` | `1.00 mm` | GB205 silicon die top Z-height above primary PCB (`±0.03 mm`) | Coldplate Datum A plane & total 1-slot Z-stack |
| 4 | `gddr7_z_height` | `1.00 mm` | `6×` GDDR7 package top Z-height above primary PCB (`±0.05 mm`) | GDDR7 horseshoe pedestal step (`z_gddr7_step`) |
| 5 | `pad_gddr7_t` | `1.00 mm` | Target compressed thermal pad thickness on GDDR7 | GDDR7 horseshoe pedestal step (`z_gddr7_step`) |
| 6 | `vrm_z_height` | `1.80 mm` | `12×` MPS MP87993 DrMOS / inductor Z-height above PCB (`±0.05 mm`) | Core & memory VRM rail step (`z_vrm_step`) |
| 7 | `pad_vrm_t` | `1.50 mm` | Target compressed thermal pad thickness on VRM | Core & memory VRM rail step (`z_vrm_step`) |
| 8 | `die_hole_dx` | `53.0 mm` | 4-hole GPU die leaf-spring bracket X-pitch (`±0.05 mm`) | `4× M2.5` coldplate bosses & backplate clearance holes |
| 9 | `die_hole_dy` | `53.0 mm` | 4-hole GPU die leaf-spring bracket Y-pitch (`±0.05 mm`) | `4× M2.5` coldplate bosses & backplate clearance holes |
| 10 | `rear_pad_gap` | `2.00 mm` | Tallest rear-side SMD height + rear thermal pad compression (`±0.10 mm`) | Backplate `Z_card` offset & total 1-slot thickness |

> **Additional `#9` mechanical checks before cutting copper:** verify exact 3-PCB daughterboard (PCIe x16 & Display I/O) flex-ribbon keep-out pockets, perimeter mounting hole coordinates, and whether the stock `+45°` `12V-2x6` connector sits on the main PCB below `Z_card = 15.1 mm` or requires a local top-housing pocket.
