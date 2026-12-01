#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1) — Engineering Drawing PDF Generator for SRN-S1-SUTUN-001 (Copper Base)

Generates ISO 128 / ASME Y14.5 A3 landscape manufacturing drawing:
  release/pdf/SRN-S1-SUTUN-001_drawing.pdf

Includes:
  - Top View (2:1): 60x60 flange, 38x38 microfin array (47x 0.40 mm slots @ 0.80 mm pitch),
    perimeter O-ring groove (46.4x46.4 R5.0, 2.60 W x 1.50 D), 4x M3x0.5-6H on 50x50 pattern
  - Section View A-A (3:1): 6.50 mm stack, 1.50 mm raised IHS pedestal, 4.00 mm floor, 2.50 mm fins,
    56.0 mm bracket retention neck
  - Bottom View (2:1): 46.0x46.0 mm IHS contact face with Flatness GD&T [FLATNESS | 0.02],
    Surface Finish Ra <= 0.4 um, Datum A
  - Detail B (8:1): Microfin tooth & slitting-saw kerf geometry (0.40 slot / 0.40 fin / 0.80 pitch / 2.50 H)
  - CAM & Machining Notes (Ø40x0.4 mm slitting saw, speeds/feeds, fixture, lapping, optional Ni plating)
  - Engineering Title Block

Run with:
  C:\\Users\\marya\\.venvs\\cadgenbench\\Scripts\\python.exe cad/nx/sutun/make_drawing_pdf.py
