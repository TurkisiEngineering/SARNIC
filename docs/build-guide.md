# SARNIÇ S1 (`SRN-S1`) — Complete Build, Leak-Test & Commissioning Guide

> **Release:** `v0.9-rc1` · **Licence:** Apache-2.0 (CAD, scripts, and documentation)  
> **Master BOM:** [`release/bom/SRN-S1_BOM.csv`](../release/bom/SRN-S1_BOM.csv)  
> **Sheet Metal Drawings & DXFs:** [`release/pdf/SRN-S1-TONOZ_bend_drawings.pdf`](../release/pdf/SRN-S1-TONOZ_bend_drawings.pdf) · [`release/dxf/`](../release/dxf/)  
> **Machined Drawings:** [`SRN-S1-HAZNE-001_drawing.pdf`](../release/pdf/SRN-S1-HAZNE-001_drawing.pdf) · [`SRN-S1-SUTUN-001_drawing.pdf`](../release/pdf/SRN-S1-SUTUN-001_drawing.pdf) · [`SRN-S1-KEMER-001_drawing.pdf`](../release/pdf/SRN-S1-KEMER-001_drawing.pdf)

---

## 1. Pre-Build Safety & Fabrication Checks

Before starting assembly, verify these four binding engineering rules:

1. **ZERO Aluminium in the Liquid Loop:** All wetted parts MUST be **C11000 copper, brass, nickel-plated brass, cast PMMA (GS), POM-C acetal, or EPDM/FKM**. Never substitute an aluminium radiator or aluminium fittings.
2. **Cast PMMA Handling (Hazne & Kemer Top):**
   - Use **cast PMMA (GS)** only — never extruded acrylic.
   - Confirm machined PMMA parts were **annealed at 80 °C for 2 hours** (cooled at `≤ 15 °C/h`) after CNC milling and G1/4 tapping.
   - **NEVER clean PMMA with isopropyl alcohol (IPA), ethanol, or acetone** — alcohol causes immediate stress crazing around tapped threads. Use only distilled water and mild dish soap.
