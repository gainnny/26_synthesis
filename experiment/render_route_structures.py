"""Regenerate project structure and reaction diagrams from route_reactions.json."""
from pathlib import Path
import json

from PIL import Image, ImageDraw, ImageFont
from rdkit import Chem, rdBase
from rdkit.Chem import Draw

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "experiment" / "figures"
ROUTE = ROOT / "experiment" / "route_reactions.json"
FIG.mkdir(parents=True, exist_ok=True)
route = json.loads(ROUTE.read_text(encoding="utf-8"))

def mol(smiles):
    m = Chem.MolFromSmiles(smiles)
    if m is None:
        raise ValueError(f"Invalid SMILES: {smiles}")
    return m

def im(m, atoms=(), bonds=(), size=(500, 300)):
    return Draw.MolToImage(m, size=size, kekulize=True,
                           highlightAtoms=list(atoms), highlightBonds=list(bonds),
                           highlightColor=(1.0, 0.72, 0.18))

def atom_with_neighbor(m, atomic_num, neighbor_num, predicate=None):
    for a in m.GetAtoms():
        if a.GetAtomicNum() != atomic_num:
            continue
        if predicate and not predicate(a):
            continue
        if any(n.GetAtomicNum() == neighbor_num for n in a.GetNeighbors()):
            return a.GetIdx()
    raise ValueError(f"Could not find atom Z={atomic_num} neighbor Z={neighbor_num}")

