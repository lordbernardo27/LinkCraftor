from pathlib import Path
from collections import Counter
from collections.abc import Mapping, Iterable
from copy import deepcopy
from types import SimpleNamespace
from typing import Any, Optional, Dict, Callable
from functools import wraps
from threading import RLock, local
import __future__, ast, builtins, hashlib, json, os, shutil, sys, tempfile, textwrap, time

ROOT = Path.cwd()
SERVER = ROOT / 'backend/server'
RUNTIME = SERVER / 'runtime'
STORE = SERVER / 'orchestration/job_store.py'
SERVICE = SERVER / 'orchestration/service.py'
BRIDGE = RUNTIME / 'canonical_job_lifecycle_bridge_v1.py'
WORKER = RUNTIME / 'universal_runtime_worker_v1.py'
EXECUTOR = RUNTIME / 'universal_runtime_registration.py'
KNOWLEDGE = SERVER / 'pipelines/connect_domain/website_knowledge_pipeline/runtime_registration.py'
REGISTRY = SERVER / 'data/runtime/universal_runtime_registration/runtime_registration_registry.json'
TARGETS = (STORE, SERVICE, BRIDGE, WORKER, EXECUTOR)
RESULTS = []

def heading(title):
    print('\n' + '=' * 75 + '\n' + title + '\n' + '=' * 75)
def require(condition, message):
    if not condition: raise AssertionError(message)
def check(name, operation):
    try:
        detail = operation()
        RESULTS.append((name, 'PASS'))
        print(f'[PASS] {name}: {detail or "Verified"}')
    except Exception as exc:
        RESULTS.append((name, 'FAIL'))
        print(f'[FAIL] {name}: {type(exc).__name__}: {exc}')
def sha(data): return hashlib.sha256(data).hexdigest()
def fingerprint(value):
    return sha(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode('utf-8'))
def replace_once(source, old, new):
    require(source.count(old) == 1, 'Unexpected source anchor: ' + old[:100])
    return source.replace(old, new, 1)
def function(source, name):
    found = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == name]
    require(len(found) == 1, 'Unexpected function: ' + name)
    return found[0]
def modify(source, name, transform):
    n = function(source, name)
    lines = source.splitlines(keepends=True)
    return ''.join(lines[:n.lineno-1]) + transform(''.join(lines[n.lineno-1:n.end_lineno])) + ''.join(lines[n.end_lineno:])
def extract(source, names, namespace):
    nodes = [function(source, name) for name in names]
    exec(compile(ast.Module(body=nodes, type_ignores=[]), '<isolated_candidate>', 'exec', flags=__future__.annotations.compiler_flag), namespace)
def rejected(operation, errors, message=None):
    try: operation()
    except errors as exc:
        if message: require(message in str(exc), str(exc))
        return str(exc)
    raise AssertionError('Invalid operation accepted')

def patch_status(body):
    for marker in ('TERMINAL_STATE_SAFETY_V1','UDARE_CANONICAL_STORE_RUNNING_GUARD'):
        require(marker in body, 'Missing guard: ' + marker)
    return replace_once(body, '    job.status = new_status\n', '    # LC_SINGLE_SAVE_COMPLETION_V1\n    if new_status == JOB_STATUS_COMPLETED:\n        job.progress_percent = 100.0\n\n    job.status = new_status\n')

def patch_completion(body):
    start = body.index('    # FIX:')
    end = body.index('    return update_job_status(', start)
    require('update_job_progress(job_id, 100.0)' in body[start:end], 'Unexpected completion body')
    return body[:start] + '    # LC_IDEMPOTENT_SERVICE_COMPLETION_V1\n    # Canonical status persistence owns completion progress.\n' + body[end:]

BUILDER = 'build_registered_completion_metadata_v1'
def patch_bridge(body):
    anchor = '    return orchestration.mark_job_completed(\n'
    require(body.count(anchor) == 1, 'Unexpected completion bridge')
    logic, _ = body.split(anchor, 1)
    builder = replace_once(logic, 'def complete_registered_job_v1(', 'def ' + BUILDER + '(')
    signature = body.split('    job_id = _require_running_job(job)\n',1)[0]
    require(signature != body, 'Missing identity guard')
    return builder + '    return job_id, metadata\n\n\n' + signature + '''    job_id, metadata = build_registered_completion_metadata_v1(
        job, site_sources_result=site_sources_result,
    )
    return orchestration.mark_job_completed(job_id=job_id, metadata=metadata)
'''

CONTINUE = '_lc_continue_website_knowledge_after_completion_v1'
def patch_executor(body):
    matches = [n for n in ast.walk(ast.parse(body)) if isinstance(n, ast.If) and ast.unparse(n.test)=="job_type == 'site_sources_stage'" and any(isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id=='continue_website_knowledge_from_completed_job_v1' for c in ast.walk(n))]
    require(len(matches)==1, 'Continuation block not unique')
    n=matches[0]; lines=body.splitlines(keepends=True)
    block=''.join(lines[n.lineno:n.end_lineno])
    helper='def '+CONTINUE+'(*, job_id, workspace_id, execution_result):\n'+textwrap.indent(textwrap.dedent(block),'    ')+'\n\n'
    replacement='    if job_type == "site_sources_stage":\n        '+CONTINUE+'(job_id=job_id, workspace_id=workspace_id, execution_result=execution_result)\n'
    return helper+''.join(lines[:n.lineno-1])+replacement+''.join(lines[n.end_lineno:])

