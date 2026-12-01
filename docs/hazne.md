# SARNIÇ S1 (`SRN-S1`) — Hazne Distro Plate + Reservoir + DDC Mount (`#7`)

> **Master CAD (Siemens NX 2206):**
> - [`cad/nx/hazne/SRN-S1-HAZNE-001_manifold_body.prt`](../cad/nx/hazne/SRN-S1-HAZNE-001_manifold_body.prt) + AP242 [`.stp`](../cad/nx/hazne/SRN-S1-HAZNE-001_manifold_body.stp) (`20.0 mm` cast PMMA, `370.3 g`)
> - [`cad/nx/hazne/SRN-S1-HAZNE-002_front_cover.prt`](../cad/nx/hazne/SRN-S1-HAZNE-002_front_cover.prt) + AP242 [`.stp`](../cad/nx/hazne/SRN-S1-HAZNE-002_front_cover.stp) (`8.0 mm` crystal-clear cast PMMA, `176.3 g`)
> - [`cad/nx/hazne/SRN-S1-HAZNE-003_assembly.prt`](../cad/nx/hazne/SRN-S1-HAZNE-003_assembly.prt) + AP242 [`.stp`](../cad/nx/hazne/SRN-S1-HAZNE-003_assembly.stp) (`HAZNE-001` + `HAZNE-002` + `ENV-08_ddc_pump`)
> - **Reproducible NX Journal:** [`cad/nx/hazne/build_hazne.py`](../cad/nx/hazne/build_hazne.py)
> - **Hydraulics & O-Ring Script:** [`cad/nx/hazne/hazne_hydraulics.py`](../cad/nx/hazne/hazne_hydraulics.py)
> - **Manufacturing Drawing (ISO A3):** [`release/pdf/SRN-S1-HAZNE-001_drawing.pdf`](../release/pdf/SRN-S1-HAZNE-001_drawing.pdf)

---

## 1. Design Overview & Acceptance Summary

| Requirement (`#7`, `#5`, `#4`) | Measured / Built Value | Target / Limit | Verdict |
|---|---|---|---|
| **Envelope & Mount** | `X ∈ [-42, +48]` (`+70` lower DDC flange), `Y ∈ [344, 372]`, `Z ∈ [12, 224]` | Flush on `DATUM_HAZNE_MOUNT` (`Y = 344.0`), `≥ 2 mm` clearance (`4.75 mm` to Shell A) | **PASS** |
| **Wetted Materials** | **Cast PMMA (GS)** + **EPDM 70A** O-rings + **A2/304 Stainless** fasteners | Zero aluminium; NO extruded PMMA | **PASS** |
| **NX Clearance Check** | **0 Hard clashes** vs `ENV-08_ddc_pump`, `ENV-06_rad_st30_280`, `ENV-03_sfx_l_psu` | `0` Hard clashes (2 expected mating `Touch` pairs) | **PASS** |
| **NX Geometry Health** | `HAZNE-001` & `HAZNE-002`: `1` solid each, `body_ok=True`, `feature_errors={}` | Clean native NX solids + AP242 STEP roundtrip (`rel ≤ 1.54e-7`) | **PASS** |
| **Hydraulic ΔP @ 2.0 L/min** | **`0.6364 kPa`** (`0.092 PSI`) | **≤ 1.50 kPa** (binding `#5` budget) | **PASS (57.6% margin)** |
| **Hydraulic ΔP @ 3.70 L/min** | **`2.1153 kPa`** (`0.307 PSI`) | Quiet 3000 RPM operating point (`#5` nominal `2.04 kPa`) | **PASS** |
| **O-Ring Squeeze & Fill** | **`25.0%` compression**, **`79.0%` rect / `79.6%` filleted fill** | Parker/ISO 3601-2: `20–30%` squeeze, `≤ 85%` fill | **PASS** |
| **Gravity Air-Trap Reservoir** | `Z ∈ [162, 211 mm]`, **`47.0 mL`** upper chamber (`58.1 mL` w/ column) | Strictly above ST30 280 (`Z_max = 168 mm` → `+43 mm` headroom) + internal baffle | **PASS** |

### Assembly Isometric & Channel Map

![Hazne Assembly Isometric](img/hazne_iso.png)

![Hazne Front Channel Map and Exploded Assembly](img/hazne_channels.png)

---

## 2. Channel Map & Port-to-Port Routing Table

All internal channels are CNC-milled into the front sealing face (`Y = 364.0 mm`) of `SRN-S1-HAZNE-001` at **`10.0 mm` wide × `8.0 mm` deep (`A = 80.0 mm²`, `D_h = 8.889 mm`)** with **`R ≥ 5.0 mm`** filleted turns. The topology is **100% planar (zero channel crossings)** across 4 isolated pressure zones sealed by individual ISO 3601-2 O-ring grooves.

