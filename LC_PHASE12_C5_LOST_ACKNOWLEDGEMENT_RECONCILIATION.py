"""LinkCraftor 12.11C5: source-bound, fail-closed qualification and installation.
Actual Windows Edge plus native transaction and disk evidence required.
No production activation; fictional test sessions only.
"""
from pathlib import Path
from datetime import datetime, timezone
import base64,hashlib,json,os,sys,zlib,subprocess,traceback

OLD_FRONT = 'fe8e2af9e67480722b5ff92b1e9d5cb7e3129430eda6d21a42e9cfbbd1cb29db'
OLD_BACK = '1812678a4c9449ea118a0a9018161d4c6e541bd36ea562a4c418c7904bb78630'
NEW_FRONT = '7e21f9811dffa92fb99d6872d0293cbc8f38bd843352b7c80a02e3fb64bf15cd'
NEW_BACK = '785295a618867edd70699f17e8f438a9dac45077e693c6ad377efcc50bf2817a'
FRONT_REL = 'frontend/public/assets/js/app.js'
BACK_REL = 'backend/server/routes/workspace_autosave.py'
PINS = {'certification_reports/phase12/PHASE12_11C3_R4_FINAL_QUALIFICATION_20261218_170313_975117.json': '3cf7687834d404724bc6c2e3b0db25d5fdc21ac7a333e452fa23a0f56be4e412', 'certification_reports/phase12/PHASE12_11C3_R4_INSTALLATION_20261218_170313_975117/installation_journal.json': '14ee75111a37eaeb7442ce0412568e43d95a4080b36fee9e02141c6af5db84de', 'certification_reports/phase12/PHASE12_11C3_R3_INSTALLATION_20261218_161022_703733/legacy.json': '1aaf1eac1d1e175b529b41d1f52539da550cf591e3261289309c1f3d3455b3d6', 'certification_reports/phase12/PHASE12_11C3_R4_INSTALLATION_20261218_170313_975117/no_legacy.json': 'b9f4dbf229b69bc4aaa4616c82bde89dffd1606c21ce0e863cb8bd65717451be', 'frontend/public/assets/js/app.js': 'd898ef2be36ba45a8dd7788af983db30a55c781977c8f6e722241685e7072215', 'backend/server/routes/workspace_autosave.py': '1812678a4c9449ea118a0a9018161d4c6e541bd36ea562a4c418c7904bb78630', 'frontend/public/index.html': 'e4fcd4e62cd514d4f4a39def38882835d6038fd141f459e15eb4023735359270', 'frontend/public/assets/js/sidebar/docinfo.js': 'afeb5ed04fc6fb25c952679d8c5b25320335974be3cd860b8af5c8e73c1cbc19', 'backend/server/stores/workspace_session_store.py': '6e565dc5774916b5d28cdbca91bead0d0a3490fe47cf8e25e0b1abb7793c07e7'}
PROTECTED = {'backend/server/routes/files.py': 'ded543bfe049714de5b801250331135db583a4aadc00802c4b14ec6327dabd20', 'backend/server/stores/workspace_session_store.py': '6e565dc5774916b5d28cdbca91bead0d0a3490fe47cf8e25e0b1abb7793c07e7', 'frontend/public/assets/js/features/il-modal.js': 'eece24760a8d82ca5dd2fdc09abcbd2f5998d13807dfe21a1a3c752aec08ec69', 'frontend/public/assets/js/ui/rejections.js': '5579b79edcb1dc2fa98c6a1a8ad8bda904eb3e618181475ef23fbfab2cee6cef', 'frontend/public/assets/js/app/api.js': '2762b5783c3aae1c41a2d74da0646216db0b1bf5135b835fdba6bf23af563eb2', 'frontend/public/index.html': 'e4fcd4e62cd514d4f4a39def38882835d6038fd141f459e15eb4023735359270', 'backend/server/pipelines/connect_domain/four_pipeline_activation_coordinator.py': '7f1fc58d1e7f64408b1fefb0d2b0bbfe9a001f7cef6bcffb30c0e5bae161d418', 'backend/server/routes/workspace_autosave.py': '1812678a4c9449ea118a0a9018161d4c6e541bd36ea562a4c418c7904bb78630', 'frontend/public/assets/js/app.js': 'd898ef2be36ba45a8dd7788af983db30a55c781977c8f6e722241685e7072215', 'frontend/public/assets/js/sidebar/docinfo.js': 'afeb5ed04fc6fb25c952679d8c5b25320335974be3cd860b8af5c8e73c1cbc19'}
C4_SCRIPT_HASH = '47dea0f768482d2026b522691bdb72a1ae374effdd56636e69667933d13abb07'
C4_REPORT = 'certification_reports/phase12/PHASE12_11C4_SAFE_RECOVERY_RESOLUTION_20261218_205207_594895.json'
C4_FOLDER = 'certification_reports/phase12/PHASE12_11C4_INSTALLATION_20261218_205207_594895'
BOOTSTRAP = '\n<script>\n(()=>{\n  const nativeFetch=window.fetch.bind(window);\n\n  window.LINKCRAFTOR_API_BASE=location.origin;\n\n  const T=window.__LC_INTEGRITY_GATE={\n    requests:[],\n    alerts:[],\n    errors:[],\n    previewGate:null,\n    nativePreview:false,\n    previewRequests:[]\n  };\n\n  // Harness-only telemetry; never grants lifecycle or write authority.\n  T.boot=(stage,detail="")=>{\n    try {\n      void nativeFetch("/__gate",{\n        method:"POST",headers:{"Content-Type":"application/json"},\n        body:JSON.stringify({type:"boot",stage,detail:String(detail).slice(0,2000),\n          readyState:document.readyState})\n      }).catch(e=>console.warn("LC boot report failed",String(e)));\n    }catch(e){console.warn("LC boot report failed",String(e));}\n  };\n  T.boot("bootstrap_enter",location.origin);\n  document.addEventListener("DOMContentLoaded",()=>T.boot("dom_content_loaded"));\n  window.addEventListener("load",()=>T.boot("window_load"));\n  window.addEventListener("error",e=>{\n    const target=e.target;\n    T.boot("browser_error",e.error?.stack || e.message || target?.src || target?.href || "resource load error");\n  },true);\n  window.addEventListener("unhandledrejection",e=>T.boot("browser_rejection",e.reason?.stack || e.reason));\n  window.alert=value=>T.alerts.push(String(value));\n  window.confirm=()=>true;\n\n  window.addEventListener("error",e=>{\n    if(e.error){\n      T.errors.push(String(e.error.stack||e.error));\n    }\n  });\n\n  window.addEventListener("unhandledrejection",e=>{\n    T.errors.push(String(e.reason?.stack||e.reason));\n  });\n\n  const respond=(data,status=200)=>new Response(\n    JSON.stringify(data),\n    {\n      status,\n      headers:{"Content-Type":"application/json"}\n    }\n  );\n\n  T.read=async ctx=>{\n\n    const response=await nativeFetch(\n      "/api/workspace/saved-session?"+\n      new URLSearchParams(ctx)\n    );\n\n    if(!response.ok){\n      throw Error("Native read HTTP "+response.status);\n    }\n\n    return response.json();\n  };\n\n  // Test-only independent native writer; never used by application autosave.\n  T.externalAdvance=async(ctx,expectedRevision)=>{\n    const response=await nativeFetch("/__c3_native",{\n      method:"POST",headers:{"Content-Type":"application/json"},\n      body:JSON.stringify({...ctx,expected_revision:expectedRevision})\n    });\n    return {status:response.status,body:await response.json()};\n  };\n\n  T.report=async body=>{\n\n    const response=await nativeFetch("/__gate",{\n      method:"POST",\n      headers:{"Content-Type":"application/json"},\n      body:JSON.stringify(body)\n    });\n\n    if(!response.ok){\n      throw Error("Gate reporting failed");\n    }\n  };\n\n  window.fetch=async(input,options={})=>{\n\n    const url=new URL(\n      typeof input==="string"?input:input.url,\n      location.origin\n    );\n\n    const path=url.pathname;\n\n    if(path==="/api/workspace/autosave"){\n\n      const record={\n        payload:JSON.parse(options.body),\n        status:null\n      };\n\n      T.requests.push(record);\n\n      const forwarded={...options,headers:new Headers(options.headers||{})};\n      forwarded.headers.set("X-LC-C2B-Test-Phase",\n        window.__LC_C2B_CRASH_EVIDENCE ? "restart" : "first");\n      const response=await nativeFetch(path,forwarded);\n      record.status=response.status;\n\n      return response;\n    }\n\n    if(path==="/api/workspace/autosave-receipt"){return nativeFetch(path,options);}\n    if(path==="/api/workspace/saved-session"){\n\n      return nativeFetch(path+url.search,options);\n    }\n\n    if(path==="/api/files/preview"){\n      T.previewRequests.push(path+url.search);\n\n\n      if(T.nativePreview){\n\n        return nativeFetch(\n          path+url.search,options\n        );\n      }\n\n      const id=url.searchParams.get("doc_id");\n\n      const current=window.LC_getDocsSnapshot?.()\n        ?.find(d=>(d.doc_id||d.docId||d.document_id)===id);\n\n      if(!current){\n        return respond({ok:false},404);\n      }\n\n      const doc=JSON.parse(JSON.stringify(current));\n\n      const held=T.previewGate;\n\n      if(held && !held.entered){\n\n        held.entered=true;\n\n        await held.promise;\n\n        held.delivered=true;\n      }\n\n      return respond({\n        ...doc,\n        doc:{...doc},\n        ok:true\n      });\n    }\n\n    if(path.startsWith("/api/")){\n\n      const workspace_id=\n        url.searchParams.get("workspace_id")||\n        window.LC_WORKSPACE_ID||"";\n\n      return respond({\n        ok:true,\n        workspace_id,\n        status:"connected",\n        connected:true,\n        count:0,\n        total:0,\n        items:[],\n        rows:[],\n        urls:[],\n        files:[],\n        documents:[],\n        imported_urls:[],\n        draft_topics:[],\n        decisions:[],\n        state:{\n          workspace_id,\n          last_reload_at:null\n        },\n        result:{\n          ok:true,\n          workspace_id,\n          processed:0,\n          failed:0,\n          remaining:0\n        }\n      });\n    }\n\n    if(url.origin!==location.origin){\n      return respond({ok:false},403);\n    }\n\n    return nativeFetch(input,options);\n  };\n})();\n</script>\n'
C4_SUITE = ';(async()=>{\nconst T=window.__LC_INTEGRITY_GATE;\nT.boot("suite_enter");\nconst checks=[], diagnostics={};\nconst eq=lcPhase12DurableEqualV1;\nconst copy=lcPhase12DurableCopyV1;\nconst ctx=()=>lcPhase12ReadLifecycleV2();\nconst bridge=()=>lcPhase12GetLiveBridgeV2();\nconst state=()=>bridge()?.inspect();\nconst store=lcPhase12DurableStoreV1();\nconst same=lcPhase12SameLifecycleV2;\nconst delay=ms=>new Promise(r=>setTimeout(r,ms));\nfunction require(x,msg){if(!x)throw Error(msg);}\nasync function until(fn,timeout=10000){\n  const end=Date.now()+timeout;\n  while(Date.now()<end){if(await fn())return;await delay(50);}\n  throw Error("Timed out waiting for protected operation");\n}\nasync function check(name,fn){\n  try{\n    await fn();checks.push({name,status:"PASS"});\n    await T.report({type:"check",name,status:"PASS"});\n  }catch(e){\n    const item={name,status:"FAIL",error:String(e.stack||e)};\n    checks.push(item);await T.report({type:"check",...item});throw e;\n  }\n}\nfunction button(id){const b=document.getElementById(id);require(b,"Missing button "+id);return b;}\nconst pick=writer=>Array.from(document.querySelectorAll("[data-recovery-writer]")).find(x=>x.dataset.recoveryWriter===writer);\nasync function restore(target){\n  await window.LC_openWorkspaceFileInEditor(target.workspace_id,target.session_id);\n  require(same(ctx(),target)&&state()?.confirmed===true&&!state().pending&&!state().conflict,\n    "Native restore failed: "+JSON.stringify({ctx:ctx(),target,state:state(),alerts:T.alerts}));\n  return T.read(target);\n}\nasync function quiet(){await until(()=>!lcPhase12RuntimeV2().operation);}\nasync function checkpoint(target,label,{writer=crypto.randomUUID(),sequence=1,base=null,empty=false,identical=false}={}){\n  require(same(ctx(),target),"Fixture source identity");\n  const payload=lcPhase12CaptureSessionV2("restore_baseline",ctx());\n  payload.engine_state.reason=empty?"after_document_removal":"after_article_edit";\n  if(empty){payload.documents=[];payload.active_document_id="";}\n  else if(!identical){\n    payload.documents[0].text=label;\n    payload.documents[0].html=\'<div class="doc-root"><p>\'+label+\'</p></div>\';\n  }\n  const record={version:1,kind:"checkpoint",...target,writer_id:writer,sequence,\n    base_revision:base||state().revision,cache_key:lcPhase12RecoveryKeyV2(target),\n    raw:JSON.stringify({version:2,...target,docs:payload.documents,\n      currentIndex:empty?-1:payload.documents.findIndex(d=>d.document_id===payload.active_document_id)}),payload};\n  require((await store.put(record)).completed===true,"Strict fixture commit unavailable");\n  await lcPhase12DurableReviewOfferV1(target);return record;\n}\nasync function open(record){\n  require(pick(record.writer_id),"Scoped checkpoint button unavailable");\n  pick(record.writer_id).click();\n  await until(()=>lcPhase12DurableReviewStateV1()?.ready===true&&!lcPhase12RuntimeV2().operation);\n  require(eq(lcPhase12DurableReviewStateV1().record,record),"Selected recovery changed");\n  return lcPhase12DurableReviewStateV1();\n}\nasync function resolve(){\n  button("lcDurableRecoveryResolve").click();await quiet();\n}\nasync function back(target){\n  button("lcDurableRecoveryReturn").click();await quiet();\n  require(!lcPhase12DurableReviewStateV1()&&!lcPhase12StartupRecoveryV1()&&\n    same(ctx(),target)&&state()?.confirmed===true&&!state().pending&&!state().conflict,\n    "Native return failed: "+JSON.stringify({state:state(),panel:document.getElementById("lcDurableRecoveryReviewPanel")?.textContent}));\n  return T.read(target);\n}\nasync function stored(record){return eq(await store.read(record,record.writer_id),record);}\nfunction content(native,record){\n  const baseline=lcPhase12BuildRestoreBaselineV2(native,record);\n  return baseline.ok&&lcPhase12RecoveryEqualV1(baseline.payload,record.payload);\n}\nasync function verifyOther(target,baseline){require(eq(await T.read(target),baseline),"Foreign native session changed");}\nlet a,b,c,d,rec,foreign,staleReview;\nconst before=()=>T.requests.length;\ntry{\n await until(()=>document.readyState==="complete"&&!!viewerEl,15000);\n T.boot("editor_ready");\n await check("C4-01 Native baseline, scoped recovery and read-only boundary",async()=>{\n   a=await restore(A);b=await T.read(B);c=await T.read(C);\n   rec=await checkpoint(A,"LC_C4_RECOVERED_A");\n   staleReview=await open(rec);\n   require(state()?.recoveryReview&&state().confirmed===false&&viewerEl.textContent.includes("LC_C4_RECOVERED_A"),"Review UI not protected");\n   require((await lcPhase12ManualSaveV1()).ok===false&&(await bridge().flush()).ok===false&&\n     lcPhase12BeginTransitionV2("logout")===null&&lcPhase12BeginTransitionV2("upload")===null&&\n     (await window.LC_openWorkspaceFileInEditor(B.workspace_id,B.session_id))?.ok===false,\n     "Read-only review granted ordinary mutation authority");\n   require(before()===0&&eq(await T.read(A),a)&&await stored(rec),"Review changed native state/checkpoint");\n });\n await check("C4-02 Cancelled explicit resolution makes no native write",async()=>{\n   const old=window.confirm;window.confirm=()=>false;\n   try{await resolve();}finally{window.confirm=old;}\n   require(lcPhase12DurableReviewStateV1()===staleReview&&await stored(rec)&&\n     eq(await T.read(A),a)&&before()===0,"Cancellation changed recovery/native state");\n });\n await check("C4-03 Selected checkpoint stays protected until exact native acknowledgement",async()=>{\n   const old=window.fetch;let release=null,held=false;\n   window.fetch=async(url,options)=>{\n     const res=await old(url,options);\n     if(new URL(typeof url==="string"?url:url.url,location.href).pathname==="/api/workspace/autosave"){\n       held=true;await new Promise(r=>release=r);\n     }\n     return res;\n   };\n   try{\n     button("lcDurableRecoveryResolve").click();\n     await until(()=>held);\n     require(await stored(rec)&&lcPhase12DurableReviewStateV1()===staleReview&&\n       state()?.recoveryReview&&lcPhase12BeginTransitionV2("logout")===null,\n       "Checkpoint or review released before acknowledgement");\n     require(before()===1&&T.requests[0].payload.expected_revision===a.revision&&\n       T.requests[0].status===200,"Exact native CAS was not executed");\n     const native=await T.read(A);\n     require(content(native,rec)&&native.revision!==a.revision,"Native selected snapshot differs");\n   }finally{if(release)release();window.fetch=old;}\n   await quiet();\n   const native=await T.read(A);\n   require(!lcPhase12DurableReviewStateV1()&&!lcPhase12StartupRecoveryV1()&&\n     state()?.confirmed===true&&state().revision===native.revision&&\n     !state().pending&&!(await store.read(A,rec.writer_id))&&\n     !document.body.inert&&!viewerEl.closest("[inert]"),\n     "Acknowledged recovery did not unlock Editor or retire exact checkpoint: "+JSON.stringify(state()));\n   require((await lcPhase12C4ResolveV1(staleReview)).ok===false&&before()===1,"Detached action reused authority");\n   await verifyOther(B,b);await verifyOther(C,c);\n   diagnostics.matchingRevision=native.revision;\n });\n await check("C4-04 Recovered Editor accepts real edit and normal autosave resumes",async()=>{\n   viewerEl.innerHTML=\'<div class="doc-root"><p>LC_C4_CONTINUED_EDIT</p></div>\';\n   viewerEl.dispatchEvent(new Event("input",{bubbles:true}));\n   await until(async()=>state()?.pending&&(await store.list(A)).some(x=>x.payload.documents[0].text==="LC_C4_CONTINUED_EDIT"));\n   const r=await bridge().flush();\n   require(r.ok===true&&!state().pending,"Existing scheduler did not acknowledge continued edit");\n   await until(async()=>!(await store.list(A)).some(x=>x.payload.documents[0].text==="LC_C4_CONTINUED_EDIT"));\n   const native=await T.read(A);\n   require(native.documents.documents[0].text==="LC_C4_CONTINUED_EDIT"&&before()===2&&\n     T.requests[1].payload.expected_revision===diagnostics.matchingRevision,\n     "Continued native save used wrong revision/content");\n });\n await check("C4-05 Identical recovered content does not write or infer acknowledgement",async()=>{\n   a=await restore(A);const record=await checkpoint(A,"",{identical:true});\n   await open(record);const n=before();await resolve();\n   require(!lcPhase12DurableReviewStateV1()&&state()?.confirmed&&await stored(record)&&\n     before()===n&&eq(await T.read(A),a),"Unchanged recovery wrote or retired without evidence");\n });\n await check("C4-06 Changed selected generation cannot be committed",async()=>{\n   a=await restore(A);const record=await checkpoint(A,"LC_C4_STALE_SELECTION");\n   await open(record);const newer=copy(record);newer.sequence++;\n   newer.payload.documents[0].text="LC_C4_NEWER_SELECTION";\n   newer.payload.documents[0].html=\'<div class="doc-root"><p>LC_C4_NEWER_SELECTION</p></div>\';\n   const raw=JSON.parse(newer.raw);raw.docs=newer.payload.documents;newer.raw=JSON.stringify(raw);\n   await store.put(newer);const n=before();await resolve();\n   require(lcPhase12DurableReviewStateV1()?.resolutionBlocked===true&&await stored(newer)&&eq(await T.read(A),a)&&before()===n,\n     "Obsolete checkpoint committed");\n   await back(A);require(await stored(newer),"Newer selected generation lost during return");\n });\n await check("C4-07 Divergent review has no overwrite authority; exact JSON copy and native return",async()=>{\n   b=await restore(B);\n   foreign=await checkpoint(B,"LC_C4_DIVERGENT",{writer:rec.writer_id,base:"r1-"+"f".repeat(64)});\n   const review=await open(foreign);const n=before();\n   require(!document.getElementById("lcDurableRecoveryResolve")&&(await lcPhase12C4ResolveV1(review)).ok===false,\n     "Divergent resolution control granted write authority");\n   let jsonCopy=null,downloadName=null;\n   const urlFn=URL.createObjectURL,clickFn=HTMLAnchorElement.prototype.click;\n   URL.createObjectURL=function(blob){jsonCopy=blob.text();return urlFn.call(URL,blob);};\n   HTMLAnchorElement.prototype.click=function(){if(this.download.startsWith("LinkCraftor-recovery-"))downloadName=this.download;else clickFn.call(this);};\n   try{button("lcDurableRecoveryExport").click();await quiet();}\n   finally{URL.createObjectURL=urlFn;HTMLAnchorElement.prototype.click=clickFn;}\n   require(downloadName?.endsWith(".json")&&jsonCopy&&eq(JSON.parse(await jsonCopy),foreign)&&await stored(foreign)&&before()===n,\n     "Export did not preserve the complete selected checkpoint");\n   require(eq(await back(B),b)&&await stored(foreign),"Divergent return changed native or protected work");\n });\n await check("C4-08 Native revision changed before explicit resolution blocks write and returns latest",async()=>{\n   b=await restore(B);const record=await checkpoint(B,"LC_C4_PRECHECK_RACE");\n   await open(record);const n=before();\n   const advanced=await T.externalAdvance(B,b.revision);\n   require(advanced.status===200,"Independent native writer failed");\n   const latest=await T.read(B);\n   await resolve();\n   require(lcPhase12DurableReviewStateV1()?.resolutionBlocked===true&&await stored(record)&&\n     before()===n&&eq(await T.read(B),latest),"Fresh native revision check did not block overwrite");\n   require(eq(await back(B),latest)&&state().revision===latest.revision&&await stored(record),"Return did not bind newer native revision");\n });\n await check("C4-09 Native CAS race rejects a write after the fresh revision check",async()=>{\n   c=await restore(C);const record=await checkpoint(C,"LC_C4_CAS_RACE");\n   const review=await open(record);const n=before();const old=window.fetch;let advanced=null;\n   window.fetch=async(url,options)=>{\n     if(new URL(typeof url==="string"?url:url.url,location.href).pathname==="/api/workspace/autosave"&&!advanced){\n       advanced=await T.externalAdvance(C,c.revision);\n     }\n     return old(url,options);\n   };\n   try{await resolve();}finally{window.fetch=old;}\n   const latest=await T.read(C);\n   require(advanced?.status===200&&before()===n+1&&T.requests[n].status===409&&\n     lcPhase12DurableReviewStateV1()===review&&review.resolutionBlocked&&await stored(record)&&\n     latest.revision===advanced.body.revision&&latest.documents.documents[0].text==="LC_C4_INDEPENDENT_C Article 1",\n     "Native CAS race was not safely rejected");\n   require((await lcPhase12C4ResolveV1(review)).ok===false&&before()===n+1,"Unsafe retry accepted");\n   require(eq(await back(C),latest)&&state().revision===latest.revision&&await stored(record),"Conflict return did not refresh native binding");\n });\n await check("C4-10 Failed response retains checkpoint and disables blind retry",async()=>{\n   c=await restore(C);const record=await checkpoint(C,"LC_C4_FAILED_SAVE");\n   const review=await open(record);const n=before();const old=window.fetch;\n   let rejected=0;\n   window.fetch=async(url,options)=>{\n     if(new URL(typeof url==="string"?url:url.url,location.href).pathname==="/api/workspace/autosave"){\n       rejected++;return new Response(JSON.stringify({ok:false}),{status:503});\n     }\n     return old(url,options);\n   };\n   try{await resolve();}finally{window.fetch=old;}\n   require(rejected===1&&before()===n&&review.resolutionBlocked&&\n     lcPhase12DurableReviewStateV1()===review&&await stored(record)&&eq(await T.read(C),c),\n     "Failed request promoted or retired recovery");\n   require((await lcPhase12C4ResolveV1(review)).ok===false,"Blind retry allowed");\n   require(eq(await back(C),c)&&await stored(record),"Failed-save return did not protect work");\n });\n await check("C4-11 Newer generation arriving before retirement remains intact",async()=>{\n   b=await restore(B);const record=await checkpoint(B,"LC_C4_ACK_SELECTED");\n   const review=await open(record);const n=before();let newer=copy(record);\n   newer.sequence++;\n   newer.payload.documents[0].text="LC_C4_ACK_NEWER";\n   newer.payload.documents[0].html=\'<div class="doc-root"><p>LC_C4_ACK_NEWER</p></div>\';\n   const raw=JSON.parse(newer.raw);raw.docs=newer.payload.documents;newer.raw=JSON.stringify(raw);\n   const old=window.fetch;\n   window.fetch=async(url,options)=>{\n     const res=await old(url,options);\n     if(new URL(typeof url==="string"?url:url.url,location.href).pathname==="/api/workspace/autosave"){\n       require(res.ok,"Selected save rejected");await store.put(newer);\n     }\n     return res;\n   };\n   try{await resolve();}finally{window.fetch=old;}\n   const native=await T.read(B);\n   require(!lcPhase12DurableReviewStateV1()&&state()?.confirmed===true&&content(native,record)&&\n     before()===n+1&&await stored(newer)&&await stored(foreign),\n     "Acknowledgement retired newer or foreign checkpoint");\n });\n await check("C4-12 Explicit intentional empty recovery preserves canonical deletion authority",async()=>{\n   a=await restore(A);\n   const invalid=await checkpoint(A,"",{empty:true});\n   invalid.sequence++;\n   invalid.payload.engine_state.reason="after_article_edit";\n   await store.put(invalid);await lcPhase12DurableReviewOfferV1(A);\n   await open(invalid);const initialCount=before();await resolve();\n   require(lcPhase12DurableReviewStateV1()&&before()===initialCount&&\n     await stored(invalid)&&eq(await T.read(A),a),"Unqualified empty collection obtained write authority");\n   await back(A);\n   const record=await checkpoint(A,"",{empty:true});\n   await open(record);const n=before();await resolve();\n   const native=await T.read(A);\n   require(!lcPhase12DurableReviewStateV1()&&state()?.confirmed&&\n     native.documents.documents.length===0&&native.documents.active_document_id===""&&\n     before()===n+1&&!(await store.read(A,record.writer_id)),\n     "Intentional empty snapshot was not safely confirmed");\n });\n diagnostics.final={A:await T.read(A),B:await T.read(B),C:await T.read(C)};\n diagnostics.recoveryInventory={A:await store.list(A),B:await store.list(B),C:await store.list(C)};\n await T.report({type:"complete",status:"PASS",checks,diagnostics,requests:T.requests,errors:T.errors,\n   alerts:T.alerts,previewRequests:T.previewRequests});\n}catch(e){\n await T.report({type:"complete",status:"FAIL",checks,diagnostics,requests:T.requests,errors:T.errors,\n   alerts:T.alerts,previewRequests:T.previewRequests,error:String(e.stack||e),state:state(),context:ctx(),\n   panel:document.getElementById("lcDurableRecoveryReviewPanel")?.textContent});\n}\n})();\n'
C4_NAMES = ['C4-01 Native baseline, scoped recovery and read-only boundary', 'C4-02 Cancelled explicit resolution makes no native write', 'C4-03 Selected checkpoint stays protected until exact native acknowledgement', 'C4-04 Recovered Editor accepts real edit and normal autosave resumes', 'C4-05 Identical recovered content does not write or infer acknowledgement', 'C4-06 Changed selected generation cannot be committed', 'C4-07 Divergent review has no overwrite authority; exact JSON copy and native return', 'C4-08 Native revision changed before explicit resolution blocks write and returns latest', 'C4-09 Native CAS race rejects a write after the fresh revision check', 'C4-10 Failed response retains checkpoint and disables blind retry', 'C4-11 Newer generation arriving before retirement remains intact', 'C4-12 Explicit intentional empty recovery preserves canonical deletion authority']
C4_DISK = ['Fictional native writes confined to selected sessions', 'Exact native revision receipts and race rejection', 'Independent writer evidence and untouched session preserved', 'Final browser snapshots equal actual native disk reads', 'No native original-preview requests or unintended browser errors']
C5_SUITE = ';(async()=>{\nconst T=window.__LC_INTEGRITY_GATE;\nT.boot("suite_enter");\nconst checks=[], diagnostics={};\nconst eq=lcPhase12DurableEqualV1;\nconst copy=lcPhase12DurableCopyV1;\nconst ctx=()=>lcPhase12ReadLifecycleV2();\nconst bridge=()=>lcPhase12GetLiveBridgeV2();\nconst state=()=>bridge()?.inspect();\nconst store=lcPhase12DurableStoreV1();\nconst same=lcPhase12SameLifecycleV2;\nconst delay=ms=>new Promise(r=>setTimeout(r,ms));\nfunction require(x,msg){if(!x)throw Error(msg);}\nasync function until(fn,timeout=10000){\n  const end=Date.now()+timeout;\n  while(Date.now()<end){if(await fn())return;await delay(50);}\n  throw Error("Timed out waiting for protected operation");\n}\nasync function check(name,fn){\n  try{\n    await fn();checks.push({name,status:"PASS"});\n    await T.report({type:"check",name,status:"PASS"});\n  }catch(e){\n    const item={name,status:"FAIL",error:String(e.stack||e)};\n    checks.push(item);await T.report({type:"check",...item});throw e;\n  }\n}\nfunction button(id){const b=document.getElementById(id);require(b,"Missing button "+id);return b;}\nconst pick=writer=>Array.from(document.querySelectorAll("[data-recovery-writer]")).find(x=>x.dataset.recoveryWriter===writer);\nasync function restore(target){\n  await window.LC_openWorkspaceFileInEditor(target.workspace_id,target.session_id);\n  require(same(ctx(),target)&&state()?.confirmed===true&&!state().pending&&!state().conflict,\n    "Native restore failed: "+JSON.stringify({ctx:ctx(),target,state:state(),alerts:T.alerts}));\n  return T.read(target);\n}\nasync function quiet(){await until(()=>!lcPhase12RuntimeV2().operation);}\nasync function checkpoint(target,label,{writer=crypto.randomUUID(),sequence=1,base=null,empty=false,identical=false}={}){\n  require(same(ctx(),target),"Fixture source identity");\n  const payload=lcPhase12CaptureSessionV2("restore_baseline",ctx());\n  payload.engine_state.reason=empty?"after_document_removal":"after_article_edit";\n  if(empty){payload.documents=[];payload.active_document_id="";}\n  else if(!identical){\n    payload.documents[0].text=label;\n    payload.documents[0].html=\'<div class="doc-root"><p>\'+label+\'</p></div>\';\n  }\n  const record={version:1,kind:"checkpoint",...target,writer_id:writer,sequence,\n    base_revision:base||state().revision,cache_key:lcPhase12RecoveryKeyV2(target),\n    raw:JSON.stringify({version:2,...target,docs:payload.documents,\n      currentIndex:empty?-1:payload.documents.findIndex(d=>d.document_id===payload.active_document_id)}),payload};\n  require((await store.put(record)).completed===true,"Strict fixture commit unavailable");\n  await lcPhase12DurableReviewOfferV1(target);return record;\n}\nasync function open(record){\n  require(pick(record.writer_id),"Scoped checkpoint button unavailable");\n  pick(record.writer_id).click();\n  await until(()=>lcPhase12DurableReviewStateV1()?.ready===true&&!lcPhase12RuntimeV2().operation);\n  require(eq(lcPhase12DurableReviewStateV1().record,record),"Selected recovery changed");\n  return lcPhase12DurableReviewStateV1();\n}\nasync function resolve(){\n  button("lcDurableRecoveryResolve").click();await quiet();\n}\nasync function back(target){\n  button("lcDurableRecoveryReturn").click();await quiet();\n  require(!lcPhase12DurableReviewStateV1()&&!lcPhase12StartupRecoveryV1()&&\n    same(ctx(),target)&&state()?.confirmed===true&&!state().pending&&!state().conflict,\n    "Native return failed: "+JSON.stringify({state:state(),panel:document.getElementById("lcDurableRecoveryReviewPanel")?.textContent}));\n  return T.read(target);\n}\nasync function stored(record){return eq(await store.read(record,record.writer_id),record);}\nfunction content(native,record){\n  const baseline=lcPhase12BuildRestoreBaselineV2(native,record);\n  return baseline.ok&&lcPhase12RecoveryEqualV1(baseline.payload,record.payload);\n}\nasync function verifyOther(target,baseline){require(eq(await T.read(target),baseline),"Foreign native session changed");}\nlet a,b,c,live,delayed,reviewRecord,oldReceipt,reviewRecord2,latestRecord;\nconst before=()=>T.requests.length;\nconst pathname=url=>new URL(typeof url==="string"?url:url.url,location.href).pathname;\nconst lookup=r=>lcPhase12C5LookupV1((url,init)=>window.fetch(url,init),r);\nasync function edit(label){\n viewerEl.innerHTML=\'<div class="doc-root"><p>\'+label+\'</p></div>\';\n viewerEl.dispatchEvent(new Event("input",{bubbles:true}));\n let record;\n await until(async()=>{record=(await store.list(ctx())).find(r=>r.payload.documents[0]?.text===label);return state()?.pending&&!!record;});\n return record;\n}\nasync function reconcile(){\n button("lcDurableRecoveryReconcile").click();await quiet();\n}\nasync function lose(label,{blockLookup=false,explicit=false}={}){\n const old=window.fetch;let lost=0,blocked=0;\n window.fetch=async(url,options)=>{\n  const path=pathname(url);\n  if(path==="/api/workspace/autosave"){\n    const response=await old(url,options);\n    require(response.ok,"Native commit did not succeed before acknowledgement was lost");\n    lost++;throw new TypeError("C5 simulated lost acknowledgement after real native commit: "+label);\n  }\n  if(path==="/api/workspace/autosave-receipt"&&blockLookup){\n    blocked++;throw new TypeError("C5 simulated temporarily unavailable receipt lookup");\n  }\n  return old(url,options);\n };\n try{\n   if(explicit)await resolve();\n   else await bridge().flush();\n }finally{window.fetch=old;}\n require(lost===1&&(!blockLookup||blocked>=1),"Exact post-commit loss was not exercised");\n}\ntry{\n await until(()=>document.readyState==="complete"&&!!viewerEl,15000);\n T.boot("editor_ready");\n await check("C5-01 Equal content without a committed checkpoint receipt cannot retire recovery",async()=>{\n   a=await restore(A);b=await T.read(B);c=await T.read(C);\n   const record=await checkpoint(A,"",{identical:true});\n   await open(record);const n=before();await reconcile();\n   require(lcPhase12DurableReviewStateV1()?.record.writer_id===record.writer_id&&await stored(record)&&\n     before()===n&&eq(await T.read(A),a),"Unproven equal content inferred an acknowledgement");\n   await back(A);\n });\n await check("C5-02 Normal autosave recovers a lost acknowledgement by exact read-only proof",async()=>{\n   const n=before();live=await edit("LC_C5_LIVE_COMMITTED");\n   await lose("normal");\n   await until(async()=>!state()?.pending&&!(await store.read(A,live.writer_id)));\n   const after=await T.read(A);\n   require(before()===n+1&&T.requests[n].status===200&&\n     T.requests[n].payload.checkpoint_writer_id===live.writer_id&&\n     T.requests[n].payload.checkpoint_sequence===live.sequence&&\n     state().revision===after.revision&&content(after,live),"Exact lost live acknowledgement not reconciled");\n   oldReceipt=await lookup(live);\n   require(oldReceipt?.revision===after.revision&&oldReceipt.previous_revision===a.revision,"Durable receipt mismatch");\n   await verifyOther(B,b);await verifyOther(C,c);\n });\n await check("C5-03 Unavailable verification retains committed and pending state; retry verifies before writing",async()=>{\n   const baseline=await T.read(A),n=before();\n   delayed=await edit("LC_C5_DELAYED_PROOF");\n   await lose("temporarily unavailable",{blockLookup:true});\n   const committed=await T.read(A);\n   require(before()===n+1&&state()?.pending===true&&state().revision===baseline.revision&&\n     await stored(delayed)&&content(committed,delayed),"Unconfirmed save discarded pending or committed state");\n   const retry=await bridge().flush();\n   require(retry.ok===true&&before()===n+1,"Retry sent a duplicate native write");\n   await until(async()=>!state()?.pending&&!(await store.read(A,delayed.writer_id)));\n   require(state().revision===committed.revision&&eq(await T.read(A),committed),"Receipt retry changed native files");\n   require(await lookup(live)===null,"Superseded receipt incorrectly retained current authority");\n });\n await check("C5-04 Newer edit in flight is rebased only after exact recovered acknowledgement",async()=>{\n   const n=before(),first=await edit("LC_C5_INFLIGHT_OLDER");\n   const old=window.fetch;let release,held=false,finished;\n   window.fetch=async(url,init)=>{\n     const res=await old(url,init);\n     if(pathname(url)==="/api/workspace/autosave"){\n       require(res.ok,"Older native commit failed");held=true;\n       await new Promise(r=>release=r);throw new TypeError("C5 lost older acknowledgement");\n     }\n     return res;\n   };\n   try{\n     finished=bridge().flush();\n     await until(()=>held);\n     latestRecord=await edit("LC_C5_INFLIGHT_NEWER");\n     require(latestRecord.sequence>first.sequence&&await stored(latestRecord),"Newer edit not durably protected");\n     release();release=null;await finished;\n   }finally{if(release)release();window.fetch=old;if(finished)await finished;}\n   const committed=await T.read(A);\n   await until(async()=>{const r=await store.read(A,latestRecord.writer_id);return r?.sequence>latestRecord.sequence&&r.base_revision===committed.revision;});\n   const rebased=await store.read(A,latestRecord.writer_id);\n   require(state()?.pending&&rebased.payload.documents[0].text==="LC_C5_INFLIGHT_NEWER"&&before()===n+1,\n     "Older acknowledgement retired or overwrote newer pending edit");\n   require((await bridge().flush()).ok===true&&before()===n+2&&\n     T.requests[n+1].payload.expected_revision===committed.revision,"Newer edit did not use reconciled CAS base");\n   await until(async()=>!(await store.read(A,latestRecord.writer_id)));\n   require((await T.read(A)).documents.documents[0].text==="LC_C5_INFLIGHT_NEWER","Newer document not committed");\n });\n await check("C5-05 Explicit recovery commit with lost response survives return and fresh review",async()=>{\n   b=await restore(B);\n   reviewRecord=await checkpoint(B,"LC_C5_REVIEW_COMMITTED");\n   await open(reviewRecord);\n   const n=before();await lose("review",{blockLookup:true,explicit:true});\n   const committed=await T.read(B);\n   require(lcPhase12DurableReviewStateV1()?.resolutionBlocked===true&&await stored(reviewRecord)&&\n     content(committed,reviewRecord)&&before()===n+1,"Lost explicit acknowledgement did not protect review");\n   await back(B);require(await stored(reviewRecord),"Return retired unconfirmed checkpoint");\n   await restore(C);await restore(B);await open(reviewRecord);\n   await reconcile();\n   require(!lcPhase12DurableReviewStateV1()&&state()?.confirmed&&state().revision===committed.revision&&\n     !(await store.read(B,reviewRecord.writer_id))&&before()===n+1&&eq(await T.read(B),committed),\n     "Fresh scoped review failed to reconcile exact persisted commit");\n });\n await check("C5-06 Wrong writer, generation, payload and foreign identity cannot obtain receipt",async()=>{\n   const verified=await lookup(reviewRecord);\n   require(verified?.checkpoint_receipt_verified===true,"Exact proof unexpectedly unavailable");\n   const wrongWriter=copy(reviewRecord);wrongWriter.writer_id=crypto.randomUUID();\n   const wrongSequence=copy(reviewRecord);wrongSequence.sequence++;\n   const wrongPayload=copy(reviewRecord);wrongPayload.payload.title+=" DIFFERENT";\n   const wrongScope=copy(reviewRecord);Object.assign(wrongScope,C);Object.assign(wrongScope.payload,C);\n   wrongScope.cache_key=lcPhase12RecoveryKeyV2(C);\n   const wrongRaw=JSON.parse(wrongScope.raw);Object.assign(wrongRaw,C);wrongScope.raw=JSON.stringify(wrongRaw);\n   const n=before();\n   require(await lookup(wrongWriter)===null&&await lookup(wrongSequence)===null&&\n     await lookup(wrongPayload)===null&&await lookup(wrongScope)===null&&before()===n,\n     "Foreign or mismatched checkpoint acquired proof");\n   await verifyOther(C,c);\n });\n await check("C5-07 Later independent native revision invalidates current proof without overwriting recovery",async()=>{\n   const current=await T.read(B),n=before();\n   const retained=copy(reviewRecord);retained.writer_id=crypto.randomUUID();\n   await store.put(retained);\n   const advanced=await T.externalAdvance(B,current.revision);\n   require(advanced.status===200&&await lookup(reviewRecord)===null,"Older proof survived independent revision");\n   await restore(B);await open(retained);await reconcile();\n   require(lcPhase12DurableReviewStateV1()&&await stored(retained)&&before()===n,"Divergent recovery was retired");\n   await back(B);\n });\n await check("C5-08 A generation changed during reconciliation is never retired",async()=>{\n   await restore(C);\n   reviewRecord2=await checkpoint(C,"LC_C5_RACE_COMMITTED");\n   await open(reviewRecord2);await lose("race",{blockLookup:true,explicit:true});\n   const native=await T.read(C),n=before(),old=window.fetch;\n   const next=copy(reviewRecord2);next.sequence++;next.payload.title+=" NEWER";\n   let changed=false;\n   window.fetch=async(url,options)=>{\n     const response=await old(url,options);\n     if(pathname(url)==="/api/workspace/autosave-receipt"){\n       require(response.ok,"Expected exact proof unavailable");\n       await store.put(next);changed=true;\n     }\n     return response;\n   };\n   try{await reconcile();}finally{window.fetch=old;}\n   require(changed&&lcPhase12DurableReviewStateV1()&&await stored(next)&&before()===n&&eq(await T.read(C),native),\n     "Changed generation was incorrectly retired or promoted");\n   await back(C);\n });\n await check("C5-09 Intentional empty recovery has exact commit proof and no duplicate write",async()=>{\n   await restore(A);\n   const r=await checkpoint(A,"",{empty:true});await open(r);const n=before();\n   await lose("intentional empty",{explicit:true});\n   const native=await T.read(A);\n   require(!lcPhase12DurableReviewStateV1()&&!native.documents.documents.length&&\n     before()===n+1&&!(await store.read(A,r.writer_id))&&state().revision===native.revision,\n     "Intentional empty acknowledgement not reconciled safely");\n });\n diagnostics.final={A:await T.read(A),B:await T.read(B),C:await T.read(C)};\n diagnostics.recoveryInventory={A:await store.list(A),B:await store.list(B),C:await store.list(C)};\n await T.report({type:"complete",status:"PASS",checks,diagnostics,requests:T.requests,errors:T.errors,alerts:T.alerts,previewRequests:T.previewRequests});\n}catch(e){\n await T.report({type:"complete",status:"FAIL",checks,diagnostics,requests:T.requests,errors:T.errors,alerts:T.alerts,previewRequests:T.previewRequests,error:String(e.stack||e),state:state(),context:ctx(),panel:document.getElementById("lcDurableRecoveryReviewPanel")?.textContent});\n}\n})();\n'
C5_NAMES = ['C5-01 Equal content without a committed checkpoint receipt cannot retire recovery', 'C5-02 Normal autosave recovers a lost acknowledgement by exact read-only proof', 'C5-03 Unavailable verification retains committed and pending state; retry verifies before writing', 'C5-04 Newer edit in flight is rebased only after exact recovered acknowledgement', 'C5-05 Explicit recovery commit with lost response survives return and fresh review', 'C5-06 Wrong writer, generation, payload and foreign identity cannot obtain receipt', 'C5-07 Later independent native revision invalidates current proof without overwriting recovery', 'C5-08 A generation changed during reconciliation is never retired', 'C5-09 Intentional empty recovery has exact commit proof and no duplicate write']
C5_DISK = ['Fictional native writes confined to selected sessions', 'Exact native revision receipts and race rejection', 'Independent writer evidence and untouched session preserved', 'Final browser snapshots equal actual native disk reads', 'No native original-preview requests or unintended browser errors', 'Exact receipt lookups read-only; matching and rejected proofs observed']
TX_NAMES = ['C5-T01 Exact committed proof retained and lookup leaves disk unchanged', 'C5-T02 Uncommitted ready marker cannot authorize acknowledgement', 'C5-T03 Transaction recovery restores exact prior receipt, never interrupted proof', 'C5-T04 Invalid generation rejected without mutation']
EDITS64 = 'eNrlWwtTG0cS/iuDfJXadYnlcTg5iyg+guWECwYXYFx3iKiG3RHasNpV9gHosP77dc97X5JwHndVh6uMtDvT09PPr3uGp844TeKcxUGnR66uOgR+/CTOcpIyn4WzvE8faJiTGUuzMMudGZ1HCQ26eVowd7/TJWvPgLdJGsCc6y4R69D0tpiyOM+utq83+v1hJyhSehOxEQ69Z+l8xB5nSZoPO2qd9WeQr74axutNwQ+xH0YM1pG8RSwnyU3G0nsWnMldxUUU7Q9jpDouYj8Pk5jcsvyYxkywt2QSIVtb5ICMKawSgJyyGQiMkTAjcZITql74yXQa5h75ibEZySeMsEfqw/s8Z9NZzgJJ6JbFLKWcgTAmUzZN0jkZJymJkuSumJEbBl8YofGcZHTKNq3xKcvTuYd0hMpgIyzNaRj3Y/ZA3tOZ47btUastHDuwgyQq8HW/3+em8CSkTdolgD+wfJHGZMxyf3I0nUVOkUbdMA5zVw5ZKE2XFgFlknw+Y8mYlFYedpKbX5gP6n7e+pH/YUIztrN7+OoE5HLPPqVhzi53HM1YVzHWNQt2tbAMt1ooygOEZqULNO9TzIUN5imNs2mYZXKLaraX3LlPVdeShO05b7wMDPuM+5Xa4Rsiln7OFm2aFklrv4p6j/wOG+Myo9k89o2RaXbfCu88Y/chezjj6gKmhTieN0e7dX9Mo4x1MxaBqaBh4DBuF4oZzvRGyl+Qz5+J/OiljAZzNC2xM2k9UjVLpuADsz5KoLw4xCEx3G0grk2qMVThoGEHp5joa1Z6Q5bHN1DgaqqagTT3JvMAI0d8y71c67hZ9AezWTQHyUc0Z1numcDPJeNjmnnMDdsYL2dpkoxtH+V+L/k1Ti2cIMshrAX9ioFLFs7xJZoKV4FTXrSrtYOG7T2gL6SjMHB1ZEBtVkkOfi1oBCTFumUarvYJApE6TR4IBtBBmiapM+ycS3UTJWM7ZvsTGt9CMO+Y1YUYap57zOM5cGDcrP/dQxgHyYPHXdA87womDUmdkifMv/tCqQmabeLiTKOp8w8ezkWHB+OWBiDxgH4DY43QiBH3mRRSWd7afsrm5JapNFvieU55sHO1p7WtfQ4J8jgcM3/uR+xytyoBi0ca2ONct41im/FIRSw3nAFP+H6RphCGJR5QuAqSNb0HoIDU941lpWwKITpDLeTc6IxhLWRo+YP8WAcKaZLHh6MPPx6cD3Z2R28/nh18fzwYnQ0ujwafRpc7NnxqmnB+cXB28fEDTDg8vRyc/bM2pZnVj3GU+HcfQ+DW5HjOZhFyIxBPTXYqyYInBv0qo/eMz3Fca9Vzlh8UeaJeFhloKQwwmJYjGQTREKOToim9hPuGCWSAvp6M/nVuL6J8DQfFBZxSFOpy8pXophxl3yykmBNLeeqrwG4yQ+OLjP1aMMj6feU2iqZ6oWG1oivpCQeHaeVYoFlY+BTClbV1jofB8llKuGPMkhAMHjCsZeSAZ30a8bBPb1nd0D1NvWTu/1/WWE7++CKQeV5bqfZTYskacBJIkwU9NAG1wEIuJdTlMIxKBqKYzLT3jrHghvp3uNPOYVJEAa9kgJVxmE557SKiB+FoPCX3WA0CvFQu08jKhjTMrpGe3By8E/mmawsWKfZaks2fuCVT0Da6sLCN0/GYpXXDkNG0ZhglqPn7UK7Bq5bdSyWYimLY+YA0kyKL5jInlbAN/BeOQ/BHcpKQoJhFIciacQsmDzQjWFJ4Al6KImJ9ghcTFQWsKNEQCDoNouNqqVcLh3tCbIcgnzSJMtjxDOrbSEZREau5nOwAeANzR1ack29jXludyeeiTPnCJZuV+32R50msJ4gtDjuXKKE5SGCZGJ044Upwhx050QH8uKJswnCg+NLLRb4eLGifmZpCmNYXC4xrCbKBFX0P90bnB+8GJvqeDc5Pjz9eHJ2ejL4f/HB0glKuTHk1Oj49vxgdHP50cvrpePD2h8H7wckFxG0xYxg3aOXVGWa1LJfFIoD6JYq4pFEYCFQpc69qaMntb5wU0xuWemF2TsfsCJzvlqVOJX+6nz9Xnnzb39ZAUvc4ylUKb1tleQpJYtj5/Hlj6+erg81/0c1/b2++Hl1bnzevn7a7O7vfLP6y5WGkcmr1jl5qw2nR07ADWRmX2fo53dm8ArJ0c3z99PVelWhpoqtgbR3SHsX3KLqyAwtAGwYQGcJ8roxIua4g5XleVRWHyWyuFaCBjjRT9jjj0UAz1WviVA423Iy0dHpVcdXHKq31KlrkGQb2sMAo1GxqfMvvMQmxTOwBH0gr6orWncAAwgylMOS4N15yZ/BaJXnVixibtqsnqBzZtHnuouXtL5tXQorNEFHNUkGqHA3qmtETl1leKceDNXfAdmorWqXo0oWMv/FpHDyNaN63/Q3Rsfbsd1hrM+ctxAGwvjRjTnWua7hxNoRSuctX5ScfjVSqU31UZUNtvS6rKWA6eXb0MhXGipbksLNFZ+HWQ5LeZTPqsy0qgeWm5A2yhgbsU5ZPkqAHiRuiLLzwKewFvsbJJi9wdYYhZAKVMiCj3hOiKDxZyDcvQM7DDgynMwEOYEtbv2QA0joLPe8mCea9f5yfnnhC9JDfnGWxWgachQVtNtRm0Vtc6UBWc6npmEL3JpEfRxGrN4pXOTDX3hv5sKcXlYWPzctipYrXaEpXGrRPpqWfCkH1l8lu3wxHsfe52IVBI30PH7rq3OKEIdqlWZb4IeI6quP3Q5hP4GsQIgLFhgX18wKwmuz/cjSSxXSWTZLcOnRA/c5mYPNPEOIluwu+WsCglGZ6QGOgWjVQxSGdl9s7M2Jyl++2NX8dmrxV6mvD7ynqViUvsbc7JqVpjPhKxVXlaZhZdNDkxODJtU1Fhcy+1rB3y3IHiNujaHamnFvZ9HfIuXrqVBiRg1zl1hmvIHu729vdZzott2wFuXmXQ/CLwVJ9bkCAS0KxmbYiI5mBa6Qg0qZ7RUSFTrcUM1e1Y2uRt9bvMXoTlipUJ6OA0Zscvi87F+hsiVi9B3AmzLAvQARkJocH56CxMIrILUJwqH/wgA/IhzfYWWbW2R6ndAS1K42xhMXhXITgq1lxI6SUV2oGoQ8+nXMjelrSvDBudfkpZZEy0643uWbpwRe6OQ9bTSFe+r+7KJWoVhh/qnW0m6K3HyUxc9xyFOfE1o/hrms1qJo1WGqpCXgmGNiv9KKIkVa9vVtHwjyogK6TlIQCL1e6uOX2haLNvwrrMfxmIlJ0l4JntxxuvsTef5u1g4V+gvSRFHJ5ed4tbZ5HWjzJJ9MiUxU/7lF0Y3ivAdOSpCQWIlMajRN8S3YfH61j9jhPIDXdxclDxIJbNuX9CLEDKUlXxH35zVS0kgKEnQ37ELNJ+fXMoTp11bXtHqdQM0hk7Xp2cPJ2yLtbzy2ar6HU7mCPp3TZo141YVYlnyESxYz0+a9hrPpQ641uLbDWGKwrLFSbGfsuZFHgBGxMsVeOD7s8+/t5/wKRF7DIOwkwgowiX/MnFh9NaXqH1XiS5F2e92B6nGBB3sOtPXdWl9ShPGcKyFndVvPzZHfNzQ+WGdgW7vQE9bZRfFEYJX7XBi0aJk5oHETMtFv/GF5aRr186QCSqMsIptUfLsDVGuSpbsdwA2BQFpOnhfusvXNN/D2FEAPF2yyBAhJrHumU4HjDGPWuHowMPpOozEHpvai45eHp+/dHF+hmg6MPdoNJ2ZD/amRtRrU41DUotyfPHLhPgGHL541QV8I0hWoaB9sdCAxaijJIj0sORGEoyIe9WhozrggUHPMaFQAeAUmCwnxH0OaeZ6kCkhaOKzlQyrwxwASOkJ102FnVsYICUnJeJiyeeVHyAI7o4n0nMCwZBnAO2CMsIz4VqAM8SBBftWLHNIow7im9SgBbYt7apJJWFyNQmZvGUTdJEtWlsU2+NXL/tk9eb29/s/P69e6rvW/2tl+/3pF9eVsVNAQj//Hi4sPg0WczxNuOgOgjPwlYfw9wOuA9yLNRH70LnoE/4UGPQAxNZgdbdctt8ZJbGksDQkq5pRHavGCA+rwQ+ccyeAniRkF4y8yVP7W5F+RHmk14gr+XXdQAsWkSh9jZl/hW0kCp+1ERIAo4OD5Wp3+K0hjzQNbViUgjV27o5s6chbHEvrbMDQyJkQG9lqT/AA5WsmHEkl5QTGeZU44xyg2noIJohCMc/NgfdkR95FZiUgZAZgSYKOO5CtyHQa1NYWNZ38HOCTfXHs4jLM4AgIxo5oehHA3WmzyMYhr332F30JB2PdAGrAs0iny8+Tce0iqOXdoQALsJlAteNqG7r752YMuuN2GPUmuuaqOi8REH6z+OZLrkkkaF+OwCnCMcdf5BhiutAO2WjNNkKhYTBtcWyk3DSoZ03lSbj3QAqCcXZaI9okDaB3W9ZPM78hZgxRXEuC45iOfXPXUKgv/wHshmEkfqkErUxUTiV3lAKE1QV1dmfWl64n9ejBJf1NugZ3kerjvVGEoo0I4CXSdQLHMwjEMcKsawfMg00YsJPOciAkLYssGaCzs2GdZ9iEOBHgfW1JeXQcVhjmdvUKYncLEM6u2KR1SzWbmnof3CdDWkTal5kt6KFFlu51tpr4Y+dcrSC6i0Vw/rarLIXjjA8mq92EafyBMQHlBW5rVKpxpdWdFyf8cQb4mLV0vcT/gprRXgueewwAi5JSzL8YBqq/rFZ47UvauFi0LAN16YASlIw8/a0d7KHaleeKksUtviPcYSk3jHgmNym48X4KpQV0GhCCYdwKcgIb8kEAHBw/Q1a+ORlht4hkgoElr+OJJTR/c7YiWPV6aZw+2mbQyIJ5tPozC+K4loHTG92v7rSjEJ7kdWEWykxO8IiOZrRaXyLpksYsq65Z19XuPUDAHCnF3+WBNEtd6XE3lfshnqu9wxjQOKCbBNiK6uQPQGdlrHN+jw/BaRIN1KT9wHaSdXRrINaLZEAPRqryovd+CqEBJ2ynQqY5WbibQqp2h3rE2tcKF6UIKP2mh1diSWSu64HIRBX/CbO0vH2/FZMvaQ1YeZgC0HZWGwgnLtVE/OVNFvxfTKLGm7mPCkFa9NqRnOcqoqK1y1jbpen7YBwktIm0HXa6pdKUAeH3IMqPITj7ti2JU9pJXr8ihks45nMQNU8Sw/reT5YAtCzpTG4RivVEkwy68Gj/AukcPxJt5Vk4hzMwtvS6hTwFKxp2LGkb7YlYVanxkaf3MGEelB9n4JYrd9AtkBpYt/LZSJv5TB3BHxykQW0CBW6Rai9ePVsPXTy5faeRvZUYe7yC86qyycVrcUdI/vN3UvzEX+1al+rWRrJCBToESQKgU25ZflWUn/lYsp154BEcv4ZiXuKfeZ6v0lkz7+hwVWay+29y3rTs7XrD/GcEyDuXWIb+fMWsvRtTdW6i3E9UaguCLcuGhDCumJ3bfwqEeV8b9uBVa7nQZQ/NdZqzQQJIYqAxYJWppNtNegTZlCRKB1zLyGNqlasbX5qwFPj+y09n6rSKdXccElE1X/t40D/Llj857OZfDlmv9VI3zAvp/TPk+sgdgIA3EZ8+ATG950iZ0ku6uINhhCt6TwlRSakUdrm62dnNv8atHQEy8/esGv0QoLAM2B2TcctsmeABa9WDxtyuqmSukmgbc0nfO7vrKPxdQfqiSYNWcTGhOrhw+pKwshIXtlUn9G2Oq2+EEtnDUEM7mDzvX14j+YZ1Gj'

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

