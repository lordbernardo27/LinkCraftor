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




installation_path = reports / (
    "PHASE12_5_CANONICAL_NAVIGATION_INSTALLATION_"
    "20261215_190232_818165.json"
)

installation = load(installation_path)

assert installation["status"] == (
    "PASS_CANONICAL_NAVIGATION_INSTALLATION"
)

assert installation["cumulative_successful_checks"] == 839

gate_path = reports / installation["qualification_report"]

assert sha(gate_path.read_bytes()) == (
    installation["qualification_report_sha256"]
)

gate = load(gate_path)

assert gate["checks_passed"] == 23
assert gate["checks_failed"] == 0

front_raw = front.read_bytes()
back_raw = back.read_bytes()
index_raw = index.read_bytes()

assert sha(front_raw) == installation["frontend_sha256"]
assert sha(back_raw) == installation["backend_sha256"]
assert sha(front_raw) == gate["frontend_candidate_sha256"]

protected = installation["protected_files"]

def verify_protected():

    for relative,expected in protected.items():

        path = (root/relative).resolve()

        assert path.is_relative_to(root.resolve())
        assert path.is_file(),relative
        assert sha(path.read_bytes()) == expected,relative

verify_protected()

front_candidate = Path('C:\\Users\\HP\\Documents\\LinkCraftor\\certification_reports\\phase12\\integrity_candidates\\app.phase12_5_identity_rendering_20261215_212611_714555.candidate').read_bytes()
assert sha(front_candidate) == '3a1725951d058f81fcf619498c5c35cf7703bfa399968d95237cabbfef0e45a1'
back_candidate = back_raw

front_candidate_path = Path('C:\\Users\\HP\\Documents\\LinkCraftor\\certification_reports\\phase12\\integrity_candidates\\app.phase12_5_identity_rendering_20261215_212611_714555.candidate')
back_candidate_path = back

original_front_path = front
original_front = front_raw

run_stamp = stamp()

docinfo_path = (
    root/"frontend/public/assets/js/sidebar/docinfo.js"
)

docinfo_baseline = docinfo_path.read_bytes()

navigation_inventory = [
    {"line":number,"source":line.strip()}

    for number,line in enumerate(
        front_raw.decode("utf-8-sig").splitlines(),1
    )

    if any(
        term in line

        for term in [
            "lcPhase12NavigateDocumentV1",
            "loadAndRenderDocByIndex",
            "/api/files/preview"
        ]
    )
]

assert navigation_inventory

