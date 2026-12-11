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
    # Candidate patch applies only to the isolated copy, before imports.
    import ast, hashlib
    relative=Path('backend/server/pipelines/connect_domain/activation.py')
    original=(ROOT/relative).read_bytes()
    expected='0f022de1137d91573dcad56b21ed6051da5d04e7fe26c0194c6d799859bdd847'
    if hashlib.sha256(original).hexdigest()!=expected:
        raise RuntimeError('Activation source fingerprint changed; do not patch without review')
    target=box/relative
    if target.read_bytes()!=original:
        raise RuntimeError('Isolated source differs from original')
    source=original.decode('utf-8-sig')
    tree=ast.parse(source)
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='activate_connected_domain_pipeline')
    matches=[n for n in fn.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='_f20_data_root' for t in n.targets)]
    if len(matches)!=1 or fn.body[-1].__class__ is not ast.Return:
        raise RuntimeError('Unexpected activation transaction shape')
    start=matches[0].end_lineno
    end=fn.end_lineno
    lines=source.splitlines(keepends=True)
    header=("\n    # PHASE11_CONNECT_DOMAIN_ACTIVATION_TRANSACTION_V1\n"
            "    from backend.server.pipelines.connect_domain.workspace_identity_lock import (\n"
            "        workspace_identity_lock as _activation_transaction_lock,\n"
            "    )\n"
            "    with _activation_transaction_lock(\n"
            "        _f20_data_root / 'coordination' / 'connect_domain_activation',\n"
            "        timeout=60.0,\n"
            "    ):\n")
    candidate=''.join(lines[:start])+header+''.join('    '+line if line.strip() else line for line in lines[start:end])+''.join(lines[end:])
    compile(candidate,str(target),'exec')
    patched=ast.parse(candidate)
    patched_fn=next(n for n in patched.body if isinstance(n,ast.FunctionDef) and n.name==fn.name)
    assert isinstance(patched_fn.body[-1],ast.With)
    idx=fn.body.index(matches[0])+1
    assert [ast.dump(n) for n in patched_fn.body[-1].body]==[ast.dump(n) for n in fn.body[idx:]]
    assert [ast.dump(n) for n in patched_fn.body[:idx]]==[ast.dump(n) for n in fn.body[:idx]]
    assert [ast.dump(n) for n in patched.body if n is not patched_fn]==[ast.dump(n) for n in tree.body if n is not fn]
    target.write_bytes(candidate.encode('utf-8-sig' if original.startswith(b'\xef\xbb\xbf') else 'utf-8'))
    print('[PREFLIGHT PASS] Candidate preserves original activation statements and all other definitions',flush=True)
    print('Original activation SHA256:',expected,flush=True)
    print('Candidate activation SHA256:',hashlib.sha256(target.read_bytes()).hexdigest(),flush=True)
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
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        G=mod('runtime.runtime_coordination_gateway')
        workflow_root=box/'backend/server/data/coordination/workflows'
        def gateway():
            return G.RuntimeCoordinationGateway(project_root=box, workflow_root=workflow_root, workflow_repository=G.WorkflowRepository(root=workflow_root))
        def simultaneous(domain, label):
            # Independent gateway instances, shared native filesystem and registry.
            gateways=[gateway(),gateway()]
            barrier=Barrier(2,timeout=30)
            def request(index):
                barrier.wait()
                try:
                    return ACT.activate_connected_domain_pipeline(runtime_gateway=gateways[index],domain=domain,site_url='https://'+domain+'/',workspace_name='Phase 11 Concurrent Test')
                except Exception as exc:
                    return exc
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures=[pool.submit(request,i) for i in range(2)]
                outcomes=[f.result() for f in futures]
            for i,outcome in enumerate(outcomes):
                if isinstance(outcome,Exception):
                    print('[OUTCOME]',label,i,type(outcome).__name__,str(outcome),flush=True)
                    traceback.print_exception(outcome)
                else:
                    print('[OUTCOME]',label,i,'workflow',outcome.get('workflow_id'),'created',outcome.get('workflow_created'),'jobs',outcome.get('job_ids'),flush=True)
            return outcomes
        def concurrent():
            domain='example.net'
            outcomes=simultaneous(domain,'fresh domain')
            successes=[x for x in outcomes if isinstance(x,dict) and x.get('ok') is True]
            check('C01 At least one concurrent initial activation succeeds',bool(successes))
            first=successes[0]
            ids=set(first['job_ids'])
            check('C02 Exactly six unique native jobs persisted',len(ids)==6 and set(STORE.load_jobs())==ids)
            record=gateway().workflow_repository.load_workflow_record(first['workflow_id'])
            check('C03 Native persisted workflow matches workspace',record.workflow.workspace_id==first['workspace_id'])
            profiles=list((box/'backend/server/data/workspaces').glob('*/workspace_profile.json'))
            check('C04 Exactly one canonical workspace profile',len(profiles)==1 and profiles[0].parent.name==first['workspace_id'])
            check('C05 All successful responses agree on identity and four interfaces',all(x['workflow_id']==first['workflow_id'] and x['workspace_id']==first['workspace_id'] and set(x['job_ids'])==ids and x['four_pipeline_activation']['confirmed_pipeline_count']==4 for x in successes))
            # A deliberate pre-submission conflict may be safe; a partial activation is not acceptance.
            check('C06 No unexpected or partial activation errors',len(successes)==2)
            check('C07 Exactly one successful workflow creation reported',sum(x.get('workflow_created') is True for x in successes)==1)
            before={p.relative_to(workflow_root).as_posix() for p in workflow_root.rglob('*.json')}
            repeats=simultaneous(domain,'existing domain')
            check('C08 Concurrent repeat requests reuse existing workflow',all(isinstance(x,dict) and x.get('ok') is True and x.get('workflow_created') is False and x['workflow_id']==first['workflow_id'] and x['workspace_id']==first['workspace_id'] for x in repeats))
            check('C09 Concurrent repeats preserve job identities and count',all(set(x['job_ids'])==ids for x in repeats) and set(STORE.load_jobs())==ids)
            check('C10 Concurrent repeats preserve activation state and workflow files',all(x['four_pipeline_activation']==first['four_pipeline_activation'] for x in repeats) and {p.relative_to(workflow_root).as_posix() for p in workflow_root.rglob('*.json')}==before)
        run('11.10.3 concurrent duplicate action',concurrent)
    finally:
        try:
            loop.run_until_complete(loop.shutdown_asyncgens())
            loop.run_until_complete(loop.shutdown_default_executor())
        finally:
            loop.close()
            os.open, os.close, os.fdopen = native_open, native_close, native_fdopen
            os.chdir(ROOT)
    print('Previously verified Batch A checks: 12/12 (not repeated)')
    print('Duplicate action checks PASS:',len(passed),'REVIEW:',len(issues),'EXPECTED PASS: 10')
    print('Scope: actual backend entry point and native registry; two concurrent threads, independent gateways, same process only. No worker execution, HTTP route, or customer authorization certification.')
    if (ROOT/relative).read_bytes()!=original:
        raise RuntimeError('Original activation source changed during test')
    if source_registry.read_bytes()!=registry_bytes:
        raise RuntimeError('Original registry changed during test; review concurrent modification')
    if len(passed)!=10 or issues:
        print('BATCH A: REVIEW')
        raise SystemExit(1)
    print('BATCH A: ISOLATED CANDIDATE CONCURRENT VERIFICATION PASS')
'@
    $Test | & '.\.venv\Scripts\python.exe' -B -c "import sys; compile(sys.stdin.read(), '<phase11-batch-a>', 'exec'); print('[PASS] Python syntax preflight')"
    if ($LASTEXITCODE -ne 0) { throw 'Syntax preflight failed.' }
    $Test | & '.\.venv\Scripts\python.exe' -B -
    if ($LASTEXITCODE -ne 0) { throw 'Batch A requires review.' }
}
