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
    expected_candidate='1ab29f05d1256e8e6f5dd62bb5ead4b8f79e92691256407c3d45f38fe97a75df'
    assert hashlib.sha256(target.read_bytes()).hexdigest()==expected_candidate, 'Candidate differs from tested bytes'
    import subprocess, time
    child_source = "import asyncio, importlib, json, os, sys, traceback, time\nfrom pathlib import Path\nbox=Path(sys.argv[1]).resolve()\nphase=sys.argv[2]; index=sys.argv[3]\nrequired=tuple(stage+'_stage' for stage in ('connect_domain','site_sources','url_cleaner','site_pages','live_domain_target_pool','active_target_set'))\nisolated_registry=box/'backend/server/data/runtime/universal_runtime_registration/runtime_registration_registry.json'\ndef mod(name): return importlib.import_module('backend.server.'+name)\nos.chdir(box); sys.path.insert(0,str(box)); sys.dont_write_bytecode=True\ndef bounded(p):\n    if isinstance(p,int): raise PermissionError('Writable descriptor not allowed')\n    p=Path(os.fsdecode(p)).resolve()\n    if p!=box and box not in p.parents: raise PermissionError('Outside simulation: '+str(p))\n# Track descriptors returned by path-checked os.open (including mkstemp).\n# Permit fdopen only for a tracked, still-identical sandbox file.\nnative_open, native_close, native_fdopen = os.open, os.close, os.fdopen\ntracked_fds = {}\npermitted_fdopens = set()\ndef identity(fd):\n    st=os.fstat(fd)\n    return (st.st_dev, st.st_ino)\ndef tracked_open(path, flags, *args, **kwargs):\n    writable=bool(flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))\n    if writable:\n        if kwargs.get('dir_fd') is not None:\n            raise PermissionError('Writable dir_fd not supported in simulation')\n        bounded(path)\n    fd=native_open(path,flags,*args,**kwargs)\n    tracked_fds.pop(fd,None)\n    if writable:\n        tracked_fds[fd]=identity(fd)\n    return fd\ndef tracked_close(fd):\n    tracked_fds.pop(fd,None)\n    return native_close(fd)\ndef tracked_fdopen(fd, *args, **kwargs):\n    mode=args[0] if args else kwargs.get('mode','r')\n    writable=any(c in mode for c in 'wax+')\n    if not writable:\n        return native_fdopen(fd,*args,**kwargs)\n    if fd not in tracked_fds or identity(fd)!=tracked_fds[fd]:\n        raise PermissionError('Unverified writable descriptor')\n    permitted_fdopens.add(fd)\n    try:\n        return native_fdopen(fd,*args,**kwargs)\n    finally:\n        permitted_fdopens.discard(fd)\n        tracked_fds.pop(fd,None)\ndef audit(event,args):\n    if event=='open':\n        p,mode,flags=args\n        if (isinstance(mode,str) and any(c in mode for c in 'wax+')) or (isinstance(flags,int) and flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)):\n            if isinstance(p,int):\n                if p not in permitted_fdopens or p not in tracked_fds or identity(p)!=tracked_fds[p]:\n                    raise PermissionError('Unverified writable descriptor')\n            else: bounded(p)\n    elif event in {'os.mkdir','os.remove','os.rmdir','os.chmod','os.utime','os.truncate'}: bounded(args[0])\n    elif event in {'os.rename','os.replace'}: bounded(args[0]); bounded(args[1])\n    elif event=='os.link':\n        src,dst,src_dir_fd,dst_dir_fd=args\n        if src_dir_fd not in (None,-1) or dst_dir_fd not in (None,-1):\n            raise PermissionError('Hard link dir_fd not supported in simulation')\n        bounded(src); bounded(dst)\n        if not Path(src).is_file() or Path(src).is_symlink():\n            raise PermissionError('Hard link source must be a regular sandbox file')\n    elif event in {'socket.connect','socket.getaddrinfo','socket.bind','subprocess.Popen','os.system','os.symlink'}: raise PermissionError('Simulation boundary: '+event)\n# Windows asyncio needs its private local socket pair during initialization.\n# Create it before the audit hook; subsequent network operations remain blocked.\nloop=asyncio.new_event_loop()\nsys.addaudithook(audit)\nos.open, os.close, os.fdopen = tracked_open, tracked_close, tracked_fdopen\ntry:\n    ACT=mod('pipelines.connect_domain.activation')\n    CO=mod('pipelines.connect_domain.coordinator')\n    STORE=mod('orchestration.job_store')\n    STORE.DATA_DIR=box/'backend/server/data/orchestration'; STORE.JOBS_FILE=STORE.DATA_DIR/'jobs.json'; STORE.EVENTS_FILE=STORE.DATA_DIR/'job_events.json'; STORE.DATA_DIR.mkdir(parents=True,exist_ok=True)\n    import hashlib, inspect\n    RT=mod('runtime.universal_runtime_registration')\n    MAN=mod('pipelines.connect_domain.manifest')\n    if Path(RT.REGISTRY_PATH).resolve()!=isolated_registry.resolve():\n        raise RuntimeError('PREFLIGHT: runtime registry path is not isolated')\n    receipt=RT.load_persisted_runtime_registrations(force=True)\n    print('Native registry load receipt:',receipt,flush=True)\n    if receipt.get('ok') is not True or receipt.get('reason')!='registry_loaded':\n        raise RuntimeError('PREFLIGHT: canonical registration load failed')\n    for name in required:\n        reg=RT.get_runtime_registration(name)\n        if not reg:\n            raise RuntimeError('PREFLIGHT: native registration missing: '+name)\n        print('[PREFLIGHT PASS] Native registration:',name,flush=True)\n    manifest=MAN.build_connected_domain_pipeline_manifest(workflow_id='phase11_batch_a_preflight')\n    if tuple(manifest.stage_job_types)!=required or not manifest.planning_certification.is_certified:\n        raise RuntimeError('PREFLIGHT: native manifest incomplete')\n    print('[PREFLIGHT PASS] Actual six-stage manifest and planning certification',flush=True)\n    G=mod('runtime.runtime_coordination_gateway')\n    workflow_root=box/'backend/server/data/coordination/workflows'\n    gateway=G.RuntimeCoordinationGateway(project_root=box, workflow_root=workflow_root, workflow_repository=G.WorkflowRepository(root=workflow_root))\n    sync=box/'sync'; sync.mkdir(exist_ok=True)\n    (sync/(phase+'-'+index+'.ready')).write_text(str(os.getpid()))\n    deadline=time.monotonic()+90\n    while not (sync/(phase+'.go')).is_file():\n        if time.monotonic()>deadline: raise TimeoutError('parent start signal absent')\n        time.sleep(0.02)\n    result=ACT.activate_connected_domain_pipeline(runtime_gateway=gateway,domain='example.net',site_url='https://example.net/',workspace_name='Phase 11 Concurrent Test')\n    record=gateway.workflow_repository.load_workflow_record(result['workflow_id'])\n    evidence={k:result[k] for k in ('ok','workspace_id','workflow_id','workflow_created','job_ids','four_pipeline_activation')}\n    evidence['pid']=os.getpid()\n    evidence['persisted_workspace']=record.workflow.workspace_id\n    (sync/(phase+'-'+index+'.json')).write_text(json.dumps(evidence),encoding='utf-8')\nfinally:\n    loop.run_until_complete(loop.shutdown_asyncgens())\n    loop.run_until_complete(loop.shutdown_default_executor())\n    loop.close()\n"
    compile(child_source,'child','exec')
    child_path=box/'phase11_child.py'; child_path.write_text(child_source,encoding='utf-8')
    sync=box/'sync'; sync.mkdir()
    data=box/'backend/server/data'
    jobs_path=data/'orchestration/jobs.json'
    workflow_root=data/'coordination/workflows'
    def simultaneous(phase):
        processes=[]; logs=[]
        try:
            for i in range(2):
                log=sync/(phase+'-'+str(i)+'.log'); handle=log.open('wb'); logs.append(handle)
                processes.append(subprocess.Popen([sys.executable,'-B',str(child_path),str(box),phase,str(i)],cwd=box,stdout=handle,stderr=subprocess.STDOUT))
            deadline=time.monotonic()+90
            while not all((sync/(phase+'-'+str(i)+'.ready')).exists() for i in range(2)):
                if any(p.poll() is not None for p in processes): raise RuntimeError('Child exited before readiness')
                if time.monotonic()>deadline: raise TimeoutError('Child preflight timed out')
                time.sleep(.05)
            (sync/(phase+'.go')).touch()
            for p in processes:
                if p.wait(timeout=180)!=0: raise RuntimeError('Child activation failed')
            return [json.loads((sync/(phase+'-'+str(i)+'.json')).read_text(encoding='utf-8')) for i in range(2)]
        finally:
            for p in processes:
                if p.poll() is None: p.kill(); p.wait()
            for h in logs: h.close()
            for i in range(len(logs)):
                print((sync/(phase+'-'+str(i)+'.log')).read_text(encoding='utf-8',errors='replace'),flush=True)
    def jobs(): return json.loads(jobs_path.read_text(encoding='utf-8'))
    def snapshot():
        paths=[*workflow_root.glob('workflow_*.json'),* (data/'workspaces').glob('*/workspace_profile.json'),jobs_path]
        return {str(p.relative_to(data)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    def cross():
        assert not jobs_path.exists() and not list(workflow_root.glob('workflow_*.json'))
        a,b=simultaneous('fresh'); first=a; ids=set(a['job_ids'])
        check('P01 Two distinct processes succeeded',a['pid']!=b['pid'] and a['ok'] is True and b['ok'] is True)
        check('P02 Exactly one workflow creation',sum(x['workflow_created'] is True for x in (a,b))==1)
        check('P03 Same workspace and native workflow',all(x['workspace_id']==a['workspace_id']==x['persisted_workspace'] and x['workflow_id']==a['workflow_id'] for x in (a,b)))
        check('P04 Exactly six canonical jobs',len(ids)==6 and set(b['job_ids'])==ids and set(jobs())==ids)
        check('P05 Exactly one profile and workflow',len(list(workflow_root.glob('workflow_*.json')))==1 and len(list((data/'workspaces').glob('*/workspace_profile.json')))==1)
        check('P06 Four activation interfaces consistent',a['four_pipeline_activation']==b['four_pipeline_activation'] and a['four_pipeline_activation']['confirmed_pipeline_count']==4)
        before=snapshot()
        c,d=simultaneous('repeat')
        check('P07 Two independent replay processes succeeded',c['pid']!=d['pid'] and c['ok'] is True and d['ok'] is True)
        check('P08 Replay reuses workflow and workspace',all(x['workflow_created'] is False and x['workflow_id']==a['workflow_id'] and x['workspace_id']==a['workspace_id'] for x in (c,d)))
        check('P09 Replay preserves jobs and activation',all(set(x['job_ids'])==ids and x['four_pipeline_activation']==a['four_pipeline_activation'] for x in (c,d)) and set(jobs())==ids)
        check('P10 Replay preserves persisted bytes',snapshot()==before)
    run('Cross-process candidate',cross)
    check('P11 Original source and registry unchanged',(ROOT/relative).read_bytes()==original and source_registry.read_bytes()==registry_bytes)
    print('Cross-process PASS:',len(passed),'REVIEW:',len(issues),'EXPECTED PASS: 11')
    if issues or len(passed)!=11: raise SystemExit(1)
    print('BATCH A: CROSS-PROCESS CANDIDATE PASS')

'@
    $Test | & '.\.venv\Scripts\python.exe' -B -c "import sys; compile(sys.stdin.read(), '<phase11-batch-a>', 'exec'); print('[PASS] Python syntax preflight')"
    if ($LASTEXITCODE -ne 0) { throw 'Syntax preflight failed.' }
    $Test | & '.\.venv\Scripts\python.exe' -B -
    if ($LASTEXITCODE -ne 0) { throw 'Batch A requires review.' }
}
