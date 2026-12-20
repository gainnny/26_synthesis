"""Bridge official DRFP AZ folds from NumPy 2 to the local sklearn runtime."""
import gzip
import pickle
from pathlib import Path
import numpy as np
from drfp import DrfpEncoder

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(r"C:\Users\user\chemistry-ml\drfp_src\drfp-main\data\az\az-2048-3-true.pkl.gz")
OUT = ROOT / "experiment" / "parsed" / "drfp_az_bridge.npz"
OUT.parent.mkdir(parents=True, exist_ok=True)
with gzip.open(DATA, "rb") as f:
    folds = pickle.load(f)
rxns = [
    "COc1cc2ncnc(Cl)c2cc1O.Nc1ccc(F)c(Cl)c1.CC(C)O>>COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1O",
    "COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1O.ClCCCN1CCOCC1.CN(C)C=O.O=C([O-])[O-].[K+].[K+]>>COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1OCCCN1CCOCC1",
]
target_x = np.asarray(DrfpEncoder.encode(rxns, n_folded_length=2048, radius=3, rings=True, include_hydrogens=True), dtype=np.float32)
arrays = {"target_x": target_x, "target_rxns": np.asarray(rxns)}
for i, fold in enumerate(folds):
    for split in ("train", "valid", "test"):
        arrays[f"{split}_x_{i}"] = np.asarray(fold[split]["X"], dtype=np.float32)
        arrays[f"{split}_y_{i}"] = np.asarray(fold[split]["y"], dtype=np.float32)
np.savez_compressed(OUT, **arrays)
print(f"saved={OUT} folds={len(folds)} target_shape={target_x.shape}")
