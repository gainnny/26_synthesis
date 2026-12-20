"""Read-only consistency checks for the authorized project supplement."""
import csv, hashlib, json
from pathlib import Path
from rdkit import Chem, rdBase
from rdkit.Chem.rdMolDescriptors import CalcMolFormula

ROOT = Path(__file__).resolve().parent.parent
def readj(path): return json.loads((ROOT / path).read_text(encoding="utf-8"))
def sha(path): return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()

input_data = readj("data/input.json")
route = readj("experiment/route_reactions.json")
names = readj("experiment/names.json")
models = readj("experiment/model_versions.json")["models"]
assert input_data["smiles"] == route["target"]["smiles"]
assert Chem.MolToSmiles(Chem.MolFromSmiles(input_data["smiles"])) == Chem.MolToSmiles(Chem.MolFromSmiles(route["target"]["smiles"]))
for item in names["compounds"]:
    assert Chem.MolFromSmiles(item["smiles"]) is not None, item["name"]
assert len(route["forward_steps"]) == 2
assert "SNAr" in names["reaction_types"][0]["name"] and "Buchwald" not in names["reaction_types"][0]["name"]
assert "SN2" in names["reaction_types"][1]["name"]
aiz = next(m for m in models if m["name"] == "AiZynthFinder")
summary = readj("experiment/raw/aizynth_summary.json")
assert aiz["version"] == summary["version"] == "4.4.1"
assert aiz["execution_status"] == "success_real_route_search"
assert aiz["raw_output_sha256"] == sha("experiment/raw/aizynth_route.json")

with (ROOT / "experiment/condition_analysis.csv").open(encoding="utf-8-sig", newline="") as f:
    conditions = list(csv.DictReader(f))
with (ROOT / "experiment/yield_applicability.csv").open(encoding="utf-8-sig", newline="") as f:
    yields = list(csv.DictReader(f))
assert len(conditions) == 12 and len(yields) == 4
assert all(row["applicable_as_yield"].lower() == "false" for row in yields)
yieldbert = readj("experiment/raw/yieldbert_raw.json")["route_step_results"]
drfp = readj("experiment/raw/drfp_raw.json")["route_step_results"]
for model_name, records in (("Yield-BERT (RXN-yields BH)", yieldbert), ("DRFP + Random Forest (AZ ELN BH)", drfp)):
    for rec in records:
        row = next(x for x in yields if x["model"] == model_name and int(x["step"]) == rec["step"])
        raw_value = rec.get("raw_model_output_percent", rec.get("diagnostic_raw_prediction_percent"))
        table_value = float(row["diagnostic_raw_output_percent_not_reportable_yield"])
        assert abs(raw_value - table_value) < 1e-10

epi = readj("experiment/parsed/epi_suite_parsed.json")
assert epi["record_count"] == 7 and len(epi["records"]) == 7
gefitinib_epi = next(x for x in epi["records"] if x.get("CAS") == "184475-35-2")
assert float(gefitinib_epi["mpbpwin_selected_mp_c"]) == 233.10
assert float(gefitinib_epi["mpbpwin_adapted_stein_brown_bp_c"]) == 543.89

for path in ("experiment/extra/mopac/pm6_runs/step2_phenol_acid.out",
             "experiment/extra/mopac/pm6_runs/carbonate_conjugate_acid_bicarbonate.out"):
    assert "MOPAC v23.2.5" in (ROOT / path).read_text(encoding="utf-8", errors="replace")
assert "7.163" in (ROOT / "experiment/extra/mopac/pm6_runs/step2_phenol_acid.out").read_text(encoding="utf-8", errors="replace")
assert "9.406" in (ROOT / "experiment/extra/mopac/pm6_runs/carbonate_conjugate_acid_bicarbonate.out").read_text(encoding="utf-8", errors="replace")
with (ROOT / "experiment/extra/mopac/mopac_summary.csv").open(encoding="utf-8-sig", newline="") as f:
    mopac = list(csv.DictReader(f))
assert next(x for x in mopac if x["record_type"] == "pKa" and x["species"] == "4-anilino-7-methoxyquinazolin-6-ol")["pKa_PM6"] == "7.163"
assert next(x for x in mopac if x["record_type"] == "pKa" and x["species"].startswith("bicarbonate"))["pKa_PM6"] == "9.406"

