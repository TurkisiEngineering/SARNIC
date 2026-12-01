# SARNIÇ S1 (SRN-S1) — Reference Envelopes Report: ENV-08 to ENV-13

**Issue:** Part of #3 (Phase 2 — Reference Envelope Library, Part 2)  
**Generator:** [`cad/nx/env/build_env_08_13.py`](../../cad/nx/env/build_env_08_13.py) (native Siemens NX 2206 headless NXOpen Python journal, parameterized from `spec/params.yaml`)  
**Verifier & Renderer:** [`cad/nx/env/verify_env_08_13.py`](../../cad/nx/env/verify_env_08_13.py) (OCP STEP re-read + PyVista offscreen contact sheet)  
**Overview Render:** ![ENV-08 to ENV-13 Overview](img/env_08_13_overview.png)

---

## 1. Verification Table (NX 2206 + OCP Independent STEP Check)

All 10 envelopes were built natively in Siemens NX 2206 with named master expressions, verified with `nxh.feature_errors(part) == {}`, `nxh.body_ok(part, body) == True`, exported to STEP AP242 via `nxf.step_export`, round-trip verified in NX (`max_rel <= 5.6e-14`), and independently re-read in OCP (`BRepBndLib.AddOptimal_s`, `BRepGProp.VolumeProperties_s`).

| ENV ID | Deliverables (`.prt` + `.stp`) | OCP Measured BBox (mm) | Volume (mm³) | Vendor Reference & BBox (mm) | Deviation vs Vendor Ref | Status |
|---|---|---|---|---|---|---|
| **ENV-08** | `ref/envelopes/ENV-08_ddc_pump.{prt,stp}` | `62.00 × 62.00 × 38.00` (1 solid) | `137,006.93` | Alphacool ES Laing DDC310 STEP (`62.10 × 62.00 × 28.10` bare motor) + DDC 4.2 PWM PDF (`62 × 62 × 38` motor w/ heatsink/feet) | `X: -0.10`, `Y: 0.00`, `Z: 0.00` vs DDC 4.2 worst-case (`+9.90` conservative over bare DDC310) | **PASS** |
| **ENV-09a** | `ref/envelopes/ENV-09a_g14_straight.{prt,stp}` | `22.10 × 22.10 × 27.00` (1 solid) | `8,473.27` | Alphacool Eiszapfen 16/10 G1/4 Straight STEP `17232` (`22.10 × 22.10 × 27.00`); 13/10 PDF `17228` (`Ø20 × 27`) | `0.00 × 0.00 × 0.00` vs `17232` (`+2.10` OD conservative over 13/10 `17228`) | **PASS** |
| **ENV-09b** | `ref/envelopes/ENV-09b_g14_rotary90.{prt,stp}` | `35.50 × 22.00 × 40.00` (1 solid) | `19,748.35` | Alphacool Eiszapfen 16/10 90° Rotary STEP `17236` (`35.50 × 22.01 × 35.00` incl. 5 mm thread); 13/10 `17230` (`35.50 × 20.00 × 35.00`) | `X: 0.00`, `Y: -0.01`, `Z: +5.00` (conservative `35.0 mm` above `Z=0` + `5.0 mm` thread below `Z=0`) | **PASS** |
| **ENV-09c** | `ref/envelopes/ENV-09c_g14_plug.{prt,stp}` | `18.00 × 18.00 × 9.50` (1 solid) | `1,824.90` | Alphacool HF G1/4 Seal Plug STEP `17198` (`18.00 × 18.00 × 9.50`, `4.5 mm` head + `5.0 mm` thread) | `0.00 × 0.00 × 0.00` vs `17198` STEP | **PASS** |
| **ENV-10** | `ref/envelopes/ENV-10_iec_c14_inlet.{prt,stp}` | `48.00 × 23.00 × 52.50` (1 solid) | `31,288.03` | Schurter `6100-3` PDF p.3 (flange `48 × 23 × 2.5`, body `27.5 × 19.5 × 23.5` QC) + Schurter `4781`/`4782` C13 (`28.7 × 21.0` rear keep-out) | `0.00` on flange & body; `+26.5 mm` rear wire-bend keep-out behind QC terminals (`Z=-50.0`) | **PASS** |
| **ENV-11a** | `ref/envelopes/ENV-11a_vandal_switch_16mm.{prt,stp}` | `20.00 × 20.00 × 38.00` (1 solid) | `7,280.64` | E-Switch `PV6` 16 mm PDF p.2–3 (`Ø18.0` bezel, `1.5 mm` flat head, `M16×1.0` barrel `16.5 mm`, `20.0 mm` w/ tabs) | `+0.50 mm` bezel margin (`+2.0`), `Ø20` nut ring, `+16.0 mm` wire-bend keep-out (`Z=-36.0`) | **PASS** |
| **ENV-11b** | `ref/envelopes/ENV-11b_panel_usbc.{prt,stp}` | `16.00 × 10.00 × 29.00` (1 solid) | `4,376.00` | KiCad Amphenol `12401610E4-2A` USB-C STEP (`9.20 × 10.50 × 4.18` bare receptacle) | Panel cutout `12.0 × 6.0` + rear bulkhead/strain-relief keep-out `16.0 × 10.0 × 28.0` | **PASS** |
| **ENV-12a** | `ref/envelopes/ENV-12a_m2_2280.{prt,stp}` | `22.00 × 80.00 × 3.80` (1 solid) | `6,669.72` | Kingston `KC3000` M.2 2280 PDF (`22.0 × 80.0 × 2.21–3.50`) + PCI-SIG M.2 double-sided max (`3.80 mm`) | `X: 0.00`, `Y: 0.00`, `Z: +0.30` conservative over KC3000 4TB (`0.00` vs PCI-SIG max) | **PASS** |
| **ENV-12b** | `ref/envelopes/ENV-12b_drive_2p5.{prt,stp}` | `69.85 × 100.00 × 7.00` (1 solid) | `48,728.94` | Kingston `A400` & `DC600M` 2.5" 7 mm PDF (`69.9 × 100.0 × 7.0`) + SFF-8223 (`69.85 × 100.0 × 7.0`, M3 pattern) | `X: -0.05` (exact SFF-8223 `69.85`), `Y: 0.00`, `Z: 0.00` | **PASS** |
| **ENV-13** | `ref/envelopes/ENV-13_ddr5_dimm.{prt,stp}` | `133.35 × 7.50 × 44.00` (1 solid) | `43,155.39` | Kingston `ValueRAM` (`133.35 × 31.25`), `FURY Beast` (`34.9 × 6.62`), `FURY Renegade` (`39.2 × 8.2`, RGB `44.0`) | `X: 0.00`, `Z: 0.00` vs 44 mm tall RGB & 31.25 mm JEDEC step; `Y: -0.70` vs Renegade `8.2 mm` (see §3) | **PASS** |