def patch_worker(body):
    # Scope source edits to the success finalization call, not failure metadata.
    parsed=ast.parse(body)
    def calls(tree, name):
        return [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id==name]
    def protected(tree):
        return [ast.dump(n) for name in ('mark_job_failed','_requeue_same_runtime_job_v1') for n in calls(tree,name)]
    before=protected(parsed)
    found=calls(parsed,'mark_job_completed')
    require(len(found)==1,'Success completion call not unique')
    call=found[0]
    md=[k.value for k in call.keywords if k.arg=='metadata']
    require(len(md)==1 and isinstance(md[0],ast.Dict),'Completion metadata not dictionary')
    values=[v for k,v in zip(md[0].keys,md[0].values) if k is None and ast.unparse(v)=='dict(lease_release_metadata)']
    require(len(values)==1,'Success lease spread not unique')
    result_values=[v for k,v in zip(md[0].keys,md[0].values) if isinstance(k,ast.Constant) and k.value=='runtime_dispatch_result']
    require(len(result_values)==1 and sum(isinstance(n,ast.Name) and n.id=='dispatch_result' for n in ast.walk(result_values[0]))==1,'Dispatch result reference not unique')
    old=ast.get_source_segment(body,call)
    anchor='**dict(lease_release_metadata),'
    new=replace_once(old,anchor,anchor+'\n'+' '*(values[0].col_offset-2)+'**completion_evidence,')
    import re
    new,count=re.subn(r'\bdispatch_result\b','persisted_dispatch_result',new)
    require(count==1,'Unexpected dispatch replacement count')
    body=replace_once(body,old,new)
    evidence='''# LC_WORKER_CANONICAL_EVIDENCE_BINDING_V1
completion_evidence = {}
persisted_dispatch_result = dispatch_result
if claimed_job.job_type == "site_sources_stage":
    from backend.server.runtime.canonical_job_lifecycle_bridge_v1 import (
        build_registered_completion_metadata_v1,
        _normalize_site_sources_completion_result_v1,
    )
    normalized = _normalize_site_sources_completion_result_v1(dispatch_result)
    if isinstance(normalized, Mapping) and "handler_result" in dispatch_result:
        persisted_dispatch_result = {**dict(dispatch_result), "handler_result": dict(normalized)}
    evidence_job_id, completion_evidence = build_registered_completion_metadata_v1(
        runtime_job,
        site_sources_result=persisted_dispatch_result if "handler_result" in dispatch_result else None,
    )
    if evidence_job_id != job_id:
        raise UniversalRuntimeWorkerFinalizationError("Completion evidence changed canonical identity.")

'''
    body=replace_once(body,'\n            lease_release_metadata = (\n','\n'+textwrap.indent(evidence,'            ')+'            lease_release_metadata = (\n') if body.count('\n            lease_release_metadata = (\n')==1 else insert_success_evidence(body,evidence)
    parsed=ast.parse(body)
    returns=[n for n in ast.walk(parsed) if isinstance(n,ast.Return) and isinstance(n.value,ast.Dict) and any(isinstance(k,ast.Constant) and k.value=='worker_status' and isinstance(v,ast.Constant) and v.value=='COMPLETED' for k,v in zip(n.value.keys,n.value.values))]
    require(len(returns)==1,'Successful return not unique')
    n=returns[0]; lines=body.splitlines(keepends=True); indent=' '*n.col_offset
    continuation='''website_knowledge_continuation = {}
if claimed_job.job_type == "site_sources_stage":
    try:
        from backend.server.runtime.universal_runtime_registration import (
            _lc_continue_website_knowledge_after_completion_v1,
        )
        _lc_continue_website_knowledge_after_completion_v1(
            job_id=job_id, workspace_id=runtime_job["workspace_id"],
            execution_result=website_knowledge_continuation,
        )
    except Exception as continuation_exc:
        raise UniversalRuntimeWorkerFinalizationError(
            "Completed predecessor continuation could not be reported."
        ) from continuation_exc

'''
    ret=''.join(lines[n.lineno-1:n.end_lineno]); ret=replace_once(ret,indent+'return {\n',indent+'return {\n'+indent+'    **website_knowledge_continuation,\n')
    body=''.join(lines[:n.lineno-1])+textwrap.indent(continuation,indent)+ret+''.join(lines[n.end_lineno:])
    require(protected(ast.parse(body))==before,'Failure or retry pathway changed')
    print('[PASS] AST-scoped completion metadata; failure and retry calls unchanged')
    return body

