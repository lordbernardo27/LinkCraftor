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
import hashlib
protected = {
    'backend/server/routes/site_workspace.py': '44b7c5126fcd80cc623bcad34470aa008dbe0f8a51652e319b13cb74d702df52',
    'backend/server/pipelines/connect_domain/activation.py': '1ab29f05d1256e8e6f5dd62bb5ead4b8f79e92691256407c3d45f38fe97a75df',
}
for rel, expected in protected.items():
    if hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()!=expected:
        raise RuntimeError('Source fingerprint changed: '+rel)
    print('[PREFLIGHT PASS] Reviewed source:',rel)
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
        def snapshot():
            return {p.relative_to(box).as_posix():p.read_bytes() for p in (box/'backend/server/data').rglob('*.json')}
        def profile(r):
            return json.loads((box/'backend/server/data/workspaces'/r['workspace_id']/'workspace_profile.json').read_text(encoding='utf-8-sig'))
        def confirmed(r):
            f=r['four_pipeline_activation']
            return f['confirmed_pipeline_count']==4 and f['all_pipelines_activated'] is True and f['workspace_id']==r['workspace_id'] and f['domain']==r['domain'] and f['workflow_id']==r['workflow_id'] and f['automatic_processing_complete'] is False
        def same(a,b):
            return all(a[k]==b[k] for k in ('workspace_id','domain','workflow_id','correlation_id','job_ids','four_pipeline_activation'))
        async def exercise():
            initial=snapshot()
            bad=await post(app,{**a,'workspace_mode':'upload'})
            check('H01 11.11.4 invalid mode rejected',bad.status_code==400 and snapshot()==initial)
            bad=await post(app,{**a,'site_url':'https://example.org/'})
            check('H02 11.11.4 conflicting host rejected',bad.status_code==400 and snapshot()==initial)
            missing=await post(make_app(False),a)
            check('H03 11.11.4 missing gateway rejected',missing.status_code==503 and snapshot()==initial)
            responses=await asyncio.gather(post(app,a),post(app,a))
            check('H04 11.11.4 concurrent native HTTP requests succeed',all(r.status_code==200 for r in responses))
            x,y=[r.json() for r in responses]
            check('H05 11.10.8 one workflow creation',sum(r['workflow_created'] is True for r in (x,y))==1 and same(x,y))
            check('H06 11.10.8 six unique native jobs',len(x['job_ids'])==6 and len(set(x['job_ids']))==6 and set(STORE.load_jobs())==set(x['job_ids']))
            check('H07 11.11.4 correct four-pipeline response',confirmed(x) and x['ok'] is True and x['connected'] is False and x['connection_status']=='processing')
            first_profile=profile(x)
            check('H08 11.10.8 native workspace persisted',first_profile['workspace_id']==x['workspace_id'] and first_profile['domain']=='example.net')
            before=snapshot()
            replay=await post(make_app(),a)
            check('H09 11.11.11 fresh gateway reconnection succeeds',replay.status_code==200)
            z=replay.json()
            check('H10 11.10.8 replay reuses canonical state',z['workflow_created'] is False and same(x,z))
            check('H11 11.11.11 replay preserves persisted JSON',snapshot()==before)
            second=await post(make_app(),b)
            check('H12 11.10.9 independent domain succeeds',second.status_code==200)
            q=second.json()
            check('H13 11.10.9 distinct workspace and workflow',q['domain']=='example.org' and q['workspace_id']!=x['workspace_id'] and q['workflow_id']!=x['workflow_id'] and q['correlation_id']!=x['correlation_id'] and q['workflow_created'] is True)
            check('H14 11.10.9 distinct six jobs per domain',len(q['job_ids'])==6 and len(set(q['job_ids']))==6 and not set(x['job_ids'])&set(q['job_ids']) and set(STORE.load_jobs())==set(x['job_ids'])|set(q['job_ids']))
            check('H15 11.10.9 independent activation and profile',confirmed(q) and profile(q)['domain']=='example.org' and profile(q)['workspace_id']==q['workspace_id'] and profile(x)==first_profile)
            dep1=x['four_pipeline_activation']['website_knowledge_dependency']; dep2=q['four_pipeline_activation']['website_knowledge_dependency']
            check('H16 11.10.9 distinct website knowledge dependencies',dep1['site_sources_job_id'] in x['job_ids'] and dep2['site_sources_job_id'] in q['job_ids'] and dep1['site_sources_job_id']!=dep2['site_sources_job_id'] and dep1['inventory_source_is_filtered_site_pages'] is False and dep2['inventory_source_is_filtered_site_pages'] is False)
            before=snapshot()
            rr=await asyncio.gather(post(make_app(),a),post(make_app(),b))
            check('H17 11.11.11 both sites independently reconnect',all(r.status_code==200 for r in rr) and all(r.json()['workflow_created'] is False for r in rr) and same(x,rr[0].json()) and same(q,rr[1].json()))
            check('H18 11.11.11 both replays preserve persisted JSON',snapshot()==before)
        run('HTTP functional verification',lambda:loop.run_until_complete(exercise()))
    finally:
        try:
            loop.run_until_complete(loop.shutdown_asyncgens())
            loop.run_until_complete(loop.shutdown_default_executor())
        finally:
            loop.close()
            os.open, os.close, os.fdopen = native_open, native_close, native_fdopen
            os.chdir(ROOT)
    print('HTTP AND RECONNECTION PASS:',len(passed),'REVIEW:',len(issues),'EXPECTED PASS: 18')
    print('Scope: native router via isolated in-process ASGI HTTP, native runtime gateway and persistence. No production app middleware, worker execution, customer authorization, or browser UI certification.')
    for rel, expected in protected.items():
        if hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()!=expected: raise RuntimeError('Original source changed: '+rel)
    if source_registry.read_bytes()!=registry_bytes: raise RuntimeError('Original registry changed')
    if len(passed)!=18 or issues: raise SystemExit(1)
    print('11.10.8 / 11.10.9 / 11.11.4 / 11.11.11: ROUTER-SCOPE PASS')
'@
    $Test | & '.\.venv\Scripts\python.exe' -B -c "import sys; compile(sys.stdin.read(), '<phase11-http-reconnection>', 'exec'); print('[PASS] Python syntax preflight')"
    if ($LASTEXITCODE -ne 0) { throw 'Syntax preflight failed.' }
    $Test | & '.\.venv\Scripts\python.exe' -B -
    if ($LASTEXITCODE -ne 0) { throw 'HTTP and reconnection verification requires review.' }
}
