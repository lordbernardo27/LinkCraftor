"""Prepare a fourth isolated candidate and replay the exact D3 qualification."""
from pathlib import Path
from datetime import datetime
import copy
import hashlib
import json
import sys
import zipfile

STRUCTURE = "backend/server/stores/semantic_article_reader.py"
ORIGINAL_SHA = "54ce127fa3ed300af5486f732e2c2e650a7069cdad1d8ac261a715b47006be83"
D3_SHA = "3bdaf4b17fcf9ac265866e255a39bbf9142e8121381738d9b5899f55e763d236"
ZIP_NAME = "F7_4D3_PARAGRAPH_STRUCTURE_SOURCE_EVIDENCE_20261218_205625_876817.zip"
ZIP_SHA = "d1b2ede8abf8d0e25e96e50a1ac51fe480e1aebe850d5604c3f1adedd111c764"
RECORDS = {
    "CANONICAL_16": "fa949c133ebb6084c05326cc840fd2854c581dbf0ac97c1a6a3c4d202169c2e8",
    "CANONICAL_18": "c00895fecdc6e1ba8db067aba607f2b590d6d084cd558560d548c1d604fc376d",
}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def need(ok, label):
    if not ok:
        raise RuntimeError(label)
    print("PASS | " + label, flush=True)

def once(data, old, new):
    if data.count(old) != 1:
        raise RuntimeError("Missing or ambiguous verified anchor: " + repr(old[:100]))
    return data.replace(old, new, 1)

def prepare(source):
    if sha(source) != ORIGINAL_SHA:
        raise RuntimeError("Structural reader fingerprint mismatch")
    # Preserve every original line ending and all unrelated bytes.
    newline = b"\r\n" if b"\r\n" in source else b"\n"
    def b(s):
        return s.encode("utf-8").replace(b"\n", newline)
    anchor = b("    canonical_structure_used = False\n")
    data = once(source, anchor, anchor + b("    canonical_paragraph_by_char: Dict[int, str] = {}\n"))
    anchor = b("    indexed_lines = [\n")
    addition = b("""        # UDUC v1.2 explicitly describes paragraph-only documents.
        # Canonical status requires exact ordered, complete body correspondence.
        if (
            not canonical_structure_used
            and canonical_structure.get("structure_version") == "uduc_structure_v1_2"
            and heading_map == []
            and canonical_structure.get("blocks") in (None, [])
        ):
            paragraphs = canonical_structure.get("paragraphs")
            document_order = canonical_structure.get("document_order")
            nonempty = [
                (line, line_offsets[index])
                for index, line in enumerate(normalized_lines)
                if line.strip()
            ]
            if (
                not isinstance(paragraphs, list) or not paragraphs
                or not isinstance(document_order, list)
                or type(canonical_structure.get("paragraph_count")) is not int
                or canonical_structure["paragraph_count"] != len(paragraphs)
                or canonical_structure.get("section_count") != 0
                or len(paragraphs) != len(nonempty)
                or len(document_order) != len(paragraphs)
            ):
                raise ValueError("Canonical UDUC paragraph inventory mismatch.")

            for index, (paragraph, order, line_record) in enumerate(
                zip(paragraphs, document_order, nonempty), start=1
            ):
                line, offsets = line_record
                if not isinstance(paragraph, dict) or not isinstance(order, dict):
                    raise ValueError("Invalid canonical UDUC paragraph record.")
                text = paragraph.get("text")
                start = paragraph.get("start_char")
                end = paragraph.get("end_char")
                if (
                    type(paragraph.get("index")) is not int
                    or paragraph["index"] != index
                    or type(start) is not int or type(end) is not int
                    or not isinstance(text, str) or not text
                    or not 0 <= start < end <= len(article_text)
                    or start != offsets["start_char"] or end != offsets["end_char"]
                    or text != line or article_text[start:end] != text
                    or type(paragraph.get("char_count")) is not int
                    or paragraph["char_count"] != len(text)
                    or type(paragraph.get("word_count")) is not int
                    or paragraph["word_count"] != len(text.split())
                ):
                    raise ValueError("Canonical UDUC paragraph source mismatch.")
                preview = order.get("text_preview")
                if (
                    type(order.get("index")) is not int or order["index"] != index
                    or type(order.get("start_char")) is not int or order["start_char"] != start
                    or order.get("type") != "paragraph"
                    or type(order.get("word_count")) is not int
                    or order["word_count"] != paragraph["word_count"]
                    or not isinstance(preview, str) or not preview
                    or not text.startswith(preview)
                ):
                    raise ValueError("Canonical UDUC paragraph order mismatch.")
                canonical_paragraph_by_char[start] = text

            canonical_structure_used = True

""")
    data = once(data, anchor, addition + anchor)
    anchor = b("        else:\n            classified = _classify_line(line)\n")
    addition = b("""        elif item["start_char"] in canonical_paragraph_by_char:
            classified = {
                "block_type": "paragraph",
                "heading_level": None,
                "list_type": None,
                "text": canonical_paragraph_by_char[item["start_char"]],
            }
""")
    data = once(data, anchor, addition + anchor)
    compile(data, STRUCTURE, "exec")
    return data