| Port / Feature | Face | Global `(X, Y, Z)` (mm) | Thread / Spec | Connects To (Internal) | External Loop Hose / Component |
|---|---|---|---|---|---|
| **Top Fill** | Top (`+Z`) | `(-5.0, 354.5, 224.0)` | G1/4 BSPP (`Ø11.8` drill, `Ø20` boss) | Top Reservoir (`Z = 162..211`) | `ENV-09c` low-profile G1/4 plug (`8 mm` clearance to Top Shell) |
| **Bottom Drain** | Bottom (`-Z`) | `(+32.0, 354.5, 12.0)` | G1/4 BSPP + `Ø6` riser | Flooded Downcomer bottom (`Z = 55`) | `ENV-09c` G1/4 plug (`12 mm` clearance to Bottom Shell) |
| **DDC Mount** | Rear (`-Y`) | `(+37.0, 344.0, 55.0)` | `Ø46 × 4 mm` seat, `Ø40 × 8 mm` volute, `4× M4` on `50 × 50 mm` | Suction from Downcomer (`C4b`), tangential discharge to `C1` | Direct **Laing / Xylem DDC 4.2 PWM** (`ENV-08`, no separate top) |
| **`P1`** | Rear (`-Y`) | `(-10.0, 344.0, 38.0)` | G1/4 BSPP (`Ø11.8`, `Ø20` boss) | Circuit `C1` (DDC discharge) | Hose 1 (Chamber B) → **Kemer GPU Block inlet** |
| **`P2`** | Rear (`-Y`) | `(-10.0, 344.0, 128.0)` | G1/4 BSPP (`Ø11.8`, `Ø20` boss) | Circuit `C2` (`P2 → P3`) | Hose 2 (Chamber B) ← **Kemer GPU Block outlet** |
| **`P3`** | Rear (`-Y`) | `(+12.0, 344.0, 142.0)` | G1/4 BSPP (`Ø11.8`, `Ø20` boss) | Circuit `C2` (`P2 → P3`) | Hose 3 (Chamber A chase) → **Sütun CPU Block inlet** |
| **`P4`** | Rear (`-Y`) | `(+12.0, 344.0, 102.0)` | G1/4 BSPP (`Ø11.8`, `Ø20` boss) | Circuit `C3` (`P4 → P5`) | Hose 4 (Chamber A chase) ← **Sütun CPU Block outlet** |
| **`P5`** | Rear (`-Y`) | `(-30.0, 344.0, 61.0)` | G1/4 BSPP (`Ø11.8`, `Ø20` boss) | Circuit `C3` (`P4 → P5`) | Rad Jumper 5A (Chamber B) → **ST30 280 Rad lower port** |
| **`P6`** | Rear (`-Y`) | `(-30.0, 344.0, 131.0)` | G1/4 BSPP (`Ø11.8`, `Ø20` boss) | Circuit `C4a` → Top Reservoir | Rad Jumper 5B (Chamber B) ← **ST30 280 Rad upper port** |