---

## 2. Coordinate Origin Conventions (for Phase 3 Skeleton Assembly)

Every part has its Datum CSYS at `(0, 0, 0)` aligned with its primary mechanical mating interface:

| ENV ID | Origin `(0, 0, 0)` | Axis Orientation & Key Features |
|---|---|---|
| **ENV-08** (`ENV-08_ddc_pump`) | XY center of **mounting flange / O-ring mating face** (`Z=0`) | `X ∈ [-31, +31]`, `Y ∈ [-31, +31]`, motor housing `Z ∈ [0, +38]`. `Ø46 × 4 mm` O-ring/impeller seat recess on `Z=0` face (`Z ∈ [0, +4]`). 4× `Ø4.5 mm` M4 through holes at `(±25.0, ±25.0)`. |
| **ENV-09a** (`ENV-09a_g14_straight`) | XY center of **G1/4 O-ring sealing face** (`Z=0`) | `Z ∈ [-5.0, 0]` = G1/4 male thread (`Ø13.157`). `Z ∈ [0, +22.0]` = compression body (`Ø22.1` collar). |
| **ENV-09b** (`ENV-09b_g14_rotary90`) | XY center of **G1/4 O-ring sealing face** (`Z=0`) | `Z ∈ [-5.0, 0]` = G1/4 male thread (`Ø13.157`). `Z ∈ [0, +35.0]` = vertical rotary tower (`Ø22.0`). 90° outlet points along **`+X`** with axis at `Z=+24.0`, extending to `X=+24.5` (`X ∈ [-11.0, +24.5]`, total reach `35.5 mm`). |
| **ENV-09c** (`ENV-09c_g14_plug`) | XY center of **G1/4 O-ring sealing face** (`Z=0`) | `Z ∈ [-5.0, 0]` = G1/4 male thread (`Ø13.157`). `Z ∈ [0, +4.5]` = low-profile plug head (`Ø18.0`). |
| **ENV-10** (`ENV-10_iec_c14_inlet`) | XY center of **panel front mounting face** (`Z=0`) | `Z ∈ [0, +2.5]` = `48 × 23 mm` flange with 2× `Ø3.4 mm` holes at `X = ±20.0, Y = 0`. `Z ∈ [-23.5, 0]` = `27.5 × 19.5 mm` inlet body (fits `28.0 × 20.0` front cutout). `Z ∈ [-50.0, -23.5]` = `28.7 × 21.0 mm` rear C13 / wire-bend keep-out. |
| **ENV-11a** (`ENV-11a_vandal_switch_16mm`) | XY center of **panel front mounting face** (`Z=0`) | `Z ∈ [0, +2.0]` = `Ø18.0 mm` bezel. `Z ∈ [-16.5, 0]` = `Ø16.0 mm` M16×1.0 barrel. `Z ∈ [-7.0, -3.0]` = `Ø20.0 mm` locknut envelope. `Z ∈ [-36.0, -16.5]` = `Ø14.0 mm` rear terminal & wire-lead keep-out. |
| **ENV-11b** (`ENV-11b_panel_usbc`) | XY center of **panel front face** (`Z=0`) | `Z ∈ [-2.0, +1.0]` = `12.0 × 6.0 mm` front bezel & panel cutout zone. `Z ∈ [-28.0, -2.0]` = `16.0 × 10.0 mm` rear bulkhead housing & strain-relief keep-out. |
| **ENV-12a** (`ENV-12a_m2_2280`) | X centered, `Y=0` at **M.2 edge-connector edge**, `Z=0` at **bottom face** | `X ∈ [-11.0, +11.0]`, `Y ∈ [0, +80.0]`, `Z ∈ [0, +3.8]`. Rear semicircular standoff mounting notch (`Ø3.5 mm`) centered at `(0, 80.0)`. |
| **ENV-12b** (`ENV-12b_drive_2p5`) | Bottom-front-left corner (`Y=0` at **SATA connector end**) | `X ∈ [0, 69.85]`, `Y ∈ [0, 100.0]`, `Z ∈ [0, 7.0]`. 4× bottom M3 blind holes (`Ø3.0 × 3.0`) at `X = {4.07, 65.79}`, `Y = {14.0, 90.6}`. 4× side M3 blind holes on `X=0` and `X=69.85` at `Z=3.0`, `Y = {14.0, 90.6}`. |
| **ENV-13** (`ENV-13_ddr5_dimm`) | XY centered, `Z=0` at **bottom of gold contact fingers** | `X ∈ [-66.675, +66.675]`, `Y ∈ [-3.75, +3.75]`, `Z ∈ [0, +44.0]`. Geometric step at `Z=31.25 mm` (`7.5 mm` below, `7.0 mm` above) + named Datum Plane `JEDEC_31p25mm` at `Z=31.25 mm`. |