"""
import os
import sys
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfgen import canvas

REPO = sys.argv[1] if len(sys.argv) > 1 else r"D:\NX_MCP_WORKSPACE\sarnic_wt\issue-8-sutun"
OUT_PDF = os.path.join(REPO, "release", "pdf", "SRN-S1-SUTUN-001_drawing.pdf")
os.makedirs(os.path.dirname(OUT_PDF), exist_ok=True)


def draw_dim_h(c, x1, x2, y, label, ext_y1=None, ext_y2=None, text_offset=3.2):
    c.saveState()
    c.setStrokeColor(colors.HexColor("#1d3557"))
    c.setFillColor(colors.HexColor("#1d3557"))
    c.setLineWidth(0.55)
    if ext_y1 is not None:
        c.line(x1, ext_y1, x1, y + (2.0 * mm if y > ext_y1 else -2.0 * mm))
    if ext_y2 is not None:
        c.line(x2, ext_y2, x2, y + (2.0 * mm if y > ext_y2 else -2.0 * mm))
    c.line(x1, y, x2, y)
    # Arrowheads
    for x, s in ((x1, 1), (x2, -1)):
        p = c.beginPath()
        p.moveTo(x, y)
        p.lineTo(x + s * 2.4 * mm, y + 0.8 * mm)
        p.lineTo(x + s * 2.4 * mm, y - 0.8 * mm)
        p.close()
        c.drawPath(p, fill=1, stroke=0)
    c.setFont("Helvetica", 7.5)
    c.drawCentredString((x1 + x2) / 2.0, y + text_offset, label)
    c.restoreState()


def draw_dim_v(c, x, y1, y2, label, ext_x1=None, ext_x2=None, text_offset=3.5):
    c.saveState()
    c.setStrokeColor(colors.HexColor("#1d3557"))
    c.setFillColor(colors.HexColor("#1d3557"))
    c.setLineWidth(0.55)
    if ext_x1 is not None:
        c.line(ext_x1, y1, x + (2.0 * mm if x > ext_x1 else -2.0 * mm), y1)
    if ext_x2 is not None:
        c.line(ext_x2, y2, x + (2.0 * mm if x > ext_x2 else -2.0 * mm), y2)
    c.line(x, y1, x, y2)
    for y, s in ((y1, 1), (y2, -1)):
        p = c.beginPath()
        p.moveTo(x, y)
        p.lineTo(x + 0.8 * mm, y + s * 2.4 * mm)
        p.lineTo(x - 0.8 * mm, y + s * 2.4 * mm)
        p.close()
        c.drawPath(p, fill=1, stroke=0)
    c.saveState()
    c.translate(x - text_offset, (y1 + y2) / 2.0)
    c.rotate(90)
    c.setFont("Helvetica", 7.5)
    c.drawCentredString(0, 0, label)
    c.restoreState()
    c.restoreState()


def draw_fcf_flatness(c, x, y, tol="0.02"):
    """Draw ASME Y14.5 / ISO 1101 Flatness Feature Control Frame [ // | 0.02 ]"""
    c.saveState()
    c.setStrokeColor(colors.black)
    c.setFillColor(colors.black)
    c.setLineWidth(0.8)
    w1, w2, h = 9.0 * mm, 14.0 * mm, 6.5 * mm
    c.rect(x, y, w1, h)
    c.rect(x + w1, y, w2, h)
    # Parallelogram flatness symbol
    p = c.beginPath()
    p.moveTo(x + 1.8 * mm, y + 1.5 * mm)
    p.lineTo(x + 5.8 * mm, y + 1.5 * mm)
    p.lineTo(x + 7.2 * mm, y + 5.0 * mm)
    p.lineTo(x + 3.2 * mm, y + 5.0 * mm)
    p.close()
    c.drawPath(p, fill=0, stroke=1)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawCentredString(x + w1 + w2 / 2.0, y + 1.9 * mm, tol)
    c.restoreState()


def draw_datum_a(c, x, y):
    """Draw Datum A triangle + box."""
    c.saveState()
    c.setStrokeColor(colors.black)
    c.setFillColor(colors.black)
    c.setLineWidth(0.8)
    p = c.beginPath()
    p.moveTo(x, y)
    p.lineTo(x - 2.2 * mm, y - 3.5 * mm)
    p.lineTo(x + 2.2 * mm, y - 3.5 * mm)
    p.close()
    c.drawPath(p, fill=1, stroke=0)
    c.line(x, y - 3.5 * mm, x, y - 7.5 * mm)
    c.rect(x - 3.2 * mm, y - 13.5 * mm, 6.4 * mm, 6.0 * mm)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawCentredString(x, y - 11.7 * mm, "A")
    c.restoreState()


def main():
    W, H = landscape(A3)  # 420 x 297 mm
    c = canvas.Canvas(OUT_PDF, pagesize=landscape(A3))
    c.setTitle("SRN-S1-SUTUN-001 — Copper Base Manufacturing Drawing")

    # Sheet border
    m = 10.0 * mm
    c.setStrokeColor(colors.black)
    c.setLineWidth(1.2)
    c.rect(m, m, W - 2 * m, H - 2 * m)
    c.setLineWidth(0.4)
    c.rect(m + 2 * mm, m + 2 * mm, W - 2 * m - 4 * mm, H - 2 * m - 4 * mm)

    # =========================================================================
    # 1. TOP VIEW (Scale 2:1) — Upper-left quadrant
    # =========================================================================
    sc_top = 2.0 * mm
    cx1, cy1 = 92.0 * mm, 200.0 * mm

    c.setFont("Helvetica-Bold", 9.5)
    c.drawCentredString(cx1, cy1 + 74 * mm, "TOP VIEW — FIN & O-RING SIDE (SCALE 2:1)")

    # Outer 60x60 rounded rect (R3)
    c.setLineWidth(1.1)
    c.setStrokeColor(colors.black)
    c.roundRect(cx1 - 30 * sc_top, cy1 - 30 * sc_top, 60 * sc_top, 60 * sc_top, 3 * sc_top)

    # Hidden dashed line for 56x56 mid-neck & 46x46 pedestal
    c.saveState()
    c.setDash(3, 2)
    c.setLineWidth(0.45)
    c.setStrokeColor(colors.HexColor("#6c757d"))
    c.roundRect(cx1 - 28 * sc_top, cy1 - 28 * sc_top, 56 * sc_top, 56 * sc_top, 3 * sc_top)
    c.restoreState()

    # O-ring groove (outer 49.0 R6.3, inner 43.8 R3.7)
    c.setLineWidth(0.75)
    c.setStrokeColor(colors.HexColor("#0077b6"))
    c.roundRect(cx1 - 24.5 * sc_top, cy1 - 24.5 * sc_top, 49.0 * sc_top, 49.0 * sc_top, 6.3 * sc_top)
    c.roundRect(cx1 - 21.9 * sc_top, cy1 - 21.9 * sc_top, 43.8 * sc_top, 43.8 * sc_top, 3.7 * sc_top)

    # Left & right return headers (X in [-20.5,-19.0] and [19.0,20.5], Y in [-19,19])
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.65)
    c.rect(cx1 - 20.5 * sc_top, cy1 - 19.0 * sc_top, 1.5 * sc_top, 38.0 * sc_top)
    c.rect(cx1 + 19.0 * sc_top, cy1 - 19.0 * sc_top, 1.5 * sc_top, 38.0 * sc_top)

    # 38x38 microfin array (draw 47 slots schematically at exact pitch)
    c.rect(cx1 - 19.0 * sc_top, cy1 - 19.0 * sc_top, 38.0 * sc_top, 38.0 * sc_top)
    c.setLineWidth(0.32)
    c.setStrokeColor(colors.HexColor("#b85d19"))
    for i in range(-23, 24):
        yy = cy1 + i * 0.8 * sc_top
        c.line(cx1 - 19.0 * sc_top, yy, cx1 + 19.0 * sc_top, yy)

    # 4x M3x0.5 tapped holes at (±25, ±25)
    c.setStrokeColor(colors.black)
    for sx in (-1, 1):
        for sy in (-1, 1):
            hx, hy = cx1 + sx * 25.0 * sc_top, cy1 + sy * 25.0 * sc_top
            c.setLineWidth(0.8)
            c.circle(hx, hy, 1.25 * sc_top)  # Ø2.5 tap drill
            c.saveState()
            c.setDash(2, 1.5)
            c.setLineWidth(0.45)
            c.circle(hx, hy, 1.50 * sc_top)  # M3 major thread
            c.restoreState()

    # Section A-A cutting plane line (horizontal through Y=0)
    c.saveState()
    c.setStrokeColor(colors.HexColor("#d62828"))
    c.setLineWidth(1.0)
    c.setDash([8, 3, 2, 3], 0)
    c.line(cx1 - 35 * sc_top, cy1, cx1 + 35 * sc_top, cy1)
    c.setFont("Helvetica-Bold", 9)
    c.setFillColor(colors.HexColor("#d62828"))
    c.drawString(cx1 - 37 * sc_top, cy1 + 2 * mm, "A")
    c.drawString(cx1 + 35.5 * sc_top, cy1 + 2 * mm, "A")
    c.restoreState()

    # Top view dimensions
    draw_dim_h(c, cx1 - 30 * sc_top, cx1 + 30 * sc_top, cy1 + 35 * sc_top, "60.00 ±0.05",
               cy1 + 30 * sc_top, cy1 + 30 * sc_top)
    draw_dim_h(c, cx1 - 25 * sc_top, cx1 + 25 * sc_top, cy1 + 32 * sc_top, "50.00 ±0.05 (4x M3)",
               cy1 + 25 * sc_top, cy1 + 25 * sc_top)
    draw_dim_h(c, cx1 - 19 * sc_top, cx1 + 19 * sc_top, cy1 - 34 * sc_top, "38.00 MICROFIN FIELD",
               cy1 - 19 * sc_top, cy1 - 19 * sc_top)
    draw_dim_v(c, cx1 - 35 * sc_top, cy1 - 30 * sc_top, cy1 + 30 * sc_top, "60.00 ±0.05",
               cx1 - 30 * sc_top, cx1 - 30 * sc_top)
    draw_dim_v(c, cx1 + 35 * sc_top, cy1 - 25 * sc_top, cy1 + 25 * sc_top, "50.00 ±0.05",
               cx1 + 25 * sc_top, cx1 + 25 * sc_top)

    # Callout leaders on top view
    c.setFont("Helvetica", 7.5)
    c.setFillColor(colors.black)
    c.drawString(cx1 + 33 * sc_top, cy1 + 26 * sc_top, "4x M3x0.5-6H DP 4.0")
    c.drawString(cx1 + 33 * sc_top, cy1 + 22.5 * sc_top, "(Ø2.50 DRILL DP 4.5)")
    c.drawString(cx1 + 33 * sc_top, cy1 - 18 * sc_top, "O-RING GROOVE:")
    c.drawString(cx1 + 33 * sc_top, cy1 - 21.5 * sc_top, "46.40 SQ CL, R5.0")
    c.drawString(cx1 + 33 * sc_top, cy1 - 25.0 * sc_top, "2.60 +0.10/-0 W x 1.50 ±0.05 D")
    c.drawString(cx1 + 33 * sc_top, cy1 - 28.5 * sc_top, "(FOR Ø2.0 EPDM CORD, 25% SQZ)")

    # =========================================================================
    # 2. SECTION VIEW A-A (Scale 3:1) — Lower-left quadrant
    # =========================================================================
    sc_sec = 2.6 * mm
    sx0, sy0 = 92.0 * mm, 72.0 * mm  # sy0 = Z=0 (IHS contact face!)

    c.setFont("Helvetica-Bold", 9.5)
    c.drawCentredString(sx0, sy0 + 28 * mm, "SECTION A-A (SCALE 2.6:1)")

    # Copper base cross-section outline (Z=0..6.5)
    c.setLineWidth(1.1)
    c.setStrokeColor(colors.black)
    c.setFillColor(colors.HexColor("#f4e2d8"))
    # Draw filled stepped profile
    p = c.beginPath()
    p.moveTo(sx0 - 23 * sc_sec, sy0)                  # Pedestal bottom left
    p.lineTo(sx0 + 23 * sc_sec, sy0)                  # Pedestal bottom right
    p.lineTo(sx0 + 23 * sc_sec, sy0 + 1.5 * sc_sec)   # Pedestal step
    p.lineTo(sx0 + 28 * sc_sec, sy0 + 1.5 * sc_sec)   # Mid neck bottom
    p.lineTo(sx0 + 28 * sc_sec, sy0 + 4.5 * sc_sec)   # Mid neck top (bracket seat)
    p.lineTo(sx0 + 30 * sc_sec, sy0 + 4.5 * sc_sec)   # Upper flange bottom
    p.lineTo(sx0 + 30 * sc_sec, sy0 + 6.5 * sc_sec)   # Top right
    p.lineTo(sx0 + 24.5 * sc_sec, sy0 + 6.5 * sc_sec) # O-ring right outer
    p.lineTo(sx0 + 24.5 * sc_sec, sy0 + 5.0 * sc_sec)
    p.lineTo(sx0 + 21.9 * sc_sec, sy0 + 5.0 * sc_sec)
    p.lineTo(sx0 + 21.9 * sc_sec, sy0 + 6.5 * sc_sec)
    p.lineTo(sx0 + 20.5 * sc_sec, sy0 + 6.5 * sc_sec) # Right return header
    p.lineTo(sx0 + 20.5 * sc_sec, sy0 + 4.0 * sc_sec)
    p.lineTo(sx0 - 20.5 * sc_sec, sy0 + 4.0 * sc_sec) # Fin floor Z=4.0
    p.lineTo(sx0 - 20.5 * sc_sec, sy0 + 6.5 * sc_sec) # Left return header
    p.lineTo(sx0 - 21.9 * sc_sec, sy0 + 6.5 * sc_sec)
    p.lineTo(sx0 - 21.9 * sc_sec, sy0 + 5.0 * sc_sec)
    p.lineTo(sx0 - 24.5 * sc_sec, sy0 + 5.0 * sc_sec)
    p.lineTo(sx0 - 24.5 * sc_sec, sy0 + 6.5 * sc_sec)
    p.lineTo(sx0 - 30 * sc_sec, sy0 + 6.5 * sc_sec)
    p.lineTo(sx0 - 30 * sc_sec, sy0 + 4.5 * sc_sec)
    p.lineTo(sx0 - 28 * sc_sec, sy0 + 4.5 * sc_sec)
    p.lineTo(sx0 - 28 * sc_sec, sy0 + 1.5 * sc_sec)
    p.lineTo(sx0 - 23 * sc_sec, sy0 + 1.5 * sc_sec)
    p.close()
    c.drawPath(p, fill=1, stroke=1)

    # Microfin wall visible behind cut plane (X in [-19, +19], Z=4.0..6.5)
    c.setFillColor(colors.HexColor("#d98b5f"))
    c.rect(sx0 - 19 * sc_sec, sy0 + 4.0 * sc_sec, 38 * sc_sec, 2.5 * sc_sec, fill=1, stroke=1)

    # Section dimensions
    draw_dim_v(c, sx0 - 34 * sc_sec, sy0, sy0 + 6.5 * sc_sec, "6.50 ±0.05", sx0 - 23 * sc_sec, sx0 - 30 * sc_sec)
    draw_dim_v(c, sx0 + 34 * sc_sec, sy0, sy0 + 1.5 * sc_sec, "1.50", sx0 + 23 * sc_sec, sx0 + 28 * sc_sec, text_offset=-4.5)
    draw_dim_v(c, sx0 + 40 * sc_sec, sy0 + 4.0 * sc_sec, sy0 + 6.5 * sc_sec, "2.50 FIN", sx0 + 19 * sc_sec, sx0 + 30 * sc_sec, text_offset=-4.5)
    draw_dim_h(c, sx0 - 23 * sc_sec, sx0 + 23 * sc_sec, sy0 - 9.0 * mm, "46.00 ±0.05 IHS PEDESTAL", sy0, sy0)
    draw_dim_h(c, sx0 - 28 * sc_sec, sx0 + 28 * sc_sec, sy0 - 16.0 * mm, "56.00 ±0.05 BRACKET SEAT", sy0 + 1.5 * sc_sec, sy0 + 1.5 * sc_sec)

    # Datum A + Flatness 0.02 + Ra <= 0.4 um directly on bottom contact face!
    draw_datum_a(c, sx0 - 14 * sc_sec, sy0)
    draw_fcf_flatness(c, sx0 + 2 * sc_sec, sy0 - 28 * mm, "0.02")
    c.setStrokeColor(colors.black)
    c.setLineWidth(0.7)
    c.line(sx0 + 2 * sc_sec, sy0 - 24.5 * mm, sx0 + 10 * sc_sec, sy0)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(sx0 + 12 * sc_sec, sy0 - 26 * mm, "IHS CONTACT FACE: Ra ≤ 0.4 μm (LAPPED)")

    # =========================================================================
    # 3. BOTTOM VIEW (Scale 1.45:1) — Upper-right quadrant
    # =========================================================================
    sc_bot = 1.45 * mm
    bx, by = 248.0 * mm, 218.0 * mm
    c.setFont("Helvetica-Bold", 9.5)
    c.drawCentredString(bx, by + 51 * mm, "BOTTOM VIEW — IHS CONTACT FACE (SCALE 1.45:1)")

    c.setLineWidth(1.0)
    c.setStrokeColor(colors.black)
    c.roundRect(bx - 30 * sc_bot, by - 30 * sc_bot, 60 * sc_bot, 60 * sc_bot, 3 * sc_bot)
    c.setLineWidth(0.75)
    c.roundRect(bx - 28 * sc_bot, by - 28 * sc_bot, 56 * sc_bot, 56 * sc_bot, 3 * sc_bot)
    c.setFillColor(colors.HexColor("#f7e5d7"))
    c.roundRect(bx - 23 * sc_bot, by - 23 * sc_bot, 46 * sc_bot, 46 * sc_bot, 2 * sc_bot, fill=1, stroke=1)

    # Overlay AM5 (37.5x37.5) & LGA1851 (37.5x45.0) IHS reference footprints in dashed lines
    c.saveState()
    c.setDash(3, 2)
    c.setLineWidth(0.6)
    c.setStrokeColor(colors.HexColor("#e63946"))
    c.rect(bx - 18.75 * sc_bot, by - 18.75 * sc_bot, 37.5 * sc_bot, 37.5 * sc_bot)
    c.setStrokeColor(colors.HexColor("#1d3557"))
    c.rect(bx - 18.75 * sc_bot, by - 22.5 * sc_bot, 37.5 * sc_bot, 45.0 * sc_bot)
    c.restoreState()

    c.setFont("Helvetica", 7.0)
    c.setFillColor(colors.HexColor("#e63946"))
    c.drawCentredString(bx, by + 4 * mm, "AM5 IHS (37.5x37.5)")
    c.setFillColor(colors.HexColor("#1d3557"))
    c.drawCentredString(bx, by - 5 * mm, "LGA1851 IHS (37.5x45.0)")
    c.setFillColor(colors.black)
    draw_dim_h(c, bx - 23 * sc_bot, bx + 23 * sc_bot, by - 35 * sc_bot, "46.00 ±0.05 SQ", by - 23 * sc_bot, by - 23 * sc_bot)
    draw_fcf_flatness(c, bx - 32 * mm, by - 62 * mm, "0.02")
    c.setFont("Helvetica-Bold", 7.5)
    c.drawString(bx - 6 * mm, by - 57.5 * mm, "DATUM A (IHS PEDESTAL)")
    c.drawString(bx - 6 * mm, by - 61.5 * mm, "FINISH: Ra <= 0.4 um")

    # =========================================================================
    # 4. DETAIL B — MICROFIN PROFILE (Scale 10:1) — Mid-right
    # =========================================================================
    sc_det = 10.0 * mm
    dx0, dy0 = 212.0 * mm, 88.0 * mm
    c.setFont("Helvetica-Bold", 9.0)
    c.drawString(dx0, dy0 + 44 * mm, "DETAIL B — MICROFIN PROFILE (SCALE 10:1)")

    c.setStrokeColor(colors.black)
    c.setFillColor(colors.HexColor("#e09f7d"))
    c.setLineWidth(0.9)
    # Base floor below fins
    c.rect(dx0, dy0, 5.2 * sc_det, 0.8 * sc_det, fill=1, stroke=1)
    # 6 representative fins (0.40 wide, 2.50 tall, 0.80 pitch)
    for k in range(6):
        fx = dx0 + (0.2 + k * 0.8) * sc_det
        c.rect(fx, dy0 + 0.8 * sc_det, 0.4 * sc_det, 2.5 * sc_det, fill=1, stroke=1)

    draw_dim_h(c, dx0 + 0.6 * sc_det, dx0 + 1.0 * sc_det, dy0 + 3.65 * sc_det, "0.40", dy0 + 3.3 * sc_det, dy0 + 3.3 * sc_det)
    draw_dim_h(c, dx0 + 1.8 * sc_det, dx0 + 2.6 * sc_det, dy0 + 3.65 * sc_det, "0.80 PITCH", dy0 + 3.3 * sc_det, dy0 + 3.3 * sc_det)
    draw_dim_v(c, dx0 + 5.7 * sc_det, dy0 + 0.8 * sc_det, dy0 + 3.3 * sc_det, "2.50 ±0.05", dx0 + 4.6 * sc_det, dx0 + 4.6 * sc_det, text_offset=-4.5)
    c.setFont("Helvetica", 7.0)
    c.setFillColor(colors.black)
    c.drawString(dx0, dy0 - 5.5 * mm, "47x PARALLEL SLITTING-SAW PASSES (38.00 FIELD)")
    c.drawString(dx0, dy0 - 9.5 * mm, "TOOL: Ø40 x 0.40 mm HSS/CARBIDE SLITTING SAW")

    # =========================================================================
    # 5. CAM & MACHINING NOTES BOX — Right column
    # =========================================================================
    nx, ny, nw, nh = 308.0 * mm, 64.0 * mm, 96.0 * mm, 215.0 * mm
    c.setLineWidth(0.9)
    c.rect(nx, ny, nw, nh)
    c.setFillColor(colors.HexColor("#1d3557"))
    c.rect(nx, ny + nh - 7.5 * mm, nw, 7.5 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(nx + 3 * mm, ny + nh - 5.2 * mm, "CAM & MANUFACTURING NOTES (SÜTUN-001)")

    notes = [
        "1. MATERIAL: C11000 Electrolytic Tough Pitch (ETP)",
        "   or C10100 OFHC Copper. ZERO ALUMINIUM.",
        "2. RAW STOCK: 65 x 65 x 10 mm copper plate.",
        "3. OP1 (TOP / FIN SIDE) — Vice / Soft Jaws:",
        "   - Face top datum Z=6.50, profile 60x60 R3.0.",
        "   - Mill left/right return headers (Ø1.5 mm EM).",
        "   - Cut 47 microfin slots (0.40 W x 2.50 D,",
        "     0.80 pitch) using Ø40 x 0.40 mm carbide/HSS",
        "     slitting saw (Z=80T): 1800 RPM (Vc=226 m/min",
        "     carbide / 600 RPM HSS), feed 60-90 mm/min,",
        "     2 step-down passes (1.25 mm/pass), heavy",
        "     flood emulsion coolant, climb cut.",
        "   - Mill O-ring groove (2.60 W x 1.50 D) w/ Ø2.0",
        "     carbide endmill, finish walls Ra ≤ 1.6 μm.",
        "   - Drill 4x Ø2.50 DP 4.5 & form/cut tap M3x0.5.",
        "4. OP2 (BOTTOM / IHS SIDE) — Dedicated Soft Jaws:",
        "   - Clamp on 60x60 outer flange (Z=4.5..6.5).",
        "   - Machine 56x56 bracket retention neck &",
        "     46x46 x 1.50 raised IHS contact pedestal.",
        "   - Fly-cut + lap IHS contact face (Datum A) on",
        "     cast-iron lapping plate / 1200-2000 grit SiC",
        "     to FLATNESS ≤ 0.02 mm, Ra ≤ 0.4 μm.",
        "5. DEBURR: Ultrasonic clean + soft nylon brush",
        "   along fin direction to clear copper burrs.",
        "6. OPTIONAL FINISH: Electroless Nickel plating",
        "   (3-5 μm, mid-P 6-9% P) for tarnish resistance.",
        "7. GENERAL TOLERANCES: ISO 2768-mK unless noted.",
        "8. PRESSURE TEST: Hydrostatic 1.5 bar (150 kPa)",
        "   for 30 min assembled with SUTUN-002 & EPDM.",
    ]
    c.setFillColor(colors.black)
    c.setFont("Helvetica", 6.8)
    ty = ny + nh - 12.0 * mm
    for line in notes:
        c.drawString(nx + 2.5 * mm, ty, line)
        ty -= 4.2 * mm

    # =========================================================================
    # 6. TITLE BLOCK — Bottom right
    # =========================================================================
    tx, ty, tw, th = 225.0 * mm, 12.0 * mm, 179.0 * mm, 46.0 * mm
    c.setLineWidth(1.1)
    c.rect(tx, ty, tw, th)
    c.setLineWidth(0.5)
    c.line(tx, ty + 32 * mm, tx + tw, ty + 32 * mm)
    c.line(tx, ty + 18 * mm, tx + tw, ty + 18 * mm)
    c.line(tx + 95 * mm, ty, tx + 95 * mm, ty + 32 * mm)
    c.line(tx + 140 * mm, ty, tx + 140 * mm, ty + 32 * mm)

    c.setFont("Helvetica-Bold", 11.5)
    c.drawString(tx + 4 * mm, ty + 39.5 * mm, "SARNIÇ S1 (SRN-S1) — SÜTUN CPU WATER BLOCK")
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(tx + 4 * mm, ty + 34.0 * mm, "COPPER BASE COLDPLATE (AM5 / LGA1851)")

    c.setFont("Helvetica", 7.0)
    c.drawString(tx + 4 * mm, ty + 27.5 * mm, "PART NUMBER:")
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(tx + 4 * mm, ty + 21.5 * mm, "SRN-S1-SUTUN-001")

    c.setFont("Helvetica", 7.0)
    c.drawString(tx + 98 * mm, ty + 27.5 * mm, "MATERIAL:")
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(tx + 98 * mm, ty + 21.5 * mm, "C11000 Copper")

    c.setFont("Helvetica", 7.0)
    c.drawString(tx + 143 * mm, ty + 27.5 * mm, "REV / SHEET:")
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(tx + 143 * mm, ty + 21.5 * mm, "Rev A  |  1 / 1")

    c.setFont("Helvetica", 7.0)
    c.drawString(tx + 4 * mm, ty + 13.0 * mm, "MASS (CALC): 152 g (16.97 cm³)  |  UNITS: mm  |  ISO 2768-mK")
    c.drawString(tx + 4 * mm, ty + 7.5 * mm, "CAD MASTER: cad/nx/sutun/SRN-S1-SUTUN-001_copper_base.prt (NX 2206)")
    c.drawString(tx + 4 * mm, ty + 2.5 * mm, "LICENSE: Open-Source Hardware (TurkisiEngineering/SARNIC — Issue #8)")

    c.drawString(tx + 98 * mm, ty + 13.0 * mm, "SCALE: 2:1 / 2.6:1")
    c.drawString(tx + 98 * mm, ty + 7.5 * mm, "PROJ: 3rd Angle")
    c.drawString(tx + 98 * mm, ty + 2.5 * mm, "FLATNESS: 0.02 mm")

    c.drawString(tx + 143 * mm, ty + 13.0 * mm, "DATE: 2026-12-01")
    c.drawString(tx + 143 * mm, ty + 7.5 * mm, "CHECKED: NX + OCP")
    c.drawString(tx + 143 * mm, ty + 2.5 * mm, "dP: 1.77 kPa@2L/m")

    c.showPage()
    c.save()
    print(f"Generated engineering drawing PDF: {OUT_PDF} ({os.path.getsize(OUT_PDF)} bytes)")


if __name__ == "__main__":
    main()
