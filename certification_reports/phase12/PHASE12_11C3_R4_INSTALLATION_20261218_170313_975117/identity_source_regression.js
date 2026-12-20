const assert=require("node:assert/strict");
function lcPhase12RecoveryContextV2(w, storage) {
  const valid = x => typeof x === 'string' && /^[A-Za-z0-9_][A-Za-z0-9_-]*$/.test(x) && !['default','null','undefined','autosave_fallback_session'].includes(x);
  const ids = [w.LINKCRAFTOR_WORKSPACE_ID, w.LC_WORKSPACE_ID, w.CURRENT_WORKSPACE_ID, storage.getItem('lc_workspace_id'), storage.getItem('workspace_id')].filter(Boolean);
  const ws = ids[0];
  if (!valid(ws) || ids.some(x=>x!==ws)) return null;
  const stored = storage.getItem('lc_active_session_id_'+ws);
  const sid = w.LC_ACTIVE_SESSION_ID || stored;
  if (!valid(sid) || !stored || stored!==sid) return null;
  return {workspace_id:ws,session_id:sid};
}
function scenario(block,legacy,workspaceId,sessionId,connect=false){
 const map=new Map([["lc_workspace_id","ws_A"],["lc_active_session_id_ws_A","session_B"],["protected_checkpoint","retain"]]);
 if(legacy!==null)map.set("workspace_id",legacy);
 const localStorage={getItem:k=>map.get(k)??null,setItem:(k,v)=>map.set(k,String(v))};
 const w={LINKCRAFTOR_WORKSPACE_ID:workspaceId,LC_WORKSPACE_ID:workspaceId,CURRENT_WORKSPACE_ID:workspaceId,LC_ACTIVE_SESSION_ID:sessionId};
 Function("localStorage","workspaceId","sessionId",block)(localStorage,workspaceId,sessionId);
 if(connect)localStorage.setItem("lc_active_session_id_"+workspaceId,sessionId);
 return {ctx:lcPhase12RecoveryContextV2(w,localStorage),map,w,localStorage};
}

const oldRestore="try { localStorage.setItem(\"lc_workspace_id\", workspaceId); localStorage.setItem(\"lc_active_session_id_\" + workspaceId, sessionId); } catch {}";
const newRestore="try { localStorage.setItem(\"lc_workspace_id\", workspaceId); localStorage.setItem(\"workspace_id\", workspaceId); localStorage.setItem(\"lc_active_session_id_\" + workspaceId, sessionId); } catch {}";
const oldConnect="        localStorage.setItem(\"lc_workspace_id\", workspaceId);\r\n";
const newConnect="        localStorage.setItem(\"lc_workspace_id\", workspaceId);\r\n        localStorage.setItem(\"workspace_id\", workspaceId);\r\n";

assert.equal(scenario(oldRestore,"ws_A","ws_C","session_C").ctx,null);
console.log("[PASS] Original cross-workspace legacy alias mismatch reproduced");
assert.deepEqual(scenario(newRestore,"ws_A","ws_C","session_C").ctx,{workspace_id:"ws_C",session_id:"session_C"});
console.log("[PASS] Corrected canonical restore synchronizes identity");
assert.deepEqual(scenario(newRestore,null,"ws_C","session_C").ctx,{workspace_id:"ws_C",session_id:"session_C"});
console.log("[PASS] Missing legacy key remains supported");
assert.deepEqual(scenario(newRestore,"ws_A","ws_A","session_B").ctx,{workspace_id:"ws_A",session_id:"session_B"});
console.log("[PASS] Same-workspace session transition preserved");
assert.equal(scenario(oldConnect,"ws_A","ws_C","session_C",true).ctx,null);
assert.deepEqual(scenario(newConnect,"ws_A","ws_C","session_C",true).ctx,{workspace_id:"ws_C",session_id:"session_C"});
console.log("[PASS] Verified Connect Domain identity boundary synchronized");
const f=scenario(newRestore,"ws_A","ws_C","session_C");
assert.equal(f.map.get("lc_active_session_id_ws_A"),"session_B");
assert.equal(f.map.get("protected_checkpoint"),"retain");
f.map.set("workspace_id","ws_foreign");
assert.equal(lcPhase12RecoveryContextV2(f.w,f.localStorage),null);
console.log("[PASS] Prior session cache retained and strict mismatch protection unchanged");
