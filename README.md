# SARNIÇ S1 (`SRN-S1`)

Open-source, vertical, sheet-metal Mini-ITX workstation case with an integrated custom liquid-cooling loop — designed in **Siemens NX 2206** for compact CAD workstations running Siemens NX / SolidWorks (≥ 32 GB RAM, NVIDIA RTX 50-series GPU).

Inspired by [solayuta/GP44-Case](https://github.com/solayuta/GP44-Case).

![SARNIÇ S1 Closed Exterior and Internal Cutaway](docs/img/sarnic_s1_hero.png)

> **Release Status — `v0.9-rc1`:** Complete reproducible release pipeline (`STEP`, `DXF`, `PDF`, `BOM`, `MANIFEST.sha256`, and Build Guide). All chassis (**Tonoz**), distro/reservoir (**Hazne**), CPU block (**Sütun**), cabling (`ASM-011`), and thermal/hydraulic modules are verified and fabrication-ready. **Kemer** (RTX 5070 FE 1-slot GPU block) is at **`v0.1 PRELIMINARY`** pending physical RTX 5070 FE PCB teardown measurements tracked in [#9](https://github.com/TurkisiEngineering/SARNIC/issues/9) — do not CNC-cut Kemer copper until `#9` is closed.

---

## Final Verified Specifications (`v0.9-rc1`)

| Subsystem | Final Verified Specification |
|---|---|
| **Outer Envelope & Volume** | **`183.5 × 379.0 × 235.0 mm`** = **`16.34 L`** (`247.0 mm` height with `12 mm` feet; fixed vertical orientation) |
| **Chassis (`Tonoz`)** | 8 parts laser-cut & press-brake **`AL5052-H32`** (`t = 1.5 mm`, `R_in = 1.5 mm`, `K = 0.42`), **`1,844.8 g` (`1.84 kg`)**, PEM hardware, **`68.71% OAR`** Side B radiator intake (`≥ 60%` binding rule) |
| **Platform** | Mini-ITX (`170 × 170 mm`), 2× DDR5 DIMM, PCIe 4.0 x16 (`180 mm` double-reverse riser) |
| **CPU Block (`Sütun`)** | Custom 3-axis CNC C11000 copper + POM-C block (`22.0 mm` tall), tool-free swappable **AMD AM5 + Intel LGA1851** 304SS brackets, `1.77 kPa @ 2.0 L/min` |
| **GPU Block (`Kemer`)** | Custom 1-slot (`20.20 mm ≤ 20.32 mm`) C11000 copper + PMMA/POM block for **RTX 5070 FE**, `1.60 kPa @ 2.0 L/min` (**`v0.1 PRELIMINARY` pending `#9`**) |
| **Distro / Reservoir (`Hazne`)** | 3-axis CNC cast PMMA (`GS`) front distro + integrated DDC volute + gravity air-trap (`+43 mm` above rad), `0.64 kPa @ 2.0 L/min`, `25%` EPDM O-ring squeeze |
| **Radiator, Fans & Pump** | **Alphacool NexXxoS ST30 Full Copper 280 mm** + 2× `140 × 25 mm` PWM fans + **Laing/Xylem DDC 4.2 PWM** |
| **PSU & Cabling** | SFX / SFX-L (`≤ 130 mm`, `750–850 W` ATX 3.1), 11 verified 3D cable runs (`ASM-011`, `35.7 mm` straight `12V-2x6` exit, `< 0.1 Ω` PE ground bond) |
| **Hydraulic & Thermal Performance** | **`3.59 L/min`** (`0.95 GPM`) quiet flow at `3,000 RPM` (`17.77 kPa` total ΔP) · **`420 W`** continuous (`ΔT ≤ 20 °C` @ `1,381 RPM` / ~32 dBA; `ΔT ≤ 10 °C` @ `200 W` CAD) |
| **Wetted Materials Policy** | **Copper / Brass / Nickel / Cast PMMA / POM-C / EPDM-FKM ONLY — ZERO aluminium in the loop** |

---

## Release Artifacts (`release/`)

Reproduce all release files deterministically from a clean checkout with one command:

```powershell
python tools/release/export_release.py --check-repro
```

| Artifact Directory / File | Contents |
|---|---|
| **[`release/step/`](release/step/)** | All 23 module AP242 `.stp` files + unified full-system top assembly **`SRN-S1-ASM-100_top_assembly.stp`** (`28` solids in Case Coordinate Frame) |
| **[`release/dxf/`](release/dxf/)** | All 8 Tonoz flat-pattern DXFs (`SRN-S1-TONOZ-001.dxf` … `008.dxf`) with `CONTOUR`, `HOLES`, `BEND_LINES`, and `ETCH` layers |
| **[`release/pdf/`](release/pdf/)** | 8-page A3 sheet-metal bend pack ([`SRN-S1-TONOZ_bend_drawings.pdf`](release/pdf/SRN-S1-TONOZ_bend_drawings.pdf)) + 3 machined-part ISO A3 drawings ([Hazne](release/pdf/SRN-S1-HAZNE-001_drawing.pdf), [Sütun](release/pdf/SRN-S1-SUTUN-001_drawing.pdf), [Kemer](release/pdf/SRN-S1-KEMER-001_drawing.pdf)) |
| **[`release/bom/SRN-S1_BOM.csv`](release/bom/SRN-S1_BOM.csv)** | Complete structured CSV BOM (all made parts, bought PC & liquid-loop hardware with vendor-neutral specs, PEM hardware, fasteners, O-rings, thermal pads, and custom cables) |
| **[`release/MANIFEST.sha256`](release/MANIFEST.sha256)** | Deterministic SHA-256 checksum manifest covering every file in `release/{step,dxf,pdf,bom}/` |

---

## Documentation & Engineering Guides

- **Complete Build, Leak-Test & Commissioning Guide:** [`docs/build-guide.md`](docs/build-guide.md)
- **Layout & Packaging Skeleton (`#4`):** [`docs/layout.md`](docs/layout.md)
- **Loop Hydraulics & Thermal Budget (`#5`):** [`docs/thermal.md`](docs/thermal.md)
- **Tonoz Sheet-Metal Chassis & DFM (`#6`):** [`docs/assembly.md`](docs/assembly.md)
- **Hazne Distro Plate & Reservoir (`#7`):** [`docs/hazne.md`](docs/hazne.md)
- **Sütun CPU Block — AM5 / LGA1851 (`#8`):** [`docs/sutun.md`](docs/sutun.md)
- **Kemer RTX 5070 FE 1-Slot Block (`#10`, v0.1):** [`docs/kemer.md`](docs/kemer.md)
- **Power, Cabling, Front I/O & EMI Grounding (`#11`):** [`docs/cabling.md`](docs/cabling.md)
- **Master Parameters & Validator:** [`spec/params.yaml`](spec/params.yaml) (`python tools/params.py --check`) · [`spec/requirements.md`](spec/requirements.md)

---

## Repository Layout

```text
spec/            requirements.md, params.yaml (single source of truth)
ref/envelopes/   our own reference keep-out envelopes (.prt + .stp)
cad/nx/          Siemens NX 2206 master parts, assemblies, and journals
release/         exported STEP, DXF flat patterns, PDF drawings, BOM, MANIFEST.sha256
docs/            build guide, module engineering reports, renders
tools/           params.py, loop_calc, and reproducible release exporter (tools/release/)
```

---

## Licence

All **CAD files** (`.prt`, `.stp`, `.dxf`, `.pdf`), **automation scripts**, **BOMs**, and **documentation** in this repository are licensed under the **Apache License 2.0** — see [`LICENSE`](LICENSE). Third-party vendor STEP models are excluded from this repository (`.gitignore`d under `_vendor/`) to respect vendor licences.