def run_browser(root, folder, candidate, backend_candidate, suite, check_names, mode):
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
    import types,sys
    native=types.ModuleType("lc_c5_native_"+uuid.uuid4().hex)
    native.__file__=str(folder/"backend.candidate.py")
    sys.modules[native.__name__]=native
    exec(compile(backend_candidate,native.__file__,"exec"),native.__dict__)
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
    served=candidate+("\n"+prefix+"\n"+suite).encode("utf-8")
    artifact=folder/"served_browser.js"
    with artifact.open("xb") as f:f.write(served)
    subprocess.run(["node","--check",str(artifact)],check=True,timeout=60)
    expected_js=hashlib.sha256(served).hexdigest()
    expected_html=hashlib.sha256(html).hexdigest()
    trace=[]; external=[]; receipts=[]; observed=[]; boot=[]; errors=[]; result={}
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
                            if path=="/api/workspace/autosave-receipt":
                                if key(body) not in allowed:return self.json({"ok":False},403)
                                with lock:
                                    before=[snapshot(c) for c in contexts]
                                    r=client.post(path,json=body)
                                    after=[snapshot(c) for c in contexts]
                                    receipts.append({"request":body,"response":r.json(),"status":r.status_code,"unchanged":before==after})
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
                desired=[200,200,409,200,200] if mode=="c4" else [200]*7
                disk=[
                    {"name":"Fictional native writes confined to selected sessions","pass":len(trace)==len(desired) and all(x["foreign_unchanged"] for x in trace+external)},
                    {"name":"Exact native revision receipts and race rejection","pass":[x["status"] for x in trace]==desired and
                     all(x["response"].get("previous_revision")==x["request"]["expected_revision"] and x["before"]!=x["after"]
                         for x in trace+external if x["status"]==200) and
                     all(x["before"]==x["after"] and x["response"].get("detail",{}).get("code")=="revision_conflict" for x in trace if x["status"]==409)},
                    {"name":"Independent writer evidence and untouched session preserved","pass":len(external)==(2 if mode=="c4" else 1) and all(x["status"]==200 and x["foreign_unchanged"] for x in external) and snapshot(D)==initial[3]},
                    {"name":"Final browser snapshots equal actual native disk reads","pass":result.get("diagnostics",{}).get("final")==final and
                     not final["A"]["documents"]["documents"] and final["B"]["documents"]["documents"][0]["text"]==("LC_C4_ACK_SELECTED" if mode=="c4" else "LC_C4_INDEPENDENT_B Article 1") and
                     final["C"]["documents"]["documents"][0]["text"]==("LC_C4_INDEPENDENT_C Article 1" if mode=="c4" else "LC_C5_RACE_COMMITTED")},
                    {"name":"No native original-preview requests or unintended browser errors","pass":result.get("previewRequests")==[] and result.get("errors")==[] and not errors}
                ]
                if mode=="c5":
                    disk.append({"name":"Exact receipt lookups read-only; matching and rejected proofs observed",
                                 "pass":all(x["unchanged"] for x in receipts) and
                                 {200,404}.issubset({x["status"] for x in receipts}) and
                                 all(x["response"].get("checkpoint_receipt_verified") is True and
                                     x["response"].get("checkpoint_writer_id")==x["request"].get("checkpoint_writer_id") and
                                     x["response"].get("checkpoint_sequence")==x["request"].get("checkpoint_sequence") and
                                     x["response"].get("previous_revision")==x["request"].get("expected_revision")
                                     for x in receipts if x["status"]==200)})
    storage_released=not isolated.exists()
    for item in disk:print("[PASS]" if item["pass"] else "[FAIL]",item["name"],flush=True)
    require(storage_released,"Temporary fictional storage was not released")
    expected=[{"name":x,"status":"PASS"} for x in check_names]
    checks=result.get("checks",[])
    passed=(result.get("status")=="PASS" and checks==expected and observed==expected and
            all(item["pass"] for item in disk) and not errors and storage_released and
            controller.get("actual_process_exit_verified") is True and controller.get("job_active_processes_after")==0)
    evidence={"phase":"12.11C5","mode":mode,"backend_candidate_sha256":hashlib.sha256(backend_candidate).hexdigest(),"receipt_trace":receipts,"status":"PASS_C5_ISOLATED" if passed else "C5_ISOLATED_REVIEW_REQUIRED",
              "candidate_sha256":hashlib.sha256(candidate).hexdigest(),"served_js_sha256":expected_js,
              "html_sha256":expected_html,"browser":result,"launches":launches,
              "browser_progress":observed,"bootstrap_events":boot,"controller":controller,"native_trace":trace,
              "independent_native_trace":external,"disk_checks":disk,"storage_released":storage_released,
              "harness_errors":errors,"production_activation":False}
    write_json_new(folder/"browser_qualification.json",evidence)
    return passed,evidence


