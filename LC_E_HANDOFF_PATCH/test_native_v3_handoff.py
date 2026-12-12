import hashlib,json,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from backend.server.website_unified_content import certified_wuc_input as w

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,obj):
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(obj,sort_keys=True)+'\n',encoding='utf8')
def make(base,run='run_1'):
 ws='ws_fixture'
 data=base/'backend'/'server'/'data'; w.PROJECT_ROOT=base;w.DATA_ROOT=data
 ar=data/'udare_store'/ws/'articles'/'one.html'; ar.parent.mkdir(parents=True,exist_ok=True);ar.write_text('<html><h1>Article</h1><p>Test content.</p></html>',encoding='utf8')
 mr=data/'udare_store'/ws/'metadata'/'one.json'; write(mr,{'title':'Article'})
 r=data/'article_validation_evidence'/ws/'runs'/run;r.mkdir(parents=True,exist_ok=True)
 paths={name:r/f for name,f in dict(pass_manifest='article_validation_pass_manifest.jsonl',failure_manifest='article_validation_failure_manifest.jsonl',execution_ledger='article_validation_execution_ledger.json',report='article_validation_report.json',certificate='article_validation_certificate.json').items()}
 row={'workspace_id':ws,'source_record_id':'one','article_validation_status':'PASS','eligible_for_wuc':True,'article_reference':str(ar),'metadata_reference':str(mr),'article_sha256':digest(ar),'metadata_sha256':digest(mr),'title':'Article','source_url':'https://example.com/article'}
 paths['pass_manifest'].write_text(json.dumps(row)+'\n',encoding='utf8')
 paths['failure_manifest'].write_text('',encoding='utf8')
 write(paths['execution_ledger'],{'workspace_id':ws,'run_id':run})
 report={'artifact_type':'article_validation_report','workspace_id':ws,'run_id':run,'pass_count':1,'fail_count':0,'processed_count':1,'eligible_for_wuc_count':1,'verification_only':False}
 write(paths['report'],report)
 core={name:digest(paths[name]) for name in ('pass_manifest','failure_manifest','execution_ledger','report')}
 core_digest=hashlib.sha256(json.dumps(core,sort_keys=True).encode()).hexdigest()
 cid='article_validation_certificate_'+hashlib.sha256(f'{ws}|{run}|{core_digest}'.encode()).hexdigest()[:24]
 cert={'artifact_type':'article_validation_certificate','workspace_id':ws,'run_id':run,'certification_status':'CERTIFIED','certification_outcome':'COMPLETE','qualification':'ALL_CERTIFIED_ACTIVE_INPUTS_ACCOUNTED','integrity_certificate_id':'int_1','certified_active_input_count':1,'processed_count':1,'pass_count':1,'fail_count':0,'eligible_for_wuc_count':1,'core_evidence_sha256':core_digest,'certificate_id':cid}
 write(paths['certificate'],cert)
 arts={name:{'path':str(path),'sha256':digest(path)} for name,path in paths.items()}
 write(r/'article_validation_evidence_manifest.json',{'artifact_type':'article_validation_evidence_manifest','workspace_id':ws,'run_id':run,'verification_only':False,'artifacts':arts,'evidence_root_sha256':hashlib.sha256(json.dumps(arts,sort_keys=True).encode()).hexdigest()})
 return paths,ar,mr,r

def rejected(action):
 try:action()
 except w.CertifiedWucInputError as e: return str(e)
 return None

with tempfile.TemporaryDirectory() as td:
 base=Path(td);paths,ar,mr,r=make(base)
 contract=w.load_article_validation_pass_contract_v1('ws_fixture')
 assert contract['pass_count']==1 and contract['descriptors'][0]['article_validation_certificate_id']
 print('PASS genuine format verified from native artifacts')
 ar.write_text('tampered');assert rejected(lambda:w.load_article_validation_pass_contract_v1('ws_fixture'))
 print('PASS tampered UDARE article rejected')
 # recreate after tamper
 paths,ar,mr,r=make(base)
 mr.write_text('tampered');assert rejected(lambda:w.load_article_validation_pass_contract_v1('ws_fixture'))
 print('PASS tampered metadata rejected')
 paths,ar,mr,r=make(base)
 cert=json.loads(paths['certificate'].read_text());cert['certificate_id']='fake';write(paths['certificate'],cert)
 assert rejected(lambda:w.load_article_validation_pass_contract_v1('ws_fixture'))
 print('PASS fake certificate ID rejected')
 paths,ar,mr,r=make(base)
 report=json.loads(paths['report'].read_text());report['fail_count']=1;write(paths['report'],report)
 assert rejected(lambda:w.load_article_validation_pass_contract_v1('ws_fixture'))
 print('PASS altered population report rejected')
 paths,ar,mr,r=make(base)
 make(base,run='run_2')
 assert rejected(lambda:w.load_article_validation_pass_contract_v1('ws_fixture'))
 print('PASS multiple candidate runs rejected')
 print('6 isolated regression checks PASS')