def module(data):
    env = {"__name__": "_isolated_structural_reader"}
    exec(compile(data, STRUCTURE, "exec"), env)
    return env["read_semantic_article_v1"]

def read_archive(path):
    need(sha(path.read_bytes()) == ZIP_SHA, "Exact source evidence archive")
    with zipfile.ZipFile(path) as z:
        need(set(z.namelist()) == {"source/semantic_article_reader.py"} | {
            f"{n}/{f}" for n in RECORDS for f in ("canonical_record.json", "verified_body.txt")
        } and len(z.namelist()) == 5, "Exact evidence archive inventory")
        source = z.read("source/semantic_article_reader.py")
        fixtures = []
        for name, expected in RECORDS.items():
            data = z.read(name + "/canonical_record.json")
            need(sha(data) == expected, name + " exact canonical record")
            record = json.loads(data.decode("utf-8-sig"))
            body = z.read(name + "/verified_body.txt").decode("utf-8")
            need(sha(body.encode("utf-8")) == record["content_hash"], name + " exact canonical body")
            fixtures.append((name, record, body))
    return source, fixtures

def test(source, revised, fixtures):
    old, new = module(source), module(revised)
    def model(fn, record, body, structure):
        return fn(body, article_id=record["document_id"], source_url=record.get("canonical_url"), title=record.get("title"), canonical_structure=structure, canonical_h1=record.get("h1"))
    for name, record, body in fixtures:
        struct = record["structure"]
        before = copy.deepcopy(struct)
        a = model(old, record, body, struct)
        b = model(new, record, body, struct)
        need(a["validation"]["valid"] and a["structure_source"] == "line_classifier", name + " exact original weakness reproduced")
        need(b["validation"]["valid"] and b["structure_source"] == "canonical_uucd", name + " canonical paragraph structure accepted")
        for key in ("created_at", "structure_source"):
            a.pop(key); b.pop(key)
        need(a == b, name + " complete structural evidence unchanged")
        need(struct == before, name + " input metadata unchanged")
        need([x["text"] for x in b["blocks"]] == [x["text"] for x in struct["paragraphs"]], name + " all canonical paragraph texts retained")
        for label, mutation in (
            ("altered paragraph text", lambda s: s["paragraphs"][0].update(text="altered")),
            ("altered paragraph offset", lambda s: s["paragraphs"][0].update(start_char=1)),
            ("missing paragraph", lambda s: s["paragraphs"].pop()),
            ("altered order", lambda s: s["document_order"][0].update(type="heading")),
            ("duplicate paragraph", lambda s: s["paragraphs"].append(copy.deepcopy(s["paragraphs"][0]))),
        ):
            bad = copy.deepcopy(struct)
            mutation(bad)
            try:
                model(new, record, body, bad)
            except ValueError as exc:
                need("Canonical UDUC paragraph" in str(exc), name + " rejects " + label)
            else:
                raise RuntimeError(name + " accepted " + label)
    # Explicit canonical type must override a heading-like surface marker.
    record = fixtures[0][1]
    body = "# Literal paragraph"
    text = body
    struct = {"structure_version":"uduc_structure_v1_2","heading_map":[],"paragraph_count":1,"section_count":0,
              "paragraphs":[{"index":1,"start_char":0,"end_char":len(text),"text":text,"char_count":len(text),"word_count":len(text.split())}],
              "document_order":[{"index":1,"start_char":0,"type":"paragraph","text_preview":text,"word_count":len(text.split())}]}
    result=model(new,record,body,struct)
    need(result["structure_source"]=="canonical_uucd" and result["blocks"][0]["block_type"]=="paragraph" and result["blocks"][0]["text"]==text,"Canonical type wins over heading-like surface markers")
    result=model(new,record,body,None)
    need(result["structure_source"]=="line_classifier","Missing canonical structure does not gain canonical designation")

