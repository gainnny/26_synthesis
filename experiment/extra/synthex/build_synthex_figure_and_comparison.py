"""Build the report-ready SynthEx route figure and AiZynthFinder comparison CSV.

Inputs are read-only. Outputs are created only when none of the requested target
files already exist. The route labels describe retrosynthetic disconnections;
they do not assert experimental validation.
"""
from __future__ import annotations

import csv
import json
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, PngImagePlugin
from rdkit import Chem, rdBase
from rdkit.Chem import Draw


ROOT = Path(__file__).resolve().parents[3]
ROUTE_JSON = ROOT / "experiment/tools/synthex-code/runs/gefitinib-3.5-flash-guided-20261217/output/gefitinib/work/routes.llm_guided.json"
STRATEGY_JSON = ROOT / "experiment/tools/synthex-code/runs/gefitinib-3.5-flash-guided-20261217/output/gefitinib/strategy_tree.json"
SYNTH_STATUS = ROOT / "experiment/tools/synthex-code/runs/gefitinib-3.5-flash-guided-20261217/logs/gefitinib-synthex-code-gemini35flash-guided-20261217/gefitinib/status.log"
AIZ_SUMMARY = ROOT / "experiment/raw/aizynth_summary.json"
AIZ_ROUTE = ROOT / "experiment/route_reactions.json"
FIGURE = ROOT / "experiment/figures/fig_synthex_route.png"
TABLE = ROOT / "experiment/extra/synthex/synthex_vs_aizynth_comparison.csv"

TARGET_SMILES = "COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1OCCCN1CCOCC1"
INTERMEDIATE_SMILES = "COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1O"
ALKYL_CHLORIDE_SMILES = "ClCCCN1CCOCC1"
CHLOROQUINAZOLINOL_SMILES = "COc1cc2ncnc(Cl)c2cc1O"
ANILINE_SMILES = "Nc1ccc(F)c(Cl)c1"

BG = "#F5F7FB"
CARD = "#FFFFFF"
INK = "#172B4D"
MUTED = "#52657A"
LINE = "#2B6F77"
ACCENT = "#C87923"
PALE = "#EAF2F4"
BORDER = "#CBD5E1"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf"]
        if bold else
        [r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\segoeui.ttf"]
    )
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            pass
    return ImageFont.load_default()


def require_new_outputs() -> None:
    for output in (FIGURE, TABLE):
        if output.exists():
            raise FileExistsError(f"Refusing to overwrite existing output: {output}")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def validate_synthex_route(route: list[dict]) -> tuple[dict, dict, dict, dict, dict]:
    root = route[0]
    if root["smiles"] != TARGET_SMILES:
        raise ValueError("SynthEx route target does not match the Gefitinib target SMILES")
    rxn1 = root["children"][0]
    products1 = rxn1["children"]
    intermediate = next(m for m in products1 if m["smiles"] == INTERMEDIATE_SMILES)
    alkyl_chloride = next(m for m in products1 if m["smiles"] == ALKYL_CHLORIDE_SMILES)
    rxn2 = intermediate["children"][0]
    products2 = rxn2["children"]
    chloroquinazolinol = next(m for m in products2 if m["smiles"] == CHLOROQUINAZOLINOL_SMILES)
    aniline = next(m for m in products2 if m["smiles"] == ANILINE_SMILES)
    return root, rxn1, intermediate, rxn2, {
        "alkyl_chloride": alkyl_chloride,
        "chloroquinazolinol": chloroquinazolinol,
        "aniline": aniline,
    }


def molecule_image(smiles: str, width: int, height: int) -> Image.Image:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"RDKit could not parse SMILES: {smiles}")
    image = Draw.MolToImage(mol, size=(width, height), kekulize=True, fitImage=True)
    image = image.convert("RGB")
    image.thumbnail((width, height), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (width, height), CARD)
    canvas.paste(image, ((width - image.width) // 2, (height - image.height) // 2))
    return canvas


def wrap_lines(draw: ImageDraw.ImageDraw, value: str, use_font, max_width: int) -> list[str]:
    words = value.split()
    lines: list[str] = []
    current = ""
    for word in words:
        proposed = f"{current} {word}".strip()
        if current and draw.textbbox((0, 0), proposed, font=use_font)[2] > max_width:
            lines.append(current)
            current = word
        else:
            current = proposed
    if current:
        lines.append(current)
    return lines


def draw_wrapped(draw: ImageDraw.ImageDraw, xy: tuple[int, int], value: str, use_font,
                 max_width: int, fill: str, spacing: int = 7) -> int:
    x, y = xy
    lines = wrap_lines(draw, value, use_font, max_width)
    for line in lines:
        draw.text((x, y), line, font=use_font, fill=fill)
        y += use_font.size + spacing
    return y


def rounded_card(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], radius: int = 22) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=CARD, outline=BORDER, width=3)


