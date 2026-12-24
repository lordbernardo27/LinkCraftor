"""Isolated S02 lossless compact serialization candidate qualification."""

import base64, copy, gc, hashlib, json, runpy, sys, time, tracemalloc, types, zipfile
from datetime import datetime
from pathlib import Path

ROOT=Path.cwd().resolve()
HOME=Path.home()
R3="LC_S02_R3_RESOURCE_EFFICIENCY_QUALIFICATION.py"
R3_HASH="76b953e5da50ec38bbaeec811d145df001086d08faaaf60a5d2f366a720adff3"
R3_REPORT="S02_R3_RESOURCE_EFFICIENCY_20261222_223520_835544.json"
R3_REPORT_HASH="1e700b9a09c1ec0e0dfa7d23ce129d9da2a10702a07feaa3d74e9d6df97333a7"
NEW="79200b62f60f50ab25907c5a55e22f98e94753daecc4786ab99dcd89e76f0947"
APPEND_B64="DQojIExvc3NsZXNzIHN0b3JhZ2UvdHJhbnNwb3J0IHJlcHJlc2VudGF0aW9uLiBUaGUgaW4tcHJvY2VzcyB2MSByZXN1bHQgYW5kDQojIGRvd25zdHJlYW0gY29udHJhY3RzIHJlbWFpbiB1bmNoYW5nZWQ7IG9ubHkgZXhwbGljaXQgY29kZWMgdXNlcnMgb3B0IGluLg0KUEhSQVNFX05FSUdIQk9SSE9PRF9DT01QQUNUX1NDSEVNQSA9ICJwaHJhc2VfbmVpZ2hib3Job29kX2NvbXBhY3Rfc2VyaWFsaXphdGlvbl92MSINCg0KDQpkZWYgX3ZhbGlkYXRlX2NvbXBhY3RfaW52ZW50b3J5KHBheWxvYWQpOg0KICAgIGlmICgNCiAgICAgICAgbm90IGlzaW5zdGFuY2UocGF5bG9hZCwgZGljdCkNCiAgICAgICAgb3IgcGF5bG9hZC5nZXQoInNjaGVtYV92ZXJzaW9uIikgIT0gInBocmFzZV9uZWlnaGJvcmhvb2RfaW50ZWxsaWdlbmNlX3Jlc3VsdF92MSINCiAgICAgICAgb3IgcGF5bG9hZC5nZXQoInN0YXR1cyIpICE9ICJQSFJBU0VfTkVJR0hCT1JIT09EX0lOVEVMTElHRU5DRV9DT01QTEVURSINCiAgICAgICAgb3IgcGF5bG9hZC5nZXQoInBoYXNlIikgIT0gIjQuNi4zIg0KICAgICAgICBvciBwYXlsb2FkLmdldCgibmV4dF9zdGFnZSIpICE9ICJ0b3BpY19pbnRlbnRfaW50ZWxsaWdlbmNlIg0KICAgICk6DQogICAgICAgIHJhaXNlIFBocmFzZU5laWdoYm9yaG9vZEludGVsbGlnZW5jZUVycm9yKCJVbnN1cHBvcnRlZCBjb21wYWN0IG5laWdoYm9yaG9vZCBwYXlsb2FkLiIpDQogICAgZnVsbCA9IHBheWxvYWQuZ2V0KCJjb21wbGV0ZV9uZWlnaGJvcmhvb2RzIikNCiAgICBuID0gcGF5bG9hZC5nZXQoIm5laWdoYm9yaG9vZF9jb3VudCIpDQogICAgdG90YWwgPSBwYXlsb2FkLmdldCgiZWxpZ2libGVfbmVpZ2hib3Job29kX2NvdW50IikNCiAgICB0cnVuY2F0ZWQgPSBwYXlsb2FkLmdldCgidHJ1bmNhdGVkX25laWdoYm9yaG9vZF9jb3VudCIpDQogICAgaWYgKG5vdCBpc2luc3RhbmNlKGZ1bGwsIGxpc3QpIG9yIHR5cGUobikgaXMgbm90IGludCBvciB0eXBlKHRvdGFsKSBpcyBub3QgaW50DQogICAgICAgIG9yIHR5cGUodHJ1bmNhdGVkKSBpcyBub3QgaW50IG9yIG5vdCAwIDw9IG4gPD0gdG90YWwNCiAgICAgICAgb3IgdG90YWwgIT0gbGVuKGZ1bGwpIG9yIHRydW5jYXRlZCAhPSB0b3RhbCAtIG4pOg0KICAgICAgICByYWlzZSBQaHJhc2VOZWlnaGJvcmhvb2RJbnRlbGxpZ2VuY2VFcnJvcigiSW52YWxpZCBjb21wYWN0IG5laWdoYm9yaG9vZCBpbnZlbnRvcnkgY291bnRzLiIpDQogICAgcmV0dXJuIGZ1bGwsIG4NCg0KDQpkZWYgZW5jb2RlX3BocmFzZV9uZWlnaGJvcmhvb2RfY29tcGFjdF92MShyZXN1bHQ6IE1hcHBpbmdbc3RyLCBBbnldKSAtPiBieXRlczoNCiAgICAiIiJFbmNvZGUgYSBjb21wbGV0ZSB2MSByZXN1bHQgd2l0aG91dCBzZXJpYWxpemluZyBpdHMgc2VsZWN0ZWQgcHJlZml4IHR3aWNlLiIiIg0KICAgIGlmIG5vdCBpc2luc3RhbmNlKHJlc3VsdCwgTWFwcGluZyk6DQogICAgICAgIHJhaXNlIFBocmFzZU5laWdoYm9yaG9vZEludGVsbGlnZW5jZUVycm9yKCJJbnZhbGlkIG5laWdoYm9yaG9vZCByZXN1bHQuIikNCiAgICBwYXlsb2FkID0gZGljdChyZXN1bHQpDQogICAgZnVsbCwgbiA9IF92YWxpZGF0ZV9jb21wYWN0X2ludmVudG9yeShwYXlsb2FkKQ0KICAgIHNlbGVjdGVkID0gcGF5bG9hZC5wb3AoIm5laWdoYm9yaG9vZHMiLCBOb25lKQ0KICAgIGlmIChub3QgaXNpbnN0YW5jZShzZWxlY3RlZCwgbGlzdCkgb3IgbGVuKHNlbGVjdGVkKSAhPSBuDQogICAgICAgIG9yIChzZWxlY3RlZCBpcyBub3QgZnVsbCBhbmQgYW55KGEgIT0gYiBmb3IgYSwgYiBpbiB6aXAoc2VsZWN0ZWQsIGZ1bGwpKSkpOg0KICAgICAgICByYWlzZSBQaHJhc2VOZWlnaGJvcmhvb2RJbnRlbGxpZ2VuY2VFcnJvcigiU2VsZWN0ZWQgbmVpZ2hib3Job29kcyBhcmUgbm90IHRoZSBjb21wbGV0ZSBpbnZlbnRvcnkgcHJlZml4LiIpDQogICAgdHJ5Og0KICAgICAgICByZXR1cm4ganNvbi5kdW1wcyh7DQogICAgICAgICAgICAic2NoZW1hX3ZlcnNpb24iOiBQSFJBU0VfTkVJR0hCT1JIT09EX0NPTVBBQ1RfU0NIRU1BLA0KICAgICAgICAgICAgInNlbGVjdGVkX25laWdoYm9yaG9vZHNfZW5jb2RpbmciOiAiQ09NUExFVEVfSU5WRU5UT1JZX1BSRUZJWCIsDQogICAgICAgICAgICAicGF5bG9hZCI6IHBheWxvYWQsDQogICAgICAgIH0sIHNvcnRfa2V5cz1UcnVlLCBlbnN1cmVfYXNjaWk9VHJ1ZSwgc2VwYXJhdG9ycz0oIiwiLCAiOiIpLCBhbGxvd19uYW49RmFsc2UpLmVuY29kZSgidXRmLTgiKQ0KICAgIGV4Y2VwdCAoVHlwZUVycm9yLCBWYWx1ZUVycm9yKSBhcyBleGM6DQogICAgICAgIHJhaXNlIFBocmFzZU5laWdoYm9yaG9vZEludGVsbGlnZW5jZUVycm9yKCJOZWlnaGJvcmhvb2QgcmVzdWx0IGlzIG5vdCBKU09OIHNlcmlhbGl6YWJsZS4iKSBmcm9tIGV4Yw0KDQoNCmRlZiBkZWNvZGVfcGhyYXNlX25laWdoYm9yaG9vZF9jb21wYWN0X3YxKGRhdGE6IGJ5dGVzKSAtPiBkaWN0W3N0ciwgQW55XToNCiAgICAiIiJSZXN0b3JlIHRoZSB2MSByZXN1bHQgbG9zc2xlc3NseS4gRXh0ZXJuYWwgcGVyc2lzdGVuY2Ugb3ducyBpbnRlZ3JpdHkgY2hlY2tzLiIiIg0KICAgIGlmIG5vdCBpc2luc3RhbmNlKGRhdGEsIGJ5dGVzKToNCiAgICAgICAgcmFpc2UgUGhyYXNlTmVpZ2hib3Job29kSW50ZWxsaWdlbmNlRXJyb3IoIkNvbXBhY3QgbmVpZ2hib3Job29kIGlucHV0IG11c3QgYmUgYnl0ZXMuIikNCg0KICAgIGRlZiB1bmlxdWUocGFpcnMpOg0KICAgICAgICBkID0ge30NCiAgICAgICAgZm9yIGssIHYgaW4gcGFpcnM6DQogICAgICAgICAgICBpZiBrIGluIGQ6DQogICAgICAgICAgICAgICAgcmFpc2UgUGhyYXNlTmVpZ2hib3Job29kSW50ZWxsaWdlbmNlRXJyb3IoIkR1cGxpY2F0ZSBjb21wYWN0IEpTT04ga2V5LiIpDQogICAgICAgICAgICBkW2tdID0gdg0KICAgICAgICByZXR1cm4gZA0KDQogICAgZGVmIGludmFsaWRfY29uc3RhbnQodmFsdWUpOg0KICAgICAgICByYWlzZSBQaHJhc2VOZWlnaGJvcmhvb2RJbnRlbGxpZ2VuY2VFcnJvcigiTm9uZmluaXRlIGNvbXBhY3QgSlNPTiBudW1iZXIuIikNCg0KICAgIHRyeToNCiAgICAgICAgZW52ZWxvcGUgPSBqc29uLmxvYWRzKGRhdGEuZGVjb2RlKCJ1dGYtOCIpLCBvYmplY3RfcGFpcnNfaG9vaz11bmlxdWUsDQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICBwYXJzZV9jb25zdGFudD1pbnZhbGlkX2NvbnN0YW50KQ0KICAgIGV4Y2VwdCAoVW5pY29kZUVycm9yLCBWYWx1ZUVycm9yLCBSZWN1cnNpb25FcnJvcikgYXMgZXhjOg0KICAgICAgICByYWlzZSBQaHJhc2VOZWlnaGJvcmhvb2RJbnRlbGxpZ2VuY2VFcnJvcigiSW52YWxpZCBjb21wYWN0IG5laWdoYm9yaG9vZCBKU09OLiIpIGZyb20gZXhjDQogICAgaWYgKG5vdCBpc2luc3RhbmNlKGVudmVsb3BlLCBkaWN0KQ0KICAgICAgICBvciBzZXQoZW52ZWxvcGUpICE9IHsic2NoZW1hX3ZlcnNpb24iLCAic2VsZWN0ZWRfbmVpZ2hib3Job29kc19lbmNvZGluZyIsICJwYXlsb2FkIn0NCiAgICAgICAgb3IgZW52ZWxvcGVbInNjaGVtYV92ZXJzaW9uIl0gIT0gUEhSQVNFX05FSUdIQk9SSE9PRF9DT01QQUNUX1NDSEVNQQ0KICAgICAgICBvciBlbnZlbG9wZVsic2VsZWN0ZWRfbmVpZ2hib3Job29kc19lbmNvZGluZyJdICE9ICJDT01QTEVURV9JTlZFTlRPUllfUFJFRklYIik6DQogICAgICAgIHJhaXNlIFBocmFzZU5laWdoYm9yaG9vZEludGVsbGlnZW5jZUVycm9yKCJVbnN1cHBvcnRlZCBjb21wYWN0IG5laWdoYm9yaG9vZCBlbnZlbG9wZS4iKQ0KICAgIHBheWxvYWQgPSBlbnZlbG9wZVsicGF5bG9hZCJdDQogICAgZnVsbCwgbiA9IF92YWxpZGF0ZV9jb21wYWN0X2ludmVudG9yeShwYXlsb2FkKQ0KICAgIGlmICJuZWlnaGJvcmhvb2RzIiBpbiBwYXlsb2FkOg0KICAgICAgICByYWlzZSBQaHJhc2VOZWlnaGJvcmhvb2RJbnRlbGxpZ2VuY2VFcnJvcigiQ29tcGFjdCBwYXlsb2FkIGNvbnRhaW5zIGEgcmVkdW5kYW50IHNlbGVjdGVkIGludmVudG9yeS4iKQ0KICAgIHBheWxvYWRbIm5laWdoYm9yaG9vZHMiXSA9IGZ1bGwgaWYgbiA9PSBsZW4oZnVsbCkgZWxzZSBmdWxsWzpuXQ0KICAgIHJldHVybiBwYXlsb2FkDQoNCg0KX19hbGxfXyArPSBbIlBIUkFTRV9ORUlHSEJPUkhPT0RfQ09NUEFDVF9TQ0hFTUEiLA0KICAgICAgICAgICAgImVuY29kZV9waHJhc2VfbmVpZ2hib3Job29kX2NvbXBhY3RfdjEiLA0KICAgICAgICAgICAgImRlY29kZV9waHJhc2VfbmVpZ2hib3Job29kX2NvbXBhY3RfdjEiXQ0K"

