# SARNIÇ S1 (`SARNIC-01`)

**Open-source sheet-metal Mini-ITX workstation case with a custom full-copper / cast-PMMA liquid loop.**  
Designed in **Siemens NX 2206** as a compact **16.34 L** desktop workstation for CAD/CAE (**Siemens NX, SolidWorks**), 64 GB+ DDR5, and a 1-slot water-cooled **RTX 5070 Founders Edition**.

> **Milestone Status — `SARNIC-01` (Baseline Architecture Launch):**  
> This is the **initial public baseline (`01`)** — complete native Siemens NX CAD, fabrication DXFs, ISO A3 PDF drawings, 64-item BOM, thermal/hydraulic verification, and build guide. We will iteratively refine and revise the design through **`SARNIC-02` → `05` → `10`** before committing to series fabrication.  
> *Note: **Kemer (`#10`)** is `v0.1` parametric and interface-locked pending physical RTX 5070 FE PCB teardown measurements (`#9`).*

---

![SARNIÇ S1 Exterior Studio Hero](docs/img/showcase/01_hero_exterior.png)

---

## Key Specifications (`SARNIC-01`)

| Specification | Value | Notes |
|---|---|---|
| **Outer Dimensions (`W × D × H`)** | **`183.5 × 379.0 × 235.0 mm`** | `247.0 mm` height with `12 mm` feet |
| **Volume** | **`16.34 L`** | Dual-chamber sandwich, fixed vertical gravity orientation |
| **Chassis Construction (Tonoz)** | **AL5052-H32, `1.5 mm`** (`8` parts) | Laser + press brake (`R=1.5, K=0.42`) + PEM hardware; **`1.84 kg`** bare chassis |
| **Radiator Intake Open-Area Ratio** | **`68.71%` OAR** | Laser-cut `5.6 × 26.0 mm` slots (`2.0 mm` web) over 280 mm intake (`≥ 60%` target) |
| **Platform** | **Mini-ITX** (`170 × 170 mm`) | Supports **AM5** (`90 × 54 mm`) & **LGA1851** (`78 × 78 mm`), 2× DDR5 up to `44 mm` |
| **GPU** | **RTX 5070 FE** (`250 W` TGP) | Custom 1-slot full-cover block (**Kemer**, `19.57 mm` stack) via `180 mm` PCIe 4.0 x16 riser |
| **Power Supply** | **SFX & SFX-L** (`≤ 130 mm`) | Slotted bracket fits both `100` & `130 mm` (`750–850 W`), independent side intake |
| **Cooling Loop** | **420 W Continuous** (`250 W` GPU + `170 W` CPU) | **Alphacool NexXxoS ST30 280** + `2× 140×25 mm` fans + **Laing/Xylem DDC 4.2 PWM** |
| **Loop Hydraulics & Thermals** | **`3.59 L/min`** @ `3,000 RPM` (`17.77 kPa`) | **ΔT ≤ 20 °C @ 420 W** (`1,381 RPM`) · **ΔT ≤ 10 °C @ 200 W CAD** (`1,281 RPM`) |
| **Wetted Materials** | **Zero Aluminium in Loop** | C11000 Copper · Brass · Nickel · Cast PMMA · POM-C · EPDM 70A (ISO 3601-2) |
| **CAD & Clearance Verification** | **0 Hard Clashes** | Verified across all 40 native NX `.prt` models & 116 B-rep chassis/envelope pairs |

---

## Dual-Chamber Internal Architecture

![SARNIÇ S1 Dual-Chamber Cutaway](docs/img/showcase/02_cutaway_internals.png)

- **Chamber A (`+X`, `74.0 mm` internal):** Mini-ITX motherboard on `6.35 mm` PEM `SOA-632-8` standoffs + **Sütun** CPU water block (`22.0 mm` height) + **SFX/SFX-L PSU** beside the board with independent side intake (`6.5 mm` gap) + **DDC 4.2 PWM** pump bolted directly to Hazne's rear face.
- **Chamber B (`-X`, `105.0 mm` internal):** **RTX 5070 FE + Kemer** (`1-slot`, `20.32 mm` envelope) + **`20.0 mm` exhaust plenum** + **Alphacool ST30 280** full-copper radiator + **`2× 140×25 mm` intake fans** (`5.68 mm` standoff from the `68.7%` OAR Side B shell).
- **Front Edge of Spine:** **Hazne** layered cast-PMMA distro plate with a `47 mL` top air-trap reservoir sitting **`+43 mm` above the radiator** — highest point of the loop with top G1/4 fill port and lowest-point G1/4 drain port.

---

## Modular Exploded Architecture

![SARNIÇ S1 Exploded Architecture](docs/img/showcase/03_exploded_architecture.png)

---

## Custom CNC Liquid-Cooling Modules

![SARNIÇ S1 Custom CNC Liquid-Cooling Modules](docs/img/showcase/04_cnc_modules_closeup.png)

