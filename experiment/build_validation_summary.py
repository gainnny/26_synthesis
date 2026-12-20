#!/usr/bin/env python3
"""Summarize large AiZynthFinder input assets without modifying source files."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUMMARY = ROOT / "experiment" / "raw" / "aizynth_summary.json"
OUTPUT = ROOT / "experiment" / "validation_summary.json"
LARGE_INPUTS = ("uspto_model.onnx", "zinc_stock.hdf5")
MOPAC_MANIFEST = ROOT / "experiment" / "extra" / "mopac" / "mopac_integrity_manifest.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    saved = json.loads(SUMMARY.read_text(encoding="utf-8"))
    recorded = saved["model_inputs"]
    inputs = []
    for name in LARGE_INPUTS:
        path = ROOT / "experiment" / "raw" / name
        if not path.is_file():
            raise FileNotFoundError(path)
        actual_hash = sha256(path)
        expected_hash = recorded[name]
        inputs.append({
            "path": path.relative_to(ROOT).as_posix(),
            "bytes": path.stat().st_size,
            "row_count": None,
            "row_count_note": "Not applicable: ONNX model / HDF5 stock asset; validation is byte-level SHA-256.",
            "sha256": actual_hash,
            "recorded_sha256": expected_hash,
            "sha256_matches_recorded_aizynth_summary": actual_hash == expected_hash,
            "gitignore_excluded": False,
        })

    manifest = json.loads(MOPAC_MANIFEST.read_text(encoding="utf-8"))
    ignored_outputs = []
    for entry in manifest["files"]:
        rel = entry["path"]
        if Path(rel).suffix.lower() not in {".out", ".arc"}:
            continue
        path = ROOT / rel
        actual_hash = sha256(path)
        ignored_outputs.append({
            "path": Path(rel).as_posix(),
            "bytes": path.stat().st_size,
            "row_count": None,
            "row_count_note": "Not applicable: MOPAC text/arc calculation output.",
            "sha256": actual_hash,
            "manifest_sha256": entry["sha256"],
            "sha256_matches_manifest": actual_hash == entry["sha256"],
            "gitignore_excluded": True,
        })

    if not all(item["sha256_matches_recorded_aizynth_summary"] for item in inputs):
        raise ValueError("At least one large input asset does not match the hash recorded by AiZynthFinder.")
    if not all(item["sha256_matches_manifest"] for item in ignored_outputs):
        raise ValueError("At least one ignored MOPAC output does not match the integrity manifest.")

    result = {
        "schema_version": 1,
        "generated_by": "experiment/build_validation_summary.py",
        "source_summary": {
            "path": SUMMARY.relative_to(ROOT).as_posix(),
            "bytes": SUMMARY.stat().st_size,
            "row_count": None,
            "row_count_note": "JSON metadata; no tabular data rows.",
            "checks": ["AiZynthFinder version and model-input SHA-256 provenance"],
        },
        "ignored_validation_outputs": {
            "manifest_path": MOPAC_MANIFEST.relative_to(ROOT).as_posix(),
            "manifest_bytes": MOPAC_MANIFEST.stat().st_size,
            "items": ignored_outputs,
            "checks": "These .out/.arc files are excluded by *.out/*.arc in .gitignore and included in the MOPAC integrity-manifest checks; two .out files also provide the 7.163 and 9.406 text assertions in validate_completion.py.",
        },
        "calculation_basis": "Read each complete source file in binary chunks; compute SHA-256 over all bytes; compare with the exact model_inputs digest recorded in experiment/raw/aizynth_summary.json. No values are rounded or inferred.",
        "aizynthfinder": {
            "version": saved["version"],
            "number_of_steps": saved["number_of_steps"],
            "number_of_precursors": saved["number_of_precursors"],
            "number_of_precursors_in_stock": saved["number_of_precursors_in_stock"],
            "number_of_routes": saved["number_of_routes"],
            "number_of_solved_routes": saved["number_of_solved_routes"],
            "top_score": saved["top_score"],
            "model_inputs": inputs,
        },
    }
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size} bytes)")
    for item in inputs:
        print(f"{item['path']}: {item['bytes']} bytes; sha256 match={item['sha256_matches_recorded_aizynth_summary']}")
    print(f"ignored MOPAC .out/.arc files verified: {len(ignored_outputs)}")


if __name__ == "__main__":
    main()