> **Air-trap physics:** Radiator return enters via `P6` (`Z = 131 mm`, aligned with the ST30 280's upper port) and rises `31 mm` straight into the left side of the **Top Reservoir (`Z = 162..211 mm`)**. An integral `5.0 mm` PMMA baffle (`X ∈ [18, 23], Z ∈ [174, 211]`) forces coolant downward through a `12 × 14 mm` under-pass (`Z ∈ [162, 174]`) before entering the straight vertical **Flooded Downcomer (`X = +32, Z = 162 → 55`)** feeding the DDC suction eye. Entrained air floats immediately to the top air pocket under the fill plug and cannot re-enter the pump.

---

## 3. Hydraulic ΔP Verification (`#5` Binding Budget)

Evaluated with [`cad/nx/hazne/hazne_hydraulics.py`](../cad/nx/hazne/hazne_hydraulics.py) using distilled water at `35 °C` (`ρ = 994.0 kg/m³`, `μ = 0.720 mPa·s`, `ε = 2.0 µm` CNC cast PMMA, Haaland Darcy friction factor + Idelchik/MLL minor-loss coefficients `K_bend = 0.55`, `K_port = 0.50`):

| Circuit | Route | Cross-Section (`mm`) | Length (`mm`) | `K_minor` | ΔP @ `2.0 L/min` (`kPa`) | ΔP @ `3.70 L/min` (`kPa`) |
|---|---|---|---:|---:|---:|---:|
| **`C1`** | DDC Volute → `P1` (Kemer in) | `10.0 × 8.0` | `48.0` | `1.05` | `0.1112` | `0.3712` |
| **`C2`** | `P2` (Kemer out) → `P3` (Sütun in) | `10.0 × 8.0` | `40.0` | `1.55` | `0.1516` | `0.5096` |
| **`C3`** | `P4` (Sütun out) → `P5` (Rad in) | `10.0 × 8.0` | `87.0` | `1.55` | `0.1714` | `0.5715` |
| **`C4a`** | `P6` (Rad out) → Top Reservoir | `10.0 × 8.0` | `31.0` | `1.00` | `0.0998` | `0.3338` |
| **`C4b`** | Reservoir → Downcomer → DDC eye | `10.0 × 8.0` | `107.0` | `0.90` | `0.1024` | `0.3292` |
| **Total Hazne** | **All 4 internal circuits** | **Min `80.0 mm²`** | **`313.0`** | **`6.05`** | **`0.6364 kPa`** (`0.092 PSI`) | **`2.1153 kPa`** (`0.307 PSI`) |

- **Binding `#5` acceptance check (`≤ 1.50 kPa` @ `2.0 L/min`):** **`0.6364 kPa ≤ 1.50 kPa` → PASS (`57.6%` safety margin!)**.
- At `1.0 GPM` (`3.785 L/min`), total Hazne ΔP is **`2.2115 kPa`** (`0.321 PSI`), matching the `#5` nominal estimate (`2.13 kPa`).

---

## 4. Static Face-Seal O-Ring Sizing (Parker / ISO 3601-2)

- **Cord specification:** `Ø2.00 ± 0.08 mm` peroxide-cured **EPDM 70 Shore A** (distilled water + ethylene glycol / biocide compatible; zero swelling, zero stress-cracking interaction with cast PMMA).
- **Machined gland dimensions (Datum A, `Y = 364.0 mm`):**
  - Groove width: **`b = 2.65 +0.10 / -0.00 mm`**
  - Groove depth: **`h = 1.50 ± 0.05 mm`**
  - Bottom corner radius: **`R_max = 0.25 mm`**
  - Mating cover flatness & finish: **Flatness `≤ 0.05 mm`, `Ra ≤ 0.8 µm`**
- **Compression (squeeze):**
  $$\text{Squeeze} = \frac{d_2 - h}{d_2} = \frac{2.00 - 1.50}{2.00} = 25.0\% \quad (\text{Parker static face-seal target: } 20\%–30\%)$$
- **Gland fill:**
  $$A_{\text{cord}} = \pi (1.00)^2 = 3.1416\text{ mm}^2, \quad A_{\text{groove}} = 2.65 \times 1.50 = 3.9750\text{ mm}^2$$
  $$\text{Gland Fill (rect)} = 79.03\%, \quad \text{Gland Fill (w/ } R0.25\text{ fillets)} = 79.57\% \quad (\text{Parker limit: } \le 85\%)$$

---

## 5. O-Ring & Fastener BOM

### 5.1 O-Ring & Seal BOM

| Item | Zone / Location | Material | Cross-Section | Cut Cord / O-Ring Size | Qty | Notes |
|---|---|---|---:|---|---:|---|
| `OR-01` | Zone A (Reservoir + `P6` + Downcomer) | EPDM 70A | `Ø2.0 mm` | `460 mm` vulcanized cord loop (or spliced w/ Loctite 406) | 1 | Continuous perimeter around reservoir & downcomer |
| `OR-02` | Circuit `C2` (`P2 → P3`) | EPDM 70A | `Ø2.0 mm` | `135 mm` cord loop (`ID ~43 mm` O-ring) | 1 | Isolates GPU→CPU channel |
| `OR-03` | Circuit `C3` (`P4 → P5`) | EPDM 70A | `Ø2.0 mm` | `228 mm` cord loop (`ID ~72 mm` O-ring) | 1 | Isolates CPU→Rad channel |
| `OR-04` | Circuit `C1` (DDC → `P1`) | EPDM 70A | `Ø2.0 mm` | `126 mm` cord loop (`ID ~40 mm` O-ring) | 1 | Isolates high-pressure DDC discharge |
| `OR-05` | DDC Pump Volute Seat (`Ø46 mm`) | EPDM 70A | Factory DDC | Stock Laing/Xylem DDC housing O-ring (`Ø46 mm`) | 1 | Supplied with DDC 4.2 PWM motor |

### 5.2 Fastener & Plug BOM

| Item | Function | Standard / Spec | Material | Qty | Torque Limit |
|---|---|---|---|---:|---:|
| `SCR-01` | Front cover (`HAZNE-002`) → Manifold (`HAZNE-001`) | **DIN 912 / ISO 4762 M4 × 16 mm** SHCS | A2-70 Stainless | 16 | **`0.70 N·m`** (star pattern!) |
| `SCR-02` | DDC Pump (`ENV-08`) → Manifold rear (`50 × 50 mm`) | **DIN 912 M4 × 25 mm** SHCS + M4 nylon washer | A2-70 Stainless | 4 | **`0.80 N·m`** |
| `SCR-03` | Manifold rear → Spine (`TONOZ-001`) front flange | **ISO 7380-1 M4 × 8 mm** button head | A2-70 Stainless | 4 | **`0.70 N·m`** |
| `PLG-01` | Top Fill (`Z = 224`) & Bottom Drain (`Z = 12`) | **G1/4 BSPP low-profile hex plug** w/ EPDM O-ring (`ENV-09c`) | Nickel-plated Brass | 2 | Hand-tight + ¼ turn |

> **CRITICAL PMMA HANDLING RULE:** Never clean cast PMMA with isopropyl alcohol (IPA), acetone, or ethanol — alcohol induces immediate stress crazing around tapped holes. Clean only with distilled water + mild dish soap. Anneal `HAZNE-001` and `HAZNE-002` at **80 °C for 2 hours** (cool at `≤ 15 °C/h`) immediately after CNC machining and tapping.

---

## 6. Dry-Air Leak Test Procedure (`0.50 bar`)

Perform **before** introducing any coolant into the system:

1. **Bench Pre-Test (Hazne + DDC sub-assembly):**
   - Assemble `HAZNE-001`, `HAZNE-002`, `OR-01`–`OR-05`, and `ENV-08` DDC pump; torque the 16× M4 cover screws in an alternating star pattern in two passes (`0.35 N·m`, then `0.70 N·m`).
   - Seal `P1`–`P6` and Bottom Drain with G1/4 O-ring test plugs (`ENV-09c`).
   - Thread a calibrated air leak tester (e.g., EK-Loop / Dr. Drop, `0–1.0 bar` gauge) into the Top Fill G1/4 port.
   - Pressurize slowly with dry air to **`0.50 bar` (`50 kPa` / `7.25 PSI`)** — **do not exceed `0.60 bar`** (DDC pump top & radiator factory test ceiling is `0.80 bar`).
   - Close isolation valve, wait `2 min` for thermal stabilization, then start a **`15 minute` hold timer**.
   - **Pass criteria:** Gauge pressure drop **`ΔP ≤ 0.01 bar`** over `15 minutes` (needle visually stationary).
2. **Full-Loop Pre-Fill Test (inside Tonoz chassis):**
   - Connect all hoses to Kemer, Sütun, and ST30 280 radiator; pressurize via Top Fill port to **`0.35–0.50 bar`** and hold **`15 minutes`** with **`ΔP ≤ 0.01 bar`**.

---

## 7. Vertical Fill & Air-Bleed Procedure

Because SARNIÇ S1 operates in a fixed vertical orientation (`gravity = -Z`) with Hazne's reservoir strictly at the highest point (`Z = 162..211 mm`, `+43 mm` above the radiator):

1. **Initial Gravity Fill:** Remove Top Shell (`TONOZ-004`) and Top Fill G1/4 plug (`Z = 224`). Attach a G1/4 fill funnel/bottle to the top port. Pour distilled water + biocide/inhibitor slowly until the Top Reservoir fills to `Z ≈ 205 mm` — gravity immediately floods the vertical downcomer and DDC impeller eye (`Z = 55`).
2. **Pump Priming (Never Run DDC Dry!):** Disconnect motherboard 24-pin (use PSU jumper) so only the DDC pump is powered (`100% PWM` = `4500 RPM` when PWM pin is open). Bump pump power ON for `2–3 s` until reservoir level drops to `Z ≈ 175 mm`, then switch OFF and refill to `Z ≈ 205 mm`. Repeat `3–4` cycles until the loop is continuous.
3. **High-Flow Bleed:** Run DDC at `100% PWM` (`4500 RPM`) for `10 minutes` with Top Fill plug loosely seated (vented). Gently tilt the chassis `±15°` fore/aft twice to release any micro-bubbles from the horizontal ST30 280 radiator end tanks; bubbles exit via `P6` (`Z = 131`) straight up into the baffled Top Reservoir.
4. **Top-Off & Seal:** Drop DDC to quiet operating speed (`3000 RPM`), top up reservoir level to `Z = 200 mm` (leaving `~10 mm` thermal expansion air cushion below the fill port), install `ENV-09c` G1/4 plug, and verify zero weeping under `30 min` thermal soak.
5. **Draining:** Place a catch tray under the Bottom Drain G1/4 port (`Z = 12 mm`), crack the Top Fill plug to break vacuum, and open the Bottom Drain plug to empty the reservoir, downcomer, and DDC volute cleanly.