def check_native_transaction(root,folder,backend_candidate):
    import importlib,types,uuid
    from tempfile import TemporaryDirectory
    from unittest.mock import patch
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    store=importlib.import_module("backend.server.stores.workspace_session_store")
    require(Path(store.__file__).resolve()==(root/"backend/server/stores/workspace_session_store.py").resolve(),"Store import provenance mismatch")
    native=types.ModuleType("lc_c5_tx_"+uuid.uuid4().hex)
    native.__file__=str(folder/"backend.candidate.py")
    sys.modules[native.__name__]=native
    exec(compile(backend_candidate,native.__file__,"exec"),native.__dict__)
    checks=[]
    def checked(name,condition):
        require(condition,name)
        checks.append({"name":name,"status":"PASS"})
        print("[PASS]",name,flush=True)
    with TemporaryDirectory(prefix="lc_c5_tx_") as tmp:
        with patch.object(store,"DATA_DIR",Path(tmp)):
            app=FastAPI();app.include_router(native.router)
            context={"workspace_id":"ws_c5_receipt_tx","session_id":"session_1"}
            path=store.session_root(*context.values())
            request={**context,"expected_revision":"new","title":"Receipt test","domain":"https://example.com",
                "active_document_id":"doc_1","documents":[{"document_id":"doc_1","doc_id":"doc_1","title":"test","filename":"test.html","ext":".html","html":"<p>Test</p>","text":"Test","code":"","metadata":{}}],
                "imported_urls":[],"draft_topics":[],"decisions":[],"engine_state":{"reason":"after_article_edit"},
                "checkpoint_writer_id":"writer_a","checkpoint_sequence":1}
            def disk():return {str(p.relative_to(Path(tmp))):digest(p) for p in Path(tmp).rglob("*") if p.is_file()}
            with TestClient(app,raise_server_exceptions=False) as client:
                first=client.post("/api/workspace/autosave",json=request)
                require(first.status_code==200,"Receipt transaction seed failed: "+first.text)
                receipt=first.json()
                snapshot=disk()
                proof=client.post("/api/workspace/autosave-receipt",json=request)
                checked("C5-T01 Exact committed proof retained and lookup leaves disk unchanged",proof.status_code==200 and proof.json()["revision"]==receipt["revision"] and disk()==snapshot)
                second={**request,"expected_revision":receipt["revision"],"checkpoint_sequence":2,"title":"Interrupted write"}
                original=native._lc_revision_write_marker
                def interrupt(root,state,nonce,checkpoint_receipt=None):
                    original(root,state,nonce,checkpoint_receipt)
                    if state=="ready":raise RuntimeError("Controlled interruption after ready marker, before journal removal")
                with patch.object(native,"_lc_revision_write_marker",interrupt):
                    failed=client.post("/api/workspace/autosave",json=second)
                require(failed.status_code==500,"Controlled transaction interruption not observed")
                require(native._lc_tx_journal_v1(path).is_file(),"Transaction did not retain undo journal")
                interrupted=disk()
                blocked=client.post("/api/workspace/autosave-receipt",json=second)
                old_blocked=client.post("/api/workspace/autosave-receipt",json=request)
                checked("C5-T02 Uncommitted ready marker cannot authorize acknowledgement",blocked.status_code==old_blocked.status_code==503 and disk()==interrupted)
                native_read=client.get("/api/workspace/saved-session",params=context)
                restored=client.post("/api/workspace/autosave-receipt",json=request)
                denied=client.post("/api/workspace/autosave-receipt",json=second)
                checked("C5-T03 Transaction recovery restores exact prior receipt, never interrupted proof",
                    native_read.status_code==200 and native_read.json()["revision"]==receipt["revision"] and
                    restored.status_code==200 and denied.status_code==404 and disk()==snapshot)
                invalid={**request,"checkpoint_sequence":True}
                checked("C5-T04 Invalid generation rejected without mutation",client.post("/api/workspace/autosave-receipt",json=invalid).status_code==422 and disk()==snapshot)
    require(not Path(tmp).exists(),"Fictional transaction storage not released")
    write_json_new(folder/"transaction_qualification.json",checks)
    return checks