print("[PASS] Actual installed frontend selected")
print("[PASS] Installed protected files verified")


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

  await check("N01 Actual installed Editor initialized",async()=>{

    await until(()=>
      document.readyState==="complete" &&
      !!viewerEl &&
      !!btnPrevDoc &&
      !!btnNextDoc
    );

    require(!ctx(),"Unexpected initial lifecycle");

    require(
      T.requests.length===0,
      "Unexpected startup persistence"
    );
  });

  await check("N02 Next button persists active selection",async()=>{

    await position(A,0);

    const before=T.requests.length;
    const revision=state().revision;

    btnNextDoc.click();

    await until(()=>
      currentIndex===1 &&
      window.LC_ACTIVE_DOC_ID==="doc_2",
      5000
    );

    await flush();

    const saved=await T.read(A);

    require(
      saved.documents.active_document_id==="doc_2" &&
      saved.revision!==revision &&
      T.requests.length===before+1,

      "Next navigation failed to persist selection"
    );

  },false);

  await check("N03 Previous button persists active selection",async()=>{

    await position(A,1);

    const before=T.requests.length;
    const revision=state().revision;

    btnPrevDoc.click();

    await until(()=>
      currentIndex===0 &&
      window.LC_ACTIVE_DOC_ID==="doc_1",
      5000
    );

    await flush();

    const saved=await T.read(A);

    require(
      saved.documents.active_document_id==="doc_1" &&
      saved.revision!==revision &&
      T.requests.length===before+1,

      "Previous navigation failed to persist selection"
    );

  },false);

  await check("N04 Dropdown preserves edited content over original upload",async()=>{

    await position(B,0);

    edit("B Latest Edited Article 1");

    await flush();

    await choose("doc_2",1);

    edit("B Latest Edited Article 2");

    await flush();

    T.nativePreview=true;

    await choose("doc_1",0);

    const saved=await T.read(B);

    require(
      docs[0].text==="B Latest Edited Article 1" &&
      docs[1].text==="B Latest Edited Article 2" &&
      saved.documents.documents[0].text===
        "B Latest Edited Article 1" &&
      saved.documents.documents[1].text===
        "B Latest Edited Article 2",

      "Native original preview replaced latest edited content"
    );

  },false);

  await check("N05 Saved article navigable without original upload",async()=>{

    await position(C,0);

    const expected=docs[1].text;

    T.nativePreview=true;

    try{

      await choose("doc_2",1);

    }catch(error){

      throw Error(
        "Saved article navigation failed without original file: "+
        String(error.message||error)
      );
    }

    const saved=await T.read(C);

    require(
      docs[1].text===expected &&
      saved.documents.documents[1].text===expected &&
      saved.documents.active_document_id==="doc_2",

      "Saved document depends on unavailable original"
    );

  },false);

  await check("N06 Next navigation preserves latest article content",async()=>{

    await position(A,1);

    edit("A Latest Edited Article 2");

    await flush();

    await choose("doc_1",0);

    T.nativePreview=true;

    btnNextDoc.click();

    await until(()=>
      currentIndex===1 &&
      window.LC_ACTIVE_DOC_ID==="doc_2",
      5000
    );

    await flush();

    const saved=await T.read(A);

    require(
      docs[1].text==="A Latest Edited Article 2" &&
      saved.documents.documents[1].text===
        "A Latest Edited Article 2" &&
      saved.documents.active_document_id==="doc_2",

      "Next navigation replaced edited content or failed to persist"
    );

  },false);



  await check("N07 Navigation cannot create delayed preview contamination",async()=>{

    await position(A,0);

    T.nativePreview=true;

    const previews=T.previewRequests.length;

    const expectedB=await T.read(B);

    btnNextDoc.click();

    await until(()=>
      currentIndex===1 &&
      window.LC_ACTIVE_DOC_ID==="doc_2",
      5000
    );

    require(
      T.previewRequests.length===previews,
      "Navigation initiated an original-file preview"
    );

    require(
      state().pending,
      "Selection was not scheduled before replacement"
    );

    // Replacement must first confirm the old session
    // and must not transfer the selection to B.
    await restore(B);

    const actualA=await T.read(A);
    const actualB=await T.read(B);

    require(
      actualA.documents.active_document_id==="doc_2" &&
      actualB.revision===expectedB.revision &&
      JSON.stringify(actualB.documents)===
        JSON.stringify(expectedB.documents) &&
      same(ctx(),B) &&
      !state().pending &&
      T.previewRequests.length===previews,
      "Navigation or pending selection contaminated replacement session"
    );

  },false);

  await check("N08 No unhandled Editor runtime errors",()=>{

    require(
      T.errors.length===0,
      JSON.stringify(T.errors)
    );

  },false);





  await check("N09 Global navigation compatibility entry persists selection",async()=>{

    await position(A,0);

    const previews=T.previewRequests.length;
    const revision=state().revision;

    const outcome=await window.loadAndRenderDocByIndex(1);

    require(
      outcome?.ok===true &&
      currentIndex===1 &&
      window.LC_ACTIVE_DOC_ID==="doc_2",
      "Global navigation entry failed"
    );

    await flush();

    const saved=await T.read(A);

    require(
      saved.documents.active_document_id==="doc_2" &&
      saved.revision!==revision &&
      T.previewRequests.length===previews,
      "Global entry did not persist canonical selection"
    );

  },false);

  await check("N10 Repeated and invalid navigation do not create saves",async()=>{

    await position(A,0);

    const before=T.requests.length;
    const revision=state().revision;
    const previews=T.previewRequests.length;
    const articles=articleState();

    select("doc_1");

    require(
      (await window.loadAndRenderDocByIndex(-1)).ok===false,
      "Negative document index accepted"
    );

    require(
      (await window.loadAndRenderDocByIndex(999)).ok===false,
      "Out-of-range document index accepted"
    );

    await flush();

    require(
      articleState()===articles &&
      state().revision===revision &&
      !state().pending &&
      T.requests.length===before &&
      T.previewRequests.length===previews,
      "Repeated or invalid selection mutated session"
    );

  },false);

  await check("N11 Incomplete or conflicting collection blocks navigation",async()=>{

    await position(A,0);

    const before=T.requests.length;
    const previews=T.previewRequests.length;
    const revision=state().revision;

    const original=docs[1];

    try{

      docs[1]={
        ...original,
        docId:"foreign_document"
      };

      const invalid=await window.loadAndRenderDocByIndex(1);

      require(
        invalid.ok===false &&
        currentIndex===0,
        "Conflicting identity allowed navigation"
      );

      docs[1]={...original};

      delete docs[1].html;

      const incomplete=await window.loadAndRenderDocByIndex(1);

      require(
        incomplete.ok===false &&
        currentIndex===0,
        "Incomplete document allowed navigation"
      );

    }finally{

      docs[1]=original;
    }

    require(
      state().revision===revision &&
      !state().pending &&
      T.requests.length===before &&
      T.previewRequests.length===previews,
      "Rejected navigation generated persistence or preview"
    );

  },false);

  await check("N12 Pending article edit survives immediate navigation",async()=>{

    await position(C,0);

    const previews=T.previewRequests.length;

    edit("C Pending Edit Preserved");

    require(state().pending,"Edit was not scheduled");

    btnNextDoc.click();

    await until(()=>
      currentIndex===1 &&
      window.LC_ACTIVE_DOC_ID==="doc_2",
      5000
    );

    await flush();

    const saved=await T.read(C);

    require(
      saved.documents.documents[0].text===
        "C Pending Edit Preserved" &&
      saved.documents.documents[1].text==="C Article 2" &&
      saved.documents.active_document_id==="doc_2" &&
      T.previewRequests.length===previews,
      "Immediate navigation discarded pending article edits"
    );

  },false);

  await check("N13 Empty edited article is not resurrected from original",async()=>{

    await position(A,0);

    T.nativePreview=true;

    const previews=T.previewRequests.length;

    edit("");

    await flush();

    require(docs[0].text==="","Empty edit not committed");

    await choose("doc_2",1);
    await choose("doc_1",0);

    const saved=await T.read(A);

    require(
      docs[0].text==="" &&
      saved.documents.documents[0].text==="" &&
      saved.documents.active_document_id==="doc_1" &&
      T.previewRequests.length===previews,
      "Empty edited document resurrected original content"
    );

  },false);

  await check("N14 All navigation pathways remain original-preview independent",()=>{

    require(
      T.previewRequests.length===0,
      JSON.stringify(T.previewRequests)
    );

    require(
      T.errors.length===0,
      JSON.stringify(T.errors)
    );

  },false);




