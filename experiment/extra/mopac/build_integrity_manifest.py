"""Add formulas/runtime metadata and hash all current MOPAC project artifacts."""
from __future__ import annotations

import hashlib
import json
import platform
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

from rdkit import Chem, rdBase
from rdkit.Chem.rdMolDescriptors import CalcMolFormula

ROOT = Path(__file__).resolve().parents[3]
MOPAC_ROOT = ROOT / "experiment" / "extra" / "mopac"
RUN = MOPAC_ROOT / "pm6_on_regioselectivity"
result_path = RUN / "on_alkylation_pm6_results.json"
results = json.loads(result_path.read_text(encoding="utf-8"))
for item in results["species_calculations"]:
    molecule = Chem.MolFromSmiles(item["smiles"])
    if molecule is None:
        raise ValueError(f"Invalid recorded SMILES: {item['id']}")
    item["molecular_formula"] = CalcMolFormula(molecule)
    item["rdkit_formal_charge"] = sum(atom.GetFormalCharge() for atom in molecule.GetAtoms())
result_path.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

mopac_path = Path.home() / "miniconda3" / "envs" / "mopac-env" / "Library" / "bin" / "mopac.exe"
if not mopac_path.is_file():
    found = shutil.which("mopac.exe") or shutil.which("mopac")
    if not found:
        raise FileNotFoundError("Cannot locate the MOPAC executable used for the recorded calculations")
    mopac_path = Path(found)

def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

metadata = {
    "task": "PM6 phenoxide O/N1/N3 alkylation regioisomer descriptors",
    "recorded_at_utc": datetime.now(UTC).isoformat(),
    "execution_command": "python experiment/extra/mopac/analyze_on_alkylation.py",
    "calculation_script": "experiment/extra/mopac/analyze_on_alkylation.py",
    "calculation_script_sha256": digest(MOPAC_ROOT / "analyze_on_alkylation.py"),
    "mopac_executable": str(mopac_path),
    "mopac_executable_sha256": digest(mopac_path),
    "mopac_version_verified_in_each_output": "23.2.5",
    "method": "PM6 PRECISE GNORM=0.1; five ETKDGv3 conformers, lowest MMFF/UFF preoptimization energy, then MOPAC geometry optimization",
    "python": sys.version.split()[0],
    "platform": platform.platform(),
    "rdkit": rdBase.rdkitVersion,
    "result_json": "experiment/extra/mopac/pm6_on_regioselectivity/on_alkylation_pm6_results.json",
    "raw_outputs": [f"experiment/extra/mopac/pm6_on_regioselectivity/{item['id']}.out" for item in results["species_calculations"]],
    "interpretation": "Mulliken partial charges and gas-phase heats of formation; no solution selectivity, activation barrier, or product ratio inferred."
}
(RUN / "run_metadata.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

manifest_path = MOPAC_ROOT / "mopac_integrity_manifest.json"
files = sorted(path for path in MOPAC_ROOT.rglob("*") if path.is_file() and path != manifest_path)
manifest = {
    "created_at_utc": datetime.now(UTC).isoformat(),
    "scope": "All files under experiment/extra/mopac, including existing PM6 source/results and new O/N regioselectivity calculations; excludes this manifest itself.",
    "file_count": len(files),
    "hash": "SHA-256 over exact file bytes",
    "files": [
        {"path": path.relative_to(ROOT).as_posix(), "size_bytes": path.stat().st_size, "sha256": digest(path)}
        for path in files
    ],
}
manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps({"manifest": str(manifest_path), "file_count": len(files), "mopac_executable": str(mopac_path)}, indent=2))
