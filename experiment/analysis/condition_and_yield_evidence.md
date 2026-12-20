# Condition choice and literature-yield evidence

## Scope and source records

This analysis relates the two forward transformations in `route_reactions.json` to raw ASKCOS/Parrot predictions and yield-model applicability. It does not claim laboratory validation. Source CSVs and raw model outputs remain unchanged.

## Condition comparison and selected screening conditions

| Step | Model recommendations in source data | Selected screening condition | Basis and limitations |
|---|---|---|---|
| 1: quinazoline C4 amination | ASKCOS rank 1: 2-propanol, 50.60 °C predicted, score 0.38478. Parrot rank 1: 2-propanol, score -0.4903; Parrot did not predict temperature. | 2-propanol; temperature is not fixed from model consensus. | Highest-ranked solvent in each model and supported by a close patent route using the C6-acetate-protected quinazoline analogue in refluxing 2-propanol. The free phenol substrate and predicted 50.6 °C differ from that precedent; transfer is provisional. ASKCOS and Parrot scores have different definitions and are not directly comparable. |
| 2: phenolic O-alkylation | Parrot rank 1: DMF/K₂CO₃, score -0.6723. ASKCOS rank 1 adds TBAI, predicted 87.09 °C, score 0.08443; rank 3 is DMF/K₂CO₃, predicted 84.83 °C, score 0.01625. | DMF/K₂CO₃; 80–85 °C is a literature-supported screening range, not a model-validated optimum. | Parrot top rank, ASKCOS rank 3, and direct process precedent agree on DMF/K₂CO₃. TBAI appears in other patent examples but is not part of the shared model recommendation. Dryness, concentration, work-up, and selectivity require experimental confirmation. |

### O- versus N-alkylation

The substrate includes a phenolic OH, an anilino NH and quinazoline ring nitrogens. The intended product has the new ether bond at phenolic oxygen. DMF/K₂CO₃ is reported for Gefitinib O-alkylation, supporting precedent for the reported product under those patent conditions; it does **not** prove high O-selectivity for every substrate, scale, water content or base/additive loading. The reviewed patent examples do not provide a quantified O/N product ratio in the cited passages. This project contains no selectivity assay or measurement of competing N-alkylated products. O/N selectivity remains unverified.

## Literature experimental yields (separate from model outputs)

| Step / source | Reported substrate and conditions | Reported yield | Structural relation and caveat |
|---|---|---:|---|
| Step 1 analogue, CN105085417A | Acetate-protected 4-chloroquinazoline hydrochloride intermediate (JFTN-1) plus 3-chloro-4-fluoroaniline in refluxing isopropanol; the patent reports 96% for the isolated acetate-protected anilino product. | 96% | Not the exact free-phenol electrophile/product represented in the AI step; protection state and salt form differ. Analogue yield only. |
| Step 2 close/direct substrate, WO2015188318A1, Example 5 (also US 9,617,227 B2) | 4-[(3-chloro-4-fluorophenyl)amino]-7-methoxyquinazolin-6-ol (30.0 g, 93.8 mmol), 4-(3-chloropropyl)morpholine (1.05 eq), K₂CO₃ (2.0 eq), DMF; N₂, 85 °C, 6 h; patent reports isolated Gefitinib at 96.7% purity. | 87% | Closely matches the project's O-alkylation substrates and intended product. This is a patent-reported isolated yield under its work-up, not a prediction or a guaranteed reproducibility result. |

Sources verified from patent text: [CN105085417A](https://patents.google.com/patent/CN105085417A/en), [WO2015188318A1](https://patents.google.com/patent/WO2015188318A1/en), and [US9617227B2](https://patents.google.com/patent/US9617227B2/en). Yields above are reported as stated in the patent examples. No peer-reviewed DOI source with a closer matching yield was verified in this pass. No route-wide yield is inferred by multiplying step yields.

## Yield-model boundary

Yield-BERT and DRFP+RF numbers remain diagnostic raw outputs. All four model/step combinations are marked `applicable_as_yield=false` in `yield_applicability.csv`; their training domain is Buchwald–Hartwig coupling, while this route uses SNAr and Williamson SN2. The cited experimental patent yields are a separate evidence class. Any other exact-substrate experimental yield is **not established in this project**.

## What these sources do not establish

The condition predictions and patent records do not establish this project's experimental yield, O/N selectivity, impurity profile, reaction endpoint, or reproducibility. The step 1 patent uses a protected/salt-form analogue. Patent examples are process records and should be cited as such.