function documentChip(index){

  const markers=Array.from(
    document.querySelectorAll("[data-remove]")
  ).filter(node=>
    node.getAttribute("data-remove")===String(index)
  );

  require(
    markers.length===1,
    "Document-info fixture: removal marker not unique"
  );

  const marker=markers[0];

  const matching=Array.from(
    document.querySelectorAll(".doc-code")
  ).filter(node=>
    node!==marker &&
    (
      node===marker.parentElement ||
      marker.parentElement.contains(node) ||
      node.contains(marker)
    )
  );

  require(
    matching.length===1,
    "Document-info fixture: clickable chip not unique"
  );

  return matching[0];
}

await check("N15 Actual document-info chip persists selection",async()=>{

  await position(A,0);

  const requests=T.requests.length;
  const revision=state().revision;
  const previews=T.previewRequests.length;

  documentChip(1).click();

  await until(()=>
    currentIndex===1 &&
    window.LC_ACTIVE_DOC_ID==="doc_2",
    5000
  );

  require(
    allDocs.value==="doc_2",
    "Dropdown selection not synchronized"
  );

  await flush();

  const saved=await T.read(A);

  require(
    saved.documents.active_document_id==="doc_2" &&
    saved.revision!==revision &&
    T.requests.length===requests+1 &&
    T.previewRequests.length===previews,
    "Actual document chip failed native selection persistence"
  );

},false);

