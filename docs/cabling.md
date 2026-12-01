# SARNIÇ S1 (`SRN-S1`) — Power, Cabling, Front I/O & EMI Grounding (`#11`)

> **Status:** Final — Verified against `#4` Skeleton (`SRN-S1-ASM-000`) (Closes [#11](https://github.com/TurkisiEngineering/SARNIC/issues/11))  
> **Master CAD Overlay:** [`cad/nx/cabling/SRN-S1-ASM-011_cabling.prt`](../cad/nx/cabling/SRN-S1-ASM-011_cabling.prt) + AP242 [`SRN-S1-ASM-011_cabling.stp`](../cad/nx/cabling/SRN-S1-ASM-011_cabling.stp)  
> **Reproducible NX 2206 Journal & Checker:** [`cad/nx/cabling/build_cabling.py`](../cad/nx/cabling/build_cabling.py) · [`cad/nx/cabling/check_cabling.py`](../cad/nx/cabling/check_cabling.py)  
> **Automated Verification:** **11/11 PASS** — **0 interferences** against Fans (`ENV-07`), Radiator (`ENV-06`), all 6 EPDM hoses, Hazne, Sütun, and 2.5" SSD; every cable satisfies `R_actual ≥ R_min`; 12V-2x6 strictly maintains **`35.73 mm` straight exit** (`≥ 35.0 mm` ATX 3.1 requirement) along the recessed `+45°` RTX 5070 FE connector with **`25.57 mm` clearance** to the ST30 280 radiator.

---

## 1. 3D Cable Routing Overlay

![SARNIÇ S1 3D Cable Routing Overlay](img/cabling_routes.png)

All 11 cable routes are modeled in the exact `#4` Case Coordinate Frame (`Origin (0, 0, 0)` at Spine mid-plane `X=0`, Rear Plate inner face `Y=0`, Bottom Shell inner face `Z=0`) as G1-continuous Line + Circular Arc 3D sweeps so every bend radius is analytically guaranteed (`R ≥ R_min`) and straight connector exits remain strictly collinear.

---

## 2. System Wiring & EMI Grounding Diagram

```mermaid
flowchart LR
  subgraph REAR["Rear End Plate (Y = 0)"]
    C14["Schurter 6100-3<br/>IEC C14 Inlet<br/>(40, 0, 211)"]
  end

  subgraph CH_A["Chamber A (+X: Board, PSU, DDC)"]
    PSU["SFX / SFX-L PSU<br/>750–850 W ATX 3.1<br/>(X: 4.75..68.25)"]
    ITX["Mini-ITX Board<br/>AM5 / LGA1851<br/>(X: 7.1..53.7)"]
    DDC["Laing/Xylem DDC 4.2<br/>PWM Pump<br/>(37, 306, 55)"]
  end

  subgraph CH_B["Chamber B (-X: GPU, Rad, Fans)"]
    GPU["RTX 5070 FE + Kemer<br/>+45° 12V-2x6<br/>(-15, 141, 118)"]
    FAN_R["Rear 140 mm Fan<br/>(-88, 87.5, 26)"]
    FAN_F["Front 140 mm Fan<br/>(-88, 227.5, 26)"]
    Y_SPL["PWM Y-Splitter<br/>(-88, 152, 14)"]
  end

  subgraph FRONT["Front End Plate (Y = 376)"]
    SW["E-Switch PV6<br/>16 mm Vandal SW+LED<br/>(-78, 376, 205)"]
    USBC["Panel USB-C<br/>Bulkhead<br/>(-56, 376, 205)"]
  end

  subgraph EMI["Chassis EMI Grounding / PE Bonding"]
    PE_LUG["C14 PE Lug &<br/>PSU 4x #6-32 Screws"]
    SPINE_GND["TONOZ-001 Spine<br/>(Unpainted PEM Pads)"]
    SHELLS_GND["Front/Rear Plates &<br/>U-Shells A/B<br/>(Masked M3 Contact Pads)"]
  end

  C14 -- "CBL-01: 3x16 AWG AC Mains<br/>252 mm (R=26 mm)" --> PSU
  PSU -- "CBL-02: 24-pin ATX<br/>162 mm (R=20 mm)" --> ITX
  PSU -- "CBL-03: 8-pin EPS12V<br/>391 mm (R=20 mm)" --> ITX
  PSU -- "CBL-04: 12V-2x6 600W<br/>310 mm (35.7 mm str, R=26 mm)" --> GPU
  PSU -- "CBL-05A: DDC 12V SATA/Molex<br/>108 mm (R=13.4 mm)" --> DDC
  DDC -- "CBL-05B: DDC 4-pin PWM<br/>316 mm (R=14 mm)" --> ITX

  FAN_R -- "CBL-06A (Main)" --> Y_SPL
  FAN_F -- "CBL-06B (Branch, 92 mm)" --> Y_SPL
  Y_SPL -- "CBL-06A: 24 AWG PWM<br/>300 mm (Z=14, R=14 mm)" --> ITX

  SW -- "CBL-07A: PWR_SW + LED<br/>438 mm (Z=205, R=15 mm)" --> ITX
  USBC -- "CBL-07B: USB 3.2 Gen 2 Type-E<br/>316 mm (Z=192, R=22 mm)" --> ITX
  ITX <-- "CBL-08: PCIe 4.0 x16 Riser<br/>180 mm (Spine Cutout, R=10 mm)" --> GPU

  C14 -. "PE Earth" .-> PE_LUG
  PSU -. "Chassis Gnd" .-> PE_LUG
  PE_LUG -. "Star Bond (<0.1 Ohm)" .-> SPINE_GND
  SPINE_GND -. "Unpainted M3 Bosses" .-> SHELLS_GND
```

---

## 3. Custom-Length Cable & Harness BOM

All lengths below are computed directly from the verified 3D paths in [`cad/nx/cabling/cable_routes.py`](../cad/nx/cabling/cable_routes.py) (`Path` = exact 3D centerline length between connector faces; `BOM Length` = recommended custom fabrication cut length including connector housings, strain-relief boots, and service slack).

| ID | Signal / Function | Connector A → Connector B | Wire Spec / AWG | OD (mm) | Path / **BOM Length** (mm) | `R_min` / **`R_act`** (mm) | Min Clearance (Fan / Rad / Hose) | Routing Zone |
|---|---|---|---|---:|---:|---:|---:|---|
| **CBL-01** | AC Mains (L/N/PE) | Schurter `6100-3` C14 (Rear) → Right-Angle C13 (PSU Top) | 3×16 AWG `H05VV-F` | 7.5 | 197 / **255 mm** | 25.0 / **26.0** | 99.9 / 74.3 / 11.1 mm | Upper Ch A spine channel (`X=14, Z=219`), clears `HOSE_3` (`X≥30`) |
| **CBL-02** | 24-pin ATX Main Power | PSU Mod 24-pin → ITX 24-pin ATX `(12, 162, 110)` | 16/18 AWG Silicone (unsleeved) | 11.0 | 136 / **165 mm** | 18.0 / **20.0** | 81.6 / 51.6 / 13.4 mm | PSU mod zone → Spine `+X` (`X=15..22, Z=44→110`), clears `HOSE_4` |
| **CBL-03** | 8-pin EPS12V CPU Power | PSU Mod 8-pin → ITX 8-pin EPS `(12, 22, 175)` | 16 AWG Silicone (unsleeved) | 7.5 | 371 / **395 mm** | 18.0 / **20.0** | 82.3 / 52.3 / 19.5 mm | PSU mod → Spine `+X` rear-up (`X=11, Z=202`) → ITX top-rear |
| **CBL-04** | 12V-2x6 GPU (600 W) | RTX 5070 FE `+45°` `(-15, 141, 118)` → PSU Mod 12V-2x6 | 16 AWG 600 W (`12+4` pin) | 9.0 | 285 / **310 mm** | 25.0 / **26.0** | 55.6 / **25.6** / 4.0 mm | **`35.73 mm` straight `+45°` exit** (`≥35 mm`) → Ch B (`X=-15`) → Spine lower slot (`Z=28`) → PSU |
| **CBL-05A** | DDC Pump 12V Power | DDC 4.2 Rear `(37, 306, 55)` → PSU Mod 6-pin Periph | 18 AWG 2-core | 4.5 | 88 / **110 mm** | 12.0 / **13.4** | 96.8 / 66.8 / 3.3 mm | Ch A lower-front under PSU (`Z=46, Y=306→248`) |
| **CBL-05B** | DDC 4-pin PWM + Tach | DDC 4.2 PWM Tail → ITX `AIO_PUMP` `(12, 150, 155)` | 24 AWG 2-wire | 3.5 | 301 / **315 mm** | 10.0 / **14.0** | 84.3 / 54.3 / 19.5 mm | DDC rear → Spine `+X` lower channel (`X=11, Z=22`) → ITX |
| **CBL-06A** | 2×140 Fan PWM (Main) | Rear Fan `(-88, 87.5, 22.5)` → ITX `CHA_FAN` `(12, 152, 140)` | 24 AWG 4-wire PWM | 4.5 | 280 / **300 mm** | 12.0 / **14.0** | 1.3 / 7.8 / 27.3 mm | Bottom Ch B channel (`Z=14`, below fans `Z≥26` & rad `Z≥24`) → Spine cutout → ITX |
| **CBL-06B** | Front 140 Fan PWM Branch | Front Fan `(-88, 227.5, 22.5)` → Y-Node `(-88, 152, 14)` | 24 AWG 4-wire PWM | 3.5 | 77 / **95 mm** | 12.0 / **14.0** | 1.8 / 11.3 / 70.9 mm | Bottom Ch B channel (`X=-88, Z=14`) to splitter Y-node |
| **CBL-07A** | Front Power SW + LED | E-Switch `PV6` `(-78, 376, 205)` → ITX `F_PANEL` `(12, 165, 36)` | 24 AWG 4-wire Twisted | 4.0 | 413 / **440 mm** | 12.0 / **15.0** | 37.0 / 35.0 / 26.1 mm | Upper Ch B above rad (`Z=205, X=-78`) → Spine upper slot (`Y=173`) → ITX |
| **CBL-07B** | Front USB-C 10 Gbps | Panel USB-C `(-56, 376, 205)` → ITX **Type-E Key-A** `(12, 164, 132)` | 30/24 AWG Shielded Coax | 6.0 | 286 / **320 mm** | 20.0 / **22.0** | 29.2 / 21.0 / 31.3 mm | Upper Ch B above rad (`Z=192, X=-56`) → Spine upper slot (`Y=174`) → ITX |
| **CBL-08** | PCIe 4.0 x16 Riser | ITX PCIe x16 `(12, 100, 30.25)` ↔ GPU Edge `(-15, 100, 18.0)` | 30 AWG Shielded Twin-Ax | 6.0 | 52* / **180 mm** | 10.0 / **10.0** | 57.6 / 27.7 / 50.1 mm | Spine bottom cutout (`Y∈[40, 160], Z∈[0, 20]`), `R=10.0 mm` retention clamp |

*\*`CBL-08` path length `52 mm` is the centerline U-bend span between socket datums; standard commercial double-reverse PCIe 4.0 x16 riser length is **`180 mm`** (matching `spec/params.yaml → gpu.riser.length`, e.g., ADT-Link `R3335W` / Linkup Ultra 180 mm).*

---

## 4. Front I/O Header Decision: USB 3.2 Gen 2 Type-E (Key-A 20-pin)

**Decision:** The Front Plate panel-mount USB-C bulkhead (`ENV-11b`, `(-56, 376, 205)`) terminates in a **USB 3.2 Gen 2 Type-E (Key-A 20-pin)** internal motherboard plug, **not** a legacy 19-pin USB 3.0 IDC header.

**Rationale:**
1. **Universal modern Mini-ITX support:** Every target AM5 (`B650I`, `B850I`, `X870I`) and LGA1851 (`Z890I`, `B860I`) Mini-ITX motherboard from ASUS ROG Strix, MSI MPG, Gigabyte AORUS, and ASRock Phantom Gaming ships with a dedicated **Key-A Type-E** 10–20 Gbps front USB-C header adjacent to the 24-pin ATX edge (`Y ≈ 164, Z ≈ 132`).
2. **Compact vertical plug geometry & smaller bend radius:** The Type-E Key-A plug is only `12.5 × 5.0 mm` with a slim coaxial jacket (`Ø6.0 mm`, `R_min = 20 mm`), whereas a legacy 19-pin IDC header is bulky (`24 × 10 mm`), fragile (bent pins are notorious in SFF builds), and forces a stiff `Ø9–11 mm` dual-shielded cable (`R_min ≥ 35 mm`) that would crowd the 24-pin ATX and `HOSE_4` zone.
3. **Full native USB-C speed & reversible orientation:** Type-E provides native USB 3.2 Gen 2 (`10 Gbps` / `20 Gbps` Gen 2×2) and CC1/CC2 orientation signaling without requiring a bulky inline adapter PCB.

---

## 5. PCIe 4.0 x16 Riser Routing & Retention (`TONOZ-001` Spine Interface)

- **Spine bottom cutout (`TONOZ-001`):** `Y ∈ [40, 160]` (`120 mm` clear width for `115 mm` twin-ax ribbon), `Z ∈ [0, 20]` (`20 mm` clear height).
- **Retention & bend-radius control:** A chamfered Delrin/POM or 3D-printed/formed sheet-metal **retention saddle (`R = 10.0 mm` lead-in)** mounts to the Spine lower edge via `2× M3` PEM nuts (`CLA-M3-1`), preventing the riser from pinching below `R_min = 10.0 mm` and keeping it `≥ 4.5 mm` above the Bottom Shell floor (`Z = 0`).
- **Additional Spine cable pass-throughs (feeding `#6 Tonoz`):**
  1. **Lower 12V-2x6 pass-through:** `Y ∈ [210, 260], Z ∈ [14, 48]` (rounded/grommeted slot for `CBL-04`).
  2. **Upper Front I/O pass-through:** `Y ∈ [165, 185], Z ∈ [184, 214]` (grommeted slot in the gap between ITX `Y=170` and PSU `Y=178` for `CBL-07A` and `CBL-07B`).

---

## 6. Chassis EMI Grounding & Protective Earth (PE) Bonding

Because SARNIÇ S1 uses powder-coated or anodized `AL5052-H32` sheet metal (`TONOZ`), deliberate low-impedance (`< 0.1 Ω`) chassis bonding is required for both electrical safety (Class I AC mains inlet) and EMI shielding:

1. **Primary PE Star Point:** The Schurter `6100-3` IEC C14 inlet PE (Earth) spade terminal connects via a dedicated **16 AWG green/yellow PE bond wire** (`CBL-01` 3rd conductor) directly to the SFX-L PSU PE pin, AND a short `#6-32` / `M3` ring-terminal bond strap to an **unpainted, masked PEM stud (`FHA-M3-8`)** on the `TONOZ-001` Spine adjacent to the Rear End Plate.
2. **PSU-to-Spine Bonding:** The 4× `#6-32 UNC` PSU mounting screws on `TONOZ-006` (PSU bracket) seat onto **unpainted / chromate-masked contact rings** (`Ø8 mm` mask around each hole) and bolt through unpainted PEM `CLA-M3-1` standoffs into `TONOZ-001` Spine.
3. **Panel-to-Panel EMI Continuity:**
   - Every structural `ISO 7380-1 M3` joint between `TONOZ-001` Spine and `TONOZ-002` Front Plate / `TONOZ-003` Rear Plate uses **unpainted PEM `CLA-M3-1` clinch nuts** + **star/serrated lock washers (DIN 6798)** on the inside flange to bite through any oxide layer.
   - Removable outer U-shells (`TONOZ-004` Shell A, `TONOZ-005` Shell B) include **2× masked unpainted `Ø8 mm` contact pads** at their rear/bottom M3 fastener bosses so both outer shells stay at chassis ground potential without relying on powder-coat breakthrough.
   - Mini-ITX motherboard mounting standoffs (`4× PEM SOA-632-8`, unpainted aluminum) tie PCB reference ground directly to `TONOZ-001` Spine.

---

## 7. How to Reproduce & Verify

```powershell
# 1. Rebuild native NX 2206 cabling overlay (.prt + AP242 .stp)
$env:NXJ_MAX_PARALLEL = '3'
& C:\Users\marya\.claude\skills\nx-journal-core\scripts\run_journal.ps1 `
    -Script (Resolve-Path cad\nx\cabling\build_cabling.py).Path `
    -WorkDir (Resolve-Path _work).Path `
    -JArgs (Resolve-Path .).Path -TimeoutSec 600

# 2. Run automated OCP 3D clearance & bend-radius verification (Fans, Rad, 6 Hoses, Envelopes)
python cad\nx\cabling\check_cabling.py

# 3. Regenerate 3D cabling route render (docs/img/cabling_routes.png)
C:\Users\marya\.venvs\cadgenbench\Scripts\python.exe cad\nx\cabling\render_cabling.py
```
