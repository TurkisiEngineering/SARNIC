#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1) — Phase 3 Packaging & Clearance Study (Issue #4)

Verifies exact 3D placement of every ENV-01..ENV-13 envelope, Spine, Shells,
Hazne distro/reservoir, and Sütun CPU block before building the Siemens NX
skeleton assembly SRN-S1-ASM-000_skeleton.prt.

Coordinate System (Case Frame, right-handed, mm):
  Origin (0, 0, 0) : Spine mid-plane (X=0), Rear End Plate inner face (Y=0),
                     Bottom Shell inner face (Z=0).
  +X : Width toward Chamber A (Board + Sütun + SFX/SFX-L PSU)
  -X : Width toward Chamber B (GPU 5070 FE + Kemer + ST30 280 Rad + 2x140 Fans)
  +Y : Depth from Rear End Plate (Y=0) toward Front End Plate (Y=D_inner)
  +Z : Height from Bottom Shell (Z=0) toward Top Shell (Z=H_inner); gravity = -Z.
"""
import json
import math
import os
import sys

# --- Master Packaging Dimensions (all mm) ---
T_SHEET = 1.5          # AL5052-H32 primary sheet thickness
T_SPINE = 1.5          # Spine thickness: X in [-0.75, +0.75]
W_CHAMBER_A = 74.0     # Clear internal width X in [+0.75, +74.75]
W_CHAMBER_B = 105.0    # Clear internal width X in [-105.75, -0.75]
D_INNER = 376.0        # Clear internal depth Y in [0, 376.0]
H_INNER = 232.0        # Clear internal height Z in [0, 232.0]
H_FEET = 12.0          # Rubber/machined feet below bottom shell

OUTER_W = W_CHAMBER_A + T_SPINE + W_CHAMBER_B + 2 * T_SHEET   # 183.5 mm
OUTER_D = D_INNER + 2 * T_SHEET                               # 379.0 mm
OUTER_H = H_INNER + 2 * T_SHEET                               # 235.0 mm (247.0 w/ feet)
VOLUME_L = (OUTER_W * OUTER_D * OUTER_H) / 1e6

# --- Component Axis-Aligned Envelopes in Case Frame (xmin, xmax, ymin, ymax, zmin, zmax) ---
# Every box matches the exact transformed BBox of the corresponding ENV-xx .prt/.stp!
COMPONENTS = {
    # Structural chassis shells (for containment check, excluded from internal-vs-shell clash)
    "SPINE":             (-0.75, +0.75,   0.0,  330.0,   16.0, 232.0),  # Bottom 16 mm cutout for riser U-bend; front ends at Hazne (Y=330)

    # === CHAMBER A (+X: +0.75 .. +74.75) ===
    # ENV-01 Mini-ITX Board:
    #   ENV local: X_e (0..170 rear->front) -> +Y_case (0..170)
    #   ENV local: Y_e (0..170 PCIe->DIMM)  -> +Z_case (18..188)
    #   ENV local: Z_e (0..1.6 PCB, +Z comp)-> +X_case (7.10..8.70 PCB, +X into Chamber A)
    #   Standoffs: 6.35 mm from Spine +X (+0.75) -> PCB bottom at X=7.10, PCB top at X=8.70
    #   I/O shroud max Z_e=42.21 -> X_max=49.31; DIMM zone max Z_e=46.6 -> X_max=53.70
    "ENV-01_BOARD":      (7.10,  53.70,   0.0,  170.0,   18.0, 190.62),

    # Sütun CPU Block + 2x G1/4 90-deg rotary fittings (placeholder envelope on CPU socket)
    #   PCB top X=8.70 + IHS 7.98 + Sütun 22.0 + ENV-09b rotary90 (30 mm actual / 35 mm env)
    #   Note: rotary90 fits inside X <= 73.7 (1.05 mm to shell) or 68.7 actual (6.05 mm to shell)
    "SUTUN_BLOCK_FITT":  (16.68, 69.00,  58.0,  138.0,   68.0, 148.0),

    # ENV-03 SFX-L PSU (worst-case 130 mm long; SFX 100 mm fits inside via slotted bracket)
    #   Mounted in front of board along +Y:
    #   ENV local: X_e (0..125 width)   -> +Y_case (178.0..303.0)  [8 mm gap from board!]
    #   ENV local: Y_e (0..130 length)  -> -Z_case (208.0..78.0)   [C14 exhaust face at Z=208 UP; modular face at Z=78 DOWN]
    #   ENV local: Z_e (0..63.5 height) -> +X_case (4.75..68.25)   [4.0 mm behind spine, 6.5 mm fan intake gap to Shell A at X=74.75!]
    "ENV-03_SFX_L_PSU":  (4.75,  68.25, 178.0,  303.0,   78.0, 208.0),
    #   30 mm modular cable breakout zone below PSU (Z in [48.0, 78.0]):
    "PSU_MODULAR_ZONE":  (4.75,  68.25, 178.0,  303.0,   48.0,  78.0),

    # ENV-10 IEC C14 Panel Inlet on Rear End Plate (Y=0) below board/rear corner
    #   Mounted on Rear End Plate Y=0, X in [16..64], Z in [200..223] (above Rear I/O aperture Z=190.6!)
    #   Rear keep-out extends +Y to 50 mm (X=[16,64], Y=[0,50], Z=[198,224])
    "ENV-10_C14_INLET":  (16.0,  64.0,    0.0,   50.0,  198.0, 224.0),

    # ENV-12b Optional 2.5" 7 mm SSD mounted on bottom floor under PSU cable zone
    "ENV-12b_DRIVE_2P5": (4.0,   73.85, 185.0,  285.0,    2.0,   9.0),

    # === CHAMBER B (-X: -105.75 .. -0.75) ===
    # ENV-04 RTX 5070 FE + 1-slot Kemer Water Block:
    #   ENV local: X_e (0..242 length) -> +Y_case (0..242.0; bracket inner face at Y=0)
    #   ENV local: Y_e (0..112 height) -> +Z_case (18.0..130.0; PCIe edge at Z=18, top at Z=130)
    #   ENV local: Z_e (-5.2..+15.12)  -> -X_case (backplate at X=-4.75, PCB at X=-9.95, Kemer front at X=-25.07)
    #   Clearance to Spine (-0.75): 4.0 mm!
    "ENV-04_GPU_KEMER":  (-25.07, -4.75,  0.0,  242.0,   18.0, 130.0),
    #   Recessed +45 deg 12V-2x6 35 mm straight cable keep-out (Z up to 163.6, Y in [134, 175]):
    "GPU_12V2X6_ZONE":   (-25.07, -4.75, 134.0, 175.0,  130.0, 165.0),

    # ENV-05 PCIe 4.0 Riser U-bend underneath Spine bottom edge (Z in [1.5, 18.0]):
    "ENV-05_RISER_BEND": (-15.0, +15.0,  45.0,  155.0,    1.5,  17.5),

    # ENV-06 Alphacool NexXxoS ST30 280mm Radiator (316 L x 144 W x 30 T):
    #   20.0 mm exhaust plenum between Kemer front (X=-25.07) and Radiator inner face (X=-45.07)!
    #   Radiator X in [-75.07, -45.07], Y in [4.0, 320.0] (ports at front Y=307.25!), Z in [24.0, 168.0]
    "ENV-06_RAD_ST30":   (-75.07, -45.07,  4.0, 320.0,   24.0, 168.0),

    # ENV-07 2x 140x25 mm Fans (intake through Shell B >=60% OAR):
    #   Mounted flush on outer face of Radiator: X in [-100.07, -75.07]
    #   Clearance to Shell B inner face (X=-105.75): 5.68 mm (>= 5.0 mm binding intake standoff!)
    "ENV-07_FAN_REAR":   (-100.07, -75.07, 17.5, 157.5,  26.0, 166.0),
    "ENV-07_FAN_FRONT":  (-100.07, -75.07,157.5, 297.5,  26.0, 166.0),

    # === FRONT ZONE (HAZNE + DDC + FRONT I/O) ===
    # Hazne layered cast PMMA distro plate + integrated top reservoir:
    #   Mounts on front edge of Spine (Y=330..366, 36 mm thick layered PMMA)
    #   Spans X in [-42.0, +48.0] (90 mm wide across spine!), Z in [12.0, 224.0] (212 mm tall!)
    #   - Top reservoir zone: Z in [155.0, 224.0] — HIGHEST POINT OF THE ENTIRE LOOP!
    #     (Fill port G1/4 plug on top Z=224 accessing Top Shell; Drain port G1/4 plug at Z=12!)
    "HAZNE_DISTRO_RES":  (-42.0, +48.0, 330.0,  366.0,   12.0, 224.0),

    # ENV-08 DDC Pump (62x62x38 mm) mounted directly to Hazne rear face (Y=330) in Chamber A front!
    #   Y in [306.0, 330.0]? Wait: DDC is 38 mm thick!
    #   Check Chamber A front gap: PSU ends at Y=303.0!
    #   If Hazne is at Y=[342.0, 372.0] (30 mm thick) -> gap Y=[303.0, 342.0] is 39.0 mm -> wait, tight!
    #   OR mount DDC on Hazne's Chamber B rear face? Radiator ends at Y=320.0 -> gap [320, 360] = 40 mm!
    #   EVEN BETTER: Look at Chamber A below PSU? No, DDC must be directly bolted to Hazne rear face!
    #   If D_INNER = 376 mm, Hazne is at Y in [344.0, 372.0] (28 mm thick layered PMMA: 12mm base + 10mm channel + 6mm cover?
    #   Actually 8mm channel + 8mm front + 12mm rear = 28 mm!), then DDC (38 mm) on Hazne rear face sits at Y in [306.0, 344.0]:
    #   3.0 mm clearance to PSU (Y=303.0), X in [+6.0, +68.0], Z in [24.0, 86.0] — FLOODED directly below reservoir!
    "ENV-08_DDC_PUMP":   (6.0,   68.0,  306.0,  344.0,   24.0,  86.0),

    # ENV-11a 16 mm Vandal Power Switch + ENV-11b Panel USB-C on Front End Plate (Y=376) in Chamber B front corner
    #   X in [-96, -52], Y in [340, 376], Z in [178, 220] (completely clear of Radiator Y<=320 and Hazne X>=-42!)
    "ENV-11a_SWITCH":    (-88.0, -68.0, 340.0,  376.0,  195.0, 215.0),
    "ENV-11b_USBC":      (-64.0, -48.0, 348.0,  376.0,  198.0, 212.0),
}

# Adjust Hazne Y to [344.0, 372.0] (28 mm thick) and Spine Y to [0, 344.0] so DDC sits cleanly at Y=[306, 344]
COMPONENTS["HAZNE_DISTRO_RES"] = (-42.0, +48.0, 344.0, 372.0, 12.0, 224.0)
COMPONENTS["SPINE"]            = (-0.75, +0.75,   0.0, 344.0, 16.0, 232.0)

# Allowed intentional touches (mating interfaces)
ALLOWED_TOUCH = {
    ("SPINE", "HAZNE_DISTRO_RES"),
    ("HAZNE_DISTRO_RES", "ENV-08_DDC_PUMP"),
    ("ENV-03_SFX_L_PSU", "PSU_MODULAR_ZONE"),
    ("ENV-04_GPU_KEMER", "GPU_12V2X6_ZONE"),
    ("ENV-06_RAD_ST30", "ENV-07_FAN_REAR"),
    ("ENV-06_RAD_ST30", "ENV-07_FAN_FRONT"),
    ("ENV-07_FAN_REAR", "ENV-07_FAN_FRONT"),
}


def box_gap(a, b):
    """Signed separation along X, Y, Z. Positive = clearance gap, 0 = touch, negative = overlap."""
    gx = max(a[0] - b[1], b[0] - a[1])
    gy = max(a[2] - b[3], b[2] - a[3])
    gz = max(a[4] - b[5], b[4] - a[5])
    return gx, gy, gz


def main():
    print(f"=== SARNIC S1 PACKAGING STUDY (Phase 3 / Issue #4) ===")
    print(f"Internal cavity : W={W_CHAMBER_A + T_SPINE + W_CHAMBER_B:.1f} (A={W_CHAMBER_A:.1f} + Spine={T_SPINE:.1f} + B={W_CHAMBER_B:.1f}) x D={D_INNER:.1f} x H={H_INNER:.1f} mm")
    print(f"Outer envelope  : W={OUTER_W:.1f} x D={OUTER_D:.1f} x H={OUTER_H:.1f} mm (H_with_feet={OUTER_H + H_FEET:.1f} mm)")
    print(f"Outer volume    : {VOLUME_L:.2f} L\n")

    # 1. Containment check inside internal cavity
    bounds = (-W_CHAMBER_B - 0.75, W_CHAMBER_A + 0.75, 0.0, D_INNER, 0.0, H_INNER)
    oob = []
    for name, b in COMPONENTS.items():
        if b[0] < bounds[0] - 1e-6 or b[1] > bounds[1] + 1e-6 or \
           b[2] < bounds[2] - 1e-6 or b[3] > bounds[3] + 1e-6 or \
           b[4] < bounds[4] - 1e-6 or b[5] > bounds[5] + 1e-6:
            oob.append((name, b, bounds))
    if oob:
        print("FAIL — OUT OF BOUNDS:")
        for item in oob:
            print(" ", item)
    else:
        print(f"PASS — All {len(COMPONENTS)} components fit strictly inside internal cavity.")

    # 2. Pairwise interference check
    names = list(COMPONENTS.keys())
    clashes = []
    touches = []
    tight = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            n1, n2 = names[i], names[j]
            gx, gy, gz = box_gap(COMPONENTS[n1], COMPONENTS[n2])
            sep = max(gx, gy, gz)
            pair = (n1, n2)
            rpair = (n2, n1)
            if sep < -1e-6:
                clashes.append((n1, n2, gx, gy, gz))
            elif sep <= 1e-6:
                if pair not in ALLOWED_TOUCH and rpair not in ALLOWED_TOUCH:
                    touches.append((n1, n2, gx, gy, gz))
            elif sep < 2.0:
                if pair not in ALLOWED_TOUCH and rpair not in ALLOWED_TOUCH:
                    tight.append((n1, n2, sep))

    print(f"Hard clashes    : {len(clashes)}")
    for c in clashes:
        print(f"  CLASH: {c[0]} vs {c[1]} (gaps X={c[2]:.2f}, Y={c[3]:.2f}, Z={c[4]:.2f})")
    print(f"Unexpected touch: {len(touches)}")
    for t in touches:
        print(f"  TOUCH: {t[0]} vs {t[1]}")
    print(f"Tight (<2.0 mm) : {len(tight)}")
    for t in tight:
        print(f"  TIGHT: {t[0]} vs {t[1]} (min gap = {t[2]:.2f} mm)")

    # 3. Key engineering clearance report
    print("\n--- Key Engineering Clearances ---")
    print(f"  Board PCB to Spine (+X)         : {7.10 - 0.75:.2f} mm (exact PEM SOA-632-8 standoff)")
    print(f"  Sütun + rotary90 to Shell A     : {74.75 - 69.00:.2f} mm")
    print(f"  PSU fan face to Shell A         : {74.75 - 68.25:.2f} mm (independent PSU intake)")
    print(f"  PSU to Board gap (Y)            : {178.0 - 170.0:.2f} mm")
    print(f"  PSU to DDC gap (Y)              : {306.0 - 303.0:.2f} mm")
    print(f"  GPU backplate to Spine (-X)     : {-0.75 - (-4.75):.2f} mm")
    print(f"  Kemer 1-slot to Rad plenum (-X) : {-25.07 - (-45.07):.2f} mm (exhaust plenum)")
    print(f"  140mm Fan to Shell B intake (-X): {-100.07 - (-105.75):.2f} mm (>= 5.0 mm binding)")
    print(f"  Rad exhaust top exit area       : {(20.0 * 316.0 + 25.0 * 242.0)/100:.1f} cm^2")
    print(f"  Hazne reservoir top Z           : 224.0 mm (vs Rad top 168.0, GPU top 130.0, Sütun top 148.0 -> HIGHEST POINT!)")
    print(f"  Hazne fill port to Top Shell    : {232.0 - 224.0:.2f} mm (G1/4 plug = 4.5 mm head -> 3.5 mm clearance)")
    print(f"  Hazne drain port Z              : 12.0 mm (LOWEST POINT of loop!)")

    sys.exit(0 if (not oob and not clashes and not touches) else 1)


if __name__ == "__main__":
    main()