def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(data): return hashlib.sha256(data).hexdigest()
def enc(x): return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode()
def pin(p,h):
    need(p.is_file() and not p.is_symlink(),"Missing file: "+str(p))
    b=p.read_bytes();need(sha(b)==h,"Fingerprint mismatch: "+str(p));return b
def say(x): print(x,flush=True)
def module(data,path):
    m=types.ModuleType("s02_compact_candidate");m.__file__=str(path)
    exec(compile(data,str(path),"exec"),m.__dict__);return m

def candidate_bytes(old):
    data=old+base64.b64decode(APPEND_B64,validate=True)
    need(sha(data)==NEW,"Candidate fingerprint mismatch")
    return data

def roundtrip(mod,out,expected_digest):
    raw=mod.encode_phrase_neighborhood_compact_v1(out)
    restored=mod.decode_phrase_neighborhood_compact_v1(raw)
    need(sha(enc(restored))==expected_digest,"Lossless roundtrip mismatch")
    need(mod.encode_phrase_neighborhood_compact_v1(restored)==raw,"Compact roundtrip unstable")
    need(restored["neighborhoods"] is restored["complete_neighborhoods"] or
         restored["neighborhood_count"]<restored["eligible_neighborhood_count"],"Unnecessary full-list duplication")
    return raw,restored

