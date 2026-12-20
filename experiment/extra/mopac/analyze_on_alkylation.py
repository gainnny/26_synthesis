"""Run matched PM6 geometry optimizations for O/N-alkylation regioisomers.

All isolated species are compared at the same net charge and PM6 settings.
This is a gas-phase heat-of-formation descriptor, not a solution selectivity model.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

from rdkit import Chem, rdBase
from rdkit.Chem import AllChem

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "experiment" / "extra" / "mopac" / "pm6_on_regioselectivity"
OUT.mkdir(parents=True, exist_ok=True)
ROUTE = json.loads((ROOT / "experiment" / "route_reactions.json").read_text(encoding="utf-8"))
phenoxide_smiles = "COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1[O-]"
alkyl_fragment_smiles = "CCCN1CCOCC1"  # fragment remaining after C-Cl cleavage
gef_smiles = ROUTE["target"]["smiles"]

def parse(smiles: str) -> Chem.Mol:
    molecule = Chem.MolFromSmiles(smiles)
    if molecule is None:
        raise ValueError(f"RDKit could not parse SMILES: {smiles}")
    return molecule

base = parse(phenoxide_smiles)
phenolic_o = next(
    atom.GetIdx() for atom in base.GetAtoms()
    if atom.GetAtomicNum() == 8 and atom.GetFormalCharge() == -1
    and any(neighbor.GetIsAromatic() for neighbor in atom.GetNeighbors())
)
anilino_n = next(
    atom for atom in base.GetAtoms()
    if atom.GetAtomicNum() == 7 and atom.GetDegree() == 2
    and atom.GetTotalNumHs() == 1 and not atom.GetIsAromatic()
)
c4 = next(
    neighbor.GetIdx() for neighbor in anilino_n.GetNeighbors()
    if neighbor.GetIsAromatic() and any(n.GetAtomicNum() == 7 for n in neighbor.GetNeighbors())
)
quinazoline_n = [atom.GetIdx() for atom in base.GetAtoms() if atom.GetAtomicNum() == 7 and atom.GetIsAromatic()]
if len(quinazoline_n) != 2:
    raise ValueError(f"Expected two quinazoline ring nitrogens, found {quinazoline_n}")
n3 = next(idx for idx in quinazoline_n if base.GetBondBetweenAtoms(c4, idx) is not None)
n1 = next(idx for idx in quinazoline_n if idx != n3)

def attach_alkyl(site: str, atom_idx: int) -> Chem.Mol:
    combined = Chem.CombineMols(base, parse(alkyl_fragment_smiles))
    rw = Chem.RWMol(combined)
    if site == "O":
        rw.GetAtomWithIdx(atom_idx).SetFormalCharge(0)
    elif site in ("N1", "N3"):
        rw.GetAtomWithIdx(atom_idx).SetFormalCharge(1)
    else:
        raise ValueError(site)
    offset = base.GetNumAtoms()
    rw.AddBond(atom_idx, offset, Chem.BondType.SINGLE)
    product = rw.GetMol()
    Chem.SanitizeMol(product)
    return product

species = [
    {"id": "phenoxide", "name": "deprotonated 4-anilinoquinazolinol (phenoxide)", "mol": base, "net_charge": -1},
    {"id": "gefitinib_o_alkyl", "name": "O-alkylation product (Gefitinib)", "mol": attach_alkyl("O", phenolic_o), "net_charge": 0},
    {"id": "quinazoline_n1_alkyl_zwitterion", "name": "N1-alkylation regioisomer (phenoxide zwitterion)", "mol": attach_alkyl("N1", n1), "net_charge": 0},
    {"id": "quinazoline_n3_alkyl_zwitterion", "name": "N3-alkylation regioisomer (phenoxide zwitterion)", "mol": attach_alkyl("N3", n3), "net_charge": 0},
]
if Chem.MolToSmiles(species[1]["mol"]) != Chem.MolToSmiles(parse(gef_smiles)):
    raise ValueError("Constructed O-alkylation product does not match the project's Gefitinib target")

mopac = shutil.which("mopac.exe") or shutil.which("mopac")
if not mopac:
    candidate = Path.home() / "miniconda3" / "envs" / "mopac-env" / "Library" / "bin" / "mopac.exe"
    if candidate.is_file():
        mopac = str(candidate)
if not mopac:
    raise RuntimeError("MOPAC executable not found on PATH")

def make_input(item: dict) -> tuple[Path, int, float | None]:
    molecule = Chem.AddHs(Chem.Mol(item["mol"]))
    params = AllChem.ETKDGv3()
    params.randomSeed = 20261210
    params.useRandomCoords = True
    params.numThreads = 1
    conformers = AllChem.EmbedMultipleConfs(molecule, numConfs=5, params=params)
    if not conformers:
        raise RuntimeError(f"ETKDG failed for {item['id']}")
    ff_props = AllChem.MMFFGetMoleculeProperties(molecule)
    energies = []
    for conf_id in conformers:
        if ff_props:
            ff = AllChem.MMFFGetMoleculeForceField(molecule, ff_props, confId=conf_id)
        elif AllChem.UFFHasAllMoleculeParams(molecule):
            ff = AllChem.UFFGetMoleculeForceField(molecule, confId=conf_id)
        else:
            ff = None
        if ff:
            ff.Minimize(maxIts=1000)
            energies.append((ff.CalcEnergy(), conf_id))
        else:
            energies.append((float("inf"), conf_id))
    preopt_energy, chosen = min(energies)
    key = "PM6 PRECISE GNORM=0.1 AUX" + (f" CHARGE={item['net_charge']}" if item["net_charge"] else "")
    lines = [key, item["name"], f"ETKDGv3 5 conformers; lowest MMFF/UFF conformer ({preopt_energy:.6f}); PM6 optimization"]
    conf = molecule.GetConformer(chosen)
    for atom in molecule.GetAtoms():
        p = conf.GetAtomPosition(atom.GetIdx())
        lines.append(f"{atom.GetSymbol():<2} {p.x: .8f} 1 {p.y: .8f} 1 {p.z: .8f} 1")
    path = OUT / f"{item['id']}.mop"
    path.write_bytes(("\n".join(lines) + "\n").encode("ascii"))
    sdf_path = OUT / f"{item['id']}_rdkit_start.sdf"
    writer = Chem.SDWriter(str(sdf_path))
    writer.write(molecule, confId=chosen)
    writer.close()
    return path, chosen, preopt_energy

records = []
for item in species:
    inp, conf_id, preopt_energy = make_input(item)
    proc = subprocess.run([mopac, inp.name], cwd=OUT, capture_output=True, text=True, timeout=1800)
    (OUT / f"{item['id']}.stdout.txt").write_text(proc.stdout + proc.stderr, encoding="utf-8")
    out_path = OUT / f"{item['id']}.out"
    if proc.returncode != 0 or not out_path.exists():
        raise RuntimeError(f"MOPAC failed for {item['id']} (exit={proc.returncode}); see {item['id']}.stdout.txt")
    raw = out_path.read_text(encoding="utf-8", errors="replace")
    if "* JOB ENDED NORMALLY *" not in raw:
        raise RuntimeError(f"MOPAC did not terminate normally for {item['id']}; see {out_path}")
    energy_match = re.search(r"FINAL HEAT OF FORMATION\s*=\s*([-+\d.]+)\s+KCAL/MOL", raw)
    if not energy_match:
        raise RuntimeError(f"No final heat of formation found in {out_path}")
    charges = {}
    charge_section = raw.rsplit("NET ATOMIC CHARGES AND DIPOLE CONTRIBUTIONS", 1)[-1].split("DIPOLE", 1)[0]
    for match in re.finditer(r"^\s*(\d+)\s+([A-Z][a-z]?)\s+([-+]?\d+\.\d+)", charge_section, re.M):
        charges[int(match.group(1))] = {"element": match.group(2), "mulliken_charge_e": float(match.group(3))}
    item_record = {
        "id": item["id"], "name": item["name"], "smiles": Chem.MolToSmiles(item["mol"]),
        "net_charge": item["net_charge"], "method": "MOPAC 23.2.5 PM6 PRECISE GNORM=0.1",
        "status": "completed_normally", "mopac_exit_code": proc.returncode,
        "rdkit_version": rdBase.rdkitVersion, "etkdg_seed": 20261210,
        "conformer_count": 5, "selected_conformer_id": conf_id,
        "selected_mmff_or_uff_energy": None if preopt_energy == float("inf") else preopt_energy,
        "heat_of_formation_kcal_mol": float(energy_match.group(1)),
        "output": str(out_path.relative_to(ROOT)), "output_sha256": hashlib.sha256(out_path.read_bytes()).hexdigest(),
        "atomic_charges": charges,
    }
    records.append(item_record)

phenoxide_record = records[0]
charge_sites = [
    {"site": "phenolic O", "atom_index_rdkit_0based": phenolic_o, "atom_index_mopac_1based": phenolic_o + 1},
    {"site": "quinazoline N1", "atom_index_rdkit_0based": n1, "atom_index_mopac_1based": n1 + 1},
    {"site": "quinazoline N3", "atom_index_rdkit_0based": n3, "atom_index_mopac_1based": n3 + 1},
]
for site in charge_sites:
    site["element"] = phenoxide_record["atomic_charges"][site["atom_index_mopac_1based"]]["element"]
    site["mulliken_charge_e"] = phenoxide_record["atomic_charges"][site["atom_index_mopac_1based"]]["mulliken_charge_e"]

energies = {r["id"]: r["heat_of_formation_kcal_mol"] for r in records}
comparison = {
    "method": "gas-phase PM6 heat of formation; same neutral net charge for Gefitinib and N-alkylated zwitterions",
    "reference": "gefitinib_o_alkyl",
    "delta_vs_gefitinib_kcal_mol": {
        key: energies[key] - energies["gefitinib_o_alkyl"]
        for key in ("quinazoline_n1_alkyl_zwitterion", "quinazoline_n3_alkyl_zwitterion")
    },
    "interpretation_limit": "A heat-of-formation difference between separately optimized isolated isomers is not a solution-phase reaction free energy, kinetic barrier, or product ratio. It omits solvent, counterions, explicit base/alkylating reagent, ion pairing, entropy, and conformer ensembles beyond five MMFF/UFF starts.",
}
result = {
    "software": "MOPAC 23.2.5",
    "input_intermediate_smiles": phenoxide_smiles,
    "atom_assignment": {
        "numbering_basis": "Quinazoline standard numbering: N3 is the ring nitrogen directly bonded to C4 bearing the anilino substituent; N1 is the other pyrimidine-ring nitrogen.",
        "c4_mopac_1based": c4 + 1,
        "sites": charge_sites,
    },
    "phenoxide_reactive_site_charges": charge_sites,
    "species_calculations": records,
    "product_energy_comparison": comparison,
    "limitations": comparison["interpretation_limit"],
}
(OUT / "on_alkylation_pm6_results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
with (OUT / "on_alkylation_pm6_results.csv").open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["id", "name", "smiles", "net_charge", "status", "heat_of_formation_kcal_mol", "delta_vs_gefitinib_kcal_mol", "output", "output_sha256"])
    writer.writeheader()
    for rec in records:
        delta = comparison["delta_vs_gefitinib_kcal_mol"].get(rec["id"], 0.0)
        writer.writerow({k: rec.get(k, "") for k in ("id", "name", "smiles", "net_charge", "status", "heat_of_formation_kcal_mol", "output", "output_sha256")} | {"delta_vs_gefitinib_kcal_mol": delta})
with (OUT / "phenoxide_reactive_site_charges.csv").open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["site", "element", "atom_index_rdkit_0based", "atom_index_mopac_1based", "mulliken_charge_e", "source_output"])
    writer.writeheader()
    for site in charge_sites:
        writer.writerow(site | {"source_output": phenoxide_record["output"]})
print(json.dumps({"software": "MOPAC 23.2.5", "reactive_site_charges": charge_sites, "heat_of_formation_kcal_mol": energies, "delta_vs_gefitinib_kcal_mol": comparison["delta_vs_gefitinib_kcal_mol"], "output_directory": str(OUT)}, indent=2, ensure_ascii=False))
