& {
    $ErrorActionPreference = 'Stop'
    $Test = @'
import asyncio, importlib, io, json, os, shutil, sys, tempfile, traceback
from pathlib import Path
from types import SimpleNamespace
from dataclasses import replace
from uuid import uuid4
ROOT=Path.cwd().resolve()
assert (ROOT/'backend/server/main.py').is_file(), 'Run from LinkCraftor root'
passed=[]; issues=[]
def check(label, condition):
    if not condition: raise RuntimeError(label)
    passed.append(label); print('[PASS]', label, flush=True)
def run(label, fn):
    try: return fn()
    except Exception as exc:
        issues.append(label); print('[REVIEW]', label, type(exc).__name__, str(exc), flush=True); traceback.print_exc()
def mod(name): return importlib.import_module('backend.server.'+name)
with tempfile.TemporaryDirectory(prefix='lc_phase11_flow_') as tmp:
    box=Path(tmp).resolve()
    def ignore(path,names):
        return [n for n in names if n in {'data','__pycache__','.git','.env','.venv','node_modules'} or n.startswith('.env') or Path(path,n).is_symlink()]
    shutil.copytree(ROOT/'backend',box/'backend',ignore=ignore)
    # Copy only canonical registration configuration, not customer records.
    registry_rel=Path('backend/server/data/runtime/universal_runtime_registration/runtime_registration_registry.json')
    source_registry=ROOT/registry_rel
    if not source_registry.is_file():
        raise RuntimeError('PREFLIGHT: canonical registry absent in original repository: '+str(source_registry))
    registry_bytes=source_registry.read_bytes()
    registry_doc=json.loads(registry_bytes.decode('utf-8-sig'))
    required=tuple(stage+'_stage' for stage in ('connect_domain','site_sources','url_cleaner','site_pages','live_domain_target_pool','active_target_set'))
    records=registry_doc.get('registrations',[])
    if not isinstance(records,list) or any(not isinstance(r,dict) for r in records):
        raise RuntimeError('PREFLIGHT: invalid original registry record structure')
    counts={name:sum(r.get('job_type')==name for r in records) for name in required}
    for name,count in counts.items():
        print('[REGISTRY SOURCE]',name,'count:',count,flush=True)
    if any(count!=1 for count in counts.values()):
        raise RuntimeError('PREFLIGHT: original registry does not contain exactly one of every required registration')
    isolated_registry=box/registry_rel
    isolated_registry.parent.mkdir(parents=True,exist_ok=True)
    isolated_registry.write_bytes(registry_bytes)
    assert isolated_registry.read_bytes()==registry_bytes
    print('[PREFLIGHT PASS] Exact original runtime registry copied; no customer data copied',flush=True)
    os.chdir(box); sys.path.insert(0,str(box)); sys.dont_write_bytecode=True
    def bounded(p):
        if isinstance(p,int): raise PermissionError('Writable descriptor not allowed')
        p=Path(os.fsdecode(p)).resolve()
        if p!=box and box not in p.parents: raise PermissionError('Outside simulation: '+str(p))
    # Track descriptors returned by path-checked os.open (including mkstemp).
    # Permit fdopen only for a tracked, still-identical sandbox file.
    native_open, native_close, native_fdopen = os.open, os.close, os.fdopen
    tracked_fds = {}
    permitted_fdopens = set()
    def identity(fd):
        st=os.fstat(fd)
        return (st.st_dev, st.st_ino)
    def tracked_open(path, flags, *args, **kwargs):
        writable=bool(flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
        if writable:
            if kwargs.get('dir_fd') is not None:
                raise PermissionError('Writable dir_fd not supported in simulation')
            bounded(path)
        fd=native_open(path,flags,*args,**kwargs)
        tracked_fds.pop(fd,None)
        if writable:
            tracked_fds[fd]=identity(fd)
        return fd
    def tracked_close(fd):
        tracked_fds.pop(fd,None)
        return native_close(fd)
    def tracked_fdopen(fd, *args, **kwargs):
        mode=args[0] if args else kwargs.get('mode','r')
        writable=any(c in mode for c in 'wax+')
        if not writable:
            return native_fdopen(fd,*args,**kwargs)
        if fd not in tracked_fds or identity(fd)!=tracked_fds[fd]:
            raise PermissionError('Unverified writable descriptor')
        permitted_fdopens.add(fd)
        try:
            return native_fdopen(fd,*args,**kwargs)
        finally:
            permitted_fdopens.discard(fd)
            tracked_fds.pop(fd,None)
    def audit(event,args):
        if event=='open':
            p,mode,flags=args
            if (isinstance(mode,str) and any(c in mode for c in 'wax+')) or (isinstance(flags,int) and flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)):
                if isinstance(p,int):
                    if p not in permitted_fdopens or p not in tracked_fds or identity(p)!=tracked_fds[p]:
                        raise PermissionError('Unverified writable descriptor')
                else: bounded(p)
        elif event in {'os.mkdir','os.remove','os.rmdir','os.chmod','os.utime','os.truncate'}: bounded(args[0])
        elif event in {'os.rename','os.replace'}: bounded(args[0]); bounded(args[1])
        elif event=='os.link':
            src,dst,src_dir_fd,dst_dir_fd=args
            if src_dir_fd not in (None,-1) or dst_dir_fd not in (None,-1):
                raise PermissionError('Hard link dir_fd not supported in simulation')
            bounded(src); bounded(dst)
            if not Path(src).is_file() or Path(src).is_symlink():
                raise PermissionError('Hard link source must be a regular sandbox file')
        elif event in {'socket.connect','socket.getaddrinfo','socket.bind','subprocess.Popen','os.system','os.symlink'}: raise PermissionError('Simulation boundary: '+event)
    # Windows asyncio needs its private local socket pair during initialization.
    # Create it before the audit hook; subsequent network operations remain blocked.
    loop=asyncio.new_event_loop()
    sys.addaudithook(audit)
    os.open, os.close, os.fdopen = tracked_open, tracked_close, tracked_fdopen
    try:
        ACT=mod('pipelines.connect_domain.activation')
        CO=mod('pipelines.connect_domain.coordinator')
        STORE=mod('orchestration.job_store')
        STORE.DATA_DIR=box/'backend/server/data/orchestration'; STORE.JOBS_FILE=STORE.DATA_DIR/'jobs.json'; STORE.EVENTS_FILE=STORE.DATA_DIR/'job_events.json'; STORE.DATA_DIR.mkdir(parents=True,exist_ok=True)
        import hashlib, inspect
        RT=mod('runtime.universal_runtime_registration')
        MAN=mod('pipelines.connect_domain.manifest')
        if Path(RT.REGISTRY_PATH).resolve()!=isolated_registry.resolve():
            raise RuntimeError('PREFLIGHT: runtime registry path is not isolated')
        receipt=RT.load_persisted_runtime_registrations(force=True)
        print('Native registry load receipt:',receipt,flush=True)
        if receipt.get('ok') is not True or receipt.get('reason')!='registry_loaded':
            raise RuntimeError('PREFLIGHT: canonical registration load failed')
        for name in required:
            reg=RT.get_runtime_registration(name)
            if not reg:
                raise RuntimeError('PREFLIGHT: native registration missing: '+name)
            print('[PREFLIGHT PASS] Native registration:',name,flush=True)
        manifest=MAN.build_connected_domain_pipeline_manifest(workflow_id='phase11_batch_a_preflight')
        if tuple(manifest.stage_job_types)!=required or not manifest.planning_certification.is_certified:
            raise RuntimeError('PREFLIGHT: native manifest incomplete')
        print('[PREFLIGHT PASS] Actual six-stage manifest and planning certification',flush=True)
        if STORE.load_jobs():
            raise RuntimeError('PREFLIGHT: isolated job store is not empty')
        print('[PREFLIGHT PASS] Isolated job store empty',flush=True)
        G=mod('runtime.runtime_coordination_gateway')
        C=mod('pipelines.connect_domain.four_pipeline_activation_coordinator')
        WK=mod('pipelines.connect_domain.website_knowledge_pipeline.runtime_registration')
        wr=box/'backend/server/data/coordination/workflows'
        gateway=G.RuntimeCoordinationGateway(project_root=box,workflow_root=wr,workflow_repository=G.WorkflowRepository(root=wr))
        bridge=ACT._coordinate_four_pipeline_activation_v1
        captured={}
        def observe(**kwargs):
            captured.update(kwargs)
            return bridge(**kwargs)
        ACT._coordinate_four_pipeline_activation_v1=observe
        try:
            first=ACT.activate_connected_domain_pipeline(runtime_gateway=gateway,domain='example.net',site_url='https://example.net/',workspace_name='Batch B Safety Test')
        finally:
            ACT._coordinate_four_pipeline_activation_v1=bridge
        baseline=first['four_pipeline_activation']
        if baseline['confirmed_pipeline_count']!=4 or len(STORE.load_jobs())!=6 or not captured:
            raise RuntimeError('PREFLIGHT: actual activation baseline failed')
        intent=captured['intent']; sub=captured['canonical_submission']
        context=C.FourPipelineActivationContext(workspace_id=intent.workspace_id,workspace_name=intent.workspace_name,domain=intent.domain,site_url=intent.site_url,workflow_id=intent.workflow_id)
        snapshot={p.relative_to(box).as_posix():p.read_bytes() for p in (box/'backend/server/data').rglob('*.json')}
        names=('linking_target_pipeline','website_knowledge_pipeline','uploaded_document_pipeline','smart_phrase_extractor_pipeline')
        args=('linking_target_activation','website_knowledge_activation','uploaded_document_readiness','smart_phrase_readiness')
        def partial(r, count):
            return r['confirmed_pipeline_count']==count and r['all_pipelines_activated'] is False and r['activation_status']==('partial_activation' if count else 'activation_unconfirmed') and r['automatic_processing_complete'] is False
        def missing_stage():
            bad=SimpleNamespace(workflow_id=sub.workflow_id,correlation_id=sub.correlation_id,stage_ids=tuple(s for s in sub.stage_ids if s!='site_sources'),job_ids=tuple(j for s,j in zip(sub.stage_ids,sub.job_ids) if s!='site_sources'),evidence=sub.evidence,submission_result=sub.submission_result)
            r=bridge(intent=intent,canonical_submission=bad)
            check('B01 11.10.5 missing Site Sources cannot confirm WK',r['pipelines'][names[1]]['activation_confirmed'] is False and r['pipelines'][names[1]]['runtime_submitted'] is not True and r['website_knowledge_dependency']['dependency_reference_validated'] is False)
            check('B02 11.10.5 malformed canonical evidence blocks both automatic confirmations',partial(r,2) and r['pipelines'][names[0]]['activation_confirmed'] is False)
            check('B03 11.10.6 independent input readiness preserved',all(r['pipelines'][n]==baseline['pipelines'][n] for n in names[2:]))
        run('Missing dependency evidence',missing_stage)
        def predecessor():
            for label,jid in [('B04 missing predecessor','missing_'+uuid4().hex),('B05 queued predecessor',baseline['website_knowledge_dependency']['site_sources_job_id'])]:
                try:
                    WK.continue_website_knowledge_from_completed_job_v1(site_sources_job_id=jid)
                except (ValueError,RuntimeError,KeyError) as exc:
                    print('Rejected:',type(exc).__name__,str(exc),flush=True)
                    check(label, set(STORE.load_jobs())==set(first['job_ids']))
                else:
                    raise RuntimeError(label+' unexpectedly returned')
        run('Native continuation rejection',predecessor)
        def failure(index):
            calls=[]
            def fail(**kwargs):
                calls.append(kwargs['activation_reference']); raise RuntimeError('Controlled activation failure')
            r=bridge(intent=intent,canonical_submission=sub,**{args[index]:fail})
            state=r['pipelines'][names[index]]
            check('B%02d 11.10.6 %s failure isolated'%(6+2*index,names[index]),len(calls)==1 and state['activation_confirmed'] is False and state['processing_started'] is None and state['runtime_submitted'] is None and bool(state['error_code']) and all(r['pipelines'][n]==baseline['pipelines'][n] for n in names if n!=names[index]))
            check('B%02d 11.10.7 accurate three-of-four reporting'%(7+2*index),partial(r,3) and r['input_dependent_pipelines_ready']==(index<2))
        for i in range(4): run('Controlled failure '+names[i],lambda i=i:failure(i))
        def no_authorities():
            r=C.activate_four_pipelines_v1(context=context)
            check('B14 11.10.7 zero confirmations reported accurately',partial(r,0) and all(s['activation_confirmed'] is False and s['runtime_submitted'] is False for s in r['pipelines'].values()))
        run('Missing authorities',no_authorities)
        def invalid_response():
            def bad(**kwargs):
                return dict(workspace_id='wrong_workspace',domain=intent.domain,workflow_id=intent.workflow_id,pipeline=names[1],activation_reference=kwargs['activation_reference'],status='submitted',activation_confirmed=True,processing_started=False,processing_complete=False,runtime_submitted=True)
            r=bridge(intent=intent,canonical_submission=sub,website_knowledge_activation=bad)
            check('B15 11.10.7 invalid authority response cannot claim success',partial(r,3) and r['pipelines'][names[1]]['runtime_submitted'] is not True)
        run('Invalid response',invalid_response)
        def recovery():
            check('B16 normal bridge replay restores confirmed state',bridge(intent=intent,canonical_submission=sub)==baseline)
            after={p.relative_to(box).as_posix():p.read_bytes() for p in (box/'backend/server/data').rglob('*.json')}
            check('B17 negative scenarios preserve all persisted JSON bytes',after==snapshot)
        run('Replay and persistence',recovery)
    finally:
        try:
            loop.run_until_complete(loop.shutdown_asyncgens())
            loop.run_until_complete(loop.shutdown_default_executor())
        finally:
            loop.close()
            os.open, os.close, os.fdopen = native_open, native_close, native_fdopen
            os.chdir(ROOT)
    print('BATCH B PASS:',len(passed),'REVIEW:',len(issues),'EXPECTED PASS: 17')
    print('Scope: native initial submission, missing/queued predecessor rejection, controlled authority failures and bridge reporting; no workers or HTTP execution. Fault injection does not certify downstream engine failure recovery.')
    if source_registry.read_bytes()!=registry_bytes: raise RuntimeError('Original registry changed')
    if len(passed)!=17 or issues: raise SystemExit(1)
    print('BATCH B: PASS WITHIN TESTED BOUNDARIES')
'@
    $Test | & '.\.venv\Scripts\python.exe' -B -c "import sys; compile(sys.stdin.read(), '<phase11-batch-b>', 'exec'); print('[PASS] Python syntax preflight')"
    if ($LASTEXITCODE -ne 0) { throw 'Syntax preflight failed.' }
    $Test | & '.\.venv\Scripts\python.exe' -B -
    if ($LASTEXITCODE -ne 0) { throw 'Batch B requires review.' }
}