def verify_lineage(root):
    import runpy
    earlier=root/"LC_PHASE12_C4_SAFE_RECOVERY_RESOLUTION.py"
    require(earlier.is_file() and digest(earlier)==C4_SCRIPT_HASH,"Exact previously executed C4 installer missing or changed")
    prior=runpy.run_path(str(earlier),run_name="lc_c4_verified_prior")
    prior["verify_pins"](root,OLD_FRONT)
    path=root/C4_REPORT
    gate=read_json(path)
    folder=root/C4_FOLDER
    require(gate==read_json(folder/"installation_journal.json") and
        gate["status"]=="PASS_C4_FINAL_QUALIFICATION" and gate["state"]=="COMMITTED_LOCAL" and
        gate["c4_qualified"] is True and gate["c5_ready"] is True and
        gate["previous_accepted_checks"]==1293 and gate["accepted_certification_checks_added"]==17 and
        gate["cumulative_successful_checks"]==1310 and gate["production_activation"] is False and
        gate["customer_data_modified"] is False and gate["certification_script_sha256"]==C4_SCRIPT_HASH and
        gate["installed_frontend_sha256"]==OLD_FRONT and gate["candidate_sha256"]==OLD_FRONT and
        gate["protected_files"]=={**PROTECTED,FRONT_REL:OLD_FRONT},
        "C4 final certificate or journal mismatch")
    targets={folder/"app.js.before_C4":prior["OLD_FRONT"],folder/"app.candidate.js":OLD_FRONT,
        folder/"windows_job_selftest.json":gate["job_selftest_sha256"],
        folder/"browser_qualification.json":gate["isolated_report_sha256"]}
    require(prior["validate_candidate_report"](folder,read_json(folder/"browser_qualification.json"))==gate["isolated_report_sha256"],
        "C4 underlying qualification evidence mismatch")
    targets[folder/"served_browser.js"]=read_json(folder/"browser_qualification.json")["served_js_sha256"]
    for p,h in targets.items():
        require(p.is_file() and digest(p)==h,"C4 preserved artifact mismatch: "+str(p))
    targets[path]=digest(path)
    targets[folder/"installation_journal.json"]=digest(folder/"installation_journal.json")
    targets[earlier]=C4_SCRIPT_HASH
    return targets

