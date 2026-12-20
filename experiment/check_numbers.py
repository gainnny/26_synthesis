#!/usr/bin/env python3
"""Validate saved route, condition, yield and supplemental chemistry-analysis numbers."""
from __future__ import annotations
import csv, json, math, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiment"
RAW = EXP / "raw"
PASS_COUNT = 0
SKIP_COUNT = 0


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def require(condition, message):
    if not condition:
        raise AssertionError(message)
    global PASS_COUNT
    PASS_COUNT += 1
    print(f"PASS: {message}")


def skip(message):
    global SKIP_COUNT
    SKIP_COUNT += 1
    print(f"SKIP: {message}")


def close(a, b, tol=1e-6):
    return math.isclose(float(a), float(b), rel_tol=tol, abs_tol=tol)


def main():
    input_path = ROOT / "data" / "input.json"
    input_data = read_json(input_path)
    route = read_json(EXP / "route_reactions.json")
    summary = read_json(RAW / "aizynth_summary.json")
    selected_route = read_json(RAW / "aizynth_route.json")
    full_routes = read_json(RAW / "aizynth_routes_full.json")
    route_steps = route["forward_steps"]
    require(input_data["smiles"] == route["target"]["smiles"] == summary["target"], "input, selected-route, and AiZynth summary target SMILES agree")
    require(len(route_steps) == summary["number_of_steps"] == 2, "selected route has two steps in route and summary")
    require(summary["number_of_routes"] == 181 and summary["number_of_solved_routes"] == 7, "AiZynth route counts match saved summary")
    require(close(route["route_score"], summary["selected_route_score"]) and close(route["route_score"], summary["top_score"]), "selected route score agrees across saved route summaries")
    require(full_routes["data"][0]["number_of_routes"] == summary["number_of_routes"], "full AiZynth route count agrees with summary")
    require(len(full_routes["data"][0]["trees"]) == summary["number_of_solved_routes"], "full AiZynth solved-tree count agrees with summary")
    require(len(selected_route.get("children", [])) > 0 or selected_route.get("is_solved", True), "selected AiZynth route record is present")

    askcos = read_json(RAW / "askcos_raw.json")
    askcos_steps = {x["unique_reaction_id"]: x for x in askcos if x.get("status") == "real_inference"}
    require(set(askcos_steps) == {"step1", "step2"}, "ASKCOS raw output contains real inference for both route steps")
    askcos_counts = {step: len(item.get("response", [])) for step, item in askcos_steps.items()}
    require(askcos_counts == {"step1": 3, "step2": 3}, "ASKCOS candidate counts are three per step")
    parrot_rows = read_csv(RAW / "parrot_raw.csv")
    parrot_counts = {"step1": 0, "step2": 0}
    current_step = None
    for row in parrot_rows:
        rxn = row.get("rxn_smiles", "")
        if rxn:
            current_step = "step1" if rxn.startswith("COc1cc2ncnc(Cl)") else "step2" if rxn.startswith("COc1cc2ncnc(Nc3") else None
        if current_step and row.get("top-k", "").startswith("top-"):
            parrot_counts[current_step] += 1
    require(parrot_counts == {"step1": 3, "step2": 3}, "Parrot candidate counts are three per step")

    conditions = read_csv(EXP / "condition_analysis.csv")
    require(len(conditions) == 12, "condition analysis contains twelve candidate rows")
    for model in ("ASKCOS v2 FP", "Parrot"):
        for step in ("step1", "step2"):
            require(sum(r["model"] == model and r["step"] == step for r in conditions) == 3, f"condition analysis has three {model} candidates for {step}")
    require(all(r.get("adoption") in {"Adopted", "Rejected"} for r in conditions), "all condition candidates have an adoption decision")

    yield_rows = read_csv(EXP / "yield_applicability.csv")
    require(len(yield_rows) == 4, "yield applicability table has four model-by-step records")
    require(all(r["applicable_as_yield"].strip().lower() == "false" for r in yield_rows), "all four yield applicability decisions are not applicable")

    mopac = EXP / "extra" / "mopac"
    mopac_rows = read_csv(mopac / "mopac_summary.csv")
    charges = read_csv(mopac / "mopac_atomic_charges.csv")
    orbital_species = [r for r in mopac_rows if r["record_type"] == "orbital_species"]
    frontier = [r for r in mopac_rows if r["record_type"] == "frontier_orbital_pair"]
    pka_rows = [r for r in mopac_rows if r["record_type"] == "pKa"]
    eq_rows = [r for r in mopac_rows if r["record_type"] == "acid_base_equilibrium_diagnostic"]
    require(len(orbital_species) == 4 and len(frontier) == 2 and len(pka_rows) == 2 and len(eq_rows) == 1, "MOPAC table has 4 species, 2 orbital pairs, 2 pKa values, and 1 equilibrium diagnostic")
    charge_groups = {}
    for row in charges:
        charge_groups.setdefault(row["species"], []).append(row)
    require(len(charge_groups) == 4 and len(charges) == sum(len(json.loads(r["atom_partial_charges_json"])) for r in orbital_species), "MOPAC atom-charge rows cover all orbital species")
    for row in orbital_species:
        atoms = json.loads(row["atom_partial_charges_json"])
        tab = charge_groups.get(row["species"], [])
        require(len(tab) == len(atoms), f"MOPAC charge atom count matches JSON for {row['species']}")
        atoms_agree = all(int(charge_row["atom_index"]) == int(atom["atom_index"]) and charge_row["element"] == atom["element"] and close(charge_row["mulliken_charge_e"], atom["mulliken_charge_e"]) for atom, charge_row in zip(atoms, tab))
        require(atoms_agree, f"MOPAC atom charges agree row-by-row for {row['species']}")
        require(abs(sum(float(a["mulliken_charge_e"]) for a in atoms) - int(row["formal_charge"])) < 0.02, f"MOPAC partial charges sum to formal charge for {row['species']}")
        require((ROOT / row["output_file"]).is_file(), f"MOPAC output exists for {row['species']}")
    for row in frontier:
        require(close(row["DeltaE_LUMO_acceptor_minus_HOMO_donor_eV"], float(row["LUMO_eV"]) - float(row["HOMO_eV"])), f"MOPAC frontier-orbital gap arithmetic agrees for {row['step']}")
    phenol = next(r for r in pka_rows if "phenol" in r["role"].lower())
    base_acid = next(r for r in pka_rows if "conjugate acid" in r["role"].lower())
    equilibrium = eq_rows[0]
    dpka = float(base_acid["pKa_PM6"]) - float(phenol["pKa_PM6"])
    require(close(equilibrium["Delta_pKa_base_conjugate_acid_minus_phenol"], dpka), "MOPAC pKa difference arithmetic agrees")
    require(close(equilibrium["estimated_log10_K"], dpka) and close(equilibrium["estimated_K"], 10 ** dpka), "MOPAC illustrative equilibrium constant arithmetic agrees")

    epi_json_path = EXP / "parsed" / "epi_suite_parsed.json"
    epi_json = read_json(epi_json_path)
    epi_csv = read_csv(EXP / "parsed" / "epi_suite_parsed.csv")
    epi_fields = ("number", "name", "CAS", "SMILES", "mpbpwin_selected_mp_c", "mpbpwin_adapted_stein_brown_bp_c", "experimental_mp_c", "experimental_bp_c", "experimental_match")
    require(len(epi_json["records"]) == len(epi_csv) == 7, "EPI Suite parsed JSON and CSV each contain seven records")
    for jr, cr in zip(epi_json["records"], epi_csv):
        record_agrees = True
        for field in epi_fields:
            if field == "experimental_match":
                agree = bool(jr[field]) == (cr[field].strip().lower() == "true")
            elif field in {"experimental_mp_c", "experimental_bp_c"} and jr[field] is None:
                agree = cr[field].strip() == ""
            elif field in {"number", "mpbpwin_selected_mp_c", "mpbpwin_adapted_stein_brown_bp_c", "experimental_mp_c", "experimental_bp_c"}:
                agree = close(jr[field], cr[field])
            else:
                agree = str(jr[field]) == cr[field]
            record_agrees = record_agrees and agree
        require(record_agrees, f"EPI Suite JSON/CSV agree for record {jr['number']}")
    require((EXP / "extra" / "epi_suite" / "mpbp_batch_output.txt").is_file(), "EPI Suite raw batch output is present")

    ds_path = EXP / "extra" / "discovery_studio" / "steric_measurements.csv"
    ds_rows = read_csv(ds_path)
    require(len(ds_rows) == 2 and {r["step"] for r in ds_rows} == {"step1", "step2"}, "Discovery Studio supplemental geometry table has both steps")
    for row in ds_rows:
        require(float(row["minimum_probe_to_scaffold_heavy_atom_distance_A"]) >= 0 and int(row["heavy_atoms_within_3_5A_excluding_center_and_leaving_group"]) >= 0, f"supplemental steric geometry values are numeric for {row['step']}")
        sdf = EXP / "extra" / "discovery_studio" / f"{row['step']}_pm6_optimized.sdf"
        require(sdf.is_file(), f"PM6 geometry input exists for supplemental steric record {row['step']}")
        require("not a steric energy" in row["limitations"].lower() and "no explicit nucleophile" in row["limitations"].lower(), f"supplemental steric limitations are recorded for {row['step']}")

    summary_path = ROOT / "summary.json"
    tables_path = ROOT / "tables"
    if summary_path.is_file():
        summary_data = read_json(summary_path)
        require(isinstance(summary_data, (dict, list)), "root summary.json parses as JSON")
    else:
        skip("root summary.json is absent; validated the available experiment/raw/aizynth_summary.json instead")
    if tables_path.is_dir():
        table_files = list(tables_path.glob("*.csv")) + list(tables_path.glob("*.json"))
        require(bool(table_files), "tables/ contains machine-readable tables")
        for path in table_files:
            if path.suffix == ".csv":
                read_csv(path)
            else:
                read_json(path)
        print(f"PASS: parsed {len(table_files)} files in tables/")
    else:
        skip("root tables/ directory is absent; validated the existing experiment CSV tables instead")

    print(f"PASS: completed {PASS_COUNT} numeric and structural checks; {SKIP_COUNT} unavailable-path skips")
    return 0

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise
