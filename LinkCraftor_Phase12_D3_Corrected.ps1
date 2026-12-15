& {
    $ErrorActionPreference = 'Stop'
    Set-Location 'C:\Users\HP\Documents\LinkCraftor'
    $Python = '.\.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw 'Project Python not found.' }
    Get-Command node -ErrorAction Stop | Out-Null
    $Code = @'
from pathlib import Path
import datetime, hashlib, json, os, re, subprocess, tempfile

root = Path.cwd()
source = root / "frontend/public/assets/js/app.js"
reports = root / "certification_reports/phase12"
assert source.is_file() and reports.is_dir(), "Required source or evidence missing"

def digest(data):
    return hashlib.sha256(data).hexdigest()

raw = source.read_bytes()
assert b"LC_PHASE12_RESTORE_BASELINE_V2_END" in raw
assert b"LC_PHASE12_STATUS_LOGOUT_V2_BEGIN" not in raw, "D3 already installed; do not rerun"
# Use only a passing D2 report matching the exact installed source.
matching = []
for report_path in reports.glob("PHASE12_LIFECYCLE_D2*.json"):
    record = json.loads(report_path.read_text(encoding="utf-8-sig"))
    if (str(record.get("status", "")).startswith("PASS")
        and record.get("source_sha256") == digest(raw)
        and record.get("production_activation") is False
        and record.get("live_cutover") is False
        and isinstance(record.get("protected_files"), dict)
        and record["protected_files"]):
        matching.append((report_path, record))
assert matching, "No passing D2 report matches installed source hash"
prior_path, prior = max(matching, key=lambda pair: pair[0].stat().st_mtime)
print("D2 baseline report:", prior_path.name)
assert all(isinstance(sha, str) and len(sha) == 64 for sha in prior["protected_files"].values())
assert not any((root / path).resolve() == source.resolve() for path in prior["protected_files"]), "Unexpected protected app.js entry"

assert digest(raw) == prior["source_sha256"]

protected = prior["protected_files"]

for path, sha in protected.items():
    assert digest((root / path).read_bytes()) == sha, path

print("[PASS] Qualified D2 restoration baseline")
print("[PASS] Protected source baseline", flush=True)

nl = "\r\n" if (
    raw.count(b"\r\n") > raw.count(b"\n") / 2
) else "\n"

candidate = raw

def replace_once(old, new):
    global candidate

    a = old.replace("\n", nl).encode("utf-8")
    b = new.replace("\n", nl).encode("utf-8")

    assert candidate.count(a) == 1, (
        "Missing or duplicate integration anchor: " +
        repr(a[:150])
    )

    candidate = candidate.replace(a, b, 1)

    print("[PASS] Exact D3 integration anchor", flush=True)

helper = r"""
// LC_PHASE12_STATUS_LOGOUT_V2_BEGIN

function lcPhase12SameLifecycleV2(a, b) {
  return !!a && !!b &&
    typeof a.workspace_id === "string" &&
    typeof a.session_id === "string" &&
    !!a.workspace_id &&
    !!a.session_id &&
    a.workspace_id === b.workspace_id &&
    a.session_id === b.session_id;
}

function lcPhase12CreateStatusHandlerV2(options) {
  const readContext = options.readContext;
  const display = options.display;
  const inspect = options.inspect;

  return function(status, ctx, detail) {
    if (!lcPhase12SameLifecycleV2(
      ctx, readContext()
    )) {
      return false;
    }

    if (status === "pending" || status === "dirty") {
      display("pending", detail);
      return true;
    }

    if (status === "saving") {
      display("saving", detail);
      return true;
    }

    if (status === "error") {
      display("error", detail);
      return true;
    }

    if (status === "saved") {
      const state = inspect();

      if (!state || state.confirmed !== true) {
        return false;
      }

      if (state.pending || state.saving) {
        display("pending");
        return true;
      }

      display("saved", detail);
      return true;
    }

    if (status === "idle" || status === "unchanged") {
      return true;
    }

    return false;
  };
}

function lcPhase12LegacyResultStatusV2(result) {
  if (!result || result.ok !== true) {
    return "error";
  }

  if (result.pending === true ||
      result.changed === true) {
    return "pending";
  }

  if (result.skipped === true ||
      result.changed === false) {
    return "idle";
  }

  if (typeof result.saved_at === "string" &&
      result.saved_at.trim() &&
      Number.isFinite(Date.parse(result.saved_at))) {
    return "saved";
  }

  return "error";
}

function lcPhase12DisplayLegacyResultV2(result) {
  const status = lcPhase12LegacyResultStatusV2(result);

  lcSetAutosaveStatus(status, result);

  return status;
}

async function lcPhase12PrepareLogoutV2(
  adapter,
  ctx,
  readContext
) {
  function current() {
    return lcPhase12SameLifecycleV2(
      ctx, readContext()
    );
  }

  if (!current()) {
    return {ok:false, reason:"logout_context_unavailable"};
  }

  if (!adapter ||
      typeof adapter.inspect !== "function" ||
      typeof adapter.flush !== "function" ||
      typeof adapter.unbind !== "function") {
    return {ok:false, reason:"autosave_adapter_unavailable"};
  }

  try {
    let state = adapter.inspect();

    if (!state) {
      return {ok:false, reason:"autosave_state_unavailable"};
    }

    if (state.saving) {
      return {
        ok:false,
        reason:"autosave_in_progress_retry_logout"
      };
    }

    let flushed = false;

    if (state.pending) {
      const result = await adapter.flush();

      if (!result || result.ok !== true) {
        return {
          ok:false,
          reason:"logout_flush_failed",
          detail:result || null
        };
      }

      flushed = true;
    }

    if (!current()) {
      return {ok:false, reason:"logout_context_changed"};
    }

    state = adapter.inspect();

    if (!state || state.pending || state.saving) {
      return {
        ok:false,
        reason:"logout_changes_remain_pending"
      };
    }

    if (flushed && state.confirmed !== true) {
      return {
        ok:false,
        reason:"logout_persistence_unconfirmed"
      };
    }

    const released = adapter.unbind();

    if (!released ||
        released.ok !== true) {
      return {
        ok:false,
        reason:"logout_binding_release_failed"
      };
    }

    return {
      ok:true,
      flushed,
      skipped:!flushed
    };

  } catch(error) {
    return {
      ok:false,
      reason:"logout_persistence_exception",
      detail:String(error?.message || error)
    };
  }
}

async function lcPhase12LogoutPersistenceV2(workspaceId) {
  const bridge = lcPhase12GetStagedBridgeV2();

  // During staged implementation retain the legacy path.
  if (!bridge) {
    if (!workspaceId) {
      return {ok:true, skipped:true};
    }

    lcSetAutosaveStatus("saving");

    const result = await window.lcAutosaveWorkspaceSession(
      "before_logout_final_autosave"
    );

    const status = lcPhase12DisplayLegacyResultV2(result);

    if (status !== "saved" ||
        result.workspace_id !== workspaceId) {
      return {
        ok:false,
        reason:"legacy_logout_save_unconfirmed",
        detail:result || null
      };
    }

    return result;
  }

  const ctx = lcPhase12ReadLifecycleV2();

  if (!ctx || ctx.workspace_id !== workspaceId) {
    return {
      ok:false,
      reason:"logout_workspace_mismatch"
    };
  }

  const result = await lcPhase12PrepareLogoutV2(
    bridge,
    ctx,
    lcPhase12ReadLifecycleV2
  );

  if (!result.ok) {
    lcSetAutosaveStatus("error", result);
  }

  return result;
}

// LC_PHASE12_STATUS_LOGOUT_V2_END
"""

assert b"LC_PHASE12_STATUS_LOGOUT_V2_BEGIN" not in raw

replace_once(
    "// LC_PHASE12_RESTORE_BASELINE_V2_END",
    "// LC_PHASE12_RESTORE_BASELINE_V2_END\n" + helper
)

# Extend the existing notification element.

replace_once(
    """function lcSetAutosaveStatus(status, detail){
  const el = lcEnsureAutosaveStatusEl();""",

    """function lcSetAutosaveStatus(status, detail){
  const el = lcEnsureAutosaveStatusEl();

  if (status === "idle") {
    el.style.display = "none";
    return;
  }

  if (status === "pending" || status === "dirty") {
    el.textContent = "Unsaved changes";
    el.style.display = "block";
    return;
  }"""
)

# Protect the saved notification from an earlier hide timer.

replace_once(
    """    setTimeout(function(){
      if (el.textContent === "Saved") {
        el.style.display = "none";
      }
    }, 2500);""",

    """    const notificationToken = {};
    el.__lcSavedNotificationToken = notificationToken;

    setTimeout(function(){
      if (el.__lcSavedNotificationToken === notificationToken &&
          el.textContent === "Saved") {
        el.style.display = "none";
      }
    }, 2500);"""
)

# Update the existing timed legacy caller.
# Do not retire the timer during D3.

replace_once(
    """    if (result && result.ok) {
      lcSetAutosaveStatus("saved");
    } else {
      lcSetAutosaveStatus("error", result);
    }

    return result;""",

    """    lcPhase12DisplayLegacyResultV2(result);

    return result;"""
)

# Update the retained event callers only.
# Draft and sitemap imports remain excluded.

event_reasons = [
    "after_engine_run",
    "after_document_upload",
    "after_accept_link",
    "after_reject_link"
]

changed_callers = []

for reason in event_reasons:

    # Match the complete dispatch expression independent of await/Promise form.
    marker = ('lcPhase12DispatchAutosaveEventV2("' + reason + '")').encode("utf-8")
    assert candidate.count(marker) == 1, "Nonunique dispatch: " + reason
    pos = candidate.index(marker)
    stop = pos + len(marker)
    tail = candidate[stop:stop + 1200]
    prefix = candidate[max(0, pos - 30):pos]
    promise = re.match(rb'\s*\.then\s*\(\s*function\s*\(\s*result\s*\)\s*\{', tail)
    if promise:
        assert reason == "after_accept_link", "Unexpected Promise caller: " + reason
        variable = b"result"
        offset = promise.end()
    else:
        assert re.search(rb'\bawait\s*$', prefix), "Unexpected caller shape: " + reason
        variable = b"autosaveResult"
        offset = 0

    # Match the first statement directly after dispatch / callback opening.
    pattern = re.compile(
        (rb'\s*;\s*' if not promise else rb'\s*') +
        rb'(if\s*\(\s*' + variable + rb'\s*&&\s*' + variable +
        rb'\.ok\s*\)\s*\{\s*'
        rb'window\.lcSetAutosaveStatus\?\.\("saved"\);\s*'
        rb'\}\s*else\s*\{\s*'
        rb'window\.lcSetAutosaveStatus\?\.\('
        rb'"error",\s*' + variable + rb'\);\s*\})'
    )
    match = pattern.match(tail, offset)
    assert match is not None, "Unexpected retained event status pattern: " + reason
    start = stop + match.start(1)
    end = stop + match.end(1)
    candidate = (candidate[:start] +
        b"lcPhase12DisplayLegacyResultV2(" + variable + b");" +
        candidate[end:])
    print("[PASS] Caller form:", reason, "Promise" if promise else "await", flush=True)

    changed_callers.append(reason)

    print(
        "[PASS] Acknowledgement-aware event caller: " +
        reason,
        flush=True
    )

assert changed_callers == event_reasons
for reason in event_reasons:
    mark = ('lcPhase12DispatchAutosaveEventV2("' + reason + '")').encode()
    pos = candidate.index(mark) + len(mark)
    expected = b"lcPhase12DisplayLegacyResultV2(result);" if reason == "after_accept_link" else b"lcPhase12DisplayLegacyResultV2(autosaveResult);"
    assert expected in candidate[pos:pos+350], reason
print("[PASS] All four retained caller status replacements verified")

# Replace only the existing final-save portion of logout.
# Keep all existing cleanup and disconnection operations.

logout_start = (
    "        try {\n"
    '          if (typeof window.lcAutosaveWorkspaceSession === "function") {\n'
    '            window.lcSetAutosaveStatus?.("saving");\n'
    "\n"
    "            const autosaveResult =\n"
    '              await window.lcAutosaveWorkspaceSession("before_logout_final_autosave");'
).replace("\n", nl).encode("utf-8")

logout_end = (
    '      const domainModal = document.getElementById("domainModal");'
).encode("utf-8")

assert candidate.count(logout_start) == 1

start = candidate.index(logout_start)
end = candidate.index(logout_end, start)

assert end - start < 3000

original_logout = candidate[start:end]

assert b"Final autosave failed" in original_logout
assert b"return;" in original_logout

replacement = r"""
        try {
          const result =
            await lcPhase12LogoutPersistenceV2(ws);

          if (!result || result.ok !== true) {
            console.warn(
              "[Logout] Persistence not confirmed",
              result
            );

            window.lcSetAutosaveStatus?.("error", result);

            showToast?.(
              errorBox,
              "Logout stopped: pending changes could not be confirmed. Please retry.",
              3000
            );

            return;
          }

          if (getCurrentWorkspaceId("") !== ws) {
            console.warn("[Logout] Workspace changed");
            return;
          }

          console.log(
            "[Logout] Persistence prerequisite completed"
          );

        } catch (autosaveErr) {
          console.warn(
            "[Logout] Persistence failed",
            autosaveErr
          );

          window.lcSetAutosaveStatus?.(
            "error", autosaveErr
          );

          showToast?.(
            errorBox,
            "Logout stopped: final autosave failed.",
            3000
          );

          return;
        }

"""

candidate = (
    candidate[:start] +
    replacement.replace("\n", nl).encode("utf-8") +
    candidate[end:]
)

print("[PASS] Canonical logout persistence integration")

# D4 remains responsible for actual adapter activation.

assert (
    b"function lcPhase12GetStagedBridgeV2(){ return null; }"
    in candidate
)

text = candidate.decode("utf-8-sig")

def extract(begin, end):
    assert text.count(begin) == 1, begin
    assert text.count(end) == 1, end

    a = text.index(begin)
    b = text.index(end, a) + len(end)

    return text[a:b]

status_logout = extract(
    "// LC_PHASE12_STATUS_LOGOUT_V2_BEGIN",
    "// LC_PHASE12_STATUS_LOGOUT_V2_END"
)

harness = r"""
const assert = require("node:assert/strict");

let passed = 0;

const ctx = {
  workspace_id:"ws_test_alpha",
  session_id:"session_alpha"
};

let current = ctx;

const events = [];

function lcSetAutosaveStatus(status, detail) {
  events.push(status);
}

""" + status_logout + r"""

async function check(name, fn) {
  await fn();
  passed++;
  console.log("[PASS] " + name);
}

function mockAdapter(initial, behavior = {}) {
  let state = {...initial};

  let flushes = 0;
  let releases = 0;

  return {
    inspect:()=>({...state}),

    async flush() {
      flushes++;

      if (behavior.throwError)
        throw Error("Synthetic failure");

      if (behavior.changeContext)
        current = {
          workspace_id:"ws_foreign",
          session_id:"session_foreign"
        };

      if (behavior.fail)
        return {ok:false};

      state = {
        ...state,
        saving:false,
        pending:!!behavior.keepPending,
        confirmed:!behavior.unconfirmed
      };

      return {ok:true};
    },

    unbind() {
      releases++;

      return {ok:!behavior.failUnbind};
    },

    counters() {
      return {flushes,releases};
    }
  };
}

(async function(){

await check("Queued event is not reported as saved", () => {
  assert.equal(
    lcPhase12LegacyResultStatusV2({
      ok:true,pending:true
    }),
    "pending"
  );
});

await check("Unchanged event is not reported as saved", () => {
  assert.equal(
    lcPhase12LegacyResultStatusV2({
      ok:true,changed:false
    }),
    "idle"
  );
});

await check("Skipped event is not reported as saved", () => {
  assert.equal(
    lcPhase12LegacyResultStatusV2({
      ok:true,skipped:true
    }),
    "idle"
  );
});

await check("Valid persistence timestamp permits saved status", () => {
  assert.equal(
    lcPhase12LegacyResultStatusV2({
      ok:true,saved_at:"2026-12-13T18:00:00Z"
    }),
    "saved"
  );
});

await check("Missing acknowledgement cannot report saved", () => {
  assert.equal(
    lcPhase12LegacyResultStatusV2({ok:true}),
    "error"
  );
});

await check("Invalid acknowledgement timestamp rejected", () => {
  assert.equal(
    lcPhase12LegacyResultStatusV2({
      ok:true,saved_at:"invalid"
    }),
    "error"
  );
});

await check("Persistence failure produces error status", () => {
  assert.equal(
    lcPhase12LegacyResultStatusV2({ok:false}),
    "error"
  );
});

let statusState = {
  confirmed:false,
  pending:true,
  saving:false
};

const statusHandler = lcPhase12CreateStatusHandlerV2({
  readContext:()=>current,
  inspect:()=>statusState,
  display:status=>events.push(status)
});

await check("Pending scheduler status displayed", () => {
  statusHandler("pending",ctx);
  assert.equal(events.at(-1),"pending");
});

await check("Unconfirmed scheduler saved event rejected", () => {
  assert.equal(
    statusHandler("saved",ctx),
    false
  );
});

await check("Confirmed clean state displays saved", () => {
  statusState = {
    confirmed:true,
    pending:false,
    saving:false
  };

  assert.equal(
    statusHandler("saved",ctx),
    true
  );

  assert.equal(events.at(-1),"saved");
});

await check("Newer pending change prevents false saved status", () => {
  statusState.pending = true;

  statusHandler("saved",ctx);

  assert.equal(events.at(-1),"pending");
});

await check("Foreign context status ignored", () => {
  const count = events.length;

  assert.equal(
    statusHandler("saved",{
      workspace_id:"ws_foreign",
      session_id:"session_foreign"
    }),
    false
  );

  assert.equal(events.length,count);
});

await check("Clean logout makes zero persistence requests", async () => {
  const api = mockAdapter({
    confirmed:true,
    pending:false,
    saving:false
  });

  const result = await lcPhase12PrepareLogoutV2(
    api,ctx,()=>current
  );

  assert.equal(result.ok,true);
  assert.equal(result.skipped,true);
  assert.equal(api.counters().flushes,0);
  assert.equal(api.counters().releases,1);
});

await check("Dirty logout flushes before releasing binding", async () => {
  const api = mockAdapter({
    pending:true,
    saving:false
  });

  const result = await lcPhase12PrepareLogoutV2(
    api,ctx,()=>current
  );

  assert.equal(result.ok,true);
  assert.equal(result.flushed,true);
  assert.equal(api.counters().flushes,1);
  assert.equal(api.counters().releases,1);
});

await check("Failed logout flush preserves binding", async () => {
  const api = mockAdapter({
    pending:true,
    saving:false
  },{fail:true});

  const result = await lcPhase12PrepareLogoutV2(
    api,ctx,()=>current
  );

  assert.equal(result.ok,false);
  assert.equal(api.counters().releases,0);
});

await check("In-flight save prevents premature logout", async () => {
  const api = mockAdapter({
    pending:true,
    saving:true
  });

  const result = await lcPhase12PrepareLogoutV2(
    api,ctx,()=>current
  );

  assert.equal(result.ok,false);
  assert.equal(api.counters().flushes,0);
  assert.equal(api.counters().releases,0);
});

await check("Newer pending edits prevent logout cleanup", async () => {
  const api = mockAdapter({
    pending:true,
    saving:false
  },{keepPending:true});

  const result = await lcPhase12PrepareLogoutV2(
    api,ctx,()=>current
  );

  assert.equal(result.ok,false);
  assert.equal(api.counters().releases,0);
});

await check("Unconfirmed flush prevents logout", async () => {
  const api = mockAdapter({
    pending:true,
    saving:false
  },{unconfirmed:true});

  const result = await lcPhase12PrepareLogoutV2(
    api,ctx,()=>current
  );

  assert.equal(result.ok,false);
  assert.equal(api.counters().releases,0);
});

await check("Workspace switch during flush prevents cleanup", async () => {
  const api = mockAdapter({
    pending:true,
    saving:false
  },{changeContext:true});

  const result = await lcPhase12PrepareLogoutV2(
    api,ctx,()=>current
  );

  assert.equal(result.ok,false);
  assert.equal(api.counters().releases,0);

  current = ctx;
});

await check("Binding release failure prevents logout", async () => {
  const api = mockAdapter({
    pending:false,
    saving:false
  },{failUnbind:true});

  const result = await lcPhase12PrepareLogoutV2(
    api,ctx,()=>current
  );

  assert.equal(result.ok,false);
});

await check("Persistence exception is handled safely", async () => {
  const api = mockAdapter({
    pending:true,
    saving:false
  },{throwError:true});

  const result = await lcPhase12PrepareLogoutV2(
    api,ctx,()=>current
  );

  assert.equal(result.ok,false);
  assert.equal(api.counters().releases,0);
});

console.log("D3_CHECKS_PASSED=" + passed);

})().catch(error=>{
  console.error(error);
  process.exitCode = 1;
});
"""

with tempfile.TemporaryDirectory() as tmp:

    js = Path(tmp) / "candidate.mjs"
    js.write_bytes(candidate)

    subprocess.run(
        ["node", "--check", str(js)],
        check=True
    )

    print(
        "[PASS] Complete candidate JavaScript syntax",
        flush=True
    )

    test = Path(tmp) / "status_logout.cjs"
    test.write_text(harness, encoding="utf-8")

    result = subprocess.run(
        ["node", str(test)],
        capture_output=True,
        text=True
    )

    print(result.stdout)

    if result.returncode != 0:
        print(result.stderr)
        raise RuntimeError("D3 qualification failed")

    assert "D3_CHECKS_PASSED=21" in result.stdout

assert source.read_bytes() == raw

for path, sha in protected.items():
    assert digest((root / path).read_bytes()) == sha, path

stamp = datetime.datetime.now(
    datetime.timezone.utc
).strftime("%Y%m%d_%H%M%S_%f")

backup = reports / "frontend_backups" / (
    "app.js.before_phase12_d3_" + stamp + ".bak"
)

backup.parent.mkdir(parents=True, exist_ok=True)
backup.write_bytes(raw)

assert backup.read_bytes() == raw

temp = source.with_name(
    source.name + ".phase12_d3.tmp"
)

assert not temp.exists()
temp.write_bytes(candidate)

try:
    os.replace(temp, source)

    assert source.read_bytes() == candidate

    for path, sha in protected.items():
        assert digest((root / path).read_bytes()) == sha

except BaseException:
    rollback = source.with_name(
        source.name + ".phase12_d3.rollback"
    )

    rollback.write_bytes(raw)
    os.replace(rollback, source)

    raise

report = reports / (
    "PHASE12_LIFECYCLE_D3_STATUS_LOGOUT_" +
    stamp + ".json"
)

report.write_text(
    json.dumps({
        "status":"PASS_STAGED_STATUS_LOGOUT_INTEGRATION",
        "source_sha256":digest(candidate),
        "checks_passed":21,
        "qualification_scope":"isolated helper tests with mock adapters; exact source anchors and candidate syntax",
        "live_browser_qualification":False,
        "d2_baseline_report":prior_path.name,
        "protected_files":protected,
        "event_callers_updated":changed_callers,
        "test_output":result.stdout.splitlines(),
        "backup":str(backup),
        "acknowledgement_status_integration":True,
        "logout_handler_integration":True,
        "isolated_conditional_flush_verified":True,
        "live_adapter_activation":False,
        "live_cutover":False,
        "legacy_timer_retired":False,
        "production_activation":False
    },indent=2),
    encoding="utf-8"
)

print("[PASS] Protected source integrity")
print("[PASS] Status and logout correction installed")
print("D3 STATUS AND LOGOUT INTEGRATION: PASS")
print("LIVE CUTOVER: NOT PERFORMED")
print("REPORT:",report)
print("BACKUP:",backup)

'@
    $Code | & $Python -B -
    if ($LASTEXITCODE -ne 0) { throw 'D3 corrected integration stopped; inspect the reported failure.' }
}
