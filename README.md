# SARNIÇ S1 (`SRN-S1`)

Open-source, vertical, sheet-metal Mini-ITX workstation case with an integrated custom liquid-cooling loop — designed in **Siemens NX 2206** for compact CAD workstations running Siemens NX / SolidWorks (≥ 32 GB RAM, NVIDIA RTX 50-series GPU).

Inspired by [solayuta/GP44-Case](https://github.com/solayuta/GP44-Case).

---

## Locked Architecture Summary

| Subsystem | Specification |
|---|---|
| **Platform** | Mini-ITX (170 × 170 mm), 2× DIMM |
| **GPU** | RTX 5070 FE with custom 1-slot block (**Kemer**), PCIe 4.0 x16 riser |
| **CPU Block** | Custom dual-mount block (**Sütun**): AMD AM5 + Intel LGA1851 |
| **PSU** | SFX / SFX-L (≤ 130 mm), slotted bracket, 750–850 W |
| **Radiator & Fans** | Alphacool NexXxoS ST30 Full Copper 280 mm + 2× 140 × 25 mm fans |
| **Pump & Distro** | Laing/Xylem DDC + custom distro plate / reservoir (**Hazne**) |
| **Chassis (`Tonoz`)** | Laser-cut & press-brake AL5052-H32 (1.5 / 1.2 mm) + PEM hardware, vertical fixed orientation |
| **Design Heat Load** | 420 W continuous (250 W GPU + 170 W CPU), copper/brass/nickel/PMMA/POM/EPDM-FKM wetted materials only |

---

## Repository Layout

```text
spec/            requirements.md, params.yaml (single source of truth)
ref/envelopes/   our own reference keep-out envelopes (.prt + .stp)
cad/nx/          Siemens NX 2206 master parts, assemblies, and journals
release/         exported STEP, DXF flat patterns, PDF drawings, and BOM
docs/            build guide, DFM rules, renders
tools/           parameter validator (params.py) and automation helpers
```

---

## Key Documents

- **System Requirements:** [`spec/requirements.md`](spec/requirements.md)
- **Master Parameters:** [`spec/params.yaml`](spec/params.yaml) — validate with `python tools/params.py --check`
- **Contributing & PR Checklist:** [`CONTRIBUTING.md`](CONTRIBUTING.md)
- **Agent Conventions:** [`AGENTS.md`](AGENTS.md)

---

## Licence

Licensed under the **Apache License 2.0** — see [`LICENSE`](LICENSE).