def controls(mod,source):
    run=mod.run_phrase_neighborhood_intelligence_v1
    encode=mod.encode_phrase_neighborhood_compact_v1
    decode=mod.decode_phrase_neighborhood_compact_v1
    error=mod.PhraseNeighborhoodIntelligenceError
    full=run(source); selected=run(source,max_neighborhoods=1)
    roundtrip(mod,selected,sha(enc(selected)))
    raw=encode(full); e=json.loads(raw)
    def reject(call):
        try:call()
        except error:return
        raise RuntimeError("Invalid compact input accepted")
    bad=copy.deepcopy(full);bad["neighborhoods"]=list(reversed(full["neighborhoods"]))
    reject(lambda:encode(bad))
    bad=copy.deepcopy(e);bad["schema_version"]="invalid";reject(lambda:decode(enc(bad)))
    bad=copy.deepcopy(e);bad["payload"]["neighborhood_count"]=-1;reject(lambda:decode(enc(bad)))
    bad=copy.deepcopy(e);bad["payload"]["neighborhoods"]=[];reject(lambda:decode(enc(bad)))
    reject(lambda:decode(b'{"schema_version":1,"schema_version":2}'))
    reject(lambda:decode(b'{"x":NaN}'))
    reject(lambda:decode(b"not json"))
    return 8

