"""LinkCraftor 12.11C4 -- exact-source candidate qualification and protected installation.

Run from the LinkCraftor main folder with its Python virtual environment.
No customer data, backend source, or production activation is modified.
Only the isolated full Edge/native gate can authorize the frontend installation.
"""
from pathlib import Path
from datetime import datetime, timezone
import base64,hashlib,json,os,sys,zlib,subprocess,traceback

OLD_FRONT = 'd898ef2be36ba45a8dd7788af983db30a55c781977c8f6e722241685e7072215'
NEW_FRONT = 'fe8e2af9e67480722b5ff92b1e9d5cb7e3129430eda6d21a42e9cfbbd1cb29db'
FRONT_REL = 'frontend/public/assets/js/app.js'
GATE_REL = 'certification_reports/phase12/PHASE12_11C3_R4_FINAL_QUALIFICATION_20261218_170313_975117.json'
PINS = {'certification_reports/phase12/PHASE12_11C3_R4_FINAL_QUALIFICATION_20261218_170313_975117.json': '3cf7687834d404724bc6c2e3b0db25d5fdc21ac7a333e452fa23a0f56be4e412', 'certification_reports/phase12/PHASE12_11C3_R4_INSTALLATION_20261218_170313_975117/installation_journal.json': '14ee75111a37eaeb7442ce0412568e43d95a4080b36fee9e02141c6af5db84de', 'certification_reports/phase12/PHASE12_11C3_R3_INSTALLATION_20261218_161022_703733/legacy.json': '1aaf1eac1d1e175b529b41d1f52539da550cf591e3261289309c1f3d3455b3d6', 'certification_reports/phase12/PHASE12_11C3_R4_INSTALLATION_20261218_170313_975117/no_legacy.json': 'b9f4dbf229b69bc4aaa4616c82bde89dffd1606c21ce0e863cb8bd65717451be', 'frontend/public/assets/js/app.js': 'd898ef2be36ba45a8dd7788af983db30a55c781977c8f6e722241685e7072215', 'backend/server/routes/workspace_autosave.py': '1812678a4c9449ea118a0a9018161d4c6e541bd36ea562a4c418c7904bb78630', 'frontend/public/index.html': 'e4fcd4e62cd514d4f4a39def38882835d6038fd141f459e15eb4023735359270', 'frontend/public/assets/js/sidebar/docinfo.js': 'afeb5ed04fc6fb25c952679d8c5b25320335974be3cd860b8af5c8e73c1cbc19', 'backend/server/stores/workspace_session_store.py': '6e565dc5774916b5d28cdbca91bead0d0a3490fe47cf8e25e0b1abb7793c07e7'}
PROTECTED = {'backend/server/routes/files.py': 'ded543bfe049714de5b801250331135db583a4aadc00802c4b14ec6327dabd20', 'backend/server/stores/workspace_session_store.py': '6e565dc5774916b5d28cdbca91bead0d0a3490fe47cf8e25e0b1abb7793c07e7', 'frontend/public/assets/js/features/il-modal.js': 'eece24760a8d82ca5dd2fdc09abcbd2f5998d13807dfe21a1a3c752aec08ec69', 'frontend/public/assets/js/ui/rejections.js': '5579b79edcb1dc2fa98c6a1a8ad8bda904eb3e618181475ef23fbfab2cee6cef', 'frontend/public/assets/js/app/api.js': '2762b5783c3aae1c41a2d74da0646216db0b1bf5135b835fdba6bf23af563eb2', 'frontend/public/index.html': 'e4fcd4e62cd514d4f4a39def38882835d6038fd141f459e15eb4023735359270', 'backend/server/pipelines/connect_domain/four_pipeline_activation_coordinator.py': '7f1fc58d1e7f64408b1fefb0d2b0bbfe9a001f7cef6bcffb30c0e5bae161d418', 'backend/server/routes/workspace_autosave.py': '1812678a4c9449ea118a0a9018161d4c6e541bd36ea562a4c418c7904bb78630', 'frontend/public/assets/js/app.js': 'd898ef2be36ba45a8dd7788af983db30a55c781977c8f6e722241685e7072215', 'frontend/public/assets/js/sidebar/docinfo.js': 'afeb5ed04fc6fb25c952679d8c5b25320335974be3cd860b8af5c8e73c1cbc19'}
CHECK_NAMES = ['C4-01 Native baseline, scoped recovery and read-only boundary', 'C4-02 Cancelled explicit resolution makes no native write', 'C4-03 Selected checkpoint stays protected until exact native acknowledgement', 'C4-04 Recovered Editor accepts real edit and normal autosave resumes', 'C4-05 Identical recovered content does not write or infer acknowledgement', 'C4-06 Changed selected generation cannot be committed', 'C4-07 Divergent review has no overwrite authority; exact JSON copy and native return', 'C4-08 Native revision changed before explicit resolution blocks write and returns latest', 'C4-09 Native CAS race rejects a write after the fresh revision check', 'C4-10 Failed response retains checkpoint and disables blind retry', 'C4-11 Newer generation arriving before retirement remains intact', 'C4-12 Explicit intentional empty recovery preserves canonical deletion authority']
DISK_NAMES = ['Fictional native writes confined to selected sessions', 'Exact native revision receipts and race rejection', 'Independent writer evidence and untouched session preserved', 'Final browser snapshots equal actual native disk reads', 'No native original-preview requests or unintended browser errors']
BOOTSTRAP = '\n<script>\n(()=>{\n  const nativeFetch=window.fetch.bind(window);\n\n  window.LINKCRAFTOR_API_BASE=location.origin;\n\n  const T=window.__LC_INTEGRITY_GATE={\n    requests:[],\n    alerts:[],\n    errors:[],\n    previewGate:null,\n    nativePreview:false,\n    previewRequests:[]\n  };\n\n  // Harness-only telemetry; never grants lifecycle or write authority.\n  T.boot=(stage,detail="")=>{\n    try {\n      void nativeFetch("/__gate",{\n        method:"POST",headers:{"Content-Type":"application/json"},\n        body:JSON.stringify({type:"boot",stage,detail:String(detail).slice(0,2000),\n          readyState:document.readyState})\n      }).catch(e=>console.warn("LC boot report failed",String(e)));\n    }catch(e){console.warn("LC boot report failed",String(e));}\n  };\n  T.boot("bootstrap_enter",location.origin);\n  document.addEventListener("DOMContentLoaded",()=>T.boot("dom_content_loaded"));\n  window.addEventListener("load",()=>T.boot("window_load"));\n  window.addEventListener("error",e=>{\n    const target=e.target;\n    T.boot("browser_error",e.error?.stack || e.message || target?.src || target?.href || "resource load error");\n  },true);\n  window.addEventListener("unhandledrejection",e=>T.boot("browser_rejection",e.reason?.stack || e.reason));\n  window.alert=value=>T.alerts.push(String(value));\n  window.confirm=()=>true;\n\n  window.addEventListener("error",e=>{\n    if(e.error){\n      T.errors.push(String(e.error.stack||e.error));\n    }\n  });\n\n  window.addEventListener("unhandledrejection",e=>{\n    T.errors.push(String(e.reason?.stack||e.reason));\n  });\n\n  const respond=(data,status=200)=>new Response(\n    JSON.stringify(data),\n    {\n      status,\n      headers:{"Content-Type":"application/json"}\n    }\n  );\n\n  T.read=async ctx=>{\n\n    const response=await nativeFetch(\n      "/api/workspace/saved-session?"+\n      new URLSearchParams(ctx)\n    );\n\n    if(!response.ok){\n      throw Error("Native read HTTP "+response.status);\n    }\n\n    return response.json();\n  };\n\n  // Test-only independent native writer; never used by application autosave.\n  T.externalAdvance=async(ctx,expectedRevision)=>{\n    const response=await nativeFetch("/__c3_native",{\n      method:"POST",headers:{"Content-Type":"application/json"},\n      body:JSON.stringify({...ctx,expected_revision:expectedRevision})\n    });\n    return {status:response.status,body:await response.json()};\n  };\n\n  T.report=async body=>{\n\n    const response=await nativeFetch("/__gate",{\n      method:"POST",\n      headers:{"Content-Type":"application/json"},\n      body:JSON.stringify(body)\n    });\n\n    if(!response.ok){\n      throw Error("Gate reporting failed");\n    }\n  };\n\n  window.fetch=async(input,options={})=>{\n\n    const url=new URL(\n      typeof input==="string"?input:input.url,\n      location.origin\n    );\n\n    const path=url.pathname;\n\n    if(path==="/api/workspace/autosave"){\n\n      const record={\n        payload:JSON.parse(options.body),\n        status:null\n      };\n\n      T.requests.push(record);\n\n      const forwarded={...options,headers:new Headers(options.headers||{})};\n      forwarded.headers.set("X-LC-C2B-Test-Phase",\n        window.__LC_C2B_CRASH_EVIDENCE ? "restart" : "first");\n      const response=await nativeFetch(path,forwarded);\n      record.status=response.status;\n\n      return response;\n    }\n\n    if(path==="/api/workspace/saved-session"){\n\n      return nativeFetch(path+url.search,options);\n    }\n\n    if(path==="/api/files/preview"){\n      T.previewRequests.push(path+url.search);\n\n\n      if(T.nativePreview){\n\n        return nativeFetch(\n          path+url.search,options\n        );\n      }\n\n      const id=url.searchParams.get("doc_id");\n\n      const current=window.LC_getDocsSnapshot?.()\n        ?.find(d=>(d.doc_id||d.docId||d.document_id)===id);\n\n      if(!current){\n        return respond({ok:false},404);\n      }\n\n      const doc=JSON.parse(JSON.stringify(current));\n\n      const held=T.previewGate;\n\n      if(held && !held.entered){\n\n        held.entered=true;\n\n        await held.promise;\n\n        held.delivered=true;\n      }\n\n      return respond({\n        ...doc,\n        doc:{...doc},\n        ok:true\n      });\n    }\n\n    if(path.startsWith("/api/")){\n\n      const workspace_id=\n        url.searchParams.get("workspace_id")||\n        window.LC_WORKSPACE_ID||"";\n\n      return respond({\n        ok:true,\n        workspace_id,\n        status:"connected",\n        connected:true,\n        count:0,\n        total:0,\n        items:[],\n        rows:[],\n        urls:[],\n        files:[],\n        documents:[],\n        imported_urls:[],\n        draft_topics:[],\n        decisions:[],\n        state:{\n          workspace_id,\n          last_reload_at:null\n        },\n        result:{\n          ok:true,\n          workspace_id,\n          processed:0,\n          failed:0,\n          remaining:0\n        }\n      });\n    }\n\n    if(url.origin!==location.origin){\n      return respond({ok:false},403);\n    }\n\n    return nativeFetch(input,options);\n  };\n})();\n</script>\n'
SUITE = ';(async()=>{\nconst T=window.__LC_INTEGRITY_GATE;\nT.boot("suite_enter");\nconst checks=[], diagnostics={};\nconst eq=lcPhase12DurableEqualV1;\nconst copy=lcPhase12DurableCopyV1;\nconst ctx=()=>lcPhase12ReadLifecycleV2();\nconst bridge=()=>lcPhase12GetLiveBridgeV2();\nconst state=()=>bridge()?.inspect();\nconst store=lcPhase12DurableStoreV1();\nconst same=lcPhase12SameLifecycleV2;\nconst delay=ms=>new Promise(r=>setTimeout(r,ms));\nfunction require(x,msg){if(!x)throw Error(msg);}\nasync function until(fn,timeout=10000){\n  const end=Date.now()+timeout;\n  while(Date.now()<end){if(await fn())return;await delay(50);}\n  throw Error("Timed out waiting for protected operation");\n}\nasync function check(name,fn){\n  try{\n    await fn();checks.push({name,status:"PASS"});\n    await T.report({type:"check",name,status:"PASS"});\n  }catch(e){\n    const item={name,status:"FAIL",error:String(e.stack||e)};\n    checks.push(item);await T.report({type:"check",...item});throw e;\n  }\n}\nfunction button(id){const b=document.getElementById(id);require(b,"Missing button "+id);return b;}\nconst pick=writer=>Array.from(document.querySelectorAll("[data-recovery-writer]")).find(x=>x.dataset.recoveryWriter===writer);\nasync function restore(target){\n  await window.LC_openWorkspaceFileInEditor(target.workspace_id,target.session_id);\n  require(same(ctx(),target)&&state()?.confirmed===true&&!state().pending&&!state().conflict,\n    "Native restore failed: "+JSON.stringify({ctx:ctx(),target,state:state(),alerts:T.alerts}));\n  return T.read(target);\n}\nasync function quiet(){await until(()=>!lcPhase12RuntimeV2().operation);}\nasync function checkpoint(target,label,{writer=crypto.randomUUID(),sequence=1,base=null,empty=false,identical=false}={}){\n  require(same(ctx(),target),"Fixture source identity");\n  const payload=lcPhase12CaptureSessionV2("restore_baseline",ctx());\n  payload.engine_state.reason=empty?"after_document_removal":"after_article_edit";\n  if(empty){payload.documents=[];payload.active_document_id="";}\n  else if(!identical){\n    payload.documents[0].text=label;\n    payload.documents[0].html=\'<div class="doc-root"><p>\'+label+\'</p></div>\';\n  }\n  const record={version:1,kind:"checkpoint",...target,writer_id:writer,sequence,\n    base_revision:base||state().revision,cache_key:lcPhase12RecoveryKeyV2(target),\n    raw:JSON.stringify({version:2,...target,docs:payload.documents,\n      currentIndex:empty?-1:payload.documents.findIndex(d=>d.document_id===payload.active_document_id)}),payload};\n  require((await store.put(record)).completed===true,"Strict fixture commit unavailable");\n  await lcPhase12DurableReviewOfferV1(target);return record;\n}\nasync function open(record){\n  require(pick(record.writer_id),"Scoped checkpoint button unavailable");\n  pick(record.writer_id).click();\n  await until(()=>lcPhase12DurableReviewStateV1()?.ready===true&&!lcPhase12RuntimeV2().operation);\n  require(eq(lcPhase12DurableReviewStateV1().record,record),"Selected recovery changed");\n  return lcPhase12DurableReviewStateV1();\n}\nasync function resolve(){\n  button("lcDurableRecoveryResolve").click();await quiet();\n}\nasync function back(target){\n  button("lcDurableRecoveryReturn").click();await quiet();\n  require(!lcPhase12DurableReviewStateV1()&&!lcPhase12StartupRecoveryV1()&&\n    same(ctx(),target)&&state()?.confirmed===true&&!state().pending&&!state().conflict,\n    "Native return failed: "+JSON.stringify({state:state(),panel:document.getElementById("lcDurableRecoveryReviewPanel")?.textContent}));\n  return T.read(target);\n}\nasync function stored(record){return eq(await store.read(record,record.writer_id),record);}\nfunction content(native,record){\n  const baseline=lcPhase12BuildRestoreBaselineV2(native,record);\n  return baseline.ok&&lcPhase12RecoveryEqualV1(baseline.payload,record.payload);\n}\nasync function verifyOther(target,baseline){require(eq(await T.read(target),baseline),"Foreign native session changed");}\nlet a,b,c,d,rec,foreign,staleReview;\nconst before=()=>T.requests.length;\ntry{\n await until(()=>document.readyState==="complete"&&!!viewerEl,15000);\n T.boot("editor_ready");\n await check("C4-01 Native baseline, scoped recovery and read-only boundary",async()=>{\n   a=await restore(A);b=await T.read(B);c=await T.read(C);\n   rec=await checkpoint(A,"LC_C4_RECOVERED_A");\n   staleReview=await open(rec);\n   require(state()?.recoveryReview&&state().confirmed===false&&viewerEl.textContent.includes("LC_C4_RECOVERED_A"),"Review UI not protected");\n   require((await lcPhase12ManualSaveV1()).ok===false&&(await bridge().flush()).ok===false&&\n     lcPhase12BeginTransitionV2("logout")===null&&lcPhase12BeginTransitionV2("upload")===null&&\n     (await window.LC_openWorkspaceFileInEditor(B.workspace_id,B.session_id))?.ok===false,\n     "Read-only review granted ordinary mutation authority");\n   require(before()===0&&eq(await T.read(A),a)&&await stored(rec),"Review changed native state/checkpoint");\n });\n await check("C4-02 Cancelled explicit resolution makes no native write",async()=>{\n   const old=window.confirm;window.confirm=()=>false;\n   try{await resolve();}finally{window.confirm=old;}\n   require(lcPhase12DurableReviewStateV1()===staleReview&&await stored(rec)&&\n     eq(await T.read(A),a)&&before()===0,"Cancellation changed recovery/native state");\n });\n await check("C4-03 Selected checkpoint stays protected until exact native acknowledgement",async()=>{\n   const old=window.fetch;let release=null,held=false;\n   window.fetch=async(url,options)=>{\n     const res=await old(url,options);\n     if(new URL(typeof url==="string"?url:url.url,location.href).pathname==="/api/workspace/autosave"){\n       held=true;await new Promise(r=>release=r);\n     }\n     return res;\n   };\n   try{\n     button("lcDurableRecoveryResolve").click();\n     await until(()=>held);\n     require(await stored(rec)&&lcPhase12DurableReviewStateV1()===staleReview&&\n       state()?.recoveryReview&&lcPhase12BeginTransitionV2("logout")===null,\n       "Checkpoint or review released before acknowledgement");\n     require(before()===1&&T.requests[0].payload.expected_revision===a.revision&&\n       T.requests[0].status===200,"Exact native CAS was not executed");\n     const native=await T.read(A);\n     require(content(native,rec)&&native.revision!==a.revision,"Native selected snapshot differs");\n   }finally{if(release)release();window.fetch=old;}\n   await quiet();\n   const native=await T.read(A);\n   require(!lcPhase12DurableReviewStateV1()&&!lcPhase12StartupRecoveryV1()&&\n     state()?.confirmed===true&&state().revision===native.revision&&\n     !state().pending&&!(await store.read(A,rec.writer_id))&&\n     !document.body.inert&&!viewerEl.closest("[inert]"),\n     "Acknowledged recovery did not unlock Editor or retire exact checkpoint: "+JSON.stringify(state()));\n   require((await lcPhase12C4ResolveV1(staleReview)).ok===false&&before()===1,"Detached action reused authority");\n   await verifyOther(B,b);await verifyOther(C,c);\n   diagnostics.matchingRevision=native.revision;\n });\n await check("C4-04 Recovered Editor accepts real edit and normal autosave resumes",async()=>{\n   viewerEl.innerHTML=\'<div class="doc-root"><p>LC_C4_CONTINUED_EDIT</p></div>\';\n   viewerEl.dispatchEvent(new Event("input",{bubbles:true}));\n   await until(async()=>state()?.pending&&(await store.list(A)).some(x=>x.payload.documents[0].text==="LC_C4_CONTINUED_EDIT"));\n   const r=await bridge().flush();\n   require(r.ok===true&&!state().pending,"Existing scheduler did not acknowledge continued edit");\n   await until(async()=>!(await store.list(A)).some(x=>x.payload.documents[0].text==="LC_C4_CONTINUED_EDIT"));\n   const native=await T.read(A);\n   require(native.documents.documents[0].text==="LC_C4_CONTINUED_EDIT"&&before()===2&&\n     T.requests[1].payload.expected_revision===diagnostics.matchingRevision,\n     "Continued native save used wrong revision/content");\n });\n await check("C4-05 Identical recovered content does not write or infer acknowledgement",async()=>{\n   a=await restore(A);const record=await checkpoint(A,"",{identical:true});\n   await open(record);const n=before();await resolve();\n   require(!lcPhase12DurableReviewStateV1()&&state()?.confirmed&&await stored(record)&&\n     before()===n&&eq(await T.read(A),a),"Unchanged recovery wrote or retired without evidence");\n });\n await check("C4-06 Changed selected generation cannot be committed",async()=>{\n   a=await restore(A);const record=await checkpoint(A,"LC_C4_STALE_SELECTION");\n   await open(record);const newer=copy(record);newer.sequence++;\n   newer.payload.documents[0].text="LC_C4_NEWER_SELECTION";\n   newer.payload.documents[0].html=\'<div class="doc-root"><p>LC_C4_NEWER_SELECTION</p></div>\';\n   const raw=JSON.parse(newer.raw);raw.docs=newer.payload.documents;newer.raw=JSON.stringify(raw);\n   await store.put(newer);const n=before();await resolve();\n   require(lcPhase12DurableReviewStateV1()?.resolutionBlocked===true&&await stored(newer)&&eq(await T.read(A),a)&&before()===n,\n     "Obsolete checkpoint committed");\n   await back(A);require(await stored(newer),"Newer selected generation lost during return");\n });\n await check("C4-07 Divergent review has no overwrite authority; exact JSON copy and native return",async()=>{\n   b=await restore(B);\n   foreign=await checkpoint(B,"LC_C4_DIVERGENT",{writer:rec.writer_id,base:"r1-"+"f".repeat(64)});\n   const review=await open(foreign);const n=before();\n   require(!document.getElementById("lcDurableRecoveryResolve")&&(await lcPhase12C4ResolveV1(review)).ok===false,\n     "Divergent resolution control granted write authority");\n   let jsonCopy=null,downloadName=null;\n   const urlFn=URL.createObjectURL,clickFn=HTMLAnchorElement.prototype.click;\n   URL.createObjectURL=function(blob){jsonCopy=blob.text();return urlFn.call(URL,blob);};\n   HTMLAnchorElement.prototype.click=function(){if(this.download.startsWith("LinkCraftor-recovery-"))downloadName=this.download;else clickFn.call(this);};\n   try{button("lcDurableRecoveryExport").click();await quiet();}\n   finally{URL.createObjectURL=urlFn;HTMLAnchorElement.prototype.click=clickFn;}\n   require(downloadName?.endsWith(".json")&&jsonCopy&&eq(JSON.parse(await jsonCopy),foreign)&&await stored(foreign)&&before()===n,\n     "Export did not preserve the complete selected checkpoint");\n   require(eq(await back(B),b)&&await stored(foreign),"Divergent return changed native or protected work");\n });\n await check("C4-08 Native revision changed before explicit resolution blocks write and returns latest",async()=>{\n   b=await restore(B);const record=await checkpoint(B,"LC_C4_PRECHECK_RACE");\n   await open(record);const n=before();\n   const advanced=await T.externalAdvance(B,b.revision);\n   require(advanced.status===200,"Independent native writer failed");\n   const latest=await T.read(B);\n   await resolve();\n   require(lcPhase12DurableReviewStateV1()?.resolutionBlocked===true&&await stored(record)&&\n     before()===n&&eq(await T.read(B),latest),"Fresh native revision check did not block overwrite");\n   require(eq(await back(B),latest)&&state().revision===latest.revision&&await stored(record),"Return did not bind newer native revision");\n });\n await check("C4-09 Native CAS race rejects a write after the fresh revision check",async()=>{\n   c=await restore(C);const record=await checkpoint(C,"LC_C4_CAS_RACE");\n   const review=await open(record);const n=before();const old=window.fetch;let advanced=null;\n   window.fetch=async(url,options)=>{\n     if(new URL(typeof url==="string"?url:url.url,location.href).pathname==="/api/workspace/autosave"&&!advanced){\n       advanced=await T.externalAdvance(C,c.revision);\n     }\n     return old(url,options);\n   };\n   try{await resolve();}finally{window.fetch=old;}\n   const latest=await T.read(C);\n   require(advanced?.status===200&&before()===n+1&&T.requests[n].status===409&&\n     lcPhase12DurableReviewStateV1()===review&&review.resolutionBlocked&&await stored(record)&&\n     latest.revision===advanced.body.revision&&latest.documents.documents[0].text==="LC_C4_INDEPENDENT_C Article 1",\n     "Native CAS race was not safely rejected");\n   require((await lcPhase12C4ResolveV1(review)).ok===false&&before()===n+1,"Unsafe retry accepted");\n   require(eq(await back(C),latest)&&state().revision===latest.revision&&await stored(record),"Conflict return did not refresh native binding");\n });\n await check("C4-10 Failed response retains checkpoint and disables blind retry",async()=>{\n   c=await restore(C);const record=await checkpoint(C,"LC_C4_FAILED_SAVE");\n   const review=await open(record);const n=before();const old=window.fetch;\n   let rejected=0;\n   window.fetch=async(url,options)=>{\n     if(new URL(typeof url==="string"?url:url.url,location.href).pathname==="/api/workspace/autosave"){\n       rejected++;return new Response(JSON.stringify({ok:false}),{status:503});\n     }\n     return old(url,options);\n   };\n   try{await resolve();}finally{window.fetch=old;}\n   require(rejected===1&&before()===n&&review.resolutionBlocked&&\n     lcPhase12DurableReviewStateV1()===review&&await stored(record)&&eq(await T.read(C),c),\n     "Failed request promoted or retired recovery");\n   require((await lcPhase12C4ResolveV1(review)).ok===false,"Blind retry allowed");\n   require(eq(await back(C),c)&&await stored(record),"Failed-save return did not protect work");\n });\n await check("C4-11 Newer generation arriving before retirement remains intact",async()=>{\n   b=await restore(B);const record=await checkpoint(B,"LC_C4_ACK_SELECTED");\n   const review=await open(record);const n=before();let newer=copy(record);\n   newer.sequence++;\n   newer.payload.documents[0].text="LC_C4_ACK_NEWER";\n   newer.payload.documents[0].html=\'<div class="doc-root"><p>LC_C4_ACK_NEWER</p></div>\';\n   const raw=JSON.parse(newer.raw);raw.docs=newer.payload.documents;newer.raw=JSON.stringify(raw);\n   const old=window.fetch;\n   window.fetch=async(url,options)=>{\n     const res=await old(url,options);\n     if(new URL(typeof url==="string"?url:url.url,location.href).pathname==="/api/workspace/autosave"){\n       require(res.ok,"Selected save rejected");await store.put(newer);\n     }\n     return res;\n   };\n   try{await resolve();}finally{window.fetch=old;}\n   const native=await T.read(B);\n   require(!lcPhase12DurableReviewStateV1()&&state()?.confirmed===true&&content(native,record)&&\n     before()===n+1&&await stored(newer)&&await stored(foreign),\n     "Acknowledgement retired newer or foreign checkpoint");\n });\n await check("C4-12 Explicit intentional empty recovery preserves canonical deletion authority",async()=>{\n   a=await restore(A);\n   const invalid=await checkpoint(A,"",{empty:true});\n   invalid.sequence++;\n   invalid.payload.engine_state.reason="after_article_edit";\n   await store.put(invalid);await lcPhase12DurableReviewOfferV1(A);\n   await open(invalid);const initialCount=before();await resolve();\n   require(lcPhase12DurableReviewStateV1()&&before()===initialCount&&\n     await stored(invalid)&&eq(await T.read(A),a),"Unqualified empty collection obtained write authority");\n   await back(A);\n   const record=await checkpoint(A,"",{empty:true});\n   await open(record);const n=before();await resolve();\n   const native=await T.read(A);\n   require(!lcPhase12DurableReviewStateV1()&&state()?.confirmed&&\n     native.documents.documents.length===0&&native.documents.active_document_id===""&&\n     before()===n+1&&!(await store.read(A,record.writer_id)),\n     "Intentional empty snapshot was not safely confirmed");\n });\n diagnostics.final={A:await T.read(A),B:await T.read(B),C:await T.read(C)};\n diagnostics.recoveryInventory={A:await store.list(A),B:await store.list(B),C:await store.list(C)};\n await T.report({type:"complete",status:"PASS",checks,diagnostics,requests:T.requests,errors:T.errors,\n   alerts:T.alerts,previewRequests:T.previewRequests});\n}catch(e){\n await T.report({type:"complete",status:"FAIL",checks,diagnostics,requests:T.requests,errors:T.errors,\n   alerts:T.alerts,previewRequests:T.previewRequests,error:String(e.stack||e),state:state(),context:ctx(),\n   panel:document.getElementById("lcDurableRecoveryReviewPanel")?.textContent});\n}\n})();\n'
EDITS64 = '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'

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def write_json_new(path, data):
    with path.open("x", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=True)
    require(read_json(path) == data, f"Evidence write verification failed: {path}")

