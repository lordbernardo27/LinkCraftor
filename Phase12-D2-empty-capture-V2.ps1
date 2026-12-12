$ErrorActionPreference = "Stop"
Set-Location "C:\Users\HP\Documents\LinkCraftor"
$Code = @'
from pathlib import Path
import hashlib
import json
import datetime
import tempfile
import subprocess
import os

root = Path.cwd()
source = root / "frontend/public/assets/js/app.js"
reports = root / "certification_reports/phase12"

prior = json.loads(
    (reports / "PHASE12_LIFECYCLE_D2_REMOVAL_20261212_215117_803048.json")
    .read_text(encoding="utf-8-sig")
)

assert prior["status"] == "PASS_DOCUMENT_REMOVAL_INTEGRATION"
assert prior["checks_passed"] == 12
assert prior["live_cutover"] is False

def digest(data):
    return hashlib.sha256(data).hexdigest()

raw = source.read_bytes()

assert digest(raw) == prior["source_sha256"]

print("[PASS] Qualified removal integration baseline", flush=True)

protected = prior["protected_files"]

for path, sha in protected.items():
    assert digest((root / path).read_bytes()) == sha, path

print("[PASS] Protected source baseline", flush=True)

nl = "\r\n" if raw.count(b"\r\n") > raw.count(b"\n") / 2 else "\n"

candidate = raw

def replace_once(old, new):
    global candidate

    a = old.replace("\n", nl).encode("utf-8")
    b = new.replace("\n", nl).encode("utf-8")

    assert candidate.count(a) == 1, (
        "Missing or duplicate source anchor: " + repr(a[:120])
    )

    candidate = candidate.replace(a, b, 1)

    print("[PASS] Exact persistence integration anchor", flush=True)

# Allow empty capture only when backed by actual removal evidence.
# Never interpret unavailable document data as an empty collection.

replace_once(
    """  if (!Array.isArray(source) || !source.length || !Number.isInteger(index) ||
      index < 0 || index >= source.length) throw new Error('Document state unavailable');""",

    """  if (!Array.isArray(source) || !Number.isInteger(index))
    throw new Error('Document state unavailable');

  const empty = source.length === 0;

  if (empty) {
    if (index !== -1 ||
        window.LC_ACTIVE_DOC_ID !== "" ||
        !lcPhase12GetDeletionGateV2().permitsEmpty(
          context, source, window.LC_ACTIVE_DOC_ID
        )) {
      throw new Error('Unqualified empty document collection');
    }
  } else if (index < 0 || index >= source.length) {
    throw new Error('Document state unavailable');
  }"""
)

replace_once(
    """  const active = documents[index].document_id;""",
    """  const active = empty ? "" : documents[index].document_id;"""
)

# Extend the installed event bridge with the retained removal event.

# Scope the match to the event bridge; the transport contains the same sequence.
begin = b"// LC_PHASE12_EVENT_BRIDGE_V2_BEGIN"
end = b"// LC_PHASE12_EVENT_BRIDGE_V2_END"
assert candidate.count(begin) == candidate.count(end) == 1
lo = candidate.index(begin)
hi = candidate.index(end, lo) + len(end)
block = candidate[lo:hi]
old = b"'after_document_upload','after_article_edit','after_engine_run',"
new = b"'after_document_upload','after_document_removal','after_article_edit','after_engine_run',"
assert block.count(old) == 1
candidate = candidate[:lo] + block.replace(old, new, 1) + candidate[hi:]
print("[PASS] Removal event added to exact event bridge", flush=True)
# Transport already allows after_document_removal. Preserve default rejection,
# with a narrow opt-in evidence callback evaluated at capture time.
replace_once(
    """function lcCreateAutosaveTransportBindingV2({fetchImpl, readContext, capture, onStatus = () => {},
    now, schedule, cancel}) {""",
    """function lcCreateAutosaveTransportBindingV2({fetchImpl, readContext, capture, onStatus = () => {},
    permitsEmpty = () => false, now, schedule, cancel}) {"""
)
replace_once(
    """      if (!Array.isArray(payload.documents) || !payload.documents.length)
        return {ok:false,reason:'empty_collection_not_qualified'};""",
    """      if (!Array.isArray(payload.documents) ||
          (!payload.documents.length && (reason !== 'after_document_removal' ||
            payload.active_document_id !== '' || permitsEmpty({...bound}, payload.documents, payload.active_document_id) !== true)))
        return {ok:false,reason:'empty_collection_not_qualified'};"""
)

