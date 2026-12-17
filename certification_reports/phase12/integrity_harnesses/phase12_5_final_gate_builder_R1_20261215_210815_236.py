from pathlib import Path
import ast
import datetime
import hashlib
import json
import subprocess
import tempfile
import sys

assert sys.flags.optimize == 0

root = Path.cwd().resolve()
reports = root / "certification_reports/phase12"
directory = reports / "integrity_harnesses"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def stamp():
    return datetime.datetime.now(
        datetime.timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

def passed(message):
    print("[PASS]",message,flush=True)

print("=" * 72)
print("12.5 R1 - FINAL INSTALLED INTEGRITY GATE")
print("=" * 72,flush=True)

# ============================================================
# 1. INSTALLED BASELINE AND QUALIFICATION EVIDENCE
# ============================================================

installation_path = reports / (
    "PHASE12_5_CANONICAL_NAVIGATION_INSTALLATION_"
    "20261215_190232_818165.json"
)

installation = load(installation_path)

assert installation["status"] == (
    "PASS_CANONICAL_NAVIGATION_INSTALLATION"
)

assert installation["installation_checks_passed"] == 44
assert installation["cumulative_successful_checks"] == 839
assert installation["production_activation"] is False

gate_path = reports / installation["qualification_report"]

assert sha(gate_path.read_bytes()) == (
    installation["qualification_report_sha256"]
)

gate = load(gate_path)

assert gate["status"] == "PASS_CANONICAL_NAVIGATION_CANDIDATE"
assert gate["checks_passed"] == 23
assert gate["checks_failed"] == 0

assert load(
    Path(installation["installation_journal"])
)["state"] == "COMMITTED_LOCAL"

backup = Path(installation["frontend_backup"])

assert sha(backup.read_bytes()) == (
    installation["frontend_backup_sha256"]
)

protected = installation["protected_files"]

def verify_installed():

    for relative, expected in protected.items():

        path = (root / relative).resolve()

        assert path.is_relative_to(root), relative
        assert path.is_file(), relative
        assert sha(path.read_bytes()) == expected, relative

verify_installed()

passed("Installed 839-check baseline verified")
passed("Installation journal and rollback backup verified")

docinfo = root / "frontend/public/assets/js/sidebar/docinfo.js"

docinfo_raw = docinfo.read_bytes()
docinfo_source = docinfo_raw.decode("utf-8-sig")

# Selector independently identified by the previous run.

assert ".doc-code" in docinfo_source
assert "data-remove" in docinfo_source
assert "onGoto" in docinfo_source

passed("Previously verified document-chip selector: .doc-code")

# ============================================================
# 2. REUSE HASH-VERIFIED QUALIFICATION HARNESS
# ============================================================

original = directory / (
    "phase12_5_canonical_navigation_qualification_"
    "20261215_172841_728984.py"
)

raw = original.read_bytes()

assert sha(raw) == (
    "e9c0d1707c1220757c17f0039a3fe566"
    "fc069274b72d683bedc3a721d3c7f06a"
)

code = raw.decode("utf-8-sig").replace("\r\n","\n")

passed("Original successful qualification harness verified")

# Identify the real report assignment structurally.
# This is independent of spaces surrounding "=".

def find_report_boundary(source):

    tree = ast.parse(source)

    matches = []

    for node in tree.body:

        if not isinstance(node,ast.Assign):
            continue

        if not any(
            isinstance(target,ast.Name)
            and target.id == "browser_checks"
            for target in node.targets
        ):
            continue

        value = node.value

        if (
            isinstance(value,ast.Call)
            and isinstance(value.func,ast.Attribute)
            and value.func.attr == "get"
            and isinstance(value.func.value,ast.Name)
            and value.func.value.id == "result"
            and value.args
            and isinstance(value.args[0],ast.Constant)
            and value.args[0].value == "checks"
        ):

            matches.append(node)

    assert len(matches) == 1, (
        "Expected one top-level browser report assignment; "
        f"found {len(matches)}"
    )

    node = matches[0]

    lines = source.splitlines(keepends=True)

    offset = sum(
        len(line)
        for line in lines[:node.lineno-1]
    )

    return offset,node

offset,node = find_report_boundary(code)

print(
    "[PASS] Actual report boundary:",
    ast.get_source_segment(code,node),
    flush=True
)

# ============================================================
# 3. CONFIGURE ACTUAL INSTALLED APPLICATION
# ============================================================

start = 'installation_path = reports / ('
end = 'print("3 - NATIVE BROWSER TEST PREPARATION")'

assert code.count(start) == 1
assert code.count(end) == 1

a = code.index(start)
b = code.index(end,a)

preflight = r'''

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

front_candidate = front_raw
back_candidate = back_raw

front_candidate_path = front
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

'''

code = code[:a] + preflight + "\n" + code[b:]

passed("Installed application qualification configured")

# ============================================================
# 4. REMAINING ACTUAL BROWSER SCENARIOS
# ============================================================

extra = r'''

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
    "Restored selection and UI controls disagree"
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

'''

# Independently verify syntax of the additional JavaScript.

with tempfile.TemporaryDirectory() as tmp:

    js = Path(tmp)/"additional_navigation_tests.mjs"

    js.write_text(
        "async function qualification(){\n"+
        extra+"\n}",
        encoding="utf-8"
    )

    subprocess.run(
        ["node","--check",str(js)],
        check=True,
        timeout=60
    )

passed("Additional JavaScript test syntax verified")

success_anchor = (
    '  await T.report({\n'
    '    type:"complete",\n'
    '    previewRequests:T.previewRequests,\n'
    '    status:checks.every'
)

assert code.count(success_anchor)==1

code = code.replace(
    success_anchor,
    extra+"\n"+success_anchor,
    1
)

passed("All six additional browser scenarios inserted")

# ============================================================
# 5. STRUCTURAL REPORT REPLACEMENT
# ============================================================

offset,node = find_report_boundary(code)

print(
    "[PASS] Report boundary structurally verified at line",
    node.lineno,
    flush=True
)

report_code = r'''

browser_checks = result.get("checks",[])

groups = {
    "NATIVE_PREVIEW":native_preview_checks,
    "BROWSER_NAVIGATION":browser_checks,
    "DISK_PROTECTION":disk_checks
}

expected = {
    "NATIVE_PREVIEW":4,
    "BROWSER_NAVIGATION":20,
    "DISK_PROTECTION":5
}

checks = [
    {"group":group,**item}

    for group,items in groups.items()
    for item in items
]

passed = sum(
    x["status"]=="PASS"
    for x in checks
)

failed = [
    x for x in checks
    if x["status"]=="FAIL"
]

complete = (
    all(
        len(groups[group])==count
        for group,count in expected.items()
    )
    and {
        x["name"].split(" ",1)[0]
        for x in browser_checks
    } == {
        "N"+str(i).zfill(2)
        for i in range(1,21)
    }
)

preview_ready = (
    len(native_preview_checks)==4
    and all(
        x["status"]=="PASS"
        for x in native_preview_checks
    )
)

verify_protected()

assert front.read_bytes()==front_raw
assert back.read_bytes()==back_raw
assert index.read_bytes()==index_raw

assert docinfo_path.read_bytes()==docinfo_baseline

assert sha(
    Path(installation["frontend_backup"]).read_bytes()
)==installation["frontend_backup_sha256"]

assert load(
    Path(installation["installation_journal"])
)["state"]=="COMMITTED_LOCAL"

qualified = (
    complete
    and preview_ready
    and result.get("status")=="PASS"
    and result.get("previewRequests")==[]
    and result.get("errors")==[]
    and preview_trace==[]
    and passed==29
    and not failed
)

def browser_passed(identity):

    return any(
        x["name"].startswith(identity+" ")
        and x["status"]=="PASS"

        for x in browser_checks
    )

record = {
    "phase":"12.5",

    "status":(
        "PASS_PHASE12_5_SCOPED_LOCAL_INTEGRITY_GATE"
        if qualified else
        "PHASE12_5_FINAL_INTEGRITY_REVIEW_REQUIRED"
    ),

    "installation_report":installation_path.name,

    "installation_report_sha256":
        sha(installation_path.read_bytes()),

    "qualification_report":gate_path.name,

    "qualification_report_sha256":
        sha(gate_path.read_bytes()),

    "previous_successful_checks":839,

    "expected_checks":29,
    "checks_executed":len(checks),
    "checks_passed":passed,
    "checks_failed":len(failed),

    "cumulative_successful_checks":
        868 if qualified else 839,

    "assessment_complete":complete,

    "frontend_sha256":sha(front_raw),
    "backend_sha256":sha(back_raw),
    "document_info_sha256":sha(docinfo_baseline),

    "protected_files":protected,

    "navigation_inventory":navigation_inventory,

    "native_preview_checks":native_preview_checks,
    "browser_result":result,
    "native_disk_checks":disk_checks,
    "native_trace":trace,
    "native_preview_trace":preview_trace,

    "failed_checks":failed,
    "browser_log":browser_log,

    "actual_installed_frontend_tested":True,
    "native_autosave_and_restore_tested":True,
    "native_preview_fixture_qualified":preview_ready,

    "document_info_actual_ui_qualified":
        browser_passed("N15") and browser_passed("N16"),

    "additional_identity_cases_qualified":
        browser_passed("N17") and browser_passed("N18"),

    "restored_navigation_controls_qualified":
        browser_passed("N19"),

    "other_backend_services_simulated":True,
    "temporary_native_storage":True,

    "complete_native_upload_workflow_qualified":False,
    "historical_customer_data_repair_performed":False,
    "customer_authorization_qualified":False,
    "distributed_storage_qualified":False,
    "production_deployment_certified":False,

    "application_files_modified":0,

    "phase12_5_integration_gate_passed":qualified,

    "phase12_5_scoped_local_certification_complete":
        qualified,

    "production_activation":False
}

report = reports / (
    "PHASE12_5_FINAL_INTEGRITY_GATE_R1_"+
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
print("12.5 - FINAL INSTALLED INTEGRITY RESULTS")
print("=" * 72)

for group,items in groups.items():

    print(
        group+":",
        sum(x["status"]=="PASS" for x in items),
        "/",
        expected[group]
    )

print()
print("Assessment complete:",complete)
print("Final checks passed:",passed,"/ 29")
print("Failed checks:",len(failed))
print("Actual browser preview requests:",
      len(result.get("previewRequests",[])))

for item in failed:

    print()
    print("[FAIL]",item["group"],item["name"])

    if item.get("error"):
        print(item["error"])

    if item.get("evidence"):
        print(item["evidence"])

print()
print("Application files modified: 0")
print("Previous successful checks: 839")
print("Cumulative successful checks:",
      record["cumulative_successful_checks"])

print("STATUS:",record["status"])
print("REPORT:",report)

print(
    "Phase 12.5 Integration Gate:",
    "PASS" if qualified else "BLOCKED"
)

print(
    "Phase 12.6:",
    "READY" if qualified else "NOT AUTHORIZED TO ADVANCE"
)

print("Production activation: NO-GO")
print("=" * 72)

if not qualified:

    raise SystemExit(1)

'''

code = code[:offset] + report_code

# ============================================================
# 6. PRESERVE COMPLETE HARNESS BEFORE EXECUTION
# ============================================================

compile(
    code,
    "phase12_5_final_integrity_gate_R1",
    "exec"
)

find_report_boundary(code)

for number in range(1,21):

    anchor = (
        'await check("N'+str(number).zfill(2)+' '
    )

    assert code.count(anchor)==1, anchor

assert original.read_bytes()==raw

assert "atomic_write(front" not in code
assert "atomic_write(back" not in code

verify_installed()

harness = directory / (
    "phase12_5_final_integrity_gate_R1_"+
    stamp()+".py"
)

with harness.open(
    "x",encoding="utf-8",newline="\n"
) as handle:

    handle.write(code)

assert harness.read_text(
    encoding="utf-8"
)==code

passed("Complete corrected Python harness syntax")
passed("All 20 browser scenarios retained")
passed("Original qualified harness preserved")
passed("Application installation operations absent")

print("HARNESS:",harness)
print("HARNESS SHA256:",sha(harness.read_bytes()))

print()
print("=" * 72)
print("EXECUTING FINAL INSTALLED INTEGRITY GATE")
print("=" * 72,flush=True)

try:

    exec(
        compile(code,str(harness),"exec"),
        {
            "__name__":"__main__",
            "__file__":str(harness)
        }
    )

finally:

    verify_installed()

    assert docinfo.read_bytes()==docinfo_raw
    assert original.read_bytes()==raw

    print(
        "[PASS] Installed application remained unchanged",
        flush=True
    )
