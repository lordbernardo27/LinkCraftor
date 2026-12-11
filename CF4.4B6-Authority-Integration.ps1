& {
$ErrorActionPreference = 'Stop'
$env:PYTHONIOENCODING = 'utf-8'
@'
import ast, copy, hashlib, inspect, json, os, sys, tempfile, stat
import __future__
from pathlib import Path
from unittest.mock import patch

project = Path.cwd().resolve()
server = project / 'backend/server'
data = server / 'data'
wg_path = server / 'stores/workspace_governance.py'
lc_path = server / 'stores/source_lifecycle_control.py'
report_path = Path.home() / 'CF4_4A_GOVERNANCE_INTEGRATION_20261209_000422_107070.json'
old_backup = Path.home() / 'AppData/Local/Temp/linkcraftor_cf44b2_b5_backup_x4d0q5_g'
passed = 0

def check(label, condition):
    global passed
    if not condition:
        raise RuntimeError('FAIL | ' + label)
    passed += 1
    print('PASS |', label, flush=True)

def fp(path):
    return hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_mtime_ns, path.stat().st_size

def inventory():
    return {p.relative_to(project).as_posix(): fp(p)
            for folder in ('workspace_governance','source_lifecycle_controls','universal_unified_content_documents','universal_article_body_store','target_pools')
            for p in (data / folder).rglob('*') if p.is_file()}

def fmap(source):
    return {n.name:n for n in ast.parse(source).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}

def dump(n):
    return ast.dump(n,include_attributes=False)

def replace_once(source, old, new):
    if source.count(old) != 1:
        raise RuntimeError('Exact anchor mismatch: ' + old)
    return source.replace(old,new,1)

def replace_functions(source, changes):
    nodes = fmap(source)
    lines = source.splitlines(keepends=True)
    for name, body in sorted(changes.items(),key=lambda kv:nodes[kv[0]].lineno,reverse=True):
        n = nodes[name]
        lines[n.lineno-1:n.end_lineno] = (body.rstrip()+'\n').splitlines(keepends=True)
    return ''.join(lines)

print('CF4.4B.2-B.6 - SELF-CONTAINED AUTHORITY INTEGRATION')
check('Project root confirmed', (server/'main.py').is_file())
report = json.loads(report_path.read_text(encoding='utf-8-sig'))
originals = {p:p.read_bytes() for p in (lc_path,wg_path)}
original_stats = {p:p.stat() for p in originals}
for p, raw in originals.items():
    check('Exact rollback baseline: '+p.name, raw == (old_backup/p.name).read_bytes())
production_before = inventory()
protected = {p:fp(p) for p in (report_path, server/'stores/reload_governance.py',server/'routes/workspace_governance_routes.py',server/'runtime/security/semantic_memory_canonical_record_ownership.py',old_backup/lc_path.name,old_backup/wg_path.name)}
print('Protected production artifacts:',len(production_before))
sources = {p:raw.decode('utf-8-sig').replace('\r\n','\n') for p,raw in originals.items()}
cap_lc = {x['name']:x['implementation'] for x in report['authorities']['source_lifecycle_control']['functions']}
cap_wg = {x['name']:x['implementation'] for x in report['authorities']['workspace_governance']['functions']}
for p,cap,names in [(lc_path,cap_lc,('evaluate_source_semantic_readiness','lifecycle_control_path','load_lifecycle_control','_source_key','_inspect_source_version_registry_v1','_require_current_version_metadata_alignment_v1','resolve_source_version_v1')),(wg_path,cap_wg,('build_workspace_state_snapshot','build_health_issues','evaluate_workspace_health','health_score_from_snapshot','_require_governance_safe_path'))]:
    for name in names:
        check('Exact captured contract: '+name,dump(fmap(sources[p])[name])==dump(ast.parse(cap[name]).body[0]))
check('B.1 actual score correction retained','state["health_score"] = evaluated_health_score' in sources[wg_path])
name = 'evaluate_source_semantic_readiness'
old = ast.get_source_segment(sources[lc_path],fmap(sources[lc_path])[name])
shared_name = '_evaluate_source_semantic_readiness_from_registry_v1'
shared = replace_once(old,'def '+name+'(*,','def '+shared_name+'(*, registry,')
shared = replace_once(shared,'    registry = load_lifecycle_control(workspace_id)\n','')
wrapper = old.split('\n',1)[0]+'''
    registry = load_lifecycle_control(workspace_id)
    return _evaluate_source_semantic_readiness_from_registry_v1(
        registry=registry, workspace_id=workspace_id,
        source_type=source_type, source_id=source_id,
        document_id=document_id, content_hash=content_hash,
    )
'''
check('Original public AST signature preserved',dump(ast.parse(wrapper).body[0].args)==dump(ast.parse(old).body[0].args))
assessment = '''
def assess_workspace_source_governance_v1(*, workspace_id):
    from backend.server.runtime.security.semantic_memory_canonical_record_ownership import validate_workspace_id
    import stat as _stat
    workspace_id = validate_workspace_id(workspace_id)
    path = lifecycle_control_path(workspace_id)
    lexical = Path(os.path.abspath(str(path)))
    root = Path(LIFECYCLE_CONTROL_DIR).resolve()
    if (lexical.resolve().parent != root / workspace_id
            or lexical.name != f"source_lifecycle_control_{workspace_id}.json"):
        raise ValueError("LIFECYCLE_REGISTRY_UNSAFE_PATH")
    for component in (lexical, *lexical.parents):
        junction = getattr(component, "is_junction", None)
        if component.is_symlink() or (callable(junction) and junction()):
            raise ValueError("LIFECYCLE_REGISTRY_UNSAFE_PATH")
        if component == component.parent:
            continue
        try:
            physical_stat = component.stat()
        except FileNotFoundError:
            continue
        if not any(entry.name == component.name for entry in component.parent.iterdir()):
            raise ValueError("LIFECYCLE_REGISTRY_UNSAFE_PATH")
        if _stat.S_ISREG(physical_stat.st_mode) and physical_stat.st_nlink != 1:
            raise ValueError("LIFECYCLE_REGISTRY_UNSAFE_PATH")
    count_fields = ("registered_source_count", "active_source_count", "inactive_source_count",
                    "eligible_source_count", "ineligible_source_count", "current_version_count",
                    "historical_version_count", "registered_version_count", "invalid_version_source_count",
                    "unversioned_source_count")
    result = {"schema_version":"workspace_source_governance_assessment_v1", "workspace_id":workspace_id,
              "registry_status":"NOT_INITIALIZED", "registry_ref":None,
              **{key:None for key in count_fields}, "source_type_counts":{}, "source_status_counts":{},
              "readiness_reason_counts":{}, "integrity_findings":[], "assessment_scope":"SOURCE_LEVEL",
              "execution_authority_granted":False}
    try:
        raw = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return result
    except UnicodeError as exc:
        raise ValueError("LIFECYCLE_REGISTRY_INVALID") from exc
    except OSError as exc:
        raise RuntimeError("LIFECYCLE_REGISTRY_UNAVAILABLE") from exc
    try:
        registry = json.loads(raw)
    except (ValueError, UnicodeError) as exc:
        raise ValueError("LIFECYCLE_REGISTRY_INVALID") from exc
    if not isinstance(registry, dict):
        raise ValueError("LIFECYCLE_REGISTRY_INVALID")
    if type(registry.get("workspace_id")) is not str or registry["workspace_id"] != workspace_id:
        raise ValueError("LIFECYCLE_REGISTRY_OWNERSHIP_MISMATCH")
    if registry.get("schema_version") != LIFECYCLE_CONTROL_SCHEMA_VERSION:
        raise ValueError("LIFECYCLE_REGISTRY_SCHEMA_MISMATCH")
    records = registry.get("sources")
    if not isinstance(records, dict) or not isinstance(registry.get("events"), list):
        raise ValueError("LIFECYCLE_REGISTRY_INVALID")
    result.update({key:0 for key in count_fields})
    result.update(registry_status="AVAILABLE", registry_ref=str(path), registered_source_count=len(records))
    def increment(container, key):
        container[key] = container.get(key, 0) + 1
    document_owners = {}
    for source_key, source in records.items():
        if not isinstance(source, dict):
            raise ValueError("LIFECYCLE_SOURCE_RECORD_INVALID")
        source_type, source_id = source.get("source_type"), source.get("source_id")
        if (type(source_type) is not str or not source_type or type(source_id) is not str or not source_id
                or source_key != _source_key(source_type, source_id) or source.get("source_key") != source_key):
            raise ValueError("LIFECYCLE_SOURCE_IDENTITY_MISMATCH")
        membership = source.get("document_ids", [])
        if (not isinstance(membership, list) or any(type(item) is not str or not item or item != item.strip() for item in membership)
                or len(set(membership)) != len(membership)):
            raise ValueError("LIFECYCLE_SOURCE_MEMBERSHIP_INVALID")
        for document_id in membership:
            if document_id in document_owners and document_owners[document_id] != source_key:
                raise ValueError("LIFECYCLE_DOCUMENT_OWNERSHIP_CONFLICT")
            document_owners[document_id] = source_key
    for source_key, source in records.items():
        source_type, source_id = source["source_type"], source["source_id"]
        status = source.get("status")
        if type(status) is not str or not status:
            raise ValueError("LIFECYCLE_SOURCE_STATUS_INVALID")
        increment(result["source_type_counts"], source_type)
        increment(result["source_status_counts"], status)
        result["active_source_count" if status == "active" else "inactive_source_count"] += 1
        readiness = _evaluate_source_semantic_readiness_from_registry_v1(registry=registry, workspace_id=workspace_id,
                                                                       source_type=source_type, source_id=source_id)
        result["eligible_source_count" if readiness["eligible"] is True else "ineligible_source_count"] += 1
        for reason in readiness["reasons"]:
            increment(result["readiness_reason_counts"], reason)
        versions = source.get("versions", [])
        if isinstance(versions, list):
            result["registered_version_count"] += len(versions)
        if readiness.get("version_integrity_error") is not None:
            result["invalid_version_source_count"] += 1
            result["integrity_findings"].append({"source_key":source_key,"code":"SOURCE_VERSION_INTEGRITY_INVALID",
                                                 "message":readiness["version_integrity_error"]})
            continue
        inspected = _inspect_source_version_registry_v1(source)
        if inspected["latest"] is None:
            result["unversioned_source_count"] += 1
        else:
            result["current_version_count"] += 1
            result["historical_version_count"] += len(inspected["versions"]) - 1
    return result
'''
lc_candidate = replace_functions(sources[lc_path],{name:wrapper+'\n\n'+shared+'\n\n'+assessment})
wg_changes = {}
for n in ('build_workspace_state_snapshot','build_health_issues','evaluate_workspace_health'):
    wg_changes[n] = ast.get_source_segment(sources[wg_path],fmap(sources[wg_path])[n])
wg_changes['build_workspace_state_snapshot'] = replace_once(wg_changes['build_workspace_state_snapshot'],'    return snapshot','''    from backend.server.stores.source_lifecycle_control import assess_workspace_source_governance_v1
    snapshot["source_governance"] = assess_workspace_source_governance_v1(workspace_id=workspace_id)
    return snapshot''')
wg_changes['build_health_issues'] = replace_once(wg_changes['build_health_issues'],'    generation_issue = _upload_phrase_generation_issue_v1(snapshot)','''    source_governance = snapshot.get("source_governance")
    if isinstance(source_governance, dict) and source_governance.get("invalid_version_source_count"):
        issues.append(GovernanceIssue(code="source_version_integrity_invalid", status=REPAIR_REQUIRED,
                                      message="Authoritative source version integrity findings require reconciliation."))
    generation_issue = _upload_phrase_generation_issue_v1(snapshot)''')
wg_changes['evaluate_workspace_health'] = replace_once(wg_changes['evaluate_workspace_health'],'        "snapshot": snapshot,','        "snapshot": snapshot,\n        "source_governance": snapshot["source_governance"],')
wg_candidate = replace_functions(sources[wg_path],wg_changes)
candidates = {lc_path:lc_candidate,wg_path:wg_candidate}
payloads = {}
for p, candidate in candidates.items():
    compile(candidate,str(p),'exec')
    before,after=fmap(sources[p]),fmap(candidate)
    changes={name} if p==lc_path else set(wg_changes)
    added={shared_name,'assess_workspace_source_governance_v1'} if p==lc_path else set()
    check('Exact function change scope: '+p.name,set(before)<=set(after) and set(after)-set(before)==added and {n for n in before if dump(before[n])!=dump(after[n])}==changes)
    def declarations(src):
        return [dump(n) for n in ast.parse(src).body if not isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
    check('All other declarations preserved: '+p.name,declarations(sources[p])==declarations(candidate))
    raw=originals[p]
    payloads[p]=(b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'')+candidate.replace('\n','\r\n' if b'\r\n' in raw else '\n').encode('utf-8')

# Test candidate function definitions in memory; no project file is published until tests pass.
print('\n--- ISOLATED IN-MEMORY CANDIDATE REGRESSION ---')
original_cwd=Path.cwd()
with tempfile.TemporaryDirectory(prefix='linkcraftor_cf44b6_') as tmp:
    root=Path(tmp).resolve()
    governance=root/'backend/server/data/workspace_governance'
    lifecycle=root/'backend/server/data/source_lifecycle_controls'
    governance.mkdir(parents=True); lifecycle.mkdir(parents=True)
    guard=True
    def audit(event,args):
        if not guard: return
        paths=[]
        if event=='open':
            item,mode,flags=args
            if (isinstance(mode,str) and any(c in mode for c in 'wax+')) or (isinstance(flags,int) and flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)):
                paths=[item]
        elif event in ('os.remove','os.rmdir','os.mkdir','os.chmod','os.utime','os.truncate'):
            paths=[args[0]]
        elif event in ('os.rename','os.link','os.symlink'):
            paths=list(args[:2])
        elif event in ('subprocess.Popen','os.system','socket.connect'):
            raise PermissionError('External execution prohibited')
        for item in paths:
            if not isinstance(item,int) and not Path(os.fsdecode(item)).resolve().is_relative_to(root):
                raise PermissionError('Write outside isolated storage prohibited')
    sys.addaudithook(audit)
    try:
        from backend.server.stores import workspace_governance as wg, source_lifecycle_control as lc
        original_readiness=lc.evaluate_source_semantic_readiness
        original_signature=inspect.signature(original_readiness)
        ns=dict(lc.__dict__)
        exec(compile(cap_lc[name],'<captured_readiness>','exec',flags=__future__.annotations.compiler_flag,dont_inherit=True),ns)
        check('Captured readiness exact annotation context',inspect.signature(ns[name])==original_signature)
        # Install only the changed definitions, not the module initialization code.
        exec(compile(wrapper+'\n\n'+shared+'\n\n'+assessment,'<candidate_lifecycle>','exec',flags=__future__.annotations.compiler_flag,dont_inherit=True),lc.__dict__)
        for body in wg_changes.values():
            exec(compile(body,'<candidate_workspace>','exec',flags=__future__.annotations.compiler_flag,dont_inherit=True),wg.__dict__)
        print('ORIGINAL SIGNATURE:',original_signature)
        print('CANDIDATE SIGNATURE:',inspect.signature(lc.evaluate_source_semantic_readiness))
        check('Strict native signature equivalence',inspect.signature(lc.evaluate_source_semantic_readiness)==original_signature)
        os.chdir(root)
        with patch.object(wg,'WORKSPACE_GOVERNANCE_DATA_DIR',governance), patch.object(lc,'LIFECYCLE_CONTROL_DIR',lifecycle):
            assess=lc.assess_workspace_source_governance_v1
            def fixture_path(ws): return lc.lifecycle_control_path(ws)
            def write(ws,reg):
                p=fixture_path(ws); p.parent.mkdir(parents=True,exist_ok=True)
                p.write_text(json.dumps(reg,ensure_ascii=False),encoding='utf-8'); return p
            def reject(label,fn,reason):
                try: fn()
                except (ValueError,RuntimeError) as exc: check(label,reason in str(exc))
                else: raise RuntimeError('Unexpected acceptance: '+label)
            def physical(ws): return data/'source_lifecycle_controls'/ws/f'source_lifecycle_control_{ws}.json'
            ws='ws_cf44b6_missing'
            missing=assess(workspace_id=ws)
            check('Missing registry not fabricated as empty',missing['registry_status']=='NOT_INITIALIZED' and missing['registered_source_count'] is None and missing['eligible_source_count'] is None and not fixture_path(ws).exists())
            empty_ws='ws_verification_6f'
            empty_registry=json.loads(physical(empty_ws).read_text(encoding='utf-8-sig'))
            p=write(empty_ws,empty_registry); before=fp(p)
            e=assess(workspace_id=empty_ws)
            check('Empty registry separately recognized',e['registry_status']=='AVAILABLE' and e['registered_source_count']==e['registered_version_count']==e['eligible_source_count']==0)
            check('Empty registry preserved',fp(p)==before)
            native_ws='ws_whattoexpect_com'
            native_path=fixture_path(native_ws); native_path.parent.mkdir(parents=True,exist_ok=True)
            native_path.write_bytes(physical(native_ws).read_bytes())
            native_registry=json.loads(native_path.read_text(encoding='utf-8-sig')); native_before=fp(native_path)
            read_text=Path.read_text; reads=0
            def counted(self,*args,**kwargs):
                global reads
                if self==native_path: reads+=1
                return read_text(self,*args,**kwargs)
            with patch.object(Path,'read_text',counted): native=assess(workspace_id=native_ws)
            check('Exactly one registry read',reads==1)
            for key in ('registered_source_count','active_source_count','eligible_source_count','current_version_count','registered_version_count'):
                check('Native '+key,native[key]==2312)
            check('Native type split',native['source_type_counts']=={'website':2219,'uploaded_document':93})
            check('No native integrity findings',native['invalid_version_source_count']==0 and native['integrity_findings']==[] and native['historical_version_count']==0)
            check('Native registry unchanged',fp(native_path)==native_before)
            print('NATIVE ASSESSMENT |',json.dumps(native,ensure_ascii=False))
            selected={}
            for source in native_registry['sources'].values(): selected.setdefault(source['source_type'],source)
            check('Both native source types available',set(selected)=={'website','uploaded_document'})
            for source_type,source in selected.items():
                v=source['versions'][-1]
                for exact in ({},{'document_id':v['document_ids'][0],'content_hash':v['content_hash']}):
                    args=dict(workspace_id=native_ws,source_type=source_type,source_id=source['source_id'],**exact)
                    check('Exact old/new readiness result: '+source_type+(' version' if exact else ' source'),original_readiness(**args)==lc.evaluate_source_semantic_readiness(**args))
            ws='ws_cf44b6_synthetic'
            template=copy.deepcopy(empty_registry); template.update(workspace_id=ws,sources={},events=[])
            base=copy.deepcopy(selected['website'])
            def single(source):
                reg=copy.deepcopy(template); reg['sources']={source['source_key']:source}; return reg
            def assess_fixture(source):
                p=write(ws,single(source)); before=fp(p); result=assess(workspace_id=ws)
                check('Synthetic registry unchanged',fp(p)==before); return result
            r=assess_fixture(copy.deepcopy(base))
            check('Active authorized source recognized',r['eligible_source_count']==r['current_version_count']==1)
            for field,value,reason in [('status','disconnected','SOURCE_NOT_ACTIVE'),('workspace_authorized',False,'WORKSPACE_NOT_AUTHORIZED'),('authorization_status','REVOKED','SOURCE_NOT_AUTHORIZED'),('semantic_processing_authorized',False,'SEMANTIC_PROCESSING_NOT_AUTHORIZED'),('active_semantic_processing',False,'ACTIVE_SEMANTIC_PROCESSING_DISABLED')]:
                source=copy.deepcopy(base); source[field]=value; r=assess_fixture(source)
                check('Restriction retained: '+reason,r['eligible_source_count']==0 and r['ineligible_source_count']==1 and r['readiness_reason_counts'].get(reason)==1 and r['invalid_version_source_count']==0)
            source=copy.deepcopy(base); source['latest_asset_version_id']='invalid_asset_reference'; r=assess_fixture(source)
            check('Corrupt version detected',r['invalid_version_source_count']==1 and r['eligible_source_count']==0 and len(r['integrity_findings'])==1)
            check('Snapshot consumes integrity assessment',wg.build_workspace_state_snapshot(ws)['source_governance']==r)
            h=wg.evaluate_workspace_health(ws)
            check('Version integrity reaches severity',h['status']==wg.REPAIR_REQUIRED and any(i['code']=='source_version_integrity_invalid' for i in h['issues']))
            check('Numerical score contract preserved',h['health_score']==wg.health_score_from_snapshot(h['snapshot']))
            # A registry-only synthetic successor must NOT retain the copied real UUCD binding.
            # Use an explicitly unbound synthetic source; do not modify the native source record.
            synthetic=copy.deepcopy(base); synthetic['metadata']={}
            p=write(ws,single(synthetic))
            old_version=synthetic['versions'][-1]
            successor_hash=hashlib.sha256(b'CF4.4B6 isolated successor content').hexdigest()
            successor_doc='uucd_'+hashlib.sha256(b'CF4.4B6 isolated successor document').hexdigest()[:32]
            update=lc.update_source_version(workspace_id=ws,source_type=synthetic['source_type'],source_id=synthetic['source_id'],document_ids=[successor_doc],content_hash=successor_hash,reason='Isolated registry-only CF4.4B6 test')
            check('Native version update registered successor',update['version_action']=='VERSION_REGISTERED')
            r=assess(workspace_id=ws)
            check('Current and historical versions distinguished',r['registered_version_count']==2 and r['current_version_count']==1 and r['historical_version_count']==1 and r['invalid_version_source_count']==0)
            args=dict(workspace_id=ws,source_type=synthetic['source_type'],source_id=synthetic['source_id'])
            for doc,digest,role,eligible in [(old_version['document_ids'][0],old_version['content_hash'],'HISTORICAL',False),(successor_doc,successor_hash,'CURRENT',True)]:
                kwargs=dict(args,document_id=doc,content_hash=digest)
                r=lc.evaluate_source_semantic_readiness(**kwargs)
                check('Exact '+role+' version decision',r['version_role']==role and r['eligible'] is eligible and r==original_readiness(**kwargs))
                if role=='HISTORICAL': check('Historical reason retained','HISTORICAL_SOURCE_VERSION' in r['reasons'])
            foreign=copy.deepcopy(template); foreign['workspace_id']='ws_cf44b6_foreign'; p=write(ws,foreign); before=fp(p)
            reject('Foreign registry rejected',lambda:assess(workspace_id=ws),'LIFECYCLE_REGISTRY_OWNERSHIP_MISMATCH')
            reject('Foreign registry rejected in snapshot',lambda:wg.build_workspace_state_snapshot(ws),'LIFECYCLE_REGISTRY_OWNERSHIP_MISMATCH')
            check('Foreign bytes retained',fp(p)==before)
            p.write_text('{"invalid":',encoding='utf-8'); before=fp(p)
            reject('Malformed registry rejected',lambda:assess(workspace_id=ws),'LIFECYCLE_REGISTRY_INVALID')
            check('Malformed bytes retained',fp(p)==before)
            p=write(ws,single(copy.deepcopy(base))); before=fp(p)
            # Physical hard-link test on new aggregate reader.
            alias='ws_cf44b6_alias'; alias_path=fixture_path(alias); alias_path.parent.mkdir(parents=True,exist_ok=True)
            os.link(p,alias_path)
            try:
                for owner in (ws,alias): reject('Shared physical registry rejected: '+owner,lambda:assess(workspace_id=owner),'LIFECYCLE_REGISTRY_UNSAFE_PATH')
                check('Shared registry bytes retained',fp(p)==before)
            finally: alias_path.unlink()
            check('Single-link registry remains valid',assess(workspace_id=ws)['eligible_source_count']==1)
            snapshot=wg.build_workspace_state_snapshot(native_ws)
            check('Full native assessment reaches snapshot',snapshot['source_governance']['registered_source_count']==2312)
            combined=wg.run_workspace_open_governance_check(native_ws); state=wg.load_workspace_state(native_ws)
            check('Full assessment reaches health state',state['last_health']['source_governance']['registered_source_count']==2312)
            check('Full assessment reaches persisted snapshot',state['last_snapshot']['source_governance']['eligible_source_count']==2312)
            check('Combined score preserved',combined['health_score']==state['health_score'])
            check('Assessment grants no execution authority',state['last_snapshot']['source_governance']['execution_authority_granted'] is False)
            check('Native registry still unchanged',fp(native_path)==native_before)
    finally:
        os.chdir(original_cwd); guard=False
check('All protected production artifacts unchanged before publication',inventory()==production_before)
for p,before in protected.items(): check('Protected evidence unchanged: '+p.name,fp(p)==before)
for p,raw in originals.items(): check('Original project implementation still intact: '+p.name,p.read_bytes()==raw and p.stat().st_mtime_ns==original_stats[p].st_mtime_ns)
print('\n--- VERIFIED BACKUP AND PUBLICATION ---')
backup=Path(tempfile.mkdtemp(prefix='linkcraftor_cf44b6_backup_'))
for p,raw in originals.items():
    (backup/p.name).write_bytes(raw); check('Verified backup: '+p.name,(backup/p.name).read_bytes()==raw)

def publish(p,raw):
    fd,n=tempfile.mkstemp(prefix='.cf44b6_',suffix='.tmp',dir=p.parent); stage=Path(n)
    try:
        with os.fdopen(fd,'wb') as f: f.write(raw); f.flush(); os.fsync(f.fileno())
        if stage.read_bytes()!=raw: raise RuntimeError('Staging verification failed')
        os.replace(stage,p)
    finally:
        if stage.exists(): stage.unlink()

published=[]
try:
    for p,payload in payloads.items():
        if p.read_bytes()!=originals[p] or p.stat().st_mtime_ns!=original_stats[p].st_mtime_ns: raise RuntimeError('Unexpected concurrent implementation change: '+str(p))
        published.append(p); publish(p,payload)
        check('Exact tested candidate published: '+p.name,p.read_bytes()==payload)
    check('All protected production artifacts unchanged after publication',inventory()==production_before)
    for p,before in protected.items(): check('Protected evidence retained: '+p.name,fp(p)==before)
except BaseException:
    for p in reversed(published):
        if p.read_bytes()==payloads[p]:
            publish(p,originals[p]); s=original_stats[p]; os.utime(p,ns=(s.st_atime_ns,s.st_mtime_ns))
            if p.read_bytes()!=originals[p]: raise RuntimeError('Rollback failed: '+str(p))
            print('PASS | Original implementation restored:',p.name)
        elif p.read_bytes()!=originals[p]: print('REVIEW | External change; rollback withheld:',p)
    raise
print('\n--- FINAL CF4.4B.2-B.6 ACCOUNTING ---')
print('Successful correction assertions:',passed)
print('B.2-B.5: PASS; B.6: PASS')
print('Implementation files modified: 2; existing functions modified: 4; new functions: 2; new modules: 0')
print('Production data modifications: 0; production jobs submitted: 0')
print('BACKUP DIRECTORY:',backup)
print('Updated successful CF4.4 assertions:',218+passed)
print('Updated successful CF4 assertions:',2739+passed)
print('Updated successful Part C assertions:',6804+passed)
print('STATUS: CF4_4B2_B5_AUTHORITY_INTEGRATION_PASSED')
print('NEXT: CF4_4C_COMBINED_INTEGRATION_REGRESSION')
print('PRODUCTION ACTIVATION: NO-GO')
'@ | python -B -
if ($LASTEXITCODE -ne 0) { throw 'CF4.4B.2-B.6 integration requires review.' }
}
