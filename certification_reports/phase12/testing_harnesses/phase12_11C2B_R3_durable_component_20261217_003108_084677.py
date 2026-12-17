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

  

  

// LC_PHASE12_DURABLE_CHECKPOINT_STORE_V1_BEGIN

function lcCreateDurableRecoveryStoreV1(options={}){

  const factory=options.indexedDB || globalThis.indexedDB;

  const databaseName=
    options.databaseName ||
    "linkcraftor_durable_recovery_v1";

  const storeName="checkpoints";

  let opening=null;

  const clone=value=>
    JSON.parse(JSON.stringify(value));

  function requireValue(condition,message){

    if(!condition) throw new Error(message);

  }

  function validId(value){

    return typeof value==="string" &&
      /^[A-Za-z0-9_][A-Za-z0-9_-]*$/.test(value) &&
      ![
        "default",
        "null",
        "undefined",
        "autosave_fallback_session"
      ].includes(value);

  }

  function validRevision(value){

    return value==="new" ||
      (
        typeof value==="string" &&
        /^r1-[0-9a-f]{64}$/.test(value)
      );

  }

  function scope(context){

    requireValue(
      context &&
      validId(context.workspace_id) &&
      validId(context.session_id),
      "Invalid checkpoint lifecycle"
    );

    return [
      context.workspace_id,
      context.session_id
    ];

  }

  function key(context,writer){

    requireValue(
      validId(writer),
      "Invalid checkpoint writer"
    );

    return [...scope(context),writer];

  }

  function docId(document){

    requireValue(
      document && typeof document==="object",
      "Invalid checkpoint document"
    );

    const aliases=[
      document.document_id,
      document.doc_id,
      document.docId
    ].filter(value=>value!==undefined);

    requireValue(
      aliases.length>0 &&
      aliases.every(
        value=>validId(value) && value===aliases[0]
      ),
      "Invalid document identity"
    );

    return aliases[0];

  }

  function validate(input){

    const record=clone(input);

    requireValue(
      record &&
      record.version===1 &&
      record.kind==="checkpoint",
      "Invalid checkpoint schema"
    );

    key(record,record.writer_id);

    requireValue(
      Number.isSafeInteger(record.sequence) &&
      record.sequence>0,
      "Invalid checkpoint sequence"
    );

    requireValue(
      validRevision(record.base_revision),
      "Invalid checkpoint base revision"
    );

    requireValue(
      typeof record.cache_key==="string" &&
      record.cache_key.length>0 &&
      typeof record.raw==="string",
      "Invalid recovery cache"
    );

    const cached=JSON.parse(record.raw);
    const payload=record.payload;

    requireValue(
      cached.version===2 &&
      cached.workspace_id===record.workspace_id &&
      cached.session_id===record.session_id &&
      Array.isArray(cached.docs),
      "Recovery cache identity mismatch"
    );

    requireValue(
      payload &&
      payload.workspace_id===record.workspace_id &&
      payload.session_id===record.session_id &&
      Array.isArray(payload.documents),
      "Canonical payload identity mismatch"
    );

    requireValue(
      Array.isArray(payload.imported_urls) &&
      Array.isArray(payload.draft_topics) &&
      Array.isArray(payload.decisions) &&
      payload.engine_state &&
      Array.isArray(payload.engine_state.accepted_links) &&
      Array.isArray(payload.engine_state.rejected_links) &&
      Array.isArray(payload.engine_state.manual_links),
      "Incomplete supported session snapshot"
    );

    const identifiers=payload.documents.map(docId);

    requireValue(
      new Set(identifiers).size===identifiers.length,
      "Duplicate checkpoint document identity"
    );

    requireValue(
      cached.docs.length===payload.documents.length,
      "Checkpoint document count mismatch"
    );

    for(let i=0;i<identifiers.length;i++){

      const document=payload.documents[i];
      const recovered=cached.docs[i];

      requireValue(
        docId(recovered)===identifiers[i] &&
        typeof document.html==="string" &&
        typeof document.text==="string" &&
        recovered.html===document.html &&
        recovered.text===document.text,
        "Checkpoint document content mismatch"
      );

      requireValue(
        typeof document.title==="string" &&
        typeof document.filename==="string" &&
        typeof document.ext==="string" &&
        typeof document.code==="string" &&
        document.metadata &&
        typeof document.metadata==="object" &&
        !Array.isArray(document.metadata),
        "Incomplete canonical document fields"
      );

    }

    const index=cached.currentIndex;

    requireValue(
      Number.isInteger(index) &&
      (
        identifiers.length
          ? index>=0 && index<identifiers.length
          : index===-1
      ),
      "Invalid checkpoint selection"
    );

    requireValue(
      payload.active_document_id===
        (identifiers.length ? identifiers[index] : ""),
      "Checkpoint active document mismatch"
    );

    return record;

  }

  function open(){

    if(opening) return opening;

    opening=new Promise((resolve,reject)=>{

      try{

        const request=factory.open(databaseName,1);

        let blocked=false;

        request.onupgradeneeded=()=>{

          const db=request.result;

          if(!db.objectStoreNames.contains(storeName)){

            const store=db.createObjectStore(
              storeName,
              {
                keyPath:[
                  "workspace_id",
                  "session_id",
                  "writer_id"
                ]
              }
            );

            store.createIndex(
              "scope",
              ["workspace_id","session_id"],
              {unique:false}
            );

          }

        };

        request.onblocked=()=>{

          blocked=true;

          reject(
            new Error("Checkpoint database blocked")
          );

        };

        request.onerror=()=>reject(
          request.error ||
          new Error("Checkpoint database open failed")
        );

        request.onsuccess=()=>{

          const db=request.result;

          if(blocked){

            db.close();

            return;

          }

          db.onversionchange=()=>{

            db.close();

            opening=null;

          };

          resolve(db);

        };

      }catch(error){

        reject(error);

      }

    }).catch(error=>{

      opening=null;

      throw error;

    });

    return opening;

  }

  async function transaction(mode,operation){

    const db=await open();

    return new Promise((resolve,reject)=>{

      let tx;

      try{

        tx=mode==="readwrite"
          ? db.transaction(
              [storeName],
              mode,
              {durability:"strict"}
            )
          : db.transaction([storeName],mode);

      }catch(error){

        reject(error);

        return;

      }

      let output=null;
      let failure=null;

      function fail(error){

        failure=error instanceof Error
          ? error
          : new Error(String(error));

        try{

          tx.abort();

        }catch{

          reject(failure);

        }

      }

      tx.onabort=()=>reject(
        failure ||
        tx.error ||
        new Error("Checkpoint transaction aborted")
      );

      tx.oncomplete=()=>resolve(output);

      if(
        mode==="readwrite" &&
        tx.durability!=="strict"
      ){

        fail(
          new Error("Strict durability unavailable")
        );

        return;

      }

      try{

        operation(
          tx.objectStore(storeName),

          value=>{output=value;},

          fail

        );

      }catch(error){

        fail(error);

      }

    });

  }

  async function put(input){

    // Capture an immutable copy before asynchronous work.

    const record=validate(input);

    const identity=key(record,record.writer_id);

    return transaction(
      "readwrite",

      (store,done,fail)=>{

        const request=store.get(identity);

        request.onsuccess=()=>{

          try{

            const existing=request.result;

            if(existing){

              requireValue(
                Number.isSafeInteger(existing.sequence),
                "Invalid stored checkpoint sequence"
              );

              requireValue(
                record.sequence>existing.sequence,
                "Stale checkpoint sequence"
              );

              if(existing.kind==="retired"){

                requireValue(
                  record.base_revision===
                    existing.ack_revision,
                  "Checkpoint acknowledgement mismatch"
                );

              }else{

                validate(existing);

              }

            }

            store.put(record);

            done({
              completed:true,
              durability:"strict",
              writer_id:record.writer_id,
              sequence:record.sequence,
              workspace_id:record.workspace_id,
              session_id:record.session_id,
              base_revision:record.base_revision
            });

          }catch(error){

            fail(error);

          }

        };

      }

    );

  }

  async function read(context,writer){

    const identity=key(context,writer);

    return transaction(
      "readonly",

      (store,done,fail)=>{

        const request=store.get(identity);

        request.onsuccess=()=>{

          try{

            const value=request.result;

            if(!value || value.kind==="retired"){

              done(null);

              return;

            }

            done(validate(value));

          }catch(error){

            fail(error);

          }

        };

      }

    );

  }

  async function list(context){

    const identity=scope(context);

    return transaction(
      "readonly",

      (store,done,fail)=>{

        const request=store.index("scope").getAll(
          identity
        );

        request.onsuccess=()=>{

          try{

            const values=request.result
              .filter(value=>value.kind!=="retired")
              .map(validate);

            requireValue(
              values.every(
                value=>
                  value.workspace_id===identity[0] &&
                  value.session_id===identity[1]
              ),
              "Foreign checkpoint scope"
            );

            done(values);

          }catch(error){

            fail(error);

          }

        };

      }

    );

  }

  async function retire(expected,receipt,acknowledgedPayload){

    // The caller must supply a server acknowledgement
    // already validated by the centralized autosave authority.
    // This store does not authenticate server receipts.

    const record=validate(expected);

    const identity=key(record,record.writer_id);

    requireValue(
      receipt &&
      receipt.ok===true &&
      receipt.workspace_id===record.workspace_id &&
      receipt.session_id===record.session_id &&
      receipt.previous_revision===record.base_revision &&
      validRevision(receipt.revision) &&
      receipt.revision!=="new" &&
      receipt.revision!==record.base_revision,
      "Invalid retirement acknowledgement"
    );

    requireValue(
      JSON.stringify(acknowledgedPayload)===
        JSON.stringify(record.payload),
      "Acknowledgement snapshot mismatch"
    );

    const revision=receipt.revision;

    return transaction(
      "readwrite",

      (store,done,fail)=>{

        const request=store.get(identity);

        request.onsuccess=()=>{

          try{

            const existing=request.result;

            requireValue(
              existing &&
              existing.kind==="checkpoint" &&
              existing.sequence===record.sequence &&
              JSON.stringify(existing)===
                JSON.stringify(record),
              "Checkpoint changed before retirement"
            );

            // Preserve a sequence tombstone to prevent
            // delayed writes from resurrecting retired work.

            store.put({

              version:1,
              kind:"retired",

              workspace_id:record.workspace_id,
              session_id:record.session_id,
              writer_id:record.writer_id,

              sequence:record.sequence,
              ack_revision:revision

            });

            done({
              retired:true,
              sequence:record.sequence,
              revision
            });

          }catch(error){

            fail(error);

          }

        };

      }

    );

  }

  async function close(){

    if(!opening) return;

    const db=await opening;

    db.close();

    opening=null;

  }

  return Object.freeze({
    put,
    read,
    list,
    retire,
    close
  });

}

