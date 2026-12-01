# Reference Envelope Library Part 1 (ENV-01 to ENV-07) — Build & Verification Report

**Project:** SARNIÇ S1 (`SRN-S1`) · **Issue:** #3 (Phase 2, Part 1)  
**CAD Generator:** [`cad/nx/env/build_env_01_07.py`](../../cad/nx/env/build_env_01_07.py) (re-runnable via [`cad/nx/env/run_env_01_07.ps1`](../../cad/nx/env/run_env_01_07.ps1))  
**Verification & Render:** [`cad/nx/env/verify_and_render_env_01_07.py`](../../cad/nx/env/verify_and_render_env_01_07.py)  
**NX Build Engine:** Siemens NX 2206 headless (`run_journal`, AP242 STEP via `nxf.step_export`)  
**Parameter Source:** [`spec/params.yaml`](../../spec/params.yaml) (every `.prt` carries named NX master expressions)

![ENV-01 to ENV-07 Isometric Contact Sheet](img/env_01_07_overview.png)

---

## 1. Verification Table (NX 2206 + OCP AP242 Re-Read)

All 7 parts passed `nxh.feature_errors(part) == {}`, `nxh.body_ok(part, body) == True` on every solid body, and independent OCP (`BRepBndLib.AddOptimal_s`) STEP round-trip re-read with **0.000 mm** discrepancy between NX and exported AP242 STEP geometry.

| ENV | Deliverable Files | Solids | Measured Primary Body BBox (mm) | Overall Envelope BBox (mm) | Total Volume (cm³) | Vendor Reference BBox (mm) | Deviation (mm) | Status |
|---|---|---|---|---|---|---|---|---|
| **ENV-01** | `ref/envelopes/ENV-01_mini_itx_board.{prt,stp}` | 7 | `170.00 × 170.00 × 1.60` (`PCB_SUBSTRATE`) | `170.00 × 172.62 × 48.84` | 474.13 | Intel Mini-ITX v2.0 PDF: `170.00 × 170.00 × 1.60` PCB; `158.75 × 44.45` I/O | `0.00 / 0.00 / 0.00` | **PASS** |
| **ENV-02** | `ref/envelopes/ENV-02_sfx_psu.{prt,stp}` | 2 | `125.00 × 100.00 × 63.50` (`PSU_CHASSIS`) | `125.00 × 130.00 × 63.50` (incl. 30 mm cable zone) | 1019.92 | RetroBrik SFX STEP & SX700-PT PDF: `125.00 × 100.00 × 63.50` | `0.00 / 0.00 / 0.00` | **PASS** |
| **ENV-03** | `ref/envelopes/ENV-03_sfx_l_psu.{prt,stp}` | 2 | `125.00 × 130.00 × 63.50` (`PSU_CHASSIS`) | `125.00 × 160.00 × 63.50` (incl. 30 mm cable zone) | 1251.05 | SilverStone SX800-LTI PDF: `125.00 × 130.00 × 63.50` | `0.00 / 0.00 / 0.00` | **PASS** |
| **ENV-04** | `ref/envelopes/ENV-04_gpu_5070fe_kemer.{prt,stp}` | 2 | `254.79 × 126.32 × 20.32` (`GPU_KEMER_1SLOT_CARD`) | `254.79 × 145.59 × 20.32` (incl. +45° 12V-2x6) | 499.40 | NVIDIA 5070 FE (`242×112` card, `20.32` 1-slot CEM); C4TALYST STEP (`253.79×125.90` w/ bracket) | `+1.00 / +0.42 / 0.00` vs C4TALYST (exact `242×112×20.32` spec) | **PASS** |
| **ENV-05** | `ref/envelopes/ENV-05_pcie4_riser.{prt,stp}` | 3 | `122.00 × 14.00 × 15.00` (`RISER_FEMALE_SOCKET`) | `122.00 × 83.50 × 43.25` (with `R=10 mm` U-bend) | 52.87 | ADT-Link R3335W STEP (`138.08 × 87.40 × 13.57` flat; `91.0×9.2×12.0` slot) | Envelope w/ `R=10 mm` bend clearance | **PASS** |
| **ENV-06** | `ref/envelopes/ENV-06_rad_st30_280.{prt,stp}` | 1 | `144.00 × 316.00 × 30.00` (`RAD_ST30_280`) | `144.00 × 316.00 × 30.00` | 1339.70 | Alphacool ST30 280mm SKU 14197 STEP: `144.00 × 316.00 × 30.00` | `0.00 / 0.00 / 0.00` | **PASS** |
| **ENV-07** | `ref/envelopes/ENV-07_fan_140x25.{prt,stp}` | 1 | `140.00 × 140.00 × 25.00` (`FAN_140X25_FRAME`) | `140.00 × 140.00 × 25.00` | 146.43 | Alphacool Core 140mm PWM SKU 24853 STEP: `140.00 × 140.00 × 25.00` | `0.00 / 0.00 / 0.00` | **PASS** |

