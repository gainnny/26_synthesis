"""Run the local RXN-yields checkpoint and an in-domain held-out control."""
import hashlib
import json
try:
    from importlib.metadata import PackageNotFoundError, version
except ImportError:  # Python 3.7
    from importlib_metadata import PackageNotFoundError, version
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from rxnfp.models import SmilesClassificationModel
from rxn_yields.data import generate_buchwald_hartwig_rxns


ROOT = Path(__file__).resolve().parent.parent
MODEL = Path(r"C:\Users\user\chemistry-ml\rxn_yields_models\buchwald_hartwig_fullcv01")
DATA = Path(r"C:\Users\user\chemistry-ml\rxn_yields_models\Dreher_and_Doyle_input_data.xlsx")
OUT = ROOT / "experiment" / "raw" / "yieldbert_raw.json"
TRAIN_ROWS = 2767  # Matches the local predict_yield.py preprocessing.

TARGETS = [
    {
        "step": 1,
        "reaction_class": "quinazoline C4 SNAr amination",
        "selected_condition": "2-propanol (isopropanol); no catalyst/base/ligand predicted in the adopted consensus condition",
        "reactants": "COc1cc2ncnc(Cl)c2cc1O.Nc1ccc(F)c(Cl)c1",
        "condition_components": ["CC(C)O"],
        "product": "COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1O",
    },
    {
        "step": 2,
        "reaction_class": "phenolic O-alkylation (Williamson SN2)",
        "selected_condition": "DMF + K2CO3 (consensus condition: Parrot top-1 and ASKCOS top-3); no TBAI additive",
        "reactants": "COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1O.ClCCCN1CCOCC1",
        "condition_components": ["CN(C)C=O", "O=C([O-])[O-].[K+].[K+]"],
        "product": "COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1OCCCN1CCOCC1",
    },
]


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def pkgver(name):
    try:
        return version(name)
    except PackageNotFoundError:
        return "not installed"


def main():
    df = pd.read_excel(DATA, sheet_name="FullCV_01")
    train = df.iloc[:TRAIN_ROWS]
    test = df.iloc[TRAIN_ROWS:].copy()
    mean = float(train["Output"].mean())
    std = float(train["Output"].std())
    target_inputs = []
    for target in TARGETS:
        target["model_input_reaction_smiles"] = (
            target["reactants"] + "." + ".".join(target["condition_components"])
            + ">>" + target["product"]
        )
        target_inputs.append(target["model_input_reaction_smiles"])

    # The official RXN-yields data helper generates full reaction SMILES with
    # the aryl halide, fixed amine, Pd catalyst, ligand, base, additive, and product.
    test_inputs = generate_buchwald_hartwig_rxns(test)
    test_y = test["Output"].to_numpy(dtype=float)

    model = SmilesClassificationModel(
        "bert", str(MODEL), num_labels=1,
        args={
            "regression": True,
            "use_multiprocessing": False,
            "use_multiprocessing_for_evaluation": False,
            "process_count": 1,
            "silent": True,
        },
        use_cuda=False,
    )
    all_inputs = target_inputs + test_inputs
    normalized, _ = model.predict(all_inputs)
    normalized = np.asarray(normalized, dtype=float).reshape(-1)
    target_norm = normalized[:len(target_inputs)]
    target_percent = target_norm * std + mean
    test_norm = normalized[len(target_inputs):]
    test_percent = test_norm * std + mean
    abs_errors = np.abs(test_percent - test_y)

    tokenizer = model.tokenizer
    max_seq_length = int(model.args.get("max_seq_length", 512))
    token_stats = []
    for reaction in target_inputs:
        ids = tokenizer.encode(reaction, add_special_tokens=True)
        pieces = tokenizer.convert_ids_to_tokens(ids)
        unk_count = sum(token == tokenizer.unk_token for token in pieces)
        token_stats.append({
            "token_count_including_special_tokens": len(ids),
            "unknown_token_count": int(unk_count),
            "input_truncated_at_max_seq_length": len(ids) > max_seq_length,
            "max_seq_length": max_seq_length,
        })

    control_rows = []
    for i in range(min(10, len(test))):
        control_rows.append({
            "data_row_index_zero_based": int(test.index[i]),
            "reaction_smiles": test_inputs[i],
            "true_yield_percent": float(test_y[i]),
            "predicted_yield_percent": float(test_percent[i]),
            "absolute_error_percentage_points": float(abs_errors[i]),
        })

    route_results = []
    for i, target in enumerate(TARGETS):
        route_results.append({
            **target,
            "normalized_model_output": float(target_norm[i]),
            "raw_model_output_percent": float(target_percent[i]),
            "tokenization": token_stats[i],
            "result_interpretation": "Diagnostic raw output only; applicability is assessed separately.",
        })

    result = {
        "model": "RXN-yields / Yield-BERT Buchwald-Hartwig FullCV_01 checkpoint",
        "execution_status": "success_real_inference",
        "checkpoint_path": str(MODEL),
        "checkpoint_sha256": sha256(MODEL / "pytorch_model.bin"),
        "training_data_path": str(DATA),
        "training_data_sha256": sha256(DATA),
        "training_sheet": "FullCV_01",
        "train_rows_for_scaler_and_checkpoint_split": int(len(train)),
        "held_out_in_domain_rows": int(len(test)),
        "train_mean_percent": mean,
        "train_sample_std_percent": std,
        "inverse_transform": "predicted_percent = normalized_model_output * train_sample_std_percent + train_mean_percent",
        "versions": {name: pkgver(name) for name in ["rxnfp", "simpletransformers", "torch", "transformers", "scikit-learn"]},
        "route_step_results": route_results,
        "held_out_in_domain_control_metrics": {
            "n": int(len(test)),
            "mae_percentage_points": float(mean_absolute_error(test_y, test_percent)),
            "rmse_percentage_points": float(mean_squared_error(test_y, test_percent) ** 0.5),
            "r2": float(r2_score(test_y, test_percent)),
            "mean_absolute_error_percentage_of_100": float(mean_absolute_error(test_y, test_percent) / 100.0),
            "control_input_method": "rxn_yields.data.generate_buchwald_hartwig_rxns using aryl halide + fixed p-toluidine + Pd catalyst + ligand + base + additive >> generated product",
            "sample_controls": control_rows,
            "all_holdout_predictions": [
                {
                    "data_row_index_zero_based": int(test.index[i]),
                    "true_yield_percent": float(test_y[i]),
                    "predicted_yield_percent": float(test_percent[i]),
                    "absolute_error_percentage_points": float(abs_errors[i]),
                }
                for i in range(len(test))
            ],
        },
        "warning": "Out-of-domain target numbers are diagnostic outputs, not usable yield estimates. No route-wide yield was computed.",
    }
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "saved": str(OUT),
        "predictions": [x["raw_model_output_percent"] for x in route_results],
        "in_domain_control_n": len(test),
        "control_mae_pp": result["held_out_in_domain_control_metrics"]["mae_percentage_points"],
        "control_r2": result["held_out_in_domain_control_metrics"]["r2"],
        "train_mean": mean,
        "train_std": std,
        "tokenization": token_stats,
    }, indent=2))


if __name__ == "__main__":
    main()
