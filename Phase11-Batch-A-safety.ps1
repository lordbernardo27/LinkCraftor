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
        CO=mod('pipelines.connect_domain.coordinator')
        STORE=mod('orchestration.job_store')
        STORE.DATA_DIR=box/'backend/server/data/orchestration'; STORE.JOBS_FILE=STORE.DATA_DIR/'jobs.json'; STORE.EVENTS_FILE=STORE.DATA_DIR/'job_events.json'; STORE.DATA_DIR.mkdir(parents=True,exist_ok=True)
        import hashlib, inspect
        def snapshot():
            root=box/'backend/server/data'
            return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}
        class NoRepositoryCalls:
            def __getattr__(self,name):
                raise AssertionError('Unexpected repository access: '+name)
        no_gateway=SimpleNamespace(workflow_repository=NoRepositoryCalls())
        allowed_errors=tuple(set([ACT.ConnectedDomainActivationError,ACT.ConnectedDomainActivationConflictError,CO.ConnectedDomainPipelineCoordinatorError]))
        def reject(label, **kwargs):
            before=snapshot()
            try:
                ACT.activate_connected_domain_pipeline(runtime_gateway=no_gateway,**kwargs)
            except allowed_errors as exc:
                check(label+' rejected before repository access',snapshot()==before)
                print('  Rejection:',type(exc).__name__,str(exc))
            else:
                raise AssertionError('Invalid input accepted')
        for label, values in [
            ('11.10.1 empty website',dict(domain='')),
            ('11.10.1 conflicting hostnames',dict(domain='example.com',site_url='https://example.org')),
            ('11.10.1 unsupported scheme',dict(domain='example.com',site_url='ftp://example.com')),
            ('11.10.2 traversal workspace ID',dict(domain='example.com',workspace_id='../escape')),
            ('11.10.2 noncanonical workspace ID',dict(domain='example.com',workspace_id='ws_wrong_test_identity')),
            ('11.10.2 stage workspace mismatch',dict(domain='example.com',payload_by_stage={'site_sources':{'workspace_id':'ws_wrong_test_identity'}})),
        ]:
            run(label,lambda label=label,values=values:reject(label,**values))
        def duplicates():
            G=mod('runtime.runtime_coordination_gateway')
            factory=G.register_runtime_coordination_gateway
            composition=SimpleNamespace()
            try:
                result=factory(composition=composition,project_root=box)
                gateway=getattr(composition,'runtime_coordination_gateway',None)
                if gateway is None and isinstance(result,G.RuntimeCoordinationGateway): gateway=result
                if gateway is None: raise RuntimeError('Native gateway not returned or bound')
            except Exception:
                print('NATIVE GATEWAY FACTORY CONTRACT:',inspect.getsource(factory))
                print('NATIVE GATEWAY CONSTRUCTOR:',inspect.signature(G.RuntimeCoordinationGateway))
                raise
            args=dict(runtime_gateway=gateway,domain='example.net',site_url='https://example.net/',workspace_name='Batch A Safety Test')
            first=ACT.activate_connected_domain_pipeline(**args)
            check('11.10.3 first actual activation succeeds',first.get('ok') is True and first.get('workflow_created') is True and len(first['job_ids'])==len(ACT.CONNECTED_DOMAIN_STAGE_IDS))
            check('11.10.3 first actual activation confirms four interfaces',first['four_pipeline_activation']['confirmed_pipeline_count']==4)
            jobs_before=set(STORE.load_jobs())
            check('11.10.3 first native job identities persisted',set(first['job_ids']).issubset(jobs_before))
            second=ACT.activate_connected_domain_pipeline(**args)
            check('11.10.3 repeat reuses workflow',second.get('workflow_created') is False and first['workflow_id']==second['workflow_id'] and first['workspace_id']==second['workspace_id'])
            check('11.10.3 repeat reuses jobs without duplicates',first['job_ids']==second['job_ids'] and set(STORE.load_jobs())==jobs_before)
            check('11.10.3 repeat preserves activation state',first['four_pipeline_activation']==second['four_pipeline_activation'])
        run('11.10.3 actual sequential duplicate action',duplicates)
    finally:
        try:
            loop.run_until_complete(loop.shutdown_asyncgens())
            loop.run_until_complete(loop.shutdown_default_executor())
        finally:
            loop.close()
            os.open, os.close, os.fdopen = native_open, native_close, native_fdopen
            os.chdir(ROOT)
    print('PASS:',len(passed),'REVIEW:',len(issues))
    print('Scope: functional backend entry point only; sequential duplicate submission, not concurrent HTTP or customer authorization.')
    if len(passed)!=12 or issues:
        print('BATCH A: REVIEW')
        raise SystemExit(1)
    print('BATCH A: PASS WITHIN TESTED BOUNDARIES')
'@
    $Test | & '.\.venv\Scripts\python.exe' -B -c "import sys; compile(sys.stdin.read(), '<phase11-batch-a>', 'exec'); print('[PASS] Python syntax preflight')"
    if ($LASTEXITCODE -ne 0) { throw 'Syntax preflight failed.' }
    $Test | & '.\.venv\Scripts\python.exe' -B -
    if ($LASTEXITCODE -ne 0) { throw 'Batch A requires review.' }
}
