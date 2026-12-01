# SARNIÇ S1 (`SRN-S1`) — Tonoz Sheet Metal Chassis & Assembly Guide (`#6`)

> **Module:** `TONOZ` (`SRN-S1-TONOZ-001` … `SRN-S1-TONOZ-008`)  
> **Native CAD (Siemens NX 2206 Sheet Metal):** [`cad/nx/tonoz/build_tonoz.py`](../cad/nx/tonoz/build_tonoz.py) → `.prt` + AP242 `.stp`  
> **Flat-Pattern DXFs (`CONTOUR` / `HOLES` / `BEND_LINES` / `ETCH`):** [`release/dxf/`](../release/dxf/)  
> **Verification:** **8/8** NX Sheet Metal `body_ok` & flat-unfold PASS · **0 Hard clashes** across 28 Tonoz-vs-Tonoz + 88 Tonoz-vs-Envelope B-rep checks · **68.71% OAR** on Side B radiator intake (**≥ 60%** binding `#5` rule).

---

## 1. Chassis Overview & Flat Patterns

### Assembly Views (Closed, Rear/Chamber A, Cutaway w/ Envelopes, Exploded)
![Tonoz Sheet Metal Chassis Assembly](img/tonoz_assembly.png)

### Flat Patterns of All 8 Parts (`AL5052-H32`, `t = 1.5 mm`, `R_in = 1.5 mm`, `K = 0.42`)
![Tonoz Sheet Metal Flat Patterns](img/tonoz_flat_patterns.png)

---

## 2. Sheet Metal Bill of Materials (BOM) & Bend Table

- **Primary Material:** **AL5052-H32** (`ρ = 2.68 g/cm³`, **NO 6061** for bent parts); **Alternative:** `SGCC` galvanized steel (`t = 1.2–1.5 mm`).
- **Press-Brake Tooling & Bend Allowance (`spec/params.yaml → sheet.bend`):**
  - Thickness `t = 1.50 mm` · Inside bend radius `R_in = 1.50 mm` (`1×t`) · Neutral K-factor `K = 0.42`
  - V-die opening `12.0 mm` · Min flange `8.0 mm` (all Tonoz flanges `≥ 12.0 mm`) · Min hole-to-bend `7.5 mm` (all holes `≥ 7.8 mm`) · Bend relief `1.5 × 3.0 mm`
  - 90° Outside Setback `OSSB = R_in + t = 3.000 mm` · 90° Bend Allowance `BA_90 = (π/2)(1.5 + 0.42 × 1.5) = 3.346 mm` · 90° Bend Deduction `BD_90 = 2.654 mm`

