$ErrorActionPreference = 'Stop'
Set-Location 'C:\Users\HP\Documents\LinkCraftor'
$Code = @'
from pathlib import Path
import hashlib, json, subprocess, tempfile, os, datetime, shutil
root=Path.cwd()
assert (root/'backend/server/main.py').is_file(), 'Wrong repository'
def digest(b): return hashlib.sha256(b).hexdigest()
patches={'frontend/public/assets/js/app.js': [['function saveState(){ try { localStorage.setItem(STORAGE_KEY, JSON.stringify({ docs, currentIndex })); } catch {} }', "// LC_PHASE12_COMMITTED_LINK_SYNC_V2\nfunction lcPhase12CommitWorkingLinkV2(reason, root = viewerEl){\n  const d = docs[currentIndex];\n  const id = d?.doc_id || d?.docId || d?.document_id;\n  if (!root || root !== viewerEl || !d || !id ||\n      String(window.LC_ACTIVE_DOC_ID || '') !== String(id)) return false;\n  const html = root.innerHTML;\n  const text = root.textContent;\n  if (typeof html !== 'string' || typeof text !== 'string') return false;\n  d.html = html;\n  d.text = text;\n  saveState();\n  lcPhase12NoteEditorMutationV2(reason);\n  return true;\n}\nfunction saveState(){ try { localStorage.setItem(STORAGE_KEY, JSON.stringify({ docs, currentIndex })); } catch {} }"], ['    saveLinkedSet,\n    state: {', '    saveLinkedSet,\n    onLinkCommitted: () => lcPhase12CommitWorkingLinkV2("after_manual_link_change"),\n    state: {'], ['    mark.replaceWith(a);\n\n    // Save applied state', '    a.setAttribute("data-phrase", encodeURIComponent(phrase));\n    mark.replaceWith(a);\n    lcPhase12CommitWorkingLinkV2("after_manual_link_change", root);\n\n    // Save applied state'], ['    console.log("[BulkApply] Current document applied:", stats);', '    lcPhase12CommitWorkingLinkV2("after_manual_link_change");\n    console.log("[BulkApply] Current document applied:", stats);'], ['        console.log("[ApplyLink] autoApplyMarksInCurrentDoc applied:", stats);', '        lcPhase12CommitWorkingLinkV2("after_manual_link_change");\n        console.log("[ApplyLink] autoApplyMarksInCurrentDoc applied:", stats);'], ['  if (resetLinkedToast) {\n    resetLinkedToast.textContent', '  lcPhase12CommitWorkingLinkV2("after_manual_link_change");\n  if (resetLinkedToast) {\n    resetLinkedToast.textContent'], ['    onUndoPhrase: (phrase) => {\n      console.log("[LinkedPhrases] undo phrase:", phrase);\n    },\n    onChange: () => {\n      try { LR_rebuild(); } catch {}\n    }', '    onUndoPhrase: (phrase) => {\n      console.log("[LinkedPhrases] undo phrase:", phrase);\n      const key = norm(phrase);\n      LINKED_SET.delete(key);\n      LINKED_MAP.delete(key);\n      for (let i = APPLIED_LINKS.length - 1; i >= 0; i--) {\n        if (norm(APPLIED_LINKS[i]?.phrase || "") === key) APPLIED_LINKS.splice(i, 1);\n      }\n      saveLinkedSet();\n    },\n    onChange: () => {\n      lcPhase12CommitWorkingLinkV2("after_manual_link_change");\n      try { LR_rebuild(); } catch {}\n    }']], 'frontend/public/assets/js/features/il-modal.js': [['    closeIL();\n  });\n\n  // ------------------------------------------------------------\n  // MARK hover controls', '    ctx.onLinkCommitted?.();\n    closeIL();\n  });\n\n  // ------------------------------------------------------------\n  // MARK hover controls']], 'frontend/public/assets/js/ui/rejections.js': [['function collectLinkedFromDom(root){', 'function lcTrackedLinkedNodesV2(root, phrase){\n  const nodes = Array.from(root.querySelectorAll(\'span.lc-underlined[data-phrase], a.lc-underlined[data-lc="1"]\'));\n  return nodes.filter(el => {\n    if (phrase === undefined) return true;\n    return lcTrackedLinkedPhraseV2(el) === phrase;\n  });\n}\nfunction lcTrackedLinkedPhraseV2(el){\n  const value = el.getAttribute("data-phrase");\n  if (!value) return (el.textContent || "").trim();\n  try { return decodeURIComponent(value); } catch { return value; }\n}\nfunction collectLinkedFromDom(root){'], ['  const nodes = root.querySelectorAll("span.lc-underlined[data-phrase]");\n  nodes.forEach(el => {\n    const phrase = decodeURIComponent(el.getAttribute("data-phrase") || "");', '  const nodes = lcTrackedLinkedNodesV2(root);\n  nodes.forEach(el => {\n    const phrase = lcTrackedLinkedPhraseV2(el);'], ['  const encoded = encodeURIComponent(phrase);\n  const target = root.querySelector(`span.lc-underlined[data-phrase="${encoded}"]`);', '  const target = lcTrackedLinkedNodesV2(root, phrase)[0];'], ['  const encoded = encodeURIComponent(phrase);\n  const nodes = Array.from(root.querySelectorAll(`span.lc-underlined[data-phrase="${encoded}"]`));', '  const nodes = lcTrackedLinkedNodesV2(root, phrase);']]}
hashes={'frontend/public/assets/js/app.js': '47ed4d60f011d031c5d82df953a8e1c6e869c961ca18b9fa96bd7672c6d05fb1', 'frontend/public/assets/js/features/il-modal.js': 'ce47da53d04b524847ca44ffc5ed45c6db2b2ab6fcb8e9effe120bdc06ef5ece', 'frontend/public/assets/js/ui/rejections.js': 'ee3ce4e89b7f3122328390ee8d33e289ff4cccee84c56a1514d9de02e55b7e4d'}
unit='// LC_PHASE12_COMMITTED_LINK_SYNC_V2\nfunction lcPhase12CommitWorkingLinkV2(reason, root = viewerEl){\n  const d = docs[currentIndex];\n  const id = d?.doc_id || d?.docId || d?.document_id;\n  if (!root || root !== viewerEl || !d || !id ||\n      String(window.LC_ACTIVE_DOC_ID || \'\') !== String(id)) return false;\n  const html = root.innerHTML;\n  const text = root.textContent;\n  if (typeof html !== \'string\' || typeof text !== \'string\') return false;\n  d.html = html;\n  d.text = text;\n  saveState();\n  lcPhase12NoteEditorMutationV2(reason);\n  return true;\n}\n\nconst assert = require(\'node:assert/strict\');\nlet calls=0, notes=0;\nconst viewerEl={innerHTML:\'<a href="/a">word</a>\',textContent:\'word\'};\nlet currentIndex=1;\nconst docs=[{doc_id:\'a\',html:\'old\',text:\'old\'},{doc_id:\'b\',html:\'before\',text:\'before\'}];\nconst window={LC_ACTIVE_DOC_ID:\'b\'};\nfunction saveState(){calls++;} function lcPhase12NoteEditorMutationV2(){notes++;}\nassert.equal(lcPhase12CommitWorkingLinkV2(\'after_manual_link_change\'),true);\nassert.equal(docs[1].html,viewerEl.innerHTML);assert.equal(docs[0].html,\'old\');\nviewerEl.innerHTML=\'<a href="/b">word</a>\';assert.equal(lcPhase12CommitWorkingLinkV2(\'after_manual_link_change\'),true);assert.equal(docs[1].html,viewerEl.innerHTML);\nviewerEl.innerHTML=\'word\';assert.equal(lcPhase12CommitWorkingLinkV2(\'after_manual_link_change\'),true);assert.equal(docs[1].html,\'word\');\nwindow.LC_ACTIVE_DOC_ID=\'a\';assert.equal(lcPhase12CommitWorkingLinkV2(\'after_manual_link_change\'),false);assert.equal(calls,3);assert.equal(notes,3);\nassert.equal(lcPhase12CommitWorkingLinkV2(\'after_manual_link_change\',{}),false);\nconsole.log(\'PASS committed model insertion/replacement/removal, selected document isolation, mismatched identity, foreign root\');\n'
protected={'backend/server/routes/files.py': 'ded543bfe049714de5b801250331135db583a4aadc00802c4b14ec6327dabd20', 'backend/server/routes/workspace_autosave.py': 'af101463734c72c9b865f989e5c7fbbe4619ac6422252f54071dcfd9a4948ccc', 'frontend/public/assets/js/app/api.js': '2762b5783c3aae1c41a2d74da0646216db0b1bf5135b835fdba6bf23af563eb2', 'backend/server/pipelines/connect_domain/four_pipeline_activation_coordinator.py': '7f1fc58d1e7f64408b1fefb0d2b0bbfe9a001f7cef6bcffb30c0e5bae161d418'}
original={}; candidates={}
for name,expected in {**hashes,**protected}.items():
 p=root/name
 assert p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root.resolve()), name
 raw=p.read_bytes(); assert digest(raw)==expected, 'Fingerprint mismatch: '+name
 print('[PASS] Baseline:',name)
 if name in patches: original[name]=raw
