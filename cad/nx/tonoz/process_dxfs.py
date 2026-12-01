#!/usr/bin/env python3
"""
SARNIÇ S1 (SRN-S1) — Tonoz Flat-Pattern DXF Layer Processor & Renderer

Reads raw Siemens NX 2206 Flat Pattern DXFs from _work/tonoz_dxf_raw/,
remaps NX entity colors to clean fabrication CAD layers:
  - CONTOUR    (color 7 white, continuous)  <- NX color 163 (outer blank boundary)
  - HOLES      (color 4 cyan, continuous)   <- NX color 150 (interior cutouts & holes)
  - BEND_LINES (color 1 red, dashed)        <- NX color 32 (bend up) / 193 (bend down)
  - ETCH       (color 3 green, continuous)  <- Part ID, material, flat dims, bend callouts

Writes:
  - release/dxf/SRN-S1-TONOZ-001.dxf ... SRN-S1-TONOZ-008.dxf
  - docs/img/tonoz_flat_patterns.png (high-DPI 2x4 engineering sheet of all 8 flat patterns)
  - _work/tonoz/dxf_summary.json
"""
import json
import math
import os
import sys

import ezdxf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Arc

REPO = sys.argv[1] if len(sys.argv) > 1 else r"D:\NX_MCP_WORKSPACE\sarnic_wt\issue-6-tonoz"
RAW_DIR = os.path.join(REPO, "_work", "tonoz_dxf_raw")
OUT_DXF_DIR = os.path.join(REPO, "release", "dxf")
IMG_DIR = os.path.join(REPO, "docs", "img")
RES_JSON = os.path.join(REPO, "_work", "tonoz", "result.json")
SUM_JSON = os.path.join(REPO, "_work", "tonoz", "dxf_summary.json")

os.makedirs(OUT_DXF_DIR, exist_ok=True)
os.makedirs(IMG_DIR, exist_ok=True)

PARTS_ORDER = [
    ("TONOZ-001", "SRN-S1-TONOZ-001", "SRN-S1-TONOZ-001_spine",          "Spine (2 bends)"),
    ("TONOZ-002", "SRN-S1-TONOZ-002", "SRN-S1-TONOZ-002_front_plate",    "Front Plate (flat)"),
    ("TONOZ-003", "SRN-S1-TONOZ-003", "SRN-S1-TONOZ-003_rear_plate",     "Rear Plate (flat)"),
    ("TONOZ-004", "SRN-S1-TONOZ-004", "SRN-S1-TONOZ-004_shell_a",        "Shell A — Top+Side A (2 bends)"),
    ("TONOZ-005", "SRN-S1-TONOZ-005", "SRN-S1-TONOZ-005_shell_b",        "Shell B — Bot+Side B (2 bends)"),
    ("TONOZ-006", "SRN-S1-TONOZ-006", "SRN-S1-TONOZ-006_psu_bracket",    "PSU Bracket (1 bend)"),
    ("TONOZ-007", "SRN-S1-TONOZ-007", "SRN-S1-TONOZ-007_rad_bracket",    "280 Rad Bracket (2 bends)"),
    ("TONOZ-008", "SRN-S1-TONOZ-008", "SRN-S1-TONOZ-008_small_brackets", "Riser/SSD/GND Bracket (1 bend)"),
]


def classify_color(col):
    if col == 163:
        return "CONTOUR", None
    if col == 150:
        return "HOLES", None
    if col == 32:
        return "BEND_LINES", "UP 90° R1.5 K0.42"
    if col == 193:
        return "BEND_LINES", "DOWN 90° R1.5 K0.42"
    return "CONTOUR", None


def entity_bbox(ent):
    t = ent.dxftype()
    if t == "LINE":
        p1, p2 = ent.dxf.start, ent.dxf.end
        return min(p1.x, p2.x), min(p1.y, p2.y), max(p1.x, p2.x), max(p1.y, p2.y)
    if t == "CIRCLE":
        c, r = ent.dxf.center, ent.dxf.radius
        return c.x - r, c.y - r, c.x + r, c.y + r
    if t == "ARC":
        c, r = ent.dxf.center, ent.dxf.radius
        return c.x - r, c.y - r, c.x + r, c.y + r
    if t == "LWPOLYLINE":
        xs = [p[0] for p in ent.get_points()]
        ys = [p[1] for p in ent.get_points()]
        return min(xs), min(ys), max(xs), max(ys)
    return None


