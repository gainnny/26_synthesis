"""Build and audit applicability records strictly from immutable model outputs."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "experiment" / "raw"
YB = json.loads((RAW / "yieldbert_raw.json").read_text(encoding="utf-8"))
DR = json.loads((RAW / "drfp_raw.json").read_text(encoding="utf-8"))
OUT = ROOT / "experiment" / "yield_applicability.csv"

yb_reasons = {
    1: ("false", "C4 substitution of an activated quinazoline chloride by an amine is nucleophilic aromatic substitution (SNAr); it is not Pd-catalyzed aryl-halide/amine Buchwald–Hartwig coupling.", "false", "The checkpoint input convention is a BH reaction with explicit Pd catalyst, ligand, base, and additive. Adopted input supplies only isopropanol as solvent; none of those BH components is present."),
    2: ("false", "Phenoxide displacement on a primary sp3 alkyl chloride is Williamson SN2 O-alkylation, not Pd-catalyzed aryl-halide/amine C–N coupling.", "false", "Adopted condition has DMF and K2CO3 but no Pd catalyst, ligand, or BH additive; the checkpoint's condition bundle is not represented."),
}
dr_reasons = {
    1: ("false", "The AZ ELN RF benchmark is an aryl-halide/amine Buchwald–Hartwig yield domain; activated heteroaryl SNAr with no Pd cycle is outside that chemistry.", "true", "The AZ preprocessing fingerprints flattened reaction-SMILES components, with solvent/base supplied as components and no separate model condition-role tensor. The target is serializable in that representation (reactants plus isopropanol, no base). This format-level match does not correct the reaction-class mismatch."),
    2: ("false", "Primary sp3 chloride displacement by phenoxide is a Williamson SN2 O-alkylation; it is outside the AZ Buchwald–Hartwig ELN training reaction class.", "true", "The AZ preprocessing fingerprints flattened reaction-SMILES components; this input has reactants, DMF solvent, and K2CO3 base in the same flattened representation. The fingerprint does not encode a learned Pd/ligand catalytic cycle; this format-level match does not correct the reaction-class mismatch."),
}

rows = []
for name, raw, key, reasons, metric_values in [
    ("Yield-BERT (RXN-yields BH)", YB, "raw_model_output_percent", yb_reasons, {
        "holdout_mae_pp": YB["held_out_in_domain_control_metrics"]["mae_percentage_points"],
        "holdout_r2": YB["held_out_in_domain_control_metrics"]["r2"],
        "holdout_n": YB["held_out_in_domain_control_metrics"]["n"],
        "tree_std_pp": "not applicable",
    }),
    ("DRFP + Random Forest (AZ ELN BH)", DR, "diagnostic_raw_prediction_percent", dr_reasons, {
        "holdout_mae_pp": DR["held_out_test_metrics"]["mean_fold_mae_percentage_points"],
        "holdout_r2": DR["held_out_test_metrics"]["mean_fold_r2"],
        "holdout_n": "225 per fold",
        "tree_std_pp": DR["held_out_test_metrics"]["mean_tree_prediction_std_on_targets_percentage_points"],
    }),
]:
    for target in raw["route_step_results"]:
        step = int(target["step"])
        c1, c1_reason, c2, c2_reason = reasons[step]
        rows.append({
            "model": name, "step": step, "reaction_class": target["reaction_class"],
            "reaction_smiles": target.get("model_input_reaction_smiles", target.get("reaction_smiles")),
            "diagnostic_raw_output_percent_not_reportable_yield": repr(float(target[key])),
            "training_reaction_domain_in_scope": c1, "criterion_1_rationale": c1_reason,
            "condition_component_format_matches": c2, "criterion_2_rationale": c2_reason,
            "applicable_as_yield": "false",
            "output_status": "diagnostic raw output (not reportable as yield)",
            "holdout_mae_percentage_points": metric_values["holdout_mae_pp"],
            "holdout_r2": metric_values["holdout_r2"],
            "holdout_test_n": metric_values["holdout_n"],
            "mean_tree_std_on_target_percentage_points": (
                "not applicable" if raw is YB else metric_values["tree_std_pp"][step - 1]
            ),
        })

with OUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

# Round-trip audit: each output, exact reaction SMILES, and metrics trace to raw JSON.
with OUT.open(encoding="utf-8-sig", newline="") as f:
    got = list(csv.DictReader(f))
assert len(got) == 4
for row in got:
    source = YB if row["model"].startswith("Yield-BERT") else DR
    key = "raw_model_output_percent" if source is YB else "diagnostic_raw_prediction_percent"
    target = next(x for x in source["route_step_results"] if int(x["step"]) == int(row["step"]))
    assert row["reaction_smiles"] == target.get("model_input_reaction_smiles", target.get("reaction_smiles"))
    assert float(row["diagnostic_raw_output_percent_not_reportable_yield"]) == float(target[key])
    assert row["applicable_as_yield"] == "false"
    if source is YB:
        m = source["held_out_in_domain_control_metrics"]
        assert float(row["holdout_mae_percentage_points"]) == m["mae_percentage_points"]
        assert float(row["holdout_r2"]) == m["r2"]
        assert int(row["holdout_test_n"]) == m["n"]
    else:
        m = source["held_out_test_metrics"]
        assert float(row["holdout_mae_percentage_points"]) == m["mean_fold_mae_percentage_points"]
        assert float(row["holdout_r2"]) == m["mean_fold_r2"]
        assert float(row["mean_tree_std_on_target_percentage_points"]) == m["mean_tree_prediction_std_on_targets_percentage_points"][int(row["step"]) - 1]
        assert row["holdout_test_n"] == f"{m['folds'][0]['n_test']} per fold"
print(f"PASS: {len(got)} rows; target numeric outputs and metrics round-trip exactly against raw JSON; no route-wide yield calculated.")
