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
print("1 - PREVIOUS QUALIFICATION RECONCILIATION")

prior_path = reports / (
    "PHASE12_5_DOCUMENT_INTEGRITY_CANDIDATES_"
    "20261215_013926_448454.json"
)

failed_path = reports / (
    "PHASE12_5_NATIVE_BROWSER_INTEGRITY_GATE_"
    "20261215_015556_971832.json"
)

prior = load(prior_path)
failed = load(failed_path)

assert prior["status"] == "PASS_DOCUMENT_INTEGRITY_CANDIDATES"
assert prior["qualification_checks_passed"] == 74
assert prior["qualification_checks_failed"] == 0
assert prior["original_failures_resolved"] == 8

assert failed["status"] == (
    "NATIVE_BROWSER_INTEGRITY_GATE_NOT_PASSED"
)

assert failed["browser_checks_passed"] == 4
assert failed["browser_checks_failed"] == 1

assert failed["candidate_report_sha256"] == (
    sha(prior_path.read_bytes())
)

failures = [
    x for x in failed["browser_result"]["checks"]
    if x["status"] == "FAIL"
]

assert len(failures) == 1

assert failures[0]["name"] == (
    "B05 Actual document selector establishes second document"
)

assert "Native selected document mismatch" in (
    failures[0]["error"]
)

previous_posts = [
    x for x in failed["native_trace"]
    if x["method"] == "POST"
]

assert len(previous_posts) == 1
assert previous_posts[0]["active_document_id"] == "doc_1"

protected = prior["protected_files"]

def verify_protected():

    for name, expected in protected.items():

        path = (root / name).resolve()

        assert path.is_relative_to(root.resolve()), name
        assert path.is_file(), name
        assert sha(path.read_bytes()) == expected, name

verify_protected()

front_raw = front.read_bytes()
back_raw = back.read_bytes()
index_raw = index.read_bytes()

original_front_path = Path(
    prior["frontend_candidate_path"]
)

back_candidate_path = Path(
    prior["backend_candidate_path"]
)

original_front = original_front_path.read_bytes()
back_candidate = back_candidate_path.read_bytes()

assert sha(front_raw) == prior["installed_frontend_sha256"]
assert sha(back_raw) == prior["installed_backend_sha256"]

assert sha(original_front) == (
    prior["frontend_candidate_sha256"]
)

assert sha(back_candidate) == (
    prior["backend_candidate_sha256"]
)

assert sha(original_front) == (
    failed["frontend_candidate_sha256"]
)

assert sha(back_candidate) == (
    failed["backend_candidate_sha256"]
)

print("[PASS] Previous 74 qualification checks reconciled")
print("[PASS] Exact B05 failure verified")
print("[PASS] Original candidates intact")
print("[PASS] Installed application baseline verified")

print()
print("2 - TARGETED DOCUMENT SELECTION CORRECTION")

source = original_front.decode("utf-8-sig")

assert "LC_PHASE12_SELECTION_COMMIT_V1_BEGIN" not in source

pattern = (
    r'(?m)^([ \t]*)allDocs\?\.addEventListener'
    r'\(\s*"change"\s*,\s*async\s*\(\s*\)\s*=>\s*\{'
)

matches = list(re.finditer(pattern,source))

assert len(matches) == 1, (
    "Document selector handler not uniquely identified"
)

match = matches[0]

start = match.start()
indent = match.group(1)

closing = re.search(
    r'(?m)^' + re.escape(indent) + r'\}\);[ \t]*(?=\r?$)',
    source[match.end():]
)

assert closing is not None, (
    "Document selector closing boundary not found; "
    "indentation=" + repr(indent) +
    "; CRLF count=" + str(source.count("\r\n"))
)

end = match.end() + closing.end()

handler = source[start:end]

assert "/api/files/preview" in handler

assert "lcPhase12NoteEditorMutationV2(" not in handler

lookup_anchor = "if (idx < 0) return;"

merge_anchor = (
    "docs[idx] = Object.assign({}, docs[idx], "
    "data, data.doc || {});"
)

render_anchor = "renderDoc(idx);"