# Connect the actual canonical removal function.
# Notification occurs after the working model has been committed.

replace_once(
    """  return {
    ok:true,
    removedId:plan.removedId,
    remaining:docs.length,
    evidence:evidenceResult
  };""",

    """  if (evidenceResult.ok) {
    lcPhase12NoteEditorMutationV2("after_document_removal");
  }

  return {
    ok:true,
    removedId:plan.removedId,
    remaining:docs.length,
    evidence:evidenceResult
  };"""
)

# Prevent an old deletion token from surviving the capture
# of a subsequently populated working document collection.

replace_once(
    """  const documents = source.map(d=>{""",

    """  if (!empty) {
    lcPhase12GetDeletionGateV2().invalidate();
  }

  const documents = source.map(d=>{"""
)

# Keep the legacy persistence mechanism operational.

assert (
    b"function lcPhase12GetStagedBridgeV2(){ return null; }"
    in candidate
)

text = candidate.decode("utf-8-sig")

def extract(begin, end):
    assert text.count(begin) == 1, begin
    assert text.count(end) == 1, end

    start = text.index(begin)
    finish = text.index(end, start) + len(end)

    return text[start:finish]

deletion = extract(
    "// LC_PHASE12_DELETION_EVIDENCE_V2_BEGIN",
    "// LC_PHASE12_DELETION_EVIDENCE_V2_END"
)

bridge = extract(
    "// LC_PHASE12_EVENT_BRIDGE_V2_BEGIN",
    "// LC_PHASE12_EVENT_BRIDGE_V2_END"
)

