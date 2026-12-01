# SARNIÇ S1 (`SRN-S1`) — Reference Envelope Library (`ENV-01`–`ENV-13`)

Every bought component in SARNIÇ S1 is represented by an open-licensed, parametric **Siemens NX 2206** envelope model (`.prt` + AP242 `.stp`) driven directly from [`spec/params.yaml`](../../spec/params.yaml). Vendor STEP files are kept locally under `_vendor/` (git-ignored, never committed) and used strictly for dimensional cross-checking — see [`ref/vendor_sources.md`](../vendor_sources.md) and [`ref/vendor_measurements.csv`](../vendor_measurements.csv).

## Overview Renders

| ENV-01 to ENV-07 | ENV-08 to ENV-13 |
|---|---|
| ![ENV-01 to ENV-07](img/env_01_07_overview.png) | ![ENV-08 to ENV-13](img/env_08_13_overview.png) |

## Envelope Index & Verification Status

All 17 envelope parts (`ENV-01` through `ENV-13`) pass `nxh.feature_errors == {}`, `nxh.body_ok == True`, NX STEP AP242 round-trip verification, and independent OCP (`BRepBndLib.AddOptimal_s`) verification with `0.000 mm` discrepancy between NX and STEP.

| ENV | Component | Files (`.prt` + `.stp`) | Overall BBox (mm) | Primary Source / Vendor Cross-Check | Status |
|---|---|---|---|---|---|
| **ENV-01** | Mini-ITX board | `ENV-01_mini_itx_board` | `170.00 × 172.62 × 48.84` (`170×170×1.6` PCB) | Intel Mini-ITX Addendum v2.0 Fig 3/4 (`C=(10.16,6.35)`, `H=(33.02,163.83)`, `158.75×44.45` I/O) | **PASS** |
| **ENV-02** | SFX PSU | `ENV-02_sfx_psu` | `125.00 × 130.00 × 63.50` (`125×100×63.5` + 30 mm cables) | RetroBrik CC-BY-SA SFX STEP + SilverStone SX700-PT PDF | **PASS** |
| **ENV-03** | SFX-L PSU | `ENV-03_sfx_l_psu` | `125.00 × 160.00 × 63.50` (`125×130×63.5` + 30 mm cables) | SilverStone SX800-LTI PDF (`125×130×63.5`) | **PASS** |
| **ENV-04** | RTX 5070 FE + 1-slot Kemer | `ENV-04_gpu_5070fe_kemer` | `254.79 × 145.59 × 20.32` (incl. bracket & +45° 12V-2x6) | NVIDIA 5070 FE (`242×112×20.32` 1-slot CEM) + `ref/gpu/5070fe/components.csv` (`unverified`) | **PASS** (packaging) |
| **ENV-05** | PCIe 4.0 x16 riser | `ENV-05_pcie4_riser` | `122.00 × 83.50 × 43.25` (with `R=10 mm` U-bend) | Official ADT-Link `R3335W` STEP & cable spec PDF | **PASS** |
| **ENV-06** | Radiator 280×30 | `ENV-06_rad_st30_280` | `144.00 × 316.00 × 30.00` (`70 mm` G1/4 port pitch) | Official Alphacool NexXxoS ST30 280 SKU `14197` STEP | **PASS** |
| **ENV-07** | Fan 140×25 | `ENV-07_fan_140x25` | `140.00 × 140.00 × 25.00` (`124.5 mm` pitch; note Alphacool `125 mm`) | Official Alphacool Core 140mm PWM SKU `24853` STEP | **PASS** |
| **ENV-08** | DDC pump | `ENV-08_ddc_pump` | `62.00 × 62.00 × 38.00` (`50×50` M4, `Ø46×4` seat) | Official Alphacool ES DDC310 STEP + DDC 4.2 PWM PDF | **PASS** |
| **ENV-09a** | G1/4 straight compression | `ENV-09a_g14_straight` | `22.10 × 22.10 × 27.00` (`5 mm` thread + `22 mm` body) | Official Alphacool Eiszapfen `17232` (16/10) STEP | **PASS** |
| **ENV-09b** | G1/4 90° rotary fitting | `ENV-09b_g14_rotary90` | `35.50 × 22.00 × 40.00` (`35.5 mm` reach, `5+35 mm` H) | Official Alphacool Eiszapfen `17236` (16/10) STEP | **PASS** |
| **ENV-09c** | G1/4 low-profile plug | `ENV-09c_g14_plug` | `18.00 × 18.00 × 9.50` (`4.5 mm` head + `5 mm` thread) | Official Alphacool HF `17198` STEP | **PASS** |
| **ENV-10** | IEC C14 inlet + extension | `ENV-10_iec_c14_inlet` | `48.00 × 23.00 × 52.50` (`28×20` cutout, `40 mm` M3 pitch) | Official Schurter `6100-3` + `4781`/`4782` PDFs | **PASS** |
| **ENV-11a** | 16 mm vandal switch | `ENV-11a_vandal_switch_16mm` | `20.00 × 20.00 × 38.00` (`Ø16` cutout, `Ø18` bezel) | Official E-Switch `PV6` PDF | **PASS** |
| **ENV-11b** | Panel USB-C bulkhead | `ENV-11b_panel_usbc` | `16.00 × 10.00 × 29.00` (`12×6` cutout, `28 mm` rear depth) | KiCad CC-BY-SA Amphenol USB-C STEP | **PASS** |
| **ENV-12a** | M.2 2280 NVMe SSD | `ENV-12a_m2_2280` | `22.00 × 80.00 × 3.80` (PCI-SIG double-sided max) | Official Kingston `KC3000` PDF | **PASS** |
| **ENV-12b** | 2.5" 7 mm drive | `ENV-12b_drive_2p5` | `69.85 × 100.00 × 7.00` (SFF-8223 M3 pattern) | Official Kingston `A400`/`DC600M` PDFs | **PASS** |
| **ENV-13** | DDR5 UDIMM | `ENV-13_ddr5_dimm` | `133.35 × 7.50 × 44.00` (`31.25` JEDEC step / `44` tall) | Official Kingston ValueRAM / FURY Renegade PDFs | **PASS** |

## Rebuilding from a Clean Checkout

```powershell
$env:NXJ_MAX_PARALLEL = '3'
.\cad\nx\env\run_env_01_07.ps1
& C:\Users\marya\.claude\skills\nx-journal-core\scripts\run_journal.ps1 `
    -Script .\cad\nx\env\build_env_08_13.py -WorkDir .\_work `
    -JArgs (Resolve-Path .\spec\params.yaml).Path,(Resolve-Path .\ref\envelopes).Path -TimeoutSec 900
```

Detailed coordinate-origin conventions and deviation notes live in [`ENV_01_07_REPORT.md`](ENV_01_07_REPORT.md) and [`ENV_08_13_REPORT.md`](ENV_08_13_REPORT.md).