for anchor in [
    lookup_anchor,
    merge_anchor,
    render_anchor
]:

    assert handler.count(anchor) == 1, anchor

assert "function lcPhase12NoteEditorMutationV2(" in source
assert "function lcPhase12ReadLifecycleV2(" in source
assert "function lcPhase12SameLifecycleV2(" in source

newline = "\r\n" if "\r\n" in source else "\n"

generation = '''
// LC_PHASE12_SELECTION_COMMIT_V1_BEGIN
let lcPhase12SelectionGenerationV1 = 0;

'''

ownership = '''

  const lcSelectionGenerationV1 =
    ++lcPhase12SelectionGenerationV1;

  const lcSelectionContextV1 =
    lcPhase12ReadLifecycleV2();

  const lcSelectionDocumentV1 = docs[idx];

  const lcSelectionHtmlV1 =
    lcSelectionDocumentV1?.html;

  const lcSelectionTextV1 =
    lcSelectionDocumentV1?.text;

  if (
    !lcSelectionContextV1 ||
    lcPhase12RuntimeV2().operation ||
    lcPhase12RuntimeV2().hydrating ||
    lcPhase12RuntimeV2().upload
  ) {
    return;
  }

'''

response_guard = '''

    if (
      lcSelectionGenerationV1 !==
        lcPhase12SelectionGenerationV1 ||

      !lcPhase12SameLifecycleV2(
        lcSelectionContextV1,
        lcPhase12ReadLifecycleV2()
      ) ||

      docs[idx] !== lcSelectionDocumentV1 ||

      docs[idx]?.html !== lcSelectionHtmlV1 ||
      docs[idx]?.text !== lcSelectionTextV1 ||

      String(allDocs.value) !== String(docId) ||

      lcPhase12RuntimeV2().operation ||
      lcPhase12RuntimeV2().hydrating ||
      lcPhase12RuntimeV2().upload
    ) {
      return;
    }

    '''

commit = '''

    // Submit the committed full-session snapshot
    // using the existing supported editor mutation event.
    if (
      currentIndex === idx &&
      window.LC_ACTIVE_DOC_ID === String(docId) &&
      lcPhase12SameLifecycleV2(
        lcSelectionContextV1,
        lcPhase12ReadLifecycleV2()
      )
    ) {
      lcPhase12NoteEditorMutationV2(
        "after_article_edit"
      );
    }

'''

def nl(value):
    return value.replace("\n",newline)

corrected_handler = handler.replace(
    lookup_anchor,
    lookup_anchor + nl(ownership),
    1
)

corrected_handler = corrected_handler.replace(
    merge_anchor,
    nl(response_guard) + merge_anchor,
    1
)

corrected_handler = corrected_handler.replace(
    render_anchor,
    render_anchor + nl(commit),
    1
)

replacement = (
    nl(generation) +
    corrected_handler +
    newline +
    "// LC_PHASE12_SELECTION_COMMIT_V1_END"
)

corrected_source = (
    source[:start] +
    replacement +
    source[end:]
)

assert corrected_source.replace(
    replacement,handler,1
) == source



# LC_PHASE12_CAPTURE_ALIAS_QUALIFICATION_R1

capture_alias_validation_extended = False

capture_marker = (
    "function lcPhase12CaptureSessionV2("
)

assert corrected_source.count(capture_marker) == 1, (
    "Canonical capture function not uniquely identified"
)

capture_start = corrected_source.index(
    capture_marker
)

capture_end_marker = (
    "// LC_PHASE12_EVENT_BRIDGE_V2_END"
)

assert corrected_source.count(
    capture_end_marker
) == 1

capture_end = corrected_source.index(
    capture_end_marker,
    capture_start
)

capture_block = corrected_source[
    capture_start:capture_end
]

old_alias_check = (
    "[d.doc_id,d.docId,d.document_id]"
    ".filter(Boolean).some(v=>v!==id)"
)

new_alias_check = (
    '["doc_id","docId","document_id"]'
    '.some(key=>'
    'Object.prototype.hasOwnProperty.call(d,key)'
    ' && d[key]!==id)'
)

