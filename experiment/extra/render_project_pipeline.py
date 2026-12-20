"""Render an English overview flowchart for the Gefitinib synthesis project."""
from pathlib import Path
import argparse

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "experiment" / "figures" / "project_pipeline_overview.png"
W, H = 2800, 1600

BG = "#F5F8FC"
INK = "#203247"
MUTED = "#5D6D7E"
LINE = "#9AAABD"
WHITE = "#FFFFFF"
BLUE = "#3478A8"
TEAL = "#2E897C"
AMBER = "#BE821C"
PURPLE = "#7865A8"
NAVY = "#294B6A"
PALE_BLUE = "#EAF2F8"
PALE_TEAL = "#EAF5F2"
PALE_AMBER = "#FBF3E4"
PALE_PURPLE = "#F1EEF8"
PALE_NAVY = "#EAF0F5"

FONT_DIR = Path(r"C:\Windows\Fonts")
FONT_REG = FONT_DIR / "segoeui.ttf"
FONT_BOLD = FONT_DIR / "segoeuib.ttf"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD if bold else FONT_REG
    return ImageFont.truetype(str(path), size=size)


def centered_lines(draw, lines, center, y, face, fill, gap=8):
    x = center[0]
    for line in lines:
        box = draw.textbbox((0, 0), line, font=face)
        width = box[2] - box[0]
        height = box[3] - box[1]
        draw.text((x - width / 2, y), line, font=face, fill=fill)
        y += height + gap


def card(draw, box, title, body, accent, fill=WHITE, title_size=31, body_size=25):
    x1, y1, x2, y2 = box
    draw.rounded_rectangle(box, radius=24, fill=fill, outline="#D6E0EA", width=3)
    draw.rounded_rectangle((x1 + 2, y1 + 2, x2 - 2, y1 + 14), radius=8, fill=accent)
    title_font = font(title_size, True)
    body_font = font(body_size, False)
    centered_lines(draw, [title], ((x1 + x2) / 2, y1), y1 + 31, title_font, accent, gap=0)
    # Center the body block vertically below the title area.
    heights = [draw.textbbox((0, 0), line, font=body_font)[3] for line in body]
    line_gap = 7
    total_h = sum(heights) + line_gap * max(0, len(body) - 1)
    start_y = y1 + 82 + max(0, (y2 - y1 - 95 - total_h) / 2)
    centered_lines(draw, body, ((x1 + x2) / 2, start_y), start_y, body_font, INK, gap=line_gap)


