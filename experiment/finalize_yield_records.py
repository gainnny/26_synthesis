import hashlib, json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
versions_path = root / "experiment" / "model_versions.json"
versions = json.loads(versions_path.read_text(encoding="utf-8-sig"))
def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""): h.update(b)
    return h.hexdigest()
def update(name, data):
    item = next(x for x in versions["models"] if x["name"] == name)
    item.update(data)

yb = json.loads((root / "experiment/raw/yieldbert_raw.json").read_text(encoding="utf-8"))
dr = json.loads((root / "experiment/raw/drfp_raw.json").read_text(encoding="utf-8"))
update("Yield-BERT (rxn_yields)", {
    "version": "local rxn_yields commit d9e6b87ce1b881978490d68bfc00021e3b48127a; rxnfp 0.0.7; simpletransformers 0.34.4; torch 1.5.1+cpu; transformers 2.11.0; scikit-learn 0.23.1",
    "execution_status": "success_real_inference_plus_1188_row_in_domain_holdout_control",
    "checkpoint": yb["checkpoint_path"], "checkpoint_sha256": yb["checkpoint_sha256"],
    "training_data": yb["training_data_path"], "training_data_sha256": yb["training_data_sha256"],
    "split": "FullCV_01; first 2767 rows used for training mean/std; held-out rows 2767-3954 (n=1188)",
    "raw_output_sha256": sha(root / "experiment/raw/yieldbert_raw.json"),
    "in_domain_control_mae_percentage_points": yb["held_out_in_domain_control_metrics"]["mae_percentage_points"],
    "in_domain_control_r2": yb["held_out_in_domain_control_metrics"]["r2"],
})
update("DRFP + Random Forest", {
    "version": "DRFP source commit f3b713446a3c869d56d1f40ae4884e5ade796c83; scikit-learn 0.23.1; NumPy 1.21.5 evaluation runtime",
    "execution_status": "success_real_10_fold_AZ_ELN_RF_evaluation_plus_target_inference",
    "dataset_path": r"C:\Users\user\chemistry-ml\drfp_src\drfp-main\data\az\az-2048-3-true.pkl.gz",
    "dataset_sha256": "478A89E504DABE78CC4BC862A1EFDDB38B47D9BC51FB2F0B5AD342BA02552E50",
    "settings": dr["rf_settings"], "fingerprint_settings": dr["input_format"],
    "raw_output_sha256": sha(root / "experiment/raw/drfp_raw.json"),
    "mean_fold_mae_percentage_points": dr["held_out_test_metrics"]["mean_fold_mae_percentage_points"],
    "std_fold_mae_percentage_points": dr["held_out_test_metrics"]["std_fold_mae_percentage_points"],
    "mean_fold_r2": dr["held_out_test_metrics"]["mean_fold_r2"],
    "std_fold_r2": dr["held_out_test_metrics"]["std_fold_r2"],
})
versions_path.write_text(json.dumps(versions, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

log = root / "experiment/attempt_log.md"
appendix = f"""

## Yield prediction and applicability-domain assessment (2026-11-30)

- Selected yield-model inputs use the adopted consensus condition from `condition_analysis.csv`: step 1 substrate pair + isopropanol (`CC(C)O`); step 2 substrate pair + DMF (`CN(C)C=O`) + potassium carbonate (`O=C([O-])[O-].[K+].[K+]`). Step 2 TBAI was omitted to use the condition shared by Parrot top-1 and ASKCOS rank 3. Full condition-inclusive forward reaction SMILES are preserved in both raw JSON files. Raw model outputs are preserved as generated; no route-wide yield multiplication was performed.
- RXN-yields / Yield-BERT inference completed with the local Buchwald–Hartwig FullCV_01 checkpoint (SHA-256 `{yb['checkpoint_sha256']}`) and its matching Dreher–Doyle workbook (SHA-256 `{yb['training_data_sha256']}`). The model returned diagnostic outputs of {yb['route_step_results'][0]['raw_model_output_percent']:.12g}% (step 1) and {yb['route_step_results'][1]['raw_model_output_percent']:.12g}% (step 2). Held-out in-domain control: n={yb['held_out_in_domain_control_metrics']['n']}, MAE={yb['held_out_in_domain_control_metrics']['mae_percentage_points']:.6g} percentage points, RMSE={yb['held_out_in_domain_control_metrics']['rmse_percentage_points']:.6g} percentage points, R²={yb['held_out_in_domain_control_metrics']['r2']:.6g}. The 1,188 control reactions were assembled by the package's Buchwald–Hartwig reaction-generation helper. Targets are outside this training reaction class and are not reportable yield estimates.
- DRFP + RandomForestRegressor ran the official AZ ELN 10-fold 2048-bit/radius-3/rings-enabled data with each fold's train+validation data, 1,000 trees and random_state 42. Target fold-mean diagnostic outputs: {dr['route_step_results'][0]['diagnostic_raw_prediction_percent']:.12g}% (step 1) and {dr['route_step_results'][1]['diagnostic_raw_prediction_percent']:.12g}% (step 2). Across the 10 held-out test folds, mean MAE={dr['held_out_test_metrics']['mean_fold_mae_percentage_points']:.6g} percentage points (fold SD {dr['held_out_test_metrics']['std_fold_mae_percentage_points']:.6g}), mean R²={dr['held_out_test_metrics']['mean_fold_r2']:.6g} (fold SD {dr['held_out_test_metrics']['std_fold_r2']:.6g}). Mean across-fold tree prediction SD on target step 1 was {dr['held_out_test_metrics']['mean_tree_prediction_std_on_targets_percentage_points'][0]:.6g} percentage points and step 2 was {dr['held_out_test_metrics']['mean_tree_prediction_std_on_targets_percentage_points'][1]:.6g}; tree dispersion is not calibrated uncertainty. Both reactions are outside the AZ BH reaction domain, so target values are diagnostic raw outputs only.
- Applicability decisions are separately recorded for the training reaction class and condition input representation in `yield_applicability.csv`. Both target reaction classes are false for both models: step 1 is quinazoline SNAr, step 2 is Williamson substitution of a primary sp3 chloride, whereas both models here are BH aryl-halide/amine yield models. Yield-BERT condition-component matching is false for both because neither adopted input has the explicit Pd catalyst/ligand/base/additive package used by its checkpoint; step 2 has DMF/K2CO3 only, while step 1 has isopropanol only. DRFP representation-format matching is true: the AZ pipeline encodes flattened reaction SMILES and target components can be represented in that format; this does not put their chemistry in-domain and does not supply a learned BH Pd/ligand cycle. Therefore `applicable_as_yield=false` in all four model-step rows.
- Chemical review: step 1 adopted isopropanol contains no strong base/protic-solvent contradiction; it is a polar protic medium and the activated quinazoline can undergo SNAr, subject to experimental optimization. Step 2 DMF/K2CO3 is a chemically coherent polar-aprotic/basic combination for phenoxide SN2 on a primary alkyl chloride; no NaH/H2O-type self-quenching pair is present. Elimination or hydrolysis/solvolysis can compete depending on water content and conditions, so dry solvent and controlled heating remain relevant. The Parrot and ASKCOS model scores are not compared; their score definitions differ.
- `build_yield_applicability.py` audit passed: four rows; reaction SMILES and all numeric target predictions, benchmark MAE/R² and DRFP tree-dispersion values round-trip exactly to the source raw JSON fields. Yield-BERT in-domain metrics also match raw JSON. No overall route yield was calculated. Raw output SHA-256: Yield-BERT `{sha(root / 'experiment/raw/yieldbert_raw.json')}`, DRFP `{sha(root / 'experiment/raw/drfp_raw.json')}`.
"""
with log.open("a", encoding="utf-8") as f:
    f.write(appendix)
print("Updated model_versions.json and attempt_log.md")