| Module | Material & Process | Verified Hydraulic Performance | Detailed Docs & Drawings |
|---|---|---|---|
| **Tonoz** (`TONOZ-001`–`008`) | `1.5 mm` AL5052-H32 laser + press brake + PEM | `68.7%` OAR Side B intake · `67.6%` Top exhaust | [`docs/assembly.md`](docs/assembly.md) · [`release/dxf/`](release/dxf/) · [`SRN-S1-TONOZ_bend_drawings.pdf`](release/pdf/SRN-S1-TONOZ_bend_drawings.pdf) |
| **Hazne** (`HAZNE-001`–`003`) | CNC Cast PMMA + ISO 3601-2 EPDM O-rings (`25%` squeeze) | **`0.64 kPa`** @ `2.0 L/min` (`≤ 1.50 kPa` budget) | [`docs/hazne.md`](docs/hazne.md) · [`SRN-S1-HAZNE-001_drawing.pdf`](release/pdf/SRN-S1-HAZNE-001_drawing.pdf) |
| **Sütun** (`SUTUN-001`–`004`) | C11000 Copper (`47` slitting-saw fins, `0.02 mm` flatness) + POM-C + 304SS AM5/LGA1851 | **`1.77 kPa`** @ `2.0 L/min` (`≤ 2.50 kPa` budget) | [`docs/sutun.md`](docs/sutun.md) · [`SRN-S1-SUTUN-001_drawing.pdf`](release/pdf/SRN-S1-SUTUN-001_drawing.pdf) |
| **Kemer** (`KEMER-001`–`004`) | C11000 Copper + Cast PMMA + AL5052 backplate + 304SS 1-slot bracket (`v0.1` parametric) | **`1.60 kPa`** @ `2.0 L/min` (`≤ 2.20 kPa` budget) | [`docs/kemer.md`](docs/kemer.md) · [`SRN-S1-KEMER-001_drawing.pdf`](release/pdf/SRN-S1-KEMER-001_drawing.pdf) |

---

## Downloadable Release Package (`release/`)

Every manufacturing artifact is reproduced deterministically via `python tools/release/export_release.py`:

- **3D CAD (AP242 STEP):** [`release/step/`](release/step/) (`24` files including unified [`SRN-S1-ASM-100_top_assembly.stp`](release/step/SRN-S1-ASM-100_top_assembly.stp))
- **Sheet Metal Flat Patterns (DXF):** [`release/dxf/`](release/dxf/) (`8` layered DXFs: `CONTOUR`, `HOLES`, `BEND_LINES`, `ETCH`)
- **Manufacturing Drawings (ISO A3 PDF):** [`release/pdf/`](release/pdf/) (`4` drawing packs — Tonoz 8-page bend pack + Hazne, Sütun, Kemer)
- **Complete Bill of Materials (CSV):** [`release/bom/SRN-S1_BOM.csv`](release/bom/SRN-S1_BOM.csv) (`64` line items: made parts, bought hardware, PEM, fasteners, O-rings, custom cables)
- **Integrity Manifest:** [`release/MANIFEST.sha256`](release/MANIFEST.sha256)

---

## Engineering Documentation

- **Master Specification & Parameters:** [`spec/requirements.md`](spec/requirements.md) · [`spec/params.yaml`](spec/params.yaml) (`python tools/params.py --check`)
- **Layout & Packaging Rationale:** [`docs/layout.md`](docs/layout.md)
- **Thermal & Hydraulic Calculations:** [`docs/thermal.md`](docs/thermal.md) · [`tools/loop_calc/loop_calc.py`](tools/loop_calc/loop_calc.py)
- **Cabling, Front I/O & EMI Grounding:** [`docs/cabling.md`](docs/cabling.md)
- **Assembly & First-Boot Build Guide:** [`docs/build-guide.md`](docs/build-guide.md) (includes `0.50 bar` dry-air leak test & vertical bleed procedure)
- **Reference Envelopes (`ENV-01`–`13`):** [`ref/envelopes/README.md`](ref/envelopes/README.md)

---

## Roadmap (`SARNIC-01` → Pre-Production `10`)

- **`SARNIC-01` (Current):** Complete baseline architecture, all 40 native NX `.prt` models, fabrication DXF/PDF/STEP/BOM pipeline, 0-clash verification.
- **`SARNIC-02` – `05`:** Physical RTX 5070 FE PCB teardown (`#9`) to lock Kemer (`#10`) coldplate step-heights & die-retention pattern; sheet-metal DFM & aesthetic refinements on Tonoz (fastener hiding, tool-less panel latches, acoustic optimization); prototype 3D-printed & sheet-metal fitment loop.
- **`SARNIC-06` – `10`:** CNC prototype validation of Hazne / Sütun / Kemer (real bench ΔP & thermal ΔT testing), tolerance stack-up tuning, and final production-ready **`SARNIC-10` / `v1.0`** release.

---

## Licence

All CAD master files (`.prt`, `.stp`, `.dxf`, `.pdf`), scripts, parameter specifications, and documentation in this repository are released under the **Apache License 2.0** — see [`LICENSE`](LICENSE). Vendor reference CAD used for local dimensional checks is git-ignored (`_vendor/`) and never redistributed.