for name, edits in patches.items():
 raw=original[name]; candidate=raw
 for before,after in edits:
  # Select the original file newline convention once. Single-line
  # anchors have identical LF/CRLF search bytes, not two matches.
  newline = '\r\n' if raw.count(b'\r\n') > raw.count(b'\n') / 2 else '\n'
  a = before.replace('\n', newline).encode('utf-8')
  b = after.replace('\n', newline).encode('utf-8')
  count = candidate.count(a)
  if count != 1:
   raise RuntimeError(f'Expected one anchor, found {count}: {name}: {before[:100]}')
  candidate = candidate.replace(a,b,1)
  print('[PASS] Unique patch anchor:', name, before[:65])
 candidates[name]=candidate
with tempfile.TemporaryDirectory() as tmp:
 for i,(name,raw) in enumerate(candidates.items()):
  p=Path(tmp)/f'candidate_{i}.mjs';p.write_bytes(raw)
  subprocess.run(['node','--check',str(p)],check=True)
  print('[PASS] Complete candidate syntax:',name)
 p=Path(tmp)/'unit.cjs';p.write_text(unit,encoding='utf-8');subprocess.run(['node',str(p)],check=True)
assert all((root/n).read_bytes()==v for n,v in original.items()), 'Source changed during tests'
assert all(digest((root/n).read_bytes())==v for n,v in protected.items()), 'Protected source changed'
stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d_%H%M%S_%f')
reportdir=root/'certification_reports/phase12'; backup=reportdir/'frontend_backups'/('phase12_3b_'+stamp);backup.mkdir(parents=True)
for n,v in original.items():
 p=backup/Path(n).name;p.write_bytes(v);assert p.read_bytes()==v