def insert_success_evidence(body,evidence):
    # Both success and failure may contain an identically indented lease assignment.
    tree=ast.parse(body)
    parents={child:parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
    call=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='mark_job_completed']
    require(len(call)==1,'Completion call not unique')
    assign=parents[call[0]]
    require(isinstance(assign,ast.Assign),'Completion assignment not found')
    parent=parents[assign]
    require(isinstance(parent,ast.Try) and assign in parent.body,'Completion finalization try not found')
    leases=[n for n in parent.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='lease_release_metadata' for t in n.targets)]
    require(len(leases)==1 and leases[0].lineno<assign.lineno,'Success lease assignment not unique')
    n=leases[0]; lines=body.splitlines(keepends=True)
    return ''.join(lines[:n.lineno-1])+textwrap.indent(evidence,' '*n.col_offset)+''.join(lines[n.lineno-1:])

heading('BATCH B - STANDALONE FINAL CORRECTION')
for path in (*TARGETS,KNOWLEDGE,REGISTRY): require(path.is_file(),'Missing file: '+str(path))
originals={p:p.read_bytes() for p in TARGETS}
registry_before=REGISTRY.read_bytes(); knowledge_before=KNOWLEDGE.read_bytes()
require(sha(registry_before)=='0e45cb922f5d974ea99a9e61521ce85f5eba5eb00ba9e47c94e79d12b7b35583','Registry changed from audited baseline; review required')
records={r['job_type']:r for r in json.loads(registry_before)['registrations']}
require(len(records)==8,'Registry inventory changed')
sources={p:b.decode('utf-8-sig').replace('\r\n','\n') for p,b in originals.items()}
candidates=dict(sources)
functions={STORE:('update_job_status',patch_status),SERVICE:('mark_job_completed',patch_completion),BRIDGE:('complete_registered_job_v1',patch_bridge),EXECUTOR:('execute_registered_runtime_job_v1',patch_executor),WORKER:('run_one_universal_runtime_job_v1',patch_worker)}
for p,(name,transform) in functions.items():
    candidates[p]=modify(sources[p],name,transform)
    compile(candidates[p],str(p),'exec')
    excluded={name}|({BUILDER} if p==BRIDGE else {CONTINUE} if p==EXECUTOR else set())
    def unaffected(src): return [ast.dump(n) for n in ast.parse(src).body if not(isinstance(n,ast.FunctionDef) and n.name in excluded)]
    require(unaffected(sources[p])==unaffected(candidates[p]),'Unrelated source changed: '+p.name)
    print('[PASS] Candidate prepared:',p.name)
for p,marker in ((WORKER,'LC_WORKER_LIFECYCLE_SAFETY_V1'),(WORKER,'LC_WORKER_EXPLICIT_BATCH_FAILURE_V1'),(WORKER,'LC_WORKER_COMPLETION_ERROR_ISOLATION_V1'),(WORKER,'LC_CANONICAL_CAPABILITY_BINDING_V1'),(WORKER,'UDARE_CANONICAL_RESERVATION_WORKER_HOLD'),(EXECUTOR,'LC_REGISTERED_BATCH_RESULT_FAILURE_GUARD_V1'),(EXECUTOR,'LC_REGISTRY_STALE_WRITE_PROTECTION_V1'),(STORE,'UDARE_CANONICAL_STORE_RUNNING_GUARD')):
    require(marker in candidates[p],'Missing guard '+marker)
require([ast.dump(d) for d in function(sources[STORE],'update_job_status').decorator_list]==[ast.dump(d) for d in function(candidates[STORE],'update_job_status').decorator_list],'Transaction decorator changed')
print('[PASS] Previous guards and transaction decorator preserved')
print('Application source modified: NO')

temporary=tempfile.TemporaryDirectory(prefix='lc_batch_b_final_')
sandbox=Path(temporary.name).resolve(); guard_active=True
def protect(value):
    if isinstance(value,int) or not isinstance(value,(str,bytes,os.PathLike)): return
    p=Path(os.fsdecode(value)).resolve()
    if p!=sandbox and sandbox not in p.parents: raise PermissionError('External write blocked: '+str(p))
def audit_guard(event,args):
    if not guard_active: return
    if event=='open':
        path,mode,flags=args
        if (isinstance(flags,int) and flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)) or (isinstance(mode,str) and any(c in mode for c in 'wax+')): protect(path)
    elif event in {'os.mkdir','os.remove','os.rmdir','os.chmod','os.utime','os.truncate'}: protect(args[0])
    elif event in {'os.rename','os.link','os.symlink'}: protect(args[0]); protect(args[1])
    elif event in {'socket.connect','socket.bind','subprocess.Popen','os.system'}: raise PermissionError('Blocked: '+event)
sys.addaudithook(audit_guard)

heading('COMPLETION REGRESSION')
JOB_ID='audit_site_sources'; WORKSPACE='ws_registration_audit'; DOMAIN='example.invalid'
db={}; writes=[]; events=[]; faults={'save':False,'event':False}
def reset(status='running',job_type='site_sources_stage'):
    db.clear(); writes.clear(); events.clear(); faults.update(save=False,event=False)
    db[JOB_ID]=SimpleNamespace(job_id=JOB_ID,workspace_id=WORKSPACE,job_type=job_type,status=status,progress_percent=15.0,error_message=None,updated_at='initial',payload={'workspace_id':WORKSPACE,'domain':DOMAIN,'workflow_id':'audit_workflow','correlation_id':'audit_correlation'},metadata={'existing_metadata':True,'coordination':{'workflow_type':'connect_domain','stage_id':'site_sources'}})