def compare_resources(mod,source,label):
    rows={}
    for name,serializer in (("legacy",enc),("compact",mod.encode_phrase_neighborhood_compact_v1)):
        gc.collect();t=time.perf_counter();out=mod.run_phrase_neighborhood_intelligence_v1(source)
        build=time.perf_counter()-t;t=time.perf_counter();raw=serializer(out);serialize=time.perf_counter()-t
        size=len(raw);digest=sha(raw);del raw,out;gc.collect()
        tracemalloc.start()
        try:
            out=mod.run_phrase_neighborhood_intelligence_v1(source);raw=serializer(out)
            _,peak=tracemalloc.get_traced_memory()
        finally:tracemalloc.stop()
        need(sha(raw)==digest,"Resource run nondeterminism");del raw,out
        rows[name]={"build_seconds":round(build,6),"serialize_seconds":round(serialize,6),"json_bytes":size,"build_serialize_python_peak_bytes":peak}
    reduction=1-rows["compact"]["json_bytes"]/rows["legacy"]["json_bytes"]
    need(reduction>=0.40,"Compact size reduction below 40%")
    rows.update({"case":label,"size_reduction_fraction":round(reduction,6)})
    say(f"RESOURCE | {label} | reduction={reduction:.2%} | legacy peak={rows['legacy']['build_serialize_python_peak_bytes']/1048576:.2f} MiB | compact peak={rows['compact']['build_serialize_python_peak_bytes']/1048576:.2f} MiB")
    return rows