on_data = readj("experiment/extra/mopac/pm6_on_regioselectivity/on_alkylation_pm6_results.json")
on_records = {x["id"]: x for x in on_data["species_calculations"]}
assert set(on_records) == {"phenoxide", "gefitinib_o_alkyl", "quinazoline_n1_alkyl_zwitterion", "quinazoline_n3_alkyl_zwitterion"}
product_formulas = set()
for rec in on_records.values():
    raw_path = ROOT / rec["output"]
    raw = raw_path.read_text(encoding="utf-8", errors="replace")
    assert "MOPAC v23.2.5" in raw and "PM6" in raw and "* JOB ENDED NORMALLY *" in raw
    match = __import__("re").search(r"FINAL HEAT OF FORMATION\s*=\s*([-+\d.]+)\s+KCAL/MOL", raw)
    assert match and abs(float(match.group(1)) - rec["heat_of_formation_kcal_mol"]) < 1e-5
    assert sha(rec["output"]) == rec["output_sha256"]
    molecule = Chem.MolFromSmiles(rec["smiles"])
    assert molecule is not None
    assert sum(atom.GetFormalCharge() for atom in molecule.GetAtoms()) == rec["net_charge"]
    assert CalcMolFormula(molecule) == rec["molecular_formula"]
    if rec["net_charge"] == 0:
        product_formulas.add(rec["molecular_formula"])
assert len(product_formulas) == 1 and product_formulas == {"C22H24ClFN4O3"}
charge_csv = list(csv.DictReader((ROOT / "experiment/extra/mopac/pm6_on_regioselectivity/phenoxide_reactive_site_charges.csv").open(encoding="utf-8-sig", newline="")))
assert [(x["site"], round(float(x["mulliken_charge_e"]), 6)) for x in charge_csv] == [
    ("phenolic O", -0.689547), ("quinazoline N1", -0.367476), ("quinazoline N3", -0.461311)
]
assert abs(on_data["product_energy_comparison"]["delta_vs_gefitinib_kcal_mol"]["quinazoline_n1_alkyl_zwitterion"] - (-84.92532 - (-88.94027))) < 1e-8
assert abs(on_data["product_energy_comparison"]["delta_vs_gefitinib_kcal_mol"]["quinazoline_n3_alkyl_zwitterion"] - (-77.59479 - (-88.94027))) < 1e-8

integrity = readj("experiment/extra/mopac/mopac_integrity_manifest.json")
assert integrity["file_count"] == len(integrity["files"])
for entry in integrity["files"]:
    path = ROOT / entry["path"]
    assert path.is_file() and path.stat().st_size == entry["size_bytes"] and sha(entry["path"]) == entry["sha256"], entry["path"]

with (ROOT / "experiment/extra/discovery_studio/steric_measurements.csv").open(encoding="utf-8-sig", newline="") as f:
    steric = list(csv.DictReader(f))
assert [float(x["minimum_probe_to_scaffold_heavy_atom_distance_A"]) for x in steric] == [0.772, 3.243]

manifest = readj("experiment/extra/structure_figure_manifest.json")
for item in manifest["generated_images"]:
    assert (ROOT / item["file"]).is_file(), item["file"]
profiles = list((ROOT / "experiment/raw").glob("chrome-profile-*"))
assert len(profiles) == 4
assert "experiment/raw/chrome-profile-*/" in (ROOT / ".gitignore").read_text(encoding="utf-8")
assert (ROOT / "experiment/extra/discovery_studio/figures/fig_ds_cpk_step1.png").is_file()
assert (ROOT / "experiment/extra/discovery_studio/figures/fig_ds_cpk_step2.png").is_file()
assert not (ROOT / "report/figures").exists()

harness = readj("experiment/extra/harness_compare/attempt_status.json")["results"]
assert len(harness) == 3 and all(x["timeout_seconds"] == 60 for x in harness)

sx = readj("experiment/raw/synthex_status.json")
sx_model = next(m for m in models if m["name"] == "SynthEx")
assert sx["commit"] == sx_model["version"].split("commit ")[-1]
assert sx["branch"] == "submission" and sx["local_windows_patch"]["working_tree_dirty"] is True
demo = readj("experiment/raw/synthex_raw/offline-demo-windows-fix/manifest.json")
demo_summary = readj("experiment/raw/synthex_raw/offline-demo-windows-fix/demo-summary.json")
assert demo["status"] == "complete" and demo["target"] == "CCCC"
assert demo_summary["status"] == "complete" and demo_summary["leaf_completion"] == "disabled for offline demo"
assert "not a Gefitinib prediction" in sx["offline_demo"]["interpretation"]
for run in ("gefitinib-live-run", "gefitinib-flash-run"):
    failed = readj(f"experiment/raw/synthex_raw/{run}/manifest.json")
    assert failed["status"] == "failed" and failed["current_stage"] == "strategies"
    assert failed["completed_stages"] == [] and failed["artifacts"] == {}
assert sx["gefitinib_live_execution"]["attempts"][0]["provider_error"].startswith("429")
assert sx["gefitinib_live_execution"]["attempts"][1]["provider_error"].startswith("503")
print(f"PASS: RDKit {rdBase.rdkitVersion}; prior project checks pass; 4 new PM6 species outputs have valid version/termination/Hf; Mulliken O/N1/N3 charges, isomer formula/charge/deltas match source; SHA-256 integrity manifest verified for {integrity['file_count']} existing and new MOPAC files; SynthEx status/demo/failures remain consistent.")