class WindowsTestJob:
    """Own only the test process and descendants; create suspended, assign, resume."""
    def __init__(self,args,output):
        import ctypes as ct
        from ctypes import wintypes as wt
        import os,msvcrt
        require(os.name=="nt","Windows job controller requires Windows")
        self.ct=ct
        self.wt=wt
        self.pid=None
        self.job=None
        self.handle=None
        self.returncode=None
        self.closed=False
        k=ct.WinDLL("kernel32",use_last_error=True)
        self.k=k
        class BASIC_LIMIT(ct.Structure):
            _fields_=[("PerProcessUserTimeLimit",ct.c_longlong),("PerJobUserTimeLimit",ct.c_longlong),
                ("LimitFlags",wt.DWORD),("MinimumWorkingSetSize",ct.c_size_t),("MaximumWorkingSetSize",ct.c_size_t),
                ("ActiveProcessLimit",wt.DWORD),("Affinity",ct.c_size_t),("PriorityClass",wt.DWORD),("SchedulingClass",wt.DWORD)]
        class IO_COUNTERS(ct.Structure):
            _fields_=[(n,ct.c_ulonglong) for n in ("ReadOperationCount","WriteOperationCount","OtherOperationCount",
                "ReadTransferCount","WriteTransferCount","OtherTransferCount")]
        class EXTENDED_LIMIT(ct.Structure):
            _fields_=[("BasicLimitInformation",BASIC_LIMIT),("IoInfo",IO_COUNTERS),
                ("ProcessMemoryLimit",ct.c_size_t),("JobMemoryLimit",ct.c_size_t),
                ("PeakProcessMemoryUsed",ct.c_size_t),("PeakJobMemoryUsed",ct.c_size_t)]
        class ACCOUNTING(ct.Structure):
            _fields_=[(n,ct.c_longlong) for n in ("TotalUserTime","TotalKernelTime","ThisPeriodTotalUserTime","ThisPeriodTotalKernelTime")]+[
                (n,wt.DWORD) for n in ("TotalPageFaultCount","TotalProcesses","ActiveProcesses","TotalTerminatedProcesses")]
        class STARTUPINFO(ct.Structure):
            _fields_=[("cb",wt.DWORD),("lpReserved",wt.LPWSTR),("lpDesktop",wt.LPWSTR),("lpTitle",wt.LPWSTR),
                ("dwX",wt.DWORD),("dwY",wt.DWORD),("dwXSize",wt.DWORD),("dwYSize",wt.DWORD),
                ("dwXCountChars",wt.DWORD),("dwYCountChars",wt.DWORD),("dwFillAttribute",wt.DWORD),
                ("dwFlags",wt.DWORD),("wShowWindow",wt.WORD),("cbReserved2",wt.WORD),
                ("lpReserved2",ct.POINTER(ct.c_ubyte)),("hStdInput",wt.HANDLE),("hStdOutput",wt.HANDLE),("hStdError",wt.HANDLE)]
        class PROCESSINFO(ct.Structure):
            _fields_=[("hProcess",wt.HANDLE),("hThread",wt.HANDLE),("dwProcessId",wt.DWORD),("dwThreadId",wt.DWORD)]
        self.Accounting=ACCOUNTING
        def api(name,args,ret):
            fn=getattr(k,name)
            fn.argtypes=args
            fn.restype=ret
        api("CreateJobObjectW",[ct.c_void_p,wt.LPCWSTR],wt.HANDLE)
        api("SetInformationJobObject",[wt.HANDLE,ct.c_int,ct.c_void_p,wt.DWORD],wt.BOOL)
        api("QueryInformationJobObject",[wt.HANDLE,ct.c_int,ct.c_void_p,wt.DWORD,ct.POINTER(wt.DWORD)],wt.BOOL)
        api("CreateProcessW",[wt.LPCWSTR,wt.LPWSTR,ct.c_void_p,ct.c_void_p,wt.BOOL,wt.DWORD,
            ct.c_void_p,wt.LPCWSTR,ct.POINTER(STARTUPINFO),ct.POINTER(PROCESSINFO)],wt.BOOL)
        api("AssignProcessToJobObject",[wt.HANDLE,wt.HANDLE],wt.BOOL)
        api("IsProcessInJob",[wt.HANDLE,wt.HANDLE,ct.POINTER(wt.BOOL)],wt.BOOL)
        api("ResumeThread",[wt.HANDLE],wt.DWORD)
        api("TerminateProcess",[wt.HANDLE,wt.UINT],wt.BOOL)
        api("TerminateJobObject",[wt.HANDLE,wt.UINT],wt.BOOL)
        api("WaitForSingleObject",[wt.HANDLE,wt.DWORD],wt.DWORD)
        api("GetExitCodeProcess",[wt.HANDLE,ct.POINTER(wt.DWORD)],wt.BOOL)
        api("CloseHandle",[wt.HANDLE],wt.BOOL)
        self.job=k.CreateJobObjectW(None,None)
        self.ok(self.job,"CreateJobObjectW")
        pi=PROCESSINFO()
        assigned=False
        try:
            limits=EXTENDED_LIMIT()
            # KILL_ON_JOB_CLOSE, no BREAKAWAY permission. Last handle close is a safety net.
            limits.BasicLimitInformation.LimitFlags=0x2000
            self.ok(k.SetInformationJobObject(self.job,9,ct.byref(limits),ct.sizeof(limits)),"SetInformationJobObject")
            si=STARTUPINFO()
            si.cb=ct.sizeof(si)
            si.dwFlags=0x100 # STARTF_USESTDHANDLES
            with open(os.devnull,"rb") as inp:
                infd=os.dup(inp.fileno())
                outfd=None
                try:
                    outfd=os.dup(output.fileno())
                    os.set_inheritable(infd,True)
                    os.set_inheritable(outfd,True)
                    si.hStdInput=msvcrt.get_osfhandle(infd)
                    si.hStdOutput=si.hStdError=msvcrt.get_osfhandle(outfd)
                    args=[str(a) for a in args]
                    command=ct.create_unicode_buffer(subprocess.list2cmdline(args))
                    self.ok(k.CreateProcessW(args[0],command,None,None,True,0x08000004,None,None,ct.byref(si),ct.byref(pi)),"CreateProcessW suspended")
                    self.handle=pi.hProcess
                    self.pid=int(pi.dwProcessId)
                finally:
                    if outfd is not None:os.close(outfd)
                    os.close(infd)
            self.ok(k.AssignProcessToJobObject(self.job,self.handle),"AssignProcessToJobObject before execution")
            assigned=True
            member=wt.BOOL()
            self.ok(k.IsProcessInJob(self.handle,self.job,ct.byref(member)),"IsProcessInJob")
            require(member.value and self.active_count()==1,"Suspended process is not exclusively contained in the new test job")
            self.ok(k.ResumeThread(pi.hThread)!=0xFFFFFFFF,"ResumeThread")
        except BaseException:
            if self.handle and not assigned:
                # Only the new, never-resumed process handle; no PID-wide operations.
                k.TerminateProcess(self.handle,1)
                k.WaitForSingleObject(self.handle,10000)
            self.close()
            raise
        finally:
            if pi.hThread:k.CloseHandle(pi.hThread)
    def ok(self,value,operation):
        if not value:
            raise OSError(f"{operation}: {self.ct.WinError(self.ct.get_last_error())}")
    def active_count(self):
        require(not self.closed and self.job,"Job already closed")
        data=self.Accounting()
        self.ok(self.k.QueryInformationJobObject(self.job,1,self.ct.byref(data),self.ct.sizeof(data),None),"QueryInformationJobObject")
        return int(data.ActiveProcesses)
    def poll(self):
        if self.returncode is not None:return self.returncode
        require(not self.closed and self.handle,"Process handle unavailable")
        wait=self.k.WaitForSingleObject(self.handle,0)
        if wait==258:return None
        self.ok(wait==0,"WaitForSingleObject")
        code=self.wt.DWORD()
        self.ok(self.k.GetExitCodeProcess(self.handle,self.ct.byref(code)),"GetExitCodeProcess")
        self.returncode=int(code.value)
        return self.returncode
    def stop_verified(self,cleanup=False,timeout=45):
        import time
        require(not self.closed,"Job already closed")
        try:
            before_exit=self.poll()
            before_active=self.active_count()
            require(cleanup or (before_exit is None and before_active>0),"Crash target already exited before forced termination")
            if before_active:
                self.ok(self.k.TerminateJobObject(self.job,1),"TerminateJobObject")
            deadline=time.monotonic()+timeout
            while True:
                exit_code=self.poll()
                active=self.active_count()
                if exit_code is not None and active==0:break
                if time.monotonic()>=deadline:
                    raise TimeoutError(f"Contained job not drained: pid={self.pid}; active={active}")
                time.sleep(.05)
            return {"controller":"windows_job_object","target_pid":self.pid,
                "actual_process_exit_verified":True,"job_active_processes_before":before_active,
                "job_active_processes_after":active,"forced_while_root_running":before_exit is None,
                "exit_code":exit_code}
        finally:
            self.close()
    def close(self):
        if not self.closed:
            # Job handle is never inherited; closing it terminates only owned processes.
            if self.job:self.k.CloseHandle(self.job)
            if self.handle:self.k.CloseHandle(self.handle)
            self.job=None
            self.handle=None
            self.closed=True

