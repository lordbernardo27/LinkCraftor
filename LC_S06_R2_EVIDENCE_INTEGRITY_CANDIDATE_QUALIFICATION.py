"""Isolated S06 source-span repair. Does not install or certify semantic accuracy."""
import hashlib,json,copy,runpy,sys,zipfile
from datetime import datetime
from pathlib import Path
ROOT=Path.cwd().resolve(); HOME=Path.home()
S06="backend/server/semantic_intelligence/relational_intelligence_v1.py"
OLD="07fdd1470297c39836a7675ffa9a2d733843ba14e38e72483410e9609639ad82"
NEW="d4a2000286af2c72965bfa3ae5072e4e52e6931410f3c80a3be2f99ffea5fe66"
R1="LC_S06_R1_SEMANTIC_CAPABILITY_QUALIFICATION.py"
R1_HASH="f17f69ab0f066e1fcd5a7de90573172713711124c29bc27c2f03b01671d54aa9"
FRESH="S06_R1_SEMANTIC_CAPABILITY_EVIDENCE_20261224_161039_935285.zip"
FRESH_HASH="3e8449d1a618509bfcad2c5c7891619dda6c630324f83bd7e60d6abb869ea2ab"
BASE="S06_CAPABILITY_BASELINE_EVIDENCE_20261224_154812_783666.zip"
BASE_HASH="77de76db9cbbf85ed4058bd41a6f58f403f392ce775e9b756ea20b60e9728926"
R7="LC_S05_R7_PERMANENT_INTEGRATION_CERTIFICATION.py"
R7_HASH="666d8a42a8c33a7bc4acec631f14574b567819d703697ab5c957566bc513acb7"
FIELDS=("article_start_char","article_end_char","canonical_claim_span_sha256")
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def pin(p,h):
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch: "+str(p));return b
PATCH='''
def _s06_span_identity(unit, logical):
    import hashlib
    import json
    claim_id = unit.get("logical_claim_unit_id" if logical else "upstream_logical_claim_unit_id")
    start = unit.get("article_start_char")
    end = unit.get("article_end_char")
    text = unit.get("text")
    _s06_need(isinstance(claim_id, str) and bool(claim_id), "missing claim identity")
    _s06_need(type(start) is int and type(end) is int and isinstance(text, str)
              and 0 <= start < end and end - start == len(text), "invalid canonical claim span")
    identity = [unit.get(k) for k in ("article_id", "section_id", "sentence_id", "statement_evidence_id")]
    _s06_need(all(isinstance(v, str) and v for v in identity), "invalid source identity")
    return hashlib.sha256(json.dumps(identity + [claim_id, start, end, text],
                          ensure_ascii=True, separators=(",", ":")).encode()).hexdigest()


def _s06_validate_spans(result, units, logical):
    id_key = "logical_claim_unit_id" if logical else "relational_claim_unit_id"
    ids = set()
    end = 0
    for unit in units:
        _s06_need(isinstance(unit, Mapping), "invalid claim record")
        witness = _s06_span_identity(unit, logical)
        claim_id = unit.get(id_key)
        _s06_need(isinstance(claim_id, str) and claim_id and claim_id not in ids
                  and unit.get("article_id") == (result.get("article_identity", {}).get("article_id") if result.get("patch") == "4.6.7N" else result.get("article_id"))
                  and unit["article_start_char"] >= end, "claim identity or order mismatch")
        ids.add(claim_id)
        end = unit["article_end_char"]
        if not logical:
            _s06_need(unit.get("canonical_claim_span_sha256") == witness, "claim span witness mismatch")
    if logical or result.get("patch") != "4.6.7N":
        sections = _s06_list(result, "logical_sections" if logical else "relational_sections")
        section_ids = _s06_section_ids(sections)
        _s06_count(result, "section_count", len(section_ids))
        field = "logical_claim_units" if logical else "relational_claim_units"
        copied = []
        for section in sections:
            rows = _s06_list(section, field)
            _s06_count(section, "logical_claim_count" if logical else "relational_claim_unit_count", len(rows))
            _s06_need(all(isinstance(u, Mapping) and u.get("section_id") == section["section_id"]
                          for u in rows), "claim section mismatch")
            copied.extend(rows)
        _s06_need(copied == units, "section and top-level claim inventories differ")

'''
def candidate(data):
    need(sha(data)==OLD,"Wrong S06 source")
    s=data.decode("utf-8").replace("\r\n","\n")
    def change(a,b):
        nonlocal s
        need(s.count(a)==1,"Ambiguous source anchor: "+a[:70]);s=s.replace(a,b,1)
    change("def _s06_logical_inventory(result):",PATCH+"\ndef _s06_logical_inventory(result):")
    change('    units = _s06_list(result, "logical_claim_units")\n    _s06_count(result, "logical_claim_unit_count", len(units))\n    if units:\n        return units','    units = _s06_list(result, "logical_claim_units")\n    _s06_count(result, "logical_claim_unit_count", len(units))\n    if units:\n        _s06_validate_spans(result, units, True)\n        return units')
    change('    if units:\n        return units\n    _s06_need(patch in _S06_STAGE_LISTS','    if units:\n        _s06_validate_spans(result, units, False)\n        return units\n    _s06_need(patch in _S06_STAGE_LISTS')
    change('            "text":\n                logical_unit.get(\n                    "text"\n                ),','            "article_start_char": logical_unit["article_start_char"],\n            "article_end_char": logical_unit["article_end_char"],\n            "canonical_claim_span_sha256": _s06_span_identity(logical_unit, True),\n            "text":\n                logical_unit.get(\n                    "text"\n                ),')
    change("            for variant in variants\n            if normalize(variant)", "            for variant in sorted(variants, key=lambda v: (v == canonical_text, v))\n            if normalize(variant)")
    b=s.replace("\n","\r\n").encode();compile(b,S06,"exec");return b
