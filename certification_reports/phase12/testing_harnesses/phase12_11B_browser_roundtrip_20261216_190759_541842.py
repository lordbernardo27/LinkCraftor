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
    "PHASE12_11A_FINAL_INTEGRATION_GATE_"
    "20261216_190415_149921.json"
)

gate = load(gate_path)

assert gate["phase12_11A_integration_gate_passed"] is True
assert gate["cumulative_successful_checks"] == 1183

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

  

  

  

  

  const roundtripClone=value=>
    JSON.parse(JSON.stringify(value));

  function roundtripNormalize(value){

    if(Array.isArray(value)){
      return value.map(roundtripNormalize);
    }

    if(value && typeof value==="object"){

      const output={};

      for(const key of Object.keys(value).sort()){
        output[key]=roundtripNormalize(value[key]);
      }

      return output;
    }

    return value;
  }

  function roundtripEqual(actual,expected,label){

    require(
      JSON.stringify(roundtripNormalize(actual))===
      JSON.stringify(roundtripNormalize(expected)),
      label+": "+JSON.stringify({
        actual,expected
      })
    );

  }

  const richMetadataA={
    author:"Synthetic browser qualification",
    language:"en",
    tags:["alpha","beta"],
    custom_fields:{
      classification:"fictional",
      reviewed:true,
      priority:3,
      optional:null
    },
    nested:[
      {key:"first",value:12},
      {key:"second",value:false}
    ],
    unicode:"Semantic test \u03b1 \u03b2"
  };

  const richMetadataB={
    independent:true,
    tags:["second-document"],
    nested:{level:2}
  };

  const richEngine={
    last_engine_run:{
      run_id:"fictional_browser_run",
      completed_at:"2026-12-16T12:00:00Z",
      status:"completed",
      summary:{matched:3,unmatched:1}
    },
    accepted_links:[
      {
        anchor:"accepted example",
        url:"https://example.com/accepted",
        document_id:"doc_1"
      }
    ],
    rejected_links:[
      {
        anchor:"rejected example",
        url:"https://example.com/rejected",
        document_id:"doc_1"
      }
    ],
    manual_links:[
      {
        anchor:"manual example",
        url:"https://example.com/manual",
        document_id:"doc_2"
      }
    ]
  };

  const richDecisions=[
    {
      document_id:"doc_1",
      anchor:"accepted example",
      url:"https://example.com/accepted",
      decision:"accepted"
    },
    {
      document_id:"doc_2",
      anchor:"rejected example",
      url:"https://example.com/rejected",
      decision:"rejected"
    }
  ];

  const engineFields=[
    "last_engine_run",
    "accepted_links",
    "rejected_links",
    "manual_links"
  ];

  function roundtripCapture(){

    const context=ctx();

    require(context,"No active qualification lifecycle");

    return lcPhase12CaptureSessionV2(
      "after_article_edit",context
    );
  }

  function verifyRichCapture(payload){

    require(
      payload.documents.length===2,
      "Expected exactly two documents"
    );

    const first=payload.documents[0];
    const second=payload.documents[1];

    roundtripEqual(
      first.metadata,richMetadataA,
      "First document metadata"
    );

    roundtripEqual(
      second.metadata,richMetadataB,
      "Second document metadata"
    );

    require(
      first.document_id==="doc_1" &&
      second.document_id==="doc_2",
      "Document identity or order changed"
    );

    require(
      first.ext===".html" &&
      second.ext===".md",
      "Captured document extensions incorrect"
    );

    require(
      first.code==="DOC_FIRST" &&
      second.code==="DOC_SECOND",
      "Captured document codes incorrect"
    );

    for(const key of engineFields){

      roundtripEqual(
        payload.engine_state[key],
        richEngine[key],
        "Captured engine field "+key
      );

    }

    roundtripEqual(
      payload.decisions,
      richDecisions,
      "Captured decisions"
    );

  }

  function verifyNativeRoundtrip(saved,expected){

    require(
      saved.workspace_id===expected.workspace_id &&
      saved.session_id===expected.session_id,
      "Native roundtrip lifecycle mismatch"
    );

    require(
      saved.documents.active_document_id===
        expected.active_document_id,
      "Native active-document identity mismatch"
    );

    require(
      saved.documents.documents.length===
        expected.documents.length,
      "Native document count mismatch"
    );

    for(let i=0;i<expected.documents.length;i++){

      const actual=saved.documents.documents[i];
      const wanted=expected.documents[i];

      for(const field of [
        "document_id",
        "title",
        "filename",
        "ext",
        "code",
        "html",
        "text",
        "metadata"
      ]){

        require(
          Object.prototype.hasOwnProperty.call(
            actual,field
          ),
          "Native document field missing: "+field
        );

        roundtripEqual(
          actual[field],
          wanted[field],
          "Native document "+i+" field "+field
        );

      }

    }

    for(const key of engineFields){

      roundtripEqual(
        saved.engine_state[key],
        expected.engine_state[key],
        "Native engine field "+key
      );

    }

    roundtripEqual(
      saved.decisions.decisions,
      expected.decisions,
      "Native decisions"
    );

  }

  function verifyRestoredRoundtrip(saved){

    const payload=roundtripCapture();

    verifyNativeRoundtrip(saved,payload);

    require(
      state()?.confirmed===true &&
      state()?.pending===false &&
      state()?.saving===false &&
      state()?.revision===saved.revision,
      "Restored acknowledgement baseline invalid"
    );

    return payload;

  }

  let richSaved=null;
  let baselineB=null;
  let baselineC=null;
  let clearedSaved=null;

  // ----------------------------------------------------------
  // B01: CAPTURE THE COMPLETE SUPPORTED EDITOR STATE
  // ----------------------------------------------------------

  await check(
    "B01 Complete rich Editor capture",
    async()=>{

      baselineB=await T.read(B);
      baselineC=await T.read(C);

      await position(A,0);

      require(
        docs.length===2,
        "Initial fictional document collection unavailable"
      );

      docs[0].metadata=roundtripClone(richMetadataA);
      docs[1].metadata=roundtripClone(richMetadataB);

      docs[0].filename="doc_1.html";
      docs[0].ext=".html";
      docs[0].code="DOC_FIRST";

      docs[1].filename="doc_2.md";
      docs[1].ext=".md";
      docs[1].code="DOC_SECOND";

      window.LC_LAST_ENGINE_RUN=
        roundtripClone(richEngine.last_engine_run);

      window.LC_ACCEPTED_LINKS=
        roundtripClone(richEngine.accepted_links);

      window.LC_REJECTED_LINKS=
        roundtripClone(richEngine.rejected_links);

      window.LC_MANUAL_LINKS=
        roundtripClone(richEngine.manual_links);

      window.LC_LINK_DECISIONS=
        roundtripClone(richDecisions);

      edit("Extended browser qualification first article");

      const captured=roundtripCapture();

      verifyRichCapture(captured);

      require(
        captured.documents[0].text===
          "Extended browser qualification first article",
        "Actual article edit not captured"
      );

      require(
        state()?.pending===true,
        "Extended captured changes were not scheduled"
      );

    },
    false
  );

  // ----------------------------------------------------------
  // B02: ACTUAL BROWSER TO NATIVE STORAGE
  // ----------------------------------------------------------

  await check(
    "B02 Rich Editor snapshot survives native persistence",
    async()=>{

      const expected=roundtripCapture();

      verifyRichCapture(expected);

      const before=T.requests.length;
      const revision=state().revision;

      await flush();

      richSaved=await T.read(A);

      verifyNativeRoundtrip(richSaved,expected);

      require(
        richSaved.revision!==revision &&
        richSaved.revision===state().revision &&
        T.requests.length===before+1 &&
        !state().pending,
        "Rich persistence receipt or request count invalid"
      );

    },
    false
  );

  // ----------------------------------------------------------
  // B03: NATIVE STORAGE BACK TO THE EDITOR
  // ----------------------------------------------------------

  await check(
    "B03 Complete rich session reconstructs after switching",
    async()=>{

      require(richSaved,"B02 persisted fixture unavailable");

      await restore(B);
      await restore(A);

      const restored=verifyRestoredRoundtrip(richSaved);

      verifyRichCapture(restored);

      require(
        currentIndex===0 &&
        window.LC_ACTIVE_DOC_ID==="doc_1",
        "Restored active document incorrect"
      );

    },
    false
  );

  // ----------------------------------------------------------
  // B04: ORDINARY EDIT MUST PRESERVE NON-EDITED FIELDS
  // ----------------------------------------------------------

  await check(
    "B04 Article edit after restoration retains rich state",
    async()=>{

      require(richSaved,"Rich persistence fixture unavailable");

      await position(A,0);

      const revision=state().revision;
      const before=T.requests.length;

      edit("Ordinary edit following rich restoration");

      const expected=roundtripCapture();

      verifyRichCapture(expected);

      await flush();

      const saved=await T.read(A);

      verifyNativeRoundtrip(saved,expected);

      require(
        saved.revision!==revision &&
        T.requests.length===before+1,
        "Restored article edit did not persist exactly once"
      );

      roundtripEqual(
        saved.documents.documents[1],
        richSaved.documents.documents[1],
        "Untouched second document"
      );

      richSaved=saved;

    },
    false
  );

  // ----------------------------------------------------------
  // B05: SECOND DOCUMENT AND METADATA UPDATE
  // ----------------------------------------------------------

  await check(
    "B05 Independent second-document update roundtrip",
    async()=>{

      await position(A,1);

      const firstBefore=roundtripClone(
        roundtripCapture().documents[0]
      );

      docs[1].metadata={
        ...roundtripClone(richMetadataB),
        nested:{
          level:3,
          updated:true
        }
      };

      docs[1].code="DOC_SECOND_UPDATED";

      edit("Updated second article");

      const expected=roundtripCapture();

      require(
        expected.documents[1].code==="DOC_SECOND_UPDATED" &&
        expected.documents[1].metadata.nested.level===3 &&
        expected.documents[1].metadata.nested.updated===true,
        "Second-document update not captured"
      );

      roundtripEqual(
        expected.documents[0],
        firstBefore,
        "First document changed during second-document edit"
      );

      await flush();

      const saved=await T.read(A);

      verifyNativeRoundtrip(saved,expected);

      await restore(C);
      await restore(A);

      verifyRestoredRoundtrip(saved);

      require(
        currentIndex===1 &&
        window.LC_ACTIVE_DOC_ID==="doc_2",
        "Second document was not restored as active"
      );

      richSaved=saved;

    },
    false
  );

  // ----------------------------------------------------------
  // B06: SESSION AND WORKSPACE ISOLATION
  // ----------------------------------------------------------

  await check(
    "B06 Extended rich state remains session-isolated",
    async()=>{

      require(
        baselineB && baselineC,
        "Isolation baselines unavailable"
      );

      roundtripEqual(
        await T.read(B),
        baselineB,
        "Independent same-workspace session changed"
      );

      roundtripEqual(
        await T.read(C),
        baselineC,
        "Independent workspace changed"
      );

      await restore(B);

      verifyRestoredRoundtrip(baselineB);

      await restore(C);

      verifyRestoredRoundtrip(baselineC);

      await restore(A);

      verifyRestoredRoundtrip(richSaved);

    },
    false
  );

  // ----------------------------------------------------------
  // B07: DELIBERATE CLEARING OF RETAINED STATE
  // ----------------------------------------------------------

  await check(
    "B07 Explicit link-state clearing persists",
    async()=>{

      await position(A,0);

      window.LC_LAST_ENGINE_RUN=null;
      window.LC_ACCEPTED_LINKS=[];
      window.LC_REJECTED_LINKS=[];
      window.LC_MANUAL_LINKS=[];
      window.LC_LINK_DECISIONS=[];

      const before=T.requests.length;

      const result=await window.lcPhase12ManualSaveV1();

      require(
        result?.ok===true,
        "Manual persistence of explicitly cleared state failed"
      );

      clearedSaved=await T.read(A);

      for(const key of [
        "accepted_links",
        "rejected_links",
        "manual_links"
      ]){

        roundtripEqual(
          clearedSaved.engine_state[key],
          [],
          "Cleared engine field "+key
        );

      }

      require(
        clearedSaved.engine_state.last_engine_run===null,
        "Cleared last engine run reappeared"
      );

      roundtripEqual(
        clearedSaved.decisions.decisions,
        [],
        "Cleared decisions"
      );

      require(
        T.requests.length===before+1,
        "Explicit state clearing did not persist exactly once"
      );

      verifyRestoredRoundtrip(clearedSaved);

    },
    false
  );

  // ----------------------------------------------------------
  // B08: REPEATED RESTORATION AND CLEARED-STATE PROTECTION
  // ----------------------------------------------------------

  await check(
    "B08 Repeated restoration cannot resurrect cleared state",
    async()=>{

      require(
        clearedSaved,
        "Cleared-state fixture unavailable"
      );

      const before=T.requests.length;

      await restore(B);
      await restore(A);
      await restore(A);

      verifyRestoredRoundtrip(clearedSaved);

      require(
        T.requests.length===before &&
        docs.length===2,
        "Repeated restoration generated writes or duplicates"
      );

    },
    false
  );

  // ----------------------------------------------------------
  // B09: LOGOUT AND COMPLETE RESTORATION
  // ----------------------------------------------------------

  await check(
    "B09 Complete rich documents survive logout and restore",
    async()=>{

      await position(A,1);

      const saved=await T.read(A);
      const before=T.requests.length;

      const button=document.getElementById(
        "btnProfileLogout"
      );

      require(button,"Actual logout control unavailable");

      button.click();

      await until(
        ()=>!ctx() && !lcPhase12RuntimeV2().operation,
        10000
      );

      require(
        lcPhase12GetLiveBridgeV2()===null,
        "Logout did not release persistence binding"
      );

      await restore(A);

      verifyRestoredRoundtrip(saved);

      require(
        T.requests.length===before &&
        currentIndex===1,
        "Confirmed logout and restoration generated writes"
      );

    },
    false
  );

  // ----------------------------------------------------------
  // B10: FINAL RUNTIME AND ISOLATION PROTECTION
  // ----------------------------------------------------------

  await check(
    "B10 Extended roundtrip leaves clean runtime",
    async()=>{

      roundtripEqual(
        await T.read(B),
        baselineB,
        "Final independent session verification"
      );

      roundtripEqual(
        await T.read(C),
        baselineC,
        "Final independent workspace verification"
      );

      require(
        T.errors.length===0 &&
        T.previewRequests.length===0 &&
        !lcPhase12RuntimeV2().operation &&
        state()?.confirmed===true &&
        state()?.pending===false &&
        state()?.saving===false,
        JSON.stringify({
          errors:T.errors,
          previews:T.previewRequests
        })
      );

    },
    false
  );


  await T.report({
    type:"complete",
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

                            process = subprocess.Popen([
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
                            ],stdout=output,stderr=output)

                            try:

                                finished=completed.wait(
                                    timeout=180
                                )

                            finally:

                                if process.poll() is None:

                                    process.terminate()

                                    try:
                                        process.wait(timeout=10)

                                    except subprocess.TimeoutExpired:

                                        process.kill()
                                        process.wait()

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















browser_checks = result.get("checks",[])

groups = {
    "NATIVE_PREVIEW":native_preview_checks,
    "BROWSER_ROUNDTRIP":browser_checks,
    "DISK_PROTECTION":disk_checks
}

checks = [
    {"group":group,**item}
    for group,items in groups.items()
    for item in items
]

passed = sum(
    item["status"]=="PASS"
    for item in checks
)

failed = sum(
    item["status"]=="FAIL"
    for item in checks
)

complete = (
    len(native_preview_checks)==4
    and len(browser_checks)==10
    and len(disk_checks)==5
    and {
        item["name"].split(" ",1)[0]
        for item in browser_checks
    } == {
        "B"+str(i).zfill(2)
        for i in range(1,11)
    }
)

qualified = (
    complete
    and passed==19
    and failed==0
    and result.get("status")=="PASS"
    and not result.get("errors",[])
)

verify_protected()

assert front.read_bytes()==front_raw
assert back.read_bytes()==back_raw
assert index.read_bytes()==index_raw
assert docinfo_path.read_bytes()==docinfo_baseline

report = reports / (
    "PHASE12_11B_BROWSER_ROUNDTRIP_"+
    run_stamp+".json"
)

record = {
    "phase":"12.11B",
    "status":(
        "PASS_EXTENDED_BROWSER_ROUNDTRIP"
        if qualified else
        "BROWSER_ROUNDTRIP_REVIEW_REQUIRED"
    ),

    "previous_gate":gate_path.name,
    "previous_gate_sha256":sha(gate_path.read_bytes()),
    "previous_successful_checks":1183,

    "expected_checks":19,
    "checks_executed":len(checks),
    "checks_passed":passed,
    "checks_failed":failed,
    "checks":checks,
    "browser_result":result,

    "qualification_complete":complete,
    "protected_files":protected,

    "installed_frontend_sha256":sha(front_raw),
    "installed_backend_sha256":sha(back_raw),

    "actual_editor_browser_tested":True,
    "native_backend_tested":True,
    "synthetic_rich_editor_state_tested":True,
    "actual_link_decision_ui_creation_tested":False,
    "browser_crash_recovery_tested":False,

    "application_files_modified":0,
    "customer_data_modified":False,

    "phase12_11B_integration_gate_passed":False,
    "phase12_11_integration_gate_passed":False,
    "production_deployment_certified":False,
    "production_activation":False
}

with report.open("x",encoding="utf-8") as handle:

    json.dump(
        record,
        handle,
        indent=2,
        ensure_ascii=True
    )

assert load(report)==record

print("="*72)
print("12.11B EXTENDED BROWSER ROUNDTRIP RESULTS")
print("="*72)

for group,items in groups.items():

    print(
        group+":",
        sum(x["status"]=="PASS" for x in items),
        "/",len(items)
    )

for item in checks:

    if item["status"]!="PASS":
        print("[FAIL]",item)

print("Checks executed:",len(checks))
print("Checks passed:",passed,"/ 19")
print("Checks failed:",failed)
print("Qualification complete:",complete)
print("Application files modified: 0")
print("Previous accepted checks: 1183")
print("STATUS:",record["status"])
print("REPORT:",report)

if qualified:
    print("Cumulative successful checks:",1183+passed)
    print("12.11B INTEGRATION GATE: READY")
else:
    print("12.11B CORRECTION: REQUIRED")
    print("12.11C: BLOCKED")

print("PRODUCTION ACTIVATION: NO-GO")
print("="*72)