def windows_job_selftest(folder):
    """Actual Windows root+child containment and forced exit, before source modification."""
    import time
    log=folder/"windows_job_selftest.log"
    marker="LC_JOB_SELFTEST_READY"
    script=("import subprocess,sys,time;"
            "subprocess.Popen([sys.executable,'-c','import time; time.sleep(120)']);"
            "print("+repr(marker)+",flush=True);time.sleep(120)")
    with log.open("xb") as out:
        proc=WindowsTestJob([sys.executable,"-B","-c",script],out)
        try:
            deadline=time.monotonic()+15
            while marker not in log.read_text(encoding="utf-8",errors="replace") or proc.active_count()<2:
                require(proc.poll() is None and time.monotonic()<deadline,"Job self-test child did not start")
                time.sleep(.05)
            evidence=proc.stop_verified(timeout=15)
            require(evidence["job_active_processes_before"]>=2 and evidence["job_active_processes_after"]==0 and
                    evidence["forced_while_root_running"],"Job self-test did not prove root and descendant termination")
        finally:
            if not proc.closed:proc.stop_verified(cleanup=True,timeout=15)
    evidence["log_sha256"]=digest(log)
    record=folder/"windows_job_selftest.json"
    write_json_new(record,evidence)
    print("[PASS] Actual Windows test job root and child isolated and terminated; zero active processes",flush=True)
    return record

