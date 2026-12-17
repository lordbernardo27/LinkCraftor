import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
ROOT = Path.cwd().resolve()
OLD = HOME / 'LC_F7_4C1_R6_RUNNER.py'
NEW = HOME / 'LC_F7_4C1_R6_1_RUNNER.py'
REPORT = HOME / 'F7_4C1_R6_COMPLETE_CANDIDATE_20261216_225504_896218.json'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def need(ok, label):
    if not ok:
        raise RuntimeError(label)
    print('PASS |', label, flush=True)

need((ROOT / 'backend').is_dir() and Path(sys.prefix).resolve() == (ROOT / '.venv').resolve(), 'Project and virtual environment exact')
need(sha(OLD) == 'd2b8d9836e88bbffbb1542b34552bb64c937d082f088f747085003c7e7212c7f', 'R6 runner exact')
need(sha(REPORT) == '9813b2ec118ff6d92cfde8de8ff04a581c17b8a25b47584a1a3a39b5616fb806', 'R6 report exact')
report = json.loads(REPORT.read_text(encoding='utf-8-sig'))
need(report['status'] == 'F7_4C1_R6_SEMANTIC_REVIEW_REQUIRED' and report['successful_assertions'] == 167 and report['failed_assertions'] == 0 and not report['errors'] and report['statistics']['semantic_passes'] == 24 and len(report['results']) == 28 and len(report['preservation']) == 8 and all(report['preservation'].values()), 'R6 execution accepted; semantic gate remains open')
source = OLD.read_text(encoding='utf-8')

def replace(old, new):
    global source
    need(source.count(old) == 1, 'Unique source anchor: ' + old.splitlines()[0][:90])
    source = source.replace(old, new, 1)

helper = '''
def resolve_r61(ranked, original, units, sufficiency):
    """Resolve local duplicate identities without discarding source evidence."""
    diagnostics = {"equivalent_identity_groups": [], "body_eligibility_recoveries": [], "abstention_reason": None}
    def locations(row):
        return {(e["unit_id"], e["start_char"], e["end_char"]) for e in row["evidence"]}
    for named in ranked:
        if not named["concept_identity"].startswith("NAMED:") or not named["eligible"]:
            continue
        for textual in ranked:
            if textual["concept_identity"] != "TEXT:" + named["normalized_term"] or not textual["eligible"]:
                continue
            # Exact local co-reference only: equal normalized identity AND equal source spans.
            if not locations(named) or locations(named) != locations(textual):
                continue
            diagnostics["equivalent_identity_groups"].append({
                "representative": named["concept_identity"], "alternate": textual["concept_identity"],
                "shared_span_count": len(locations(named)), "named_original_score": named["score"],
                "text_original_score": textual["score"]})
            if textual["score"] > named["score"]:
                named["score"] = textual["score"]
                named["score_breakdown"] = copy.deepcopy(textual["score_breakdown"])
            named["anchor_prominence"] = max(named["anchor_prominence"], textual["anchor_prominence"])
            textual["eligible"] = False
            textual["selection_status"] = "EQUIVALENT_LOCAL_REPRESENTATION"
    # Recover a recurring specific body subject only when no eligible title/heading subject exists.
    informative = {e["unit_id"] for e in sufficiency["informative_sentences"]}
    if sufficiency["status"] == "SUBSTANTIVE_CONTENT_AVAILABLE" and not any(
        r["eligible"] and (r["anchor_supported"] or r["score_breakdown"]["heading_support"] > 0) for r in ranked):
        for row in ranked:
            if row["eligible"] or row["token_count"] < 2 or row["anchor_supported"]:
                continue
            subjects = {e["unit_id"] for e in row["evidence"] if e["region"] == "BODY" and e.get("syntactic_role") in {"nsubj", "nsubjpass", "csubj", "csubjpass"} and e["unit_id"] in row["substantive_body_units"]} & informative
            if len(subjects) >= 2 and len(subjects)*2 >= len(informative) and row["body_partition_coverage"] >= 2:
                row["eligible"] = True
                row["selection_status"] = "ELIGIBLE_BODY_SUBJECT_RECOVERY"
                diagnostics["body_eligibility_recoveries"].append({"identity": row["concept_identity"], "subject_units": sorted(subjects)})
    ranked.sort(key=lambda r: (-r["score"], -r["token_count"], r["normalized_term"]))
    # Narrow abstention: repeated identical title labels, no informative prose.
    title = next((normalize(u["text"]) for u in units if u["region"] == "TITLE"), "")
    body = [normalize(u["text"]) for u in units if u["region"] == "BODY" and u["text"].strip()]
    if (sufficiency["status"] == "INSUFFICIENT_CONTENT_REVIEW" and not informative and title and len(body) >= 2 and all(x == title for x in body)):
        diagnostics["abstention_reason"] = "REPEATED_TITLE_LABELS_WITHOUT_PROSE"
        for row in ranked:
            if row["eligible"]:
                row["eligible"] = False
                row["selection_status"] = "CONTENT_EVIDENCE_INSUFFICIENT"
        return [], "INSUFFICIENT_EVIDENCE", diagnostics
    selected, decision = select(ranked, original)
    return selected, decision, diagnostics

'''
replace('\ntry:\n\n    print("\\nR6 - EXACT QUALIFICATION PREFLIGHT")', '\n'+helper+'\ntry:\n\n    print("\\nR6.1 - EXACT QUALIFICATION PREFLIGHT")')
replace('        selected, decision = select(\n            ranked,\n            original\n        )', '        selected, decision, correction_diagnostics = resolve_r61(\n            ranked, original, units, sufficiency\n        )')
replace('                not added\n                and sufficiency["status"]\n                    == "INSUFFICIENT_CONTENT_REVIEW"', '                not added\n                and not concepts\n                and sufficiency["status"]\n                    == "INSUFFICIENT_CONTENT_REVIEW"')
replace('            "ranked_candidates":\n                compact(ranked),', '            "ranked_candidates":\n                compact(ranked),\n\n            "r61_correction_diagnostics": correction_diagnostics,')
# Preserve the prior report in the original runner's preservation map.
replace('files = {', 'files = {\n    "r6": (\n        "F7_4C1_R6_COMPLETE_CANDIDATE_20261216_225504_896218.json",\n        "9813b2ec118ff6d92cfde8de8ff04a581c17b8a25b47584a1a3a39b5616fb806"\n    ),')
source = source.replace('F7_4C1_R6_COMPLETE_CANDIDATE_" + stamp', 'F7_4C1_R6_1_COMPLETE_CANDIDATE_" + stamp')
for suffix in ('COMPLETE_DEVELOPMENT_GATE_PASSED','SEMANTIC_REVIEW_REQUIRED','EXECUTION_REVIEW_REQUIRED'):
    replace('F7_4C1_R6_'+suffix, 'F7_4C1_R6_1_'+suffix)