def exercise(mod,topic,r3,cert,baseline,a,b):
    rows=[];stress=[];no_handoff=0;control_count=0;largest=None
    run=mod.run_phrase_neighborhood_intelligence_v1
    for r in cert["runs"]:
        case,mode=r["case"],r["mode"];name=case+"/"+mode+".json"
        source=json.loads(a.read(name))["output"];before=sha(enc(source))
        if r["status"]=="PASS_EXPECTED_NO_HANDOFF":
            try:run(source)
            except mod.PhraseNeighborhoodIntelligenceError:no_handoff+=1
            else:raise RuntimeError("Insufficient input accepted")
            continue
        need(r["status"]=="PASS","Unexpected R2 status")
        out=run(source);expected=b.read(name);need(enc(out)==expected,"Canonical output drift")
        compact,restored=roundtrip(mod,out,sha(expected))
        reader=json.loads(a.read(case+"/reader.json"))
        need(enc(topic(restored,reader))==enc(topic(out,reader)),"S03 handoff drift")
        need(sha(enc(source))==before,"Input mutation")
        reduction=1-len(compact)/len(expected)
        rows.append({"case":case,"mode":mode,"legacy_bytes":len(expected),"compact_bytes":len(compact),"size_reduction_fraction":round(reduction,6),"canonical_sha256":sha(expected)})
        say(f"PASS | {case} | {mode} | lossless | reduction={reduction:.2%}")
        if case.startswith("uucd_") and (largest is None or len(expected)>largest[0]):largest=(len(expected),source,case)
        if case=="engineering" and mode=="original_vocabulary":control_count=controls(mod,source)
    need(len(rows)==34 and no_handoff==2 and control_count==8,"Incomplete replay/controls")
    template=json.loads(a.read("engineering/original_vocabulary.json"))["output"]
    for args,base in zip([(50,50,1),(100,100,1),(200,200,1),(200,20,1),(40,40,20)],baseline["stress_profiles"]):
        source=r3["make_fixture"](template,*args)
        out=run(source);r3["validate_stress"](out,*args)
        legacy=enc(out);need(sha(legacy)==base["output_sha256"],"Stress baseline hash drift")
        size=len(legacy);del legacy
        compact,restored=roundtrip(mod,out,base["output_sha256"])
        reduction=1-len(compact)/size
        need(reduction>=0.40,"Stress output reduction below 40%")
        stress.append({"case":base["case"],"pairs":out["neighborhood_count"],"legacy_bytes":size,"compact_bytes":len(compact),"size_reduction_fraction":round(reduction,6)})
        say(f"PASS | {base['case']} | lossless | reduction={reduction:.2%}")
        del out,compact,restored
    need(len(stress)==5,"Incomplete stress replay")
    resources=[compare_resources(mod,largest[1],largest[2]),compare_resources(mod,r3["make_fixture"](template,200,200,1),"dense_200")]
    return rows,stress,no_handoff,control_count,resources