def load_jobs(): return deepcopy(db)
def save_jobs(jobs):
    if faults['save']: raise OSError('Synthetic save failure')
    writes.append(deepcopy(jobs)); db.clear(); db.update(deepcopy(jobs))
def append_job_event(*args,**kwargs):
    if faults['event']: raise OSError('Synthetic event failure')
    events.append((deepcopy(args),deepcopy(kwargs)))
ns={'Any':Any,'Optional':Optional,'Dict':Dict,'Mapping':Mapping,'_store_wraps':wraps,'_STORE_THREAD_LOCK':RLock(),'_STORE_THREAD_STATE':local(),'_store_os':os,'_store_time':time,'DATA_DIR':sandbox,'_ensure_dir':lambda:sandbox.mkdir(parents=True,exist_ok=True),'VALID_JOB_STATUSES':{'running','queued','completed','failed','cancelled'},'load_jobs':load_jobs,'save_jobs':save_jobs,'append_job_event':append_job_event,'utc_now':lambda:'2026-01-01T00:00:00+00:00'}
ns.update({f'JOB_STATUS_{s.upper()}':s for s in ns['VALID_JOB_STATUSES']})
extract(candidates[STORE],{'_job_store_transaction'},ns)
extract(candidates[STORE],{'update_job_status','update_job_progress'},ns)
extract(candidates[SERVICE],{'mark_job_completed','mark_job_failed','update_orchestration_progress'},ns)
complete=ns['mark_job_completed']; status=ns['update_job_status']; fail=ns['mark_job_failed']; progress=ns['update_orchestration_progress']
def single_save():
    reset(); complete(JOB_ID,metadata={'completion_test':True}); j=db[JOB_ID]
    require(j.status=='completed' and j.progress_percent==100.0,'Incorrect completion state')
    require(len(writes)==len(events)==1,'Incorrect persistence count')
    require(j.metadata['completion_test'] and j.metadata['existing_metadata'],'Metadata lost')
    require((sandbox/'.jobs.lock').exists(),'Actual transaction lock absent')
check('C01 Single-save completion with actual lock',single_save)
def save_failure():
    reset(); faults['save']=True; rejected(lambda:complete(JOB_ID),(OSError,))
    require(db[JOB_ID].status=='running' and db[JOB_ID].progress_percent==15.0 and not writes and not events,'Failed save changed state')
    require(getattr(ns['_STORE_THREAD_STATE'],'depth',0)==0,'Lock depth not reset')
    faults['save']=False; complete(JOB_ID); require(db[JOB_ID].status=='completed','Lock not reusable')
check('C02 Completion save failure and lock recovery',save_failure)
def idempotent_completion():
    reset(); complete(JOB_ID); snapshot=deepcopy(vars(db[JOB_ID])); complete(JOB_ID,metadata={'should_not_overwrite':True})
    require(vars(db[JOB_ID])==snapshot and len(writes)==len(events)==1,'Repeated completion mutated terminal job')
check('C03 Service completion idempotency',idempotent_completion)
def preserve_terminal(old):
    reset(old); rejected(lambda:complete(JOB_ID),(ValueError,)); require(not writes and not events,'Forbidden terminal mutation')
for old in ('failed','cancelled'): check('C04 Terminal protection: '+old,lambda old=old:preserve_terminal(old))
def preserve_failure():
    reset(); progress(JOB_ID,100.0); fail(JOB_ID,error_message='Synthetic failure'); require(db[JOB_ID].status=='failed' and db[JOB_ID].progress_percent<=99 and db[JOB_ID].error_message=='Synthetic failure','Failure behavior changed')
check('C05 Existing failure transition preserved',preserve_failure)
def preserve_udare():
    reset('queued','udare_reconstruction'); rejected(lambda:status(JOB_ID,'running'),(PermissionError,)); require(not writes,'UDARE restriction bypassed')
check('C06 UDARE store restriction preserved',preserve_udare)
heading('CANONICAL EVIDENCE REGRESSION')
class CanonicalJobLifecycleError(RuntimeError): pass
inventory={'schema_version':'website_knowledge_url_inventory_v2','workspace_id':WORKSPACE,'domain':DOMAIN,'source':'site_sources','classification_authority':'website_knowledge_pipeline.url_cleaner','items':[]}
inventory_state={'value':deepcopy(inventory)}
receipt_source = {
    "ok": True,
    "workspace_id": WORKSPACE,
    "domain": DOMAIN,
    "persisted": True,
    "knowledge_inventory_persisted": True,
    "knowledge_inventory_fingerprint": fingerprint(inventory),
}

envelope = {
    "handled": True,
    "dispatch_mode": "universal_runtime_registration",
    "job_type": "site_sources_stage",
    "handler_ref": records["site_sources_stage"]["handler_ref"],
    "handler_result": receipt_source,
}

class SiteSourcesStageResult:
    # Synthetic stand-in for the known typed-result boundary.
    def to_dict(self):
        return deepcopy(receipt_source)

calls = []

def canonical_record(job_id):
    if job_id not in db:
        return None
    return deepcopy(vars(db[job_id]))