def atomic_write(path,raw,mode=False):
    import os,tempfile,shutil
    fd,name=tempfile.mkstemp(prefix=".lc_c3r1_",dir=str(path.parent))
    temp=Path(name)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        if mode:
            shutil.copymode(path,temp)
        os.replace(temp,path)
    finally:
        if temp.exists():temp.unlink()

def write_journal(path,rec):
    atomic_write(path,(json.dumps(rec,indent=2,ensure_ascii=True)+"\n").encode("utf-8"))
    require(read_json(path)==rec,"Journal write verification failed")

def run_browser(root, folder, candidate):
    """Exercise the exact candidate through native backend, isolated disk and browser."""
    import importlib
    import mimetypes
    import threading
    import uuid
    import re
    import time
    from tempfile import TemporaryDirectory
    from unittest.mock import patch
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from urllib.parse import urlparse, parse_qs, unquote
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from http.client import HTTPConnection
    public=root/"frontend/public"
    store=importlib.import_module("backend.server.stores.workspace_session_store")
    require(Path(store.__file__).resolve()==(root/"backend/server/stores/workspace_session_store.py").resolve(),"Store import provenance mismatch")
    native=importlib.import_module("backend.server.routes.workspace_autosave")
    require(Path(native.__file__).resolve()==(root/"backend/server/routes/workspace_autosave.py").resolve(),"Native autosave import provenance mismatch")
    suffix=uuid.uuid4().hex[:12]
    A={"workspace_id":"ws_c4_a_"+suffix,"session_id":"session_1"}
    B={"workspace_id":A["workspace_id"],"session_id":"session_2"}
    C={"workspace_id":"ws_c4_c_"+suffix,"session_id":"session_1"}
    D={"workspace_id":"ws_c4_untouched_"+suffix,"session_id":"session_1"}
    contexts=[A,B,C,D]; names="ABCD"
    allowed={(x["workspace_id"],x["session_id"]) for x in contexts}
    def key(x):return (x["workspace_id"],x["session_id"])
    def document(identity,text):
        return {"document_id":identity,"doc_id":identity,"docId":identity,
                "title":identity,"filename":identity+".html","ext":".html",
                "html":"<div class='doc-root'><p>"+text+"</p></div>","text":text,"metadata":{},"code":""}
    def fixture(ctx,label,revision="new"):
        return {**ctx,"expected_revision":revision,"domain":"https://example.com","title":"Integrity "+label,
                "active_document_id":"doc_1","documents":[document("doc_1",label+" Article 1"),document("doc_2",label+" Article 2")],
                "imported_urls":[],"draft_topics":[],"decisions":[],
                "engine_state":{"reason":"after_article_edit","last_engine_run":None,"accepted_links":[],"rejected_links":[],"manual_links":[]}}
    html=(public/"index.html").read_text(encoding="utf-8-sig")
    head=re.search(r"<head\b[^>]*>",html,re.I)
    require(head is not None,"Index head missing")
    html=(html[:head.end()]+BOOTSTRAP+html[head.end():]).encode("utf-8")
    prefix="\n".join("const "+name+"="+json.dumps(context)+";" for name,context in zip(names,contexts))
    served=candidate+("\n"+prefix+"\n"+SUITE).encode("utf-8")
    artifact=folder/"served_browser.js"
    with artifact.open("xb") as f:f.write(served)
    subprocess.run(["node","--check",str(artifact)],check=True,timeout=60)
    expected_js=hashlib.sha256(served).hexdigest()
    expected_html=hashlib.sha256(html).hexdigest()
    trace=[]; external=[]; observed=[]; boot=[]; errors=[]; result={}
    done=threading.Event();lock=threading.RLock()
    navigations=[];launches=[]
    storage_released=False
    with TemporaryDirectory(prefix="lc_c4_fictional_native_") as tmp:
        isolated=Path(tmp).resolve()
        with patch.object(store,"DATA_DIR",isolated):
            app=FastAPI()
            app.include_router(native.router)
            with TestClient(app) as client:
                def snapshot(context):
                    path=store.session_root(*key(context)).resolve()
                    require(path.is_relative_to(isolated),"Fictional storage boundary changed")
                    return {p.relative_to(path).as_posix():digest(p) for p in path.rglob("*") if p.is_file()}
                def read(context):
                    resp=client.get("/api/workspace/saved-session",params=context)
                    require(resp.status_code==200,"Native snapshot unavailable")
                    return resp.json()
                for name,context in zip(names,contexts):
                    resp=client.post("/api/workspace/autosave",json=fixture(context,name))
                    require(resp.status_code==200,"Fictional native seed failed: "+resp.text)
                print("[PASS] Four isolated fictional sessions created",flush=True)
                initial=[snapshot(c) for c in contexts]
                # Test-only independent writer. The app never calls this endpoint.
                def dispatch(body,independent=False):
                    context=next((c for c in contexts if key(c)==key(body)),None)
                    require(context is not None and context!=D,"Foreign or protected session dispatch")
                    with lock:
                        before=snapshot(context)
                        foreign_before=[snapshot(c) for c in contexts if c!=context]
                        response=client.post("/api/workspace/autosave",json=body)
                        after=snapshot(context)
                        foreign_after=[snapshot(c) for c in contexts if c!=context]
                        item={"identity":context,"request":body,"status":response.status_code,
                              "response":response.json(),"before":before,"after":after,
                              "foreign_unchanged":foreign_before==foreign_after}
                        (external if independent else trace).append(item)
                    return response
                class Handler(BaseHTTPRequestHandler):
                    def log_message(self,*args):pass
                    def output(self,data,status=200,typ="application/json"):
                        self.send_response(status);self.send_header("Content-Type",typ)
                        self.send_header("Content-Length",str(len(data)))
                        self.send_header("Cache-Control","no-store")
                        self.send_header("Content-Security-Policy",
                            "default-src 'self' data: blob:; script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:; "
                            "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; object-src 'none'; frame-src 'none'; form-action 'self'")
                        self.end_headers();self.wfile.write(data)
                    def json(self,body,status=200):self.output(json.dumps(body).encode(),status)
                    def do_GET(self):
                        try:
                            u=urlparse(self.path);path=unquote(u.path)
                            if path=="/__health":return self.json({"html_sha256":expected_html,"served_js_sha256":expected_js})
                            if path in ("/","/index.html"):
                                with lock:navigations.append(path)
                                return self.output(html,typ="text/html; charset=utf-8")
                            if path=="/assets/js/app.js":return self.output(served,typ="text/javascript; charset=utf-8")
                            if path=="/api/workspace/saved-session":
                                q=parse_qs(u.query);context={k:q.get(k,[""])[0] for k in ("workspace_id","session_id")}
                                if key(context) not in allowed:return self.json({"ok":False},403)
                                with lock:r=client.get(path,params=context)
                                return self.output(r.content,r.status_code)
                            if path.startswith("/api/"):return self.json({"ok":False},403)
                            p=(public/path.lstrip("/")).resolve()
                            if not p.is_relative_to(public.resolve()) or not p.is_file():return self.json({"ok":False},404)
                            typ="text/javascript; charset=utf-8" if p.suffix in (".js",".mjs") else mimetypes.guess_type(str(p))[0] or "application/octet-stream"
                            return self.output(p.read_bytes(),typ=typ)
                        except (BrokenPipeError,ConnectionResetError):pass
                        except Exception as e:
                            errors.append(str(e))
                            try:self.json({"ok":False},500)
                            except OSError:pass
                    def do_POST(self):
                        try:
                            length=int(self.headers.get("Content-Length","0"))
                            if not 0<length<=5000000:return self.json({"ok":False},400)
                            body=json.loads(self.rfile.read(length))
                            path=urlparse(self.path).path
                            if path=="/__gate":
                                typ=body.get("type")
                                with lock:
                                    if typ=="boot":
                                        boot.append(body)
                                        if body.get("stage") in ("suite_enter","editor_ready","browser_error","browser_rejection"):
                                            print("[BROWSER]",body.get("stage"),body.get("detail",""),flush=True)
                                    elif typ=="check":
                                        observed.append({k:body[k] for k in ("name","status")})
                                        print("["+body["status"]+"]",body["name"],flush=True)
                                        if body.get("error"):print(body["error"],flush=True)
                                    elif typ=="complete":result.update(body)
                                self.json({"ok":True})
                                if typ=="complete":done.set()
                                return
                            if path=="/__c3_native":
                                # Fixed fictional B and C only, at most one independent write each.
                                context=next((c for c in (B,C) if key(c)==key(body)),None)
                                if context is None or set(body)!={"workspace_id","session_id","expected_revision"}:
                                    return self.json({"ok":False},403)
                                rev=body.get("expected_revision")
                                if not isinstance(rev,str) or not re.fullmatch(r"r1-[0-9a-f]{64}",rev):
                                    return self.json({"ok":False},400)
                                with lock:
                                    if any(x["identity"]==context for x in external):return self.json({"ok":False},403)
                                label="LC_C4_INDEPENDENT_B" if context==B else "LC_C4_INDEPENDENT_C"
                                r=dispatch(fixture(context,label,rev),True)
                                return self.output(r.content,r.status_code)
                            if path!="/api/workspace/autosave" or key(body) not in allowed or key(body)==key(D):
                                return self.json({"ok":False},403)
                            r=dispatch(body)
                            return self.output(r.content,r.status_code)
                        except (BrokenPipeError,ConnectionResetError):pass
                        except Exception as e:
                            errors.append(str(e))
                            try:self.json({"ok":False},500)
                            except OSError:pass
                server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
                worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
                controller={}
                try:
                    port=server.server_address[1]
                    probe=HTTPConnection("127.0.0.1",port,timeout=10)
                    try:
                        probe.request("GET","/__health");res=probe.getresponse()
                        require(res.status==200 and json.loads(res.read())=={"html_sha256":expected_html,"served_js_sha256":expected_js},"Isolated served byte verification failed")
                    finally:probe.close()
                    print("[PASS] Exact candidate served on isolated loopback origin",flush=True)
                    with TemporaryDirectory(prefix="lc_c4_browser_profile_",ignore_cleanup_errors=True) as profile:
                        log=folder/"browser.log"
                        with log.open("xb") as output:
                            browser=Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
                            require(browser.is_file(),"Exact previously-qualified Edge binary unavailable")
                            args=[str(browser),"--headless=new"]
                            args += ["--disable-gpu","--no-first-run","--no-default-browser-check",
                                     "--disable-background-networking","--no-proxy-server","--disable-sync",
                                     "--disable-background-timer-throttling","--disable-renderer-backgrounding"]
                            def start(profile_path):
                                command=args+["--user-data-dir="+str(profile_path),f"http://127.0.0.1:{port}/"]
                                return WindowsTestJob(command,output)
                            for attempt in range(2):
                                proc=start(Path(profile)/("first" if attempt==0 else "retry"))
                                print("[BROWSER] Dedicated Edge process:",proc.pid,flush=True)
                                started=time.monotonic()
                                try:
                                    while time.monotonic()-started<180 and not done.wait(.25):
                                        if proc.poll() is not None:break
                                        with lock:
                                            inactive=not(navigations or boot or observed or trace or external or errors)
                                        if inactive and time.monotonic()-started>=60:break
                                finally:
                                    controller=proc.stop_verified(cleanup=True)
                                    launches.append({"pid":proc.pid,"cleanup":controller,"report_received":done.is_set()})
                                    require(controller["actual_process_exit_verified"] and controller["job_active_processes_after"]==0,
                                            "Browser job did not drain")
                                if done.is_set():break
                                with lock:
                                    inactive=not(navigations or boot or observed or trace or external or errors)
                                require(attempt==0 and inactive,"Browser did not return complete report; refusing to repeat attempted test")
                                print("[BROWSER] One clean retry: no page navigation or test activity occurred.",flush=True)
                            require(done.is_set(),"Browser did not return complete report")
                except Exception as e:
                    errors.append(str(e))
                    print("[REVIEW] Browser:",e,flush=True)
                finally:
                    server.shutdown();server.server_close();worker.join(timeout=10)
                final={name:read(context) for name,context in zip("ABC",(A,B,C))}
                desired=[200,200,409,200,200]
                disk=[
                    {"name":"Fictional native writes confined to selected sessions","pass":len(trace)==5 and all(x["foreign_unchanged"] for x in trace+external)},
                    {"name":"Exact native revision receipts and race rejection","pass":[x["status"] for x in trace]==desired and
                     all(x["response"].get("previous_revision")==x["request"]["expected_revision"] and x["before"]!=x["after"]
                         for x in trace+external if x["status"]==200) and
                     all(x["before"]==x["after"] and x["response"].get("detail",{}).get("code")=="revision_conflict" for x in trace if x["status"]==409)},
                    {"name":"Independent writer evidence and untouched session preserved","pass":len(external)==2 and all(x["status"]==200 and x["foreign_unchanged"] for x in external) and snapshot(D)==initial[3]},
                    {"name":"Final browser snapshots equal actual native disk reads","pass":result.get("diagnostics",{}).get("final")==final and
                     not final["A"]["documents"]["documents"] and final["B"]["documents"]["documents"][0]["text"]=="LC_C4_ACK_SELECTED" and
                     final["C"]["documents"]["documents"][0]["text"]=="LC_C4_INDEPENDENT_C Article 1"},
                    {"name":"No native original-preview requests or unintended browser errors","pass":result.get("previewRequests")==[] and result.get("errors")==[] and not errors}
                ]
    storage_released=not isolated.exists()
    for item in disk:print("[PASS]" if item["pass"] else "[FAIL]",item["name"],flush=True)
    require(storage_released,"Temporary fictional storage was not released")
    expected=[{"name":x,"status":"PASS"} for x in CHECK_NAMES]
    checks=result.get("checks",[])
    passed=(result.get("status")=="PASS" and checks==expected and observed==expected and
            all(item["pass"] for item in disk) and not errors and storage_released and
            controller.get("actual_process_exit_verified") is True and controller.get("job_active_processes_after")==0)
    evidence={"phase":"12.11C4","status":"PASS_C4_ISOLATED" if passed else "C4_ISOLATED_REVIEW_REQUIRED",
              "candidate_sha256":hashlib.sha256(candidate).hexdigest(),"served_js_sha256":expected_js,
              "html_sha256":expected_html,"browser":result,"launches":launches,
              "browser_progress":observed,"bootstrap_events":boot,"controller":controller,"native_trace":trace,
              "independent_native_trace":external,"disk_checks":disk,"storage_released":storage_released,
              "harness_errors":errors,"production_activation":False}
    write_json_new(folder/"browser_qualification.json",evidence)
    return passed,evidence