| Part ID | Part Name | Qty | Material | Thick (mm) | Flat Blank (mm × mm) | Bends | Bend Spec | Mass (g) | Flat Pattern DXF |
|---|---|---:|---|---:|---:|---:|---|---:|---|
| `SRN-S1-TONOZ-001` | Spine (central structural web) | 1 | AL5052-H32 | 1.5 | `343.60 × 250.29` | 3 (2 lines) | 90°, `R1.5`, `K=0.42` (top + split bottom 12 mm flanges) | 330.7 | [`SRN-S1-TONOZ-001.dxf`](../release/dxf/SRN-S1-TONOZ-001.dxf) |
| `SRN-S1-TONOZ-002` | Front End Plate (GP44 chamfered) | 1 | AL5052-H32 | 1.5 | `235.00 × 183.50` | 0 | Flat laser-cut (`15 mm × 45°` corners) | 153.6 | [`SRN-S1-TONOZ-002.dxf`](../release/dxf/SRN-S1-TONOZ-002.dxf) |
| `SRN-S1-TONOZ-003` | Rear End Plate (GP44 chamfered) | 1 | AL5052-H32 | 1.5 | `235.00 × 183.50` | 0 | Flat laser-cut (`15 mm × 45°` corners) | 131.1 | [`SRN-S1-TONOZ-003.dxf`](../release/dxf/SRN-S1-TONOZ-003.dxf) |
| `SRN-S1-TONOZ-004` | Shell A (Top + Side A U-shell) | 1 | AL5052-H32 | 1.5 | `423.49 × 376.00` | 2 | 2× 90° UP, `R1.5`, `K=0.42` (`12 mm` bottom return flange) | 517.1 | [`SRN-S1-TONOZ-004.dxf`](../release/dxf/SRN-S1-TONOZ-004.dxf) |
| `SRN-S1-TONOZ-005` | Shell B (Bottom + Side B U-shell) | 1 | AL5052-H32 | 1.5 | `423.49 × 376.00` | 2 | 2× 90° UP, `R1.5`, `K=0.42` (`12 mm` top return flange) | 529.6 | [`SRN-S1-TONOZ-005.dxf`](../release/dxf/SRN-S1-TONOZ-005.dxf) |
| `SRN-S1-TONOZ-006` | PSU Bracket (SFX / SFX-L slotted) | 1 | AL5052-H32 | 1.5 | `125.00 × 84.65` | 1 | 90°, `R1.5`, `K=0.42` | 26.9 | [`SRN-S1-TONOZ-006.dxf`](../release/dxf/SRN-S1-TONOZ-006.dxf) |
| `SRN-S1-TONOZ-007` | 280 mm Radiator / Fan Rail Bracket | 1 | AL5052-H32 | 1.5 | `291.00 × 198.49` | 2 | 2× 90°, `R1.5`, `K=0.42` (`12 mm` top & bottom flanges) | 131.0 | [`SRN-S1-TONOZ-007.dxf`](../release/dxf/SRN-S1-TONOZ-007.dxf) |
| `SRN-S1-TONOZ-008` | Riser Clamp + 2.5" SSD + Ground Lug | 1 | AL5052-H32 | 1.5 | `254.00 × 41.35` | 1 | 90°, `R1.5`, `K=0.42` (`12 mm` cable/ground flange) | 24.7 | [`SRN-S1-TONOZ-008.dxf`](../release/dxf/SRN-S1-TONOZ-008.dxf) |
| **TOTAL** | **Complete Tonoz Sheet Metal Chassis** | **8** | **AL5052-H32** | **1.5** | — | **11** | — | **1,844.8 g** (`1.84 kg`) | 8 layered DXFs |

> **DXF Layer Convention:** Every DXF in `release/dxf/` uses `CONTOUR` (white, outer laser profile), `HOLES` (cyan, interior cutouts/vents/holes), `BEND_LINES` (red dashed, press-brake bend centerlines), and `ETCH` (green, part ID, blank dims, and bend direction/radius/K callouts).

---

## 3. PEM Self-Clinching Hardware & Fastener BOM

| Hardware Part | Type / Spec | Hole Ø (mm) | Installed On | Qty | Function |
|---|---|---:|---|---:|---|
| **PEM `SOA-632-8`** | Al thru-threaded standoff `#6-32 × 6.35 mm` | `5.41 +0.08/-0` | `TONOZ-001` Spine (web) | 4 | Intel Mini-ITX v2.0 `C/F/H/J` motherboard mounting |
| **PEM `CLA-M3-1`** | Al self-clinching nut `M3×0.5` | `4.22 +0.08/-0` | `TONOZ-001` (16), `TONOZ-003` (1), `TONOZ-004` (4), `TONOZ-005` (12), `TONOZ-008` (1) | 34 | Chassis panels, PSU bracket, riser clamp, rad bracket, feet, GPU tab, grounding lug |
| **ISO 7380-1 `M3 × 6`** | Button-head socket screw (stainless / black oxide) | `3.40` clr | Chassis exterior & internal brackets | 36 | Panels to U-shells/Spine, PSU bracket, riser clamp, SSD, C14 inlet |
| **ISO 7380-1 `M3 × 30`** | Button-head socket screw | `4.5 × 5.5` slot | `TONOZ-007` → `ENV-07` → `ENV-06` | 8 | Mounts 2× 140×25 mm fans + ST30 280 radiator (max 5 mm thread into rad) |
| **ANSI `#6-32 × 6`** | Pan/button-head screw | `3.9 × 8.0` slot | `TONOZ-006` → PSU, `TONOZ-001` → ITX, `TONOZ-003` → GPU | 9 | 4× SFX/SFX-L PSU, 4× Mini-ITX board, 1× GPU PCIe bracket |
| **M3 × 1.6 mm Al Spacer** | Unpainted conductive washer/spacer | `3.40` ID | Between `TONOZ-001` Spine & `TONOZ-008` | 4 | Clears Spine bottom `R1.5` bend fillet while maintaining bare-metal earth |