def prepare_workloads(**kwargs):

    calls.append("prepare_workloads")

    return {
        **kwargs,
        "ok": True,
        "runtime_submitted": False,
        "runtime_submission_enabled": False,
        "inventory_fingerprint": fingerprint(
            inventory_state["value"]
        ),
        "workloads": [],
        "batch_count": 0,
        "eligible_url_count": 0,
    }

def blocked_submission(*args, **kwargs):
    raise AssertionError("Production submission is prohibited")

bridge_ns = {}
knowledge_ns = {}
executor_ns = {}

real_import = builtins.__import__

def fake_import(
    name, globals=None, locals=None,
    fromlist=(), level=0
):

    if name.endswith("site_sources.stage"):
        return SimpleNamespace(
            SiteSourcesStageResult=SiteSourcesStageResult
        )

    if name.endswith("orchestration.job_store"):
        return SimpleNamespace(
            get_job=canonical_record,
            append_job_event=append_job_event,
        )

    if name.endswith("url_inventory_repository"):
        return SimpleNamespace(
            load_inventory=lambda workspace_id:
                deepcopy(inventory_state["value"])
        )

    if name.endswith(
        "website_raw_html_acquisition_orchestrator"
    ):
        return SimpleNamespace(
            prepare_website_knowledge_acquisition_workloads_v1=
                prepare_workloads
        )

    if name.endswith("four_pipeline_activation_coordinator"):
        return SimpleNamespace(
            FourPipelineActivationContext=SimpleNamespace,
            build_pipeline_activation_reference_v1=
                lambda **kwargs: "audit_activation_reference",
        )

    if name.endswith(
        "website_knowledge_pipeline.runtime_registration"
    ):
        return SimpleNamespace(
            continue_website_knowledge_from_completed_job_v1=
                knowledge_ns[
                    "continue_website_knowledge_from_completed_job_v1"
                ]
        )

    if name.endswith("canonical_job_lifecycle_bridge_v1"):
        return SimpleNamespace(**bridge_ns)

    if name.endswith("universal_runtime_registration"):
        return SimpleNamespace(
            **{CONTINUE: executor_ns[CONTINUE]}
        )

    if name.endswith("canonical_worker_claim_verification_v1"):
        return SimpleNamespace(
            require_canonical_worker_claim_v1=verify_claim,
            CanonicalWorkerClaimDenied=CanonicalWorkerClaimDenied,
        )

    if name.endswith("runtime_payload_hydration"):
        return SimpleNamespace(
            hydrate_runtime_job_payload=lambda job: job
        )

    if name in {
        "hashlib", "json",
        "collections.abc", "dataclasses"
    }:
        return real_import(
            name, globals, locals, fromlist, level
        )

    raise ImportError("Unmocked isolated dependency: " + name)

safe_builtins = dict(vars(builtins))
safe_builtins["__import__"] = fake_import

bridge_ns.update({
    "__builtins__": safe_builtins,
    "Mapping": Mapping,
    "Any": Any,
    "CanonicalJobLifecycleError": CanonicalJobLifecycleError,

    "orchestration": SimpleNamespace(
        get_orchestration_job=lambda job_id: {
            "job": canonical_record(job_id)
        },
        mark_job_completed=complete,
        mark_job_failed=fail,
        update_orchestration_progress=progress,
    ),
})

extract(
    candidates[BRIDGE],
    {
        "_require_running_job",
        "_normalize_site_sources_completion_result_v1",
        BUILDER,
        "complete_registered_job_v1",
    },
    bridge_ns
)

def simulated_continuation(**kwargs):

    calls.append("continuation")

    # Execute the real preparation authority.
    # Submission is intentionally not invoked.
    return knowledge_ns[
        "prepare_acquisition_from_completed_site_sources_v1"
    ](
        dependency=kwargs["dependency"]
    )

knowledge_ns.update({
    "__builtins__": safe_builtins,

    "continue_website_knowledge_from_site_sources_v1":
        simulated_continuation,

    "submit_website_knowledge_acquisition_wave_v1":
        blocked_submission,
})

extract(
    knowledge_before.decode("utf-8-sig"),
    {
        "validate_website_knowledge_dependency_evidence_v1",
        "prepare_acquisition_from_completed_site_sources_v1",
        "continue_website_knowledge_from_completed_job_v1",
    },
    knowledge_ns
)

executor_ns.update({
    "__builtins__": safe_builtins,
    "Mapping": Mapping,
})

extract(
    candidates[EXECUTOR],
    {CONTINUE},
    executor_ns
)

def canonical_completion(sample):

    bridge_ns["complete_registered_job_v1"](
        canonical_record(JOB_ID),
        site_sources_result=deepcopy(sample),
    )

def receipt():
    return db[JOB_ID].metadata[
        "website_knowledge_inventory_evidence"
    ]

def valid_receipt():

    reset()
    canonical_completion(envelope)

    require(
        receipt()["evidence_available"] is True,
        "Valid evidence not persisted"
    )

    require(
        db[JOB_ID].metadata[
            "runtime_registration_dispatch"
        ] == "completed",
        "Canonical completion marker missing"
    )

check("E01 Existing bridge evidence preserved", valid_receipt)

