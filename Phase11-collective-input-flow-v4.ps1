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
        STAGE=mod('pipelines.connect_domain.linking_target_pipeline.site_sources.stage')
        WK=mod('pipelines.connect_domain.website_knowledge_pipeline.runtime_registration')
        REPO=mod('pipelines.connect_domain.website_knowledge_pipeline.url_inventory_repository')
        STORE=mod('orchestration.job_store')
        STORE.DATA_DIR=box/'backend/server/data/orchestration'; STORE.JOBS_FILE=STORE.DATA_DIR/'jobs.json'; STORE.EVENTS_FILE=STORE.DATA_DIR/'job_events.json'; STORE.DATA_DIR.mkdir(parents=True,exist_ok=True)
        def scenario(domain, name):
            ws='ws_test_'+uuid4().hex; wf='workflow_'+ws; corr='correlation_'+ws
            url='https://'+domain
            profile=dict(workspace_id=ws,workspace_name=name,workspace_mode='domain',domain=domain,site_url=url)
            path=Path('backend/server/data/workspaces')/ws; path.mkdir(parents=True); (path/'workspace_profile.json').write_text(json.dumps(profile),encoding='utf8')
            intent=SimpleNamespace(**{k:v for k,v in profile.items() if k!='workspace_mode'},workflow_id=wf,correlation_id=corr)
            predecessor=STORE.create_job(workspace_id=ws,job_type='site_sources_stage',payload={'workspace_id':ws,'domain':domain},metadata={'coordination':{'workflow_id':wf,'correlation_id':corr,'workflow_type':'connect_domain','stage_id':'site_sources'},'isolated_test_fixture':True})
            stages=tuple(ACT.CONNECTED_DOMAIN_STAGE_IDS); jobs=tuple(predecessor.job_id if s=='site_sources' else 'simulated_'+ws+'_'+s for s in stages)
            evidence=dict(connection='runtime_workflow_submission_connection_v1',canonical_bridge='bridge_execution_plan_to_runtime',canonical_mapper='map_runtime_handoffs_to_job_requests',canonical_submitter='submit_runtime_execution_wave',canonical_correlation='WorkflowJobCorrelationRegistry',direct_handler_dispatch=False,second_queue_created=False,second_registry_created=False,second_submitter_created=False)
            sub=SimpleNamespace(workflow_id=wf,correlation_id=corr,stage_ids=stages,job_ids=jobs,evidence=evidence,submission_result=SimpleNamespace(workflow_id=wf,stage_ids=stages,job_ids=jobs))
            result=ACT._coordinate_four_pipeline_activation_v1(intent=intent,canonical_submission=sub)
            check(domain+' actual bridge confirms four activation interfaces',result['confirmed_pipeline_count']==4)
            check(domain+' replay activation consistent',result==ACT._coordinate_four_pipeline_activation_v1(intent=intent,canonical_submission=sub))
            check(domain+' shared Site Sources job',result['website_knowledge_dependency']['site_sources_job_id']==predecessor.job_id)
            return ws, predecessor, result
        A=run('First workspace activation',lambda:scenario('example.com','Health Discovery Test'))
        B=run('Second workspace activation',lambda:scenario('example.org','Second Health Discovery Test'))
        if A and B:
            check('Independent workspace identities',A[0]!=B[0])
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
        if A: run('First website URL flow',lambda:flow(A,'example.com'))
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
    if len(passed)!=25 and not issues: issues.append('Incomplete check coverage')
    print('PASS:',len(passed),'REVIEW:',len(issues),'EXPECTED PASS: 25')
    print('Explicit limitations: Connect Domain HTTP action not invoked; canonical activation submission and completed predecessor are fixtures; sitemap expansion and Site Sources writer are controlled; website HTML acquisition remains authorization-restricted and is not executed.')
    print('COLLECTIVE INPUT FLOW:', 'REVIEW' if issues else 'PASS WITHIN TESTED BOUNDARIES')
    if issues: raise SystemExit(1)
'@
    $Test | & '.\.venv\Scripts\python.exe' -B -c "import sys; compile(sys.stdin.read(), '<phase11-flow-v4>', 'exec'); print('[PASS] Python syntax preflight')"
    if ($LASTEXITCODE -ne 0) { throw 'Syntax preflight failed.' }
    $Test | & '.\.venv\Scripts\python.exe' -B -
    if ($LASTEXITCODE -ne 0) { throw 'Collective input flow requires review.' }
}