def verify_sources(root,front_hash,back_hash,prior_artifacts):
    pins={**PINS,**PROTECTED,FRONT_REL:front_hash,BACK_REL:back_hash}
    for name,h in pins.items():
        path=(root/name).resolve()
        require(path.is_relative_to(root) and path.is_file() and digest(path)==h,"Source or evidence fingerprint mismatch: "+name)
    for path,h in prior_artifacts.items():
        require(path.is_file() and digest(path)==h,"Previous C4 evidence changed: "+str(path))

def construct(original,kind,old,new):
    require(hashlib.sha256(original).hexdigest()==old,"Original exact source mismatch: "+kind)
    edits=json.loads(zlib.decompress(base64.b64decode(EDITS64)))[kind]
    require(len(edits)==(14 if kind=="frontend" else 6),"Edit inventory mismatch")
    newline="\r\n" if b"\r\n" in original else "\n"
    data=original
    for a,b in edits:
        anchor=a.replace("\n",newline).encode("utf-8")
        replacement=b.replace("\n",newline).encode("utf-8")
        require(data.count(anchor)==1,"Missing or repeated exact source boundary: "+kind)
        data=data.replace(anchor,replacement,1)
    require(hashlib.sha256(data).hexdigest()==new,"Candidate exact source mismatch: "+kind)
    return data