harness = r"""
const assert = require("node:assert/strict");

let passed = 0;

const ctx = {
  workspace_id:"ws_test_alpha",
  session_id:"session_alpha"
};

let source = [];
let index = -1;

const window = {
  LC_WORKSPACE_ID:ctx.workspace_id,
  CURRENT_WORKSPACE_ID:ctx.workspace_id,
  LINKCRAFTOR_WORKSPACE_ID:ctx.workspace_id,
  LC_ACTIVE_SESSION_ID:ctx.session_id,
  LC_ACTIVE_DOC_ID:"",
  LC_getDocsSnapshot:()=>source,
  LC_getCurrentDocIndex:()=>index
};

function getCurrentWorkspaceId() {
  return ctx.workspace_id;
}

function lcAutosaveArray(value) {
  return Array.isArray(value) ? value : [];
}

function check(name, fn) {
  fn();
  passed++;
  console.log("[PASS] " + name);
}

""" + deletion + r"""

const gate = lcCreateDeletionEvidenceV2();

function lcPhase12GetDeletionGateV2() {
  return gate;
}

""" + bridge + r"""

const capture = () =>
  lcPhase12CaptureSessionV2(
    "after_document_removal", ctx
  );

function emptyState() {
  source = [];
  index = -1;
  window.LC_ACTIVE_DOC_ID = "";
}

function authorizeEmpty() {
  emptyState();

  gate.record(
    ctx, ["doc_alpha"], [], "doc_alpha"
  );
}

check("Accidental empty collection rejected", () => {
  emptyState();
  gate.invalidate();

  assert.throws(capture);
});

check("Intentional empty collection captured", () => {
  authorizeEmpty();

  const payload = capture();

  assert.deepEqual(payload.documents, []);
  assert.equal(payload.active_document_id, "");
  assert.equal(payload.workspace_id, ctx.workspace_id);
  assert.equal(payload.session_id, ctx.session_id);
});

check("Unavailable collection rejected despite evidence", () => {
  authorizeEmpty();

  source = null;

  assert.throws(capture);
});

check("Invalid selected index rejected", () => {
  authorizeEmpty();

  index = 0;

  assert.throws(capture);
});

check("Stale active document rejected", () => {
  authorizeEmpty();

  window.LC_ACTIVE_DOC_ID = "doc_alpha";

  assert.throws(capture);
});

check("Foreign session cannot reuse deletion evidence", () => {
  authorizeEmpty();

  const original = window.LC_ACTIVE_SESSION_ID;

  window.LC_ACTIVE_SESSION_ID = "session_other";

  assert.throws(() =>
    lcPhase12CaptureSessionV2(
      "after_document_removal",
      {
        workspace_id:ctx.workspace_id,
        session_id:"session_other"
      }
    )
  );

  window.LC_ACTIVE_SESSION_ID = original;
});

check("New document invalidates empty evidence", () => {
  authorizeEmpty();

  source = [{
    doc_id:"doc_new",
    html:"<p>New document</p>",
    text:"New document"
  }];

  index = 0;
  window.LC_ACTIVE_DOC_ID = "doc_new";

  const payload = capture();

  assert.equal(payload.documents.length, 1);
  assert.equal(payload.active_document_id, "doc_new");

  emptyState();

  assert.throws(capture);
});

check("Remaining document hyperlink preserved", () => {
  source = [{
    doc_id:"doc_beta",
    html:'<p><a href="https://example.com">Article</a></p>',
    text:"Article"
  }];

  index = 0;
  window.LC_ACTIVE_DOC_ID = "doc_beta";

  const payload = capture();

  assert.equal(payload.documents[0].html, source[0].html);
});

check("Removal event reaches existing scheduler interface", () => {
  authorizeEmpty();

  let captured = null;

  const eventBridge = lcCreateAutosaveEventBridgeV2({
    capture:reason =>
      lcPhase12CaptureSessionV2(reason, ctx),

    scheduler:{
      mark(payload) {
        captured = payload;
        return {ok:true, pending:true};
      }
    }
  });

  const result = eventBridge.note(
    "after_document_removal"
  );

  assert.equal(result.ok, true);
  assert.deepEqual(captured.documents, []);
  assert.equal(captured.active_document_id, "");
});

check("Unknown event remains rejected", () => {
  const eventBridge = lcCreateAutosaveEventBridgeV2({
    capture,
    scheduler:{
      mark() {
        throw new Error("Unexpected call");
      }
    }
  });

  assert.equal(eventBridge.note("invalid_event").ok, false);
});

console.log("EMPTY_CAPTURE_CHECKS_PASSED=" + passed);
""" + extract("// LC_PHASE12_CHANGE_DRIVEN_CORE_V2_BEGIN", "// LC_PHASE12_CHANGE_DRIVEN_CORE_V2_END") + "\n" + extract("// LC_PHASE12_TRANSPORT_BINDING_V2_BEGIN", "// LC_PHASE12_TRANSPORT_BINDING_V2_END") + r"""
;(async()=>{
  let requests = [];
  const options = {
    readContext:()=>ctx,
    capture:(reason, context)=>lcPhase12CaptureSessionV2(reason,context),
    fetchImpl:async(url, opts)=>{
      const payload = JSON.parse(opts.body);
      requests.push({url,payload});
      return {ok:true,json:async()=>({...ctx,ok:true,saved_at:'2026-12-12T00:00:00Z'})};
    }
  };
  authorizeEmpty();
  const defaultAdapter = lcCreateAutosaveTransportBindingV2(options);
  assert.equal(defaultAdapter.bind(ctx).ok,true);
  assert.equal(defaultAdapter.note('after_document_removal').ok,false);
  assert.equal(requests.length,0);
  console.log('[PASS] Transport default empty rejection retained');
  const adapter = lcCreateAutosaveTransportBindingV2({...options, permitsEmpty:(...args)=>gate.permitsEmpty(...args)});
  assert.equal(adapter.bind(ctx).ok,true);
  assert.equal(adapter.note('after_article_edit').ok,false);
  gate.invalidate();
  assert.equal(adapter.note('after_document_removal').ok,false);
  assert.equal(requests.length,0);
  console.log('[PASS] Unqualified or unrelated empty event cannot transmit');
  authorizeEmpty();
  assert.equal(adapter.note('after_document_removal').ok,true);
  assert.equal(adapter.inspect().pending,true);
  assert.equal(requests.length,0);
  const receipt = await adapter.flush();
  assert.equal(receipt.ok,true);
  assert.equal(requests.length,1);
  assert.equal(requests[0].url,'/api/workspace/autosave');
  assert.deepEqual(requests[0].payload.documents,[]);
  assert.equal(requests[0].payload.active_document_id,'');
  assert.equal(adapter.inspect().pending,false);
  console.log('[PASS] Qualified deletion traverses actual scheduler and simulated HTTP transport');
  console.log('EMPTY_TRANSPORT_CHECKS_PASSED=3');
})().catch(err=>{console.error(err);process.exitCode=1;});

"""

