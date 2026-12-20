# DRFP + Random Forest Exploratory Pilot

Exploratory pilot only; these are not confirmed Gefitinib yield predictions.

| Step | Reaction_Class | Raw_Candidates_N | Cleaned_N | Train_N | Evaluation_N | Unique_Product_Scaffolds | Split | DRFP_Bits | Random_Forest_MAE_pct_points | Random_Forest_R2 | Mean_Baseline_MAE_pct_points |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Step 1 | Activated aza-heteroaryl SNAr amination | 150 | 143 | 114 | 29 | 132 | Product Bemis-Murcko scaffold group holdout; approximately 80:20 | 2048 | 24.2842 | -0.1101 | 23.8762 |
| Step 2 | Williamson phenolic O-alkylation (SN2) | 150 | 143 | 114 | 29 | 92 | Product Bemis-Murcko scaffold group holdout; approximately 80:20 | 2048 | 18.0961 | 0.1353 | 21.9703 |

Split: product-side Bemis-Murcko scaffold groups were held out; no scaffold occurs in both train and evaluation sets. The selected split is the generated group split closest to an 80:20 row count. Mean baseline predicts the training-set mean yield.

Limitations: small patent-derived sample; patent identifiers and structured reaction conditions are absent; patent-derived yields may be noisy. Do not interpret as an experimental yield or a Gefitinib-specific yield prediction.