def verify_pins(root,installed=OLD_FRONT):
    for relative,expected in {**PINS,**PROTECTED,FRONT_REL:installed}.items():
        path=(root/relative).resolve()
        require(path.is_relative_to(root) and path.is_file() and digest(path)==expected,
                "Exact source/evidence fingerprint mismatch: "+relative)
    gate=read_json(root/GATE_REL)
    require(gate["status"]=="PASS_C3_R4_FINAL_QUALIFICATION" and gate["state"]=="COMMITTED_LOCAL" and
            gate["c3_qualified"] is True and gate["c4_ready"] is True and gate["c5_ready"] is False and
            gate["cumulative_successful_checks"]==1293 and gate["production_activation"] is False and
            gate["protected_files"]==PROTECTED,"C3 qualification lineage mismatch")
    backup=Path(gate["backup"]).resolve()
    prior_candidate=Path(gate["candidate"]).resolve()
    require(backup.is_relative_to(root) and prior_candidate.is_relative_to(root) and
            backup.is_file() and digest(backup)==gate["previous_frontend_sha256"] and
            prior_candidate.is_file() and digest(prior_candidate)==OLD_FRONT,
            "Prior C3 protected rollback evidence unavailable")
    for mode,count in (("legacy",41),("no_legacy",27)):
        info=gate["runs"][mode];p=Path(info["path"]).resolve()
        require(p.is_relative_to(root) and p.is_file() and digest(p)==info["sha256"],
                "Prior C3 browser evidence mismatch: "+mode)
        run=read_json(p)
        require(run["status"]==info["status"] and run["qualification_complete"] is True and
                run["checks_passed"]==count and len(run["checks"])==count and
                all(x["status"]=="PASS" for x in run["checks"]),
                "Prior C3 accepted check inventory mismatch: "+mode)
    return gate

