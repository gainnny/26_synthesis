import csv, json, re, shutil
from pathlib import Path
from rdkit import Chem

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / 'experiment/extra/epi_suite'
SOURCE = Path(r'C:\EPISUITE41\BATCH01.OUT')
COPY = HERE / 'mpbp_batch_output.txt'
ORDER = HERE / 'batch_order.json'
TABLE = HERE / 'mp_bp_comparison.csv'

shutil.copy2(SOURCE, COPY)  # preserve the EPI Suite original
raw = COPY.read_text(encoding='cp1252')
order = json.loads(ORDER.read_text(encoding='utf-8'))
starts = [m.start() for m in re.finditer(r'(?m)^SMILES\s*:', raw)]
if len(starts) != len(order) or len(order) != 7:
    raise ValueError(f'Expected 7 ordered output records; found {len(starts)}')

def canonical(smiles):
    smiles = smiles.replace('CL', 'Cl').replace('BR', 'Br')
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f'RDKit could not parse output SMILES {smiles!r}')
    return Chem.MolToSmiles(mol, canonical=True)

results = []
for i, start in enumerate(starts):
    end = starts[i + 1] if i + 1 < len(starts) else len(raw)
    seg = raw[start:end]
    smi_match = re.search(r'(?m)^SMILES\s*:\s*(\S+)', seg)
    bp_match = re.search(r'(?m)^Boiling Point:\s*([-+\d.]+)\s*deg C\s*\(Adapted Stein and Brown Method\)', seg)
    mp_match = re.search(r'(?m)^\s*Selected MP:\s*([-+\d.]+)\s*deg C', seg)
    if not (smi_match and bp_match and mp_match):
        raise ValueError(f'Missing SMILES/selected MP/adapted BP in output record {i+1}')
    entry = order[i]
    if canonical(smi_match.group(1)) != canonical(entry['SMILES']):
        raise ValueError(f'Output record {i+1} does not match batch_order.json: {entry["name"]}')
    # Experimental database match block immediately preceding this structure.
    prev = raw[starts[i-1]:start] if i else raw[:start]
    exp_mp = re.search(r'Exp MP \(deg C\):\s*([-+\d.]+)', prev)
    exp_bp = re.search(r'Exp BP \(deg C\):\s*([-+\d.]+)', prev)
    results.append({
        **entry,
        'mpbpwin_selected_mp_c': float(mp_match.group(1)),
        'mpbpwin_adapted_stein_brown_bp_c': float(bp_match.group(1)),
        'experimental_mp_c': float(exp_mp.group(1)) if exp_mp else None,
        'experimental_bp_c': float(exp_bp.group(1)) if exp_bp else None,
        'experimental_match': bool(exp_mp or exp_bp),
    })

by_cas = {r['CAS']: r for r in results}
with TABLE.open(encoding='utf-8-sig', newline='') as f:
    reader = csv.DictReader(f)
    fields = list(reader.fieldnames or [])
    rows = list(reader)
extra_fields = [
    'batch_number', 'MPBPWIN_selected_MP_C', 'MPBPWIN_adapted_Stein_Brown_BP_C',
    'MPBPWIN_Experimental_MP_C', 'MPBPWIN_Experimental_BP_C',
    'MPBPWIN_MP_minus_Experimental_MP_C', 'MPBPWIN_BP_minus_Experimental_BP_C',
    'MPBPWIN_batch_match_status',
]
for field in extra_fields:
    if field not in fields:
        fields.append(field)

