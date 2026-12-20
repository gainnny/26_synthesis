"""Clean the stage-specific yield rows and run a scaffold-split DRFP/RF pilot.

Run with the project user's Miniconda base Python after confirming DRFP's source
checkout is available at DRFP_SOURCE. Existing outputs are never overwritten.
"""
from __future__ import annotations

import csv
import logging
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import rdkit
import sklearn
from rdkit import Chem
from rdkit.Chem.Scaffolds import MurckoScaffold
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import GroupShuffleSplit


HERE = Path(__file__).resolve().parent
DRFP_SOURCE = Path(r"C:\Users\user\chemistry-ml\drfp_checkout\src")
if str(DRFP_SOURCE) not in sys.path:
    sys.path.insert(0, str(DRFP_SOURCE))
from drfp import DrfpEncoder  # noqa: E402


INPUTS = {
    "SNAr": HERE / "step1_snar_raw.csv",
    "SN2": HERE / "step2_sn2_raw.csv",
}
OUTPUTS = [
    HERE / "step1_snar_clean.csv",
    HERE / "step2_sn2_clean.csv",
    HERE / "yield_cleaning_log.log",
    HERE / "drfp_rf_pilot_summary.csv",
    HERE / "drfp_rf_pilot_summary.md",
    HERE / "drfp_rf_pilot_run.log",
]
if any(path.exists() for path in OUTPUTS):
    raise SystemExit("Refusing to overwrite an existing output. Choose a new output directory/name.")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("drfp_rf_pilot")
run_log = HERE / "drfp_rf_pilot_run.log"
file_handler = logging.FileHandler(run_log, encoding="utf-8")
file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
logger.addHandler(file_handler)


def scaffold_group(reaction_smiles: str) -> str:
    """Return a product-side Bemis-Murcko scaffold group."""
    if ">>" not in reaction_smiles:
        raise ValueError("Reaction SMILES has no '>>' separator")
    product_side = reaction_smiles.rsplit(">>", 1)[1]
    products = [Chem.MolFromSmiles(part) for part in product_side.split(".")]
    products = [mol for mol in products if mol is not None]
    if not products:
        raise ValueError("No parseable product in reaction SMILES")
    product = max(products, key=lambda mol: mol.GetNumHeavyAtoms())
    scaffold = MurckoScaffold.MurckoScaffoldSmiles(mol=product, includeChirality=False)
    if scaffold:
        return scaffold
    # Keep acyclic products grouped by exact canonical product structure.
    return "ACYCLIC:" + Chem.MolToSmiles(product, canonical=True, isomericSmiles=True)


def clean_one(step: str, input_path: Path, output_path: Path) -> tuple[pd.DataFrame, dict]:
    raw = pd.read_csv(input_path)
    n0 = len(raw)
    y = pd.to_numeric(raw["yield_pct"], errors="coerce")
    text_y = pd.to_numeric(raw["text_mined_yield_pct"], errors="coerce")
    calc_y = pd.to_numeric(raw["calculated_yield_pct"], errors="coerce")
    out_of_range = y.isna() | (y <= 0) | (y > 100)
    missing_components = text_y.isna() | calc_y.isna()
    delta_gt_5 = (text_y - calc_y).abs() > 5
    # A missing pair cannot pass the requested consistency check, so it is excluded
    # and counted separately. This did not affect either supplied input file.
    remove = out_of_range | delta_gt_5 | missing_components
    clean = raw.loc[~remove].copy()
    clean.to_csv(output_path, index=False, encoding="utf-8-sig")
    counts = {
        "step": step,
        "input_file": input_path.name,
        "output_file": output_path.name,
        "before_n": n0,
        "yield_out_of_range_n": int(out_of_range.sum()),
        "text_calculated_delta_gt_5pp_n": int(delta_gt_5.sum()),
        "text_or_calculated_yield_missing_n": int(missing_components.sum()),
        "overlap_yield_and_delta_n": int((out_of_range & delta_gt_5).sum()),
        "overlap_yield_and_missing_n": int((out_of_range & missing_components).sum()),
        "overlap_delta_and_missing_n": int((delta_gt_5 & missing_components).sum()),
        "removed_total_n": int(remove.sum()),
        "after_n": len(clean),
    }
    logger.info("CLEAN %s %s", step, counts)
    return clean, counts


