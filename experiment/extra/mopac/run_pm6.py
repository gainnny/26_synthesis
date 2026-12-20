"""PM6 calculations for route nucleophiles/electrophiles and acidity probes."""
import argparse, json, re, shutil, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTDIR = ROOT / "extra/mopac"
RUN = OUTDIR / "pm6_runs"
RUN.mkdir(parents=True, exist_ok=True)
MOPAC = shutil.which("mopac") or shutil.which("mopac.exe")

MOLECULES = [
    {"id":"step1_nucleophile_aniline","name":"3-chloro-4-fluoroaniline","smiles":"Nc1ccc(F)c(Cl)c1","charge":0,"pka":False,"role":"Step 1 nucleophile (aniline N)"},
    {"id":"step1_electrophile_quinazolinol","name":"4-chloro-7-methoxyquinazolin-6-ol","smiles":"COc1cc2ncnc(Cl)c2cc1O","charge":0,"pka":True,"role":"Step 1 electrophile (quinazoline C4-Cl); pKa exploratory oxygen site"},
    {"id":"step2_nucleophile_phenoxide","name":"4-anilino-7-methoxyquinazolin-6-olate","smiles":"COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1[O-]","charge":-1,"pka":False,"role":"Step 2 nucleophile (C6 phenoxide O)"},
    {"id":"step2_electrophile_chloropropylmorpholine","name":"4-(3-chloropropyl)morpholine","smiles":"ClCCCN1CCOCC1","charge":0,"pka":False,"role":"Step 2 electrophile (primary C-Cl)"},
    {"id":"step2_phenol_acid","name":"4-anilino-7-methoxyquinazolin-6-ol","smiles":"COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1O","charge":0,"pka":True,"role":"Step 2 phenol acidity"},
    {"id":"carbonate_conjugate_acid_bicarbonate","name":"bicarbonate (conjugate acid of carbonate)","smiles":"O=C([O-])O","charge":-1,"pka":True,"role":"K2CO3 conjugate acid, HCO3- (O-H deprotonation)"},
]

def write_mop(item):
    from rdkit import Chem
    from rdkit.Chem import AllChem
    mol = Chem.MolFromSmiles(item["smiles"])
    if mol is None:
        raise ValueError("Invalid SMILES: " + item["smiles"])
    mol = Chem.AddHs(mol)
    params = AllChem.ETKDGv3(); params.randomSeed = 20261130; params.useRandomCoords = True
    if AllChem.EmbedMolecule(mol, params) != 0:
        params.useRandomCoords = False
        if AllChem.EmbedMolecule(mol, params) != 0: raise RuntimeError("ETKDG failed for " + item["id"])
    if AllChem.MMFFHasAllMoleculeParams(mol):
        AllChem.MMFFOptimizeMolecule(mol, maxIters=1000)
    elif AllChem.UFFHasAllMoleculeParams(mol):
        AllChem.UFFOptimizeMolecule(mol, maxIters=1000)
    conf = mol.GetConformer()
    key = "PM6 PRECISE GNORM=0.1 AUX" + (" PKA" if item["pka"] else "") + (f" CHARGE={item['charge']}" if item["charge"] else "")
    lines = [key, item["name"], "ETKDGv3 starting conformer; RDKit preoptimization then MOPAC PM6 Cartesian optimization"]
    for atom in mol.GetAtoms():
        p = conf.GetAtomPosition(atom.GetIdx())
        lines.append(f"{atom.GetSymbol():<2} {p.x: .8f} 1 {p.y: .8f} 1 {p.z: .8f} 1")
    path = RUN / f"{item['id']}.mop"
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    sdf = RUN / f"{item['id']}_rdkit_start.sdf"
    w = Chem.SDWriter(str(sdf)); w.write(mol); w.close()
    return path

def run_jobs():
  global MOPAC
  MOPAC = MOPAC or shutil.which("mopac") or shutil.which("mopac.exe")
  if not MOPAC:
      raise RuntimeError("MOPAC executable not found; run --mode run in mopac-env")
  records=[]
  for item in MOLECULES:
    inp = RUN / f"{item['id']}.mop"
    if not inp.exists():
        raise FileNotFoundError(f"Missing prepared MOPAC input {inp}; run --mode prepare in an RDKit environment first")
    proc = subprocess.run([MOPAC, inp.name], cwd=RUN, capture_output=True, text=True, timeout=1800)
    out = RUN / f"{inp.stem}.out"
    if proc.returncode != 0 or not out.exists():
        records.append({**item,"input":str(inp),"status":"failed","returncode":proc.returncode,"stdout_tail":proc.stdout[-3000:],"stderr_tail":proc.stderr[-3000:]})
        continue
    text = out.read_text(encoding="utf-8", errors="replace")
    (RUN / f"{inp.stem}.stdout.txt").write_text(proc.stdout, encoding="utf-8", errors="replace")
    patterns={
       "homo_lumo":r"(?is)(?:HOMO|HIGHEST OCCUPIED MO).*?\n.*?LUMO|EIGENVALUES OF THE FOCK MATRIX",
       "pka":r"(?im)^.*pKa.*$",
       "charges":r"(?is)(?:NET ATOMIC CHARGES|MULLIKEN.*?CHARGE|ATOMIC CHARGES).*?(?:\n\s*\n|\Z)",
       "final_geometry":r"(?is)FINAL GEOMETRY.*?(?=\n\s*\n|\Z)",
       "energy":r"(?im)^.*FINAL HEAT OF FORMATION.*$",
       "status":r"(?im)^.*(JOB ENDED NORMALLY|EXCESS NUMBER OF ITERATIONS|UNRECOGNIZED KEYWORD).*$",
    }
    snippets={k:[m.group(0)[:10000] for m in re.finditer(p,text)] for k,p in patterns.items()}
    arc = RUN / f"{inp.stem}.arc"
    records.append({**item,"input":str(inp),"output":str(out),"arc":str(arc) if arc.exists() else None,"status":"completed" if "JOB ENDED NORMALLY" in text else "inspect_output","returncode":proc.returncode,"matches":snippets,"output_tail":text[-5000:]})
  (OUTDIR / "pm6_run_diagnostics.json").write_text(json.dumps(records,indent=2,ensure_ascii=False),encoding="utf-8")
  print(json.dumps([{ "id":r["id"],"status":r["status"],"output":r.get("output"),"matches":r.get("matches",{}).get("pka"),"status_lines":r.get("matches",{}).get("status")} for r in records],indent=2,ensure_ascii=False))

if __name__ == "__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("--mode",choices=["prepare","run"],required=True); mode=parser.parse_args().mode
    RUN.mkdir(parents=True,exist_ok=True)
    if mode == "prepare":
        print(json.dumps([str(write_mop(x)) for x in MOLECULES],indent=2))
    else:
        run_jobs()