def validate_run(folder,evidence,mode,candidate,backend):
    suite,names,disk_names=(C4_SUITE,C4_NAMES,C4_DISK) if mode=="c4" else (C5_SUITE,C5_NAMES,C5_DISK)
    expected=[{"name":name,"status":"PASS"} for name in names]
    report=folder/"browser_qualification.json"
    served=folder/"served_browser.js"
    require(report.is_file() and read_json(report)==evidence and evidence["mode"]==mode and 
            evidence["status"]=="PASS_C5_ISOLATED" and evidence["candidate_sha256"]==NEW_FRONT and
            evidence["backend_candidate_sha256"]==NEW_BACK and
            evidence["browser"]["status"]=="PASS" and evidence["browser"]["checks"]==expected and
            evidence["browser_progress"]==expected and
            evidence["disk_checks"]==[{"name":name,"pass":True} for name in disk_names] and
            evidence["storage_released"] is True and evidence["production_activation"] is False and
            evidence["harness_errors"]==[] and evidence["browser"]["errors"]==[] and
            evidence["controller"]["controller"]=="windows_job_object" and
            evidence["controller"]["actual_process_exit_verified"] is True and
            evidence["controller"]["job_active_processes_after"]==0 and
            digest(served)==evidence["served_js_sha256"] and served.read_bytes().startswith(candidate) and
            served.read_bytes().endswith(suite.encode("utf-8")) and
            [x["status"] for x in evidence["native_trace"]]==([200,200,409,200,200] if mode=="c4" else [200]*7) and
            len(evidence["independent_native_trace"])==(2 if mode=="c4" else 1) and
            all(x["status"]==200 for x in evidence["independent_native_trace"]),
            "Full "+mode+" browser/disk evidence gate failed")
    if mode=="c5":
        require(all(x["unchanged"] for x in evidence["receipt_trace"]) and
            {200,404}.issubset({x["status"] for x in evidence["receipt_trace"]}),"Receipt proof traces incomplete")
    return digest(report)