alias_count = capture_block.count(
    old_alias_check
)

if alias_count == 1:

    assert (
        "Conflicting document identity"
        in capture_block
    )

    updated_capture = capture_block.replace(
        old_alias_check,
        new_alias_check,
        1
    )

    assert updated_capture.replace(
        new_alias_check,
        old_alias_check,
        1
    ) == capture_block

    corrected_source = (
        corrected_source[:capture_start] +
        updated_capture +
        corrected_source[capture_end:]
    )

    capture_alias_validation_extended = True

    print(
        "[PASS] Capture alias normalization weakness corrected"
    )

    print(
        "[PASS] Explicit null and conflicting aliases rejected"
    )

elif alias_count == 0:

    print(
        "[REVIEW] Historical alias expression not present."
    )

    print(
        "[INFO] Existing capture retained; B10 will qualify it."
    )

else:

    raise AssertionError(
        "Ambiguous capture alias validation anchor"
    )


encoding = (
    "utf-8-sig"
    if original_front.startswith(b"\xef\xbb\xbf")
    else "utf-8"
)

front_candidate = corrected_source.encode(encoding)

with TemporaryDirectory() as tmp:

    js = Path(tmp)/"selection_corrected.mjs"
    js.write_bytes(front_candidate)

    subprocess.run(
        ["node","--check",str(js)],
        check=True,
        timeout=60
    )

print("[PASS] Exact selection handler located")
print("[PASS] Committed selection connected to autosave")
print("[PASS] Foreign preview response guard added")
print("[PASS] Superseded selection response guard added")
print("[PASS] Concurrent document mutation guard added")
print("[PASS] Scheduler and backend remain unchanged")
print("[PASS] Corrected frontend syntax")

run_stamp = stamp()

front_candidate_path = original_front_path.parent / (
    "app.phase12_5_selection_corrected_" +
    run_stamp + ".candidate"
)

with front_candidate_path.open("xb") as handle:
    handle.write(front_candidate)

assert front_candidate_path.read_bytes() == front_candidate

correction_path = reports / (
    "PHASE12_5_SELECTION_CORRECTION_" +
    run_stamp + ".json"
)

correction = {
    "phase":"12.5",
    "status":"SELECTION_CORRECTION_CANDIDATE_PREPARED",

    "original_candidate_report":prior_path.name,
    "original_candidate_report_sha256":
        sha(prior_path.read_bytes()),

    "failed_browser_report":failed_path.name,
    "failed_browser_report_sha256":
        sha(failed_path.read_bytes()),

    "original_frontend_candidate_sha256":
        sha(original_front),

    "frontend_candidate_path":
        str(front_candidate_path),

    "frontend_candidate_sha256":
        sha(front_candidate),

    "backend_candidate_path":
        str(back_candidate_path),

    "backend_candidate_sha256":
        sha(back_candidate),

    "selection_uses_existing_mutation_event":True,
    "preview_ownership_guard_added":True,
    "scheduler_preserved":True,

    "capture_alias_validation_extended":
        capture_alias_validation_extended,

    "browser_qualification_pending":True,
    "application_files_modified":0,
    "production_activation":False
}

correction_path.write_text(
    json.dumps(correction,indent=2),
    encoding="utf-8"
)

assert load(correction_path) == correction

verify_protected()

print("[PASS] Corrected candidate preserved")
print("CANDIDATE:",front_candidate_path)
print("CORRECTION REPORT:",correction_path)

print()
print("3 - NATIVE BROWSER TEST PREPARATION")

store = importlib.import_module(
    "backend.server.stores.workspace_session_store"
)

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
    previewGate:null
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

