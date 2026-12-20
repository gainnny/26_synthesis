"""Parse MOPAC 23 PM6 outputs into compact tables; no output values are inferred."""
import csv, json, re
from pathlib import Path
from rdkit import Chem

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/"experiment/extra/mopac"
RUN=OUT/"pm6_runs"
SPECIES=[
 {"id":"step1_nucleophile_aniline","step":"step1","role":"nucleophile","name":"3-chloro-4-fluoroaniline","smiles":"Nc1ccc(F)c(Cl)c1","reactive":"amine N","site_type":"aniline_N"},
 {"id":"step1_electrophile_quinazolinol","step":"step1","role":"electrophile","name":"4-chloro-7-methoxyquinazolin-6-ol","smiles":"COc1cc2ncnc(Cl)c2cc1O","reactive":"quinazoline C4 bearing Cl","site_type":"c4"},
 {"id":"step2_nucleophile_phenoxide","step":"step2","role":"nucleophile","name":"4-anilino-7-methoxyquinazolin-6-olate","smiles":"COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1[O-]","reactive":"phenoxide C6 O","site_type":"phenoxide_o"},
 {"id":"step2_electrophile_chloropropylmorpholine","step":"step2","role":"electrophile","name":"4-(3-chloropropyl)morpholine","smiles":"ClCCCN1CCOCC1","reactive":"primary carbon bearing Cl","site_type":"primary_c_cl"},
]
ACIDS=[
 {"id":"step2_phenol_acid","name":"4-anilino-7-methoxyquinazolin-6-ol","smiles":"COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1O","role":"step2 phenolic O-H donor"},
 {"id":"carbonate_conjugate_acid_bicarbonate","name":"bicarbonate, HCO3- (conjugate acid of CO3^2-)","smiles":"O=C([O-])O","role":"conjugate acid of adopted base K2CO3"},
]

def parse(path):
 text=path.read_text(encoding="utf-8",errors="replace")
 hm=re.search(r"HOMO LUMO ENERGIES \(EV\)\s*=\s*([-+\d.]+)\s+([-+\d.]+)",text)
 if not hm: raise ValueError(f"Missing HOMO/LUMO in {path}")
 pka=[]
 for m in re.finditer(r"(?m)^\s*(\d+)\s+([-+]?\d+\.\d+)\s+\d+\s+[-+]?\d+\.\d+\s*$",text):
  pka.append({"atom_index":int(m.group(1)),"pKa":float(m.group(2))})
 cm=re.search(r"NET ATOMIC CHARGES AND DIPOLE CONTRIBUTIONS",text)
 charges=[]
 if cm:
  for line in text[cm.end():].splitlines():
   m=re.match(r"\s*(\d+)\s+([A-Z][a-z]?)\s+([-+]?\d+\.\d+)\s+",line)
   if m: charges.append({"atom_index":int(m.group(1)),"element":m.group(2),"mulliken_charge_e":float(m.group(3))})
   elif charges and not line.strip(): break
 return {"text":text,"homo":float(hm.group(1)),"lumo":float(hm.group(2)),"charges":charges,"pka":pka}

def atom_idx(smiles, site_type):
 mol=Chem.MolFromSmiles(smiles)
 if site_type=="aniline_N":
  match=mol.GetSubstructMatch(Chem.MolFromSmarts("[NX3;H2]")); return match[0]+1
 if site_type=="c4":
  match=mol.GetSubstructMatch(Chem.MolFromSmarts("[c]([Cl])")); return match[0]+1
 if site_type=="phenoxide_o":
  return next(a.GetIdx()+1 for a in mol.GetAtoms() if a.GetSymbol()=="O" and a.GetFormalCharge()==-1)
 if site_type=="primary_c_cl":
  match=mol.GetSubstructMatch(Chem.MolFromSmarts("[Cl]-[CH2]")); return match[1]+1
 raise ValueError(site_type)

