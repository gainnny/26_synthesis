# Gefitinib step notes: mechanism analysis of the top AiZynthFinder route

## Scope and route choice

AiZynthFinder 4.4.1 (USPTO expansion and filter policies, local ZINC stock, 100 MCTS iterations) returned a best-scoring solved route with two forward transformations and three terminal precursors. The exact route is stored in `route_reactions.json`; the machine output is in `raw/aizynth_route.json` and `raw/aizynth_routes_full.json`.

Forward sequence:

1. 4-chloro-7-methoxyquinazolin-6-ol + 3-chloro-4-fluoroaniline -> the 4-anilino quinazolinol intermediate.
2. The intermediate's phenolic O-H + 4-(3-chloropropyl)morpholine -> gefitinib.

The planner supplied precursor disconnections, not reaction mechanisms or conditions. The mechanisms below are chemistry-based interpretations. Patent examples establish that the transformations have been used in gefitinib processes, but the selected route conditions are not provided by AiZynthFinder.

## Step 1 — C4 amination of 4-chloroquinazolin-6-ol by SNAr

**Bond changes.** Break the heteroaryl C4-Cl bond and form a C4-N bond to the exocyclic amino nitrogen of 3-chloro-4-fluoroaniline. The aniline's aryl C-N bond and its ring substituents remain intact. This is nucleophilic aromatic substitution (SNAr), conventionally described as addition-elimination on an electron-poor azaarene. It is not Buchwald-Hartwig coupling: the route contains no Pd catalyst or organometallic catalytic cycle, and the quinazoline C4 is activated toward nucleophilic displacement by its ring nitrogens.

**Nucleophile/electrophile/leaving group.** The nucleophile is the aniline nitrogen lone pair (neutral ArNH2). The electrophile is C4 of the 4-chloroquinazoline ring. Chloride attached at C4 is the leaving group. The separate aryl chlorine on the aniline is not displaced; it remains in the drug.

**Electron-flow description.** The nitrogen lone pair attacks C4, forming the new C4-N bond. The aromatic pi system shifts electron density into the aza-ring, giving a non-aromatic anionic addition intermediate whose negative charge is delocalized over the electron-poor quinazoline framework, including ring nitrogens. Proton transfer from the initially attached NH2 group then gives a neutral N-H substituent; in practice this can be mediated by another aniline molecule, a base if included in a specific process, or the reaction medium. Collapse of the addition intermediate restores aromaticity as the C4-Cl bond electrons move onto chlorine and chloride leaves. Depending on the order of proton transfer and chloride loss, the steps can be concerted or stepwise; the patent's net transformation alone does not establish a unique microscopic sequence.

**Acid-base accounting.** The amine begins as NH2 and the product linker is NH. One N-H proton must be transferred to a proton acceptor (another amine, added base, or medium); chloride departs as Cl-. If an acid or salt form is used in a process, the actual proton balance and work-up differ. Do not assign a specific base or proton shuttle unless supported by the chosen experimental procedure.

**Functional-group terms.** Quinazoline is a fused benzene-pyrimidine azaarene. C4-Cl is an activated heteroaryl chloride (electrophilic substitution handle). 3-Chloro-4-fluoroaniline is a primary aromatic amine / aniline nucleophile bearing retained aryl halides. The product contains a secondary diarylamine-like exocyclic NH connecting the heteroarene and substituted phenyl ring.

## Step 2 — Phenolic O-alkylation by Williamson ether synthesis (SN2)

**Bond changes.** Break the terminal primary alkyl C-Cl bond in 4-(3-chloropropyl)morpholine and the phenolic O-H bond; form the phenolic O-primary-carbon bond. The product is the 3-morpholinopropoxy substituent of gefitinib. This is an intermolecular Williamson ether synthesis by SN2, not SNAr and not an alkylation at the morpholine nitrogen.

**Nucleophile/electrophile/leaving group.** Potassium carbonate (reported in process examples) deprotonates the quinazolinol O-H to generate a phenoxide-like oxygen nucleophile. The electrophile is the terminal CH2 attached to chlorine in Cl-CH2-CH2-CH2-N(morpholine). Chloride is the leaving group. The morpholine nitrogen is tertiary in the alkyl halide and is not the attacking atom in the desired bond formation.

**Electron-flow description.** A carbonate oxygen accepts the phenolic proton; the O-H bond electron pair remains on the phenolic oxygen, producing the O-centered nucleophile (with K+ as counterion and bicarbonate/carbonate protonation products). The phenoxide attacks the terminal primary carbon from the backside, opposite the C-Cl bond. In the same concerted SN2 event, the C-Cl bond pair moves onto chlorine as Cl-, and the new O-CH2 bond forms. The chain's primary carbon undergoes inversion in configuration if it is stereogenic; here it is CH2 and has no observable stereochemical inversion. The primary substrate favors SN2 over elimination. DMF is a polar aprotic solvent that supports anionic nucleophiles; patent processes may include KI, which can facilitate halide exchange/activation in situ, but the specific role depends on conditions.

**Acid-base accounting.** Carbonate is the proton acceptor/base and the phenolic O-H is the proton donor. The phenol proton is transferred to the carbonate-derived inorganic pool; the phenolic oxygen becomes the ether oxygen. Chloride leaves from the alkyl electrophile. No proton is lost from the aniline NH in this step.

**Functional-group terms.** The scaffold's 6-OH is a phenol/enol-like hydroxy group on an aromatic heterocycle and is the O-alkylation site. The reagent is a primary 3-chloroalkyl tertiary amine (4-(3-chloropropyl)morpholine), with chloride as a primary alkyl leaving group and morpholine as a cyclic tertiary amine. The product substituent is an aryl alkyl ether (Ar-O-CH2-CH2-CH2-N-morpholine).

## Conditions and precedent (not model output)

Gefitinib process patents describe reaction of the 4-(3-chloro-4-fluoroanilino)-7-methoxyquinazolin-6-ol intermediate with 4-(3-chloropropyl)morpholine using K2CO3 in DMF, with heating; some examples also use KI. A separate process patent describes reaction of 4-chloroquinazoline derivatives with 3-chloro-4-fluoroaniline to form the C4-anilino quinazoline. Conditions are process-specific; do not treat these examples as a validated lab protocol for the exact lot or scale.

The model's `in_stock=true` flags mean only that each terminal precursor matched the local ZINC inventory file used during this run. They do not establish present-day purchasability, shipping, purity, or experimental suitability.

## Sources

- AU2008237749B2, gefitinib process and 4-chloroquinazoline/aniline step: https://patents.google.com/patent/AU2008237749B2/en
- WO2013180403A1, gefitinib process; hydroxyquinazoline O-alkylation with 4-(3-chloropropyl)morpholine and DMF: https://patents.google.com/patent/WO2013180403A1/en
- CN111533703B, specific K2CO3/DMF/KI O-alkylation example: https://patents.google.com/patent/CN111533703B/en
- AiZynthFinder configuration and policy/stock model inputs: https://molecularai.github.io/aizynthfinder/

## Decision log

- Adopted the highest-scoring solved AiZynthFinder route (score 0.9940398539; two reactions; all three terminal precursors marked in local ZINC stock).
- Mechanistic assignment for step 1: activated heteroaryl SNAr, based on C4 chloride displacement by aniline on quinazoline. No Buchwald-Hartwig catalyst is present in the route.
- Mechanistic assignment for step 2: phenoxide SN2 on a primary chloropropyl morpholine electrophile (Williamson ether formation).
- No route alternatives were excluded on experimental evidence; this is the top model route, not an experimentally validated synthesis.
