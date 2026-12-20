# Unavailable tools and non-reportable model outputs

This file records actual project limitations. It does not contain synthetic outputs.

## SynthEx

- Earlier attempts in the `experiment/tools/synthex` checkout: the included offline replay demo passed after a local Windows checkpoint-write compatibility patch, but the initial live Gefitinib calls failed. The offline demo target was butane (`CCCC`), not Gefitinib.
- Source: `https://github.com/schwallergroup/synthex`, branch `submission`, commit `e4ff392ef0e9bdd58799922444901d6e76e5e6fd`; installed package 0.1.0. See `raw/synthex_status.json` and `raw/synthex_raw/` for commands, manifests and logs.
- Gefitinib was submitted as its project SMILES to the live `plan` command. The Gemini `gemini-3.1-pro-preview` attempt failed in the `strategies` stage with 429 `RESOURCE_EXHAUSTED` because the provider reported free-tier request and input-token limits of zero/exceeded. The documented alternative `gemini-3.7-flash` attempt also failed in `strategies` with 503 `UNAVAILABLE` (high demand). Both run manifests show zero completed stages and no route artifacts.
- Completion/stitching was disabled because the required external AiZynthFinder config and asset-manifest paths are not configured. ReactionJSON/RouteJSON example validators passed offline, but they do not constitute a Gefitinib route prediction.
- Later successful run: a separate `experiment/tools/synthex-code` checkout completed a Gefitinib search on 2026-12-17 with `gemini-3.5-flash` (exit code 0). It generated `experiment/tools/synthex-code/runs/gefitinib-3.5-flash-guided-20261217/output/gefitinib/strategy_tree.json` and `.../work/routes.llm_guided.json`. The LLM-guided route disconnects the phenolic O-propyl ether first and the quinazoline C4?N(anilino) bond second. Terminal precursors are marked `in_stock=false`; stock status was not checked. This route is a model-generated proposal, not experimental validation. The earlier failure records above remain historical records for the separate `experiment/tools/synthex` attempts.

## Yield estimates outside the model domain

The numeric values below are preserved model diagnostics, not usable yield predictions or experimental yields. Source records: `raw/yieldbert_raw.json`, `raw/drfp_raw.json`, and `yield_applicability.csv`.

| Model | Step | Raw diagnostic (%) | Actual reaction | Training chemistry | Applicable yield? | Reason |
|---|---:|---:|---|---|---|---|
| Yield-BERT / RXN-yields BH | 1 | 13.0919356956 | Activated quinazoline C4 SNAr amination | Pd-catalyzed Buchwald-Hartwig aryl-halide/amine reactions | No | Reaction class differs; adopted condition lacks the checkpoint's Pd/ligand/base/additive bundle. |
| Yield-BERT / RXN-yields BH | 2 | 10.7755646869 | Williamson O-alkylation, primary sp3 chloride SN2 | Pd-catalyzed Buchwald-Hartwig aryl-halide/amine reactions | No | Reaction class and catalytic condition bundle differ. |
| DRFP + Random Forest / AZ ELN BH | 1 | 34.0278373055 | Activated quinazoline C4 SNAr amination | Buchwald-Hartwig ELN reactions | No | Flattened reaction-SMILES format is representable, but reaction chemistry is outside the training domain. |
| DRFP + Random Forest / AZ ELN BH | 2 | 27.5342373166 | Williamson O-alkylation, primary sp3 chloride SN2 | Buchwald-Hartwig ELN reactions | No | Flattened reaction-SMILES format is representable, but reaction chemistry is outside the training domain. |

No route-wide yield was calculated. The in-domain validation metrics in the raw files do not establish target-domain accuracy.