---

## 2. Coordinate Origin Conventions (for Phase 3 Skeleton Assembly)

Every `.prt` uses its native Datum CSYS at `(0, 0, 0)` with right-handed millimetres:

1. **`ENV-01_mini_itx_board`**:
   - **Origin `(0, 0, 0)`:** Rear I/O edge (`X = 0`), PCIe slot edge (`Y = 0`), PCB bottom face (`Z = 0`; PCB top at `Z = +1.60 mm`).
   - **Axes:** `+X` toward front edge (`0..170`), `+Y` toward DIMM/top edge (`0..170`; I/O aperture overhangs to `Y = 172.62` per Intel Mini-ITX v2.0 Fig 3), `+Z` component side.
   - **Named solids (7):** `PCB_SUBSTRATE` (4× `Ø3.96 mm` holes at C, F, H, J), `REAR_IO_SHROUD` (`X=[0,28], Y=[13.87,172.62], Z=[-2.24,42.21]`), `CPU_SOCKET_KEEPOUT` (`95×95×10 mm` centered at `(88,88)`), `DDR5_DIMM_ZONE` (`135×20×45 mm`), `PCIE_X16_SLOT` (`89×8.5×11.5 mm`), `ATX_24PIN_HEADER`, `EPS_8PIN_HEADER`.
2. **`ENV-02_sfx_psu`** and **`ENV-03_sfx_l_psu`**:
   - **Origin `(0, 0, 0)`:** Bottom-rear-left corner of the PSU body.
   - **Axes:** `+X` width (`0..125.0`), `+Y` length (`0..100.0` SFX / `0..130.0` SFX-L; rear mounting & C14 exhaust face at `Y = 0`, modular connector face at `Y = length`), `+Z` height (`0..63.5`; fan intake face at `Z = 63.5`).
   - **Named solids (2):** `PSU_CHASSIS` (4× mounting holes at `113.0 × 51.5 mm` span on `Y = 0`, C14 recess indicator on `Y = 0`, `Ø92 mm` / `Ø120 mm` fan grill recess on `Z = 63.5`), `PSU_MODULAR_CABLE_ZONE` (`30.0 mm` cable keep-out on `Y = [length, length+30]`).
3. **`ENV-04_gpu_5070fe_kemer`**:
   - **Origin `(0, 0, 0)`:** PCI-SIG CEM card frame matching [`ref/gpu/5070fe/components.csv`](../gpu/5070fe/components.csv).
   - **Axes:** `+X` card length from PCIe I/O bracket inner datum face (`0..242.0`; bracket flange to `-12.79`), `+Y` card height from PCIe gold-finger bottom (`0..112.0`; bracket tongue to `-14.32`), `+Z` normal to GPU-side PCB surface (`Z = 0`, backplate to `-5.20`, 1-slot Kemer waterblock front to `+15.12`, total `20.32 mm` = 1-slot pitch).
   - **Named solids (2):** `GPU_KEMER_1SLOT_CARD` (card body + PCIe x16 edge tab + 1-slot CEM bracket `120.02 × 18.42 mm`), `PWR_12V2X6_CABLE_KEEPOUT` (recessed `+45°` `12V-2x6` connector at `(141.15, 100.16)` + `35.0 mm` straight cable clearance).
4. **`ENV-05_pcie4_riser`**:
   - **Origin `(0, 0, 0)`:** Center of GPU-side PCIe x16 female socket bottom mounting plane.
   - **Axes:** `X` along socket length (`-61..+61` incl. mounting ears), `+Y` toward motherboard-side male plug, `+Z` upward into GPU edge connector (`0..15.0`).
   - **Named solids (3):** `RISER_FEMALE_SOCKET` (with `112 mm` M3 mounting ear holes), `RISER_RIBBON_BEND_KEEPOUT` (`62 mm` wide × `3.5 mm` thick with `R = 10.0 mm` 180° U-bend clearance below `Z = 0`), `RISER_MALE_PLUG` (`90 × 20 × 6 mm`).
5. **`ENV-06_rad_st30_280`**:
   - **Origin `(0, 0, 0)`:** Center of bottom/port face (`X = [-72, +72]`, `Y = [-158, +158]`, `Z = [0, 30]`).
   - **Axes:** `X` width (`144.0 mm`), `Y` length (`316.0 mm`; `-158..-144.5` return tank `13.5 mm`, `-144.5..+135.5` 280 mm shroud/core, `+135.5..+158` port tank `22.5 mm`), `+Z` thickness (`0..30.0 mm`).
   - **Features:** 2× G1/4 ports on `Z = 0` face at `X = ±35.0 mm` (`70.0 mm` spacing), `Y = +145.25 mm` (`Ø20 mm` seal face, `Ø13.157 mm` bore); 8× M3 fan holes on both `Z = 0` and `Z = 30` faces (`124.5 mm` pitch × `140.0 mm` fan-to-fan pitch, centered at `Y = -4.5 mm`, max depth `5.0 mm`).
