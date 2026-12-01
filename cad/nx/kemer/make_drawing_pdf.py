#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1) — Engineering Drawing PDF Generator for SRN-S1-KEMER-001 (Copper Coldplate)

Generates ISO 128 / ASME Y14.5 A3 landscape manufacturing drawing:
  release/pdf/SRN-S1-KEMER-001_drawing.pdf

Includes:
  - Prominent red watermark/stamp: PRELIMINARY — PENDING #9 PHYSICAL PCB MEASUREMENT
  - Top View (Scale 1:1): Coolant side (155x96 mm, 37x GB205 microfins 0.40/0.80 mm,
    2x 10x4 mm GDDR7/VRM channels, continuous ISO 3601-2 O-ring groove 2.65x1.50 mm, 12x M3x0.5-6H)
  - Bottom View (Scale 1:1): Stepped PCB contact side with Thermal Pad-Height Zone Map
    (GB205 Die Direct TIM + Flatness GD&T [ // | 0.02 ] + Datum A + Ra <= 0.4 um,
     6x GDDR7 1.0 mm pad zone, 12-phase VRM 1.5 mm pad zone, 4x M2.5 spring-screw bosses)
  - Section View A-A (Scale 2:1): 7.50 mm copper stack, stepped pedestals, 2.50 mm fins, 5.00 mm die floor
  - Detail B (Scale 6:1): ISO 3601-2 O-ring groove (2.65 W x 1.50 D, Ø2.0 cord, 25% squeeze) & microfin kerf
  - CAM, Machining & #9 Update Notes + Engineering Title Block

Run with:
  C:\\Users\\marya\\.venvs\\cadgenbench\\Scripts\\python.exe cad/nx/kemer/make_drawing_pdf.py
"""
import os
import sys
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfgen import canvas

REPO = sys.argv[1] if len(sys.argv) > 1 else r"D:\NX_MCP_WORKSPACE\sarnic_wt\issue-10-kemer"
OUT_PDF = os.path.join(REPO, "release", "pdf", "SRN-S1-KEMER-001_drawing.pdf")
os.makedirs(os.path.dirname(OUT_PDF), exist_ok=True)


def draw_dim_h(c, x1, x2, y, label, ext_y1=None, ext_y2=None, text_offset=2.8):
    c.saveState()
    c.setStrokeColor(colors.HexColor("#1d3557"))
    c.setFillColor(colors.HexColor("#1d3557"))
    c.setLineWidth(0.55)
    if ext_y1 is not None:
        c.line(x1, ext_y1, x1, y + (1.8 * mm if y > ext_y1 else -1.8 * mm))
    if ext_y2 is not None:
        c.line(x2, ext_y2, x2, y + (1.8 * mm if y > ext_y2 else -1.8 * mm))
    c.line(x1, y, x2, y)
    for x, s in ((x1, 1), (x2, -1)):
        p = c.beginPath()
        p.moveTo(x, y)
        p.lineTo(x + s * 2.2 * mm, y + 0.7 * mm)
        p.lineTo(x + s * 2.2 * mm, y - 0.7 * mm)
        p.close()
        c.drawPath(p, fill=1, stroke=0)
    c.setFont("Helvetica", 7.0)
    c.drawCentredString((x1 + x2) / 2.0, y + text_offset, label)
    c.restoreState()


def draw_dim_v(c, x, y1, y2, label, ext_x1=None, ext_x2=None, text_offset=3.0):
    c.saveState()
    c.setStrokeColor(colors.HexColor("#1d3557"))
    c.setFillColor(colors.HexColor("#1d3557"))
    c.setLineWidth(0.55)
    if ext_x1 is not None:
        c.line(ext_x1, y1, x + (1.8 * mm if x > ext_x1 else -1.8 * mm), y1)
    if ext_x2 is not None:
        c.line(ext_x2, y2, x + (1.8 * mm if x > ext_x2 else -1.8 * mm), y2)
    c.line(x, y1, x, y2)
    for y, s in ((y1, 1), (y2, -1)):
        p = c.beginPath()
        p.moveTo(x, y)
        p.lineTo(x + 0.7 * mm, y + s * 2.2 * mm)
        p.lineTo(x - 0.7 * mm, y + s * 2.2 * mm)
        p.close()
        c.drawPath(p, fill=1, stroke=0)
    c.saveState()
    c.translate(x - text_offset, (y1 + y2) / 2.0)
    c.rotate(90)
    c.setFont("Helvetica", 7.0)
    c.drawCentredString(0, 0, label)
    c.restoreState()
    c.restoreState()


def draw_fcf_flatness(c, x, y, tol="0.02"):
    """Draw ASME Y14.5 / ISO 1101 Flatness Feature Control Frame [ // | 0.02 ]."""
    c.saveState()
    c.setStrokeColor(colors.black)
    c.setFillColor(colors.black)
    c.setLineWidth(0.8)
    w1, w2, h = 8.5 * mm, 13.5 * mm, 6.0 * mm
    c.rect(x, y, w1, h)
    c.rect(x + w1, y, w2, h)
    p = c.beginPath()
    p.moveTo(x + 1.6 * mm, y + 1.4 * mm)
    p.lineTo(x + 5.4 * mm, y + 1.4 * mm)
    p.lineTo(x + 6.8 * mm, y + 4.6 * mm)
    p.lineTo(x + 3.0 * mm, y + 4.6 * mm)
    p.close()
    c.drawPath(p, fill=0, stroke=1)
    c.setFont("Helvetica-Bold", 8.0)
    c.drawCentredString(x + w1 + w2 / 2.0, y + 1.7 * mm, tol)
    c.restoreState()


def draw_datum_a(c, x, y):
    c.saveState()
    c.setStrokeColor(colors.black)
    c.setFillColor(colors.black)
    c.setLineWidth(0.8)
    p = c.beginPath()
    p.moveTo(x, y)
    p.lineTo(x - 2.0 * mm, y - 3.2 * mm)
    p.lineTo(x + 2.0 * mm, y - 3.2 * mm)
    p.close()
    c.drawPath(p, fill=1, stroke=0)
    c.line(x, y - 3.2 * mm, x, y - 6.8 * mm)
    c.rect(x - 3.0 * mm, y - 12.4 * mm, 6.0 * mm, 5.6 * mm)
    c.setFont("Helvetica-Bold", 8.0)
    c.drawCentredString(x, y - 10.8 * mm, "A")
    c.restoreState()


def main():
    W, H = landscape(A3)  # 420 x 297 mm
    c = canvas.Canvas(OUT_PDF, pagesize=landscape(A3))
    c.setTitle("SRN-S1-KEMER-001 — Copper Coldplate Manufacturing Drawing (PRELIMINARY)")

    # Outer & inner sheet border
    m = 10.0 * mm
    c.setStrokeColor(colors.black)
    c.setLineWidth(1.2)
    c.rect(m, m, W - 2 * m, H - 2 * m)
    c.setLineWidth(0.4)
    c.rect(m + 2 * mm, m + 2 * mm, W - 2 * m - 4 * mm, H - 2 * m - 4 * mm)

    # Prominent PRELIMINARY banner at top center
    c.saveState()
    c.setStrokeColor(colors.HexColor("#c1121f"))
    c.setFillColor(colors.HexColor("#ffe5e8"))
    c.setLineWidth(1.5)
    c.rect(112 * mm, H - 23.5 * mm, 196 * mm, 9.5 * mm, fill=1, stroke=1)
    c.setFillColor(colors.HexColor("#c1121f"))
    c.setFont("Helvetica-Bold", 10.5)
    c.drawCentredString(210 * mm, H - 20.0 * mm, "PRELIMINARY — PENDING #9 PHYSICAL PCB MEASUREMENT (DO NOT CUT COPPER)")
    c.restoreState()

    # =========================================================================
    # 1. TOP VIEW — COOLANT SIDE (Scale 1:1) — Upper-left
    #    Coldplate X_card in [65..220] (155 mm), Y_card in [16..112] (96 mm)
    # =========================================================================
    sc = 1.0 * mm
    ox1, oy1 = 28.0 * mm, 168.0 * mm  # maps (X_card=65, Y_card=16) -> (ox1, oy1)

    def tx1(xc): return ox1 + (xc - 65.0) * sc
    def ty1(yc): return oy1 + (yc - 16.0) * sc

    c.setFont("Helvetica-Bold", 9.0)
    c.setFillColor(colors.black)
    c.drawCentredString(ox1 + 77.5 * sc, oy1 + 101.0 * sc, "TOP VIEW — COOLANT, MICROFIN & O-RING SIDE (SCALE 1:1)")

    # Outer 155 x 96 R3
    c.setLineWidth(1.0)
    c.roundRect(ox1, oy1, 155 * sc, 96 * sc, 3 * sc)

    # ISO 3601-2 O-ring groove (X 72..213, Y 23..105, W=2.65)
    c.setStrokeColor(colors.HexColor("#0077b6"))
    c.setLineWidth(0.65)
    c.roundRect(tx1(72.0 - 1.325), ty1(23.0 - 1.325), 143.65 * sc, 84.65 * sc, 7.325 * sc)
    c.roundRect(tx1(72.0 + 1.325), ty1(23.0 + 1.325), 138.35 * sc, 79.35 * sc, 4.675 * sc)

    # Parallel 10x4 mm GDDR7/VRM coolant channels
    c.setStrokeColor(colors.HexColor("#2b2d42"))
    c.setFillColor(colors.HexColor("#e8f4f8"))
    c.setLineWidth(0.5)
    c.rect(tx1(76.0), ty1(30.0), 134.0 * sc, 10.0 * sc, fill=1, stroke=1)  # lower branch
    c.rect(tx1(76.0), ty1(84.0), 134.0 * sc, 10.0 * sc, fill=1, stroke=1)  # upper branch
    c.rect(tx1(76.0), ty1(30.0), 10.0 * sc, 64.0 * sc, fill=1, stroke=1)   # left VRM rail
    c.rect(tx1(168.0), ty1(30.0), 10.0 * sc, 64.0 * sc, fill=1, stroke=1)  # right VRM rail
    c.rect(tx1(103.0), ty1(30.0), 8.0 * sc, 64.0 * sc, fill=1, stroke=1)   # die left header
    c.rect(tx1(145.0), ty1(30.0), 8.0 * sc, 64.0 * sc, fill=1, stroke=1)   # die right header
    # Port transition pockets
    c.rect(tx1(198.0), ty1(31.0), 12.0 * sc, 14.0 * sc, fill=1, stroke=1)  # Port 1 (Y=38)
    c.rect(tx1(198.0), ty1(73.0), 12.0 * sc, 14.0 * sc, fill=1, stroke=1)  # Port 2 (Y=80)

    # 37x GB205 Microfin array (34 x 30 mm centered at 128, 62)
    c.setFillColor(colors.white)
    c.rect(tx1(111.0), ty1(47.0), 34.0 * sc, 30.0 * sc, fill=1, stroke=1)
    c.setStrokeColor(colors.HexColor("#b85d19"))
    c.setLineWidth(0.28)
    for i in range(37):
        yy = ty1(62.0 - 14.4 + i * 0.8)
        c.line(tx1(111.0), yy, tx1(145.0), yy)

    # 12x M3x0.5 perimeter tapped holes
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.5)
    m3_pts = [
        (69.5, 19.2), (105.0, 19.2), (142.5, 19.2), (180.0, 19.2), (215.5, 19.2),
        (69.5, 108.8), (105.0, 108.8), (142.5, 108.8), (180.0, 108.8), (215.5, 108.8),
        (68.2, 64.0), (216.8, 64.0),
    ]
    for mx, my in m3_pts:
        c.circle(tx1(mx), ty1(my), 1.25 * sc)
        c.circle(tx1(mx), ty1(my), 1.65 * sc)

    # Section A-A cutting plane line through die center (Y = 62)
    c.saveState()
    c.setStrokeColor(colors.HexColor("#c1121f"))
    c.setDash([6, 2, 1.5, 2], 0)
    c.setLineWidth(0.7)
    c.line(tx1(60.0), ty1(62.0), tx1(225.0), ty1(62.0))
    c.setFont("Helvetica-Bold", 8.5)
    c.setFillColor(colors.HexColor("#c1121f"))
    c.drawString(tx1(57.0), ty1(63.5), "A")
    c.drawString(tx1(224.0), ty1(63.5), "A")
    c.restoreState()

    # Dimensions on Top View
    draw_dim_h(c, tx1(65.0), tx1(220.0), oy1 - 7.5 * mm, "155.00 ±0.10 (X_card 65..220)", oy1, oy1)
    draw_dim_v(c, ox1 - 7.5 * mm, ty1(16.0), ty1(112.0), "96.00 ±0.10", ox1, ox1)
    c.setFont("Helvetica", 6.5)
    c.setFillColor(colors.HexColor("#1d3557"))
    c.drawString(tx1(110.0), ty1(78.5), "37x MICROFINS 0.40 W x 2.50 H @ 0.80 PITCH")
    c.drawString(tx1(188.0), ty1(46.0), "P1 IN (Y=38)")
    c.drawString(tx1(188.0), ty1(70.0), "P2 OUT (Y=80)")

    # =========================================================================
    # 2. BOTTOM VIEW — STEPPED PCB CONTACT & PAD-HEIGHT ZONE MAP (Scale 1:1)
    # =========================================================================
    ox2, oy2 = 222.0 * mm, 168.0 * mm

    def tx2(xc): return ox2 + (xc - 65.0) * sc
    def ty2(yc): return oy2 + (yc - 16.0) * sc

    c.setFont("Helvetica-Bold", 9.0)
    c.setFillColor(colors.black)
    c.drawCentredString(ox2 + 77.5 * sc, oy2 + 101.0 * sc, "BOTTOM VIEW — PCB CONTACT PEDESTALS & PAD MAP (SCALE 1:1)")

    c.setLineWidth(1.0)
    c.setStrokeColor(colors.black)
    c.roundRect(ox2, oy2, 155 * sc, 96 * sc, 3 * sc)

    # Zone 3: VRM rails (Z = 3.30 mm, 1.5 mm pad)
    c.setFillColor(colors.HexColor("#ffd166"))
    c.setStrokeColor(colors.HexColor("#7f4f24"))
    c.setLineWidth(0.65)
    c.rect(tx2(72.0), ty2(26.0), 20.0 * sc, 74.0 * sc, fill=1, stroke=1)
    c.rect(tx2(164.0), ty2(28.0), 18.0 * sc, 68.0 * sc, fill=1, stroke=1)

    # Zone 2: 6x GDDR7 horseshoe (Z = 2.00 mm, 1.0 mm pad)
    c.setFillColor(colors.HexColor("#a8dadc"))
    c.setStrokeColor(colors.HexColor("#1d3557"))
    c.rect(tx2(97.0), ty2(46.0), 12.0 * sc, 32.0 * sc, fill=1, stroke=1)
    c.rect(tx2(147.0), ty2(46.0), 12.0 * sc, 32.0 * sc, fill=1, stroke=1)
    c.rect(tx2(97.0), ty2(79.0), 62.0 * sc, 14.0 * sc, fill=1, stroke=1)

    # Zone 1: GB205 GPU Die direct TIM pedestal (Z = 1.00 mm, Datum A, Flatness 0.02)
    c.setFillColor(colors.HexColor("#f4a261"))
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.9)
    c.rect(tx2(110.0), ty2(46.0), 36.0 * sc, 32.0 * sc, fill=1, stroke=1)

    # 4x M2.5 die spring-screw bosses (53 x 53 mm preliminary pattern)
    c.setFillColor(colors.HexColor("#e9ecef"))
    c.setLineWidth(0.6)
    for sx in (-26.5, 26.5):
        for sy in (-26.5, 26.5):
            c.circle(tx2(128.0 + sx), ty2(62.0 + sy), 3.75 * sc, fill=1, stroke=1)
            c.circle(tx2(128.0 + sx), ty2(62.0 + sy), 1.25 * sc, fill=0, stroke=1)

    # Zone labels
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 6.8)
    c.drawCentredString(tx2(128.0), ty2(63.5), "GB205 DIE")
    c.setFont("Helvetica", 6.2)
    c.drawCentredString(tx2(128.0), ty2(58.5), "Z=1.00* | TIM")
    c.drawCentredString(tx2(128.0), ty2(54.0), "Ra <= 0.4 um")
    c.drawCentredString(tx2(128.0), ty2(85.0), "6x GDDR7: Z=2.00* (1.0 mm PAD)")
    c.saveState()
    c.translate(tx2(82.0), ty2(63.0))
    c.rotate(90)
    c.drawCentredString(0, 0, "9-PH CORE VRM: Z=3.30* (1.5 mm PAD)")
    c.restoreState()
    c.saveState()
    c.translate(tx2(173.0), ty2(62.0))
    c.rotate(90)
    c.drawCentredString(0, 0, "3-PH MEM VRM: Z=3.30* (1.5 mm)")
    c.restoreState()

    # Flatness GD&T [ // | 0.02 ] + Datum A callout on GB205 die pedestal
    draw_fcf_flatness(c, tx2(150.0), oy2 - 14.0 * mm, "0.02")
    draw_datum_a(c, tx2(138.0), oy2 - 8.0 * mm)
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.55)
    c.line(tx2(128.0), ty2(46.0), tx2(138.0), oy2 - 8.0 * mm)
    c.line(tx2(138.0), oy2 - 8.0 * mm, tx2(150.0), oy2 - 11.0 * mm)
    draw_dim_h(c, tx2(101.5), tx2(154.5), ty2(25.0), "53.00* (die_hole_dx)", ty2(35.5), ty2(35.5))

    # =========================================================================
    # 3. SECTION VIEW A-A (Scale 1.5:1 X, 4:1 Z exaggerated for clarity) — Lower-left
    # =========================================================================
    sx0, sy0 = 28.0 * mm, 92.0 * mm
    sc_x = 1.0 * mm
    sc_z = 3.5 * mm  # 3.5x vertical exaggeration clearly noted

    c.setFont("Helvetica-Bold", 8.5)
    c.setFillColor(colors.black)
    c.drawString(sx0, sy0 + 36.0 * mm, "SECTION A-A THROUGH GB205 DIE CENTERLINE (X 1:1, Z 3.5:1 EXAGGERATED)")

    # Reference PCB dashed line at Z = 0.0
    c.saveState()
    c.setDash(4, 2)
    c.setStrokeColor(colors.HexColor("#2d6a4f"))
    c.setLineWidth(0.7)
    c.line(sx0 - 4 * mm, sy0, sx0 + 159 * sc_x, sy0)
    c.setFont("Helvetica", 6.5)
    c.setFillColor(colors.HexColor("#2d6a4f"))
    c.drawString(sx0 + 120 * sc_x, sy0 - 3.5 * mm, "PCB PRIMARY SURFACE (Z = 0.00)")
    c.restoreState()

    # Draw copper cross-section profile (Z = 1.00 .. 8.50)
    c.setFillColor(colors.HexColor("#f3d5b5"))
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.8)
    # Upper continuous plate Z = 4.20 .. 8.50
    c.rect(sx0, sy0 + 4.20 * sc_z, 155.0 * sc_x, 4.30 * sc_z, fill=1, stroke=1)
    # Die pedestal Z = 1.00 .. 4.20 (X 110..146)
    c.rect(sx0 + 45.0 * sc_x, sy0 + 1.00 * sc_z, 36.0 * sc_x, 3.20 * sc_z, fill=1, stroke=1)
    # GDDR7 pedestals Z = 2.00 .. 4.20
    c.rect(sx0 + 32.0 * sc_x, sy0 + 2.00 * sc_z, 12.0 * sc_x, 2.20 * sc_z, fill=1, stroke=1)
    c.rect(sx0 + 82.0 * sc_x, sy0 + 2.00 * sc_z, 12.0 * sc_x, 2.20 * sc_z, fill=1, stroke=1)
    # VRM rails Z = 3.30 .. 4.20
    c.rect(sx0 + 7.0 * sc_x, sy0 + 3.30 * sc_z, 20.0 * sc_x, 0.90 * sc_z, fill=1, stroke=1)
    c.rect(sx0 + 99.0 * sc_x, sy0 + 3.30 * sc_z, 18.0 * sc_x, 0.90 * sc_z, fill=1, stroke=1)
    # Cut out microfins (Z = 6.00 .. 8.50, X 111..145) & channels (Z = 5.00 .. 8.50)
    c.setFillColor(colors.white)
    c.rect(sx0 + 46.0 * sc_x, sy0 + 6.00 * sc_z, 34.0 * sc_x, 2.55 * sc_z, fill=1, stroke=1)
    for cx_start, cw in ((11.0, 10.0), (38.0, 8.0), (80.0, 8.0), (103.0, 10.0)):
        c.rect(sx0 + cx_start * sc_x, sy0 + 5.00 * sc_z, cw * sc_x, 3.55 * sc_z, fill=1, stroke=1)
    # O-ring grooves (X 72, 213; Z = 7.00 .. 8.50)
    c.rect(sx0 + 5.675 * sc_x, sy0 + 7.00 * sc_z, 2.65 * sc_x, 1.55 * sc_z, fill=1, stroke=1)
    c.rect(sx0 + 146.675 * sc_x, sy0 + 7.00 * sc_z, 2.65 * sc_x, 1.55 * sc_z, fill=1, stroke=1)

    draw_dim_v(c, sx0 - 6.0 * mm, sy0 + 1.00 * sc_z, sy0 + 8.50 * sc_z, "7.50", sx0, sx0)
    draw_dim_v(c, sx0 + 161.0 * mm, sy0 + 6.00 * sc_z, sy0 + 8.50 * sc_z, "2.50 FIN", sx0 + 155 * mm, sx0 + 155 * mm)

    # =========================================================================
    # 4. DETAIL B — ISO 3601-2 O-RING GROOVE & MICROFIN KERF (Scale 6:1)
    # =========================================================================
    dx0, dy0 = 205.0 * mm, 92.0 * mm
    sc_d = 6.0 * mm
    c.setFont("Helvetica-Bold", 8.5)
    c.setFillColor(colors.black)
    c.drawString(dx0, dy0 + 36.0 * mm, "DETAIL B — O-RING GROOVE & FIN KERF (SCALE 6:1)")

    # O-ring groove cross-section (2.65 W x 1.50 D) with Ø2.00 cord (25% squeeze)
    c.setFillColor(colors.HexColor("#f3d5b5"))
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.8)
    c.rect(dx0, dy0 + 4 * mm, 26 * mm, 22 * mm, fill=1, stroke=1)
    c.setFillColor(colors.white)
    c.rect(dx0 + 5.0 * mm, dy0 + 26 * mm - 1.50 * sc_d, 2.65 * sc_d, 1.50 * sc_d + 0.3 * mm, fill=1, stroke=1)
    # Compressed EPDM O-ring ellipse
    c.setFillColor(colors.HexColor("#343a40"))
    c.ellipse(dx0 + 5.0 * mm + 0.3 * sc_d, dy0 + 26 * mm - 1.50 * sc_d,
              dx0 + 5.0 * mm + 2.35 * sc_d, dy0 + 26 * mm, fill=1, stroke=0)
    draw_dim_h(c, dx0 + 5.0 * mm, dx0 + 5.0 * mm + 2.65 * sc_d, dy0 + 29.0 * mm, "2.65 +0.10/-0", dy0 + 26 * mm, dy0 + 26 * mm)
    draw_dim_v(c, dx0 + 31.5 * mm, dy0 + 26 * mm - 1.50 * sc_d, dy0 + 26 * mm, "1.50 ±0.05", dx0 + 26 * mm, dx0 + 26 * mm)
    c.setFont("Helvetica", 6.5)
    c.setFillColor(colors.black)
    c.drawString(dx0, dy0 - 2.0 * mm, "ISO 3601-2 Static Face Seal: Ø2.00 mm EPDM/FKM (25% squeeze)")

    # =========================================================================
    # 5. CAM, MACHINING & #9 UPDATE NOTES — Lower-left / center
    # =========================================================================
    nx0, ny0 = 20.0 * mm, 16.0 * mm
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.6)
    c.rect(nx0, ny0, 235.0 * mm, 62.0 * mm)
    c.setFont("Helvetica-Bold", 8.0)
    c.setFillColor(colors.black)
    c.drawString(nx0 + 3 * mm, ny0 + 56.5 * mm, "MANUFACTURING, CAM & PRELIMINARY #9 NOTES:")
    notes = [
        "1. MATERIAL: C11000 Electrolytic Tough Pitch Copper (CW004A). Optional 5-8 um electroless nickel plating post-machining.",
        "   ZERO ALUMINIUM IN WETTED COOLANT PATH. Backplate (KEMER-003) is dry-side AL5052-H32 only.",
        "2. MICROFINS (OP10): Gang-mill or single-pass 37x slots using Ø40 x 0.40 mm carbide slitting saw @ 0.80 mm pitch, 2.50 mm deep.",
        "   Flood coolant / MQL mandatory; climb-cut 1200 RPM, 45 mm/min feed, 0.50 mm axial step-down.",
        "3. CHANNELS & O-RING GROOVE (OP10): Rough 10x3.5 mm channels with Ø6 mm 2-flute ZrN endmill; finish O-ring groove (2.65x1.50 mm,",
        "   R6.0) with Ø2.0 mm endmill, Ra <= 1.6 um on groove floor, 0.2 mm x 45 deg top edge break (burr-free for EPDM seal).",
        "4. PCB CONTACT PEDESTALS (OP20): Soft-jaw fixture on top flange. Fly-cut GB205 die pedestal (Datum A) to flatness <= 0.02 mm,",
        "   Ra <= 0.4 um. Verify stepped heights for 6x GDDR7 (1.0 mm pad) & 12-phase VRM (1.5 mm pad) after #9 physical teardown.",
        "5. THREADS: 12x M3x0.5-6H x 3.5 mm deep (top perimeter, form tap preferred); 4x M2.5x0.45-6H x 3.5 mm deep (die bosses).",
        "6. (*) PRELIMINARY #9 DIMENSIONS: All starred values driven by 10 NX master expressions (see docs/kemer.md). DO NOT CUT until #9!",
    ]
    c.setFont("Helvetica", 6.6)
    for idx, line in enumerate(notes):
        c.drawString(nx0 + 3 * mm, ny0 + 50.5 * mm - idx * 5.0 * mm, line)

    # =========================================================================
    # 6. ENGINEERING TITLE BLOCK — Lower-right
    # =========================================================================
    tx, ty, tw, th = 260.0 * mm, 16.0 * mm, 148.0 * mm, 62.0 * mm
    c.setLineWidth(1.0)
    c.rect(tx, ty, tw, th)
    c.setLineWidth(0.5)
    c.line(tx, ty + 44 * mm, tx + tw, ty + 44 * mm)
    c.line(tx, ty + 28 * mm, tx + tw, ty + 28 * mm)
    c.line(tx, ty + 14 * mm, tx + tw, ty + 14 * mm)
    c.line(tx + 74 * mm, ty, tx + 74 * mm, ty + 28 * mm)
    c.line(tx + 112 * mm, ty, tx + 112 * mm, ty + 28 * mm)

    c.setFont("Helvetica-Bold", 11.0)
    c.drawString(tx + 4 * mm, ty + 52 * mm, "SARNIÇ S1 (SRN-S1) — KEMER GPU BLOCK")
    c.setFont("Helvetica-Bold", 9.0)
    c.drawString(tx + 4 * mm, ty + 34.5 * mm, "PART: SRN-S1-KEMER-001 (C11000 COPPER COLDPLATE)")
    c.setFont("Helvetica", 7.5)
    c.drawString(tx + 4 * mm, ty + 20 * mm, "MATERIAL: C11000 Copper (Opt. Ni)")
    c.drawString(tx + 4 * mm, ty + 15.5 * mm, "FINISH: Ra <= 0.4 um (Datum A)")
    c.drawString(tx + 77 * mm, ty + 20 * mm, "UNITS: mm")
    c.drawString(tx + 77 * mm, ty + 15.5 * mm, "ISO 2768-mK")
    c.drawString(tx + 115 * mm, ty + 20 * mm, "REV: v0.1")
    c.drawString(tx + 115 * mm, ty + 15.5 * mm, "SHEET: 1 / 1")
    c.drawString(tx + 4 * mm, ty + 5.5 * mm, "ISSUE: #10 (Part of #1; Pending #9)")
    c.drawString(tx + 77 * mm, ty + 5.5 * mm, "dP: 1.60 kPa @ 2 L/m")
    c.setFillColor(colors.HexColor("#c1121f"))
    c.setFont("Helvetica-Bold", 7.5)
    c.drawString(tx + 115 * mm, ty + 5.5 * mm, "PRELIMINARY")

    c.showPage()
    c.save()
    print(f"Generated drawing PDF: {OUT_PDF} ({os.path.getsize(OUT_PDF)} bytes)")


if __name__ == "__main__":
    main()