---

## 4. Perforation Open-Area Ratio (OAR) & DFM Summary

All vent fields use laser-cut rectangular slots with **`2.0 mm` minimum web** (`1.33×t`, exceeding SendCutSend's `1.5 mm` minimum) and **`≥ 5.6 mm` slot width** (`3.73×t`).

| Vent Field | Part | Window (`mm × mm`) | Grid & Slot (`mm`) | Web (`mm`) | Open Area (`cm²`) | Window OAR | Pattern OAR | Requirement (`#5`) | Verdict |
|---|---|---:|---|---:|---:|---:|---:|---|---|
| **Side B Radiator Intake** | `TONOZ-005` | `280.0 × 140.0` | `37 × 5` (`5.6 × 26.0`) | `2.0` | **269.36** | **68.71%** | **69.91%** | **≥ 60.0% (Binding)** | **PASS** (+8.7 pp) |
| **Top Exhaust — Ch B Plenum** | `TONOZ-004` | `84.0 × 300.0` | `3 × 39` (`26.0 × 5.6`) | `2.0` | **170.35** | **67.60%** | **70.57%** | ≥ 60.0% & `>120 cm²` | **PASS** |
| **Top Exhaust — PSU** | `TONOZ-004` | `56.0 × 118.0` | `2 × 15` (`26.0 × 5.8`) | `2.0` | **45.24** | **68.46%** | **72.85%** | ≥ 60.0% | **PASS** |
| **Side A PSU Intake** | `TONOZ-004` | `111.0 × 115.0` | `14 × 4` (`5.8 × 26.5`) | `2.0` | **86.07** | **67.43%** | **71.69%** | ≥ 60.0% | **PASS** |

- **Combined Top Exhaust Open Area:** `170.35 + 45.24 = 215.59 cm²` (`1.80×` the `120 cm²` design target in `docs/layout.md`).
- **Fan-to-Panel Standoff:** `5.68 mm` between `ENV-07` 140 mm fan intake face (`X = -100.07`) and `TONOZ-005` Side B inner face (`X = -105.75`) — exceeds the `≥ 5.0 mm` thermal/acoustic standoff rule from `#5`.

---

## 5. Interference & Clearance Verification (OCP Exact B-Rep)

Verified via [`cad/nx/tonoz/verify_and_render.py`](../cad/nx/tonoz/verify_and_render.py) against all 8 native NX AP242 `.stp` bodies and all 11 placed `ref/envelopes/ENV-*.stp` components:

- **Tonoz vs Tonoz (28 pairs):** **0 Hard clashes** (4 expected 0.0 mm face-to-face mating touches: Front/Rear plates ↔ Shell A/Shell B).
- **Tonoz vs Envelopes (88 pairs):** **0 Hard clashes** (4 expected 0.0 mm panel-mount mating touches: Rear I/O, GPU bracket, C14 flange, PV6 bezel).

| Envelope Component | Closest Tonoz Part | Status | Min Clearance (mm) | Notes |
|---|---|---|---:|---|
| `ENV-01_BOARD` (Mini-ITX) | `TONOZ-003` Rear Plate | `TOUCH` | `0.00` | Rear I/O shield snaps into `158.75 × 44.45 mm` aperture; `6.35 mm` off Spine via `SOA-632-8` |
| `ENV-03_SFX_L_PSU` | `TONOZ-006` PSU Bracket | `CLEAR` | `0.20` | `6.50 mm` intake gap to Shell A; `4.00 mm` to Spine |
| `ENV-04_GPU_KEMER` | `TONOZ-003` Rear Plate | `TOUCH` | `0.00` | 1-slot bracket seats on Rear Plate cutout; `4.00 mm` to Spine |
| `ENV-06_RAD_ST30` | `TONOZ-003` Rear Plate | `CLEAR` | `4.00` | `20.0 mm` exhaust plenum to Kemer; `30.0 mm` core |
| `ENV-07_FAN_REAR` / `FRONT` | `TONOZ-007` Rad Bracket | `CLEAR` | `0.20` | `5.68 mm` intake standoff to Shell B Side B |
| `ENV-08_DDC_PUMP` | `TONOZ-001` Spine | `CLEAR` | `5.25` | Flooded mount directly on Hazne rear face (`Y = 344`) |
| `ENV-10_C14_INLET` | `TONOZ-003` Rear Plate | `TOUCH` | `0.00` | Seated on Rear Plate outer face (`Y = -1.5`), `28 × 20 mm` cutout |
| `ENV-11a_SWITCH` (PV6) | `TONOZ-002` Front Plate | `TOUCH` | `0.00` | Seated on Front Plate outer face (`Y = 377.5`), `Ø16.0 mm` hole |
| `ENV-11b_USBC` | `TONOZ-002` Front Plate | `CLEAR` | `0.10` | `12.2 × 6.2 mm` cutout centered at `(-56, 205)` |
| `ENV-12b_DRIVE_2P5` | `TONOZ-008` Small Bracket | `CLEAR` | `0.15` | `2.00 mm` above Shell B floor; `0.30 mm` above Spine/Shell A bottom flanges |

---

## 6. Grounding / EMI Unpainted Contact Path

Per Issue `#6` safety and EMI requirements, a continuous **unpainted metal-to-metal bonding path** connects Protective Earth (PE) from the IEC C14 inlet and PSU chassis to **every** conductive Tonoz panel:

1. **Finish Masking Callout:** If parts are powder-coated or anodized, **mask Ø8.0 mm circular pads** around every PEM nut/standoff and mating M3 screw boss (or apply clear **MIL-DTL-5541 Type II Class 3** conductive chromate conversion coating on all mating flanges).
2. **Primary Earth Trunk:**
   - **IEC C14 PE terminal (`ENV-10`)** → green/yellow `18 AWG` ring-terminal earth lead bolted to **`TONOZ-008` dedicated bare-metal grounding lug (`PEM CLA-M3-1` at `X=10.35, Y=278, Z=34`)** with external-tooth star lock washer (`DIN 6798`).
   - **PSU Chassis (`ENV-03`)** → 4× `#6-32` bare-metal screws into **`TONOZ-006`** → 4× M3 screws with serrated washers into **`TONOZ-001` Spine** bare PEM `CLA-M3-1` nuts.
3. **Panel-to-Spine Continuity:**
   - `TONOZ-001` Spine → `TONOZ-004` Shell A (4× M3 screws on Spine top flange into masked pads).
   - `TONOZ-001` Spine → `TONOZ-005` Shell B (4× M3 screws on Spine bottom flanges into masked pads).
   - `TONOZ-004` Shell A ↔ `TONOZ-005` Shell B (4× top + 4× bottom M3 screws into bare PEM `CLA-M3-1` nuts on both `12 mm` return flanges).
   - `TONOZ-002` Front Plate & `TONOZ-003` Rear Plate → perimeter M3 screws with internal-tooth lock washers into Shell A, Shell B, and Hazne/Spine mounting points.
   - `TONOZ-007` Radiator Bracket → 4× M3 screws directly into `TONOZ-005` Shell B bottom PEMs.
4. **Verification:** Measure `< 0.1 Ω` DC continuity from the C14 Earth pin to every external panel (`TONOZ-002`, `003`, `004`, `005`) and internal bracket (`001`, `006`, `007`, `008`) before first power-on.

---

## 7. Step-by-Step Chassis Assembly Sequence

1. **Press-In PEM Hardware:** Install all 4× `PEM SOA-632-8` standoffs into `TONOZ-001` Spine (`+X` Chamber A side) and all 34× `PEM CLA-M3-1` nuts into `TONOZ-001`, `003`, `004`, `005`, `008` prior to assembly (after any surface finishing, or mask holes prior to coat).
2. **Build Spine Sub-Assembly (`TONOZ-001` + `006` + `008`):**
   - Attach `TONOZ-008` (Riser Clamp / SSD / Ground Lug) to Spine Chamber A via 4× M3 screws + `1.6 mm` conductive spacers; pre-route the `180 mm` PCIe 4.0 riser through the bottom arch (`Z = 20 mm`) and loosely clamp at `112 mm` pitch.
   - Mount optional 2.5" SSD (`ENV-12b`) to `TONOZ-008` SFF-8223 side holes (`76.6 mm` pitch).
   - Bolt SFX or SFX-L PSU (`ENV-02`/`03`) to `TONOZ-006` using 4× `#6-32` screws (fan facing `+X`), pre-attach modular cables (24-pin, EPS, 12V-2x6), and fasten `TONOZ-006` onto `TONOZ-001` Spine.
3. **Install Mini-ITX Motherboard (`ENV-01`) & Sütun CPU Block (`#8`):**
   - Mount Mini-ITX board onto the 4× `SOA-632-8` standoffs (`C/F/H/J`) with 4× `#6-32` screws; plug in the PCIe 4.0 riser male end.
4. **Mount Spine Sub-Assembly to Shell B (`TONOZ-005`):**
   - Attach 4× `12 mm` feet to Shell B bottom PEMs.
   - Bolt `TONOZ-001` Spine bottom flanges to `TONOZ-005` Shell B bottom using 4× `ISO 7380-1 M3 × 6` screws.
5. **Install Rear End Plate (`TONOZ-003`) & C14 Inlet (`ENV-10`):**
   - Snap in the Mini-ITX Rear I/O shield and mount the Schurter `6100-3` IEC C14 inlet (`2× M3` screws), routing its internal C13 cord up to the PSU and its PE ground lead to the `TONOZ-008` grounding lug.
   - Fasten `TONOZ-003` to Shell B.
6. **Install GPU + 1-Slot Kemer Block (`ENV-04` / `#10`):**
   - Seat GPU into the PCIe riser socket on Chamber B (`-X` side), align its single-slot bracket into the `TONOZ-003` cutout, and secure with `#6-32` screw; connect the `12V-2x6` cable (`≥ 35 mm` straight exit).
7. **Install 280 mm Radiator & Dual 140 mm Fans (`TONOZ-007` + `ENV-06` + `ENV-07`):**
   - Assemble the 2× `140 × 25 mm` fans (pushing `+X` inward) onto `TONOZ-007` and the Alphacool ST30 280 radiator using 8× `M3 × 30` screws (`≤ 5 mm` engagement into rad).
   - Lower the radiator/fan sub-assembly into Chamber B and bolt `TONOZ-007` bottom flange to `TONOZ-005` Shell B bottom (4× `M3 × 6`).
8. **Install Hazne Distro/Reservoir (`#7`) & DDC Pump (`ENV-08`):**
   - Bolt Hazne (`Y = 344`) to Spine front edge (4× `M3`) and connect all 6× `Ø13/10 mm` EPDM coolant runs (Kemer, Sütun, ST30 280 jumpers).
9. **Install Front End Plate (`TONOZ-002`) & Front I/O (`ENV-11a` / `11b`):**
   - Mount the `Ø16 mm` E-Switch PV6 vandal switch and panel USB-C module into `TONOZ-002`, route leads to motherboard headers, and fasten `TONOZ-002` to Shell B.
10. **Leak-Test, Fill & Close Shell A (`TONOZ-004`):**
    - Pressure-test loop (`0.5 bar` air for 15 min) and fill via Hazne top G1/4 fill port.
    - Lower `TONOZ-004` Shell A over Chamber A/Top, engaging the `12 mm` return flanges, and secure with 4× Spine top screws, 4× Shell B top-flange screws, 4× Shell B bottom screws, and remaining Front/Rear perimeter M3 screws.
    - Confirm `< 0.1 Ω` PE ground continuity across all panels before final power-on.