def strip_fields(v):
    if isinstance(v,list):return [strip_fields(x) for x in v]
    if isinstance(v,dict):return {k:strip_fields(x) for k,x in v.items() if not ("relational_claim_unit_id" in v and "upstream_logical_claim_unit_id" in v and k in FIELDS)}
    return v
def stable_audit(v):
    if isinstance(v,list):return [stable_audit(x) for x in v]
    if isinstance(v,dict):return {k:(x.casefold() if k=="matched_surface_form" and isinstance(x,str) else stable_audit(x)) for k,x in v.items()}
    return v
def check_spans(logical,result,body=None):
    original=logical["logical_claim_units"]; units=result["relational_claim_units"]
    need(len(original)==len(units),"claim count changed")
    for l,u in zip(original,units):
        need(l["logical_claim_unit_id"]==u["upstream_logical_claim_unit_id"] and all(u[k]==l[k] for k in ("text","article_start_char","article_end_char")),"source span changed")
        if body is not None:need(body[u["article_start_char"]:u["article_end_char"]]==u["text"],"canonical body mismatch")
    return len(units)
def members(z,status,count):
    r=json.loads(z.read("report.json"));h=r["fixture_evidence_hashes"]
    need(r["status"]==status and r["protected_inputs_preserved"] is True and len(h)==count and len(z.namelist())==count+1 and set(z.namelist())==set(h)|{"report.json"} and z.testzip() is None,"Invalid evidence inventory")
    for n,d in h.items():need(sha(z.read(n))==d,"Evidence member mismatch: "+n)
    return r
def qualify(original,proposed,base,fresh,h4,h1,s07,archive=None):
    old=h4["load"](original);new=h4["load"](proposed)
    cases=[]; controls=[]; sample=None; total=0
    for z,status,count in ((base,"S06_CAPABILITY_BASELINE_RECORDED",64),(fresh,"S06_R1_SEMANTIC_CAPABILITY_BASELINE_RECORDED",60)):
        r=members(z,status,count)
        for name in r["fixture_evidence_hashes"]:
            x=json.loads(z.read(name));l=x["logical"];e=x["entity"];before=enc([l,e])
            previous=h4["pipeline"](old,l,e);current=h4["pipeline"](new,l,e)
            need(enc(stable_audit(previous[-1]))==enc(stable_audit(x["output"])),"Baseline replay mismatch: "+name)
            if "relational_stages" in x:need(enc(stable_audit(previous))==enc(stable_audit(x["relational_stages"])),"Stage replay mismatch")
            need(enc(stable_audit(strip_fields(current)))==enc(stable_audit(previous)),"Unexpected semantic or structural change: "+name)
            for stage in current:
                if "relational_claim_units" in stage:check_spans(l,stage,x.get("body"))
            c=check_spans(l,current[-1],x.get("body"));total+=c
            need(h1["intake"](s07,current[-1])["accepted"],"S07 handoff failed: "+name)
            need(enc([l,e])==before,"Upstream mutation")
            row={"case":name,"claims":c,"output_sha256":sha(enc(current[-1])),"s07_accepted":True,"surface_case_only_delta":enc(strip_fields(current[-1]))!=enc(x["output"])}
            cases.append(row)
            if archive:archive.writestr("outputs/"+name,enc(current[-1]))
            if sample is None and c:sample=(l,e,current)
            print(f"PASS | {name} | spans={c} | S07=True",flush=True)
    l,e,stages=sample
    def reject(label,fn,obj):
        try:fn(obj)
        except new["RelationalIntelligenceError"]:controls.append(label);print("CONTROL | "+label+" | REJECTED")
        else:raise RuntimeError("Accepted invalid control: "+label)
    intake=new[h4["STAGES"][0]]
    for field,value in (("article_start_char",None),("article_start_char",True),("article_start_char",-1),("article_end_char",0),("article_end_char",1.5)):
        x=copy.deepcopy(l);x["logical_claim_units"][0][field]=value
        reject("logical_"+field+"_"+str(value),intake,x)
    x=copy.deepcopy(l);u=x["logical_claim_units"][0];u["article_start_char"]+=1;u["article_end_char"]+=1
    reject("logical_shifted_top_level_span",intake,x)
    x=copy.deepcopy(l);x["logical_sections"][0]["logical_claim_units"]=[]
    reject("logical_section_divergence",intake,x)
    for i,stage in enumerate(stages[:-1]):
        if "relational_claim_units" not in stage:continue
        fn=new[h4["STAGES"][i+1]]
        if i==3:
            fn=lambda obj: new[h4["STAGES"][4]](obj,e)
        x=copy.deepcopy(stage);u=x["relational_claim_units"][0];u["article_start_char"]+=1;u["article_end_char"]+=1
        reject("shifted_span_"+stage["patch"],fn,x)
        x=copy.deepcopy(stage);x["relational_claim_units"][0].pop("canonical_claim_span_sha256")
        reject("missing_witness_"+stage["patch"],fn,x)
    return cases,controls,total
