"""Build a traceable condition table from untouched model raw outputs."""
import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"
OUT = ROOT / "condition_analysis.csv"

DECISIONS = {
    ("Parrot", "step1", 1): ("Adopted", "Highest-ranked; isopropanol is a plausible medium for activated quinazoline SNAr and is supported by a close gefitinib patent precedent. The cited SNAr example used the C6 acetate analogue and 88 C, so substrate/temperature transfer remains provisional."),
    ("Parrot", "step1", 2): ("Rejected", "Ethanol is protic and may compete as a nucleophile under heating; this is a lower-ranked alternative and no exact-substrate precedent was identified. Not a strong-base/protic-solvent quench."),
    ("Parrot", "step1", 3): ("Rejected", "The extra agent is the standalone atom SMILES Cl, not a well-defined conventional catalyst/base for this SNAr; its chemical role is ambiguous and it may introduce an uncontrolled halogen source."),
    ("Parrot", "step2", 1): ("Adopted", "DMF/K2CO3 is a direct, experimentally documented Williamson O-alkylation combination for this gefitinib intermediate and alkyl chloride."),
    ("Parrot", "step2", 2): ("Rejected", "The extra standalone Cl agent has no credible role as an additive and is chemically undefined in this context; DMF/K2CO3 alone is the supported combination."),
    ("Parrot", "step2", 3): ("Rejected", "CH2Cl2 is an unnecessary second volatile chlorinated solvent with DMF; it is not a direct quench, but complicates solvent control and has no need or precedent here. Parrot does not predict temperature."),
    ("ASKCOS v2 FP", "step1", 1): ("Adopted", "Highest-ranked; isopropanol is chemically plausible for addition-elimination at activated C4. Close gefitinib precedent uses isopropanol, but a C6 acetate analogue at 88 C; model estimate is much lower and should be treated as a screening temperature."),
    ("ASKCOS v2 FP", "step1", 2): ("Rejected", "The extra agent SMILES Cl is a standalone chlorine atom, not a chemically justified catalyst/base; role is ambiguous and may be an uncontrolled halogen source."),
    ("ASKCOS v2 FP", "step1", 3): ("Rejected", "Isopropanol plus diethyl ether is an unnecessary mixed-solvent pair; ether is highly volatile at the predicted temperature and would complicate solvent composition/reflux."),
    ("ASKCOS v2 FP", "step2", 1): ("Adopted", "DMF/K2CO3 with tetrabutylammonium iodide is chemically plausible: carbonate forms phenoxide and iodide can promote alkyl-halide SN2. The 87 C prediction is near documented 80-85 C process conditions."),
    ("ASKCOS v2 FP", "step2", 2): ("Rejected", "The prediction combines DMF and a very large water amount with carbonate for an SN2 etherification. Water suppresses effective phenoxide formation and can promote hydrolysis/solvolysis of the alkyl chloride; this is a poor solvent mixture."),
    ("ASKCOS v2 FP", "step2", 3): ("Adopted", "DMF/K2CO3 is the direct experimentally documented Williamson combination for this intermediate and alkyl chloride; no extra additive is required."),
}


def named(smiles):
    return {
        "CC(C)O": "2-propanol (isopropanol)",
        "CCO": "ethanol",
        "CCOCC": "diethyl ether",
        "CN(C)C=O": "N,N-dimethylformamide (DMF)",
        "O=C(O[K])O[K]": "potassium carbonate (K2CO3)",
        "O=C([O-])[O-].[K+].[K+]": "potassium carbonate (K2CO3)",
        "CCCC[N+](CCCC)(CCCC)CCCC.[I-]": "tetrabutylammonium iodide (TBAI)",
        "Cl": "standalone chlorine atom SMILES (ambiguous agent)",
        "ClCCl": "dichloromethane (CH2Cl2)",
        "O": "water",
    }.get(smiles or "", "")


def decision(model, step, rank):
    return DECISIONS[(model, step, rank)]


rows = []
with (RAW / "askcos_raw.json").open(encoding="utf-8-sig") as f:
    askcos = json.load(f)
for reaction in askcos:
    step = reaction["unique_reaction_id"]
    for rank, candidate in enumerate(reaction["response"], 1):
        raw_agents = candidate["agents"]
        reactants = [a for a in raw_agents if a.get("role") == "REACTANT"]
        context_agents = [a for a in raw_agents if a.get("role") != "REACTANT"]
        smiles = [a["smi_or_name"] for a in context_agents]
        solvents = [s for s in smiles if s in {"CC(C)O", "CCOCC", "CN(C)C=O", "O"}]
        bases = [s for s in smiles if s == "O=C(O[K])O[K]"]
        additives = [s for s in smiles if s not in solvents + bases]
        catalysts = [s for s in additives if s == "CCCC[N+](CCCC)(CCCC)CCCC.[I-]"]
        other_reagents = [s for s in additives if s not in catalysts]
        temp_k = candidate["temperature"]
        status, reason = decision("ASKCOS v2 FP", step, rank)
        rows.append({
            "model": "ASKCOS v2 FP", "step": step, "rank": rank,
            "reaction_smiles": reaction["request"]["smiles"],
            "raw_reaction_smiles_field": reaction["request"]["smiles"],
            "catalyst_smiles": ";".join(catalysts),
            "catalyst_names": ";".join(named(s) for s in catalysts),
            "solvent1_smiles": solvents[0] if solvents else "",
            "solvent1_name": named(solvents[0]) if solvents else "",
            "solvent2_smiles": solvents[1] if len(solvents) > 1 else "",
            "solvent2_name": named(solvents[1]) if len(solvents) > 1 else "",
            "reagent1_smiles": ";".join(bases + other_reagents),
            "reagent1_names": ";".join(named(s) for s in bases + other_reagents),
            "reagent2_smiles": "", "reagent2_names": "",
            "score": candidate["score"],
            "score_definition": "ASKCOS reagent score: product of predicted reagent probabilities; interpret within ASKCOS only.",
            "temperature_K": temp_k,
            "temperature_C": temp_k - 273.15,
            "temperature_status": "Predicted by ASKCOS v2; Celsius is calculated as K - 273.15.",
            "raw_agents_json": json.dumps(raw_agents, ensure_ascii=False, separators=(",", ":")),
            "adoption": status, "chemistry_review": reason,
            "evidence": "CA2851151C: isopropanol SNAr analogue (C6 acetate substrate) at 88 C; US9617227B2 / WO2013180403A1: gefitinib O-alkylation in DMF/K2CO3 at 80-85 C.",
        })

