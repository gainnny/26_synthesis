# PM6 descriptors for O/N alkylation alternatives

## Question and method

This calculation asks whether isolated-molecule PM6 descriptors distinguish the desired phenolic O-alkylation product from quinazoline N1/N3 alkylation alternatives. It does not calculate an experimental product ratio.

MOPAC 23.2.5, PM6 PRECISE, `GNORM=0.1` was used for the deprotonated phenoxide intermediate, Gefitinib, and both N-alkylation alternatives. For each species, five ETKDGv3 conformers were generated with RDKit 2026.03.6, preoptimized with MMFF (or UFF if unavailable), and the lowest preoptimization-energy conformer was optimized by MOPAC. Each MOPAC output reports normal termination. Input, output, auxiliary, archive, and starting-geometry files are retained in `pm6_on_regioselectivity/`.

The N-alkylated structures are modeled as **neutral zwitterions**: quinazoline N carries +1 and the unalkylated phenoxide O remains −1. This keeps both N-alkyl products at the same elemental formula and net charge as neutral Gefitinib, allowing a more meaningful isomer heat-of-formation comparison than comparing a cation with a neutral molecule. N3 is assigned as the quinazoline ring N directly bonded to C4 (the carbon bearing the anilino group); N1 is the other pyrimidine-ring N.

## Phenoxide reaction-center Mulliken charges

| Site | MOPAC atom (1-based) | Partial charge (e) |
|---|---:|---:|
| Phenolic O | 22 | −0.689547 |
| Quinazoline N1 | 6 | −0.367476 |
| Quinazoline N3 | 8 | −0.461311 |

These are Mulliken partial charges from the optimized gas-phase phenoxide structure. They are not nucleophilicity indices, pKa values, or rates. In particular, the more negative N3 charge does not establish that N3 alkylation competes more effectively than O-alkylation.

## PM6 heats of formation

| Species | Formula | Net charge | Heat of formation (kcal/mol) | Difference from Gefitinib (kcal/mol) |
|---|---|---:|---:|---:|
| Phenoxide intermediate | C15H10ClFN3O2 | −1 | −103.47324 | — |
| O-alkylation product (Gefitinib) | C22H24ClFN4O3 | 0 | −88.94027 | 0 |
| N1-alkylation zwitterion | C22H24ClFN4O3 | 0 | −84.92532 | +4.01495 |
| N3-alkylation zwitterion | C22H24ClFN4O3 | 0 | −77.59479 | +11.34548 |

Within these separate gas-phase PM6 optimizations, Gefitinib has the lower heat of formation than either modeled N-alkyl zwitterion. This is only a thermochemical descriptor for the selected conformer/optimization protocol. It is not a solvent-phase reaction free energy, transition-state barrier, selectivity, or yield.

## Limitations and relation to the synthesis

The calculations omit DMF, K₂CO₃, the alkyl chloride, chloride counterions, ion pairing, explicit solvent, entropy, and transition states. N-alkylation structures are formal zwitterionic alternatives; their persistence and proton-transfer state under actual reaction conditions are unverified. Five MMFF/UFF starting conformers do not constitute a conformational free-energy ensemble. Consequently these results do not establish O/N selectivity under the reported DMF/K₂CO₃ conditions. Experimental product analysis remains necessary.

Machine-readable data: `pm6_on_regioselectivity/on_alkylation_pm6_results.json`, `on_alkylation_pm6_results.csv`, and `phenoxide_reactive_site_charges.csv`. Raw calculation records are in the same subfolder.