def arrow(draw, start, end, color=LINE, width=6, head=17):
    draw.line((start, end), fill=color, width=width)
    import math

    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    left = (end[0] - head * math.cos(angle - math.pi / 6),
            end[1] - head * math.sin(angle - math.pi / 6))
    right = (end[0] - head * math.cos(angle + math.pi / 6),
             end[1] - head * math.sin(angle + math.pi / 6))
    draw.polygon((end, left, right), fill=color)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--overwrite", action="store_true", help="Replace this script's existing output PNG")
    args = parser.parse_args()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.exists() and not args.overwrite:
        raise FileExistsError(f"Refusing to overwrite existing figure: {OUT}")

    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)

    # Heading
    draw.text((120, 55), "GEFITINIB SYNTHESIS PROJECT", font=font(60, True), fill=INK)
    draw.text((124, 132), "Project workflow: route prediction, reaction analysis, and evidence integration",
              font=font(29), fill=MUTED)
    draw.line((120, 184, W - 120, 184), fill="#DCE5EE", width=3)

    # Main route pipeline
    top_y, top_h, box_w = 230, 205, 740
    boxes = [(120, top_y, 120 + box_w, top_y + top_h),
             (1030, top_y, 1030 + box_w, top_y + top_h),
             (1940, top_y, 1940 + box_w, top_y + top_h)]
    card(draw, boxes[0], "1  TARGET DEFINITION",
         ["Gefitinib structure and SMILES", "Selection rationale"], BLUE, PALE_BLUE)
    card(draw, boxes[1], "2  RETROSYNTHESIS",
         ["AiZynthFinder + SynthEx", "Two-step route predictions", "Stock checks differ by tool"], BLUE, PALE_BLUE)
    card(draw, boxes[2], "3  REACTION INTERPRETATION",
         ["Step 1  Quinazoline C4 amination (SNAr)", "Step 2  Phenolic O-alkylation (Williamson SN2)"], BLUE, PALE_BLUE,
         title_size=29, body_size=23)
    arrow(draw, (860, top_y + top_h / 2), (1010, top_y + top_h / 2), BLUE)
    arrow(draw, (1770, top_y + top_h / 2), (1920, top_y + top_h / 2), BLUE)

    # Branch into the three analysis tracks.
    hub_y = 495
    route_center = (2310, top_y + top_h)
    draw.line((route_center, (route_center[0], hub_y), (115, hub_y)), fill=LINE, width=5)
    draw.text((135, 510), "PARALLEL ANALYSIS TRACKS", font=font(23, True), fill=MUTED)

    row_y = [570, 815, 1060]
    row_h = 185
    centers = [y + row_h / 2 for y in row_y]
    # Vertical distribution spine and arrows into each row.
    draw.line((115, hub_y, 115, centers[-1]), fill=LINE, width=5)
    for cy in centers:
        arrow(draw, (115, cy), (145, cy), LINE, width=5, head=15)

    xs = [160, 1015, 1870]
    w = 770
    row_cards = [
        (TEAL, PALE_TEAL,
         [("CONDITION PREDICTION", ["ASKCOS v2 + Parrot", "Solvent, reagent, and temperature ranks"]),
          ("LITERATURE CROSS-CHECK", ["Compare model recommendations", "with patent precedent"]),
          ("SCREENING CONDITIONS", ["Candidate conditions for each", "forward reaction step"])]),
        (AMBER, PALE_AMBER,
         [("YIELD MODEL SCOPE", ["Yield-BERT + DRFP / Random Forest", "Buchwald-Hartwig-trained models"]),
          ("DOMAIN-AWARE DATA", ["Filter public USPTO-yield records", "separately for SNAr and SN2"]),
          ("EXPLORATORY RF PILOT", ["Clean labels  ->  2048-bit DRFP  ->  RF", "Not a Gefitinib yield prediction"])]),
    ]
    for y, (accent, fill, specs) in zip(row_y[:2], row_cards):
        row_boxes = [(x, y, x + w, y + row_h) for x in xs]
        for box, (title, body) in zip(row_boxes, specs):
            card(draw, box, title, body, accent, fill, title_size=27, body_size=23)
        arrow(draw, (xs[0] + w + 20, y + row_h / 2), (xs[1] - 20, y + row_h / 2), accent)
        arrow(draw, (xs[1] + w + 20, y + row_h / 2), (xs[2] - 20, y + row_h / 2), accent)

    # Supplementary calculations and workflow checks are parallel analyses.
    supplemental_y = row_y[2]
    supplemental_w = 570
    supplemental_xs = [160, 790, 1420, 2050]
    supplemental_specs = [
        ("MOPAC PM6", ["pKa, orbital, and site descriptors"]),
        ("EPI SUITE", ["Melting / boiling estimates", "Phase-state analysis"]),
        ("DISCOVERY STUDIO", ["3D CPK views + direct atom–atom distances",
                              "Cross-check against PM6 probe metrics"]),
        ("HARNESS COMPARISON", ["OpenCode / Pi / Feynman", "Availability only; no quality comparison"]),
    ]
    for x, (title, body) in zip(supplemental_xs, supplemental_specs):
        card(draw, (x, supplemental_y, x + supplemental_w, supplemental_y + row_h),
             title, body, PURPLE, PALE_PURPLE, title_size=25, body_size=21)

    # Merge analysis tracks into an evidence-based conclusion.
    merge_y = 1295
    right_bus_x = 2690
    # Conditions and yield tracks join from the right edge; supplementary outputs
    # join from below. Keep the connectors outside the analysis cards.
    for cy in centers[:2]:
        arrow(draw, (xs[2] + w, cy), (right_bus_x, cy), LINE, width=4, head=12)
    draw.line((right_bus_x, centers[0], right_bus_x, merge_y), fill=LINE, width=5)
    supplement_centers = [x + supplemental_w / 2 for x in supplemental_xs]
    for cx in supplement_centers:
        arrow(draw, (cx, supplemental_y + row_h), (cx, merge_y), LINE, width=4, head=12)
    draw.line((supplement_centers[0], merge_y, right_bus_x, merge_y), fill=LINE, width=5)

    final_y, final_h = 1350, 180
    final_boxes = [(440, final_y, 1250, final_y + final_h),
                   (1510, final_y, 2320, final_y + final_h)]
    arrow(draw, (890, merge_y), (890, final_y - 16), NAVY)
    card(draw, final_boxes[0], "4  EVIDENCE INTEGRATION",
         ["Routes + conditions + yield applicability", "Literature + computed and 3D evidence + limitations"], NAVY, PALE_NAVY,
         title_size=30, body_size=23)
    arrow(draw, (1250, final_y + final_h / 2), (1490, final_y + final_h / 2), NAVY)
    card(draw, final_boxes[1], "PROJECT CONCLUSION",
         ["Evidence-based route and condition rationale", "Yield applicability and scope limits"], NAVY, PALE_NAVY,
         title_size=30, body_size=23)

    image.save(OUT, format="PNG", dpi=(300, 300), optimize=True)
    print(OUT)
    print(f"size={image.width}x{image.height}; dpi=300")


if __name__ == "__main__":
    main()