try{

  await check("B01 Actual Editor initialized",async()=>{

    await until(()=>
      document.readyState==="complete" &&
      typeof window.LC_openWorkspaceFileInEditor==="function" &&
      !!viewerEl
    );

    require(!ctx(),"Unexpected initial lifecycle");
    require(T.requests.length===0,"Unexpected startup save");
  });

  await check("B02 Restore multi-document session A",async()=>{

    const before=T.requests.length;

    await restore(A);

    require(docs.length===2,"Wrong document count");

    require(
      currentIndex===0 &&
      window.LC_ACTIVE_DOC_ID==="doc_1",
      "Wrong active document"
    );

    require(
      docs[0].text==="A Article 1" &&
      docs[1].text==="A Article 2",
      "Wrong restored content"
    );

    require(T.requests.length===before,"Restore caused save");
  });

  await check("B03 Actual canonical document capture",()=>{

    const p=capture();

    require(same(p,A),"Wrong capture identity");

    require(
      p.documents.length===2 &&
      p.documents.every(d=>
        d.document_id===d.doc_id &&
        d.document_id===d.docId
      ),
      "Canonical document aliases inconsistent"
    );

    require(
      p.active_document_id==="doc_1",
      "Wrong captured selection"
    );
  });

  await check("B04 First-document native persistence",async()=>{

    const revision=state().revision;

    edit("A Article 1 Edited");

    require(state().pending,"Actual edit not scheduled");

    await flush();

    const saved=await T.read(A);

    require(
      saved.documents.documents[0].text==="A Article 1 Edited" &&
      saved.documents.documents[1].text==="A Article 2" &&
      saved.revision!==revision &&
      saved.revision===state().revision,
      "First-document persistence incorrect"
    );
  });

  await check("B05 Independent active-document selection persistence",async()=>{

    const before=T.requests.length;
    const revision=state().revision;

    select("doc_2");

    await until(()=>
      currentIndex===1 &&
      window.LC_ACTIVE_DOC_ID==="doc_2"
    );

    require(
      capture().active_document_id==="doc_2",
      "Selected identity not captured"
    );

    require(
      state().pending===true,
      "Selection did not enter centralized scheduler"
    );

    await flush();

    const saved=await T.read(A);

    require(
      saved.documents.active_document_id==="doc_2" &&
      saved.manifest.active_document_id==="doc_2" &&
      saved.engine_state.active_document_id==="doc_2",
      "Native selected document mismatch"
    );

    require(
      T.requests.length===before+1 &&
      T.requests.at(-1).status===200 &&
      T.requests.at(-1).payload.expected_revision===revision &&
      T.requests.at(-1).payload.active_document_id==="doc_2" &&
      saved.revision!==revision &&
      saved.revision===state().revision,
      "Selection did not independently advance native revision"
    );

    require(
      saved.documents.documents[0].text==="A Article 1 Edited" &&
      saved.documents.documents[1].text==="A Article 2",
      "Selection altered article content"
    );
  });

  await check("B06 Second-document edit preserves first document",async()=>{

    edit("A Article 2 Edited");

    await flush();

    const saved=await T.read(A);

    require(
      saved.documents.documents[0].text==="A Article 1 Edited" &&
      saved.documents.documents[1].text==="A Article 2 Edited",
      "Cross-document mutation"
    );
  });

  await check("B07 Conflicting working aliases rejected",()=>{

    rejectWorkingMutation(collection=>{
      collection[0].docId="foreign_document";
    });

  },false);

  await check("B08 Duplicate working identities rejected",()=>{

    rejectWorkingMutation(collection=>{
      collection[1]=JSON.parse(
        JSON.stringify(collection[0])
      );
    });

  },false);

  await check("B09 Missing working identity rejected",()=>{

    rejectWorkingMutation(collection=>{
      for(const key of [
        "document_id","doc_id","docId"
      ]){
        delete collection[0][key];
      }
    });

  },false);

  await check("B10 Null working identity alias rejected",()=>{

    rejectWorkingMutation(collection=>{
      collection[0].docId=null;
    });

  },false);

  await check("B11 Foreign active identity rejected",()=>{

    const original=window.LC_ACTIVE_DOC_ID;
    const before=T.requests.length;

    try{

      window.LC_ACTIVE_DOC_ID="doc_foreign";

      const result=bridge().note("after_article_edit");

      require(!result.ok,"Invalid selection accepted");
      require(!state().pending,"Invalid selection queued");
      require(T.requests.length===before,"Invalid selection sent");

    }finally{

      window.LC_ACTIVE_DOC_ID=original;

      require(
        bridge().note("after_article_edit").ok,
        "Valid selection not recovered"
      );
    }

  },false);

  await check("B12 Same-workspace independent session",async()=>{

    await restore(B);

    require(
      docs.length===2 &&
      docs[0].text==="B Article 1" &&
      docs[1].text==="B Article 2",
      "Cross-session restoration"
    );

    edit("B Article 1 Edited");

    await flush();

    const saved=await T.read(B);
    const other=await T.read(A);

    require(
      saved.documents.documents[0].text==="B Article 1 Edited" &&
      other.documents.documents[0].text==="A Article 1 Edited" &&
      other.documents.documents[1].text==="A Article 2 Edited",
      "Cross-session mutation"
    );
  });

  await check("B13 Independent workspace isolation",async()=>{

    await restore(C);

    require(
      docs[0].text==="C Article 1" &&
      docs[1].text==="C Article 2",
      "Cross-workspace contamination"
    );

    require(
      (await T.read(C)).revision===state().revision,
      "Foreign revision ownership"
    );
  });

  await check("B14 Restore both edited articles and selection",async()=>{

    const before=T.requests.length;

    await restore(A);

    require(
      docs[0].text==="A Article 1 Edited" &&
      docs[1].text==="A Article 2 Edited" &&
      currentIndex===1 &&
      window.LC_ACTIVE_DOC_ID==="doc_2",
      "Previously persisted collection not restored"
    );

    require(
      T.requests.length===before,
      "Clean restore generated a save"
    );
  });

  await check("B15 Selected-document removal preserves remainder",async()=>{

    require(
      lcPhase12RemoveDocumentV2(1).ok,
      "Document removal failed"
    );

    require(
      docs.length===1 &&
      id(docs[0])==="doc_1" &&
      window.LC_ACTIVE_DOC_ID==="doc_1",
      "Incorrect remaining document"
    );

    await flush();

    const saved=await T.read(A);

    require(
      saved.documents.documents.length===1 &&
      saved.documents.documents[0].document_id==="doc_1" &&
      saved.documents.documents[0].text==="A Article 1 Edited" &&
      saved.documents.active_document_id==="doc_1",
      "Remaining article corrupted"
    );
  });

  await check("B16 Intentional final-document removal",async()=>{

    require(
      lcPhase12RemoveDocumentV2(0).ok,
      "Final document removal failed"
    );

    await flush();

    const saved=await T.read(A);

    require(
      docs.length===0 &&
      window.LC_ACTIVE_DOC_ID==="" &&
      saved.documents.documents.length===0 &&
      saved.documents.active_document_id==="" &&
      saved.manifest.active_document_id==="",
      "Invalid empty-session persistence"
    );
  });

  await check("B17 Empty restoration does not recreate documents",async()=>{

    const before=T.requests.length;

    await restore(A);

    require(
      docs.length===0 &&
      window.LC_ACTIVE_DOC_ID==="" &&
      T.requests.length===before,
      "Deleted document reappeared"
    );
  });

  await check("B18 Malformed historical session cannot replace valid session",async()=>{

    await restore(C);

    const revision=state().revision;
    const before=T.requests.length;

    await window.LC_openWorkspaceFileInEditor(
      D.workspace_id,D.session_id
    );

    require(
      same(ctx(),C) &&
      docs.length===2 &&
      docs[0].text==="C Article 1" &&
      docs[1].text==="C Article 2" &&
      state().revision===revision &&
      T.requests.length===before,
      "Malformed restoration replaced valid working state"
    );

  },false);

  await check("B19 No unhandled Editor runtime errors",()=>{

    require(
      T.errors.length===0,
      JSON.stringify(T.errors)
    );
  });

  await check("B20 Delayed foreign preview cannot replace new session",async()=>{

    await restore(C);

    let release;

    const held={
      entered:false,
      delivered:false,
      promise:new Promise(resolve=>{
        release=resolve;
      })
    };

    T.previewGate=held;

    const before=T.requests.length;

    try{

      select("doc_2");

      await until(()=>held.entered);

      await restore(B);

      require(
        same(ctx(),B) &&
        docs[0].text==="B Article 1 Edited",
        "Session replacement failed"
      );

      const revision=state().revision;

      release();

      await until(()=>held.delivered);

      await delay(200);

      require(
        same(ctx(),B) &&
        docs.length===2 &&
        docs[0].text==="B Article 1 Edited" &&
        docs[1].text==="B Article 2" &&
        currentIndex===0 &&
        window.LC_ACTIVE_DOC_ID==="doc_1" &&
        state().revision===revision &&
        !state().pending &&
        T.requests.length===before,
        "Delayed preview contaminated replacement session"
      );

      require(
        T.errors.length===0,
        "Delayed preview caused runtime error"
      );

    }finally{

      release();
      T.previewGate=null;
    }

  },false);

  await T.report({
    type:"complete",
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

    with patch.object(store,"DATA_DIR",isolated):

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

                executed = {
                    x["name"].split(" ",1)[0]

                    for x in result.get("checks",[])
                }

                passed_browser = {
                    x["name"].split(" ",1)[0]

                    for x in result.get("checks",[])

                    if x["status"]=="PASS"
                }

                a = load(
                    session(A)/"documents/documents.json"
                )

                b = load(
                    session(B)/"documents/documents.json"
                )

                posts = [
                    x for x in trace
                    if x["method"]=="POST"
                ]

                disk_check(
                    "Session A intentional empty collection",
                    a["documents"]==[] and
                    a["active_document_id"]=="",
                    executed="B16" in executed
                )

                disk_check(
                    "Session B retains independent edited article",

                    len(b["documents"])==2 and
                    b["documents"][0]["text"]==
                        "B Article 1 Edited" and
                    b["documents"][1]["text"]==
                        "B Article 2",

                    executed="B12" in executed
                )

                disk_check(
                    "Independent workspace C unchanged",
                    snapshot(C)==untouched_c
                )

                disk_check(
                    "Historical malformed fixture unchanged",
                    snapshot(D)==untouched_d
                )

                disk_check(
                    "All transmitted saves have explicit collections",

                    bool(posts) and all(
                        isinstance(x["documents"],list)
                        for x in posts
                    ),

                    executed=bool(posts)
                )

                def valid_identity(post):

                    collection=post["documents"]

                    if not isinstance(collection,list):
                        return False

                    ids=[]

                    for doc in collection:

                        identity=doc.get("document_id")

                        if (
                            not isinstance(identity,str)
                            or not identity.strip()
                        ):
                            return False

                        if any(
                            alias in doc and
                            doc[alias]!=identity

                            for alias in ["doc_id","docId"]
                        ):
                            return False

                        ids.append(identity)

                    return (
                        len(ids)==len(set(ids))
                        and (
                            post["active_document_id"] in ids
                            if ids
                            else post["active_document_id"]==""
                        )
                    )

                disk_check(
                    "No malformed document collection transmitted",

                    bool(posts) and all(
                        valid_identity(x) for x in posts
                    ),

                    executed=bool(posts)
                )

                disk_check(
                    "All browser saves accepted by native validator",

                    bool(posts) and all(
                        x["status"]==200 for x in posts
                    ),

                    executed=bool(posts)
                )

                disk_check(
                    "All native requests confined to fictional identities",

                    bool(trace) and all(
                        (x["workspace_id"],x["session_id"])
                            in allowed

                        for x in trace
                    ),

                    executed=bool(trace)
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

browser_passed=sum(
    x["status"]=="PASS"
    for x in browser_checks
)

browser_failed=sum(
    x["status"]=="FAIL"
    for x in browser_checks
)

disk_passed=sum(
    x["status"]=="PASS"
    for x in disk_checks
)

expected_ids={
    "B"+str(i).zfill(2)
    for i in range(1,21)
}

actual_ids={
    x["name"].split(" ",1)[0]
    for x in browser_checks
}

qualified=(
    result.get("status")=="PASS"
    and browser_passed==20
    and browser_failed==0
    and len(browser_checks)==20
    and actual_ids==expected_ids
    and disk_passed==8
)

report=reports / (
    "PHASE12_5_SELECTION_CORRECTED_BROWSER_GATE_" +
    run_stamp + ".json"
)

record={
    "phase":"12.5",

    "status":(
        "PASS_NATIVE_BROWSER_INTEGRITY_GATE"
        if qualified
        else "NATIVE_BROWSER_INTEGRITY_GATE_NOT_PASSED"
    ),

    "candidate_report":prior_path.name,

    "candidate_report_sha256":
        sha(prior_path.read_bytes()),

    "selection_correction_report":correction_path.name,

    "selection_correction_report_sha256":
        sha(correction_path.read_bytes()),

    "previous_failed_browser_report":failed_path.name,

    "previous_successful_checks":674,

    "browser_checks_passed":browser_passed,
    "browser_checks_failed":browser_failed,
    "browser_checks_not_run":20-len(browser_checks),

    "native_disk_checks_passed":disk_passed,

    "capture_alias_validation_extended":
        capture_alias_validation_extended,

    "selection_independent_revision_qualified":
        "B05" in passed_browser,

    "delayed_preview_isolation_qualified":
        "B20" in passed_browser,

    "frontend_candidate_path":str(front_candidate_path),
    "frontend_candidate_sha256":sha(front_candidate),

    "backend_candidate_path":str(back_candidate_path),
    "backend_candidate_sha256":sha(back_candidate),

    "installed_frontend_sha256":sha(front_raw),
    "installed_backend_sha256":sha(back_raw),

    "actual_editor_browser":True,
    "native_candidate_autosave_routes":True,
    "native_candidate_restoration_routes":True,

    "native_temporary_storage":True,
    "other_backend_services_simulated":True,
    "document_preview_backend_simulated":True,

    "customer_authorization_qualified":False,
    "complete_native_upload_workflow_qualified":False,
    "existing_customer_data_repair_performed":False,

    "frontend_candidate_installed":False,
    "backend_candidate_installed":False,

    "phase12_5_integration_gate_passed":False,
    "application_files_modified":0,
    "production_activation":False,

    "protected_files":protected,

    "browser_result":result,
    "native_disk_checks":disk_checks,
    "native_trace":trace,
    "browser_log":browser_log
}

report.write_text(
    json.dumps(record,indent=2,ensure_ascii=True),
    encoding="utf-8"
)

assert load(report)==record

print()
print("=" * 72)
print(
    "12.5 SELECTION-CORRECTED BROWSER GATE:",
    "PASS" if qualified else "NOT PASSED"
)
print("=" * 72)

print("Browser checks:",browser_passed,"/ 20")
print("Browser failures:",browser_failed)
print("Browser checks not run:",20-len(browser_checks))
print("Native disk checks:",disk_passed,"/ 8")

print(
    "B05 selection persistence:",
    "PASS" if "B05" in passed_browser else "NOT QUALIFIED"
)

print(
    "B20 delayed preview isolation:",
    "PASS" if "B20" in passed_browser else "NOT QUALIFIED"
)

print("Application files modified: 0")
print("Frontend candidate installed: FALSE")
print("Backend candidate installed: FALSE")
print("Production activation: NO-GO")

print("CANDIDATE:",front_candidate_path)
print("REPORT:",report)

if not qualified:

    print()
    print("REMAINING QUALIFICATION ISSUES:")

    print(json.dumps({
        "error":result.get("error"),
        "failed_checks":[
            x for x in browser_checks
            if x["status"]=="FAIL"
        ],
        "context":result.get("context"),
        "scheduler":result.get("scheduler"),
        "documents":result.get("documents"),
        "alerts":result.get("alerts"),
        "errors":result.get("errors"),
        "native_disk_checks":disk_checks,
        "last_native_requests":trace[-5:],
        "browser_log":browser_log[-3000:]
    },indent=2,ensure_ascii=True))

    print("Coordinated installation: BLOCKED")

    raise SystemExit(1)

print()
print("Cumulative successful checks:",674+20+8)
print("Coordinated installation: READY")
print("=" * 72)