def invalid_receipt(changes):

    reset()
    sample = deepcopy(envelope)
    sample["handler_result"].update(changes)

    canonical_completion(sample)

    require(
        receipt()["evidence_available"] is False,
        "Invalid evidence received eligibility"
    )

for label, changes in (
    ("Workspace mismatch", {"workspace_id": "ws_other"}),
    ("Domain mismatch", {"domain": "other.invalid"}),
    ("Invalid revision", {"knowledge_inventory_fingerprint": "bad"}),
    ("Unpersisted inventory", {"knowledge_inventory_persisted": False}),
):

    check(
        "E02 " + label,
        lambda changes=changes: invalid_receipt(changes)
    )

def typed_receipt():

    reset()
    sample = deepcopy(envelope)
    sample["handler_result"] = {
        "value": SiteSourcesStageResult()
    }

    canonical_completion(sample)

    require(
        receipt()["evidence_available"] is True,
        "Typed result evidence lost"
    )

check("E03 Known typed-result normalization", typed_receipt)

def downstream_valid():

    reset()
    calls.clear()
    inventory_state["value"] = deepcopy(inventory)

    canonical_completion(envelope)

    output = {}

    executor_ns[CONTINUE](
        job_id=JOB_ID,
        workspace_id=WORKSPACE,
        execution_result=output,
    )

    continuation = output["website_knowledge_continuation"]

    require(
        continuation["ok"] is True
        and continuation["inventory_revision_verified"] is True,
        "Actual consumer did not validate evidence"
    )

    require(
        continuation["runtime_submitted"] is False
        and continuation["production_authorized"] is False
        and continuation["downstream_release"] is False,
        "Preparation incorrectly granted authorization"
    )

    require(
        calls == ["continuation", "prepare_workloads"],
        "Unexpected continuation behavior"
    )

check("E04 Actual downstream evidence consumer", downstream_valid)

def downstream_stale_inventory():

    reset()
    calls.clear()
    inventory_state["value"] = deepcopy(inventory)

    canonical_completion(envelope)

    inventory_state["value"]["items"].append({
        "url": "https://example.invalid/changed"
    })

    output = {}

    try:

        executor_ns[CONTINUE](
            job_id=JOB_ID,
            workspace_id=WORKSPACE,
            execution_result=output,
        )

        failure = output["website_knowledge_continuation"]

        require(
            failure["ok"] is False
            and failure["recovery_required"] is True,
            "Stale inventory was not rejected"
        )

        require(
            "prepare_workloads" not in calls,
            "Changed inventory reached workload preparation"
        )

        require(
            db[JOB_ID].status == "completed",
            "Continuation failure changed predecessor status"
        )

        require(
            failure["failure_event_recorded"] is True,
            "Continuation failure event missing"
        )

    finally:
        inventory_state["value"] = deepcopy(inventory)

check("E05 Stale inventory revision rejected", downstream_stale_inventory)

def downstream_missing_receipt():

    reset()
    calls.clear()

    complete(JOB_ID)

    rejected(
        lambda: knowledge_ns[
            "continue_website_knowledge_from_completed_job_v1"
        ](site_sources_job_id=JOB_ID),
        (ValueError,),
        "SITE_SOURCES_INVENTORY_EVIDENCE_REQUIRED"
    )

    require(not calls, "Missing evidence reached continuation")

check("E06 Missing canonical receipt rejected", downstream_missing_receipt)

# ==========================================================
# 9. INDEPENDENT WORKER REGRESSION
# ==========================================================

heading("8 - INDEPENDENT WORKER INTEGRATION")

class UniversalRuntimeWorkerContractError(RuntimeError):
    pass

class UniversalRuntimeWorkerFinalizationError(RuntimeError):
    pass

class RuntimeRegistrationAdmissionError(RuntimeError):
    pass

class CanonicalWorkerClaimDenied(PermissionError):
    pass

worker_calls = []

def verify_claim(**kwargs):

    worker_calls.append("claim_verify")
    return "audit_lease"