3. **Kemer GPU Block `v0.1` Status (`#9` Dependency):** `SRN-S1-KEMER-001..004` are currently `v0.1 PRELIMINARY` pending physical RTX 5070 FE PCB teardown measurements (`#9`). Do **not** CNC-cut copper for Kemer until the 10 NX master expressions in [`docs/kemer.md`](kemer.md#7-checklist-10-nx-master-expressions-to-update-after-physical-9-teardown) are updated from physical measurements.
4. **Required Tools:**
   - Arbor press (for PEM self-clinching hardware), calibrated torque screwdriver (`0.3–1.2 N·m`), hex drivers (`2.0 / 2.5 / 3.0 mm`), `#2` Phillips.
   - Calibrated dry-air loop leak tester (`0–1.0 bar` gauge, G1/4 male thread, e.g., EK-Loop / Dr. Drop).
   - Digital multimeter (low-ohm continuity mode for PE grounding verification).
   - 24-pin ATX PSU jumper plug (for pump-only fill/bleed).

---

## 2. Order of Assembly

SARNIÇ S1 (`183.5 × 379.0 × 235.0 mm = 16.34 L`) builds from the central structural spine outward in **8 sequential stages**. Refer to [`docs/assembly.md`](assembly.md) for Tonoz fastener locations and [`docs/cabling.md`](cabling.md) for exact 3D cable routing channels.

### Stage 1 — PEM Self-Clinching Hardware Press-Fit
- If Tonoz panels are powder-coated or anodized, verify **Ø8.0 mm circular unpainted masking pads** (or clear MIL-DTL-5541 Type II Class 3 conductive chromate) around every PEM hole and structural M3 boss.
- Press-fit all PEM hardware square and flush using an arbor press:
  - **`TONOZ-001` Spine:** `4× PEM SOA-632-8` standoffs (`Ø5.41 +0.08/-0` holes, `+X` Chamber A side for Mini-ITX `C/F/H/J`), `16× PEM CLA-M3-1` nuts (`Ø4.22 +0.08/-0`), `1× PEM FHA-M3-8` primary PE ground stud (`Ø3.00 +0.08/-0`).
  - **`TONOZ-003` Rear Plate:** `1× PEM CLA-M3-1` (GPU bracket).
  - **`TONOZ-004` Shell A:** `4× PEM CLA-M3-1`.
  - **`TONOZ-005` Shell B:** `12× PEM CLA-M3-1` (feet, radiator bracket, shell interlock).
  - **`TONOZ-008` Small Bracket:** `1× PEM CLA-M3-1` (bare-metal PE lug).

### Stage 2 — Spine & Internal Brackets (`TONOZ-001`, `006`, `008`)
1. Bolt `TONOZ-008` (Riser Clamp / 2.5" SSD / Ground Lug) to `TONOZ-001` Spine (Chamber A side) using `4× ISO 7380-1 M3 × 6` screws + `4× M3 × 1.6 mm` unpainted Al conductive spacers (clears Spine bottom `R1.5` bend fillet).
2. Route the **`180 mm` PCIe 4.0 x16 double-reverse riser** (`CBL-08`) through the Spine bottom arch (`Y ∈ [40, 160], Z ∈ [0, 20]`, maintaining `R ≥ 10.0 mm`) and loosely secure to `TONOZ-008` (`112 mm` pitch).
3. Mount optional 2.5" SATA SSD to `TONOZ-008` SFF-8223 side holes (`76.6 mm` pitch).
4. Bolt the SFX or SFX-L PSU (`750–850 W` ATX 3.1) to `TONOZ-006` using `4× #6-32 × 6` screws (fan facing `+X`, bare-metal contact for PE bonding). Pre-attach modular cables (`CBL-02` 24-pin, `CBL-03` 8-pin EPS, `CBL-04` 12V-2x6, `CBL-05A` DDC 12V), then fasten `TONOZ-006` onto `TONOZ-001` Spine (`4× M3 × 6` + serrated lock washers).

### Stage 3 — Hazne Distro / Reservoir & DDC 4.2 PWM (`HAZNE-001`, `002`)
1. Seat all 4× `Ø2.0 mm` peroxide-cured **EPDM 70A** O-ring cords (`OR-01`–`OR-04`) cleanly into the `2.65 × 1.50 mm` machined grooves on `HAZNE-001` (`25%` squeeze).
2. Align `HAZNE-002` front cover and torque the `16× DIN 912 M4 × 16` A2 stainless screws in an **alternating star pattern** in two passes: `0.35 N·m`, then **`0.70 N·m`** max.
3. Seat the factory DDC `Ø46 mm` O-ring (`OR-05`) into the `HAZNE-001` rear volute and bolt the bare **Laing/Xylem DDC 4.2 PWM** motor (`50 × 50 mm` pattern) using `4× DIN 912 M4 × 25` + M4 nylon washers at **`0.80 N·m`**.
4. **Bench Pre-Test:** Plug `P1`–`P6` and Bottom Drain with G1/4 O-ring plugs, pressurize Hazne + DDC to `0.50 bar` for `15 min` (`ΔP ≤ 0.01 bar`), then remove test plugs and install the `4× G1/4 rotary 90°` (`P1`–`P4`) and `2× G1/4 straight` (`P5`, `P6`) fittings.
5. Mount Hazne onto the `TONOZ-001` Spine front edge (`Y = 344.0 mm`) with `4× ISO 7380-1 M4 × 8` (`0.70 N·m`).

### Stage 4 — Sütun CPU Block & Mini-ITX Motherboard (`SUTUN-000`)
1. Assemble `SUTUN-001` copper base, `Ø56.7 × 2.0 mm` EPDM 70A O-ring, and `SUTUN-002` POM-C top housing (`4× M3 × 16` SHCS @ `0.6–0.8 N·m` cross pattern). Slide on either `SUTUN-003` (AM5 `90×54`) or `SUTUN-004` (LGA1851 `78×78`).
2. Install CPU, DDR5 DIMMs, and M.2 NVMe SSD(s) onto the Mini-ITX board. Apply non-conductive TIM (`PTM7950` / paste) and mount Sütun using the 4× spring-loaded shoulder thumbscrews in an **X-pattern** (`1/2`-turn increments until shoulder stop: `380 N` AM5 / `420 N` LGA1851).
3. Thread `2× G1/4 rotary 90°` fittings (`≤ 30 mm` height) into Sütun ports (swiveled `+Y` inlet / `-Y` outlet).
4. Mount the Mini-ITX board onto the `4× PEM SOA-632-8` standoffs on `TONOZ-001` Spine (`4× #6-32 × 6` screws) and seat the PCIe 4.0 riser male connector into the x16 slot.

### Stage 5 — Kemer 1-Slot GPU Block & RTX 5070 FE (`KEMER-000`)
> *Note: Proceed only after `#9` physical PCB measurements are locked.*
1. Apply PTM7950 / non-conductive paste on the GB205 die and place the specified soft silicone thermal pads on the `6× GDDR7` modules, `12-phase VRM`, and rear backplate zones ([`docs/kemer.md`](kemer.md#3-thermal-pad-thickness-table-per-zone)).
2. Assemble `KEMER-001` coldplate, `Ø138 × 2.0 mm` EPDM O-ring, `KEMER-002` top housing, `KEMER-003` dry-side AL5052 backplate, and `KEMER-004` 1-slot 304SS I/O bracket. Tighten the `4× M2.5` die spring screws **diagonally (`1 → 3 → 2 → 4`)** in `1/2`-turn increments until shoulder stop (`~194 N` total die load).
3. Install `2× G1/4 straight` compression fittings on Kemer's axial front ports (`Y = 242 mm`).
4. Attach `4× 12 mm` feet to `TONOZ-005` Shell B, bolt the `TONOZ-001` Spine sub-assembly to Shell B (`4× M3 × 6`), and install `TONOZ-003` Rear End Plate (with Mini-ITX I/O shield snapped in).
5. Seat the GPU into the Chamber B PCIe riser socket, align `KEMER-004` into `TONOZ-003` (`1× #6-32` screw), and plug in **`CBL-04` 12V-2x6** — verify a strict **`≥ 35 mm` straight exit** along the recessed `+45°` connector before any bend.

### Stage 6 — Alphacool ST30 280 Radiator, Dual 140 mm Fans & EPDM Tubing
1. Mount `2× 140 × 25 mm` high-static-pressure PWM fans (pushing `+X` inward) onto `TONOZ-007` Radiator Bracket and the **Alphacool ST30 280** radiator using `8× ISO 7380-1 M3 × 30` screws. **CRITICAL:** verify screw penetration into the radiator threads is **`≤ 5.0 mm`** to avoid puncturing the copper water tubes!
2. Connect the fan PWM Y-splitter (`CBL-06A/B`) routed along the bottom Chamber B channel (`Z = 14 mm`).
3. Lower the radiator/fan assembly into Chamber B and bolt `TONOZ-007` bottom flange to `TONOZ-005` Shell B (`4× M3 × 6`). Confirm `5.68 mm` fan-to-Shell-B standoff and `20.0 mm` exhaust plenum to Kemer.
4. Cut and install all **6× `Ø13/10 mm` EPDM hose runs** (`~0.85 m` total, all bends `R ≥ 45 mm`):
   - **Hose 1 (`~105 mm`):** Hazne `P1` (`Z=38`) → Kemer lower inlet (`Z=56`)
   - **Hose 2 (`~105 mm`):** Kemer upper outlet (`Z=98`) → Hazne `P2` (`Z=128`)
   - **Hose 3 (`~265 mm`):** Hazne `P3` (`Z=142`) → over PSU (`Z=216`) → Sütun inlet
   - **Hose 4 (`~285 mm`):** Sütun outlet → under PSU (`Z=34`) → Hazne `P4` (`Z=102`)
   - **Rad Jumper 5A (`~38 mm`):** Hazne `P5` (`Z=61`) → ST30 280 lower port (`Z=61`)
   - **Rad Jumper 5B (`~38 mm`):** ST30 280 upper port (`Z=131`) → Hazne `P6` (`Z=131`)

### Stage 7 — Electrical, Front/Rear I/O & Cable Dress (`CBL-01`–`07B`)
1. Mount the **Schurter `6100-3` IEC C14 inlet** (`2× M3 × 6`) into `TONOZ-003` Rear Plate. Route `CBL-01` (`3×16 AWG` AC mains) along the upper Chamber A spine channel (`X=14, Z=219`) to the PSU C13 inlet, and bolt its **16 AWG green/yellow PE ring terminal** to the `TONOZ-008` / `TONOZ-001` bare-metal PE ground lug with a **DIN 6798 external-tooth star washer**.
2. Connect `CBL-02` (24-pin ATX, `165 mm`), `CBL-03` (8-pin EPS, `395 mm`), `CBL-05A` (DDC 12V, `110 mm`), `CBL-05B` (DDC PWM → `AIO_PUMP`, `315 mm`), and `CBL-06A` (Radiator fans → `CHA_FAN`, `300 mm`).
3. Mount the `Ø16 mm` **E-Switch PV6** vandal switch and **panel USB-C Type-E** bulkhead into `TONOZ-002` Front End Plate, route `CBL-07A` (`F_PANEL`) and `CBL-07B` (`USB 3.2 Type-E Key-A`) through the upper Spine pass-through (`Y ∈ [165, 185], Z ∈ [184, 214]`), and fasten `TONOZ-002` to Shell B.

### Stage 8 — Leak Test, Fill/Bleed & Close Shell A (`TONOZ-004`)
1. Complete **Section 3 (Dry-Air Leak Test)** and **Section 4 (Vertical Fill & Bleed)** with `TONOZ-004` Shell A removed for full visual access.
2. Lower `TONOZ-004` Shell A over Chamber A / Top, engaging both `12 mm` return flanges, and secure all remaining `ISO 7380-1 M3 × 6` screws (Spine top flange, Shell B top/bottom flanges, Front/Rear perimeters) with star lock washers on unpainted bonding pads.

---

## 3. Dry-Air Leak Test Procedure (`0.50 bar` / 30 Minutes)

Perform this test on the **completely dry loop** before adding a single drop of coolant:

1. Verify `Bottom Drain` (`Z = 12 mm`) is sealed with its G1/4 low-profile O-ring plug (`ENV-09c`) and all 10 compression collars are finger-tight.
2. Thread a calibrated dry-air leak tester (`0–1.0 bar` gauge) into the **Hazne Top Fill G1/4 port (`Z = 224 mm`)**.
3. Pump dry air slowly to **`0.50 bar` (`7.25 PSI` / `50 kPa`)** gauge pressure.
   - **WARNING:** Do **NOT** exceed **`0.60 bar`** (Alphacool ST30 280 & DDC factory test ceiling is `0.80 bar`).
4. Close the tester isolation valve, wait **2 minutes** for air temperature inside the loop to stabilize, note the exact starting gauge reading, and start a **30-minute hold timer**.
5. **Soapy-Water Inspection:** While pressurized at `0.50 bar`, brush a mild dish-soap + distilled-water solution around every G1/4 fitting (`P1`–`P6`, Sütun, Kemer, ST30 280, Bottom Drain) and along the entire `HAZNE-001` / `HAZNE-002` PMMA cover seam. Look for any micro-bubbles; wipe dry with a clean damp distilled-water cloth (**NEVER use IPA on PMMA**).
6. **Acceptance Criterion:**
   - **PASS:** Pressure drop **`≤ 0.02 bar`** over **30 minutes** with zero bubbles on soapy-water inspection.
   - **FAIL:** Any drop `> 0.02 bar` — locate the leak with soapy water, re-seat the fitting O-ring or re-torque cover screws (`0.70 N·m` star pattern), and repeat the full 30-minute hold until PASS.

---

## 4. Vertical Fill & Air-Bleed Procedure

SARNIÇ S1 operates in a **fixed vertical orientation (`gravity = -Z`)**. Hazne's top reservoir (`Z = 162..211 mm`) sits **`+43 mm` strictly above** the ST30 280 radiator (`Z_max = 168 mm`), acting as a natural gravity air-trap above the flooded DDC impeller (`Z = 55 mm`).

1. **Isolate Motherboard Power (PSU Jumper):** Unplug the **24-pin ATX**, **8-pin EPS**, and **12V-2x6** cables from the motherboard and GPU. Attach a **24-pin ATX jumper plug** to the PSU so ONLY the **DDC pump (`CBL-05A`)** receives 12 V power. Leave the DDC 4-pin PWM plug (`CBL-05B`) disconnected so the pump defaults to `100% PWM` (`4,500 RPM`) for high-velocity bleeding.
2. **Initial Gravity Fill:** Remove `TONOZ-004` Shell A and the Top Fill G1/4 plug (`Z = 224 mm`). Thread a G1/4 fill funnel or squeeze-bottle nozzle into the top port. Slowly pour clear distilled water + corrosion inhibitor/biocide (e.g., Aquacomputer DP Ultra Clear) until the Top Reservoir reaches `Z ≈ 205 mm`. Gravity will immediately flood the vertical downcomer and DDC impeller eye.
3. **Pump Priming — NEVER RUN DDC DRY:**
   - Flip the PSU rear rocker switch ON for **`2–3 seconds`** to push coolant into Kemer and Sütun; switch OFF immediately before the reservoir level drops below `Z = 175 mm`.
   - Refill Top Reservoir to `Z ≈ 205 mm` and repeat **3–4 bump cycles** until continuous return flow enters `P6` (`Z = 131 mm`).
4. **Tilt-Bleed Cycles:**
   - Run the DDC continuously at `100% PWM` (`4,500 RPM`) for **10–15 minutes** with the Top Fill port loosely vented.
   - Gently tilt the chassis **`±15°` fore/aft** and **`±15°` left/right** three times while the pump runs to purge trapped air pockets from the horizontal ST30 280 radiator end tanks and microfin arrays.
   - Watch bubbles rise from `P6` into the baffled Top Reservoir (`Z = 162..211 mm`), where the `5.0 mm` internal baffle prevents air from being drawn back down into the DDC suction eye.
5. **Final Level & Seal:**
   - Top off coolant to `Z = 200 mm` (leaving a `~10 mm` thermal-expansion air cushion below the fill port).
   - Install the G1/4 low-profile stop plug (`ENV-09c`, hand-tight + ¼ turn) and run a 30-minute circulation check with paper towels tucked under every fitting to verify zero weeping.
   - Power off PSU, remove the 24-pin jumper, and reconnect 24-pin ATX, 8-pin EPS, 12V-2x6, and `CBL-05B` (`AIO_PUMP`).

---

## 5. EMI / Protective Earth (PE) Grounding Continuity Check

Before plugging the IEC C14 AC mains cord into wall power (Class I safety requirement):

1. Set a digital multimeter to **low-resistance (`Ω`) continuity mode** and zero/note lead resistance.
2. Place Probe 1 firmly on the **center Protective Earth (PE) pin** of the rear Schurter `6100-3` IEC C14 inlet.
3. Touch Probe 2 to an unpainted screw head / edge on **every** conductive Tonoz panel and chassis element:
   - `TONOZ-001` Spine & `TONOZ-008` Ground Lug
   - `TONOZ-002` Front End Plate & `TONOZ-003` Rear End Plate
   - `TONOZ-004` Shell A (Top + Side A) & `TONOZ-005` Shell B (Bottom + Side B)
   - `TONOZ-006` PSU Bracket, `TONOZ-007` Radiator Bracket, and SFX PSU outer housing
4. **Acceptance Criterion:** Every reading MUST measure **`< 0.5 Ω`** (nominal target **`< 0.1 Ω`**). If any panel reads `> 0.5 Ω` or open circuit, inspect the `Ø8 mm` finish-masking pads and DIN 6798 star washers at that joint before energizing AC mains.

---

## 6. First-Boot & Commissioning Checklist

Once dry-air leak test, fill/bleed, and `< 0.5 Ω` PE continuity checks have all **PASSED**:

- [ ] **Visual Power-On Check:** Power on system; confirm DDC tachometer reports RPM on `AIO_PUMP`, both 140 mm fans spin smoothly pushing air inward (`+X`) through Side B, and zero coolant bubbles are recirculating through the DDC.
- [ ] **BIOS CPU Power Ceiling (`170 W` Sustained):**
  - *AMD Ryzen 9 9950X / 9950X3D:* Enable PBO Manual → set **`PPT = 170 W`** (retains ~95–98% multi-thread throughput while cutting 30–60 W of waste heat).
  - *Intel Core Ultra 7 265K / 9 285K:* Set **`PL1 = PL2 = 170 W`**.
  - *AMD Ryzen 7 9800X3D:* Stock (`162 W` PPT) — no clamp required.
- [ ] **DDC 4.2 PWM Quiet Curve (`AIO_PUMP` header):**
  - Set steady quiet operating speed to **`3,000 RPM`** (~35–40% PWM duty cycle → **`3.59 L/min`** / `0.95 GPM` nominal flow, `17.77 kPa` total loop ΔP, `1.69 °C` loop ΔT at 420 W).
  - Optional safety ramp: ramp linearly to `4,000 RPM` only if coolant exceeds `48 °C`.
- [ ] **Coolant-Temperature Fan Curve (`CHA_FAN` header, 2× 140 mm push fans):**
  - Bind fan curve to the 10 kΩ NTC coolant sensor (`BUY-LC-009`) rather than noisy CPU core spikes:
    - `≤ 32 °C` coolant → **`800 RPM`** (~19.5 dBA, near-silent idle / light CAD)
    - `45 °C` coolant → **`1,380 RPM`** (~32 dBA, holds `ΔT = 20 °C` at 420 W sustained)
    - `≥ 50 °C` coolant → **`1,800 RPM`** (~41 dBA, hot-room / summer safety headroom)
  - **Hard Coolant Limit:** Never exceed **`60 °C`** coolant temperature (Laing DDC motor & cast PMMA softening ceiling).
- [ ] **30-Minute Thermal Soak Verification:**
  - **Typical CAD Workload (`~200 W`):** Confirm steady-state coolant **`ΔT ≤ 10 °C`** above ambient at `≤ 1,300 RPM`.
  - **Worst-Case Combined Burn-In (`420 W` = 250 W GPU + 170 W CPU):** Confirm steady-state coolant **`ΔT ≤ 20 °C`** above ambient (`≤ 45 °C` coolant at `25 °C` room temp) at `≤ 1,500 RPM`, with zero thermal throttling and zero weeping.