with (RAW / "parrot_raw.csv").open(encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    last_rxn_smiles = ""
    for raw in reader:
        rank = int(raw["top-k"].replace("top-", ""))
        if raw["rxn_smiles"]:
            last_rxn_smiles = raw["rxn_smiles"]
        step = "step1" if "COc1cc2ncnc(Cl)c2cc1O.Nc1ccc(F)c(Cl)c1>>" in (raw["rxn_smiles"] or "") else None
        if raw["rxn_smiles"] and ".ClCCCN1CCOCC1>>" in raw["rxn_smiles"]:
            step = "step2"
        # The CSV format stores rxn_smiles only on each beam group's first row.
        if step is None:
            step = rows[-1]["step"] if rows and rows[-1]["model"] == "Parrot" else None
            # Groups are ordered step1 then step2, three rows each.
            parrot_count = sum(r["model"] == "Parrot" for r in rows)
            step = "step1" if parrot_count < 3 else "step2"
        status, reason = decision("Parrot", step, rank)
        rows.append({
            "model": "Parrot", "step": step, "rank": rank,
            "reaction_smiles": last_rxn_smiles,
            "raw_reaction_smiles_field": raw["rxn_smiles"],
            "catalyst_smiles": raw["catalyst1"], "catalyst_names": named(raw["catalyst1"]),
            "solvent1_smiles": raw["solvent1"], "solvent1_name": named(raw["solvent1"]),
            "solvent2_smiles": raw["solvent2"], "solvent2_name": named(raw["solvent2"]),
            "reagent1_smiles": raw["reagent1"], "reagent1_names": named(raw["reagent1"]),
            "reagent2_smiles": raw["reagent2"], "reagent2_names": named(raw["reagent2"]),
            "score": raw["scores"],
            "score_definition": "Parrot beam-search ranking score; higher (less negative) ranks first within Parrot. Not comparable to ASKCOS score.",
            "temperature_K": "", "temperature_C": "",
            "temperature_status": "Not predicted: public USPTO Parrot configuration has use_temperature=false.",
            "raw_agents_json": "",
            "adoption": status, "chemistry_review": reason,
            "evidence": "CA2851151C: close isopropanol SNAr analogue; US9617227B2 / WO2013180403A1: direct DMF/K2CO3 O-alkylation precedent.",
        })

fields = list(rows[0])
with OUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)

# Verify every extracted model value against its preserved raw file.
with OUT.open(encoding="utf-8-sig", newline="") as f:
    audit_rows = list(csv.DictReader(f))
assert len(audit_rows) == 12, len(audit_rows)
for model in ("ASKCOS v2 FP", "Parrot"):
    for step in ("step1", "step2"):
        assert sum(r["model"] == model and r["step"] == step for r in audit_rows) == 3

askcos_by_step = {r["unique_reaction_id"]: r for r in askcos}
for row in audit_rows:
    rank = int(row["rank"])
    if row["model"] == "ASKCOS v2 FP":
        raw = askcos_by_step[row["step"]]["response"][rank - 1]
        assert row["reaction_smiles"] == askcos_by_step[row["step"]]["request"]["smiles"]
        assert float(row["score"]) == raw["score"]
        assert float(row["temperature_K"]) == raw["temperature"]
        assert float(row["temperature_C"]) == raw["temperature"] - 273.15
        assert json.loads(row["raw_agents_json"]) == raw["agents"]
    else:
        with (RAW / "parrot_raw.csv").open(encoding="utf-8-sig", newline="") as f:
            raw_rows = list(csv.DictReader(f))
        group_offset = 0 if row["step"] == "step1" else 3
        raw = raw_rows[group_offset + rank - 1]
        for analysis_key, raw_key in {
            "raw_reaction_smiles_field": "rxn_smiles", "catalyst_smiles": "catalyst1",
            "solvent1_smiles": "solvent1", "solvent2_smiles": "solvent2",
            "reagent1_smiles": "reagent1", "reagent2_smiles": "reagent2",
            "score": "scores",
        }.items():
            assert row[analysis_key] == raw[raw_key], (analysis_key, row[analysis_key], raw[raw_key])
print(f"Wrote and audited {len(audit_rows)} rows; all model values match raw outputs.")