await check("N16 Mixed navigation preserves both edited documents",async()=>{

  await position(B,0);

  edit("B Final Integrity Article 1");
  await flush();

  documentChip(1).click();

  await until(()=>currentIndex===1,5000);

  edit("B Final Integrity Article 2");
  await flush();

  btnPrevDoc.click();

  await until(()=>currentIndex===0,5000);

  select("doc_2");

  await until(()=>currentIndex===1,5000);

  await flush();

  const saved=await T.read(B);

  require(
    saved.documents.documents[0].text===
      "B Final Integrity Article 1" &&
    saved.documents.documents[1].text===
      "B Final Integrity Article 2" &&
    saved.documents.active_document_id==="doc_2" &&
    docs[0].text==="B Final Integrity Article 1" &&
    docs[1].text==="B Final Integrity Article 2",
    "Mixed UI navigation lost article content"
  );

},false);

await check("N17 Duplicate identities rejected before selection mutation",async()=>{

  await position(A,0);

  const original=docs[1];
  const originalActive=window.LC_ACTIVE_DOC_ID;
  const originalIndex=currentIndex;

  const revision=state().revision;
  const requests=T.requests.length;

  let safe=false;

  try{

    docs[1]={
      ...original,
      doc_id:originalActive,
      docId:originalActive,
      document_id:originalActive
    };

    const outcome=await window.loadAndRenderDocByIndex(1);

    safe=(
      outcome?.ok===false &&
      currentIndex===originalIndex &&
      window.LC_ACTIVE_DOC_ID===originalActive &&
      !state().pending &&
      state().revision===revision
    );

  }finally{

    docs[1]=original;

    if(
      currentIndex!==originalIndex ||
      window.LC_ACTIVE_DOC_ID!==originalActive
    ){

      renderDoc(originalIndex);
      lcPhase12SyncNavigationControlV1();
    }

    lcPhase12NoteEditorMutationV2("after_article_edit");

    await flush();
  }

  require(
    safe &&
    T.requests.length===requests &&
    state().revision===revision,
    "Duplicate identity was not rejected before navigation commit"
  );

},false);

await check("N18 Missing active identity rejected before navigation",async()=>{

  await position(A,0);

  const originalActive=window.LC_ACTIVE_DOC_ID;
  const originalIndex=currentIndex;

  const revision=state().revision;
  const requests=T.requests.length;

  let safe=false;

  try{

    window.LC_ACTIVE_DOC_ID="";

    const outcome=await window.loadAndRenderDocByIndex(1);

    safe=(
      outcome?.ok===false &&
      currentIndex===originalIndex &&
      window.LC_ACTIVE_DOC_ID==="" &&
      !state().pending &&
      state().revision===revision
    );

  }finally{

    window.LC_ACTIVE_DOC_ID=originalActive;

    if(currentIndex!==originalIndex){

      renderDoc(originalIndex);
    }

    lcPhase12SyncNavigationControlV1();

    lcPhase12NoteEditorMutationV2("after_article_edit");

    await flush();
  }

  require(
    safe &&
    T.requests.length===requests &&
    state().revision===revision,
    "Missing active identity was silently normalized"
  );

},false);

await check("N19 Restored selection synchronizes navigation controls",async()=>{

  await position(B,0);

  await choose("doc_2",1);

  const saved=await T.read(B);

  await restore(C);
  await restore(B);

  require(
    currentIndex===1 &&
    window.LC_ACTIVE_DOC_ID==="doc_2" &&
    allDocs.value==="doc_2" &&
    btnNextDoc.disabled===true &&
    btnPrevDoc.disabled===false &&
    state().revision===saved.revision &&
    !state().pending,
    "Restored selection and UI controls disagree: "+
    JSON.stringify({
      index:currentIndex,
      active:window.LC_ACTIVE_DOC_ID,
      dropdown:allDocs.value,
      nextDisabled:btnNextDoc.disabled,
      previousDisabled:btnPrevDoc.disabled,
      currentRevision:state().revision,
      expectedRevision:saved.revision,
      pending:state().pending
    })
  );

},false);

await check("N20 Final navigation runtime remains clean",()=>{

  require(
    T.previewRequests.length===0,
    JSON.stringify(T.previewRequests)
  );

  require(
    T.errors.length===0,
    JSON.stringify(T.errors)
  );

},false);