def run_model(step: str, reaction_class: str, data: pd.DataFrame, raw_n: int, seed: int) -> dict:
    smiles = data["reaction_smiles"].astype(str).tolist()
    y = pd.to_numeric(data["yield_pct"], errors="raise").to_numpy(dtype=float)
    groups = np.asarray([scaffold_group(s) for s in smiles], dtype=object)
    # The DRFP default radius/ring settings are held fixed; only the required bit
    # length is set explicitly.
    fingerprints = np.asarray(
        DrfpEncoder.encode(smiles, n_folded_length=2048), dtype=np.uint8
    )
    if fingerprints.shape != (len(data), 2048):
        raise ValueError(f"Unexpected DRFP matrix shape for {step}: {fingerprints.shape}")

    target_n = max(1, round(0.20 * len(y)))
    splitter = GroupShuffleSplit(n_splits=300, test_size=0.20, random_state=seed)
    splits = list(splitter.split(fingerprints, y, groups))
    train_idx, test_idx = min(
        splits,
        key=lambda split: abs(len(split[1]) - target_n),
    )
    if set(groups[train_idx]).intersection(set(groups[test_idx])):
        raise AssertionError("Product scaffolds leaked across the split")
    if len(test_idx) < 2:
        raise ValueError(f"Scaffold split produced too few evaluation rows for {step}")

    model = RandomForestRegressor(
        n_estimators=500,
        min_samples_leaf=2,
        max_features=1.0,
        random_state=seed,
        n_jobs=-1,
    )
    model.fit(fingerprints[train_idx], y[train_idx])
    prediction = model.predict(fingerprints[test_idx])
    mean_baseline = np.full(len(test_idx), float(np.mean(y[train_idx])))
    result = {
        "Step": step,
        "Reaction_Class": reaction_class,
        "Raw_Candidates_N": raw_n,
        "Cleaned_N": len(data),
        "Train_N": len(train_idx),
        "Evaluation_N": len(test_idx),
        "Unique_Product_Scaffolds": len(set(groups)),
        "Split": "Product Bemis-Murcko scaffold group holdout; approximately 80:20",
        "DRFP_Bits": 2048,
        "Random_Forest_MAE_pct_points": mean_absolute_error(y[test_idx], prediction),
        "Random_Forest_R2": r2_score(y[test_idx], prediction),
        "Mean_Baseline_MAE_pct_points": mean_absolute_error(y[test_idx], mean_baseline),
    }
    logger.info(
        "MODEL %s n=%d train=%d eval=%d scaffolds=%d model_MAE=%.3f R2=%.3f mean_baseline_MAE=%.3f",
        step, len(y), len(train_idx), len(test_idx), len(set(groups)),
        result["Random_Forest_MAE_pct_points"], result["Random_Forest_R2"],
        result["Mean_Baseline_MAE_pct_points"],
    )
    return result


def main() -> None:
    logger.info(
        "START Exploratory Pilot; Python=%s RDKit=%s scikit-learn=%s DRFP=%s",
        sys.version.split()[0], rdkit.__version__, sklearn.__version__, DrfpEncoder.__module__,
    )
    logger.info("DRFP source=%s", DRFP_SOURCE)
    cleaning = []
    cleaned = {}
    clean_paths = {
        "SNAr": HERE / "step1_snar_clean.csv",
        "SN2": HERE / "step2_sn2_clean.csv",
    }
    for step in ("SNAr", "SN2"):
        cleaned[step], counts = clean_one(step, INPUTS[step], clean_paths[step])
        cleaning.append(counts)

    with (HERE / "yield_cleaning_log.log").open("w", encoding="utf-8", newline="\n") as f:
        f.write("Exploratory Pilot yield cleaning log\n")
        f.write("Rules: keep 0 < yield_pct <= 100; require both source yields; remove abs(text_mined_yield_pct - calculated_yield_pct) > 5 percentage points.\n")
        f.write("\nRemoval flags are counted independently; overlaps are shown explicitly.\n")
        for row in cleaning:
            f.write("\n" + ", ".join(f"{key}={value}" for key, value in row.items()) + "\n")

    summary = [
        run_model("Step 1", "Activated aza-heteroaryl SNAr amination", cleaned["SNAr"], 150, 42),
        run_model("Step 2", "Williamson phenolic O-alkylation (SN2)", cleaned["SN2"], 150, 43),
    ]
    summary_path = HERE / "drfp_rf_pilot_summary.csv"
    pd.DataFrame(summary).to_csv(summary_path, index=False, encoding="utf-8-sig", float_format="%.4f")
    md_path = HERE / "drfp_rf_pilot_summary.md"
    headers = list(summary[0])
    with md_path.open("w", encoding="utf-8", newline="\n") as f:
        f.write("# DRFP + Random Forest Exploratory Pilot\n\n")
        f.write("Exploratory pilot only; these are not confirmed Gefitinib yield predictions.\n\n")
        f.write("| " + " | ".join(headers) + " |\n")
        f.write("| " + " | ".join(["---"] * len(headers)) + " |\n")
        for row in summary:
            vals = []
            for h in headers:
                val = row[h]
                vals.append(f"{val:.4f}" if isinstance(val, (float, np.floating)) else str(val))
            f.write("| " + " | ".join(vals) + " |\n")
        f.write("\nSplit: product-side Bemis-Murcko scaffold groups were held out; no scaffold occurs in both train and evaluation sets. The selected split is the generated group split closest to an 80:20 row count. Mean baseline predicts the training-set mean yield.\n")
        f.write("\nLimitations: small patent-derived sample; patent identifiers and structured reaction conditions are absent; patent-derived yields may be noisy. Do not interpret as an experimental yield or a Gefitinib-specific yield prediction.\n")
    logger.info("SUMMARY_CSV %s", summary_path)
    logger.info("SUMMARY_MD %s", md_path)
    logger.info("CLEANING_LOG %s", HERE / "yield_cleaning_log.log")
    logger.info("END")


if __name__ == "__main__":
    main()