def main():
    need(Path(sys.executable).resolve()==(ROOT/".venv/Scripts/python.exe").resolve() and sys.dont_write_bytecode,"Exact project interpreter with -B required")
    pin(ROOT/R3,R3_HASH);r3=runpy.run_path(str(ROOT/R3))
    baseline=json.loads(pin(HOME/R3_REPORT,R3_REPORT_HASH))
    need(baseline["status"]=="S02_RESOURCE_BASELINE_RECORDED" and baseline["functional_replay_passed"]==36 and baseline["stress_cases_passed"]==5 and baseline["protected_inputs_preserved"],"R3 authority")
    cert=json.loads(pin(HOME/r3["S02_REPORT"],r3["S02_HASH"]))
    need(cert["status"]=="S02_PERMANENT_INTEGRATION_CERTIFICATION_PASSED" and cert["total_runs"]==36 and not cert["errors"],"S02 authority")
    fixed={ROOT/p:h for p,h in cert["installed_fingerprints"].items()}
    fixed.update({ROOT/R3:R3_HASH,HOME/R3_REPORT:R3_REPORT_HASH,
                  HOME/r3["S02_REPORT"]:r3["S02_HASH"],HOME/r3["S01_REPORT"]:r3["S01_HASH"],
                  HOME/r3["S02_ZIP"]:r3["S02_ZIP_HASH"],HOME/r3["S01_ZIP"]:r3["S01_ZIP_HASH"]})
    for p,h in fixed.items():pin(p,h)
    target=ROOT/r3["TARGET"];data=candidate_bytes(pin(target,r3["TARGET_HASH"]))
    mod=module(data,target)
    topic_path=ROOT/"backend/server/semantic_intelligence/topic_intent_intelligence_v1.py"
    topic=runpy.run_path(str(topic_path))["run_topic_intent_intelligence_v1"]
    say("PASS | Exact S02 R2, R3 and protected installed sources")
    with zipfile.ZipFile(HOME/r3["S01_ZIP"]) as a,zipfile.ZipFile(HOME/r3["S02_ZIP"]) as b:
        need(a.testzip() is None and b.testzip() is None,"Evidence archive integrity")
        rows,stress,rejected,n,resources=exercise(mod,topic,r3,cert,baseline,a,b)
    for p,h in fixed.items():pin(p,h)
    report={"status":"S02_R4_COMPACT_SERIALIZATION_CANDIDATE_PASSED","canonical_replay_runs":len(rows)+rejected,
            "stress_runs":len(stress),"controls":n,"run_details":rows,"stress_details":stress,
            "resource_comparisons":resources,"candidate_sha256":NEW,"original_sha256":r3["TARGET_HASH"],
            "r3_authority_sha256":R3_REPORT_HASH,"protected_inputs_preserved":True,"application_patches":0,
            "production_activation":"NO-GO","scope":"Opt-in lossless codec; existing canonical result unchanged. Does not automatically change production persistence or certify concurrent throughput."}
    path=HOME/("S02_R4_COMPACT_SERIALIZATION_EVIDENCE_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f")+".zip")
    with zipfile.ZipFile(path,"x",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("candidate.py",data);z.writestr("candidate_report.json",enc(report))
    with zipfile.ZipFile(path) as z:
        need(z.testzip() is None and z.read("candidate.py")==data and z.read("candidate_report.json")==enc(report),"Evidence readback")
    say("STATUS: "+report["status"]);say("REPLAY: 36/36 | STRESS: 5/5 | CONTROLS: 8/8")
    say("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    say("EVIDENCE: "+str(path));say("EVIDENCE SHA256: "+sha(path.read_bytes()))
if __name__=="__main__":main()
