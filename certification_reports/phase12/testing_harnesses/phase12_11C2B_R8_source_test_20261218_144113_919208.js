const fs=require('fs');
const vm=require('vm');
const assert=require('assert/strict');
function setup(path, options={}){
 const code=fs.readFileSync(path,'utf8');
 const a=code.indexOf('async function lcPhase12ReleaseStartupRecoveryV1(');
 const b=code.indexOf('// LC_PHASE12_STARTUP_REVISION_RECOVERY_V1_END',a);
 const guard=code.lastIndexOf('function lcPhase12AssertStartupCacheUnchangedV1(',a);
 assert(a>=0&&b>a);
 const target={workspace_id:'ws_test',session_id:'s1'};
 const snapshot={documents:[{document_id:'d',text:'original'}],active_document_id:'d'};
 const staged={docs:snapshot.documents,currentIndex:0};
 const raw=JSON.stringify(staged);
 const recovery={context:target,raw,loading:false,dirty:false};
 let stored=options.changed?'changed':raw;
 let unbinds=0,writes=0,handoffs=0;
 const ctx={
   LC_PHASE12_STARTUP_RECOVERY_V1:recovery, 
   lcPhase12StartupRecoveryV1:()=>ctx.LC_PHASE12_STARTUP_RECOVERY_V1,
   lcPhase12SameLifecycleV2:(a,b)=>a.workspace_id===b.workspace_id&&a.session_id===b.session_id,
   lcPhase12RecoveryPreflightV1:()=>true,
   lcPhase12RecoveryKeyV2:()=> 'key',
   localStorage:{getItem:()=>{if(options.storageError)throw Error('storage denied');return stored;}},
   window:null,
   lcPhase12RecoveryDocumentViewV1:()=>snapshot,
   lcPhase12ValidateRecoveryV2:()=>true,
   lcPhase12RecoveryEqualV1:(a,b)=>!options.divergent,
   lcPhase12DurableStartupHandoffV1:async()=>{
     handoffs++;
     if(options.changedDuringAwait)stored='changed-during-await';
     return true;
   },
   lcPhase12GetLiveBridgeV2:()=>({
     unbind:()=>{unbinds++;return {ok:true}},
     inspect:()=>({confirmed:true,pending:false,conflict:false,revision:'r1-'+'a'.repeat(64)})
   }),
   lcSetAutosaveStatus:()=>{},
   saveState:()=>{writes++;return true}
 };
 ctx.window=ctx;
 ctx.LC_getDocsSnapshot=()=>snapshot.documents;
 ctx.LC_getCurrentDocIndex=()=>0;
 vm.createContext(ctx);
 vm.runInContext(code.slice(guard>=0?guard:a,b),ctx);
 return {ctx,target,baseline:{payload:snapshot},recovery,status:()=>({unbinds,writes,handoffs,stored})};
}
(async()=>{
 const [oldPath,newPath]=process.argv.slice(2);
 let f=setup(oldPath,{changed:true});
 assert.equal((await f.ctx.lcPhase12ReleaseStartupRecoveryV1(f.target,f.baseline)).ok,true);
 assert.equal(f.status().unbinds,1);
 console.log('[PASS] Original matching-native cache-change bypass reproduced');
 f=setup(newPath,{changed:true});
 await assert.rejects(f.ctx.lcPhase12ReleaseStartupRecoveryV1(f.target,f.baseline),/Local recovery differs/);
 assert.equal(f.status().unbinds,0);
 assert.equal(f.status().stored,'changed');
 console.log('[PASS] Matching-native cache change rejected without unbind');
 f=setup(newPath);
 assert.equal((await f.ctx.lcPhase12ReleaseStartupRecoveryV1(f.target,f.baseline)).ok,true);
 assert.equal(f.status().unbinds,1);
 assert.equal(f.ctx.lcPhase12FinishStartupRecoveryV1(),true);
 assert.equal(f.status().writes,1);
 console.log('[PASS] Matching-native unchanged recovery remains available');
 f=setup(newPath,{divergent:true});
 assert.equal((await f.ctx.lcPhase12ReleaseStartupRecoveryV1(f.target,f.baseline)).ok,true);
 assert.equal(f.status().handoffs,1);
 console.log('[PASS] Verified divergent durable handoff preserved');
 f=setup(newPath,{divergent:true,changedDuringAwait:true});
 await assert.rejects(f.ctx.lcPhase12ReleaseStartupRecoveryV1(f.target,f.baseline),/Local recovery differs/);
 assert.equal(f.status().unbinds,0);
 console.log('[PASS] Cache mutation during asynchronous handoff rejected');
 f=setup(newPath,{storageError:true});
 await assert.rejects(f.ctx.lcPhase12ReleaseStartupRecoveryV1(f.target,f.baseline),/Local recovery differs/);
 assert.equal(f.status().unbinds,0);
 console.log('[PASS] Cache read failure fails closed');
 f=setup(newPath,{changed:true});
 assert.equal(f.ctx.lcPhase12FinishStartupRecoveryV1(),false);
 assert.equal(f.status().writes,0);
 assert.equal(f.ctx.LC_PHASE12_STARTUP_RECOVERY_V1,f.recovery);
 console.log('[PASS] Late cache mutation cannot be overwritten by finish');
})().catch(error=>{console.error(error);process.exitCode=1;});