def parent(root):
    require(os.name=="nt" and sys.flags.optimize==0,"Use normal Windows project Python")
    require(root==Path(r"C:\Users\HP\Documents\LinkCraftor").resolve(),"Run from the LinkCraftor main folder")
    require(Path(sys.executable).resolve()==(root/".venv/Scripts/python.exe").resolve(),"Use project virtual environment")
    script=Path(__file__).resolve()
    require(script.parent==root,"Save C5 script in LinkCraftor main folder")
    self_hash=digest(script)
    print("="*72+"\n12.11C5 - LOST-ACKNOWLEDGEMENT RECONCILIATION\nPRODUCTION ACTIVATION: NO-GO\n"+"="*72,flush=True)
    artifacts=verify_lineage(root)
    verify_sources(root,OLD_FRONT,OLD_BACK,artifacts)
    print("[PASS] C4 final 17/17 qualification, cumulative 1310 and exact installed sources verified",flush=True)
    listener_clear()
    front=root/FRONT_REL;back=root/BACK_REL
    originals=[front.read_bytes(),back.read_bytes()]
    candidate=construct(originals[0],"frontend",OLD_FRONT,NEW_FRONT)
    backend=construct(originals[1],"backend",OLD_BACK,NEW_BACK)
    reports=root/"certification_reports/phase12"
    stamp=datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    folder=reports/("PHASE12_11C5_INSTALLATION_"+stamp);folder.mkdir()
    report=reports/("PHASE12_11C5_LOST_ACKNOWLEDGEMENT_RECONCILIATION_"+stamp+".json")
    journal=folder/"installation_journal.json"
    files=[(folder/"app.js.before_C5",originals[0],OLD_FRONT),
           (folder/"workspace_autosave.py.before_C5",originals[1],OLD_BACK),
           (folder/"app.candidate.js",candidate,NEW_FRONT),
           (folder/"backend.candidate.py",backend,NEW_BACK)]
    for path,data,h in files:
        with path.open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        require(digest(path)==h,"Backup/candidate verification failed")
    rec={"phase":"12.11C5","state":"PREPARED","status":"C5_QUALIFICATION_PENDING","c4_qualified":True,"c5_qualified":False,
         "previous_accepted_checks":1310,"accepted_certification_checks_added":0,"cumulative_successful_checks":1310,
         "application_files_modified":0,"production_activation":False,"customer_data_modified":False,
         "c4_final_report_sha256":artifacts[root/C4_REPORT],"certification_script_sha256":self_hash,
         "previous_frontend_sha256":OLD_FRONT,"previous_backend_sha256":OLD_BACK,
         "candidate_frontend_sha256":NEW_FRONT,"candidate_backend_sha256":NEW_BACK,
         "installed_frontend_sha256":OLD_FRONT,"installed_backend_sha256":OLD_BACK,
         "protected_files":{**PROTECTED,FRONT_REL:OLD_FRONT,BACK_REL:OLD_BACK},
         "prepared_files":{str(p):h for p,_,h in files},"runs":{},"error":None}
    write_journal(journal,rec)
    attempted=False
    try:
        subprocess.run(["node","--check",str(files[2][0])],check=True,timeout=60)
        compile(backend,str(files[3][0]),"exec")
        print("[PASS] Exact 14 frontend and 6 backend source boundaries and syntax verified",flush=True)
        job=windows_job_selftest(folder);rec["job_selftest_sha256"]=digest(job)
        tx=check_native_transaction(root,folder,backend)
        require(tx==[{"name":name,"status":"PASS"} for name in TX_NAMES],"Native transaction inventory mismatch")
        tx_report=folder/"transaction_qualification.json"
        rec["transaction_report_sha256"]=digest(tx_report)
        for mode,suite,names in (("c4",C4_SUITE,C4_NAMES),("c5",C5_SUITE,C5_NAMES)):
            print("\n"+("C4 protected regression (not counted again)" if mode=="c4" else "C5 actual Editor and native proof qualification"),flush=True)
            target=folder/mode;target.mkdir()
            passed,evidence=run_browser(root,target,candidate,backend,suite,names,mode)
            require(passed,mode+" isolated qualification requires review")
            rec["runs"][mode]={"path":str(target/"browser_qualification.json"),
                              "sha256":validate_run(target,evidence,mode,candidate,backend),
                              "browser_checks":len(names),"disk_checks":len(evidence["disk_checks"])}
            write_journal(journal,rec)
        def final_evidence():
            require(digest(script)==self_hash and all(digest(p)==h for p,_,h in files) and
                    digest(job)==rec["job_selftest_sha256"] and digest(tx_report)==rec["transaction_report_sha256"] and read_json(tx_report)==tx,
                    "Prepared source or transaction evidence changed")
            for mode in ("c4","c5"):
                d=folder/mode
                require(validate_run(d,read_json(d/"browser_qualification.json"),mode,candidate,backend)==rec["runs"][mode]["sha256"],
                        "Browser evidence changed")
        final_evidence()
        verify_sources(root,OLD_FRONT,OLD_BACK,artifacts)
        listener_clear()
        rec.update(state="QUALIFIED_PENDING_INSTALLATION",status="PASS_C5_ISOLATED")
        write_journal(journal,rec)
        attempted=True
        # Install backwards-compatible native support before dependent frontend.
        atomic_write(back,backend,True)
        require(digest(back)==NEW_BACK and digest(front)==OLD_FRONT,"Backend installation mismatch")
        atomic_write(front,candidate,True)
        verify_sources(root,NEW_FRONT,NEW_BACK,artifacts)
        subprocess.run(["node","--check",str(front)],check=True,timeout=60)
        compile(back.read_bytes(),str(back),"exec")
        final_evidence()
        listener_clear()
        count=len(C5_NAMES)+len(C5_DISK)+len(TX_NAMES)
        rec.update(state="COMMITTED_LOCAL",status="PASS_C5_FINAL_QUALIFICATION",c5_qualified=True,
                   installed_frontend_sha256=NEW_FRONT,installed_backend_sha256=NEW_BACK,
                   protected_files={**PROTECTED,FRONT_REL:NEW_FRONT,BACK_REL:NEW_BACK},application_files_modified=2,
                   accepted_certification_checks_added=count,cumulative_successful_checks=1310+count)
        write_journal(journal,rec)
        write_json_new(report,rec)
        require(read_json(report)==read_json(journal)==rec,"Final certificate could not be verified")
    except BaseException as exc:
        print("[FAIL]",str(exc),flush=True)
        rec.update(state="REVIEW_REQUIRED",status="C5_REVIEW_REQUIRED",c5_qualified=False,
                   accepted_certification_checks_added=0,cumulative_successful_checks=1310,error=str(exc))
        try:
            if attempted:
                # Never overwrite unrecognized concurrent changes.
                require(digest(front) in (OLD_FRONT,NEW_FRONT) and digest(back) in (OLD_BACK,NEW_BACK),"Unexpected concurrent source change; rollback refused")
                require(digest(files[0][0])==OLD_FRONT and digest(files[1][0])==OLD_BACK,"Rollback backups changed")
                listener_clear()
                if digest(front)==NEW_FRONT:atomic_write(front,files[0][0].read_bytes(),True)
                if digest(back)==NEW_BACK:atomic_write(back,files[1][0].read_bytes(),True)
            verify_sources(root,OLD_FRONT,OLD_BACK,artifacts)
            rec.update(state="ROLLED_BACK" if attempted else "UNCHANGED",application_files_modified=0,
                       installed_frontend_sha256=OLD_FRONT,installed_backend_sha256=OLD_BACK,
                       protected_files={**PROTECTED,FRONT_REL:OLD_FRONT,BACK_REL:OLD_BACK})
            print("[PASS] Previous certified C4 sources preserved; diagnostics retained",flush=True)
        except BaseException as rollback:
            rec["error"]+="; rollback verification: "+str(rollback)
            rec["application_files_modified"]=None
            rec["installed_frontend_sha256"]=digest(front) if front.is_file() else None
            rec["installed_backend_sha256"]=digest(back) if back.is_file() else None
            print("[REVIEW] Rollback verification failed:",rollback,flush=True)
        write_journal(journal,rec)
        if report.exists():atomic_write(report,(json.dumps(rec,indent=2,ensure_ascii=True)+"\n").encode())
        else:write_json_new(report,rec)
        print("C5: REVIEW REQUIRED | Accepted checks: 1310 | PRODUCTION ACTIVATION: NO-GO")
        print("REPORT:",report,flush=True)
        return 1
    print("="*72+"\nC5 LOST-ACKNOWLEDGEMENT RECONCILIATION: PASS")
    print("C4 regression: 17/17 | C5 Editor: 9/9 | Native disk: 6/6 | Native transactions: 4/4")
    print("Accepted new C5 checks:",rec["accepted_certification_checks_added"])
    print("Cumulative accepted checks:",rec["cumulative_successful_checks"])
    print("PRODUCTION ACTIVATION: NO-GO\nREPORT:",report,flush=True)
    return 0

if __name__=="__main__":
    try:raise SystemExit(parent(Path.cwd().resolve()))
    except Exception as exc:
        print("[REVIEW]",str(exc),flush=True)
        print("C5 qualification not accepted. Production activation: NO-GO.",flush=True)
        raise SystemExit(1)
