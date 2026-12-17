// LC_PHASE12_CHANGE_DRIVEN_CORE_V2_BEGIN
// Staged scheduler factory. No instance, listener, timer or request is
// created until the existing Editor autosave integration supplies one.
function lcCreateChangeDrivenAutosaveV2(options){
  const {persist, contextIsCurrent, onStatus = () => {},
    now = () => Date.now(), schedule = (fn, ms) => setTimeout(fn, ms),
    cancel = id => clearTimeout(id), debounceMs = 5000, maxDelayMs = 30000} = options;
  if (typeof persist !== 'function' || typeof contextIsCurrent !== 'function') {
    throw new TypeError('Autosave requires persistence and context adapters');
  }
  if (!Number.isFinite(debounceMs) || debounceMs <= 0 ||
      !Number.isFinite(maxDelayMs) || maxDelayMs < debounceMs) {
    throw new TypeError('Invalid autosave scheduling configuration');
  }
  const states = new Map();
  const validId = value => typeof value === 'string' &&
    /^[A-Za-z0-9_][A-Za-z0-9_-]*$/.test(value) &&
    !['default','null','undefined','autosave_fallback_session'].includes(value.toLowerCase());
  function identity(payload){
    if (!payload || !validId(payload.workspace_id) || !validId(payload.session_id)) {
      throw new TypeError('Valid workspace and session identities are required');
    }
    return {workspace_id: payload.workspace_id, session_id: payload.session_id};
  }
  const keyOf = ctx => JSON.stringify([ctx.workspace_id, ctx.session_id]);
  function canonical(value, path = []){
    if (Array.isArray(value)) return value.map((item, i) => canonical(item, [...path, String(i)]));
    if (value && typeof value === 'object') {
      const result = Object.create(null);
      for (const k of Object.keys(value).sort()) {
        const next = [...path, k];
        // Ignore only known transport/capture metadata, not decision times,
        // article text, hyperlinks or arbitrary user document metadata.
        if (path.length === 1 && path[0] === 'engine_state' && k === 'reason') continue;
        if (path.join('.') === 'engine_state.last_engine_run' && k === 'completed_at') continue;
        if (path.length === 3 && path[0] === 'documents' && path[2] === 'metadata' &&
            value.source === 'frontend_autosave' && k === 'captured_at') continue;
        result[k] = canonical(value[k], next);
      }
      return result;
    }
    return value;
  }
  function snapshot(payload){

    // LC_PHASE12_SNAPSHOT_INTEGRITY_V1_BEGIN

    if (!payload || typeof payload !== "object") {
      throw new Error("invalid_document_snapshot");
    }

    if (!Array.isArray(payload.documents)) {
      throw new Error("document_collection_required");
    }

    if (
      !Object.prototype.hasOwnProperty.call(
        payload, "active_document_id"
      ) ||
      typeof payload.active_document_id !== "string"
    ) {
      throw new Error("active_document_identity_required");
    }

    const lcDocumentIdentities = new Set();

    for (const document of payload.documents) {

      if (!document || typeof document !== "object") {
        throw new Error("document_must_be_an_object");
      }

      const identity = document.document_id;

      if (
        typeof identity !== "string" ||
        !identity.trim()
      ) {
        throw new Error(
          "canonical_document_identity_required"
        );
      }

      for (const alias of ["doc_id", "docId"]) {

        if (
          Object.prototype.hasOwnProperty.call(
            document, alias
          ) &&
          document[alias] !== identity
        ) {
          throw new Error(
            "conflicting_document_identity_alias"
          );
        }
      }

      if (lcDocumentIdentities.has(identity)) {
        throw new Error("duplicate_document_identity");
      }

      lcDocumentIdentities.add(identity);
    }

    if (
      payload.documents.length > 0 &&
      !lcDocumentIdentities.has(
        payload.active_document_id
      )
    ) {
      throw new Error(
        "active_document_not_in_collection"
      );
    }

    if (
      payload.documents.length === 0 &&
      payload.active_document_id !== ""
    ) {
      throw new Error(
        "empty_collection_requires_empty_active_identity"
      );
    }

    // LC_PHASE12_SNAPSHOT_INTEGRITY_V1_END


    const context = identity(payload);
    // A detached JSON snapshot prevents later caller mutations from changing
    // the content of an already scheduled or in-flight request.
    const body = JSON.parse(JSON.stringify(payload));
    if (!Array.isArray(body.documents) || !Array.isArray(body.imported_urls) ||
        !Array.isArray(body.draft_topics) || !Array.isArray(body.decisions) ||
        !body.engine_state || typeof body.engine_state !== 'object' || Array.isArray(body.engine_state)) {
      throw new TypeError('Complete legacy autosave payload required');
    }
    if (body.documents.some(doc => !doc || typeof doc !== 'object' || Array.isArray(doc) ||
        typeof doc.document_id !== 'string' || !doc.document_id)) {
      throw new TypeError('Invalid document in autosave snapshot');
    }
    const ids = body.documents.map(doc => doc.document_id);
    if (new Set(ids).size !== ids.length ||
        (ids.length && !ids.includes(body.active_document_id)) ||
        (!ids.length && body.active_document_id)) {
      throw new TypeError('Invalid active-document or duplicate document identity');
    }
    return {context, body, fingerprint: JSON.stringify(canonical(body))};
  }
  function stateFor(context){
    const key = keyOf(context);
    if (!states.has(key)) states.set(key, {context, acknowledged: null,
      pending: null, firstDirtyAt: null, changedAt: null, timer: null,
      flight: null, lastError: null, revision: 0});
    return states.get(key);
  }
  function current(s){
    try { return contextIsCurrent({...s.context}) === true; } catch (_) { return false; }
  }
  function notify(s, status, detail){
    if (current(s)) { try { onStatus(status, {...s.context}, detail); } catch (_) {} }
  }
  function clearTimer(s){
    if (s.timer !== null) { cancel(s.timer); s.timer = null; }
  }
  function clean(s){
    clearTimer(s); s.pending = null; s.firstDirtyAt = null; s.changedAt = null;
  }
  function arm(s){
    clearTimer(s);
    if (!s.pending || s.flight || !current(s)) return;
    const due = Math.min(s.changedAt + debounceMs, s.firstDirtyAt + maxDelayMs);
    s.timer = schedule(() => { s.timer = null; void flush(s.context); }, Math.max(0, due - now()));
  }
  function mark(payload){
    const snap = snapshot(payload);
    const s = stateFor(snap.context);
    if (!current(s)) return {ok:false, pending:!!s.pending, reason:'inactive_context'};
    if (!s.flight && snap.fingerprint === s.acknowledged) {
      clean(s); s.lastError = null;
      return {ok:true, changed:false, pending:false};
    }
    if (s.pending && snap.fingerprint === s.pending.fingerprint) {
      return {ok:true, changed:false, pending:true};
    }
    const time = now();
    if (!s.pending || (s.flight && s.pending.revision === s.flight.revision)) s.firstDirtyAt = time;
    s.changedAt = time;
    s.pending = {...snap, revision:++s.revision};
    s.lastError = null;
    notify(s, 'dirty');
    arm(s);
    return {ok:true, changed:true, pending:true};
  }
  async function flush(context){
    const s = stateFor(identity(context));
    clearTimer(s);
    if (!current(s)) return {ok:false, pending:!!s.pending, reason:'inactive_context'};
    if (s.flight) return {ok:false, pending:true, reason:'save_in_progress'};
    if (!s.pending) return {ok:true, pending:false, skipped:true, reason:'no_pending_changes'};
    const job = s.pending;
    s.flight = job;
    notify(s, 'saving');
    let result;
    try {
      const response = await persist(JSON.parse(JSON.stringify(job.body)));
      if (!response || response.ok !== true || response.workspace_id !== job.context.workspace_id ||
          response.session_id !== job.context.session_id || typeof response.saved_at !== 'string' ||
          !response.saved_at.trim()) throw new Error('Unconfirmed or mismatched save acknowledgement');
      s.acknowledged = job.fingerprint;
      s.lastError = null;
      if (s.pending && s.pending.fingerprint === s.acknowledged) clean(s);
      result = {ok:true, saved:true, pending:!!s.pending, saved_at:response.saved_at};
    } catch (err) {
      s.lastError = String(err && err.message || err);
      result = {ok:false, pending:!!s.pending, reason:'save_failed', error:s.lastError};
    } finally {
      s.flight = null;
    }
    if (!result.ok) notify(s, 'error', result);
    else if (s.pending) { notify(s, 'dirty'); arm(s); }
    else notify(s, 'saved', result);
    // Failed data stays pending; explicit retry/backoff belongs to 12.7.
    return result;
  }
  function seedConfirmed(payload, receipt){
    const snap = snapshot(payload);
    if (!receipt || receipt.ok !== true || receipt.workspace_id !== snap.context.workspace_id ||
        receipt.session_id !== snap.context.session_id || typeof receipt.saved_at !== 'string' ||
        !receipt.saved_at.trim()) return false;
    const s = stateFor(snap.context);
    if (!current(s) || s.pending || s.flight) return false;
    s.acknowledged = snap.fingerprint; s.lastError = null;
    return true;
  }
  function suspend(context){
    const s = states.get(keyOf(identity(context)));
    if (s) clearTimer(s); // Never discard unsaved state on context suspension.
  }
  function inspect(context){
    const s = states.get(keyOf(identity(context)));
    return {pending:!!s?.pending, saving:!!s?.flight, scheduled:s?.timer != null,
      confirmed:s?.acknowledged != null, lastError:s?.lastError || null};
  }
  return Object.freeze({mark, flush, seedConfirmed, suspend, inspect});
}
// LC_PHASE12_CHANGE_DRIVEN_CORE_V2_END
// LC_PHASE12_TRANSPORT_BINDING_V2_BEGIN
// Explicit session binding; never infer ownership from an unscoped browser cache.
// No live instance is created by this declaration.
function lcCreateAutosaveTransportBindingV2({fetchImpl, readContext, capture, onStatus = () => {},
    permitsEmpty = () => false, now, schedule, cancel}) {
  if (typeof fetchImpl !== 'function' || typeof readContext !== 'function' || typeof capture !== 'function')
    throw new TypeError('Missing autosave adapters');
  let bound = null;

  // Revision state is private to this transport instance.
  // "new" is conditional creation only, never permission
  // to overwrite an existing saved session.

  let lcRevision = "new";
  let lcRevisionConflict = false;
  let lcBindingGeneration = 0;

  const lcValidRevision = value =>
    typeof value === "string" &&
    /^r1-[0-9a-f]{64}$/.test(value);

  function lcResetRevisionOwnership() {
    lcBindingGeneration++;
    lcRevision = "new";
    lcRevisionConflict = false;
  }
  const valid = v => typeof v === 'string' && /^[A-Za-z0-9_][A-Za-z0-9_-]*$/.test(v) &&
    !['default','null','undefined','autosave_fallback_session'].includes(v.toLowerCase());
  const same = (a,b) => !!a && !!b && a.workspace_id === b.workspace_id && a.session_id === b.session_id;
  const current = ctx => same(ctx,bound) && same(ctx,readContext());

  async function persist(payload) {

    if (!current(payload)) {
      throw new Error("Autosave context changed");
    }

    if (lcRevisionConflict) {
      throw new Error(
        "revision_conflict_requires_resolution"
      );
    }

    const generation = lcBindingGeneration;
    const expected = lcRevision;

    if (expected !== "new" &&
        !lcValidRevision(expected)) {

      throw new Error("revision_baseline_unavailable");
    }

    const request = {
      ...payload,
      expected_revision:expected
    };

    const res = await fetchImpl(
      "/api/workspace/autosave",
      {
        method:"POST",
        headers:{
          "Content-Type":"application/json"
        },
        body:JSON.stringify(request)
      }
    );

    if (
      generation !== lcBindingGeneration ||
      !current(payload)
    ) {
      throw new Error(
        "stale_revision_response_context"
      );
    }

    if (!res) {
      throw new Error("Autosave response unavailable");
    }

    if (res.status === 409) {

      // Never adopt the revision reported by a conflict.
      // The customer's working changes remain pending.

      lcRevisionConflict = true;

      throw new Error(
        "revision_conflict_requires_resolution"
      );
    }

    if (res.ok !== true) {
      throw new Error(
        "Autosave HTTP failure: " + res.status
      );
    }

    const receipt = await res.json();

    if (
      generation !== lcBindingGeneration ||
      !current(payload)
    ) {
      throw new Error(
        "stale_revision_response_context"
      );
    }

    if (
      !receipt ||
      receipt.ok !== true ||
      !same(receipt,payload) ||
      typeof receipt.saved_at !== "string" ||
      !receipt.saved_at.trim() ||
      !Number.isFinite(
        Date.parse(receipt.saved_at)
      ) ||
      receipt.previous_revision !== expected ||
      !lcValidRevision(receipt.revision) ||
      receipt.revision === expected
    ) {
      throw new Error(
        "Invalid autosave revision acknowledgement"
      );
    }

    // Only a fully validated acknowledgement advances
    // the confirmed revision.

    lcRevision = receipt.revision;

    return receipt;
  }

  const scheduler = lcCreateChangeDrivenAutosaveV2({
    persist,
    contextIsCurrent:current,

    onStatus(status,ctx,detail) {

      if (lcRevisionConflict) {

        onStatus(
          "conflict",
          ctx,
          {
            reason:"revision_conflict_requires_resolution",
            expected_revision:lcRevision,
            changes_retained:true
          }
        );

        return;
      }

      onStatus(status,ctx,detail);
    },

    now,
    schedule,
    cancel
  });
  function bind(ctx) {
    if (!ctx || !valid(ctx.workspace_id) || !valid(ctx.session_id) || !same(ctx,readContext()))
      return {ok:false,reason:'invalid_context'};
    if (same(bound,ctx)) return {ok:true};
    if (bound) {
      const state = scheduler.inspect(bound);
      if (state.pending || state.saving) return {ok:false,reason:'previous_session_unsaved'};
      scheduler.suspend(bound);
    }
    lcResetRevisionOwnership();
    bound = {workspace_id:ctx.workspace_id,session_id:ctx.session_id};
    return {ok:true};
  }
  function note(reason, compatibility = false) {
    if (!bound || !current(bound)) return {ok:false,reason:'inactive_context'};
    if (!['after_document_upload','after_article_edit','after_engine_run','after_accept_link',
      'after_reject_link','after_manual_link_change','after_document_selection','after_document_removal'].includes(reason) && !(compatibility === true && ['after_draft_import','after_sitemap_import'].includes(reason)))
      return {ok:false,reason:'unsupported_event'};
    try {
      const payload = capture(reason,{...bound});
      if (!same(payload,bound)) throw new Error('Snapshot identity mismatch');
      // Empty sessions require an explicit last-document removal contract.
      // Never convert missing/failed document acquisition into deletion.
      if (!Array.isArray(payload.documents) ||
          (!payload.documents.length && (reason !== 'after_document_removal' ||
            payload.active_document_id !== '' || permitsEmpty({...bound}, payload.documents, payload.active_document_id) !== true)))
        return {ok:false,reason:'empty_collection_not_qualified'};
      return scheduler.mark(payload);
    } catch(err) { return {ok:false,reason:'capture_failed',error:String(err.message||err)}; }
  }

  function seedConfirmed(payload, receipt) {

    if (
      !bound ||
      !current(bound) ||
      !same(payload,bound) ||
      !same(receipt,bound) ||
      !lcValidRevision(receipt?.revision) ||
      lcRevisionConflict ||
      lcRevision !== "new"
    ) {
      return false;
    }

    const accepted = scheduler.seedConfirmed(
      payload,
      receipt
    );

    if (accepted !== true) {
      return false;
    }

    // Revision ownership follows successful restoration
    // baseline confirmation, not merely a GET response.

    lcRevision = receipt.revision;

    return true;
  }

  function flush() { return bound ? scheduler.flush(bound) : Promise.resolve({ok:false,reason:'inactive_context'}); }
  function inspectBase() { return bound ? scheduler.inspect(bound) : {pending:false,saving:false,scheduled:false,confirmed:false}; }
  function inspect() {

    return {
      ...inspectBase(),
      revision:bound ? lcRevision : null,
      conflict:!!bound && lcRevisionConflict
    };
  }

  function unbind() {
    if (bound) {
      const state = scheduler.inspect(bound);
      if (state.pending || state.saving) return {ok:false,reason:'session_unsaved'};
      scheduler.suspend(bound);
    }
    lcResetRevisionOwnership();
    bound = null; return {ok:true};
  }
  return Object.freeze({bind,note,seedConfirmed,flush,inspect,unbind});
}
// LC_PHASE12_TRANSPORT_BINDING_V2_END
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
    if (!lcPhase12SameLifecycleV2(ctx, readContext())) {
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

    if (status === "conflict") {
      display("conflict", detail);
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

  if (result.pending === true || result.changed === true) {
    return "pending";
  }

  if (result.skipped === true || result.changed === false) {
    return "idle";
  }

  if (
    typeof result.saved_at === "string" &&
    result.saved_at.trim() &&
    Number.isFinite(Date.parse(result.saved_at))
  ) {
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
  adapter, ctx, readContext
) {
  function current() {
    return lcPhase12SameLifecycleV2(ctx, readContext());
  }

  if (!current()) {
    return {ok:false, reason:"logout_context_unavailable"};
  }

  if (
    !adapter ||
    typeof adapter.inspect !== "function" ||
    typeof adapter.flush !== "function" ||
    typeof adapter.unbind !== "function"
  ) {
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

    if (!released || released.ok !== true) {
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
  if (!workspaceId) {
    return lcPhase12CaptureBeforeLeaveV2();
  }

  const ctx = lcPhase12ReadLifecycleV2();

  if (!ctx || ctx.workspace_id !== workspaceId) {
    return {ok:false,reason:"logout_context_mismatch"};
  }

  const capture = lcPhase12CaptureBeforeLeaveV2();

  if (!capture || capture.ok !== true) {
    return capture;
  }

  const bridge = lcPhase12GetLiveBridgeV2();

  if (!bridge) {
    return {ok:false,reason:"logout_binding_unavailable"};
  }

  return lcPhase12PrepareLogoutV2(
    bridge,ctx,lcPhase12ReadLifecycleV2
  );
}

// LC_PHASE12_STATUS_LOGOUT_V2_END

const assert = require("node:assert/strict");

const A = {
  workspace_id:"ws_logout_fixture",
  session_id:"session_logout_fixture"
};

const B = {
  workspace_id:A.workspace_id,
  session_id:"session_other_fixture"
};

const results = [];

async function check(name, fn) {
  try {
    await fn();
    results.push({name,status:"PASS"});
    console.log("[PASS]",name);
  } catch(error) {
    results.push({
      name,status:"FAIL",
      error:String(error.stack || error)
    });
    console.log("[FAIL]",name,error.message);
  }
}

function fixture() {
  let context = A;
  let value = "Original article";
  let revision = "new";
  let serial = 0;
  let mode = "success";
  let release = null;
  let timerId = 0;

  const requests = [];
  const statuses = [];
  const timers = new Map();

  function capture(reason,ctx) {
    return {
      ...ctx,
      domain:"https://example.com",
      title:"Logout fixture",
      active_document_id:"doc_1",
      documents:[{
        document_id:"doc_1",
        doc_id:"doc_1",
        docId:"doc_1",
        title:"Article",
        filename:"article.html",
        ext:".html",
        html:"<p>"+value+"</p>",
        text:value,
        metadata:{},
        code:"DOC1"
      }],
      imported_urls:[],
      draft_topics:[],
      decisions:[],
      engine_state:{
        reason,
        last_engine_run:null,
        accepted_links:[],
        rejected_links:[],
        manual_links:[]
      }
    };
  }

  async function fetchImpl(url,options) {
    assert.equal(options.method,"POST");

    const body = JSON.parse(options.body);
    requests.push(body);

    assert.equal(body.expected_revision,revision);

    if(mode === "failure") {
      return {
        ok:false,
        status:503,
        json:async()=>({
          detail:{code:"session_recovery_incomplete"}
        })
      };
    }

    if(mode === "hold") {
      await new Promise(resolve=>{release=resolve;});
    }

    const next = "r1-"+(++serial).toString(16).padStart(64,"0");

    const receipt = {
      ok:true,
      workspace_id:body.workspace_id,
      session_id:body.session_id,
      saved_at:new Date().toISOString(),
      previous_revision:revision,
      revision:next
    };

    if(mode === "foreign") {
      receipt.session_id = B.session_id;
      return {ok:true,status:200,json:async()=>receipt};
    }

    revision = next;

    return {ok:true,status:200,json:async()=>receipt};
  }

  const adapter = lcCreateAutosaveTransportBindingV2({
    fetchImpl,
    readContext:()=>context,
    capture,
    now:()=>0,
    schedule(fn,ms) {
      const id=++timerId;
      timers.set(id,{fn,ms});
      return id;
    },
    cancel(id){timers.delete(id);},
    onStatus(status){statuses.push(status);}
  });

  assert.equal(adapter.bind(A).ok,true);

  return {
    adapter,requests,statuses,timers,

    edit(text) {
      value=text;
      return adapter.note("after_article_edit");
    },

    setMode(next){mode=next;},
    setContext(next){context=next;},

    release(){
      assert.equal(typeof release,"function");
      release();
    },

    logout(){
      return lcPhase12PrepareLogoutV2(
        adapter,A,()=>context
      );
    },

    async seed(){
      assert.equal(
        adapter.note("after_article_edit").ok,true
      );
      assert.equal((await adapter.flush()).ok,true);
      assert.equal(adapter.inspect().confirmed,true);
      assert.equal(adapter.inspect().pending,false);
    }
  };
}

(async()=>{

  await check("L01 Clean logout sends no extra save",async()=>{
    const f=fixture();
    await f.seed();
    const before=f.requests.length;
    const out=await f.logout();
    assert.equal(out.ok,true);
    assert.equal(f.requests.length,before);
  });

  await check("L02 Dirty logout flushes latest article",async()=>{
    const f=fixture();
    await f.seed();
    f.edit("Pending logout article");
    const before=f.requests.length;
    const out=await f.logout();
    assert.equal(out.ok,true);
    assert.equal(f.requests.length,before+1);
    assert.equal(
      f.requests.at(-1).documents[0].text,
      "Pending logout article"
    );
  });

  await check("L03 Failed save blocks logout and retains changes",async()=>{
    const f=fixture();
    await f.seed();
    f.edit("Must survive");
    f.setMode("failure");
    assert.equal((await f.logout()).ok,false);
    assert.equal(f.adapter.inspect().pending,true);
    assert.equal(f.adapter.unbind().ok,false);
  });

  await check("L04 Failed logout can safely retry",async()=>{
    const f=fixture();
    await f.seed();
    f.edit("Retry article");
    f.setMode("failure");
    assert.equal((await f.logout()).ok,false);
    f.setMode("success");
    assert.equal((await f.logout()).ok,true);
    assert.equal(
      f.requests.at(-1).documents[0].text,
      "Retry article"
    );
  });

  await check("L05 In-flight save prevents premature logout",async()=>{
    const f=fixture();
    await f.seed();
    f.edit("Saving article");
    f.setMode("hold");
    const pending=f.adapter.flush();
    assert.equal(f.adapter.inspect().saving,true);
    assert.equal((await f.logout()).ok,false);
    f.release();
    assert.equal((await pending).ok,true);
  });

  await check("L06 Foreign acknowledgement blocks logout",async()=>{
    const f=fixture();
    await f.seed();
    f.edit("Protected article");
    f.setMode("foreign");
    assert.equal((await f.logout()).ok,false);
    assert.equal(f.adapter.inspect().pending,true);
  });

  await check("L07 Foreign lifecycle cannot flush or release",async()=>{
    const f=fixture();
    await f.seed();
    f.edit("Session A article");
    const before=f.requests.length;
    f.setContext(B);
    assert.equal((await f.logout()).ok,false);
    assert.equal(f.requests.length,before);
    assert.equal(f.adapter.inspect().pending,true);
  });

  await check("L08 Explicit flush persists pending changes immediately",async()=>{
    const f=fixture();
    await f.seed();
    f.edit("Explicitly saved article");
    const before=f.requests.length;
    assert.equal((await f.adapter.flush()).ok,true);
    assert.equal(f.requests.length,before+1);
    assert.equal(f.adapter.inspect().pending,false);
    assert.equal(
      f.requests.at(-1).documents[0].text,
      "Explicitly saved article"
    );
  });

  await check("L09 Repeated clean flush creates no duplicate save",async()=>{
    const f=fixture();
    await f.seed();
    const before=f.requests.length;
    assert.equal((await f.adapter.flush()).ok,true);
    assert.equal((await f.adapter.flush()).ok,true);
    assert.equal(f.requests.length,before);
  });

  await check("L10 Failed explicit flush remains recoverable",async()=>{
    const f=fixture();
    await f.seed();
    f.edit("Unsaved explicit edit");
    f.setMode("failure");
    assert.equal((await f.adapter.flush()).ok,false);
    assert.equal(f.adapter.inspect().pending,true);
    f.setMode("success");
    assert.equal((await f.adapter.flush()).ok,true);
    assert.equal(f.adapter.inspect().pending,false);
  });

  await check("L11 Newer edit survives older save acknowledgement",async()=>{
    const f=fixture();
    await f.seed();
    f.edit("Earlier edit");
    f.setMode("hold");
    const pending=f.adapter.flush();
    f.edit("Latest edit");
    f.release();
    assert.equal((await pending).ok,true);
    assert.equal(f.adapter.inspect().pending,true);
    f.setMode("success");
    assert.equal((await f.adapter.flush()).ok,true);
    assert.equal(f.adapter.inspect().pending,false);
    assert.equal(
      f.requests.at(-1).documents[0].text,
      "Latest edit"
    );
  });

  await check("L12 Manual flush and logout share one save state",async()=>{
    const f=fixture();
    await f.seed();
    f.edit("Final confirmed edit");
    assert.equal((await f.adapter.flush()).ok,true);
    const before=f.requests.length;
    assert.equal((await f.logout()).ok,true);
    assert.equal(f.requests.length,before);
  });

  console.log("RESULT_JSON:"+JSON.stringify(results));

})().catch(error=>{
  console.error(error);
  process.exitCode=1;
});