# Add regression gate against previously successful R6 results, except the corrected false-positive label test.
replace('        row = {\n            "name": name,', '''        prior_r6 = next(x for x in evidence["r6"]["results"] if x["name"] == name)
        if prior_r6["semantic_control_passed"] is True and name != "REPEATED_LABELS_ONLY":
            semantic_pass = bool(semantic_pass and concepts == prior_r6["primary_concepts"] and selected_identities == prior_r6["selected_concept_identities"])

        row = {
            "name": name,''')
compile(source, str(NEW), 'exec')
# Independently exercise the new function without model initialization.
tree=ast.parse(source)
node=next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name=='resolve_r61')
import copy
ns={'copy':copy,'normalize':lambda x:' '.join(x.casefold().split()), 'select':lambda rows,original:([next(r for r in rows if r['eligible'])], 'PROVISIONAL_TOPIC')}
exec(compile(ast.Module(body=[node],type_ignores=[]),'<r61-preflight>','exec'),ns)
f=ns['resolve_r61']
e=[{'unit_id':'TITLE','start_char':0,'end_char':4}]
a={'concept_identity':'TEXT:name','normalized_term':'name','eligible':True,'evidence':e,'score':20,'score_breakdown':{'heading_support':0},'anchor_prominence':1,'anchor_supported':True,'token_count':1}
b={**a,'concept_identity':'NAMED:name','score':13,'anchor_prominence':0}
suff={'status':'SUBSTANTIVE_CONTENT_AVAILABLE','informative_sentences':[]}
selected,_,diag=f([copy.deepcopy(a),copy.deepcopy(b)],None,[],suff)
need(selected[0]['concept_identity']=='NAMED:name' and selected[0]['score']==20 and len(diag['equivalent_identity_groups'])==1,'Local identical-span representation preflight')
b2={**b,'evidence':[{'unit_id':'TITLE','start_char':1,'end_char':5}]}
selected,_,diag=f([copy.deepcopy(a),copy.deepcopy(b2)],None,[],suff)
need(selected[0]['concept_identity']=='TEXT:name' and not diag['equivalent_identity_groups'],'Different source spans cannot merge')
units=[{'region':'TITLE','text':'Name'},{'region':'BODY','text':'Name'},{'region':'BODY','text':'Name'}]
selected,_,diag=f([copy.deepcopy(a)],None,units,{'status':'INSUFFICIENT_CONTENT_REVIEW','informative_sentences':[]})
need(not selected and diag['abstention_reason'],'Repeated labels abstention preflight')
# Refuse overwrite of a different saved runner.
if NEW.exists():
    need(NEW.read_bytes()==source.encode('utf-8'),'Existing R6.1 runner exact')
else:
    NEW.write_bytes(source.encode('utf-8'))
need(NEW.read_bytes()==source.encode('utf-8'),'Corrected runner compiled and saved')
print('RUNNER:',NEW,'SHA256:',sha(NEW),flush=True)
print('APPLICATION SOURCE PATCHES: NONE',flush=True)
sys.exit(subprocess.call([sys.executable,'-B','-u',str(NEW)],cwd=ROOT))