def run_worker(sample, job_type="site_sources_stage"):

    reset(job_type=job_type)
    calls.clear()
    worker_calls.clear()

    claimed = deepcopy(db[JOB_ID])

    def dispatcher(job):
        worker_calls.append("dispatch")
        return deepcopy(sample)

    def release(**kwargs):
        worker_calls.append("release")
        return {"audit_lease_released": True}

    def complete_worker(job_id, **kwargs):
        worker_calls.append("complete")
        return complete(job_id, **kwargs)

    def fail_worker(job_id, *args, **kwargs):
        worker_calls.append("fail")
        return fail(job_id, *args, **kwargs)

    worker_ns = {
        "__builtins__": safe_builtins,

        "Mapping": Mapping,
        "Iterable": Iterable,
        "Any": Any,
        "Callable": Callable,
        "deepcopy": deepcopy,

        "UniversalRuntimeWorkerContractError":
            UniversalRuntimeWorkerContractError,

        "UniversalRuntimeWorkerFinalizationError":
            UniversalRuntimeWorkerFinalizationError,

        "RuntimeRegistrationAdmissionError":
            RuntimeRegistrationAdmissionError,

        "CanonicalWorkerClaimDenied":
            CanonicalWorkerClaimDenied,

        "UNIVERSAL_RUNTIME_WORKER_VERSION": "audit",
        "UNIVERSAL_RUNTIME_WORKER_RESULT_SCHEMA_VERSION": "audit",

        "JOB_STATUS_RUNNING": "running",
        "JOB_STATUS_COMPLETED": "completed",
        "JOB_STATUS_FAILED": "failed",
        "JOB_STATUS_QUEUED": "queued",

        "dispatch_registered_runtime_handler": dispatcher,

        "admit_universal_runtime_worker":
            lambda **kwargs: {
                "admitted": True,
                "registration": {},
            },

        "dequeue_job": lambda **kwargs: claimed,

        "orchestration_job_to_runtime_mapping_v1":
            lambda job: deepcopy(vars(job)),

        "get_runtime_registration":
            lambda job_type: {
                "job_type": job_type,
                "metadata": {},
                "required_worker_capabilities": [],
                "retry_policy": {},
            },

        "require_runtime_registration_admission":
            lambda **kwargs: SimpleNamespace(admitted=True),

        "UniversalWorkerCapabilitySnapshot":
            lambda **kwargs: SimpleNamespace(**kwargs),

        "match_universal_worker_capabilities":
            lambda **kwargs: SimpleNamespace(
                compatible=True,
                required_capabilities=(),
                missing_capabilities=(),
            ),

        "release_universal_runtime_job_lease": release,
        "mark_job_completed": complete_worker,
        "mark_job_failed": fail_worker,
        "update_job_status": status,
    }

    extract(
        candidates[WORKER],
        {
            "run_one_universal_runtime_job_v1",
            "_lc_required_worker_capabilities",
            "_runtime_retry_policy_v1",
            "_runtime_failure_attempt_number_v1",
            "_runtime_failure_is_contract_error_v1",
            "_requeue_same_runtime_job_v1",
        },
        worker_ns
    )

    output = worker_ns[
        "run_one_universal_runtime_job_v1"
    ](
        worker_id="audit_worker",
        dispatcher=dispatcher,
    )

    print("  Worker calls:", worker_calls)
    print("  Continuation calls:", calls)

    return output

def worker_evidence():

    output = run_worker(envelope)

    require(
        output["worker_status"] == "COMPLETED",
        "Worker completion failed"
    )

    require(
        receipt()["evidence_available"] is True,
        "Worker canonical evidence missing"
    )

    require(
        db[JOB_ID].metadata["audit_lease_released"] is True
        and db[JOB_ID].metadata["runtime_dispatch_completed"] is True,
        "Existing worker metadata lost"
    )

    require(
        output["website_knowledge_continuation"]["ok"] is True,
        "Worker continuation did not validate"
    )

    require(
        worker_calls.count("dispatch") == 1
        and worker_calls.count("complete") == 1,
        "Duplicate worker operation"
    )

check("W01 Worker receipt and downstream continuation", worker_evidence)

def worker_typed_result():

    sample = deepcopy(envelope)
    sample["handler_result"] = {
        "value": SiteSourcesStageResult()
    }

    output = run_worker(sample)

    require(
        receipt()["evidence_available"] is True,
        "Typed worker evidence unavailable"
    )

    json.dumps(
        db[JOB_ID].metadata,
        allow_nan=False,
    )

    require(
        output["website_knowledge_continuation"]["ok"] is True,
        "Typed worker continuation failed"
    )

check("W02 Typed Site Sources metadata serializable", worker_typed_result)

def worker_invalid_evidence():

    sample = deepcopy(envelope)

    sample["handler_result"]["workspace_id"] = "ws_other"

    output = run_worker(sample)

    require(
        db[JOB_ID].status == "completed",
        "Existing predecessor semantics changed"
    )

    require(
        receipt()["evidence_available"] is False,
        "Invalid evidence accepted"
    )

    require(
        output["website_knowledge_continuation"]["ok"] is False,
        "Invalid continuation accepted"
    )

    require(
        "prepare_workloads" not in calls,
        "Invalid evidence reached preparation"
    )

check("W03 Worker invalid evidence fails closed", worker_invalid_evidence)

def unrelated_worker():

    output = run_worker(
        {
            "handled": True,
            "handler_result": {"rejected_count": 3},
        },
        job_type="url_cleaner_stage",
    )

    require(
        output["worker_status"] == "COMPLETED",
        "Unrelated worker behavior changed"
    )

    require(
        "website_knowledge_continuation" not in output
        and not calls,
        "Unrelated job activated Website Knowledge"
    )

check("W04 Unrelated worker compatibility", unrelated_worker)

def explicit_failure():

    output = run_worker(
        {
            "handled": True,
            "handler_result": {
                "ok": False,
                "error": "Synthetic batch failure",
            },
        },
        job_type="linking_target_pipeline_batch",
    )

    require(
        output["worker_status"] == "FAILED"
        and "complete" not in worker_calls
        and not calls,
        "Previously corrected failure behavior changed"
    )

check("W05 Existing explicit-failure guard", explicit_failure)

# ==========================================================
# 10. RECOVERY OBSERVATION
# ==========================================================