def listener_clear():
    p=subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",
        "$ErrorActionPreference='Stop'; $l=@(Get-NetTCPConnection -State Listen | Where-Object LocalPort -eq 8001); "
        "if($l.Count){$l | ForEach-Object { Get-CimInstance Win32_Process -Filter ('ProcessId='+$_.OwningProcess) } | "
        "Select-Object ProcessId,ParentProcessId,Name,CommandLine | Format-List; exit 21}; exit 0"],
        capture_output=True,text=True,errors="replace",timeout=45)
    if p.returncode:
        print(p.stdout,p.stderr,flush=True)
        raise RuntimeError("Port 8001 is occupied or the listener check could not be verified. Stop the displayed local LinkCraftor server; no installation permitted.")
    print("[PASS] Port 8001 is clear",flush=True)

def candidate_from(original):
    require(hashlib.sha256(original).hexdigest()==OLD_FRONT,"Original frontend does not match acquired source")
    candidate=original
    edits=json.loads(zlib.decompress(base64.b64decode(EDITS64)))
    require(len(edits)==14,"Exact edit inventory mismatch")
    for a,b in edits:
        old=a.encode("utf-8");new=b.encode("utf-8")
        require(candidate.count(old)==1,"Missing or duplicate precise C4 source boundary")
        candidate=candidate.replace(old,new,1)
    require(hashlib.sha256(candidate).hexdigest()==NEW_FRONT,"C4 candidate fingerprint mismatch")
    # The strict source-derived candidate must preserve all other bytes.
    return candidate