6. **`ENV-07_fan_140x25`**:
   - **Origin `(0, 0, 0)`:** Center of bottom mounting face (`X = [-70, +70]`, `Y = [-70, +70]`, `Z = [0, 25]`).
   - **Features:** `140 × 140 × 25 mm` square frame, `Ø132.0 mm` central rotor through-bore, 4× `Ø4.3 mm` corner mounting holes at `124.5 × 124.5 mm` pitch.

---

## 3. Proposed `spec/params.yaml` Updates (for Lead Consolidation after #3)

Per sub-agent rules, `spec/params.yaml` was **not** modified in this branch. The following values were measured directly from the official vendor STEPs and Intel Mini-ITX Addendum v2.0 PDF and are proposed to close the `#3` TODOs:

### A. Radiator (`loop.radiator`) — Measured from `_vendor/radiator/Alphacool_14197_NexXxoS_ST30_280mm.stp`
- `loop.radiator.core_length`: **`276.0`** `mm` — fin core length `Z = [-273.0, +3.0]` inside the `280.0 mm` fan shroud (`Z = [-275.0, +5.0]`); end tanks are `13.5 mm` (return) and `22.5 mm` (port), summing to exact `316.00 mm` outer length.
- `loop.radiator.core_width`: **`138.0`** `mm` — clear fin core width between inner side rails (`142.0 mm` fin pack, `144.00 mm` outer shroud).
- `loop.radiator.port_spacing`: **`70.0`** `mm` — exact center-to-center distance between the two `Ø11.445 mm` (G1/4 minor dia) port bores (`X = 36.0` and `X = 106.0`, symmetric `±35.0 mm` about centerline, `12.75 mm` from port-tank tip).
- *Note on radiator/fan mounting pitch:* Both official Alphacool STEPs (ST30 280mm SKU 14197 and Core 140mm PWM SKU 24853) use **`125.0 mm`** fan hole spacing (`±62.5 mm`), which differs by `+0.5 mm` (`0.25 mm/side`) from `loop.fans.mounting_hole_spacing: 124.5 mm` (Noctua/industry standard). Because fan clearance holes are `Ø4.3 mm` for M3 screws (`1.3 mm` diametral clearance), both fit without interference; however, sheet-metal fan mounts in Tonoz (#6) should use `Ø4.5 mm` holes or `0.5 mm` slots to accommodate both `124.5` and `125.0 mm` fans cleanly.

### B. Motherboard (`board.io_aperture` & `board.pcie_slot`) — Measured from `_vendor/board/Intel_Mini-ITX_Addendum_v2.0.pdf`
- `board.io_aperture.y_start_from_hole_c`: **`7.52`** `mm` — Intel Mini-ITX Addendum v2.0 Fig 3 & Fig 4 (`0.296 ± 0.010 in = 7.52 ± 0.25 mm` from Mounting Hole C).
- `board.io_aperture.z_bottom_from_pcb_top`: **`-3.81`** `mm` — Intel Mini-ITX Addendum v2.0 Fig 4 specifies aperture bottom `0.088 in (2.24 mm)` below PCB bottom face; with nominal `0.062 in (1.57 mm)` PCB thickness, `-2.24 - 1.57 = -3.81 mm` (`-0.150 in`) below PCB top face (matches ATX 2.2).
- `board.pcie_slot.slot1_y_from_pcie_edge`: **`12.25`** `mm` (nominal PCIe x16 slot centerline from PCIe edge per ATX 2.2 / microATX 1.2; verify against chosen Mini-ITX board in #4).
- `board.pcie_slot.slot1_x_datum_from_rear_io`: **`45.54`** `mm` (matches PCIe x16 edge connector start `X = 45.54 mm` from I/O bracket inner face in `ref/gpu/5070fe/components.csv`).
- **Important flag for lead review (`board.mounting_holes` C vs H X-offset):** In `spec/params.yaml`, `hole_c_x = 33.02 mm` (at `Y = 6.35`, PCIe edge) and `hole_h_x = 10.16 mm` (at `Y = 163.83`, RAM edge). In **Intel Mini-ITX Addendum v2.0 Fig 3** (page 10), Datum Hole **C** (adjacent to the PCIe slot edge, `0.25 in / 6.35 mm` from the PCIe edge) is at **`0.40 in (10.16 mm)`** from the Rear I/O edge, while the opposite corner hole **H** (`6.45 in / 163.83 mm` from PCIe edge) is `0.90 in (22.86 mm)` further from Rear I/O at **`1.30 in (33.02 mm)`**. `ENV-01` was built using `spec/params.yaml` verbatim (`C=(33.02, 6.35)`, `H=(10.16, 163.83)`); recommend verifying against ATX 2.2 Fig 1 and swapping `hole_c_x` / `hole_h_x` in `spec/params.yaml` if confirmed, then re-running `run_env_01_07.ps1` (parametric rebuild takes < 60 s).