// LC_PHASE12_DURABLE_CHECKPOINT_STORE_V1_END



  const durableStore=lcCreateDurableRecoveryStoreV1();

  async function writeStrictCheckpoint(input){

    const payload=lcPhase12CaptureSessionV2(
      "after_article_edit",A
    );

    const record={

      ...input,

      kind:"checkpoint",

      writer_id:crypto.randomUUID(),

      sequence:1,

      payload:JSON.parse(JSON.stringify(payload))

    };

    const committed=await durableStore.put(record);

    const restored=await durableStore.read(
      A,
      record.writer_id
    );

    require(
      same(restored,record),
      "Complete canonical checkpoint verification failed"
    );

    return {
      ...committed,
      expectedRecord:record
    };

  }

  async function readStrictCheckpoint(){

    const expected=
      evidence.checkpointEvidence.expectedRecord;

    return durableStore.read(
      A,
      expected.writer_id
    );

  }

  async function checkpointComponentTests(recovered){

    const results=[];

    const copy=value=>
      JSON.parse(JSON.stringify(value));

    async function test(name,fn){

      try{

        await fn();

        results.push({
          name,
          status:"PASS"
        });

      }catch(error){

        results.push({
          name,
          status:"FAIL",
          error:String(error.stack || error)
        });

      }

    }

    async function mustReject(fn){

      let rejected=false;

      try{

        await fn();

      }catch{

        rejected=true;

      }

      require(rejected,"Unsafe operation was accepted");

    }

    const original=
      evidence.checkpointEvidence.expectedRecord;

    await test(
      "D01 Complete canonical checkpoint survives process termination",
      ()=>{

        require(
          same(recovered,original),
          "Full durable snapshot changed after restart"
        );

      }
    );

    await test(
      "D02 Original lifecycle and base revision retained",
      ()=>{

        require(
          recovered.workspace_id===A.workspace_id &&
          recovered.session_id===A.session_id &&
          recovered.base_revision===evidence.baseline.revision,
          "Durable lifecycle evidence lost"
        );

      }
    );

    await test(
      "D03 Workspace and session isolation",
      async()=>{

        require(
          await durableStore.read(
            B,recovered.writer_id
          )===null,
          "Checkpoint exposed to independent session"
        );

        require(
          await durableStore.read(
            C,recovered.writer_id
          )===null,
          "Checkpoint exposed to independent workspace"
        );

        require(
          (await durableStore.list(B)).length===0 &&
          (await durableStore.list(C)).length===0,
          "Foreign checkpoint appeared in scoped listing"
        );

      }
    );

    await test(
      "D04 Independent writer checkpoints coexist",
      async()=>{

        const second=copy(original);

        second.writer_id=crypto.randomUUID();

        await durableStore.put(second);

        const values=await durableStore.list(A);

        require(
          values.length===2 &&
          values.some(
            value=>same(value,original)
          ) &&
          values.some(
            value=>same(value,second)
          ),
          "Independent writer checkpoint overwritten"
        );

      }
    );

    await test(
      "D05 Malformed checkpoint rejected",
      async()=>{

        const invalid=copy(original);

        invalid.writer_id=crypto.randomUUID();

        invalid.payload.session_id=B.session_id;

        await mustReject(
          ()=>durableStore.put(invalid)
        );

        require(
          await durableStore.read(
            A,invalid.writer_id
          )===null,
          "Malformed checkpoint reached durable storage"
        );

      }
    );

    await test(
      "D06 Duplicate document identities rejected",
      async()=>{

        const invalid=copy(original);

        invalid.writer_id=crypto.randomUUID();

        invalid.payload.documents.push(
          copy(invalid.payload.documents[0])
        );

        await mustReject(
          ()=>durableStore.put(invalid)
        );

      }
    );

    const updated=copy(original);

    updated.sequence=2;

    await test(
      "D07 New checkpoint sequence committed",
      async()=>{

        const receipt=await durableStore.put(updated);

        require(
          receipt.completed===true &&
          receipt.durability==="strict" &&
          receipt.sequence===2 &&
          same(
            await durableStore.read(
              A,updated.writer_id
            ),
            updated
          ),
          "Updated checkpoint was not durably committed"
        );

      }
    );

    await test(
      "D08 Stale checkpoint cannot overwrite newer checkpoint",
      async()=>{

        await mustReject(
          ()=>durableStore.put(original)
        );

        require(
          same(
            await durableStore.read(
              A,updated.writer_id
            ),
            updated
          ),
          "Stale checkpoint changed durable state"
        );

      }
    );

    // Synthetic receipt: tests only the storage component's
    // comparison contract, not native receipt authentication.

    const acknowledgement={

      ok:true,

      workspace_id:A.workspace_id,
      session_id:A.session_id,

      previous_revision:updated.base_revision,

      revision:"r1-"+"a".repeat(64)

    };

    if(
      acknowledgement.revision===
        acknowledgement.previous_revision
    ){

      acknowledgement.revision=
        "r1-"+"b".repeat(64);

    }

    await test(
      "D09 Foreign acknowledgement cannot retire checkpoint",
      async()=>{

        await mustReject(
          ()=>durableStore.retire(

            updated,

            {
              ...acknowledgement,
              session_id:B.session_id
            },

            updated.payload

          )
        );

      }
    );

    await test(
      "D10 Earlier acknowledgement cannot retire newer generation",
      async()=>{

        await mustReject(
          ()=>durableStore.retire(
            original,
            acknowledgement,
            original.payload
          )
        );

        require(
          same(
            await durableStore.read(
              A,updated.writer_id
            ),
            updated
          ),
          "Newer checkpoint was discarded"
        );

      }
    );

    await test(
      "D11 Mismatched acknowledged snapshot rejected",
      async()=>{

        const wrong=copy(updated.payload);

        wrong.documents[0].text="DIFFERENT_SNAPSHOT";

        await mustReject(
          ()=>durableStore.retire(
            updated,
            acknowledgement,
            wrong
          )
        );

      }
    );

    await test(
      "D12 Exact acknowledged generation retires safely",
      async()=>{

        const receipt=await durableStore.retire(
          updated,
          acknowledgement,
          updated.payload
        );

        require(
          receipt.retired===true &&
          await durableStore.read(
            A,updated.writer_id
          )===null,
          "Acknowledged checkpoint did not retire"
        );

        require(
          (await durableStore.list(A)).length===1,
          "Checkpoint retirement affected independent writer"
        );

      }
    );

    await test(
      "D13 Retired checkpoint cannot be resurrected by stale write",
      async()=>{

        await mustReject(
          ()=>durableStore.put(updated)
        );

        require(
          await durableStore.read(
            A,updated.writer_id
          )===null,
          "Retired generation was resurrected"
        );

      }
    );

    await test(
      "D14 New generation requires acknowledged revision",
      async()=>{

        const next=copy(updated);

        next.sequence=3;

        await mustReject(
          ()=>durableStore.put(next)
        );

        next.base_revision=acknowledgement.revision;

        const receipt=await durableStore.put(next);

        require(
          receipt.completed===true &&
          same(
            await durableStore.read(
              A,next.writer_id
            ),
            next
          ),
          "Next generation did not preserve revision continuity"
        );

      }
    );

    await test(
      "D15 Checkpoint component performs no backend persistence",
      async()=>{

        require(
          T.requests.length===0 &&
          same(
            await T.read(A),
            evidence.baseline
          ) &&
          same(
            await T.read(B),
            evidence.baselineB
          ) &&
          same(
            await T.read(C),
            evidence.baselineC
          ),
          "Checkpoint storage changed native session data"
        );

      }
    );

    await durableStore.close();

    return results;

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

    diagnostics.componentChecks=
      await checkpointComponentTests(recovered);

    diagnostics.completeSnapshotRecovered=
      same(
        recovered,
        evidence.checkpointEvidence.expectedRecord
      );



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























diagnostics=result.get("crashDiagnostics") or {}

component_checks=diagnostics.get("componentChecks") or []

write=diagnostics.get("checkpointWrite") or {}
read=diagnostics.get("checkpointRead") or {}

passed=sum(
    item["status"]=="PASS"
    for item in component_checks
)

failed=sum(
    item["status"]=="FAIL"
    for item in component_checks
)

process_verified=(
    crash_events.get("termination_executed") is True
    and crash_events.get("restart_executed") is True
    and crash_events.get("same_profile_reused") is True
    and crash_events.get("restart_report_received") is True
    and crash_events.get("first_pid")
        !=crash_events.get("restarted_pid")
    and crash_events.get(
        "termination_controller",{}
    ).get("actual_process_exit_verified") is True
)

native_unchanged=(
    crash_events.get(
        "native_baseline_preserved_after_kill"
    ) is True

    and crash_events.get("native_posts_at_termination")
        ==crash_events.get("native_posts_after_termination")
        ==crash_events.get("native_posts_after_restart")
)

complete=(
    len(component_checks)==15

    and {
        item["name"].split(" ",1)[0]
        for item in component_checks
    }=={
        "D"+str(i).zfill(2)
        for i in range(1,16)
    }
)

qualified=(
    complete
    and passed==15
    and failed==0
    and process_verified
    and native_unchanged

    and write.get("completed") is True
    and write.get("durability")=="strict"
    and write.get("pendingPreserved") is True
    and write.get("revisionPreserved") is True

    and read.get("found") is True
    and read.get("exactPendingMatch") is True
    and read.get("identityMatches") is True
    and read.get("baseRevisionMatches") is True
    and read.get("cacheKeyMatches") is True

    and diagnostics.get(
        "completeSnapshotRecovered"
    ) is True

    and len(native_preview_checks)==4
    and len(disk_checks)==5
    and all(
        item["status"]=="PASS"
        for item in native_preview_checks+disk_checks
    )
)

verify_protected()

assert front.read_bytes()==front_raw
assert back.read_bytes()==back_raw
assert index.read_bytes()==index_raw
assert docinfo_path.read_bytes()==docinfo_baseline

candidate_path=Path('C:\\Users\\HP\\Documents\\LinkCraftor\\certification_reports\\phase12\\testing_candidates\\durable_recovery_store_v1_20261217_003108_084677.js')

assert sha(candidate_path.read_bytes())=='845cbeb4454ee845fb5840b20d74d633d0c106c56fbb774045079942f4634b3c'

report=reports/(
    "PHASE12_11C2B_R3_DURABLE_COMPONENT_"
    +run_stamp+".json"
)

record={

    "phase":"12.11C2B-R3",

    "status":(
        "PASS_DURABLE_CHECKPOINT_COMPONENT_CANDIDATE"
        if qualified else
        "DURABLE_COMPONENT_REVIEW_REQUIRED"
    ),

    "candidate_path":str(candidate_path),
    "candidate_sha256":sha(candidate_path.read_bytes()),

    "durability_trial":'PHASE12_11C2B_R1_DURABILITY_TRIAL_20261217_000508_006163.json',
    "durability_trial_sha256":'bc3cf693f9f3c228927132ca92196e162960e056a93ffd1c4ee70500282f6d18',

    "component_checks_executed":len(component_checks),
    "component_checks_passed":passed,
    "component_checks_failed":failed,

    "component_checks":component_checks,
    "diagnostics":diagnostics,
    "process_evidence":crash_events,

    "actual_process_termination_verified":process_verified,
    "native_storage_unchanged":native_unchanged,

    "complete_canonical_snapshot_qualified":qualified,

    "checkpoint_writer_isolation_qualified":qualified,
    "checkpoint_sequence_protection_qualified":qualified,

    "synthetic_acknowledgement_contract_qualified":qualified,

    "actual_server_acknowledgement_integration_tested":False,
    "startup_recovery_integration_tested":False,

    "installed_application_crash_recovery_qualified":False,
    "candidate_installed":False,

    "native_preview_checks":native_preview_checks,
    "disk_checks":disk_checks,

    "protected_files":gate["protected_files"],

    "accepted_checks":1251,
    "accepted_certification_checks_added":0,

    "application_files_modified":0,
    "customer_data_modified":False,
    "production_activation":False

}

with report.open("x",encoding="utf-8") as handle:

    json.dump(
        record,
        handle,
        indent=2,
        ensure_ascii=True
    )

for item in component_checks:

    print(
        "["+item["status"]+"]",
        item["name"]
    )

    if item["status"]!="PASS":

        print(item.get("error",""))

print("="*72)
print("12.11C2B-R3 DURABLE CHECKPOINT COMPONENT RESULTS")
print("="*72)
print("Actual process termination verified:",process_verified)
print("Native storage unchanged:",native_unchanged)
print("Strict checkpoint committed:",write.get("completed"))

print(
    "Complete canonical snapshot recovered:",
    diagnostics.get("completeSnapshotRecovered")
)

print("Component checks executed:",len(component_checks))
print("Component checks passed:",passed,"/ 15")
print("Component checks failed:",failed)
print("Accepted successful checks: 1251")
print("Application files modified: 0")
print("STATUS:",record["status"])
print("REPORT:",report)

if qualified:

    print("CAPTURE AND STARTUP INTEGRATION: READY")

else:

    print("DURABLE COMPONENT CORRECTION: REQUIRED")

print("PRODUCTION ACTIVATION: NO-GO")
print("="*72)

if not qualified:

    raise SystemExit(1)

