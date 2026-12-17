from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote
from fastapi import FastAPI
from fastapi.testclient import TestClient

import datetime
import hashlib
import importlib
import json
import mimetypes
import re
import subprocess
import sys
import threading
import types
import uuid

root = Path.cwd()
reports = root / "certification_reports/phase12"
public = root / "frontend/public"

front = public / "assets/js/app.js"
back = root / "backend/server/routes/workspace_autosave.py"
index = public / "index.html"

print("=" * 72, flush=True)
print("12.5 - SELF-CONTAINED SELECTION CORRECTION")
print("=" * 72)
print("PowerShell history dependency: NONE")
print("Production activation: NO-GO")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def stamp():
    return datetime.datetime.now(
        datetime.timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

print()







gate_path = reports / (
    "PHASE12_11B_FINAL_INTEGRATION_GATE_"
    "20261216_191132_446980.json"
)

gate = load(gate_path)

assert gate["phase12_11B_integration_gate_passed"] is True
assert gate["cumulative_successful_checks"] == 1216

protected = gate["protected_files"]

def verify_protected():
    for relative, expected in protected.items():
        path = (root / relative).resolve()
        assert path.is_relative_to(root.resolve())
        assert sha(path.read_bytes()) == expected, relative

verify_protected()

front_raw = front.read_bytes()
back_raw = back.read_bytes()
index_raw = index.read_bytes()

front_candidate = front_raw
back_candidate = back_raw

front_candidate_path = front
back_candidate_path = back

original_front_path = front
original_front = front_raw

run_stamp = stamp()

docinfo_path = (
    root / "frontend/public/assets/js/sidebar/docinfo.js"
)

docinfo_baseline = docinfo_path.read_bytes()
navigation_inventory = []

print("[PASS] Actual installed frontend and backend selected")

print("3 - NATIVE BROWSER TEST PREPARATION")

store = importlib.import_module(
    "backend.server.stores.workspace_session_store"
)

files_routes = importlib.import_module(
    "backend.server.routes.files"
)

assert Path(files_routes.__file__).resolve() == (
    root/"backend/server/routes/files.py"
).resolve()

assert hasattr(files_routes, "DOCS_DIR")
assert hasattr(files_routes, "_ws_dir")
assert hasattr(files_routes, "_index_path")

native_preview_checks = []
preview_trace = []

suffix = uuid.uuid4().hex[:12]

A = {
    "workspace_id":"ws_integrity_a_"+suffix,
    "session_id":"session_1"
}

B = {
    "workspace_id":A["workspace_id"],
    "session_id":"session_2"
}

C = {
    "workspace_id":"ws_integrity_c_"+suffix,
    "session_id":"session_1"
}

D = {
    "workspace_id":"ws_integrity_invalid_"+suffix,
    "session_id":"session_1"
}

allowed = {
    (ctx["workspace_id"],ctx["session_id"])
    for ctx in [A,B,C,D]
}

SAVE = "/api/workspace/autosave"
RESTORE = "/api/workspace/saved-session"

def document(identity,text):

    return {
        "document_id":identity,
        "doc_id":identity,
        "docId":identity,
        "title":identity,
        "filename":identity+".html",
        "ext":".html",
        "html":"<div class='doc-root'><p>"+text+"</p></div>",
        "text":text,
        "metadata":{},
        "code":""
    }

def fixture(ctx,label):

    return {
        **ctx,
        "expected_revision":"new",
        "domain":"https://example.com",
        "title":"Integrity "+label,
        "active_document_id":"doc_1",
        "documents":[
            document("doc_1",label+" Article 1"),
            document("doc_2",label+" Article 2")
        ],
        "imported_urls":[],
        "draft_topics":[],
        "decisions":[],
        "engine_state":{
            "reason":"after_article_edit",
            "last_engine_run":None,
            "accepted_links":[],
            "rejected_links":[],
            "manual_links":[]
        }
    }

bootstrap = r"""
<script>
(()=>{
  const nativeFetch=window.fetch.bind(window);

  window.LINKCRAFTOR_API_BASE=location.origin;

  const T=window.__LC_INTEGRITY_GATE={
    requests:[],
    alerts:[],
    errors:[],
    previewGate:null,
    nativePreview:false,
    previewRequests:[]
  };

  window.alert=value=>T.alerts.push(String(value));
  window.confirm=()=>true;

  window.addEventListener("error",e=>{
    if(e.error){
      T.errors.push(String(e.error.stack||e.error));
    }
  });

  window.addEventListener("unhandledrejection",e=>{
    T.errors.push(String(e.reason?.stack||e.reason));
  });

  const respond=(data,status=200)=>new Response(
    JSON.stringify(data),
    {
      status,
      headers:{"Content-Type":"application/json"}
    }
  );

  T.read=async ctx=>{

    const response=await nativeFetch(
      "/api/workspace/saved-session?"+
      new URLSearchParams(ctx)
    );

    if(!response.ok){
      throw Error("Native read HTTP "+response.status);
    }

    return response.json();
  };

  T.report=async body=>{

    const response=await nativeFetch("/__gate",{
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify(body)
    });

    if(!response.ok){
      throw Error("Gate reporting failed");
    }
  };

  window.fetch=async(input,options={})=>{

    const url=new URL(
      typeof input==="string"?input:input.url,
      location.origin
    );

    const path=url.pathname;

    if(path==="/api/workspace/autosave"){

      const record={
        payload:JSON.parse(options.body),
        status:null
      };

      T.requests.push(record);

      const response=await nativeFetch(path,options);

      record.status=response.status;

      return response;
    }

    if(path==="/api/workspace/saved-session"){

      return nativeFetch(path+url.search,options);
    }

    if(path==="/api/files/preview"){
      T.previewRequests.push(path+url.search);


      if(T.nativePreview){

        return nativeFetch(
          path+url.search,options
        );
      }

      const id=url.searchParams.get("doc_id");

      const current=window.LC_getDocsSnapshot?.()
        ?.find(d=>(d.doc_id||d.docId||d.document_id)===id);

      if(!current){
        return respond({ok:false},404);
      }

      const doc=JSON.parse(JSON.stringify(current));

      const held=T.previewGate;

      if(held && !held.entered){

        held.entered=true;

        await held.promise;

        held.delivered=true;
      }

      return respond({
        ...doc,
        doc:{...doc},
        ok:true
      });
    }

    if(path.startsWith("/api/")){

      const workspace_id=
        url.searchParams.get("workspace_id")||
        window.LC_WORKSPACE_ID||"";

      return respond({
        ok:true,
        workspace_id,
        status:"connected",
        connected:true,
        count:0,
        total:0,
        items:[],
        rows:[],
        urls:[],
        files:[],
        documents:[],
        imported_urls:[],
        draft_topics:[],
        decisions:[],
        state:{
          workspace_id,
          last_reload_at:null
        },
        result:{
          ok:true,
          workspace_id,
          processed:0,
          failed:0,
          remaining:0
        }
      });
    }

    if(url.origin!==location.origin){
      return respond({ok:false},403);
    }

    return nativeFetch(input,options);
  };
})();
</script>
"""

contexts = "\n".join(
    "const "+name+"="+json.dumps(ctx)+";"
    for name,ctx in [
        ("A",A),("B",B),("C",C),("D",D)
    ]
)

suite = r"""

;(async()=>{

const T=window.__LC_INTEGRITY_GATE;

""" + contexts + r"""

const checks=[];
const delay=ms=>new Promise(r=>setTimeout(r,ms));

const ctx=()=>lcPhase12ReadLifecycleV2();
const bridge=()=>lcPhase12GetLiveBridgeV2();
const state=()=>bridge()?.inspect();

const same=(a,b)=>
  !!a&&!!b&&
  a.workspace_id===b.workspace_id&&
  a.session_id===b.session_id;

function require(condition,message){

  if(!condition) throw Error(message);
}

async function until(predicate,timeout=15000){

  const started=Date.now();

  while(Date.now()-started<timeout){

    if(predicate()) return;

    await delay(50);
  }

  throw Error("Condition timeout");
}

async function check(name,fn,fatal=true){

  try{

    await fn();

    checks.push({name,status:"PASS"});

    await T.report({
      type:"check",name,status:"PASS"
    });

  }catch(error){

    const detail={
      name,
      status:"FAIL",
      error:String(error.stack||error)
    };

    checks.push(detail);

    await T.report({
      type:"check",...detail
    });

    if(fatal) throw error;
  }
}

function id(d){
  return d.document_id||d.doc_id||d.docId;
}

async function restore(target){

  await window.LC_openWorkspaceFileInEditor(
    target.workspace_id,target.session_id
  );

  require(same(ctx(),target),"Wrong lifecycle identity");

  require(
    state()?.confirmed===true &&
    !state()?.pending &&
    !state()?.conflict,
    "Restoration did not confirm revision"
  );

  require(
    !lcPhase12RuntimeV2().operation,
    "Transition remains active"
  );
}

function capture(){

  return lcPhase12CaptureSessionV2(
    "restore_baseline",ctx()
  );
}

function edit(text){

  viewerEl.innerHTML=
    "<div class='doc-root'><p>"+
    text+"</p></div>";

  viewerEl.dispatchEvent(
    new Event("input",{bubbles:true})
  );
}

async function flush(){

  const result=await bridge().flush();

  require(
    result.ok===true,
    "Save failed: "+JSON.stringify(result)
  );

  require(!state().pending,"Save remains pending");
}

function select(identity){

  allDocs.value=identity;

  allDocs.dispatchEvent(
    new Event("change",{bubbles:true})
  );
}

function rejectWorkingMutation(mutator){

  const original=window.LC_getDocsSnapshot;

  const snapshot=JSON.parse(
    JSON.stringify(original())
  );

  const before=T.requests.length;

  mutator(snapshot);

  try{

    window.LC_getDocsSnapshot=()=>snapshot;

    const result=bridge().note("after_article_edit");

    require(
      result.ok===false,
      "Invalid working identity accepted"
    );

    require(
      !state().pending,
      "Invalid working snapshot queued"
    );

    require(
      T.requests.length===before,
      "Invalid working snapshot transmitted"
    );

  }finally{

    window.LC_getDocsSnapshot=original;

    require(
      bridge().note("after_article_edit").ok,
      "Valid working snapshot not recovered"
    );
  }
}



async function choose(identity,index){

  select(identity);

  await until(()=>
    currentIndex===index &&
    window.LC_ACTIVE_DOC_ID===identity,
    5000
  );

  await flush();
}

async function position(target,index){

  T.nativePreview=false;

  await restore(target);

  if(currentIndex!==index){

    await choose(
      "doc_"+String(index+1),index
    );
  }
}

function articleState(){

  return JSON.stringify({
    active:window.LC_ACTIVE_DOC_ID,
    index:currentIndex,

    documents:docs.map(d=>({
      id:id(d),
      html:d.html,
      text:d.text
    }))
  });
}

try{

  

  

  

  

  

  

  const CLEAN="LC_C2B_CONFIRMED_ARTICLE";
  const DIRTY="LC_C2B_UNACKNOWLEDGED_ARTICLE";

  // Test evidence is supplied by the isolated server
  // only after the original browser has been terminated.

  const evidence=window.__LC_C2B_CRASH_EVIDENCE || null;

  function actualCache(){

    const key=lcPhase12RecoveryKeyV2(A);
    const raw=localStorage.getItem(key);

    return {
      key,
      raw,
      data:raw ? JSON.parse(raw) : null
    };

  }

  function cacheContains(marker){

    const cache=actualCache();

    return !!cache.data &&
      cache.data.workspace_id===A.workspace_id &&
      cache.data.session_id===A.session_id &&
      cache.data.docs?.[0]?.text===marker;

  }

  function visibleArticle(marker){

    return docs[0]?.text===marker &&
      viewerEl.textContent.includes(marker);

  }

  

  function probeOpenDatabase(){

    return new Promise((resolve,reject)=>{

      const request=indexedDB.open(
        "lc_phase12_crash_durability_trial",
        1
      );

      request.onupgradeneeded=()=>{

        const db=request.result;

        if(!db.objectStoreNames.contains("checkpoints")){

          db.createObjectStore("checkpoints");

        }

      };

      request.onsuccess=()=>resolve(request.result);

      request.onerror=()=>reject(
        request.error || new Error("IndexedDB open failed")
      );

      request.onblocked=()=>reject(
        new Error("IndexedDB open blocked")
      );

    });

  }

  async function writeStrictCheckpoint(record){

    const db=await probeOpenDatabase();

    try{

      return await new Promise((resolve,reject)=>{

        const transaction=db.transaction(
          ["checkpoints"],
          "readwrite",
          {durability:"strict"}
        );

        const durability=transaction.durability;

        transaction.onabort=()=>reject(
          transaction.error ||
          new Error("Checkpoint transaction aborted")
        );

        transaction.oncomplete=()=>resolve({
          completed:true,
          durability
        });

        if(durability!=="strict"){

          transaction.abort();

          return;

        }

        transaction.objectStore(
          "checkpoints"
        ).put(record,"pending");

      });

    }finally{

      db.close();

    }

  }

  async function readStrictCheckpoint(){

    const db=await probeOpenDatabase();

    try{

      return await new Promise((resolve,reject)=>{

        const transaction=db.transaction(
          ["checkpoints"],
          "readonly"
        );

        let value=null;

        const request=transaction.objectStore(
          "checkpoints"
        ).get("pending");

        request.onsuccess=()=>{

          value=request.result || null;

        };

        transaction.onabort=()=>reject(
          transaction.error ||
          new Error("Checkpoint read aborted")
        );

        transaction.oncomplete=()=>resolve(value);

      });

    }finally{

      db.close();

    }

  }


  function currentIdentity(){

    const current=ctx();

    return current &&
      current.workspace_id===A.workspace_id &&
      current.session_id===A.session_id;

  }

  await until(
    ()=>document.readyState==="complete" &&
        !!viewerEl,
    10000
  );

  await delay(250);

  // ==========================================================
  // FIRST BROWSER PROCESS
  // ==========================================================

  if(!evidence){

    let baseline=null;
    let baselineB=null;
    let baselineC=null;
    let pendingCache=null;
    let identityBefore=null;
    let checkpointEvidence=null;

    await check(
      "K01 Confirmed native baseline prepared before crash",
      async()=>{

        baselineB=await T.read(B);
        baselineC=await T.read(C);

        await position(A,0);

        edit(CLEAN);

        await flush();

        baseline=await T.read(A);

        require(
          baseline.documents.documents[0].text===CLEAN &&
          baseline.revision===state()?.revision &&
          state()?.confirmed===true &&
          state()?.pending===false &&
          cacheContains(CLEAN),
          "Confirmed crash-recovery baseline unavailable"
        );

      },
      false
    );

    await check(
      "K02 Unacknowledged edit reaches genuine recovery cache",
      ()=>{

        require(
          baseline && currentIdentity(),
          "Confirmed session unavailable"
        );

        const before=T.requests.length;

        edit(DIRTY);

        require(
          visibleArticle(DIRTY) &&
          cacheContains(DIRTY) &&
          state()?.pending===true &&
          state()?.saving===false &&
          state()?.revision===baseline.revision,
          "Pending crash fixture unavailable"
        );

        require(
          T.requests.length===before,
          "Pending article already transmitted"
        );

        pendingCache=actualCache().raw;

        identityBefore={
          origin:location.origin,
          workspace:localStorage.getItem("lc_workspace_id"),
          legacyWorkspace:localStorage.getItem("workspace_id"),
          session:localStorage.getItem(
            "lc_active_session_id_"+A.workspace_id
          )
        };

        require(
          T.errors.length===0 &&
          T.previewRequests.length===0,
          "Unexpected first-process runtime evidence"
        );

      },
      false
    );

    require(
      checks.length===2 &&
      checks.every(x=>x.status==="PASS"),
      "First-process crash fixture not qualified"
    );



    const checkpointStarted=performance.now();

    try{

      const commit=await writeStrictCheckpoint({

        version:1,

        workspace_id:A.workspace_id,
        session_id:A.session_id,

        base_revision:baseline.revision,

        cache_key:actualCache().key,
        raw:pendingCache

      });

      checkpointEvidence={

        ...commit,

        elapsedMs:
          performance.now()-checkpointStarted,

        pendingPreserved:
          visibleArticle(DIRTY) &&
          state()?.pending===true &&
          state()?.saving===false,

        revisionPreserved:
          state()?.revision===baseline.revision

      };

    }catch(error){

      checkpointEvidence={
        completed:false,
        error:String(error)
      };

    }


    // Signal Python to terminate this browser immediately.
    // Do not flush, reload, log out or close gracefully.

    await T.report({

      type:"complete",
      status:"CRASH_READY",

      checks,

      crashEvidence:{
        baseline,
        baselineB,
        baselineC,
        pendingCache,
        cacheKey:actualCache().key,
        identityBefore,
        checkpointEvidence,
        checks:JSON.parse(JSON.stringify(checks)),
        originalRequests:T.requests.length
      },

      previewRequests:T.previewRequests,
      requests:T.requests,
      errors:T.errors

    });

    return;

  }

  // ==========================================================
  // SECOND BROWSER PROCESS
  // ==========================================================

  require(
    Array.isArray(evidence.checks) &&
    evidence.checks.length===2 &&
    evidence.checks.every(x=>x.status==="PASS"),
    "Original browser qualification evidence missing"
  );

  checks.push(...evidence.checks);


  const beforeApp=
    window.__LC_C2B_PREBOOT_OBSERVATION || {};

  const afterApp=actualCache();

  function describeRaw(raw){

    if(raw===null || raw===undefined){

      return {present:false};

    }

    try{

      const parsed=JSON.parse(raw);

      return {
        present:true,
        validJson:true,
        workspace_id:parsed.workspace_id,
        session_id:parsed.session_id,
        currentIndex:parsed.currentIndex,
        documentCount:parsed.docs?.length,
        firstText:parsed.docs?.[0]?.text,
        exactPendingMatch:raw===evidence.pendingCache
      };

    }catch(error){

      return {
        present:true,
        validJson:false,
        error:String(error)
      };

    }

  }

  const diagnostics={

    identityBefore:evidence.identityBefore,

    preboot:{
      origin:beforeApp.origin,
      identity:beforeApp.identity,
      error:beforeApp.error,
      cache:describeRaw(beforeApp.raw)
    },

    afterStartup:{
      cache:describeRaw(afterApp.raw),
      documentCount:docs.length,
      currentIndex,
      firstText:docs[0]?.text || null,
      activeContext:ctx(),
      recoveryBoundary:!!lcPhase12StartupRecoveryV1(),
      pendingArticleVisible:visibleArticle(DIRTY)
    },

    checkpointWrite:evidence.checkpointEvidence,

    checkpointRead:null

  };



  try{

    const recovered=await readStrictCheckpoint();

    diagnostics.checkpointRead={

      found:!!recovered,

      exactPendingMatch:
        recovered?.raw===evidence.pendingCache,

      identityMatches:
        recovered?.workspace_id===A.workspace_id &&
        recovered?.session_id===A.session_id,

      baseRevisionMatches:
        recovered?.base_revision===evidence.baseline.revision,

      cacheKeyMatches:
        recovered?.cache_key===evidence.cacheKey

    };

  }catch(error){

    diagnostics.checkpointRead={
      found:false,
      error:String(error)
    };

  }



  await check(
    "K03 Abruptly terminated browser restores pending article",
    ()=>{

      require(
        visibleArticle(DIRTY),
        "Pending article did not survive browser termination"
      );

      require(
        cacheContains(DIRTY),
        "Genuine pending recovery cache unavailable after restart"
      );

      require(
        !!lcPhase12StartupRecoveryV1(),
        "Crash recovery protection not activated"
      );

    },
    false
  );

  await check(
    "K04 Original recovery cache survives process restart",
    ()=>{

      const cache=actualCache();

      require(
        cache.raw===evidence.pendingCache,
        "Recovery cache changed or disappeared after restart"
      );

      require(
        docs.length===2 &&
        docs[0]?.text===DIRTY &&
        currentIndex===0,
        "Recovered document collection or selection incorrect"
      );

    },
    false
  );

  await check(
    "K05 Native confirmed revision remains untouched",
    async()=>{

      require(
        same(
          await T.read(A),
          evidence.baseline
        ),
        "Pending crash edit overwrote native confirmed state"
      );

      require(
        T.requests.length===0,
        "Browser restart generated premature persistence"
      );

    },
    false
  );

  await check(
    "K06 Unsafe native replacement remains blocked after crash",
    async()=>{

      require(
        visibleArticle(DIRTY),
        "Crash-recovered article unavailable"
      );

      const before=actualCache().raw;

      try{

        await window.LC_openWorkspaceFileInEditor(
          A.workspace_id,
          A.session_id
        );

      }catch(error){

        // Divergent recovery must remain protected.

      }

      await until(
        ()=>!lcPhase12RuntimeV2().operation,
        10000
      );

      require(
        visibleArticle(DIRTY) &&
        cacheContains(DIRTY) &&
        actualCache().raw===before,
        "Native restoration discarded crash-recovered content"
      );

      require(
        !!lcPhase12StartupRecoveryV1() &&
        state()?.confirmed!==true &&
        T.requests.length===0,
        "Crash recovery acquired unsafe persistence ownership"
      );

      require(
        same(
          await T.read(A),
          evidence.baseline
        ),
        "Native confirmed revision changed"
      );

    },
    false
  );

  await check(
    "K07 Independent sessions remain unchanged after crash",
    async()=>{

      require(
        same(
          await T.read(B),
          evidence.baselineB
        ),
        "Independent same-workspace session changed"
      );

      require(
        same(
          await T.read(C),
          evidence.baselineC
        ),
        "Independent workspace changed"
      );

    },
    false
  );

  await check(
    "K08 Restart leaves protected and error-free recovery runtime",
    ()=>{

      require(
        visibleArticle(DIRTY) &&
        T.errors.length===0 &&
        T.previewRequests.length===0 &&
        T.requests.length===0 &&
        !lcPhase12RuntimeV2().operation &&
        !!lcPhase12StartupRecoveryV1(),
        JSON.stringify({
          errors:T.errors,
          previews:T.previewRequests,
          requests:T.requests
        })
      );

    },
    false
  );


  await T.report({
    type:"complete",
    crashDiagnostics:diagnostics,
    previewRequests:T.previewRequests,
    status:checks.every(x=>x.status==="PASS")
      ?"PASS":"FAIL",
    checks,
    requests:T.requests,
    alerts:T.alerts,
    errors:T.errors
  });

}catch(error){

  await T.report({
    type:"complete",
    status:"FAIL",
    checks,
    error:String(error.stack||error),
    context:ctx(),
    scheduler:state(),
    documents:window.LC_getDocsSnapshot?.(),
    requests:T.requests,
    alerts:T.alerts,
    errors:T.errors
  });
}

})();
"""

html = index_raw.decode("utf-8-sig")

head = re.search(r"<head\b[^>]*>",html,re.I)

assert head

html = (
    html[:head.end()] +
    bootstrap +
    html[head.end():]
).encode("utf-8")

instrumented = (
    front_candidate.decode("utf-8-sig") +
    "\n\n" + suite
).encode("utf-8")

result = {}
trace = []
completed = threading.Event()
guard = threading.RLock()

module_name = (
    "backend.server.routes."
    "_phase12_5_selection_" + suffix
)

module = types.ModuleType(module_name)

module.__file__ = str(back_candidate_path)
module.__package__ = "backend.server.routes"

sys.modules[module_name] = module

browser = Path(
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
)

assert browser.is_file(), "Microsoft Edge unavailable"

disk_checks = []

def disk_check(name,condition,executed=True):

    status = (
        "PASS" if condition else "FAIL"
    ) if executed else "NOT_RUN"

    disk_checks.append({
        "name":name,
        "status":status
    })

    print("["+status+"]",name,flush=True)

with TemporaryDirectory(
    prefix="lc_phase12_5_selection_store_"
) as tmp:

    isolated = Path(tmp).resolve()

    with patch.object(
        store,"DATA_DIR",isolated
    ), patch.object(
        files_routes,"DOCS_DIR",
        isolated/"original_uploads"
    ):

        try:

            exec(
                compile(
                    back_candidate,
                    str(back_candidate_path),
                    "exec"
                ),
                module.__dict__
            )

            app = FastAPI()
            app.include_router(module.router)
            app.include_router(files_routes.router)

            assert len([
                route for route in app.routes
                if route.path == "/api/files/preview"
                and "GET" in getattr(
                    route,"methods",set()
                )
            ]) == 1

            with TestClient(app) as client:

                def session(ctx):

                    path = store.session_root(
                        ctx["workspace_id"],
                        ctx["session_id"]
                    ).resolve()

                    assert isolated in path.parents

                    return path

                def snapshot(ctx):

                    path = session(ctx)

                    return {
                        p.relative_to(path).as_posix():
                            sha(p.read_bytes())

                        for p in path.rglob("*")
                        if p.is_file()
                    }

                for context,label in [
                    (A,"A"),(B,"B"),(C,"C"),(D,"D")
                ]:

                    session(context)

                    response = client.post(
                        SAVE,json=fixture(context,label)
                    )

                    assert response.status_code==200, (
                        response.text
                    )

                historical = (
                    session(D)/"documents/documents.json"
                )

                malformed = load(historical)

                malformed["documents"][1] = dict(
                    malformed["documents"][0]
                )

                historical.write_text(
                    json.dumps(malformed,indent=2),
                    encoding="utf-8"
                )

                untouched_c = snapshot(C)
                untouched_d = snapshot(D)

                print("[PASS] Four fictional sessions prepared")
                print("[PASS] Historical malformed fixture prepared")


                original_root = (
                    isolated/"original_uploads"
                ).resolve()

                original_root.mkdir(
                    parents=True,exist_ok=True
                )

                for context,label,identities in [
                    (A,"A",["doc_1","doc_2"]),
                    (C,"C",["doc_1"])
                ]:

                    ws = context["workspace_id"]

                    folder = Path(
                        files_routes._ws_dir(ws)
                    ).resolve()

                    idx = Path(
                        files_routes._index_path(ws)
                    ).resolve()

                    assert original_root in folder.parents
                    assert idx.parent == folder

                    folder.mkdir(
                        parents=True,exist_ok=True
                    )

                    records = []

                    for identity in identities:

                        stored = identity+"__original.html"

                        article = (
                            label+" ORIGINAL UPLOAD "+
                            identity
                        )

                        (folder/stored).write_text(
                            "<html><body><p>"+
                            article+
                            "</p></body></html>",
                            encoding="utf-8"
                        )

                        records.append({
                            "doc_id":identity,
                            "filename":identity+".html",
                            "stored_name":stored,
                            "ext":".html",
                            "content_type":"text/html"
                        })

                    idx.write_text(
                        json.dumps(records,indent=2),
                        encoding="utf-8"
                    )

                def originals_snapshot():

                    return {
                        p.relative_to(original_root).as_posix():
                            sha(p.read_bytes())

                        for p in original_root.rglob("*")
                        if p.is_file()
                    }

                originals_before = originals_snapshot()

                def preview_check(name, condition, evidence):

                    status = "PASS" if condition else "FAIL"

                    native_preview_checks.append({
                        "name":name,
                        "status":status,
                        "evidence":evidence
                    })

                    print("["+status+"]",name,flush=True)

                    if not condition:
                        print(evidence,flush=True)

                def native_preview(ctx,identity):

                    return client.get(
                        "/api/files/preview",
                        params={
                            "workspace_id":ctx["workspace_id"],
                            "doc_id":identity
                        }
                    )

                for context,label in [(A,"A"),(C,"C")]:

                    response = native_preview(context,"doc_1")
                    data = response.json()

                    preview_check(
                        label+" original preview identity and content",

                        response.status_code==200
                        and data.get("workspace_id")==
                            context["workspace_id"]
                        and data.get("doc_id")=="doc_1"
                        and label+" ORIGINAL UPLOAD doc_1"
                            in str(data.get("text","")),

                        {
                            "status":response.status_code,
                            "response":data
                        }
                    )

                missing = native_preview(C,"doc_2")

                preview_check(
                    "Missing original does not fall back across workspaces",
                    missing.status_code==404,
                    {"status":missing.status_code}
                )

                preview_check(
                    "Original preview endpoint is read-only",
                    originals_snapshot()==originals_before,
                    {}
                )



                class Handler(BaseHTTPRequestHandler):

                    def log_message(self,*args):
                        pass

                    def send_data(
                        self,data,status=200,
                        kind="application/json"
                    ):

                        self.send_response(status)
                        self.send_header("Content-Type",kind)
                        self.send_header(
                            "Content-Length",str(len(data))
                        )
                        self.send_header(
                            "Cache-Control","no-store"
                        )
                        self.send_header(
                            "Content-Security-Policy",
                            "default-src 'self' data: blob:; "
                            "script-src 'self' 'unsafe-inline' "
                            "'unsafe-eval' blob:; "
                            "style-src 'self' 'unsafe-inline'; "
                            "img-src 'self' data: blob:; "
                            "connect-src 'self'; "
                            "object-src 'none'; "
                            "frame-src 'none'; "
                            "form-action 'self'"
                        )

                        self.end_headers()
                        self.wfile.write(data)

                    def send_json(self,data,status=200):

                        return self.send_data(
                            json.dumps(data).encode("utf-8"),
                            status
                        )

                    def do_GET(self):

                        url = urlparse(self.path)
                        path = unquote(url.path)



                        if path == "/api/files/preview":

                            q = parse_qs(url.query)

                            ws = q.get(
                                "workspace_id",[""]
                            )[0]

                            did = q.get(
                                "doc_id",[""]
                            )[0]

                            if (
                                ws not in {
                                    pair[0] for pair in allowed
                                }
                                or did not in ["doc_1","doc_2"]
                            ):

                                return self.send_json(
                                    {"ok":False},403
                                )

                            response = client.get(
                                "/api/files/preview",

                                params={
                                    "workspace_id":ws,
                                    "doc_id":did
                                }
                            )

                            with guard:

                                preview_trace.append({
                                    "workspace_id":ws,
                                    "doc_id":did,
                                    "status":response.status_code,
                                    "response":response.json()
                                })

                            return self.send_data(
                                response.content,
                                response.status_code
                            )

                        if path==RESTORE:

                            q = parse_qs(url.query)

                            ws = q.get(
                                "workspace_id",[""]
                            )[0]

                            sid = q.get(
                                "session_id",[""]
                            )[0]

                            if (ws,sid) not in allowed:

                                return self.send_json(
                                    {"ok":False},403
                                )

                            response = client.get(
                                RESTORE,
                                params={
                                    "workspace_id":ws,
                                    "session_id":sid
                                }
                            )

                            with guard:

                                trace.append({
                                    "method":"GET",
                                    "workspace_id":ws,
                                    "session_id":sid,
                                    "status":response.status_code
                                })

                            return self.send_data(
                                response.content,
                                response.status_code
                            )

                        if path in ["/","/index.html"]:

                            return self.send_data(
                                html,
                                kind="text/html; charset=utf-8"
                            )

                        if path=="/assets/js/app.js":

                            return self.send_data(
                                instrumented,
                                kind="text/javascript; charset=utf-8"
                            )

                        if path.startswith("/api/"):

                            return self.send_json(
                                {"ok":False},403
                            )

                        file = (
                            public/path.lstrip("/")
                        ).resolve()

                        if (
                            not file.is_relative_to(public.resolve())
                            or not file.is_file()
                        ):

                            return self.send_json(
                                {"ok":False},404
                            )

                        kind = mimetypes.guess_type(
                            str(file)
                        )[0] or "application/octet-stream"

                        if file.suffix in [".js",".mjs"]:
                            kind="text/javascript"

                        return self.send_data(
                            file.read_bytes(),kind=kind
                        )

                    def do_POST(self):

                        length = int(
                            self.headers.get(
                                "Content-Length","0"
                            )
                        )

                        if not 0 < length <= 5000000:

                            return self.send_json(
                                {"ok":False},400
                            )

                        body = json.loads(
                            self.rfile.read(length)
                        )

                        path = urlparse(self.path).path

                        if path=="/__gate":

                            final = (
                                body.get("type")=="complete"
                            )

                            with guard:

                                if body.get("type")=="check":

                                    print(
                                        "["+body["status"]+"]",
                                        body["name"],
                                        flush=True
                                    )

                                    if body["status"]=="FAIL":

                                        print(
                                            body.get("error"),
                                            flush=True
                                        )

                                elif final:

                                    result.update(body)

                            self.send_json({"ok":True})

                            if final:
                                completed.set()

                            return

                        if path!=SAVE:

                            return self.send_json(
                                {"ok":False},403
                            )

                        ws=body.get("workspace_id")
                        sid=body.get("session_id")

                        if (ws,sid) not in allowed:

                            return self.send_json(
                                {"ok":False},403
                            )

                        session({
                            "workspace_id":ws,
                            "session_id":sid
                        })

                        response = client.post(
                            SAVE,json=body
                        )

                        with guard:

                            trace.append({
                                "method":"POST",
                                "workspace_id":ws,
                                "session_id":sid,
                                "status":response.status_code,
                                "expected_revision":
                                    body.get("expected_revision"),
                                "active_document_id":
                                    body.get("active_document_id"),
                                "documents":body.get("documents"),
                                "response":response.json()
                            })

                        return self.send_data(
                            response.content,
                            response.status_code
                        )

                server = ThreadingHTTPServer(
                    ("127.0.0.1",0),Handler
                )

                worker = threading.Thread(
                    target=server.serve_forever,
                    daemon=True
                )

                worker.start()

                browser_log = ""

                print()
                print("4 - ACTUAL EDITOR BROWSER REQUALIFICATION")

                try:

                    with TemporaryDirectory(
                        prefix="lc_phase12_5_selection_profile_",
                        ignore_cleanup_errors=True
                    ) as browser_tmp:

                        profile = Path(browser_tmp)/"profile"
                        log = Path(browser_tmp)/"browser.log"

                        port = server.server_address[1]

                        with log.open("wb") as output:

                            crash_events = {
                                "termination_executed":False,
                                "restart_executed":False
                            }

                            assert profile.resolve().is_relative_to(
                                Path(browser_tmp).resolve()
                            )

                            browser_args = [
                                str(browser),
                                "--headless=new",
                                "--disable-gpu",
                                "--no-first-run",
                                "--no-default-browser-check",
                                "--disable-background-networking",
                                "--disable-sync",
                                "--disable-background-timer-throttling",
                                "--disable-renderer-backgrounding",
                                "--user-data-dir="+str(profile),
                                f"http://127.0.0.1:{port}/"
                            ]

                            def start_test_browser():

                                return subprocess.Popen(
                                    browser_args,
                                    stdout=output,
                                    stderr=output
                                )

                            def terminate_test_tree(process, cleanup=False):

                                import re

                                previous_exit = process.poll()

                                if previous_exit is not None:

                                    assert cleanup, (
                                        "Test browser exited before forced termination"
                                    )

                                    return previous_exit

                                pid = process.pid

                                terminated = subprocess.run(
                                    [
                                        "taskkill.exe",
                                        "/PID", str(pid),
                                        "/T",
                                        "/F"
                                    ],
                                    capture_output=True,
                                    text=True,
                                    timeout=20
                                )

                                stdout = terminated.stdout or ""
                                stderr = terminated.stderr or ""

                                # Require termination evidence for the exact launched PID.

                                root_pattern = (
                                    r"(?m)^SUCCESS: The process with PID "
                                    + str(pid)
                                    + r"(?: \(child process of PID \d+\))?"
                                    + r" has been terminated\.[ \t]*$"
                                )

                                root_reported_terminated = bool(
                                    re.search(root_pattern, stdout)
                                )

                                # Permit only the specific already-exited process race.
                                # Access denied and all other errors remain fatal.

                                absent_pattern = (
                                    r"ERROR: The process with PID (\d+)"
                                    r"(?: \(child process of PID \d+\))?"
                                    r" could not be terminated\.\s*"
                                    r"Reason: There is no running instance of the task\."
                                )

                                absent_pids = [
                                    int(value)
                                    for value in re.findall(absent_pattern, stderr)
                                ]

                                unexpected_errors = re.sub(
                                    absent_pattern,
                                    "",
                                    stderr
                                ).strip()

                                # Verify actual process exit using the original Popen handle.

                                exit_code = process.wait(timeout=20)

                                assert process.poll() is not None

                                assert not unexpected_errors, (
                                    "Unexpected Windows termination error",
                                    stdout,
                                    stderr
                                )

                                if terminated.returncode != 0:

                                    assert absent_pids, (
                                        "Unexplained taskkill failure",
                                        terminated.returncode,
                                        stdout,
                                        stderr
                                    )

                                    assert (
                                        root_reported_terminated
                                        or (
                                            cleanup
                                            and pid in absent_pids
                                        )
                                    ), (
                                        "Main browser termination not established",
                                        stdout,
                                        stderr
                                    )

                                    print(
                                        "[PASS] Already-exited process race handled:",
                                        absent_pids,
                                        flush=True
                                    )

                                else:

                                    assert root_reported_terminated, (
                                        "Main browser termination evidence missing",
                                        stdout,
                                        stderr
                                    )

                                if not cleanup:

                                    assert root_reported_terminated

                                    assert pid not in absent_pids, (
                                        "Main browser exited before confirmed forced termination"
                                    )

                                    crash_events["termination_controller"] = {
                                        "target_pid": pid,
                                        "taskkill_returncode": terminated.returncode,
                                        "root_reported_terminated":
                                            root_reported_terminated,
                                        "actual_process_exit_verified": True,
                                        "already_exited_pids": absent_pids,
                                        "unexpected_errors": unexpected_errors,
                                        "exit_code": exit_code
                                    }

                                print(
                                    "[PASS] Actual test browser exit verified:",
                                    pid,
                                    "exit code:",
                                    exit_code,
                                    flush=True
                                )

                                return exit_code

                            def native_post_count():

                                with guard:
                                    return sum(
                                        x["method"]=="POST"
                                        for x in trace
                                    )

                            process = start_test_browser()

                            first_pid = process.pid

                            crash_events["first_pid"] = first_pid

                            finished = False

                            try:

                                first_finished = completed.wait(timeout=180)

                                finished = first_finished

                                if (
                                    first_finished
                                    and result.get("status")=="CRASH_READY"
                                ):

                                    assert process.poll() is None

                                    first_evidence = result.get("crashEvidence")

                                    assert isinstance(first_evidence,dict)

                                    assert len(first_evidence["checks"])==2

                                    assert all(
                                        x["status"]=="PASS"
                                        for x in first_evidence["checks"]
                                    )

                                    before_termination = native_post_count()

                                    assert before_termination > 0

                                    # Forced process-tree termination.
                                    # No graceful close or application shutdown call.

                                    exit_code = terminate_test_tree(process)

                                    crash_events.update({
                                        "termination_executed":True,
                                        "terminated_pid":first_pid,
                                        "termination_exit_code":exit_code,
                                        "native_posts_at_termination":before_termination,
                                        "native_posts_after_termination":
                                            native_post_count()
                                    })

                                    print(
                                        "[PASS] Dedicated browser process tree forcibly terminated:",
                                        first_pid,
                                        flush=True
                                    )

                                    # Verify that the expected pending edit did not
                                    # reach native storage during process termination.

                                    native_after_termination = client.get(
                                        RESTORE,
                                        params=A
                                    )

                                    assert native_after_termination.status_code==200

                                    crash_events["native_baseline_preserved_after_kill"] = (
                                        native_after_termination.json()
                                        == first_evidence["baseline"]
                                    )

                                    assert profile.is_dir()

                                    # Test-only evidence supplied in served JavaScript.
                                    # This does NOT populate localStorage, sessionStorage,
                                    # the Editor or the application's recovery cache.

                                    evidence_prefix = (
                                        "window.__LC_C2B_CRASH_EVIDENCE = "
                                        + json.dumps(
                                            first_evidence,
                                            ensure_ascii=True
                                        )
                                        + ";\n"
                                    ).encode("utf-8")

                                    instrumented = evidence_prefix + b'\n\n(function(){\n\n  const evidence=window.__LC_C2B_CRASH_EVIDENCE;\n\n  if(!evidence) return;\n\n  try{\n\n    window.__LC_C2B_PREBOOT_OBSERVATION={\n\n      origin:location.origin,\n\n      cacheKey:evidence.cacheKey,\n\n      raw:localStorage.getItem(evidence.cacheKey),\n\n      identity:{\n        workspace:localStorage.getItem("lc_workspace_id"),\n\n        legacyWorkspace:\n          localStorage.getItem("workspace_id"),\n\n        session:localStorage.getItem(\n          "lc_active_session_id_"+\n          evidence.baseline.workspace_id\n        )\n      }\n\n    };\n\n  }catch(error){\n\n    window.__LC_C2B_PREBOOT_OBSERVATION={\n      error:String(error)\n    };\n\n  }\n\n})();\n\n' + instrumented

                                    with guard:

                                        result.clear()
                                        completed.clear()

                                    # Restart against the same origin and same profile.

                                    process = start_test_browser()

                                    assert process.pid != first_pid

                                    crash_events.update({
                                        "restart_executed":True,
                                        "restarted_pid":process.pid,
                                        "same_profile_reused":True
                                    })

                                    print(
                                        "[PASS] New dedicated browser process started:",
                                        process.pid,
                                        flush=True
                                    )

                                    finished = completed.wait(timeout=180)

                                    crash_events["native_posts_after_restart"] = (
                                        native_post_count()
                                    )

                                    crash_events["restart_report_received"] = finished

                            finally:

                                if process.poll() is None:

                                    terminate_test_tree(process, cleanup=True)

                        browser_log=log.read_text(
                            encoding="utf-8",
                            errors="replace"
                        )[-6000:]

                        if not finished:

                            result.update({
                                "status":"REVIEW",
                                "error":
                                    "Browser final report unavailable"
                            })

                finally:

                    server.shutdown()
                    server.server_close()
                    worker.join(timeout=10)

                print()
                print("5 - NATIVE DISK EVIDENCE")



                disk_check(
                    "Original upload files unchanged",
                    originals_snapshot()==originals_before
                )

                disk_check(
                    "Historical malformed fixture unchanged",
                    snapshot(D)==untouched_d
                )

                disk_check(
                    "Navigation does not request native original preview",

                    len(preview_trace)==0
                    and result.get("previewRequests")==[]
                )

                posts = [
                    x for x in trace
                    if x["method"]=="POST"
                ]

                disk_check(
                    "Browser saves confined to fictional sessions",

                    bool(posts) and all(
                        (
                            x["workspace_id"],
                            x["session_id"]
                        ) in allowed

                        for x in posts
                    )
                )

                disk_check(
                    "Native saves retain revision receipts",

                    bool(posts) and all(
                        x["status"]==200
                        and x["response"].get(
                            "previous_revision"
                        )==x["expected_revision"]
                        and bool(
                            x["response"].get("revision")
                        )

                        for x in posts
                    )
                )



        finally:

            sys.modules.pop(module_name,None)

assert not isolated.exists()

print()
print("6 - FINAL APPLICATION PROTECTION")

verify_protected()

assert front.read_bytes()==front_raw
assert back.read_bytes()==back_raw
assert index.read_bytes()==index_raw

assert original_front_path.read_bytes()==original_front

assert front_candidate_path.read_bytes()==front_candidate

assert back_candidate_path.read_bytes()==back_candidate

print("[PASS] Installed application unchanged")
print("[PASS] Original frontend candidate preserved")
print("[PASS] Corrected frontend candidate preserved")
print("[PASS] Backend candidate preserved")
print("[PASS] Temporary native storage released")





















browser_checks=result.get("checks",[])

diagnostics=result.get("crashDiagnostics")

assert isinstance(diagnostics,dict), (
    "Restart diagnostic evidence missing"
)

process_verified=(
    crash_events.get("termination_executed") is True
    and crash_events.get("restart_executed") is True
    and crash_events.get("same_profile_reused") is True
    and crash_events.get("restart_report_received") is True
    and crash_events.get("first_pid")
        !=crash_events.get("restarted_pid")
)

native_unchanged=(
    crash_events.get(
        "native_baseline_preserved_after_kill"
    ) is True

    and crash_events.get("native_posts_at_termination")
        ==crash_events.get("native_posts_after_termination")
        ==crash_events.get("native_posts_after_restart")
)

verify_protected()

assert front.read_bytes()==front_raw
assert back.read_bytes()==back_raw

report=reports/(
    "PHASE12_11C2B_R1_TRIAL_"
    + 'STRICT_CHECKPOINT'
    + "_"
    + run_stamp
    + ".json"
)

record={
    "phase":"12.11C2B-R1",
    "trial":'STRICT_CHECKPOINT',
    "status":"DIAGNOSTIC_TRIAL_COMPLETED",

    "process_verified":process_verified,
    "native_unchanged":native_unchanged,

    "diagnostics":diagnostics,
    "process_evidence":crash_events,

    "browser_checks":browser_checks,
    "native_preview_checks":native_preview_checks,
    "disk_checks":disk_checks,

    "protected_files":gate["protected_files"],

    "application_files_modified":0,
    "application_recovery_cache_injected":False,
    "test_only_indexeddb_checkpoint":
        'STRICT_CHECKPOINT'=="STRICT_CHECKPOINT",

    "accepted_certification_checks_added":0,
    "production_activation":False
}

with report.open("x",encoding="utf-8") as handle:

    json.dump(
        record,
        handle,
        indent=2,
        ensure_ascii=True
    )

print("="*72)
print("DURABILITY TRIAL:",'STRICT_CHECKPOINT')
print("PROCESS VERIFIED:",process_verified)
print("NATIVE STORAGE UNCHANGED:",native_unchanged)
print("DIAGNOSTICS:")
print(json.dumps(diagnostics,indent=2,ensure_ascii=True))
print("TRIAL REPORT:",report)
print("="*72)