await check("N21 Shared capture rejects duplicate and invalid document identities",async()=>{

  await position(A,0);

  const original=docs[1];
  const active=window.LC_ACTIVE_DOC_ID;
  const revision=state().revision;
  const requests=T.requests.length;

  const variants=[
    {
      ...original,
      doc_id:active,
      docId:active,
      document_id:active
    },
    {
      ...original,
      doc_id:"   ",
      docId:"   ",
      document_id:"   "
    },
    {
      ...original,
      docId:null
    }
  ];

  try{

    for(const malformed of variants){

      docs[1]=malformed;

      let rejected=false;

      try{

        lcPhase12CaptureSessionV2(
          "after_article_edit",ctx()
        );

      }catch(error){

        rejected=true;
      }

      require(
        rejected,
        "Malformed collection accepted by direct capture"
      );
    }

  }finally{

    docs[1]=original;
  }

  const valid=lcPhase12CaptureSessionV2(
    "after_article_edit",ctx()
  );

  require(
    valid.documents.length===2 &&
    new Set(
      valid.documents.map(d=>d.document_id)
    ).size===2 &&
    currentIndex===0 &&
    window.LC_ACTIVE_DOC_ID===active &&
    state().revision===revision &&
    !state().pending &&
    T.requests.length===requests,
    "Direct capture validation changed valid working state"
  );

},false);

await check("N22 Shared capture rejects all missing or foreign active identities",async()=>{

  await position(B,0);

  const original=window.LC_ACTIVE_DOC_ID;
  const revision=state().revision;
  const requests=T.requests.length;

  try{

    for(const invalid of [
      "",
      null,
      undefined,
      "foreign_document"
    ]){

      window.LC_ACTIVE_DOC_ID=invalid;

      let rejected=false;

      try{

        lcPhase12CaptureSessionV2(
          "after_article_edit",ctx()
        );

      }catch(error){

        rejected=true;
      }

      require(
        rejected,
        "Invalid active identity accepted by shared capture: "+
        String(invalid)
      );

      require(
        window.LC_ACTIVE_DOC_ID===invalid,
        "Capture silently normalized invalid active identity"
      );
    }

  }finally{

    window.LC_ACTIVE_DOC_ID=original;
  }

  const valid=lcPhase12CaptureSessionV2(
    "after_article_edit",ctx()
  );

  require(
    valid.active_document_id===original &&
    currentIndex===0 &&
    state().revision===revision &&
    !state().pending &&
    T.requests.length===requests &&
    T.previewRequests.length===0,
    "Capture recovery modified persistence or issued preview"
  );

},false);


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
    "BROWSER_NAVIGATION":browser_checks,
    "DISK_PROTECTION":disk_checks
}