with tempfile.TemporaryDirectory() as tmp:
    js = Path(tmp) / "candidate.mjs"
    js.write_bytes(candidate)

    subprocess.run(
        ["node", "--check", str(js)],
        check=True
    )

    print("[PASS] Complete candidate JavaScript syntax", flush=True)

    test = Path(tmp) / "empty_capture.cjs"
    test.write_text(harness, encoding="utf-8")

    result = subprocess.run(
        ["node", str(test)],
        capture_output=True,
        text=True
    )

    print(result.stdout)

    if result.returncode != 0:
        print(result.stderr)
        raise RuntimeError("Empty capture qualification failed")

    assert "EMPTY_CAPTURE_CHECKS_PASSED=10" in result.stdout
    assert "EMPTY_TRANSPORT_CHECKS_PASSED=3" in result.stdout

assert source.read_bytes() == raw

for path, sha in protected.items():
    assert digest((root / path).read_bytes()) == sha, path

stamp = datetime.datetime.now(
    datetime.timezone.utc
).strftime("%Y%m%d_%H%M%S_%f")

backup = reports / "frontend_backups" / (
    "app.js.before_phase12_empty_capture_" + stamp + ".bak"
)

backup.parent.mkdir(parents=True, exist_ok=True)
backup.write_bytes(raw)

assert backup.read_bytes() == raw

temp = source.with_name(
    source.name + ".phase12_empty_capture.tmp"
)

assert not temp.exists()
temp.write_bytes(candidate)

try:
    os.replace(temp, source)

    assert source.read_bytes() == candidate

    for path, sha in protected.items():
        assert digest((root / path).read_bytes()) == sha, path

except BaseException:
    rollback = source.with_name(
        source.name + ".phase12_empty_capture.rollback"
    )

    rollback.write_bytes(raw)
    os.replace(rollback, source)
    raise

report = reports / (
    "PHASE12_LIFECYCLE_D2_EMPTY_CAPTURE_V2_" + stamp + ".json"
)

report.write_text(
    json.dumps({
        "status":"PASS_EMPTY_CAPTURE_INTEGRATION",
        "source_sha256":digest(candidate),
        "checks_passed":13,
        "capture_checks_passed":10,
        "simulated_transport_checks_passed":3,
        "protected_files":protected,
        "test_output":result.stdout.splitlines(),
        "backup":str(backup),
        "document_removal_event_integrated":True,
        "intentional_empty_capture":True,
        "empty_session_persistence":False,
        "transport_opt_in_installed":True,
        "live_cutover":False,
        "legacy_timer_retired":False,
        "production_activation":False
    }, indent=2),
    encoding="utf-8"
)

print("[PASS] Protected source integrity")
print("[PASS] Intentional empty capture installed")
print("D2 EMPTY CAPTURE INTEGRATION: PASS")
print("LIVE CUTOVER: NOT PERFORMED")
print("REPORT:", report)
print("BACKUP:", backup)
'@
$Code | & ".\.venv\Scripts\python.exe" -B -
if ($LASTEXITCODE -ne 0) { throw "D2 empty capture V2 stopped" }