def process_one(pid, short_id, full_code, title, part_info):
    raw_path = os.path.join(RAW_DIR, f"{full_code}_flat.dxf")
    out_path = os.path.join(OUT_DXF_DIR, f"{short_id}.dxf")
    if not os.path.isfile(raw_path):
        raise FileNotFoundError(f"Missing raw NX flat DXF: {raw_path}")

    src = ezdxf.readfile(raw_path)
    dst = ezdxf.new("R2000")
    dst.units = ezdxf.units.MM

    if "DASHED" not in dst.linetypes:
        dst.linetypes.add("DASHED", pattern=[0.6, 0.4, -0.2], description="Dashed __ __ __")

    dst.layers.add("CONTOUR", color=7, linetype="CONTINUOUS")
    dst.layers.add("HOLES", color=4, linetype="CONTINUOUS")
    dst.layers.add("BEND_LINES", color=1, linetype="DASHED")
    dst.layers.add("ETCH", color=3, linetype="CONTINUOUS")

    msp_src = src.modelspace()
    msp_dst = dst.modelspace()

    counts = {"CONTOUR": 0, "HOLES": 0, "BEND_LINES": 0, "ETCH": 0}
    xmin, ymin, xmax, ymax = 1e9, 1e9, -1e9, -1e9
    bend_labels = []
    plot_items = []

    for ent in msp_src:
        t = ent.dxftype()
        if t not in ("LINE", "CIRCLE", "ARC", "LWPOLYLINE"):
            continue
        col = ent.dxf.color
        layer, blabel = classify_color(col)
        bb = entity_bbox(ent)
        if bb is not None:
            xmin = min(xmin, bb[0])
            ymin = min(ymin, bb[1])
            xmax = max(xmax, bb[2])
            ymax = max(ymax, bb[3])

        dxfattribs = {"layer": layer}
        if t == "LINE":
            p1, p2 = ent.dxf.start, ent.dxf.end
            msp_dst.add_line((p1.x, p1.y), (p2.x, p2.y), dxfattribs=dxfattribs)
            plot_items.append(("LINE", layer, (p1.x, p1.y, p2.x, p2.y)))
            if blabel is not None:
                bend_labels.append(((0.5 * (p1.x + p2.x), 0.5 * (p1.y + p2.y)), blabel))
        elif t == "CIRCLE":
            c, r = ent.dxf.center, ent.dxf.radius
            msp_dst.add_circle((c.x, c.y), r, dxfattribs=dxfattribs)
            plot_items.append(("CIRCLE", layer, (c.x, c.y, r)))
        elif t == "ARC":
            c, r = ent.dxf.center, ent.dxf.radius
            a0, a1 = ent.dxf.start_angle, ent.dxf.end_angle
            msp_dst.add_arc((c.x, c.y), r, a0, a1, dxfattribs=dxfattribs)
            plot_items.append(("ARC", layer, (c.x, c.y, r, a0, a1)))
        elif t == "LWPOLYLINE":
            pts = [(p[0], p[1]) for p in ent.get_points()]
            msp_dst.add_lwpolyline(pts, close=ent.closed, dxfattribs=dxfattribs)
            plot_items.append(("POLY", layer, pts))
        counts[layer] += 1

    w = round(xmax - xmin, 2)
    h = round(ymax - ymin, 2)

    # Add ETCH annotations (part ID, material, flat blank dims, bend callouts)
    th = max(3.5, min(7.0, 0.025 * max(w, h)))
    hdr = f"{short_id} | AL5052-H32 t=1.5mm | BLANK {w:.2f} x {h:.2f} mm | R_in=1.5 K=0.42"
    msp_dst.add_text(hdr, dxfattribs={"layer": "ETCH", "height": th, "insert": (xmin, ymax + 0.6 * th)})
    counts["ETCH"] += 1

    # Deduplicate bend callouts by rounded midpoint
    seen_b = set()
    for (mx, my), blabel in bend_labels:
        key = (round(mx, 0), round(my, 0))
        if key in seen_b:
            continue
        seen_b.add(key)
        msp_dst.add_text(blabel, dxfattribs={"layer": "ETCH", "height": 0.75 * th, "insert": (mx + 1.5, my + 1.5)})
        counts["ETCH"] += 1

    dst.saveas(out_path)
    return {
        "short_id": short_id,
        "title": title,
        "dxf_path": out_path,
        "blank_w_mm": w,
        "blank_h_mm": h,
        "bbox": [xmin, ymin, xmax, ymax],
        "entity_counts": counts,
        "bend_lines": len(seen_b),
        "plot_items": plot_items,
    }