def validate_candidate_report(folder,evidence):
    report_path=folder/"browser_qualification.json"
    require(report_path.is_file() and read_json(report_path)==evidence,"Browser report could not be verified")
    expected=[{"name":name,"status":"PASS"} for name in CHECK_NAMES]
    require(evidence.get("status")=="PASS_C4_ISOLATED" and
            evidence.get("candidate_sha256")==NEW_FRONT and
            evidence.get("browser",{}).get("status")=="PASS" and
            evidence["browser"].get("checks")==expected and evidence["browser_progress"]==expected and
            evidence.get("disk_checks")==[{"name":name,"pass":True} for name in DISK_NAMES] and
            evidence.get("storage_released") is True and evidence.get("production_activation") is False and
            evidence.get("harness_errors")==[] and evidence["browser"].get("errors")==[] and
            evidence["controller"].get("controller")=="windows_job_object" and
            evidence["controller"].get("actual_process_exit_verified") is True and
            evidence["controller"].get("job_active_processes_after")==0 and
            digest(folder/"served_browser.js")==evidence["served_js_sha256"] and
            (folder/"served_browser.js").read_bytes().startswith((folder/"app.candidate.js").read_bytes()) and
            (folder/"served_browser.js").read_bytes().endswith(SUITE.encode("utf-8")) and
            [x["status"] for x in evidence["native_trace"]]==[200,200,409,200,200] and
            len(evidence["independent_native_trace"])==2 and
            all(x["status"]==200 for x in evidence["independent_native_trace"]),
            "Exact C4 isolated evidence gate did not pass")
    return digest(report_path)