temps = {'step1': 50.60482667684556, 'step2': 87.09268375039102}
for row in rows:
    record = by_cas.get(row['CAS'])
    if not record:
        row['MPBPWIN_batch_match_status'] = 'not included in 7-compound batch'
        continue
    row['batch_number'] = record['number']
    row['MPBPWIN_selected_MP_C'] = f"{record['mpbpwin_selected_mp_c']:.2f}"
    row['MPBPWIN_adapted_Stein_Brown_BP_C'] = f"{record['mpbpwin_adapted_stein_brown_bp_c']:.2f}"
    row['MPBPWIN_Experimental_MP_C'] = '' if record['experimental_mp_c'] is None else f"{record['experimental_mp_c']:.2f}"
    row['MPBPWIN_Experimental_BP_C'] = '' if record['experimental_bp_c'] is None else f"{record['experimental_bp_c']:.2f}"
    row['MPBPWIN_MP_minus_Experimental_MP_C'] = '' if record['experimental_mp_c'] is None else f"{record['mpbpwin_selected_mp_c'] - record['experimental_mp_c']:.2f}"
    row['MPBPWIN_BP_minus_Experimental_BP_C'] = '' if record['experimental_bp_c'] is None else f"{record['mpbpwin_adapted_stein_brown_bp_c'] - record['experimental_bp_c']:.2f}"
    row['MPBPWIN_batch_match_status'] = 'matched by batch order + canonical SMILES'
    # Also populate the previously reserved EPI columns.
    row['EPI_estimated_MP_C'] = f"{record['mpbpwin_selected_mp_c']:.2f}"
    row['EPI_estimated_BP_C'] = f"{record['mpbpwin_adapted_stein_brown_bp_c']:.2f}"
    row['EPI_Suite_MPBPWIN_status'] = 'run: MPBPWIN v1.43 BatchInput; BATCH01.OUT'
    temp = float(row['step_temperature_C']) if row.get('step_temperature_C') else None
    if temp is None:
        continue
    mp_effective = record['experimental_mp_c'] if record['experimental_mp_c'] is not None else record['mpbpwin_selected_mp_c']
    bp_effective = record['experimental_bp_c'] if record['experimental_bp_c'] is not None else record['mpbpwin_adapted_stein_brown_bp_c']
    phase = 'solid' if temp < mp_effective else 'liquid (above MP)'
    role_lower = row['role'].lower()
    if row['role'] == 'predicted solvent':
        role_note = 'solvent is liquid at the predicted reaction temperature'
    elif 'product' in role_lower and phase == 'solid':
        role_note = 'product is solid at reaction temperature; precipitation may occur'
    elif 'product' in role_lower:
        role_note = 'product is above its melting point at reaction temperature'
    elif phase == 'solid':
        role_note = 'uniform mixing requires a liquid solvent/reaction medium'
    else:
        role_note = 'reactant is above its melting point at reaction temperature'
    if temp > bp_effective:
        boil_note = f'VAPORIZATION RISK: {temp:.2f} °C exceeds comparison BP {bp_effective:.2f} °C; use reflux condenser or sealed reactor'
    else:
        exp_bp_note = '' if record['experimental_bp_c'] is None else f'; output experimental BP {record["experimental_bp_c"]:.2f} °C'
        boil_note = f'no BP-exceedance trigger (MPBPWIN BP {record["mpbpwin_adapted_stein_brown_bp_c"]:.2f} °C{exp_bp_note})'
    row['phase_at_step_temperature'] = phase
    exp_mp_note = 'not present in batch output' if record['experimental_mp_c'] is None else f'{record["experimental_mp_c"]:.2f} °C'
    row['practical_assessment'] = f'{temp:.2f} °C vs selected MP {record["mpbpwin_selected_mp_c"]:.2f} °C (output experimental MP {exp_mp_note}); {role_note}; {boil_note}.'
    row['interpretive_limit'] = 'MPBPWIN v1.43 group-contribution estimate; high-MW heterocycle predictions may deviate from experiment. Experimental database values are separately identified.'

with TABLE.open('w', encoding='utf-8-sig', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
    writer.writeheader()
    writer.writerows(rows)

parsed_json = ROOT / 'experiment/parsed/epi_suite_parsed.json'
parsed_csv = ROOT / 'experiment/parsed/epi_suite_parsed.csv'
parsed_json.write_text(json.dumps({
    'source': 'experiment/extra/epi_suite/mpbp_batch_output.txt',
    'original_source': str(SOURCE),
    'software': 'MPBPWIN v1.43 BatchInput',
    'record_count': len(results),
    'parsing': 'direct text extraction; batch order cross-checked by RDKit canonical SMILES',
    'records': results,
}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
with parsed_csv.open('w', encoding='utf-8-sig', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=list(results[0]))
    writer.writeheader()
    writer.writerows(results)

print(json.dumps(results, ensure_ascii=False, indent=2))
print(f'Updated {TABLE} ({len(rows)} comparison rows); copied exact source output to {COPY}; wrote {parsed_json} and {parsed_csv}')