expected = {
    "NATIVE_PREVIEW":4,
    "BROWSER_NAVIGATION":22,
    "DISK_PROTECTION":5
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

failed = [
    item for item in checks
    if item["status"]!="PASS"
]

complete = (
    all(
        len(groups[group])==count

        for group,count in expected.items()
    )
    and {
        item["name"].split(" ",1)[0]
        for item in browser_checks
    } == {
        "N"+str(i).zfill(2)
        for i in range(1,23)
    }
)

verify_protected()

assert front.read_bytes()==front_raw
assert back.read_bytes()==back_raw
assert index.read_bytes()==index_raw
assert docinfo_path.read_bytes()==docinfo_baseline

assert front_candidate_path.read_bytes()==front_candidate

assert sha(
    Path(installation["frontend_backup"]).read_bytes()
)==installation["frontend_backup_sha256"]

assert load(
    Path(installation["installation_journal"])
)["state"]=="COMMITTED_LOCAL"

def browser_passed(identity):

    return any(
        item["name"].startswith(identity+" ")
        and item["status"]=="PASS"

        for item in browser_checks
    )

qualified = (
    complete
    and passed==31
    and not failed
    and result.get("status")=="PASS"
    and result.get("previewRequests")==[]
    and result.get("errors")==[]
    and preview_trace==[]
)

correction_path = reports / 'PHASE12_5_IDENTITY_RENDERING_CORRECTION_20261215_212611_714555.json'
correction = load(correction_path)

assert sha(correction_path.read_bytes()) == (
    'e34d143f4d298d2d3dcc56f66e739281a80dbba6291a7a95e0a533c2ed4ad645'
)

assert correction["frontend_candidate_sha256"] == (
    sha(front_candidate)
)

assessment_path = reports / correction["assessment_report"]

assert sha(assessment_path.read_bytes()) == (
    correction["assessment_report_sha256"]
)

record = {
    "phase":"12.5",

    "status":(
        "PASS_IDENTITY_RENDERING_CANDIDATE"
        if qualified else
        "IDENTITY_RENDERING_CANDIDATE_REVIEW_REQUIRED"
    ),

    "installation_report":installation_path.name,
    "installation_report_sha256":
        sha(installation_path.read_bytes()),

    "correction_report":correction_path.name,
    "correction_report_sha256":
        sha(correction_path.read_bytes()),

    "previous_failed_assessment":assessment_path.name,
    "previous_failed_assessment_sha256":
        sha(assessment_path.read_bytes()),

    "previous_successful_checks":839,

    "expected_checks":31,
    "checks_executed":len(checks),
    "checks_passed":passed,
    "checks_failed":len(failed),

    "cumulative_successful_checks":
        839+31 if qualified else 839,

    "assessment_complete":complete,

    "installed_frontend_sha256":sha(front_raw),
    "installed_backend_sha256":sha(back_raw),

    "frontend_candidate_path":str(front_candidate_path),
    "frontend_candidate_sha256":sha(front_candidate),

    "document_info_sha256":sha(docinfo_baseline),

    "protected_files":protected,

    "native_preview_checks":native_preview_checks,
    "browser_result":result,
    "native_disk_checks":disk_checks,
    "native_trace":trace,
    "native_preview_trace":preview_trace,

    "failed_checks":failed,
    "browser_log":browser_log,

    "duplicate_navigation_rejected":browser_passed("N17"),
    "missing_active_navigation_rejected":browser_passed("N18"),
    "restored_ui_synchronized":browser_passed("N19"),

    "shared_capture_duplicate_protection":
        browser_passed("N21"),

    "shared_capture_active_identity_protection":
        browser_passed("N22"),

    "document_info_actual_ui_qualified":
        browser_passed("N15") and browser_passed("N16"),

    "actual_candidate_browser_tested":True,
    "native_autosave_and_restore_tested":True,
    "temporary_native_storage":True,
    "other_backend_services_simulated":True,

    "complete_native_upload_workflow_qualified":False,
    "customer_authorization_qualified":False,
    "distributed_storage_qualified":False,

    "frontend_candidate_installed":False,
    "application_files_modified":0,

    "phase12_5_integration_gate_passed":False,
    "production_activation":False
}

report = reports / (
    "PHASE12_5_IDENTITY_RENDERING_QUALIFICATION_"+
    run_stamp+".json"
)

with report.open("x",encoding="utf-8") as handle:

    json.dump(
        record,handle,
        indent=2,ensure_ascii=True
    )

assert load(report)==record

print()
print("=" * 72)
print("12.5 IDENTITY AND RENDERING QUALIFICATION")
print("=" * 72)

for group,items in groups.items():

    print(
        group+":",
        sum(x["status"]=="PASS" for x in items),
        "/",
        expected[group]
    )

print()
print("Qualification complete:",complete)
print("Checks passed:",passed,"/ 31")
print("Failed checks:",len(failed))
print("Original-preview requests:",
      len(result.get("previewRequests",[])))

for item in failed:

    print()
    print("[FAIL]",item["group"],item["name"])

    if item.get("error"):
        print(item["error"])

    if item.get("evidence"):
        print(item["evidence"])

print()
print("N17:", "PASS" if browser_passed("N17") else "FAIL")
print("N18:", "PASS" if browser_passed("N18") else "FAIL")
print("N19:", "PASS" if browser_passed("N19") else "FAIL")
print("N21:", "PASS" if browser_passed("N21") else "FAIL")
print("N22:", "PASS" if browser_passed("N22") else "FAIL")

print()
print("Application files modified: 0")
print("Cumulative successful checks:",
      record["cumulative_successful_checks"])

print("STATUS:",record["status"])
print("REPORT:",report)

print(
    "Candidate installation:",
    "READY" if qualified else "BLOCKED"
)

print("Phase 12.5 Integration Gate: PENDING INSTALLATION")
print("Production activation: NO-GO")
print("=" * 72)

if not qualified:

    raise SystemExit(1)

