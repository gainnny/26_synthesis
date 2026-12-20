import csv, re, math
from pathlib import Path
from rdkit import Chem
from rdkit.Geometry import Point3D

ROOT=Path(__file__).resolve().parents[3]
RUNS=ROOT/'experiment/extra/mopac/pm6_runs'
OUT=ROOT/'experiment/extra/discovery_studio'
OUT.mkdir(parents=True,exist_ok=True)
specs=[
 ('step1','4-chloro-7-methoxyquinazolin-6-ol','COc1cc2ncnc(Cl)c2cc1O','step1_electrophile_quinazolinol',9,10,'C4 electrophile; idealized backside vector opposite C4-Cl'),
 ('step2','4-anilino-7-methoxyquinazolin-6-olate','COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1[O-]','step2_nucleophile_phenoxide',22,21,'phenoxide O nucleophile; outward vector opposite aryl C-O bond')]
rows=[]
for step,name,smi,stem,center1,neighbor1,vector_note in specs:
 text=(RUNS/(stem+'.out')).read_text(errors='replace')
 blocks=re.split(r'CARTESIAN COORDINATES',text,flags=re.I)
 coords=[]
 mol=Chem.AddHs(Chem.MolFromSmiles(smi))
 for line in blocks[-1].splitlines():
  m=re.match(r'\s*(\d+)\s+([A-Z][a-z]?)\s+([-+\d.Ee]+)\s+([-+\d.Ee]+)\s+([-+\d.Ee]+)',line)
  if not m:
   if coords: break
   continue
  coords.append((int(m.group(1)),m.group(2),[float(m.group(i)) for i in (3,4,5)]))
  if len(coords)==mol.GetNumAtoms(): break
 conf=Chem.Conformer(mol.GetNumAtoms())
 if len(coords)!=mol.GetNumAtoms(): raise ValueError((stem,len(coords),mol.GetNumAtoms()))
 for i,(_,el,p) in enumerate(coords):
  if mol.GetAtomWithIdx(i).GetSymbol()!=el: raise ValueError((stem,i,el,mol.GetAtomWithIdx(i).GetSymbol()))
  conf.SetAtomPosition(i,Point3D(*p))
 mol.AddConformer(conf)
 center=center1-1; neighbor=neighbor1-1
 p0=conf.GetAtomPosition(center); p1=conf.GetAtomPosition(neighbor)
 v=[p0.x-p1.x,p0.y-p1.y,p0.z-p1.z]; norm=math.sqrt(sum(x*x for x in v)); u=[x/norm for x in v]
 probe=[p0.x+2.0*u[0],p0.y+2.0*u[1],p0.z+2.0*u[2]]
 heavy=[a.GetIdx() for a in mol.GetAtoms() if a.GetAtomicNum()>1 and a.GetIdx()!=center and (step!='step1' or a.GetIdx()!=neighbor)]
 dprobe=[]
 for i in heavy:
  q=conf.GetAtomPosition(i); dprobe.append((math.dist(probe,[q.x,q.y,q.z]),i+1,mol.GetAtomWithIdx(i).GetSymbol()))
 around=[]
 for i in heavy:
  q=conf.GetAtomPosition(i); dist=math.dist([p0.x,p0.y,p0.z],[q.x,q.y,q.z])
  if dist<=3.5: around.append((dist,i+1,mol.GetAtomWithIdx(i).GetSymbol()))
 writer=Chem.SDWriter(str(OUT/f'{step}_pm6_optimized.sdf')); writer.write(mol); writer.close()
 rows.append({'step':step,'species':name,'structure_source':'MOPAC PM6 optimized isolated-molecule geometry (final Cartesian block)','reactive_atom_index_1based':center1,'reactive_atom_element':mol.GetAtomWithIdx(center).GetSymbol(),'heavy_atoms_within_3_5A_excluding_center_and_leaving_group':len(around),'neighbor_atom_distances_within_3_5A':'; '.join(f'{i}:{el} {d:.3f}A' for d,i,el in sorted(around)),'virtual_probe_definition':'probe at 2.00 A along idealized attack vector; geometric descriptor only','attack_vector':vector_note,'minimum_probe_to_scaffold_heavy_atom_distance_A':round(min(dprobe)[0],3),'nearest_probe_atom_1based':min(dprobe)[1],'nearest_probe_atom_element':min(dprobe)[2],'limitations':'Single gas-phase PM6 conformer; no explicit nucleophile approach ensemble, solvent, transition state, van der Waals radii, or Discovery Studio calculation. Not a steric energy or reaction-rate prediction.'})
with (OUT/'steric_measurements.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(rows)