def font(size=24):
    for name in ("arial.ttf", "segoeui.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()

def tile(label, image, width=530, height=375):
    canvas = Image.new("RGB", (width, height), "white")
    d = ImageDraw.Draw(canvas)
    d.text((12, 8), label, fill="#17324d", font=font(20))
    image.thumbnail((width - 24, height - 55))
    canvas.paste(image, ((width-image.width)//2, 45))
    return canvas

def save_grid(items, path, cols=2):
    cells = [tile(label, image) for label, image in items]
    rows = (len(cells)+cols-1)//cols
    sheet = Image.new("RGB", (cols*530, rows*375), "white")
    for i, cell in enumerate(cells):
        sheet.paste(cell, ((i%cols)*530, (i//cols)*375))
    sheet.save(path, dpi=(180, 180))

target = mol(route["target"]["smiles"])
s1, s2 = route["forward_steps"]
electrophile1, aniline = [mol(x["smiles"]) for x in s1["reactants"]]
intermediate = mol(s1["product"]["smiles"])
phenol = mol(s2["reactants"][0]["smiles"])
alkylchloride = mol(s2["reactants"][1]["smiles"])

# Step 1 atom selections: the C bearing leaving Cl, incoming aniline N, and product C-N.
c1 = atom_with_neighbor(electrophile1, 6, 17)
cl1 = atom_with_neighbor(electrophile1, 17, 6)
n1 = next(a.GetIdx() for a in aniline.GetAtoms() if a.GetAtomicNum() == 7 and a.GetDegree() == 1)
prod_n1 = next(a.GetIdx() for a in intermediate.GetAtoms()
               if a.GetAtomicNum() == 7 and a.GetDegree() == 2 and a.GetTotalNumHs() == 1)
prod_c1 = next(n.GetIdx() for n in intermediate.GetAtomWithIdx(prod_n1).GetNeighbors()
               if n.GetAtomicNum() == 6 and any(nn.GetAtomicNum() == 7 for nn in n.GetNeighbors()))

# Step 2 selections: phenolic O, terminal C-Cl electrophile, and product ether O-C.
o2 = atom_with_neighbor(phenol, 8, 6, lambda a: a.GetTotalNumHs() > 0)
cl2 = atom_with_neighbor(alkylchloride, 17, 6)
c2 = next(n.GetIdx() for n in alkylchloride.GetAtomWithIdx(cl2).GetNeighbors() if n.GetAtomicNum() == 6)
prod_o2 = next(a.GetIdx() for a in target.GetAtoms() if a.GetAtomicNum() == 8 and a.GetDegree() == 2
               and any(n.GetIsAromatic() for n in a.GetNeighbors())
               and any(not n.GetIsAromatic() and n.GetDegree() == 2 for n in a.GetNeighbors()))
prod_chain_c2 = next(n.GetIdx() for n in target.GetAtomWithIdx(prod_o2).GetNeighbors() if not n.GetIsAromatic())

step1_items = [
    ("Electrophile: C4–Cl (highlighted)", im(electrophile1, (c1, cl1))),
    ("Nucleophile: aniline N (highlighted)", im(aniline, (n1,))),
    ("Product: newly formed C4–N (highlighted)", im(intermediate, (prod_c1, prod_n1),
       (intermediate.GetBondBetweenAtoms(prod_c1, prod_n1).GetIdx(),)))
]
step2_items = [
    ("Nucleophile: phenolic O (highlighted)", im(phenol, (o2,))),
    ("Electrophile: terminal C–Cl (highlighted)", im(alkylchloride, (c2, cl2))),
    ("Product: newly formed O–C ether bond (highlighted)", im(target, (prod_o2, prod_chain_c2),
       (target.GetBondBetweenAtoms(prod_o2, prod_chain_c2).GetIdx(),)))
]
save_grid(step1_items, FIG / "reaction_step1_sn ar.png".replace(" ", ""), cols=3)
save_grid(step2_items, FIG / "reaction_step2_williamson.png", cols=3)

all_items = [
    ("Gefitinib (target)", im(target)),
    ("4-chloro-7-methoxyquinazolin-6-ol", im(electrophile1)),
    ("3-chloro-4-fluoroaniline", im(aniline)),
    ("Step 1 intermediate (phenol)", im(intermediate)),
    ("4-(3-chloropropyl)morpholine", im(alkylchloride)),
]
save_grid(all_items, FIG / "route_compound_structures.png", cols=2)

# Compact route overview assembled from the three structure panels above.
overview = Image.new("RGB", (1500, 720), "white")
d = ImageDraw.Draw(overview)
d.text((30, 18), "AI route proposal with structure-based mechanistic interpretation", fill="#17324d", font=font(28))
left = im(electrophile1, (c1, cl1), size=(430, 260))
mid = im(intermediate, (prod_c1, prod_n1), (intermediate.GetBondBetweenAtoms(prod_c1, prod_n1).GetIdx(),), (430,260))
right = im(target, (prod_o2, prod_chain_c2), (target.GetBondBetweenAtoms(prod_o2, prod_chain_c2).GetIdx(),), (430,260))
overview.paste(left, (30, 95)); overview.paste(mid, (535, 95)); overview.paste(right, (1040, 95))
d.text((40, 370), "4-chloroquinazoline + 3-chloro-4-fluoroaniline", fill="black", font=font(18))
d.text((40, 405), "SNAr at C4: form C–N; break C–Cl", fill="#8a4b08", font=font(18))
d.text((550, 370), "4-anilino quinazolinol intermediate", fill="black", font=font(18))
d.text((550, 405), "+ 4-(3-chloropropyl)morpholine", fill="black", font=font(18))
d.text((550, 440), "Williamson SN2 O-alkylation: form O–C; break C–Cl", fill="#8a4b08", font=font(18))
d.text((1050, 370), "Gefitinib", fill="black", font=font(20))
d.line((450, 225, 510, 225), fill="#17324d", width=4); d.polygon([(510,225),(495,216),(495,234)], fill="#17324d")
d.line((950, 225, 1015, 225), fill="#17324d", width=4); d.polygon([(1015,225),(1000,216),(1000,234)], fill="#17324d")
d.text((30, 645), "AiZynthFinder supplies the precursor route; reaction classes and electron-flow labels are researcher interpretation.", fill="#555555", font=font(16))
overview.save(FIG / "gefitinib_route_mechanism.png", dpi=(180,180))
print(f"RDKit {rdBase.rdkitVersion}; wrote 4 PNGs to {FIG}")