def draw_molecule_card(canvas: Image.Image, box: tuple[int, int, int, int], smiles: str,
                       name: str, role: str, image_height: int) -> None:
    draw = ImageDraw.Draw(canvas)
    x1, y1, x2, y2 = box
    rounded_card(draw, box)
    im = molecule_image(smiles, x2 - x1 - 42, image_height)
    canvas.paste(im, (x1 + 21, y1 + 16))
    draw = ImageDraw.Draw(canvas)
    name_y = y1 + image_height + 23
    name_font = font(27, bold=True)
    name_end = draw_wrapped(draw, (x1 + 25, name_y), name, name_font, x2 - x1 - 50, INK, 3)
    role_font = font(20)
    draw_wrapped(draw, (x1 + 25, min(name_end + 6, y2 - 34)), role, role_font,
                 x2 - x1 - 50, MUTED, 2)


def arrow(draw: ImageDraw.ImageDraw, points: list[tuple[int, int]], color: str = LINE,
          width: int = 6, head: int = 18) -> None:
    draw.line(points, fill=color, width=width, joint="curve")
    x0, y0 = points[-2]
    x1, y1 = points[-1]
    if abs(x1 - x0) >= abs(y1 - y0):
        sign = 1 if x1 >= x0 else -1
        tri = [(x1, y1), (x1 - sign * head, y1 - head // 2), (x1 - sign * head, y1 + head // 2)]
    else:
        sign = 1 if y1 >= y0 else -1
        tri = [(x1, y1), (x1 - head // 2, y1 - sign * head), (x1 + head // 2, y1 - sign * head)]
    draw.polygon(tri, fill=color)


def draw_figure() -> None:
    width, height = 2400, 1280
    canvas = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(canvas)

    draw.text((70, 38), "SynthEx Retrosynthesis of Gefitinib", font=font(48, True), fill=INK)
    draw.text((72, 102), "Two-step, prompt-guided route | Retrosynthetic direction: target → precursors",
              font=font(25), fill=MUTED)

    header_font = font(26, True)
    draw.text((88, 173), "TARGET", font=header_font, fill=INK)
    draw.text((825, 173), "STEP 1 PRECURSORS", font=header_font, fill=INK)
    draw.text((1648, 173), "STEP 2 PRECURSORS", font=header_font, fill=INK)

    # Cards: target, the two products of the first cut, then the second-cut fragments.
    draw_molecule_card(canvas, (65, 285, 570, 760), TARGET_SMILES, "Gefitinib", "Target molecule", 260)
    draw_molecule_card(canvas, (805, 235, 1410, 610), INTERMEDIATE_SMILES,
                       "4-(3-Chloro-4-fluoroanilino)-7-methoxyquinazolin-6-ol",
                       "Phenolic intermediate", 190)
    draw_molecule_card(canvas, (805, 745, 1410, 1050), ALKYL_CHLORIDE_SMILES,
                       "4-(3-Chloropropyl)morpholine", "Terminal precursor", 125)
    draw_molecule_card(canvas, (1650, 235, 2315, 610), CHLOROQUINAZOLINOL_SMILES,
                       "4-Chloro-7-methoxyquinazolin-6-ol", "Terminal precursor", 190)
    draw_molecule_card(canvas, (1650, 745, 2315, 1050), ANILINE_SMILES,
                       "3-Chloro-4-fluoroaniline", "Terminal precursor", 125)

    draw = ImageDraw.Draw(canvas)
    # First retro-disconnection: target branches to the phenol and alkyl chloride.
    arrow(draw, [(570, 500), (680, 500), (680, 420), (805, 420)])
    arrow(draw, [(680, 500), (680, 895), (805, 895)])
    draw.rounded_rectangle((590, 315, 790, 390), radius=15, fill=PALE, outline=BORDER, width=2)
    draw.text((606, 328), "STEP 1", font=font(23, True), fill=ACCENT)
    draw_wrapped(draw, (606, 355), "Aryl O–propyl ether cleavage", font(16), 174, INK, 1)

    # Second retro-disconnection applies to the intermediate only.
    arrow(draw, [(1410, 420), (1500, 420), (1500, 420), (1650, 420)])
    arrow(draw, [(1500, 420), (1500, 895), (1650, 895)])
    draw.rounded_rectangle((1420, 315, 1628, 390), radius=15, fill=PALE, outline=BORDER, width=2)
    draw.text((1437, 328), "STEP 2", font=font(23, True), fill=ACCENT)
    draw_wrapped(draw, (1437, 355), "Quinazoline C4–N cleavage", font(16), 178, INK, 1)

    draw.line((70, 1100, 2330, 1100), fill=BORDER, width=2)
    draw.text((72, 1117), "Forward reaction classes: Williamson SN2 ether formation (Step 1); quinazoline SNAr (Step 2).",
              font=font(20), fill=MUTED)
    caption = ("Generated by SynthEx (gemini-3.5-flash); Reaction JSON & critic passed; "
               "precursor stock status not checked (in_stock=false).")
    draw.text((72, 1160), caption, font=font(18), fill=MUTED)

    metadata = PngImagePlugin.PngInfo()
    metadata.add_text("Source", str(ROUTE_JSON))
    metadata.add_text("StrategyTree", str(STRATEGY_JSON))
    metadata.add_text("GeneratedBy", "RDKit structures and Pillow route layout")
    metadata.add_text("RDKitVersion", rdBase.rdkitVersion)
    canvas.save(FIGURE, format="PNG", dpi=(220, 220), pnginfo=metadata)


def build_comparison(synth_status: str) -> None:
    aiz = read_json(AIZ_SUMMARY)
    route = read_json(AIZ_ROUTE)
    if aiz["target"] != TARGET_SMILES:
        raise ValueError("AiZynthFinder summary target does not match Gefitinib")
    if len(route["forward_steps"]) != 2:
        raise ValueError("Expected the selected AiZynthFinder route to contain two forward steps")
    if "Critic: attempt 1 accepted" not in synth_status:
        raise ValueError("SynthEx status log does not show critic acceptance")
    if "call 3: stop" not in synth_status:
        raise ValueError("SynthEx status log does not show termination at the terminal precursors")

    step1 = ("Aryl O–propyl ether cleavage → 4-(3-chloropropyl)morpholine + "
             "4-(3-chloro-4-fluoroanilino)-7-methoxyquinazolin-6-ol")
    step2 = ("Quinazoline C4–N(anilino) cleavage → 4-chloro-7-methoxyquinazolin-6-ol + "
             "3-chloro-4-fluoroaniline")

    rows = [
        {
            "Tool": "AiZynthFinder",
            "Model/Backend": "AiZynthFinder 4.4.1; USPTO expansion/filter policies; 100 MCTS iterations",
            "Number of Steps": 2,
            "Step 1 Disconnection (Precursors)": step1,
            "Step 2 Disconnection (Precursors)": step2,
            "Stock Check Status": "All 3 terminal precursors flagged in_stock by the local ZINC stock file; current vendor availability not established",
            "Validation/Notes": (f"is_solved=true; {aiz['number_of_solved_routes']}/{aiz['number_of_routes']} solved routes; "
                                 f"selected rank {aiz['selected_route_rank']}; top score {aiz['top_score']:.4f}. "
                                 "Step numbering is retrosynthetic from target outward; AiZynthFinder source route is stored in forward order. "
                                 "Template-based route prediction; conditions and experimental yields not established."),
        },
        {
            "Tool": "SynthEx",
            "Model/Backend": "SynthEx code; Gemini 3.5 Flash (LLM-guided Reaction JSON)",
            "Number of Steps": 2,
            "Step 1 Disconnection (Precursors)": step1,
            "Step 2 Disconnection (Precursors)": step2,
            "Stock Check Status": "Not checked; terminal precursors recorded as in_stock=false (no stock database configured)",
            "Validation/Notes": ("Prompt-guided run; both Reaction JSON steps passed the critic; planner stopped at 3 terminal precursors. "
                                 "No stock database was configured; predicted route and conditions are not experimental validation."),
        },
    ]
    fields = ["Tool", "Model/Backend", "Number of Steps", "Step 1 Disconnection (Precursors)",
              "Step 2 Disconnection (Precursors)", "Stock Check Status", "Validation/Notes"]
    with TABLE.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    require_new_outputs()
    for source in (ROUTE_JSON, STRATEGY_JSON, SYNTH_STATUS, AIZ_SUMMARY, AIZ_ROUTE):
        if not source.is_file():
            raise FileNotFoundError(source)
    route = read_json(ROUTE_JSON)
    validate_synthex_route(route)
    status = SYNTH_STATUS.read_text(encoding="utf-8")
    build_comparison(status)
    draw_figure()
    print(json.dumps({"figure": str(FIGURE), "comparison_csv": str(TABLE),
                      "route_source": str(ROUTE_JSON), "rdkit_version": rdBase.rdkitVersion}, indent=2))


if __name__ == "__main__":
    main()
