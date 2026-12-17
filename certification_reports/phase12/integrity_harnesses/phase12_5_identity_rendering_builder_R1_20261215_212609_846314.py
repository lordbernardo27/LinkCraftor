from pathlib import Path
from tempfile import TemporaryDirectory

import ast
import datetime
import hashlib
import json
import re
import subprocess
import sys

assert sys.flags.optimize == 0

root = Path.cwd().resolve()
reports = root / "certification_reports/phase12"
directory = reports / "integrity_harnesses"

front = root / "frontend/public/assets/js/app.js"
back = root / "backend/server/routes/workspace_autosave.py"
docinfo = root / "frontend/public/assets/js/sidebar/docinfo.js"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def stamp():
    return datetime.datetime.now(
        datetime.timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

def passed(message):
    print("[PASS]", message, flush=True)

def save_json(path, data):

    with path.open("x", encoding="utf-8") as handle:

        json.dump(
            data, handle,
            indent=2,
            ensure_ascii=True
        )

    assert load(path) == data

print("=" * 72)
print("12.5 - SHARED IDENTITY AND RENDERING CORRECTION")
print("=" * 72)
print("Production activation: NO-GO", flush=True)

# ============================================================
# 1. RECONCILE CONFIRMED FAILURES
# ============================================================

failed_path = reports / (
    "PHASE12_5_FINAL_INTEGRITY_GATE_R1_"
    "20261215_210837_354780.json"
)

assessment = load(failed_path)

assert assessment["status"] == (
    "PHASE12_5_FINAL_INTEGRITY_REVIEW_REQUIRED"
)

assert assessment["assessment_complete"] is True
assert assessment["checks_executed"] == 29
assert assessment["checks_passed"] == 26
assert assessment["checks_failed"] == 3

assert {
    item["name"].split(" ", 1)[0]

    for item in assessment["failed_checks"]

    if item["group"] == "BROWSER_NAVIGATION"

} == {"N17", "N18", "N19"}

assert assessment["document_info_actual_ui_qualified"] is True
assert assessment["production_activation"] is False

installation_path = reports / assessment["installation_report"]

assert sha(installation_path.read_bytes()) == (
    assessment["installation_report_sha256"]
)

installation = load(installation_path)

assert installation["status"] == (
    "PASS_CANONICAL_NAVIGATION_INSTALLATION"
)

assert installation["cumulative_successful_checks"] == 839

protected = installation["protected_files"]

assert protected == assessment["protected_files"]

old_front = front.read_bytes()
old_back = back.read_bytes()
old_docinfo = docinfo.read_bytes()

assert sha(old_front) == assessment["frontend_sha256"]
assert sha(old_back) == assessment["backend_sha256"]
assert sha(old_docinfo) == assessment["document_info_sha256"]

def verify_installed():

    for relative, expected in protected.items():

        path = (root / relative).resolve()

        assert path.is_relative_to(root), relative
        assert path.is_file(), relative
        assert sha(path.read_bytes()) == expected, relative

    assert front.read_bytes() == old_front
    assert back.read_bytes() == old_back
    assert docinfo.read_bytes() == old_docinfo

verify_installed()

passed("N17, N18 and N19 failure evidence reconciled")
passed("Previous 839-check installed baseline preserved")
passed("Actual document-info UI qualification preserved")

original_harness = directory / (
    "phase12_5_final_integrity_gate_R1_"
    "20261215_210822_750888.py"
)

harness_raw = original_harness.read_bytes()

assert sha(harness_raw) == (
    "2d363e79e34f8fb31aa0040b40a6beae"
    "758a811cb987444d140f74e0d2f8c2c5"
)

passed("Successfully executed R1 harness verified")

# ============================================================
# 2. TARGETED FRONTEND CORRECTIONS
# ============================================================

encoding = (
    "utf-8-sig"
    if old_front.startswith(b"\xef\xbb\xbf")
    else "utf-8"
)

source = old_front.decode("utf-8-sig")

newline = "\r\n" if "\r\n" in source else "\n"

edits = []

def patch_region(label, begin, end, transform):

    global source

    assert source.count(begin) == 1, begin

    a = source.index(begin)
    b = source.find(end, a + len(begin))

    assert b > a, end

    previous = source[a:b]

    updated = transform(previous)

    assert previous != updated, label

    source = source[:a] + updated + source[b:]

    edits.append({
        "name": label,
        "before_sha256": sha(previous.encode("utf-8")),
        "after_sha256": sha(updated.encode("utf-8"))
    })

    passed(label)

def patch_capture(region):

    # Work only within the established capture function
    # and its event-bridge region.

    anchor = 'const active = empty ? "" : documents[index].document_id;'

    assert region.count(anchor) == 1, (
        "Canonical capture active-document anchor unavailable"
    )

    uniqueness = (
        "if (new Set(documents.map(d => d.document_id)).size "
        "!== documents.length)" + newline +
        "    throw new Error('Duplicate document identity');" +
        newline + "  " + anchor
    )

    region = region.replace(anchor, uniqueness, 1)

    active_guard = re.compile(
        r"if\s*\(\s*window\.LC_ACTIVE_DOC_ID\s*&&\s*"
        r"window\.LC_ACTIVE_DOC_ID\s*!==\s*active\s*\)"
    )

    matches = list(active_guard.finditer(region))

    assert len(matches) == 1, (
        "Expected one existing permissive active identity guard"
    )

    region = active_guard.sub(
        "if (window.LC_ACTIVE_DOC_ID !== active)",
        region,
        count=1
    )

    # Also prevent whitespace-only identifiers from
    # being treated as usable working document identities.

    identity_guard = re.compile(
        r"typeof id !== 'string'\s*\|\|\s*!id\s*\|\|"
    )

    matches = list(identity_guard.finditer(region))

    assert len(matches) == 1, (
        "Expected one existing capture identity guard"
    )

    region = identity_guard.sub(
        "typeof id !== 'string' || !id.trim() ||",
        region,
        count=1
    )

    return region

patch_region(
    "N17/N18: strict shared capture validation",
    "function lcPhase12CaptureSessionV2(",
    "// LC_PHASE12_EVENT_BRIDGE_V2_END",
    patch_capture
)

# ------------------------------------------------------------
# N19: SYNCHRONIZE RENDERING WITH CANONICAL DOCUMENT ID
# ------------------------------------------------------------

def patch_render(region):

    assert "window.LC_ACTIVE_DOC_ID = activeDocId" in region

    pattern = re.compile(
        r'if\s*\(allDocs\)\s*allDocs\.value\s*=\s*'
        r'd\.filename\s*\|\|\s*""\s*;'
    )

    matches = list(pattern.finditer(region))

    assert len(matches) == 1, (
        "Expected filename-based dropdown assignment "
        "within renderDoc"
    )

    print(
        "[SOURCE] Previous dropdown assignment:",
        matches[0].group(0),
        flush=True
    )

    region = pattern.sub(
        'if (allDocs) allDocs.value = '
        'String(activeDocId || "");',
        region,
        count=1
    )

    return region

patch_region(
    "N19: rendering synchronizes dropdown by document identity",
    "function renderDoc(i)",
    "function updateDocNavButtons(",
    patch_render
)

# ============================================================
# 3. PROTECT UNRELATED AUTOSAVE ARCHITECTURE
# ============================================================

before = old_front.decode("utf-8-sig")

def component(text, name, version="V2"):

    begin = (
        "// LC_PHASE12_" + name + "_" +
        version + "_BEGIN"
    )

    end = (
        "// LC_PHASE12_" + name + "_" +
        version + "_END"
    )

    assert text.count(begin) == 1, begin
    assert text.count(end) == 1, end

    a = text.index(begin)
    b = text.index(end, a) + len(end)

    return text[a:b]

for name in [
    "CHANGE_DRIVEN_CORE",
    "TRANSPORT_BINDING",
    "RESTORE_BASELINE",
    "ACTIVATION_COMPOSITION",
    "LEGACY_TIMER_RETIREMENT",
    "LIVE_RUNTIME"
]:

    assert component(before, name) == component(source, name)

    passed(name + " preserved")

assert component(
    before, "CANONICAL_NAVIGATION", "V1"
) == component(
    source, "CANONICAL_NAVIGATION", "V1"
)

assert component(
    before, "NAVIGATION_DROPDOWN", "V1"
) == component(
    source, "NAVIGATION_DROPDOWN", "V1"
)

assert source.count("/api/files/preview") == (
    before.count("/api/files/preview")
)

passed("Canonical navigation implementation preserved")
passed("No original-preview pathway reintroduced")

new_front = source.encode(encoding)

with TemporaryDirectory() as tmp:

    js = Path(tmp) / "identity_candidate.mjs"
    js.write_bytes(new_front)

    subprocess.run(
        ["node", "--check", str(js)],
        check=True,
        timeout=60
    )

passed("Complete correction candidate JavaScript syntax")

run_id = stamp()

candidate = reports / "integrity_candidates" / (
    "app.phase12_5_identity_rendering_" +
    run_id + ".candidate"
)

with candidate.open("xb") as handle:
    handle.write(new_front)

assert candidate.read_bytes() == new_front

correction_path = reports / (
    "PHASE12_5_IDENTITY_RENDERING_CORRECTION_" +
    run_id + ".json"
)

correction = {
    "phase": "12.5",
    "status": "IDENTITY_RENDERING_CANDIDATE_PREPARED",

    "assessment_report": failed_path.name,
    "assessment_report_sha256": sha(failed_path.read_bytes()),

    "installation_report": installation_path.name,
    "installation_report_sha256":
        sha(installation_path.read_bytes()),

    "installed_frontend_sha256": sha(old_front),
    "installed_backend_sha256": sha(old_back),

    "frontend_candidate_path": str(candidate),
    "frontend_candidate_sha256": sha(new_front),

    "source_edits": edits,

    "previous_successful_checks": 839,

    "frontend_candidate_installed": False,
    "application_files_modified": 0,
    "production_activation": False
}

save_json(correction_path, correction)

verify_installed()

passed("Correction candidate and source evidence preserved")

print("CANDIDATE:", candidate)
print("CORRECTION REPORT:", correction_path)

# ============================================================
# 4. REUSE EXECUTED FINAL QUALIFICATION HARNESS
# ============================================================

code = harness_raw.decode(
    "utf-8-sig"
).replace("\r\n", "\n")

def replace_once(old, new, label):

    global code

    count = code.count(old)

    assert count == 1, (
        label + ": expected one anchor; found " +
        str(count)
    )

    code = code.replace(old, new, 1)

    passed(label)

replace_once(
    "front_candidate = front_raw",

    "front_candidate = Path(" +
    repr(str(candidate)) +
    ").read_bytes()\n" +
    "assert sha(front_candidate) == " +
    repr(sha(new_front)),

    "Corrected candidate connected to browser harness"
)

replace_once(
    "front_candidate_path = front",

    "front_candidate_path = Path(" +
    repr(str(candidate)) +
    ")",

    "Candidate source path connected"
)

# Keep the N19 assertion unchanged, but provide all
# relevant values if UI synchronization still fails.

replace_once(
    '"Restored selection and UI controls disagree"',

    '''"Restored selection and UI controls disagree: "+
    JSON.stringify({
      index:currentIndex,
      active:window.LC_ACTIVE_DOC_ID,
      dropdown:allDocs.value,
      nextDisabled:btnNextDoc.disabled,
      previousDisabled:btnPrevDoc.disabled,
      currentRevision:state().revision,
      expectedRevision:saved.revision,
      pending:state().pending
    })''',

    "Detailed N19 failure evidence enabled"
)

# ============================================================
# 5. DIRECT SHARED CAPTURE CONTRACT REGRESSIONS
# ============================================================

extra = r'''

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

'''

with TemporaryDirectory() as tmp:

    js = Path(tmp) / "identity_regressions.mjs"

    js.write_text(
        "async function qualify(){\n" +
        extra + "\n}",
        encoding="utf-8"
    )

    subprocess.run(
        ["node", "--check", str(js)],
        check=True,
        timeout=60
    )

success_anchor = (
    '  await T.report({\n'
    '    type:"complete",\n'
    '    previewRequests:T.previewRequests,\n'
    '    status:checks.every'
)

replace_once(
    success_anchor,
    extra + "\n" + success_anchor,
    "Two direct shared capture regressions added"
)

# ============================================================
# 6. REPLACE REPORT USING VERIFIED STRUCTURAL BOUNDARY
# ============================================================

def report_boundary(text):

    tree = ast.parse(text)

    matches = []

    for node in tree.body:

        if not isinstance(node, ast.Assign):
            continue

        if not any(
            isinstance(target, ast.Name)
            and target.id == "browser_checks"

            for target in node.targets
        ):
            continue

        value = node.value

        if (
            isinstance(value, ast.Call)
            and isinstance(value.func, ast.Attribute)
            and value.func.attr == "get"
            and isinstance(value.func.value, ast.Name)
            and value.func.value.id == "result"
            and value.args
            and isinstance(value.args[0], ast.Constant)
            and value.args[0].value == "checks"
        ):

            matches.append(node)

    assert len(matches) == 1, (
        "Unique structural report boundary unavailable"
    )

    node = matches[0]

    return sum(
        len(line)

        for line in text.splitlines(keepends=True)[
            :node.lineno-1
        ]
    )

offset = report_boundary(code)

report_code = r'''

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

correction_path = reports / __CORRECTION_REPORT__
correction = load(correction_path)

assert sha(correction_path.read_bytes()) == (
    __CORRECTION_HASH__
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

'''

report_code = report_code.replace(
    "__CORRECTION_REPORT__",
    repr(correction_path.name)
).replace(
    "__CORRECTION_HASH__",
    repr(sha(correction_path.read_bytes()))
)

code = code[:offset] + report_code

# ============================================================
# 7. SAVE AND EXECUTE COMPLETE REGRESSION HARNESS
# ============================================================

compile(
    code,
    "phase12_5_identity_rendering_qualification",
    "exec"
)

report_boundary(code)

for number in range(1,23):

    anchor = (
        'await check("N'+str(number).zfill(2)+' '
    )

    assert code.count(anchor)==1, anchor

assert original_harness.read_bytes()==harness_raw

assert "atomic_write(front" not in code
assert "atomic_write(back" not in code

verify_installed()

harness = directory / (
    "phase12_5_identity_rendering_qualification_"+
    run_id+".py"
)

with harness.open(
    "x",encoding="utf-8",newline="\n"
) as handle:

    handle.write(code)

assert harness.read_text(encoding="utf-8")==code

passed("Complete regression harness syntax")
passed("All 22 browser tests preserved")
passed("Original qualification harness unchanged")
passed("No application installation operations")

print("HARNESS:",harness)
print("HARNESS SHA256:",sha(harness.read_bytes()))

print()
print("=" * 72)
print("EXECUTING IDENTITY AND RENDERING REGRESSION")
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

    assert candidate.read_bytes()==new_front
    assert original_harness.read_bytes()==harness_raw

    print(
        "[PASS] Installed application remained unchanged",
        flush=True
    )