installed=[]
try:
 for n,v in candidates.items():
  p=root/n; t=p.with_name(p.name+'.phase12tmp'); assert not t.exists();t.write_bytes(v);os.replace(t,p);installed.append(n);assert p.read_bytes()==v
 assert all(digest((root/n).read_bytes())==v for n,v in protected.items())
except BaseException:
 for n in installed:
  p=root/n;t=p.with_name(p.name+'.phase12rollback');t.write_bytes(original[n]);os.replace(t,p)
 raise
report={'phase':'12.3.6','status':'PASS_STAGED_COMMIT_SYNC','live_cutover':False,'legacy_timer_retired':False,'production_activation':False,'source_sha256':{n:digest(v) for n,v in candidates.items()},'backup':str(backup),'limitations':['Actual browser events and repaint/restore not tested','Full session lifecycle and HTTP cutover pending','Import retirement deferred to Phase14']}
p=reportdir/('PHASE12_3B_COMMIT_SYNC_'+stamp+'.json');p.write_text(json.dumps(report,indent=2),encoding='utf-8')
print('[PASS] Installed staged commit synchronization; legacy timer retained')
print('REPORT:',p); print('BACKUP:',backup)

'@
$Code | & '.\.venv\Scripts\python.exe' -B -
if ($LASTEXITCODE -ne 0) { throw 'Phase 12.3B patch failed; review output.' }