def main():
    root, home = Path.cwd().resolve(), Path.home()
    need(Path(sys.executable).resolve() == (root/".venv/Scripts/python.exe").resolve(), "Exact virtual environment")
    d3_path = root/"LC_F7_4D3_COMPLETE_EVIDENTIARY_RECONCILIATION.py"
    d3_bytes = d3_path.read_bytes()
    need(sha(d3_bytes)==D3_SHA,"Exact original D3 qualification script")
    source, fixtures = read_archive(home/ZIP_NAME)
    need(sha(source)==ORIGINAL_SHA and (root/STRUCTURE).read_bytes()==source,"Exact installed structural reader preserved")
    revised=prepare(source)
    test(source,revised,fixtures)
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    candidate=home/("LINKCRAFTOR_F7_4D3_R1_CANDIDATE_"+stamp)/STRUCTURE
    candidate.parent.mkdir(parents=True,exist_ok=False)
    with candidate.open("xb") as f:
        f.write(revised)
    need(candidate.read_bytes()==revised,"Fourth structural reader candidate staged")
    candidate_hash=sha(revised)
    print("CANDIDATE SHA256:",candidate_hash)
    # The prior D3 runner retains every original assertion and fingerprint.
    # Substitute only the structural module's staged bytes at its load boundary.
    old=b"        structure=load_exact(root,STRUCTURE,current[STRUCTURE])"
    new=(
        "        correction_path=Path("+repr(str(candidate))+")\n"
        "        correction_bytes=read(correction_path,"+repr(candidate_hash)+")\n"
        "        check('Exact isolated structural correction',sha(current[STRUCTURE])=="+repr(ORIGINAL_SHA)+")\n"
        "        structure=load_exact(root,STRUCTURE,correction_bytes)\n"
        "        candidates[STRUCTURE]={'candidate_path':str(correction_path),'candidate_sha256':"+repr(candidate_hash)+",'original_sha256':"+repr(ORIGINAL_SHA)+"}"
    ).encode("utf-8")
    adjusted=once(d3_bytes,old,new)
    adjusted=once(adjusted,b'("F7_4D3_COMPLETE_EVIDENTIARY_RECONCILIATION_"+stamp+".json")',b'("F7_4D3_R1_COMPLETE_EVIDENTIARY_RECONCILIATION_"+stamp+".json")')
    env={"__name__":"_d3_r1_replay"}
    exec(compile(adjusted,str(d3_path),"exec"),env)
    status=env["main"]()
    need((root/STRUCTURE).read_bytes()==source and sha(d3_path.read_bytes())==D3_SHA,"Original application reader and D3 runner unchanged")
    if status:
        print("REVIEW REQUIRED: combined D3 replay did not pass.")
        return status
    print("R1 STATUS: F7_4D3_R1_PARAGRAPH_CORRECTION_RECONCILED")
    print("STAGED APPLICATION COMPONENTS: 4")
    print("APPLICATION PATCHES: NONE | PRODUCTION ACTIVATION: NO-GO")
    return 0

if __name__=="__main__":
    sys.exit(main())