rows=[]; charge_rows=[]; cache={}
for s in SPECIES:
 p=RUN/(s["id"]+".out"); q=parse(p); cache[s["id"]]=q
 idx=atom_idx(s["smiles"],s["site_type"])
 site=next((x for x in q["charges"] if x["atom_index"]==idx),None)
 row={"record_type":"orbital_species","step":s["step"],"species":s["name"],"role":s["role"],"smiles":s["smiles"],
      "formal_charge":-1 if s["id"]=="step2_nucleophile_phenoxide" else 0,"method":"MOPAC 23.2.5 PM6 PRECISE; gas phase; RDKit ETKDG/MMFF starting geometry then MOPAC optimization",
      "HOMO_eV":q["homo"],"LUMO_eV":q["lumo"],"reactive_site":s["reactive"],"reactive_site_atom_index_MOPAC_1based":idx,
      "reactive_site_Mulliken_charge_e":site["mulliken_charge_e"] if site else "",
      "atom_partial_charges_json":json.dumps(q["charges"],separators=(",",":")),
      "pKa_PM6":next((x["pKa"] for x in q["pka"]),""),"pKa_atom_index":next((x["atom_index"] for x in q["pka"]),""),
      "output_file":str(p.relative_to(ROOT))}
 rows.append(row)
 for ch in q["charges"]:
  charge_rows.append({"species":s["name"],"step":s["step"],**ch,"method":"MOPAC PM6 Mulliken population analysis","output_file":str(p.relative_to(ROOT))})

for st,nuc_id,elec_id in [("step1","step1_nucleophile_aniline","step1_electrophile_quinazolinol"),("step2","step2_nucleophile_phenoxide","step2_electrophile_chloropropylmorpholine")]:
 nuc,elec=cache[nuc_id],cache[elec_id]
 rows.append({"record_type":"frontier_orbital_pair","step":st,"species":f"{nuc_id} -> {elec_id}","role":"donor HOMO to acceptor LUMO; isolated-molecule diagnostic",
              "HOMO_eV":nuc["homo"],"LUMO_eV":elec["lumo"],"DeltaE_LUMO_acceptor_minus_HOMO_donor_eV":elec["lumo"]-nuc["homo"],
              "method":"PM6 isolated molecules; ΔE is a descriptor, not a reaction barrier"})

acid_info=[]
for a in ACIDS:
 q=parse(RUN/(a["id"]+".out"))
 if not q["pka"]: raise ValueError("No PM6 PKA output for "+a["id"])
 acid_info.append((a,q))
 for pka in q["pka"]:
  rows.append({"record_type":"pKa","step":"step2","species":a["name"],"role":a["role"],"smiles":a["smiles"],"method":"MOPAC 23.2.5 PM6 PRECISE PKA; direct hydroxyl-H estimate; no explicit-solvent free-energy cycle",
               "pKa_PM6":pka["pKa"],"pKa_atom_index":pka["atom_index"],"output_file":str((RUN/(a["id"]+".out")).relative_to(ROOT))})
phenol=next(q["pka"][0]["pKa"] for a,q in acid_info if a["id"]=="step2_phenol_acid")
bicarb=next(q["pka"][0]["pKa"] for a,q in acid_info if a["id"]=="carbonate_conjugate_acid_bicarbonate")
dpka=bicarb-phenol
rows.append({"record_type":"acid_base_equilibrium_diagnostic","step":"step2","species":"PhOH + CO3^2- -> PhO- + HCO3-","role":"proton-transfer estimate",
             "method":"PM6 pKa difference; illustrative aqueous-like scale only; DMF equilibrium not established",
             "pKa_PM6":phenol,"conjugate_acid_pKa_PM6":bicarb,"Delta_pKa_base_conjugate_acid_minus_phenol":dpka,
             "estimated_log10_K":dpka,"estimated_K":10**dpka,
             "interpretation":"Positive Delta pKa favors deprotonation in the idealized same-solvent equilibrium; do not treat as quantitative DMF equilibrium constant."})

fields=[]
for r in rows:
 for k in r:
  if k not in fields: fields.append(k)
with (OUT/"mopac_summary.csv").open("w",encoding="utf-8-sig",newline="") as f:
 w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
with (OUT/"mopac_atomic_charges.csv").open("w",encoding="utf-8-sig",newline="") as f:
 w=csv.DictWriter(f,fieldnames=["species","step","atom_index","element","mulliken_charge_e","method","output_file"]);w.writeheader();w.writerows(charge_rows)
print(json.dumps({"summary_rows":len(rows),"charge_rows":len(charge_rows),"orbital_pairs":[r for r in rows if r["record_type"]=="frontier_orbital_pair"],"pka":[r for r in rows if r["record_type"]=="pKa"],"delta_pKa":dpka,"K_illustrative":10**dpka},indent=2))
