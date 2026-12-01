# SARNIÇ S1 (`SRN-S1`) — System Requirements Specification

**Project:** SARNIÇ S1 — Open-source sheet-metal Mini-ITX workstation case with a custom liquid loop  
**Code:** `SRN-S1`  
**Revision:** `0.1.0`  
**Date:** 2026-12-01  
**Master CAD:** Siemens NX 2206 (units: `mm`)  
**Parameter Source of Truth:** [`spec/params.yaml`](params.yaml)

---

## 1. Purpose & Target Use

SARNIÇ S1 is an open-source, vertical, sheet-metal Mini-ITX workstation chassis with an integrated custom liquid-cooling loop, inspired by the chamfered two-end-plate / two-U-shell / central-spine architecture of [solayuta/GP44-Case](https://github.com/solayuta/GP44-Case).

Target workload:
- Compact desktop workstation running **Siemens NX** and **SolidWorks** (x86-64, Windows).
- **≥ 32 GB RAM** (2× DIMM, e.g., 2×32 GB or higher).
- **NVIDIA GeForce RTX 50-series** GPU (5050 and above; reference design built around **RTX 5070 Founders Edition**).

---

## 2. Locked Decisions

### 2.1 Epic #1 Locked Decisions (v0)

| # | Topic | Locked Decision |
|---|---|---|
| 1 | Platform | Mini-ITX (170 × 170 mm), 2 DIMM (2×32 GB or more) |
| 2 | GPU | **RTX 5070 FE** water-cooled with a custom block, target 1-slot; PCIe 4.0 x16 riser cable. Air-cooled 5070 FE reference: 242 × 112 × 40 mm |
| 3 | PSU | SFX + SFX-L, ≤ 130 mm long (125 × 63.5 × 100 / 130 mm), slotted bracket fits both; 750–850 W |
| 4 | Cooling | **Full custom loop, CPU + GPU**, design heat load ≈ 420 W (≈ 250 W GPU + ≈ 170 W CPU) |
| 4c | Water Blocks | Both custom: CPU block **Sütun** (AM5 + LGA1851), GPU block **Kemer** (RTX 5070 FE) |
| 4e | Radiator | Commercial **280 × 30 mm**, 2× 140 × 25 mm fans |
| 4f | Pump / Reservoir | Commercial **Laing/Xylem DDC** + custom **distro plate with integrated reservoir** (**Hazne**) |
| 5 | Sheet Metal | Service tier: laser cutting + press brake + **PEM** self-clinching hardware; hems and offset bends allowed |
| 6 | Orientation | **Vertical, fixed** (reservoir, fill port, and air trap designed for one gravity direction) |
| 7 | Source CAD | **Siemens NX master**; every release exports STEP + DXF (flat patterns) + PDF drawings + BOM |

### 2.2 Lead Locked Decisions Beyond #1 (2026-12-01)

| Topic | Locked Decision |
|---|---|
| GPU Reference Geometry | Community STEP `_vendor/gpu/5070FE_REV2_BY_C4TALYST.STEP` (SolidWorks 2024 export, full card: PCB components, heatsink, shroud, fans, bracket, 12V-2x6). Replaces the physical scan of #9 for preliminary packaging; every value extracted from it MUST be marked `source: community STEP (C4TALYST), unverified` with an explicit uncertainty until #9 completes. |
| Radiator Model | **Alphacool NexXxoS ST30 Full Copper 280mm** (Art. 14197; copper fins/channels/prechambers, brass G1/4 threads, steel housing). |
| Commercial Reference Components | Reference motherboards, PSUs, DDC pump, fans, fittings, and I/O modules are selected by vendor STEP availability (tracked in `ref/vendor_sources.md`, Issue #3). |
| CAD Execution Environment | **Siemens NX 2206** running headless (`run_journal`). Journals are stored next to their parts under `cad/nx/<module>/` and must be re-runnable from a clean checkout. |

---

## 3. System Architecture (v0)

### 3.1 Module Code Names

| Code | Name | Scope |
|---|---|---|
| `TONOZ` | **Tonoz** | Sheet-metal chassis (central spine, top/bottom end plates, left/right U-shells, PSU & radiator brackets) |
| `HAZNE` | **Hazne** | Custom distro plate + integrated reservoir + DDC pump mount |
| `SUTUN` | **Sütun** | Custom CPU water block (dual-mount: AMD AM5 + Intel LGA1851) |
| `KEMER` | **Kemer** | Custom GPU water block (RTX 5070 FE, target 1-slot) |
| `ASM` | **Assembly** | Top-level and sub-level NX assemblies |
| `ENV` | **Envelopes** | Clean keep-out / reference envelopes (`ref/envelopes/`) |

### 3.2 Chamber Layout & Loop Order

- **Chamber A (Board Side):** Mini-ITX motherboard + **Sütun** CPU block; SFX/SFX-L PSU mounted beside the board along the vertical case length.
- **Chamber B (GPU / Radiator Side):** RTX 5070 FE + **Kemer** 1-slot block connected via PCIe 4.0 x16 riser; space freed by the 1-slot GPU block accommodates the **280 × 30 mm** radiator with 2× 140 × 25 mm fans intaking through the perforated side U-shell.
- **Central Spine:** Separates Chamber A and Chamber B; carries PEM 6-32 UNC standoffs for the Mini-ITX board on Chamber A side, riser routing + GPU support on Chamber B side, and mounts **Hazne** on its front edge.
- **Loop Order:** `Reservoir (Hazne) → DDC Pump → Kemer (GPU) → Sütun (CPU) → Radiator (ST30 280) → Reservoir (Hazne)`. Most routing is internal to **Hazne** (target 2–4 flexible EPDM hoses total).

---

## 4. Functional Requirements

### 4.1 Thermal & Hydraulic
- **FR-TH-01:** Dissipate **420 W** continuous combined heat load (250 W GPU + 170 W CPU) while maintaining coolant-to-ambient ΔT ≤ **10 °C** at nominal workstation fan speeds.
- **FR-TH-02:** Maintain loop volumetric flow rate ≥ **1.9 L/min** (0.5 GPM) across the full loop (DDC pump operating point to be verified in #5).
- **FR-TH-03:** **Hazne** shall provide an integrated air trap at the top of the vertical loop, a top-accessible fill port (G1/4 BSPP), and a bottom-accessible drain port (G1/4 BSPP) suitable for the fixed vertical orientation.
- **FR-TH-04:** Side U-shells shall provide laser-cut ventilation perforations aligned with the 280 mm radiator intake and PSU fan intake, respecting minimum hole diameter and web width rules in `spec/params.yaml`.

### 4.2 Mechanical & Packaging
- **FR-ME-01:** Support standard **Mini-ITX** (170 × 170 mm) motherboards with all four ATX/ITX mounting holes (`C`, `F`, `H`, `J`) and full rear I/O aperture (158.75 × 44.45 mm).
- **FR-ME-02:** Support both **SFX** (100 mm) and **SFX-L** (130 mm) PSUs via a slotted mounting bracket, with an internal AC extension routed to a rear/bottom panel-mount **IEC 60320 C14** inlet.
- **FR-ME-03:** Maintain ≥ **2.0 mm** nominal clearance between all rigid non-mating parts (verified by NX interference checks against `ref/envelopes/`).
- **FR-ME-04:** Provide ≥ **35.0 mm** straight clearance at the GPU **12V-2x6** power connector before any cable bend (per ATX 3.1 / PCI-SIG CEM safety guidance).
- **FR-ME-05:** Support both **AMD AM5** (90 × 54 mm) and **Intel LGA1851** (78 × 78 mm) sockets on **Sütun** without modifying the cold plate.

### 4.3 Serviceability & Assembly
- **FR-SV-01:** Both side U-shells shall be removable with standard **ISO 7380 M3** button-head screws without draining the liquid loop.
- **FR-SV-02:** All custom parts shall be dimensionally driven by `spec/params.yaml`; zero hard-coded magic numbers in NX journals.

---

## 5. Manufacturing & Material Constraints

### 5.1 Sheet Metal (`TONOZ`)
- **Process:** Service-tier CNC laser cutting + CNC press brake bending + PEM self-clinching fastener insertion (reference service baseline: SendCutSend 5052-H32 guidelines; compatible with OshCut / PCBWay / JLCPCB / local laser-brake shops).
- **Material:** **AL5052-H32** (default, 1.5 mm primary structure / 1.2 mm secondary panels); **SGCC** galvanized steel (1.2 mm) as drop-in material alternative.
- **Fasteners:** PEM self-clinching hardware rated for aluminium (`CLA`/`CLS` nuts, `SOA`/`SO` 6-32 UNC motherboard standoffs, `FHA` studs) + **ISO 7380 M3** stainless button-head screws.
- **DFM:** All bends use uniform tooling inside radius, K-factor, minimum flange length, hole-to-bend die-line clearance, and bend reliefs defined in `spec/params.yaml`.

### 5.2 Liquid Loop Wetted Materials (`HAZNE`, `SUTUN`, `KEMER`)
- **Allowed wetted materials ONLY:** Copper (C11000 / Cu-ETP), Brass (C36000 / CuZn39Pb3), Electroless/Electroplated Nickel, Cast PMMA (acrylic), POM (acetal / Delrin), EPDM / FKM (Viton) O-rings and tubing.
- **STRICT PROHIBITION:** **Zero aluminium** in any wetted surface (prevents galvanic corrosion with the copper radiator and copper cold plates).
- **Threads:** All liquid ports use **G1/4 BSPP** (ISO 228-1 parallel pipe thread) with flat O-ring sealing faces.

---

## 6. Out of Scope (v0)

- Horizontal / invertible orientation support (orientation is fixed vertical).
- Air-cooled GPU configuration (case is packaged around a 1-slot water-cooled RTX 5070 FE; air-cooled 5070 FE is tracked only as a reference envelope).
- Custom PCB / electronics design (front I/O uses off-the-shelf power switch and USB-C panel-mount harness).
- Hard-line (PETG/PMMA/brass) tubing (v0 targets short flexible EPDM tubing + internal distro routing).
- Tool-less stamped/deep-drawn sheet-metal tooling (all sheet parts must be manufacturable via laser + press brake).
- 2.5" / 3.5" SATA drive cages (storage is motherboard-mounted M.2 NVMe).

---

## 7. Open Questions

| ID | Question | Tracking Issue |
|---|---|---|
| OQ-1 | Exact target outer envelope (`width × depth × height`, target volume in liters) and Chamber A / B split | `#4` |
| OQ-2 | Exact Alphacool ST30 280mm core dimensions and G1/4 port center-to-center spacing (to be measured from vendor STEP) | `#3` |
| OQ-3 | Exact PCIe x16 slot datum and rear I/O Z-offset verified against chosen Mini-ITX reference STEP | `#3` |
| OQ-4 | DDC pump operating point, component ΔP breakdown, and fan P-Q curve verification at 420 W | `#5` |
| OQ-5 | Physical RTX 5070 FE PCB component heights, die location, and mounting hole coordinates (replacing unverified C4TALYST community STEP) | `#9` |
| OQ-6 | Exact IEC 60320 C14 panel-mount inlet part number and front I/O switch/USB-C module cutouts | `#11` |
| OQ-7 | Final hose size selection (`13/10 mm` vs `16/10 mm` EPDM) based on #4 routing clearance and #5 ΔP | `#4`, `#5` |