def render_sheet(records):
    fig, axes = plt.subplots(2, 4, figsize=(22, 11.5), dpi=180)
    fig.patch.set_facecolor("white")
    fig.suptitle(
        "SARNIÇ S1 (SRN-S1-TONOZ) — Sheet Metal Flat Patterns (AL5052-H32, t = 1.5 mm, R_in = 1.5 mm, K = 0.42)\n"
        "Layers: Black = CONTOUR | Blue = HOLES/VENTS | Red Dashed = BEND_LINES",
        fontsize=14, fontweight="bold", y=0.98,
    )

    styles = {
        "CONTOUR":    ("#111111", "-",  1.25),
        "HOLES":      ("#0077b6", "-",  0.65),
        "BEND_LINES": ("#d62828", "--", 1.15),
    }

    for ax, rec in zip(axes.flat, records):
        ax.set_facecolor("#fafafa")
        for kind, layer, data in rec["plot_items"]:
            col, ls, lw = styles.get(layer, ("#111111", "-", 0.8))
            if kind == "LINE":
                x1, y1, x2, y2 = data
                ax.plot([x1, x2], [y1, y2], color=col, linestyle=ls, linewidth=lw)
            elif kind == "CIRCLE":
                cx, cy, r = data
                ax.add_patch(Circle((cx, cy), r, fill=False, edgecolor=col, linestyle=ls, linewidth=lw))
            elif kind == "ARC":
                cx, cy, r, a0, a1 = data
                ax.add_patch(Arc((cx, cy), 2 * r, 2 * r, angle=0, theta1=a0, theta2=a1, edgecolor=col, linestyle=ls, linewidth=lw))
            elif kind == "POLY":
                xs = [p[0] for p in data]
                ys = [p[1] for p in data]
                ax.plot(xs, ys, color=col, linestyle=ls, linewidth=lw)

        xmin, ymin, xmax, ymax = rec["bbox"]
        pad = 0.08 * max(xmax - xmin, ymax - ymin)
        ax.set_xlim(xmin - pad, xmax + pad)
        ax.set_ylim(ymin - pad, ymax + pad)
        ax.set_aspect("equal", adjustable="box")
        ax.grid(True, linestyle=":", linewidth=0.4, alpha=0.5)
        ax.set_title(
            f"{rec['short_id']} — {rec['title']}\nBlank: {rec['blank_w_mm']:.2f} × {rec['blank_h_mm']:.2f} mm | Bends: {rec['bend_lines']}",
            fontsize=9.5, fontweight="bold", pad=6,
        )
        ax.tick_params(labelsize=7)

    plt.tight_layout(rect=[0, 0, 1, 0.93], h_pad=2.2, w_pad=1.5)
    out_png = os.path.join(IMG_DIR, "tonoz_flat_patterns.png")
    fig.savefig(out_png, dpi=180)
    plt.close(fig)
    return out_png


def main():
    with open(RES_JSON, "r", encoding="utf-8") as f:
        nx_res = json.load(f)

    records = []
    summary = {}
    for pid, short_id, full_code, title in PARTS_ORDER:
        rec = process_one(pid, short_id, full_code, title, nx_res["parts"].get(pid, {}))
        records.append(rec)
        summary[short_id] = {
            "title": rec["title"],
            "dxf": rec["dxf_path"],
            "blank_mm": [rec["blank_w_mm"], rec["blank_h_mm"]],
            "entity_counts": rec["entity_counts"],
            "bend_lines": rec["bend_lines"],
        }

    png_path = render_sheet(records)
    summary["render_png"] = png_path
    with open(SUM_JSON, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"Processed {len(records)} flat-pattern DXFs -> {OUT_DXF_DIR}")
    print(f"Rendered flat-pattern overview -> {png_path}")


if __name__ == "__main__":
    main()