heading("9 - RECOVERY REQUIREMENT PRESERVATION")

reset()
faults["event"] = True

try:
    complete(JOB_ID)
except OSError:
    print("Event error propagated")
    print("Persisted status:", db[JOB_ID].status)
    print("Persisted progress:", db[JOB_ID].progress_percent)

    require(
        db[JOB_ID].status == "completed"
        and db[JOB_ID].progress_percent == 100.0,
        "Unexpected committed job state"
    )

else:
    raise AssertionError("Event error was suppressed")

print(
    "[REVIEW] Status/event reconciliation remains "
    "a Batch C Recovery Registration requirement"
)

# ==========================================================
# 11. INSTALLATION GATE
# ==========================================================

heading("10 - INSTALLATION GATE")

totals = Counter(state for _, state in RESULTS)

print("PASS:", totals["PASS"])
print("FAIL:", totals["FAIL"])

require(len(RESULTS) == 21, "Unexpected regression count")

require(
    totals["FAIL"] == 0,
    "Regression gate failed; installation prohibited"
)

require(
    REGISTRY.read_bytes() == registry_before,
    "Canonical registry changed"
)

require(
    KNOWLEDGE.read_bytes() == knowledge_before,
    "Downstream authority changed"
)

for path in TARGETS:

    require(
        path.read_bytes() == originals[path],
        "Concurrent source change: " + path.name
    )

print("[PASS] Candidate regression gate satisfied")
print("[PASS] Existing registration and downstream authority preserved")

guard_active = False
temporary.cleanup()

# ==========================================================
# 12. VERIFIED BACKUP AND SOURCE INSTALLATION
# ==========================================================

backup_root = Path(
    tempfile.mkdtemp(
        prefix="LC_BATCH_B_FINAL_BACKUP_"
    )
)

prepared = {}

for path in TARGETS:

    backup = backup_root / path.relative_to(ROOT)

    backup.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    shutil.copy2(path, backup)

    require(
        backup.read_bytes() == originals[path],
        "Backup verification failed"
    )

    raw = originals[path]
    candidate = candidates[path]

    if b"\r\n" in raw:

        require(
            b"\n" not in raw.replace(b"\r\n", b""),
            "Mixed source line endings"
        )

        candidate = candidate.replace("\n", "\r\n")

    encoding = (
        "utf-8-sig"
        if raw.startswith(b"\xef\xbb\xbf")
        else "utf-8"
    )

    prepared[path] = candidate.encode(encoding)

print("Verified backup directory:", backup_root)

def atomic_install(path, content):

    fd, name = tempfile.mkstemp(
        prefix=".lc_batch_b_final_",
        suffix=".tmp",
        dir=path.parent,
    )

    temporary_path = Path(name)

    try:

        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())

        shutil.copymode(path, temporary_path)

        os.replace(temporary_path, path)

    finally:
        temporary_path.unlink(missing_ok=True)

installed = []

try:

    for path in TARGETS:

        require(
            path.read_bytes() == originals[path],
            "Concurrent modification: " + path.name
        )

        require(
            REGISTRY.read_bytes() == registry_before,
            "Registry changed during installation"
        )

        atomic_install(path, prepared[path])
        installed.append(path)

        require(
            path.read_bytes() == prepared[path],
            "Installed source mismatch"
        )

        compile(
            path.read_bytes(),
            str(path),
            "exec"
        )

        print("[PASS] Installed:", path.relative_to(ROOT))

    require(
        REGISTRY.read_bytes() == registry_before,
        "Registry changed"
    )

    require(
        KNOWLEDGE.read_bytes() == knowledge_before,
        "Downstream authority changed"
    )

except Exception:

    print("[FAIL] Installation failed; restoring source")

    for path in reversed(installed):

        atomic_install(path, originals[path])

        require(
            path.read_bytes() == originals[path],
            "Rollback verification failed"
        )

    raise

# ==========================================================
# FINAL QUALIFICATION SUMMARY
# ==========================================================

heading("BATCH B FINAL CORRECTION SUMMARY")

for name, state in RESULTS:
    print(f"[{state}] {name}")

print("\nPASS:", totals["PASS"])
print("FAIL:", totals["FAIL"])

print("Application files modified:", len(installed))

print("Registry SHA-256 before:", sha(registry_before))
print("Registry SHA-256 after: ", sha(REGISTRY.read_bytes()))

print("\n[PASS] Existing eight registrations preserved")
print("[PASS] Existing transaction decorator preserved")
print("[PASS] Previous lifecycle corrections retained")
print("[PASS] UDARE restrictions preserved")
print("[PASS] Website Knowledge consumer unchanged")

print("\nReal pipeline handlers executed: NO")
print("Production jobs submitted: NO")
print("Live workers activated: NO")
print("Production orchestration mutations: NO")
print("Authorization restrictions changed: NO")

print("\nBATCH B TARGETED FINAL CORRECTIONS: PASS")
print("BATCH B MECHANISM GATE: PENDING ASSESSMENT")
print("STATUS/EVENT RECOVERY: BATCH C PENDING")
print("CRASH RECOVERY: BATCH C PENDING")
print("PRODUCTION ACTIVATION: NO-GO")

