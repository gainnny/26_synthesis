"""Fetch public PubChem identity and MP/BP reference records; not EPI Suite output."""
import json, re, time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "experiment/extra/epi_suite"
OUT.mkdir(parents=True, exist_ok=True)
NAMES = [
    "4-chloro-7-methoxyquinazolin-6-ol", "3-chloro-4-fluoroaniline", "isopropanol",
    "4-(3-chloro-4-fluoroanilino)-7-methoxyquinazolin-6-ol", "4-(3-chloropropyl)morpholine",
    "N,N-dimethylformamide", "potassium carbonate", "tetrabutylammonium iodide", "gefitinib",
]
BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
session = requests.Session(); session.headers["User-Agent"] = "route-physical-property-audit/1.0"

def sections(x, wanted):
    found=[]
    if isinstance(x,dict):
        if x.get("TOCHeading") in wanted: found.append(x)
        for v in x.values(): found.extend(sections(v,wanted))
    elif isinstance(x,list):
        for v in x: found.extend(sections(v,wanted))
    return found

def vals(section):
    result=[]
    for info in section.get("Information",[]):
        value=info.get("Value",{})
        text=" ".join(i.get("String","") for i in value.get("StringWithMarkup",[]))
        if value.get("Number") is not None: text=str(value["Number"])
        if text:
            result.append({"value":text,"reference":info.get("Reference",[]),"url":info.get("URL") or section.get("URL")})
    return result

records=[]
for name in NAMES:
    r={"query":name,"cid":None,"cas_numbers":[],"iupac_name":None,"canonical_smiles":None,"melting_point_records":[],"boiling_point_records":[],"status":"not_found"}
    try:
        q=session.get(f"{BASE}/compound/name/{requests.utils.quote(name,safe='')}/cids/JSON",timeout=30)
        if q.ok:
            cids=q.json().get("IdentifierList",{}).get("CID",[])
            if cids:
                r["cid"]=cids[0]
                prop=session.get(f"{BASE}/compound/cid/{r['cid']}/property/IUPACName,CanonicalSMILES/JSON",timeout=30)
                if prop.ok:
                    p=prop.json()["PropertyTable"]["Properties"][0]
                    r["iupac_name"]=p.get("IUPACName"); r["canonical_smiles"]=p.get("ConnectivitySMILES") or p.get("CanonicalSMILES")
                view=session.get(f"{BASE}_view/data/compound/{r['cid']}/JSON",timeout=60)
                if view.ok:
                    data=view.json()
                    for sec in sections(data,["CAS"]):
                        for v in vals(sec):
                            if re.fullmatch(r"\d{2,7}-\d{2}-\d",v["value"]): r["cas_numbers"].append(v["value"])
                    for sec in sections(data,["Melting Point","Boiling Point"]):
                        target="melting_point_records" if sec.get("TOCHeading")=="Melting Point" else "boiling_point_records"
                        r[target].extend(vals(sec))
                r["cas_numbers"]=list(dict.fromkeys(r["cas_numbers"]))
                r["status"]="found"
        else: r["query_error"]=q.status_code
    except Exception as e: r["error"]=repr(e)
    records.append(r); time.sleep(0.25)
(OUT/"pubchem_property_sources.json").write_text(json.dumps(records,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps([{k:x.get(k) for k in ("query","cid","cas_numbers","iupac_name","canonical_smiles","status")}|{"mp_records":len(x["melting_point_records"]),"bp_records":len(x["boiling_point_records"])} for x in records],indent=2,ensure_ascii=False))
