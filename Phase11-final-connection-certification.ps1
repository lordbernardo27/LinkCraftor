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
    'backend/server/coordination/runtime_integration/runtime_execution_gateway.py': '792a5d6ad3824fc99a7b1ff1939dd2460a442e7a5eea401d791457f7ecdb6548',
    'backend/server/runtime/canonical_job_lifecycle_bridge_v1.py': 'f5d0cbceeddd8318c69216ff519db6b3480f317ed486e6b5bc9cbef69213426e',
    'backend/server/runtime/universal_job_submission.py': '2a2ddff90d2ecdbb866671f66ec0297200fc30af54b2747ab3ebc49db048480a',
    'backend/server/workers/website_raw_html_acquisition_orchestrator.py': '9940d486a39d53f6430b1f99e2eea08316ebcd0a6e411bea71f4d74d32ceff5d',
    'backend/server/pipelines/connect_domain/website_knowledge_pipeline/site_sources_inventory_handoff.py': 'a324c57693f4230352eaa90a1b74ee15332add278b2db1cdaf2121cca509ea79',
    'backend/server/pipelines/connect_domain/linking_target_pipeline/site_sources/stage.py': 'cd43f16b411bb640a5fb02878363ffd2e9ed2c9ab4a88cfc03181a22df7a6a73',
    'backend/server/pipelines/connect_domain/four_pipeline_activation_coordinator.py': '7f1fc58d1e7f64408b1fefb0d2b0bbfe9a001f7cef6bcffb30c0e5bae161d418',
    'backend/server/pipelines/connect_domain/website_knowledge_pipeline/runtime_registration.py': '1e7cd6e0eec00bf6eee21671aec6d857e5973ae53e3a1706f6b958445c27a081',
    'backend/server/routes/files.py': 'ded543bfe049714de5b801250331135db583a4aadc00802c4b14ec6327dabd20',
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
        STAGE=mod('pipelines.connect_domain.linking_target_pipeline.site_sources.stage')
        WK=mod('pipelines.connect_domain.website_knowledge_pipeline.runtime_registration')
        REPO=mod('pipelines.connect_domain.website_knowledge_pipeline.url_inventory_repository')
        def scenario(domain, name):
            response=loop.run_until_complete(post(make_app(),payload(domain,name)))
            if response.status_code!=200: raise RuntimeError(response.text)
            r=response.json()
            check(domain+' actual HTTP confirms four activation interfaces',confirmed(r) and r['ok'] is True and r['connected'] is False and r['connection_status']=='processing')
            f=r['four_pipeline_activation']; states=f['pipelines']
            lt=states['linking_target_pipeline']; wk=states['website_knowledge_pipeline']
            ud=states['uploaded_document_pipeline']; sp=states['smart_phrase_extractor_pipeline']
            dep=f['website_knowledge_dependency']
            check(domain+' 11.13.7 automatic Linking Target submission confirmed',lt['status']=='submitted' and lt['activation_confirmed'] is True and lt['runtime_submitted'] is True)
            check(domain+' 11.13.7 Website Knowledge dependency waiting accurately',wk['status']=='waiting_for_dependency' and wk['activation_confirmed'] is True and all(wk[k] is False for k in ('runtime_submitted','processing_started','processing_complete')) and dep['dependency_reference_validated'] is True and all(dep[k] is False for k in ('dependency_completion_verified','inventory_availability_verified','production_authorized','downstream_release')))
            check(domain+' 11.13.8 input readiness without premature execution',f['input_dependent_pipelines_ready'] is True and all(t['status']=='ready_awaiting_input' and t['activation_confirmed'] is True and all(t[k] is False for k in ('runtime_submitted','processing_started','processing_complete')) for t in (ud,sp)))
            check(domain+' 11.13.11 truthful aggregate status',f['activation_status']=='activation_confirmed' and f['automatic_processing_complete'] is False and r['execution_mode']=='asynchronous' and r['connected'] is False)
            before=snapshot()
            replay=loop.run_until_complete(post(make_app(),payload(domain,name)))
            check(domain+' HTTP replay activation consistent',replay.status_code==200 and replay.json()['workflow_created'] is False and same(r,replay.json()) and snapshot()==before)
            dep=r['four_pipeline_activation']['website_knowledge_dependency']
            predecessor=STORE.load_jobs()[dep['site_sources_job_id']]
            check(domain+' native shared Site Sources job',predecessor.job_id in r['job_ids'] and predecessor.job_type=='site_sources_stage' and predecessor.workspace_id==r['workspace_id'] and len(r['job_ids'])==6 and len(set(r['job_ids']))==6)
            return r['workspace_id'], predecessor, r
        A=run('First workspace HTTP activation',lambda:scenario('example.net','Health Discovery Test'))
        B=run('Second workspace HTTP activation',lambda:scenario('example.org','Second Health Discovery Test'))
        if A and B:
            check('Independent workspace identities',A[0]!=B[0] and A[2]['workflow_id']!=B[2]['workflow_id'] and not set(A[2]['job_ids'])&set(B[2]['job_ids']) and set(STORE.load_jobs())==set(A[2]['job_ids'])|set(B[2]['job_ids']))
        titles=['Healthy eating','Diabetes prevention','Benefits of exercise','Heart health','Healthy sleep']
        text='Healthy eating supports heart health. Regular physical activity and balanced meals support diabetes prevention. Healthy sleep supports everyday wellbeing. Whole grains and fresh vegetables provide dietary fibre. Daily walking can support cardiovascular fitness.'
        def flow(item,domain):
            ws,job,result=item; urls=['https://'+domain+'/'+t.lower().replace(' ','-') for t in titles]; captured={}
            def writer(workspace_id,payload):
                if workspace_id!=ws: raise ValueError('Wrong workspace')
                captured.update(payload)
                p=box/'site_sources_fixtures'/ws; p.mkdir(parents=True,exist_ok=True); (p/'site_sources.json').write_text(json.dumps(payload),encoding='utf8')
            HAND=mod('pipelines.connect_domain.website_knowledge_pipeline.site_sources_inventory_handoff')
            receipts=[]
            def inventory_writer(payload, *, workspace_id, domain):
                if workspace_id!=ws or domain!=expected_domain or payload!=captured:
                    raise ValueError('Site Sources inventory handoff identity or payload mismatch')
                receipt=HAND.persist_website_knowledge_inventory_from_site_sources(payload,workspace_id=workspace_id,domain=domain)
                receipts.append(receipt)
                return receipt
            expected_domain=domain
            stage=STAGE.execute_site_sources_stage(workspace_id=ws,domain=domain,http_get=lambda url:(200,'Sitemap: https://'+domain+'/sitemap.xml','text/plain'),sitemap_expander=lambda url, max_sitemaps:(urls,[]),site_sources_writer=writer,knowledge_inventory_writer=inventory_writer)
            check(domain+' actual Site Sources receives and emits exact URLs',set(stage.discovered_urls)==set(urls) and captured['workspace_id']==ws)
            check(domain+' actual Site Sources invokes native inventory handoff exactly once',len(receipts)==1 and receipts[0].get('persisted') is True and stage.knowledge_inventory_persisted is True)
            receipt=receipts[0]
            fingerprint=receipt['inventory_fingerprint']
            check(domain+' native Website Knowledge inventory created',REPO.inventory_path(ws).is_file() and stage.knowledge_inventory_fingerprint==fingerprint)
            inventory=REPO.load_inventory(ws)
            check(domain+' persisted inventory identity and coverage verified',inventory['workspace_id']==ws and inventory['domain']==domain and inventory['counts']['input_count']==5)
            # Completed predecessor is deliberately seeded, not an authorized worker execution.
            metadata={**dict(job.metadata),'runtime_registration_dispatch':'completed','website_knowledge_inventory_evidence':{'evidence_available':True,'inventory_persisted':True,'workspace_id':ws,'domain':domain,'site_sources_job_id':job.job_id,'inventory_fingerprint':fingerprint}}
            jobs=STORE.load_jobs(); jobs[job.job_id]=replace(jobs[job.job_id],status='completed',metadata=metadata); STORE.save_jobs(jobs)
            r=WK.continue_website_knowledge_from_completed_job_v1(site_sources_job_id=job.job_id)
            check(domain+' actual acquisition submission confirmed',r.get('submission_confirmed') is True and r.get('production_authorized') is False)
            batches=[j for j in STORE.load_jobs().values() if j.workspace_id==ws and j.job_type=='website_connection_batch']; assigned=[u for j in batches for u in j.payload['assigned_urls']]
            check(domain+' exact URLs reach native acquisition jobs',len(assigned)==5 and set(assigned)==set(urls))
            before={j.job_id for j in batches}; WK.continue_website_knowledge_from_completed_job_v1(site_sources_job_id=job.job_id)
            check(domain+' no duplicate acquisition submission',{j.job_id for j in STORE.load_jobs().values() if j.workspace_id==ws and j.job_type=='website_connection_batch'}==before)
        if A: run('First website URL flow',lambda:flow(A,'example.net'))
        if B: run('Second website URL flow',lambda:flow(B,'example.org'))
        def upload():
            from docx import Document
            from starlette.datastructures import UploadFile
            route=mod('routes.files'); high=mod('pipelines.upload_document.uploaded_document_to_highlight_pipeline.coordinator')
            original=high.extract_smart_phrases; seen=[]
            def observe(**kwargs):
                seen.append(kwargs.copy()); return original(**kwargs)
            high.extract_smart_phrases=observe
            try:
                d=Document(); d.add_heading('Healthy eating and heart health',0); d.add_paragraph(text); buf=io.BytesIO(); d.save(buf); buf.seek(0)
                file=UploadFile(filename='Sample Health Article.docx',file=buf)
                result=loop.run_until_complete(route.upload_file(workspace_id=A[0],file=file))
                check('Actual Upload API returns same workspace and document identity',result.get('workspace_id')==A[0] and bool(result.get('document_id')))
                check('Actual uploaded article reaches Smart Phrase Extractor',any(k.get('workspace_id')==A[0] and k.get('doc_id')==result['document_id'] and 'Healthy eating' in (k.get('text','')+' '+k.get('title','')) for k in seen))
                check('Actual upload processing reports success',result.get('ok') is True)
            finally: high.extract_smart_phrases=original
        if A: run('Actual DOCX upload and Smart Phrase handoff',upload)
        def phrase():
            ext=mod('stores.smart_phrase_extractor'); html='<h1>Healthy eating and heart health</h1><p>'+text+'</p>'
            out=ext.extract_smart_phrases(text=text,html=html,title='Healthy eating and heart health',doc_id='phase11_sample_article',workspace_id=A[0],learn_rejections=False)
            check('Actual extractor receives eligible synthetic article and yields candidates',isinstance(out,list) and len(out)>0)
        if A: run('Independent eligible article input',phrase)
    finally:
        try:
            loop.run_until_complete(loop.shutdown_asyncgens())
            loop.run_until_complete(loop.shutdown_default_executor())
        finally:
            loop.close()
            os.open, os.close, os.fdopen = native_open, native_close, native_fdopen
            os.chdir(ROOT)
    if any(hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()!=expected for rel,expected in protected.items()) or source_registry.read_bytes()!=registry_bytes:
        issues.append('Original source or registry changed')
    else:
        print('[INTEGRITY PASS] Original reviewed source and registry unchanged')
    if len(passed)!=33 and not issues: issues.append('Incomplete check coverage')
    print('PASS:',len(passed),'REVIEW:',len(issues),'EXPECTED PASS: 33')
    print('Explicit limitations: isolated native HTTP router and native initial submission; predecessor completion seeded; sitemap expansion and Site Sources writer controlled; website HTML acquisition not executed; production middleware and worker authorization not certified.')
    if not issues:
        for n, label in enumerate(('Connect Domain HTTP connection','Centralized coordinator','Linking Target connection','Website Knowledge connection','Uploaded Document connection','Smart Phrase Extractor connection','Automatic activation and dependency waiting','Input-dependent readiness','Multiple website independence','Duplicate prevention and replay','Accurate activation status','Final regression and reviewed source integrity'),1):
            print('[CERTIFICATION EVIDENCE PASS] 11.13.%d %s'%(n,label))
    print('11.13.1-11.13.12 CERTIFICATION EXERCISE:', 'REVIEW' if issues else 'PASS WITHIN TESTED BOUNDARIES')
    print('11.13.13 FINAL CERTIFICATION GATE: PENDING')
    if issues: raise SystemExit(1)
'@
    $Test | & '.\.venv\Scripts\python.exe' -B -c "import sys; compile(sys.stdin.read(), '<phase11-final-certification>', 'exec'); print('[PASS] Python syntax preflight')"
    if ($LASTEXITCODE -ne 0) { throw 'Syntax preflight failed.' }
    $Test | & '.\.venv\Scripts\python.exe' -B -
    if ($LASTEXITCODE -ne 0) { throw 'Final certification exercise requires review.' }
}
