# SARNIÇ S1 (`SRN-S1`) — Sütun CPU Water Block (AM5 + LGA1851)

> **Module:** `SUTUN` · **Issue:** [#8](https://github.com/TurkisiEngineering/SARNIC/issues/8) (Phase 4)  
> **Native NX 2206 CAD:** [`cad/nx/sutun/SRN-S1-SUTUN-000_assembly.prt`](../cad/nx/sutun/SRN-S1-SUTUN-000_assembly.prt) + 4 parts (`.prt` + AP242 `.stp`)  
> **Reproducible NX Journal:** [`cad/nx/sutun/build_sutun.py`](../cad/nx/sutun/build_sutun.py)  
> **Hydraulic Verification:** [`cad/nx/sutun/sutun_dp_check.py`](../cad/nx/sutun/sutun_dp_check.py) → **`1.774 kPa` @ `2.0 L/min`** (`≤ 2.50 kPa` budget, **29.0% margin**)  
> **Manufacturing Drawing:** [`release/pdf/SRN-S1-SUTUN-001_drawing.pdf`](../release/pdf/SRN-S1-SUTUN-001_drawing.pdf)

---

## 1. Architecture & Visual Overview

**Sütun** is an open-source, 3-axis CNC-machinable CPU water block supporting both **AMD AM5 (`90.0 × 54.0 mm`)** and **Intel LGA1851 / LGA1700 (`78.0 × 78.0 mm`)** via tool-free slide-on 304 stainless steel brackets — allowing socket swaps without breaking the O-ring seal or draining the loop.

- **Wetted materials ONLY:** C11000 electrolytic copper coldplate (optional `3–5 μm` electroless nickel plating), black POM-C acetal (or cast PMMA) top housing, EPDM 70A O-ring. **Zero aluminium.**
- **Total block height above CPU IHS:** **`22.00 mm`** (`6.50 mm` copper base + `15.50 mm` top housing), meeting the binding `≤ 22.0 mm` Chamber A height budget from `#4`.

### Assembled Isometric & Internal Flow Cutaway
![Sütun Assembled Isometric and Flow Cutaway](img/sutun_iso.png)

### Exploded View (with Swappable AM5 & LGA1851 Brackets)
![Sütun Exploded Assembly View](img/sutun_exploded.png)

---

## 2. CAD Deliverables & Geometry Verification

All 4 parts and the assembly were built natively in **Siemens NX 2206** with named master expressions, verified with `nxh.feature_errors(part) == {}` and `nxh.body_ok(part, body) == True`, exported to AP242 STEP, and independently re-read in **OCP** (`BRepBndLib.AddOptimal_s`, `BRepGProp.VolumeProperties_s`) with **0.000 mm** / **0.00 mm³** discrepancy:

| Part Number | File (`cad/nx/sutun/`) | Material | Bounding Box (mm) | Volume (mm³) | Est. Mass | NX `body_ok` / Errors |
|---|---|---|---:|---:|---:|---|
| **`SRN-S1-SUTUN-001`** | `SRN-S1-SUTUN-001_copper_base.{prt,stp}` | C11000 Copper | `60.0 × 60.0 × 6.5` | `16,974.55` | `152 g` | `True` / `{}` |
| **`SRN-S1-SUTUN-002`** | `SRN-S1-SUTUN-002_top_housing.{prt,stp}` | Black POM-C (alt: Cast PMMA) | `60.0 × 60.0 × 15.5` | `46,557.71` | `66 g` | `True` / `{}` |
| **`SRN-S1-SUTUN-003`** | `SRN-S1-SUTUN-003_bracket_am5.{prt,stp}` | 304 Stainless Steel (`2.0 mm`) | `102.0 × 66.0 × 2.0` | `4,964.89` | `40 g` | `True` / `{}` |
| **`SRN-S1-SUTUN-004`** | `SRN-S1-SUTUN-004_bracket_lga1851.{prt,stp}` | 304 Stainless Steel (`2.0 mm`) | `90.0 × 90.0 × 2.0` | `4,225.38` | `34 g` | `True` / `{}` |
| **`SRN-S1-SUTUN-000`** | `SRN-S1-SUTUN-000_assembly.{prt,stp}` | Assembled (AM5 default) | `102.0 × 66.0 × 22.0` | `68,497.15` | `258 g` (excl. hardware) | **0 Hard clashes** |

---

## 3. Chamber A Height Stack & Interference Verification

Verified via automated **NX Clearance Analysis** (`nxa.clearance_set` / `nxa.run_clearance`) against `ENV-01_mini_itx_board`, `2× ENV-09b_g14_rotary90`, and the Chamber A `Shell A inner` wall (`X = 74.75 mm`):

| Interface Check | Measured Value | Requirement | Verdict |
|---|---:|---|---|
| **Internal Assembly (AM5 & LGA1851)** | **0 Hard clashes** (2 mating `Touch` pairs) | 0 Hard clashes | **PASS** |
| **G1/4 Port Spacing (`X = -8.0` / `+18.0`)** | **`26.00 mm`** (`3.90 mm` clear gap between `Ø22.1 mm` collars) | `≥ 2.0 mm` rigid clearance | **PASS** |
| **Rotary 90° Swivel (`ENV-09b` +Y / -Y)** | **0 Hard clashes** (spouts align with Hose 3 upper & Hose 4 lower) | 0 Hard clashes | **PASS** |
| **Chamber A Stack — Actual 30 mm Rotary 90°** | `16.68 + 22.00 + 30.00 = 68.68 mm` (**`6.07 mm`** to Shell A `74.75 mm`) | `≥ 5.75 mm` margin | **PASS** |
| **Chamber A Stack — Conservative 35 mm `ENV-09b`** | `16.68 + 22.00 + 35.00 = 73.68 mm` (**`1.07 mm`** to Shell A `74.75 mm`) | `> 0.0 mm` (0 Hard clash) | **PASS** |
| **AM5 Bracket (`102 × 66 mm`) vs `ENV-01`** | DIMM: **`17.0 mm`** · Rear I/O: **`9.0 mm`** · ATX 24-pin: **`19.0 mm`** · PCIe: **`38.5 mm`** | `≥ 2.0 mm` | **PASS** |
| **LGA1851 Bracket (`90 × 90 mm`) vs `ENV-01`** | DIMM: **`5.0 mm`** · Rear I/O: **`15.0 mm`** · ATX 24-pin: **`25.0 mm`** · PCIe: **`26.5 mm`** | `≥ 2.0 mm` | **PASS** |

---

## 4. Hydraulic Verification (ΔP vs. Flow Rate)

Modeled in [`cad/nx/sutun/sutun_dp_check.py`](../cad/nx/sutun/sutun_dp_check.py) for distilled water at `35 °C` (`ρ = 994.0 kg/m³`, `μ = 0.720 mPa·s`) matching `docs/thermal.md`:
- **Center-impingement split flow:** Inlet at `X = -8.0 mm` feeds an internal distribution plenum (`18 × 32 × 5 mm`) directly over the **`1.20 × 32.0 mm` jet-plate impingement slot** (`C_d = 0.68`) centered at `X = 0.0 mm`.
- **Microfin array:** `47` parallel channels (`0.40 mm` wide × `2.50 mm` tall, `D_h = 0.690 mm`, `α = 0.16`), split 50/50 left and right (`L_half = 19.0 mm`) into left/right return manifolds (`5.5 × 40 mm`) and perimeter bypass channels (`3.0 × 5.0 mm`) exiting at `X = +18.0 mm`.
- **Developing laminar correlation:** Shah & London (1978) apparent friction factor `f_app · Re` with Hagenbach entrance correction `K(∞) = 0.875` plus fin entry/exit (`K = 1.2`) and G1/4 port/manifold minor losses (`K = 3.2`, `ID = 9.0 mm`).

| Flow Rate (L/min) | Flow (GPM) | Jet Velocity (m/s) | Channel Velocity (m/s) | `Re_ch` | ΔP Jet (kPa) | ΔP Microfins (kPa) | ΔP Ports/Manifold (kPa) | **Total ΔP (kPa)** | **Total ΔP (PSI)** |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.500 | 0.132 | 0.217 | 0.089 | 84.4 | 0.051 | 0.109 | 0.027 | **0.187** | 0.027 |
| 1.000 | 0.264 | 0.434 | 0.177 | 168.8 | 0.203 | 0.234 | 0.109 | **0.545** | 0.079 |
| 1.500 | 0.396 | 0.651 | 0.266 | 253.2 | 0.456 | 0.373 | 0.246 | **1.075** | 0.156 |
| **2.000 (Bench)** | **0.528** | **0.868** | **0.355** | **337.6** | **0.810** | **0.528** | **0.437** | **1.774** | **0.257** |
| 2.500 | 0.660 | 1.085 | 0.443 | 422.0 | 1.266 | 0.697 | 0.682 | **2.645** | 0.384 |
| 3.000 | 0.793 | 1.302 | 0.532 | 506.4 | 1.822 | 0.880 | 0.982 | **3.685** | 0.535 |
| **3.700 (DDC Quiet)** | **0.977** | **1.606** | **0.656** | **624.6** | **2.772** | **1.162** | **1.494** | **5.428** | **0.787** |
| **3.785 (1.0 GPM)** | **1.000** | **1.643** | **0.671** | **639.0** | **2.901** | **1.198** | **1.564** | **5.662** | **0.821** |
| 4.500 | 1.189 | 1.953 | 0.798 | 759.7 | 4.100 | 1.518 | 2.210 | **7.828** | 1.135 |
| 5.000 | 1.321 | 2.170 | 0.887 | 844.1 | 5.062 | 1.759 | 2.729 | **9.550** | 1.385 |
| 6.000 | 1.585 | 2.604 | 1.064 | 1012.9 | 7.289 | 2.286 | 3.930 | **13.505** | 1.959 |

- **Binding `#5` Bench Check (`2.0 L/min`):** **`1.774 kPa` ≤ `2.50 kPa`** (**PASS**, `29.0%` margin).
- **Commercial Reference Check (`1.0 GPM`):** **`5.662 kPa` (`0.821 PSI`) ≤ `7.50 kPa` (`1.09 PSI`)** (**PASS**; matches Heatkiller IV Pro / EK Velocity² class).

---

## 5. Machining & CAM Notes

### 5.1 `SRN-S1-SUTUN-001` — C11000 Copper Base (`60 × 60 × 6.5 mm`)
- **Stock:** `65 × 65 × 10 mm` C11000 ETP (or C10100 OFHC) copper plate.
- **OP1 (Top / Microfin Side — Machine Vice):**
  1. Face top datum (`Z = 6.50 mm`), profile `60.0 × 60.0 mm` with `R3.0` corners using `Ø6 mm` 2-flute uncoated/ZrN carbide endmill (`Vc = 180 m/min`, flood emulsion).
  2. Mill left/right return headers (`X ∈ [-20.5, -19.0]` & `[+19.0, +20.5]`, `Y ∈ [-19.0, +19.0]`, `2.50 mm` deep) with `Ø1.5 mm` 2-flute carbide endmill.
  3. **Microfin slotting (`47` passes, `0.40 mm` wide × `2.50 mm` deep @ `0.80 mm` pitch):**
     - **Tool:** Standard **`Ø40 × 0.40 mm`** solid carbide (or HSS-Co8) jewelers/slitting saw (`Z = 80` teeth) on a rigid stub arbor (`Ø13 mm` or `Ø16 mm` bore, max runout `≤ 0.01 mm`).
     - **Parameters:** Carbide `1,800 RPM` (`Vc = 226 m/min`), feed `75 mm/min` (`fz = 0.0005 mm/tooth`); HSS-Co8 `600 RPM` (`Vc = 75 m/min`), feed `45 mm/min`. Take **2 depth passes (`1.25 mm` each)**, climb cut, heavy flood emulsion coolant directed into the kerf to prevent copper galling.
     - *Note:* Because the slitting saw enters/exits into the `1.5 mm` pre-milled return headers, exit burrs are minimized; deburr with ultrasonic bath + soft nylon brush strictly parallel to the fins.
  4. **O-ring groove (`46.4 × 46.4 R5.0`, `2.60 +0.10/-0 mm` wide × `1.50 ±0.05 mm` deep):** Mill with `Ø2.0 mm` 2-flute carbide endmill in helical ramp + spring finish pass (`Ra ≤ 1.6 μm` on groove floor/walls).
  5. **4× M3×0.5-6H holes (`50.0 × 50.0 mm`):** Spot drill, drill `Ø2.50 mm` × `4.5 mm` deep, cut or form tap `M3 × 0.5` × `4.0 mm` deep with tapping oil.
- **OP2 (Bottom / IHS Side — Dedicated Aluminium/Delrin Soft Jaws):**
  1. Clamp gently on the `60.0 × 60.0 mm` outer flange (`Z = 4.50..6.50 mm`) to avoid distorting the microfins.
  2. Machine `56.0 × 56.0 mm` bracket retention neck (`Z = 1.50..4.50 mm`) and `46.0 × 46.0 × 1.50 mm` raised IHS contact pedestal (`Z = 0.00..1.50 mm`).
  3. **Flatness & Lapping (Datum A):** Single-point fly-cut IHS face to `< 0.01 mm` parallelism, then hand-lap on a cast-iron lapping plate / granite surface plate with `1200 → 2000` grit SiC paper and light oil to achieve **Flatness `≤ 0.02 mm`** (verified with optical flat / feeler gauge on granite) and **`Ra ≤ 0.4 μm`**.
- **Optional Surface Finish:** Electroless nickel plating (`3–5 μm`, mid-phosphorus `6–9% P`) for long-term tarnish and corrosion protection.

### 5.2 `SRN-S1-SUTUN-002` — Top Housing (`60 × 60 × 15.5 mm`, POM-C or Cast PMMA)
- **Stock:** `65 × 65 × 20 mm` black extruded **POM-C (Acetal)** (preferred for zero stress-cracking) or **cast PMMA (acrylic)** (for visible flow; stress-relief anneal at `80 °C` for `2 h`, slow cool `< 15 °C/h` after machining).
- **OP1 (Underside `Z = 6.50`):** Face flat (`Ra ≤ 1.6 μm` for O-ring sealing), mill split return manifolds (`Ø3.0 mm` O-flute carbide endmill), inlet plenum (`Ø4.0 mm`), and central **`1.20 × 32.0 mm` jet-plate impingement slot** (`Ø1.0 mm` 2-flute endmill, `0.3 mm` step-downs, air blast + mist).
- **OP2 (Top Face `Z = 22.00`):** Profile `60 × 60 R3.0`, drill `4× Ø3.4 mm` thru + `Ø6.0 × 3.5 mm` counterbores, drill `2× Ø10.0 mm` port passages + `Ø11.8 mm × 6.0 mm` deep G1/4 tap drills (`X = -8.0` and `+18.0 mm`), thread-mill **`G1/4 BSPP` (`ISO 228-1`, `19 TPI`)** using a single-point BSPP thread mill (clean, zero cracking in POM/PMMA). Chamfer outer top perimeter `0.6 × 45°`.

### 5.3 `SRN-S1-SUTUN-003` & `004` — Swappable Brackets (`2.0 mm` 304 Stainless Steel)
- Fiber laser cut from `2.0 mm` 304 stainless steel sheet (`SendCutSend` or local laser shop), tumble-deburr. Verify `56.4 × 56.4 mm` central cutout slides freely over `SUTUN-001` `56.0 × 56.0 mm` retention neck.

---

## 6. Socket Mounting Pressure Calculation (AM5 & LGA1851)

Both sockets require controlled, uniform clamping force via **4× spring-loaded thumbscrews** to compress thermal interface material (TIM) without warping the PCB or exceeding socket load limits:

| Parameter | **AMD AM5 (`SUTUN-003`)** | **Intel LGA1851 / LGA1700 (`SUTUN-004`)** |
|---|---|---|
| **Hole Pattern (`spec/params.yaml`)** | **`90.0 × 54.0 mm`** | **`78.0 × 78.0 mm`** |
| **Bracket Hole Dia / Fastener** | `Ø4.2 mm` / **`#6-32 UNC`** spring thumbscrew (into integrated AM5 SAM backplate) | `Ø4.5 mm` / **`M4 × 0.7`** spring thumbscrew + insulated rear backplate |
| **Target Total Clamping Force** | **`300–450 N`** (AMD AM5 Thermal Mechanical Guide) | **`350–500 N`** (Intel LGA1851 Thermal Mechanical Guide) |
| **Target Force per Screw (4×)** | **`75–112.5 N`** (design nominal: **`95 N`** → **`380 N` total**) | **`87.5–125 N`** (design nominal: **`105 N`** → **`420 N` total**) |
| **Compression Spring Spec (302SS)** | `OD 9.0 mm`, `wire Ø1.4 mm`, `L_free = 16.0 mm`, **`k = 19.0 N/mm`** | `OD 9.0 mm`, `wire Ø1.4 mm`, `L_free = 16.0 mm`, **`k = 19.0 N/mm`** |
| **Working Deflection (`δ = F / k`)** | `δ = 5.0 mm` (compressed to `11.0 mm` hard stop) → **`380 N`** | `δ = 5.5 mm` (compressed to `10.5 mm` hard stop) → **`420 N`** |
| **Nominal IHS Contact Pressure** | `380 N / (37.5 × 37.5 mm²) = 0.270 MPa` (`39.2 PSI`) | `420 N / (37.5 × 45.0 mm²) = 0.249 MPa` (`36.1 PSI`) |

*Assembly note:* Tighten the 4 spring-loaded thumbscrews in an **X-pattern** (`1/2` turn increments) until the integrated shoulder screws bottom out gently on the standoffs — guaranteeing repeatable clamping force without over-torquing.

---

## 7. Bill of Materials (BOM) & Wetted-Material Audit

| Item | Part Number / Spec | Qty | Material | Wetted? | Notes |
|---|---|---:|---|---|---|
| 1 | `SRN-S1-SUTUN-001` Copper Base | 1 | C11000 Copper (opt. Ni plated) | **Yes** | CNC + slitting saw + lapped `0.02 mm` |
| 2 | `SRN-S1-SUTUN-002` Top Housing | 1 | Black POM-C (alt: Cast PMMA) | **Yes** | 3-axis CNC + G1/4 thread mill |
| 3 | `SRN-S1-SUTUN-003` AM5 Bracket | 1 | 304 Stainless Steel (`2.0 mm`) | No | Laser-cut (`90.0 × 54.0 mm`) |
| 4 | `SRN-S1-SUTUN-004` LGA1851 Bracket | 1 | 304 Stainless Steel (`2.0 mm`) | No | Laser-cut (`78.0 × 78.0 mm`) |
| 5 | Static Perimeter O-Ring (`Ø2.0 × 178 mm` cord / `Ø56.7 × 2.0` ID) | 1 | EPDM 70A (alt: FKM 70A) | **Yes** | `25%` squeeze in `2.6 × 1.5 mm` groove |
| 6 | Block Assembly Screws (`ISO 4762 M3 × 16 mm`) | 4 | A2 / 304 Stainless Steel | No | Torque to `0.6–0.8 N·m` in cross pattern |
| 7 | Compression Springs (`Ø9 × 16 mm`, `k = 19 N/mm`) | 4 | 302 Stainless Steel | No | Shared across AM5 & LGA1851 |
| 8 | Socket Mounting Screws (`#6-32 UNC` AM5 / `M4` LGA1851) + Nylon Washers | 4 | 304 Stainless Steel + PA66 | No | Shoulder-stop spring thumbscrews |
| 9 | G1/4 Rotary 90° Fittings (`ENV-09b`, e.g. Alphacool Eiszapfen `17230`) | 2 | Nickel-plated Brass + EPDM | **Yes** | Swiveled `+Y` (inlet) / `-Y` (outlet) |

**Wetted-Material Verdict:** Copper, POM-C/PMMA, Nickel-plated Brass, EPDM — **100% galvanic-safe, ZERO aluminium**.