def parent(root):
    require(sys.flags.optimize==0 and os.name=="nt","Use the normal Windows project Python runtime")
    require(root==Path(r"C:\Users\HP\Documents\LinkCraftor").resolve(),"Run from the LinkCraftor main folder")
    expected_python=(root/".venv/Scripts/python.exe").resolve()
    require(Path(sys.executable).resolve()==expected_python,"Activate the LinkCraftor project virtual environment")
    script=Path(__file__).resolve()
    require(script.parent==root,"Save the script in the LinkCraftor main folder")
    self_hash=digest(script)
    print("="*72);print("12.11C4 - SAFE RECOVERY RESOLUTION");print("PRODUCTION ACTIVATION: NO-GO");print("="*72)
    gate=verify_pins(root)
    print("[PASS] Exact C3 installation, 1293 accepted checks, both browser qualifications and rollback evidence verified",flush=True)
    listener_clear()
    front=root/FRONT_REL
    original=front.read_bytes()
    candidate=candidate_from(original)
    reports=root/"certification_reports/phase12"
    stamp=datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    folder=reports/("PHASE12_11C4_INSTALLATION_"+stamp)
    folder.mkdir()
    report=reports/("PHASE12_11C4_SAFE_RECOVERY_RESOLUTION_"+stamp+".json")
    journal=folder/"installation_journal.json"
    backup=folder/"app.js.before_C4"
    prepared=folder/"app.candidate.js"
    for path,raw in ((backup,original),(prepared,candidate)):
        with path.open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
    require(digest(backup)==OLD_FRONT and digest(prepared)==NEW_FRONT,"Backup or candidate fingerprint mismatch")
    rec={"phase":"12.11C4","state":"PREPARED","status":"C4_QUALIFICATION_PENDING",
         "previous_accepted_checks":1293,"accepted_certification_checks_added":0,
         "cumulative_successful_checks":1293,"c3_qualified":True,"c4_qualified":False,"c5_ready":False,
         "previous_frontend_sha256":OLD_FRONT,"installed_frontend_sha256":OLD_FRONT,
         "candidate_sha256":NEW_FRONT,"candidate":str(prepared),"backup":str(backup),"target":str(front),
         "protected_files":PROTECTED,"c3_final_report_sha256":PINS[GATE_REL],
         "certification_script_sha256":self_hash,"application_files_modified":0,
         "customer_data_modified":False,"production_activation":False,"error":None}
    write_journal(journal,rec)
    attempted=False
    try:
        subprocess.run(["node","--check",str(prepared)],check=True,timeout=60)
        print("[PASS] Exact candidate JavaScript syntax and 14 targeted source boundaries verified")
        job_test=windows_job_selftest(folder)
        rec["job_selftest_sha256"]=digest(job_test)
        write_journal(journal,rec)
        print("Isolated full Editor browser + native backend qualification (no application installation yet)",flush=True)
        passed,evidence=run_browser(root,folder,candidate)
        require(passed,"C4 isolated browser/native qualification requires review")
        run_hash=validate_candidate_report(folder,evidence)
        verify_pins(root)
        require(digest(script)==self_hash and digest(backup)==OLD_FRONT and digest(prepared)==NEW_FRONT and
                digest(job_test)==rec["job_selftest_sha256"],"Prepared evidence changed during qualification")
        listener_clear()
        rec.update(state="QUALIFIED_PENDING_INSTALLATION",status="PASS_C4_ISOLATED",
                   isolated_report=str(folder/"browser_qualification.json"),isolated_report_sha256=run_hash,
                   isolated_browser_checks=12,isolated_disk_checks=5)
        write_journal(journal,rec)
        require(digest(front)==OLD_FRONT,"Installed frontend changed before installation")
        attempted=True
        atomic_write(front,candidate,True)
        require(digest(front)==NEW_FRONT,"Installed frontend fingerprint mismatch")
        subprocess.run(["node","--check",str(front)],check=True,timeout=60)
        verify_pins(root,NEW_FRONT)
        require(digest(prepared)==digest(front)==NEW_FRONT and digest(backup)==OLD_FRONT and
                digest(script)==self_hash and validate_candidate_report(folder,evidence)==run_hash,
                "Post-installation evidence verification failed")
        protected=dict(PROTECTED);protected[FRONT_REL]=NEW_FRONT
        rec.update(state="COMMITTED_LOCAL",status="PASS_C4_FINAL_QUALIFICATION",
                   installed_frontend_sha256=NEW_FRONT,protected_files=protected,
                   c4_qualified=True,c5_ready=True,application_files_modified=1,
                   accepted_certification_checks_added=len(CHECK_NAMES)+len(DISK_NAMES),
                   cumulative_successful_checks=1293+len(CHECK_NAMES)+len(DISK_NAMES))
        write_journal(journal,rec)
        write_json_new(report,rec)
        require(read_json(report)==read_json(journal)==rec,"Final certification evidence write failed")
    except BaseException as exc:
        print("[FAIL]",str(exc),flush=True)
        rec.update(state="REVIEW_REQUIRED",status="C4_REVIEW_REQUIRED",error=str(exc),
                   c4_qualified=False,c5_ready=False,accepted_certification_checks_added=0,cumulative_successful_checks=1293)
        try:
            require(digest(backup)==OLD_FRONT,"Exact rollback backup changed")
            if attempted and digest(front)==NEW_FRONT:atomic_write(front,backup.read_bytes(),True)
            require(digest(front)==OLD_FRONT,"Unexpected frontend fingerprint: refusing to overwrite")
            verify_pins(root)
            rec.update(state="ROLLED_BACK" if attempted else "UNCHANGED",installed_frontend_sha256=OLD_FRONT,
                       protected_files=PROTECTED,application_files_modified=0)
            print("[PASS] Certified C3 source preserved; diagnostic evidence retained",flush=True)
        except BaseException as roll:
            rec["error"]+="; rollback verification: "+str(roll)
            print("[REVIEW] Rollback verification failed:",roll,flush=True)
        write_journal(journal,rec)
        if report.exists():atomic_write(report,(json.dumps(rec,indent=2,ensure_ascii=True)+"\n").encode())
        else:write_json_new(report,rec)
        print("C4: REVIEW REQUIRED | C5: BLOCKED | Accepted checks: 1293")
        print("REPORT:",report,flush=True)
        return 1
    print("="*72)
    print("C4 SAFE RECOVERY RESOLUTION: PASS")
    print("Full Editor browser: 12/12 | Native disk protection: 5/5")
    print("Accepted new C4 checks:",rec["accepted_certification_checks_added"])
    print("Cumulative accepted checks:",rec["cumulative_successful_checks"])
    print("C5: READY (not executed) | PRODUCTION ACTIVATION: NO-GO")
    print("REPORT:",report,flush=True)
    return 0

if __name__=="__main__":
    try:
        raise SystemExit(parent(Path.cwd().resolve()))
    except Exception as exc:
        print("[REVIEW]",str(exc),flush=True)
        print("C4 qualification not accepted. Production activation: NO-GO.",flush=True)
        raise SystemExit(1)
