const fs=require('fs'),vm=require('vm'),assert=require('assert');
const s=fs.readFileSync(process.argv[2],'utf8').replace(/\r\n/g,'\n');
const a=s.indexOf('function lcPhase12LinkContextD(){'),b=s.indexOf('// DOM ready wrapper',a);
assert(a>=0&&b>a);
const scope={
 window:{LC_ACTIVE_DOC_ID:"doc_1",LC_ACCEPTED_LINKS:[],LC_REJECTED_LINKS:[],LC_LINK_DECISIONS:[],LC_MANUAL_LINKS:[]},
 docs:[{doc_id:"doc_1"}],currentIndex:0,viewerEl:{contains:m=>m===attached},norm:s=>String(s||"").trim().toLowerCase().replace(/\s+/g," "),
 lcPhase12ReadLifecycleV2:()=>current,lcPhase12RuntimeV2:()=>rt,lcPhase12GetLiveBridgeV2:()=>({inspect:()=>bridge}),
 lcPhase12StartupRecoveryV1:()=>null,lcPhase12DurableReviewStateV1:()=>review,
 lcPhase12SameLifecycleV2:(a,b)=>a.workspace_id===b.workspace_id&&a.session_id===b.session_id,
 lcPhase12CommitWorkingLinkV2:reason=>{commits.push([reason,JSON.parse(JSON.stringify(scope.window.LC_LINK_DECISIONS))]);return true;},
 rebuildRejectionsPanel:()=>{},rejectedKey:(t,p)=>t+":"+String(p).toLowerCase()
};
let current={workspace_id:"ws_a",session_id:"session_1"},rt={},bridge={confirmed:true},review=null,attached={},commits=[],events=[];
scope.window.LC_registerLinkFeedback=(action,data)=>{events.push(data);return new Promise(()=>{});};
vm.createContext(scope);vm.runInContext(s.slice(a,b),scope);
const check=(name,fn)=>{fn();console.log("[PASS] "+name)};
const token=scope.lcPhase12LinkContextD(),link={phrase:"P",topicId:"T",url:"https://example.com/t",title:"T",kind:"internal"};
check("Canonical accept and exact feedback occur after synchronous captured decision",()=>{
 assert(scope.lcPhase12RecordLinkD(token,"LINK_SUGGESTION_ACCEPTED",link,true));assert.equal(commits[0][1].length,1);
 assert.equal(scope.window.LC_MANUAL_LINKS.length,1);assert.equal(events.length,1);
});
check("Duplicate same-document feedback suppressed",()=>{
 assert(scope.lcPhase12RecordLinkD(token,"LINK_SUGGESTION_ACCEPTED",link,true));assert.equal(events.length,1);
});
check("Detached mark and foreign token rejected",()=>{
 assert(!scope.lcPhase12LinkContextMatchesD(token,{}));current={workspace_id:"ws_b",session_id:"session_1"};
 assert(!scope.lcPhase12RecordLinkD(token,"LINK_SUGGESTION_REJECTED",link));assert.equal(events.length,1);
});
check("Recovery review and pending transition block canonical action",()=>{
 review={ready:true};assert.equal(scope.lcPhase12LinkContextD(),null);review=null;rt.operation="switch";assert.equal(scope.lcPhase12LinkContextD(),null);rt.operation=null;
});
check("Restored document-scoped rejection rows do not include another document",()=>{
 scope.window.LC_REJECTED_LINKS=[{document_id:"doc_1",phrase:"P",kind:"internal"},{document_id:"doc_2",phrase:"Q",kind:"internal"}];
 assert.deepEqual([...scope.lcPhase12RejectionsD()],["internal:p"]);
 assert(scope.lcPhase12RestoreRejectionD(null));assert.equal(scope.window.LC_REJECTED_LINKS.length,1);
});

// Regression: exact source had a function declaration with no invocation.
// Check the caller boundary and execute the candidate initializer on its actual callback interfaces.
const initA=s.indexOf("function bootLinkPanelsD() {"),initB=s.indexOf("// =====================================================",initA);
assert(initA>=0 && initB>initA);
const bootA=s.indexOf("async function boot() {"),bootB=s.indexOf("function bootLinkPanelsD() {");
assert(bootA>=0 && bootB>bootA);
assert.equal((s.match(/\bbootLinkPanelsD\s*\(/g)||[]).length,2);
assert(s.slice(bootA,bootB).includes("  bootLinkPanelsD();"));
assert(!/\bbootExtras\s*\(/.test(s));
let wired=[],rejections,linked;
Object.assign(scope,{
 initRejectionsUI:opts=>{wired.push("rejections");rejections=opts;},
 initLinkedPhrasesUI:opts=>{wired.push("linked");linked=opts;},
 initLinkResolutionPanel:()=>{wired.push("resolution");},
 rebuildRejectionsPanel:()=>wired.push("rejections-paint"),
 rebuildLinkedPhrasesList:()=>wired.push("linked-paint"),
 LR_rebuild:()=>{},
 LINKED_SET:new Set(),LINKED_MAP:new Map(),APPLIED_LINKS:[],console
});
vm.runInContext(s.slice(initA,initB),scope);
scope.bootLinkPanelsD();
assert.deepEqual(wired,["rejections","linked","resolution","rejections-paint","linked-paint"]);
assert.equal(rejections.readScoped,scope.lcPhase12RejectionsD);
assert.equal(rejections.changeScoped,scope.lcPhase12RestoreRejectionD);
assert.equal(typeof linked.onUndoPhrase,"function");
assert.equal(typeof linked.onChange,"function");
console.log("[PASS] Real Editor startup connects all three link panels and scoped callbacks; no import request");
