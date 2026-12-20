"""Fit the published 10-fold AZ DRFP random forest benchmark and score targets."""
import hashlib
import json
from pathlib import Path
import numpy as np
import sklearn
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

ROOT = Path(__file__).resolve().parent.parent
BRIDGE = ROOT / "experiment" / "parsed" / "drfp_az_bridge.npz"
OUT = ROOT / "experiment" / "raw" / "drfp_raw.json"
z = np.load(BRIDGE, allow_pickle=False)
target_x = z["target_x"]
rxns = z["target_rxns"].tolist()
fold_results = []
target_preds = [[], []]
tree_std_by_fold = [[], []]
for i in range(10):
    xtr = np.concatenate([z[f"train_x_{i}"], z[f"valid_x_{i}"]])
    ytr = np.concatenate([z[f"train_y_{i}"], z[f"valid_y_{i}"]])
    xt, yt = z[f"test_x_{i}"], z[f"test_y_{i}"]
    model = RandomForestRegressor(n_estimators=1000, random_state=42, n_jobs=-1)
    model.fit(xtr, ytr)
    pred = model.predict(xt)
    tree_pred = np.asarray([tree.predict(target_x) for tree in model.estimators_])
    target = model.predict(target_x)
    for j in range(2):
        target_preds[j].append(float(target[j]))
    fold_results.append({
        "fold": i + 1, "n_train_plus_valid": int(len(ytr)), "n_test": int(len(yt)),
        "mae_percentage_points": float(mean_absolute_error(yt, pred)),
        "r2": float(r2_score(yt, pred)),
        "test_yield_mean": float(np.mean(yt)),
    })
    tree_std = np.std(tree_pred, axis=0, ddof=1)
    for j in range(2):
        tree_std_by_fold[j].append(float(tree_std[j]))
fold_maes = [x["mae_percentage_points"] for x in fold_results]
fold_r2 = [x["r2"] for x in fold_results]
result = {
    "model": "DRFP binary fingerprints + RandomForestRegressor",
    "dataset": "AstraZeneca ELN Buchwald-Hartwig 10-fold benchmark",
    "input_format": "reactant components . solvent . base >> product; 2048-bit DRFP, radius=3, rings=True, include_hydrogens=True",
    "selected_condition_basis": ["step 1: consensus isopropanol", "step 2: consensus DMF + K2CO3; no TBAI"],
    "route_step_results": [
        {"step": 1, "reaction_class": "quinazoline C4 SNAr amination", "reaction_smiles": rxns[0], "diagnostic_raw_prediction_percent": float(np.mean(target_preds[0])), "predictions_by_fold_percent": target_preds[0], "prediction_fold_std_percentage_points": float(np.std(target_preds[0], ddof=1))},
        {"step": 2, "reaction_class": "phenolic O-alkylation (Williamson SN2)", "reaction_smiles": rxns[1], "diagnostic_raw_prediction_percent": float(np.mean(target_preds[1])), "predictions_by_fold_percent": target_preds[1], "prediction_fold_std_percentage_points": float(np.std(target_preds[1], ddof=1))},
    ],
    "held_out_test_metrics": {
        "folds": fold_results, "n_folds": 10,
        "mean_fold_mae_percentage_points": float(np.mean(fold_maes)), "std_fold_mae_percentage_points": float(np.std(fold_maes, ddof=1)),
        "mean_fold_r2": float(np.mean(fold_r2)), "std_fold_r2": float(np.std(fold_r2, ddof=1)),
        "mean_fold_mae_fraction_of_100": float(np.mean(fold_maes) / 100),
        "tree_prediction_std_on_targets_by_fold_percentage_points": tree_std_by_fold,
        "mean_tree_prediction_std_on_targets_percentage_points": [float(np.mean(v)) for v in tree_std_by_fold],
        "interpretation": "Tree spread is ensemble dispersion, not calibrated predictive uncertainty; it is reported per fold and averaged across folds. Cross-validation fold spread is reported separately.",
    },
    "rf_settings": {"n_estimators": 1000, "random_state": 42, "train_plus_validation": True},
    "software": {"scikit_learn": sklearn.__version__, "numpy": np.__version__},
    "warning": "Target predictions are diagnostic raw outputs only; both reactions are outside the AZ Buchwald-Hartwig training reaction class. No route-wide yield was computed.",
}
OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps({"saved": str(OUT), "target_predictions": [x["diagnostic_raw_prediction_percent"] for x in result["route_step_results"]], "mean_mae": result["held_out_test_metrics"]["mean_fold_mae_percentage_points"], "mean_r2": result["held_out_test_metrics"]["mean_fold_r2"]}, indent=2))