---

## 3. Proposed `spec/params.yaml` Updates (for Lead Consolidation)

Per PR workflow rules, `spec/params.yaml` was **not** modified on this branch. Below are the exact vendor-verified values recommended for consolidation after E1 & E2 merge:

1. **Resolve `#11` TODOs under `psu.iec_c14_inlet`** (from official `Schurter_6100-3_C14_screw_inlet_datasheet.pdf`, p. 3):
   - `psu.iec_c14_inlet.cutout_width`: `28.0` mm (`+0.2/-0` front-mount; `28.5 +0.2/-0` if rear-mounted; max corner R3.0)
   - `psu.iec_c14_inlet.cutout_height`: `20.0` mm (`+0.2/-0` front-mount; `21.0 +0.2/-0` if rear-mounted; max corner R3.0)
   - Recommended new keys: `flange_width: 48.0`, `flange_height: 23.0`, `flange_thickness: 2.5`, `rear_body_depth: 23.5` (quick-connect `E=23.5 mm`, solder `E=20.5 mm`), `rear_keepout_depth: 50.0` mm.

2. **Clarify `loop.pump` heights** (from `Alphacool_13991_Laing_DDC310.stp` & `Alphacool_13996_Laing_DDC_4.2_PWM_datasheet.pdf`):
   - Keep `loop.pump.body_height: 38.0` mm as worst-case DDC 4.2 PWM / heatsink envelope (note: bare DDC310 motor STEP measures `28.10 mm` total height, `62.10 × 62.00 mm` footprint; 4× M4 bolt pattern confirmed exact `50.0 × 50.0 mm`).
   - Recommended new keys: `oring_seat_dia: 46.0` mm, `mounting_hole_clearance_dia: 4.5` mm.

3. **Add `loop.fittings` envelope dimensions** (from Alphacool Eiszapfen `17232`/`17236`/`17198` STEPs):
   - `straight_od: 22.1` mm (`16/10` worst-case; `20.0` mm for `13/10`), `straight_height_above_seat: 22.0` mm, `thread_length: 5.0` mm
   - `rotary90_od: 22.0` mm, `rotary90_height_above_seat: 35.0` mm (conservative; vendor STEP `17236` is `30.0 mm` above seat + `5.0 mm` thread), `rotary90_side_reach: 35.5` mm
   - `plug_head_od: 18.0` mm, `plug_head_height: 4.5` mm

4. **Add `front_io`, `storage`, and `dimm` envelope parameters**:
   - `front_io.vandal_switch`: cutout `16.0` mm (`E-Switch PV6`), bezel OD `18.0` mm, rear keep-out `36.0` mm
   - `front_io.panel_usbc`: cutout `12.0 × 6.0` mm, rear keep-out `28.0` mm (pending final bulkhead SKU in `#11`)
   - `storage.m2_2280`: `22.0 × 80.0 × 3.8` mm; `storage.drive_2p5`: `69.85 × 100.0 × 7.0` mm (SFF-8223)
   - `dimm.ddr5`: length `133.35` mm, JEDEC height `31.25` mm, tall height `44.0` mm, thickness `7.5` mm (note: Kingston FURY Renegade datasheet p.2 lists `8.2 mm` thickness — consider bumping `dimm_t_max` to `8.5 mm` if slot-to-slot or adjacent-component clearance is tighter than `1.0 mm` in Phase 3).