def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter and -B required")
    fixed={ROOT/R1:R1_HASH,ROOT/R7:R7_HASH,ROOT/S06:OLD,HOME/BASE:BASE_HASH,HOME/FRESH:FRESH_HASH}
    def verify_fixed():
        for p,h in fixed.items():pin(p,h)
    verify_fixed();h1=runpy.run_path(str(ROOT/R1));h7=runpy.run_path(str(ROOT/R7))
    sources,verify,h6,h4=h7["prepare"](True)
    fixed[ROOT/h1["S07"]]=h1["S07_HASH"];fixed[HOME/h1["R7"]]=h1["R7_HASH"];verify_fixed()
    authority=json.loads(pin(HOME/h1["R7"],h1["R7_HASH"]))
    need(authority["status"]=="S05_PERMANENT_INTEGRATION_CERTIFICATION_PASSED" and sources==authority["installed_fingerprints"] and authority["protected_inputs_preserved"] is True,"Installed source authority")
    original=pin(ROOT/S06,OLD);proposed=candidate(original);need(sha(proposed)==NEW,"Candidate fingerprint mismatch")
    s07=runpy.run_path(str(ROOT/h1["S07"]))
    path=HOME/("S06_R2_EVIDENCE_INTEGRITY_CANDIDATE_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".zip")
    with zipfile.ZipFile(HOME/BASE) as b,zipfile.ZipFile(HOME/FRESH) as f,zipfile.ZipFile(path,"x",compression=zipfile.ZIP_DEFLATED) as z:
        need(json.loads(b.read("report.json"))["installed_fingerprints"]==sources,"Baseline source authority")
        r,controls,total=qualify(original,proposed,b,f,h4,h1,s07,z)
        need(len(r)==124 and total==467 and len(controls)==31,"Incomplete coverage")
        verify();verify_fixed()
        z.writestr("candidate.py",proposed)
        z.writestr("report.json",enc({"status":"S06_R2_EVIDENCE_INTEGRITY_CANDIDATE_PASSED","candidate_sha256":NEW,"original_sha256":OLD,"cases":r,"controls":controls,"claim_spans":total,"semantic_certification_granted":False,"protected_inputs_preserved":True,"application_patches":0,"production_activation":"NO-GO"}))
    with zipfile.ZipFile(path) as z:
        need(z.testzip() is None and sha(z.read("candidate.py"))==NEW and len(z.namelist())==126,"Archive readback")
        for row in r:need(sha(z.read("outputs/"+row["case"]))==row["output_sha256"],"Output readback mismatch")
    print("STATUS: S06_R2_EVIDENCE_INTEGRITY_CANDIDATE_PASSED")
    print(f"REPLAY: {len(r)}/124 | CLAIM SPANS: {total}/467 | CONTROLS: {len(controls)}/{len(controls)} | S07: 124/124")
    print("SEMANTIC CORRECTION: PENDING | APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    print("EVIDENCE:",path);print("EVIDENCE SHA256:",sha(path.read_bytes()))
if __name__=="__main__":main()
