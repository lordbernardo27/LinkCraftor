& {
    $ErrorActionPreference = 'Stop'
    Set-Location 'C:\Users\HP\Documents\LinkCraftor'
    $ReportDir = Join-Path (Get-Location).Path 'certification_reports\phase6'
    New-Item -ItemType Directory -Path $ReportDir -Force | Out-Null
    $Report = Join-Path $ReportDir ('PHASE6_DEPENDENCY_VERIFICATION_' + (Get-Date -Format 'yyyyMMdd_HHmmss_fff') + '.txt')
    $Test = @'
import asyncio, importlib, io, json, os, shutil, sys, tempfile, traceback
from pathlib import Path
from types import SimpleNamespace
from dataclasses import replace
from uuid import uuid4
ROOT=Path.cwd().resolve()
assert (ROOT/'backend/server/main.py').is_file(), 'Run from LinkCraftor root'
import hashlib
protected = {'backend/server/routes/site_workspace.py': '44b7c5126fcd80cc623bcad34470aa008dbe0f8a51652e319b13cb74d702df52', 'backend/server/pipelines/connect_domain/activation.py': '1ab29f05d1256e8e6f5dd62bb5ead4b8f79e92691256407c3d45f38fe97a75df', 'backend/server/coordination/runtime_integration/runtime_execution_gateway.py': '792a5d6ad3824fc99a7b1ff1939dd2460a442e7a5eea401d791457f7ecdb6548', 'backend/server/runtime/canonical_job_lifecycle_bridge_v1.py': 'f5d0cbceeddd8318c69216ff519db6b3480f317ed486e6b5bc9cbef69213426e', 'backend/server/runtime/universal_job_submission.py': '2a2ddff90d2ecdbb866671f66ec0297200fc30af54b2747ab3ebc49db048480a', 'backend/server/workers/website_raw_html_acquisition_orchestrator.py': '9940d486a39d53f6430b1f99e2eea08316ebcd0a6e411bea71f4d74d32ceff5d', 'backend/server/pipelines/connect_domain/website_knowledge_pipeline/site_sources_inventory_handoff.py': 'a324c57693f4230352eaa90a1b74ee15332add278b2db1cdaf2121cca509ea79', 'backend/server/pipelines/connect_domain/linking_target_pipeline/site_sources/stage.py': 'cd43f16b411bb640a5fb02878363ffd2e9ed2c9ab4a88cfc03181a22df7a6a73', 'backend/server/pipelines/connect_domain/four_pipeline_activation_coordinator.py': '7f1fc58d1e7f64408b1fefb0d2b0bbfe9a001f7cef6bcffb30c0e5bae161d418', 'backend/server/pipelines/connect_domain/website_knowledge_pipeline/runtime_registration.py': '1e7cd6e0eec00bf6eee21671aec6d857e5973ae53e3a1706f6b958445c27a081', 'backend/server/routes/files.py': 'ded543bfe049714de5b801250331135db583a4aadc00802c4b14ec6327dabd20', 'backend/server/pipelines/connect_domain/connection_status_reader_v1.py': 'a042546f7f6adec6e06449ce812b507e0f62aa96d2c3e347d5f7216d8a59eafa', 'backend/server/pipelines/connect_domain/coordinator.py': 'bb49a2d228e0239f981b008798210f182efc2844cfd6b4f6cd39e13a4d03178d', 'backend/server/coordination/workflow_persistence/repository.py': 'e7a8379fabf9047f150e24df4b2b9f138f4ce285c1b3d3ec43dd2f1a454c69db', 'backend/server/runtime/runtime_coordination_gateway.py': 'cbdd2a416bd1245d6c8359ece02e520b1ce28d9a530add41b0ff940ed6707e8d', 'backend/server/routes/connection_status_v1.py': 'db8f80a550c0427ccc2148dad167f1ff39d541914232020fb04c832f9a838beb', 'frontend/public/assets/js/app/api.js': '2762b5783c3aae1c41a2d74da0646216db0b1bf5135b835fdba6bf23af563eb2', 'frontend/public/assets/js/app.js': 'ce5a3a8741e8254fdd34c322dc5ee0cacb5260c02c006bbe76a117578e17cb58'}
observed_paths = (
    'backend/server/orchestration/queue.py',
    'backend/server/orchestration/job_store.py',
    'backend/server/runtime/runtime_registration_dependency_policy.py',
    'backend/server/runtime/runtime_registration_execution_policy.py',
    'backend/server/runtime/runtime_feature_flag_gateway.py',
    'backend/server/runtime/universal_runtime_registration.py',
    'backend/server/main.py',
)
for rel in observed_paths:
    if not (ROOT/rel).is_file(): raise RuntimeError('Required native source missing: '+rel)
    protected.setdefault(rel, hashlib.sha256((ROOT/rel).read_bytes()).hexdigest())
def verify_sources():
    for rel, expected in protected.items():
        if hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()!=expected:
            raise RuntimeError('Source fingerprint changed: '+rel)
verify_sources()
print('[PREFLIGHT PASS] Certified source fingerprints: 18; native sources also fingerprinted',flush=True)
os.environ['LC_DEV_EXISTING_WORKSPACE_REOPEN']='0'
passed=[]; issues=[]
def check(label, condition):
    if not condition: raise RuntimeError(label)
    passed.append(label); print('[PASS]', label, flush=True)
def run(label, fn):
    try: return fn()
    except Exception as exc:
        issues.append(label); print('[REVIEW]', label, type(exc).__name__, str(exc), flush=True); traceback.print_exc()
def mod(name): return importlib.import_module('backend.server.'+name)
with tempfile.TemporaryDirectory(prefix='lc_phase6_dependencies_') as tmp:
    box=Path(tmp).resolve()
    def ignore(path,names):
        return [n for n in names if n in {'data','__pycache__','.git','.env','.venv','node_modules'} or n.startswith('.env') or Path(path,n).is_symlink()]
    import time
    started=time.monotonic(); copy_count=[0]; last=[started]
    def copy_bytes(src,dst):
        result=shutil.copyfile(src,dst)
        copy_count[0]+=1
        now=time.monotonic()
        if now-last[0]>=15 or copy_count[0]%500==0:
            print('[COPY]',copy_count[0],'files;',round(now-started,1),'seconds; last:',Path(src).relative_to(ROOT),flush=True)
            last[0]=now
        return result
    print('[COPY START] One isolated backend source copy; no production data',flush=True)
    shutil.copytree(ROOT/'backend',box/'backend',ignore=ignore,copy_function=copy_bytes)
    print('[COPY DONE]',copy_count[0],'files;',round(time.monotonic()-started,1),'seconds',flush=True)
    for rel, expected in protected.items():
        if rel.startswith('backend/') and hashlib.sha256((box/rel).read_bytes()).hexdigest()!=expected:
            raise RuntimeError('Isolated source mismatch: '+rel)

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
        from fastapi import FastAPI
        import httpx
        ROUTE=mod('routes.site_workspace')
        wr=box/'backend/server/data/coordination/workflows'
        def make_app(with_gateway=True):
            app=FastAPI()
            app.include_router(ROUTE.router)
            if with_gateway:
                app.state.runtime_coordination_gateway=G.RuntimeCoordinationGateway(project_root=box,workflow_root=wr,workflow_repository=G.WorkflowRepository(root=wr))
            return app
        app=make_app()
        paths=[r.path for r in app.routes if getattr(r,'endpoint',None) is ROUTE.connect_domain and 'POST' in getattr(r,'methods',set())]
        if len(paths)!=1: raise RuntimeError('Expected exactly one native POST route')
        route=paths[0]; print('[PREFLIGHT PASS] Actual HTTP route:',route,flush=True)
        def payload(domain, name):
            return dict(workspace_mode='domain',domain=domain,site_url='https://'+domain+'/',workspace_name=name)
        a=payload('example.net','Fictional North Workspace')
        b=payload('example.org','Fictional South Workspace')
        async def post(app, data):
            transport=httpx.ASGITransport(app=app,raise_app_exceptions=True)
            async with httpx.AsyncClient(transport=transport,base_url='http://phase11.test') as client:
                response=await client.post(route,json=data)
                print('[HTTP]',response.status_code,data.get('domain'),flush=True)
                if response.status_code!=200: print(response.text[:1500],flush=True)
                return response
        QUEUE=mod('orchestration.queue')
        DEP=mod('runtime.runtime_registration_dependency_policy')
        FLAGS=mod('runtime.runtime_feature_flag_gateway')
        stages=tuple(t[:-6] for t in required)
        worker='phase6-isolated-queue-verifier'
        results={'6.5': [], '6.6': [], '6.7': []}
        def record(group,label,condition,detail=''):
            status='PASS' if condition else 'FAIL'
            results[group].append({'check':label,'status':status,'detail':str(detail)})
            print('['+status+']',group,label,detail,flush=True)
            return condition
        def blocked(group,label,detail):
            results[group].append({'check':label,'status':'REVIEW','detail':str(detail)})
            print('[REVIEW]',group,label,detail,flush=True)
        def require(group,label,condition,detail=''):
            if not record(group,label,condition,detail): raise RuntimeError(label)
        def policy(jid):
            jobs=STORE.load_jobs(); j=jobs[jid]
            return DEP.evaluate_runtime_registration_stage_dependencies(candidate=j,
                existing_jobs=tuple(jobs.values()),registration=RT.get_runtime_registration(j.job_type),
                registration_resolver=RT.get_runtime_registration)
        def stage_map(receipt):
            jobs=STORE.load_jobs(); mapping={}
            for jid in receipt['job_ids']:
                j=jobs[jid]; c=j.metadata['coordination']; stage=c['stage_id']
                require('6.5','Persisted identity '+receipt['domain']+' / '+stage,
                    stage in stages and stage not in mapping and j.job_id==jid and j.workspace_id==receipt['workspace_id']
                    and c['workflow_id']==receipt['workflow_id'] and c['correlation_id']==receipt['correlation_id']
                    and j.job_type==stage+'_stage' and j.status=='queued')
                mapping[stage]=jid
            require('6.5','Exact six-stage coverage '+receipt['domain'],set(mapping)==set(stages))
            return mapping
        def check_policy(group,label,jid,action,reason=None):
            d=policy(jid); actual=d.action.value
            return record(group,label,actual==action and (reason is None or d.reason==reason),
                'action='+str(actual)+'; reason='+str(d.reason)+'; dependencies='+str(tuple(d.dependency_job_ids)))
        def claim(jid):
            # Only the real native queue, restricted to one isolated fictional job.
            return QUEUE.dequeue_job(worker_id=worker,allowed_job_ids=frozenset({jid}))
        def check_unclaimed(label,jid):
            before=STORE.get_job(jid)
            got=claim(jid)
            after=STORE.get_job(jid)
            return record('6.7',label,got is None and before.status=='queued' and after.status=='queued'
                and before.metadata==after.metadata, 'returned='+str(None if got is None else got.job_id)+'; persisted='+after.status)
        async def exercise():
            xr=await post(app,a); yr=await post(app,b)
            require('6.5','Two native HTTP activations',xr.status_code==200 and yr.status_code==200)
            x,y=xr.json(),yr.json()
            require('6.5','Independent workflows and workspaces',x['workspace_id']!=y['workspace_id'] and x['workflow_id']!=y['workflow_id'])
            xm,ym=stage_map(x),stage_map(y)
            require('6.5','No duplicate or shared runtime identity',len(set(xm.values())|set(ym.values()))==12)
            for m in (xm,ym):
                for i,s in enumerate(stages):
                    d=policy(m[s]); expected=() if i==0 else (m[stages[i-1]],)
                    require('6.5','Exact persisted predecessor '+s+' / '+STORE.get_job(m[s]).workspace_id,
                        tuple(d.dependency_job_ids)==expected,
                        'expected='+str(expected)+'; actual='+str(tuple(d.dependency_job_ids)))
            # Confirm the actual queue still calls the existing native dependency policy.
            qsrc=inspect.getsource(QUEUE.dequeue_job)
            require('6.6','Native queue dependency-policy call present',
                'evaluate_runtime_registration_stage_dependencies(' in qsrc and 'RuntimeRegistrationDependencyAction.DEFER' in qsrc)
            for m in (xm,ym):
                check_policy('6.6','Root policy admits '+STORE.get_job(m[stages[0]]).workspace_id,m[stages[0]],'admit')
                for s in stages[1:]:
                    check_policy('6.6','Incomplete predecessor defers '+s+' / '+STORE.get_job(m[s]).workspace_id,m[s],'defer','dependency_not_succeeded')
            # Missing and failed predecessor cases use only isolated persisted test fixtures.
            saved=STORE.load_jobs()
            try:
                STORE.save_jobs({k:v for k,v in saved.items() if k!=ym[stages[0]]})
                check_policy('6.6','Missing exact predecessor cannot be substituted by other workspace',ym[stages[1]],'defer','dependency_job_missing')
            finally: STORE.save_jobs(saved)
            saved=STORE.load_jobs()
            try:
                STORE.update_job_status(ym[stages[0]],'failed',metadata={'phase6_test_fixture':True})
                check_policy('6.6','Persisted failed predecessor defers successor',ym[stages[1]],'defer','dependency_not_succeeded')
            finally: STORE.save_jobs(saved)
            # Do not override flags, grants, worker scopes, registration policies or claim checks.
            # No actual handler is invoked. A claim is an isolated state transition only.
            try:
                enabled=FLAGS.runtime_queue_claims_enabled(worker_id=worker)
                print('[NATIVE QUEUE FLAG]',repr(enabled),flush=True)
            except Exception as exc:
                enabled=False
                blocked('6.7','Native claim availability',type(exc).__name__+': '+str(exc))
            queue_testable=enabled is True
            if queue_testable:
                try:
                    # Positive control FIRST: an actual root claim must succeed.
                    root=claim(xm[stages[0]])
                    queue_testable=root is not None and root.job_id==xm[stages[0]] and STORE.get_job(xm[stages[0]]).status=='running'
                    if queue_testable:
                        record('6.7','Root positive control: native atomic queue claim',True)
                    else:
                        blocked('6.7','Root positive control','Native queue did not admit the fictional root; no dependency enforcement inferred')
                except PermissionError as exc:
                    queue_testable=False
                    blocked('6.7','Root positive control','Existing authority restriction: '+str(exc))
            else:
                blocked('6.7','Actual queue claims','Native claim flag is not enabled; no configuration or authorization override applied')
            # Exercise native queue and policy together if native admission is available.
            # Completion is explicitly simulated in the isolated job store, never by running handlers.
            if queue_testable:
                try:
                    for i,s in enumerate(stages):
                        jid=xm[s]
                        if i>0:
                            got=claim(jid)
                            if not record('6.7','Eligible stage claims only after predecessor completion: '+s,
                                got is not None and got.job_id==jid and STORE.get_job(jid).status=='running'):
                                blocked('6.7','Remaining queue sequence','Eligible claim did not succeed; stop claiming')
                                queue_testable=False; break
                        for later in stages[i+1:]:
                            if not check_unclaimed('Premature claim blocked: '+later+' while '+s+' running',xm[later]):
                                raise RuntimeError('Unexpected premature claim; stop isolated queue exercise')
                        STORE.update_job_status(jid,'completed',metadata={'phase6_test_fixture':True,'phase6_completion_simulated':True})
                        if i+1<len(stages):
                            check_policy('6.6','Completed predecessor admits next '+stages[i+1],xm[stages[i+1]],'admit')
                    if queue_testable:
                        record('6.7','All six isolated stages claimed in dependency order',all(STORE.get_job(xm[s]).status=='completed' for s in stages))
                        # Keep the other workflow queued. Its downstream job cannot use alpha's completion.
                        check_unclaimed('Other workflow successor remains blocked',ym[stages[1]])
                except PermissionError as exc:
                    queue_testable=False
                    blocked('6.7','Queue sequence','Existing authority restriction: '+str(exc))
            if not queue_testable:
                # Independently verify policy release using beta; do not pretend queue claims occurred.
                for i,s in enumerate(stages[:-1]):
                    j=STORE.get_job(ym[s])
                    if j.status!='queued':
                        blocked('6.6','Policy progression','Unexpected fixture state '+str(j.status)); break
                    STORE.update_job_status(ym[s],'completed',metadata={'phase6_test_fixture':True,'phase6_completion_simulated':True})
                    check_policy('6.6','Simulated persisted completion releases '+stages[i+1],ym[stages[i+1]],'admit')
            else:
                record('6.7','Independent workspace remains entirely queued',all(STORE.get_job(ym[s]).status=='queued' for s in stages))
            print('[SCOPE] No registered stage handler, real website, production worker or production grant was used.',flush=True)
        try:
            loop.run_until_complete(exercise())
        except Exception as exc:
            issues.append(str(exc)); print('[REVIEW] Exercise stopped:',type(exc).__name__,str(exc),flush=True); traceback.print_exc()
        finally:
            for group,checks in results.items():
                counts={k:sum(c['status']==k for c in checks) for k in ('PASS','FAIL','REVIEW')}
                disposition='PASS' if checks and not counts['FAIL'] and not counts['REVIEW'] and not issues else ('FAIL' if counts['FAIL'] else 'REVIEW')
                if group=='6.6' and disposition=='PASS' and any(c['status']!='PASS' for c in results['6.7']):
                    disposition='POLICY_PASS_QUEUE_REVIEW'
                print('[SECTION]',group,disposition,counts,flush=True)
            print('PHASE6_RESULTS_JSON',json.dumps({'checks':results,'errors':issues,'production_execution_authorized':False,'simulated_completions':True}),flush=True)
    finally:
        try:
            loop.run_until_complete(loop.shutdown_asyncgens())
            loop.run_until_complete(loop.shutdown_default_executor())
        finally:
            loop.close()
            os.open, os.close, os.fdopen = native_open, native_close, native_fdopen
            os.chdir(ROOT)
    verify_sources()
    if source_registry.read_bytes()!=registry_bytes: raise RuntimeError('Original registry changed')
    print('[PASS] Original protected sources and runtime registration unchanged',flush=True)
    if issues or any(c['status']!='PASS' for cs in results.values() for c in cs) or not all(results.values()):
        print('6.5-6.7 CONSOLIDATED RUNTIME VERIFICATION: REVIEW',flush=True)
        raise SystemExit(1)
    print('6.5-6.7 CONSOLIDATED RUNTIME VERIFICATION: PASS_WITHIN_TESTED_SCOPE',flush=True)
    print('PRODUCTION WORKER EXECUTION: NOT PERFORMED',flush=True)
'@
    $Test | & '.\.venv\Scripts\python.exe' -u -B - | Tee-Object -FilePath $Report
    $Code = $LASTEXITCODE
    Write-Host "REPORT: $Report"
    if ($Code -ne 0) { throw 'Phase 6 dependency verification requires review; inspect section results. No implementation patch applied.' }
}
