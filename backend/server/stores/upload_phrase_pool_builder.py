# backend/server/stores/upload_phrase_pool_builder.py
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Set

from backend.server.stores.active_phrase_set_store import load_active_phrase_set
from backend.server.stores.candidate_window_guard import candidate_window_guard
from backend.server.stores.phrase_strength_scorer import score_phrase_strength
from backend.server.stores.semantic_completeness_intelligence import (
    analyze_anchor_intent_completeness_v1,
    analyze_semantic_closure_v1,
    analyze_standalone_semantic_integrity_v1,
    repair_phrase_from_context_v1,
)
from backend.server.utils.text_normalization import fix_mojibake_text


def _data_dir() -> Path:
    return Path(__file__).resolve().parents[1] / "data"


def _ws_safe(ws: str) -> str:
    ws = (ws or "default").strip().lower()
    ws = re.sub(r"[^a-z0-9_\-]", "_", ws)[:80] or "default"
    if ws.startswith("ws_ws_"):
        ws = ws[3:]
    return ws


def _upload_phrase_index_path(ws: str) -> Path:
    return _data_dir() / f"upload_phrase_index_{_ws_safe(ws)}.json"


def _upload_phrase_pool_path(ws: str) -> Path:
    return _data_dir() / "phrase_pools" / "upload" / f"upload_phrase_pool_{_ws_safe(ws)}.json"

def _upload_phrase_pool_doc_path(ws: str, doc_id: str) -> Path:
    safe_doc = re.sub(r"[^a-zA-Z0-9_\-]", "_", str(doc_id or "").strip())
    return (
        _data_dir()
        / "phrase_pools"
        / "upload"
        / f"upload_phrase_pool_{_ws_safe(ws)}_{safe_doc}.json"
    )

def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()



def _validate_upload_phrase_source(obj):

    if not isinstance(obj, dict):

        raise ValueError(
            "Upload phrase source must contain a dictionary."
        )

    if "phrases" not in obj:

        raise ValueError(
            "Upload phrase source is missing its phrases field."
        )

    phrases = obj["phrases"]

    if not isinstance(phrases, dict):

        raise ValueError(
            "Upload phrase source phrases must be a dictionary."
        )

    for phrase, record in phrases.items():

        if not isinstance(phrase, str):

            raise ValueError(
                "Upload phrase source contains an invalid key."
            )

        if not isinstance(record, dict):

            raise ValueError(
                "Upload phrase source contains a malformed record."
            )

    return obj

def _safe_read_json(fp: Path) -> Any:
    if fp.is_symlink():
        raise RuntimeError('Upload phrase source symbolic links are not permitted.')
    try:
        raw = fp.read_text(encoding='utf-8')
    except FileNotFoundError:
        if fp.exists() or fp.is_symlink():
            raise RuntimeError('Existing upload phrase source cannot be accessed.')
        return None
    except (OSError, UnicodeError) as exc:
        raise RuntimeError('Existing upload phrase source is unreadable.') from exc

    def reject_nonfinite(value):
        raise ValueError(f'Unsupported JSON numeric constant: {value}')

    def reject_duplicate_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate upload phrase source JSON key.')
            result[key] = value
        return result
    try:
        obj = json.loads(raw, parse_constant=reject_nonfinite, object_pairs_hook=reject_duplicate_keys)
        return _validate_upload_phrase_source(obj)
    except (ValueError, TypeError) as exc:
        raise RuntimeError('Existing upload phrase source is invalid.') from exc


def _write_json(fp: Path, obj: Any) -> None:
    import os
    import tempfile
    if not isinstance(obj, dict):
        raise ValueError('Upload phrase pool output must be a dictionary.')
    if fp.is_symlink():
        raise RuntimeError('Upload phrase pool destination symbolic links are not permitted.')
    payload = json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)
    if json.loads(payload) != obj:
        raise ValueError('Upload phrase pool serialization changed its content.')
    encoded = payload.encode('utf-8')
    fp.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        fd, filename = tempfile.mkstemp(prefix='.upload_phrase_pool_', suffix='.tmp', dir=fp.parent)
        temporary_path = Path(filename)
        with os.fdopen(fd, 'wb') as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        if temporary_path.read_bytes() != encoded:
            raise RuntimeError('Temporary upload phrase pool verification failed.')
        os.replace(temporary_path, fp)
        if fp.read_bytes() != encoded:
            raise RuntimeError('Persisted upload phrase pool verification failed.')
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def _clean_text(s: Any) -> str:
    return fix_mojibake_text(str(s or "").strip())


def _safe_float(v: Any, default: float = 0.0) -> float:
    try:
        return float(v)
    except Exception:
        return default


def _clean_examples(v: Any) -> List[Dict[str, str]]:
    if not isinstance(v, list):
        return []

    out: List[Dict[str, str]] = []

    for ex in v:
        if not isinstance(ex, dict):
            continue

        item = {
            "doc_id": _clean_text(ex.get("doc_id") or ""),
            "section_id": _clean_text(ex.get("section_id") or ""),
            "snippet": _clean_text(ex.get("snippet") or ""),
        }

        if item["doc_id"] or item["section_id"] or item["snippet"]:
            out.append(item)

    return out[:5]


def _canonical_phrase(s: str) -> str:
    s = _clean_text(s).lower()
    s = re.sub(r"\s+", " ", s)
    s = re.sub(
        r"^[\"'“”‘’\(\[\{]+|[\"'“”‘’\)\]\}:;,\.\!\?]+$",
        "",
        s,
    ).strip()
    return s


def _light_normalize_phrase(phrase: str) -> str:
    phrase = _canonical_phrase(phrase)
    if not phrase:
        return ""

    lead_patterns = [
        r"^people often ask\s+",
        r"^many people ask\s+",
        r"^users often ask\s+",
        r"^many users ask\s+",
        r"^readers often ask\s+",
        r"^many readers ask\s+",
        r"^customers often ask\s+",
        r"^many customers ask\s+",
        r"^clients often ask\s+",
        r"^many clients ask\s+",
        r"^students often ask\s+",
        r"^many students ask\s+",
        r"^parents often ask\s+",
        r"^many parents ask\s+",
        r"^patients often ask\s+",
        r"^many patients ask\s+",
        r"^business owners often ask\s+",
        r"^many business owners ask\s+",
        r"^teams often ask\s+",
        r"^many teams ask\s+",
        r"^professionals often ask\s+",
        r"^many professionals ask\s+",
        r"^creators often ask\s+",
        r"^many creators ask\s+",
        r"^you may wonder\s+",
        r"^you might wonder\s+",
        r"^you may ask\s+",
        r"^you might ask\s+",
        r"^you may be asking\s+",
        r"^often ask\s+",
    ]

    for pat in lead_patterns:
        phrase = re.sub(pat, "", phrase).strip()

    return _canonical_phrase(phrase)





def _phrase_tokens_for_dominance(text: str) -> List[str]:
    return re.findall(r"[a-zA-Z][a-zA-Z0-9'-]*", _light_normalize_phrase(text))


def _looks_incomplete_after_context_repair(phrase: str) -> bool:
    tokens = _phrase_tokens_for_dominance(phrase)
    if not tokens:
        return True

    tail = tokens[-1].lower()
    phrase_l = " ".join(tokens).lower()

    bad_tails = {
        "for", "with", "about", "after", "before", "to", "as", "from",
        "hormonal", "timed", "several", "positive", "trained",
        "cervical", "family", "natural", "target", "pay", "regular",
        "few", "anovulation", "answer", "guarantee", "deserves",
    }

    if tail in bad_tails:
        return True

    # weak action/fragments that need an object or clearer head
    bad_patterns = [
        r"away after hormonal",
        r"days after positive",
        r"target pay attention",
        r"watch for egg white cervical",
        r"working with trained fertility",
        r"provider about anovulation",
        r"get universal answer",
        r"average not guarantee",
        r"focus intimacy during the few",
        r"well for people with regular",
        r"perimenopause deserves",
        r"ovulate question",
        r"months for predictable patterns",
        r"body rhythm for natural family",
    ]

    if any(re.search(pat, phrase_l) for pat in bad_patterns):
        return True

    # phrases starting with weak wrappers are usually fragments
    weak_starts = {"away", "get", "well", "focus", "provider", "average"}
    if tokens[0].lower() in weak_starts:
        return True

    return False


def _extract_record_snippet(rec: Dict[str, Any]) -> str:
    snippet = str(rec.get("snippet") or "").strip()
    if snippet:
        return snippet

    examples = rec.get("examples")
    if isinstance(examples, list):
        for ex in examples:
            if isinstance(ex, dict):
                snippet = str(ex.get("snippet") or "").strip()
                if snippet:
                    return snippet

    return ""


def _quality_gate_phrase_with_metadata(phrase: str, source_type: str = "", snippet: str = "") -> Dict[str, Any]:
    phrase = _light_normalize_phrase(phrase)

    repair_item = repair_phrase_from_context_v1(phrase, snippet)
    if isinstance(repair_item, dict) and repair_item.get("changed"):
        phrase = _light_normalize_phrase(str(repair_item.get("repaired") or phrase))

    if not phrase:
        return {"keep": False, "phrase": "", "quality_gate": {}, "strength": {}}

    if _looks_incomplete_after_context_repair(phrase):
        return {
            "keep": False,
            "phrase": "",
            "reason": "contextual_phrase_repair_failed_incomplete_anchor",
            "quality_gate": {
                "semantic_completeness": {
                    "repair": repair_item,
                    "incomplete_after_repair": True,
                }
            },
            "strength": {},
        }

    semantic_closure = analyze_semantic_closure_v1([{"phrase": phrase}])
    closure_results = semantic_closure.get("results") if isinstance(semantic_closure, dict) else []
    closure_item = closure_results[0] if closure_results else {}

    standalone_integrity = analyze_standalone_semantic_integrity_v1([{"phrase": phrase}])
    integrity_results = standalone_integrity.get("results") if isinstance(standalone_integrity, dict) else []
    integrity_item = integrity_results[0] if integrity_results else {}

    anchor_intent = analyze_anchor_intent_completeness_v1([{"phrase": phrase}])
    anchor_results = anchor_intent.get("results") if isinstance(anchor_intent, dict) else []
    anchor_intent_item = anchor_results[0] if anchor_results else anchor_intent

    if closure_item and closure_item.get("is_complete") is False:
        return {
            "keep": False,
            "phrase": "",
            "reason": "semantic_closure_incomplete",
            "quality_gate": {
                "semantic_completeness": {
                    "closure": closure_item,
                    "standalone_integrity": integrity_item,
                      "anchor_intent_completeness": anchor_intent_item,
                }
            },
            "strength": {},
        }

    if integrity_item and integrity_item.get("is_valid") is False:
        return {
            "keep": False,
            "phrase": "",
            "reason": "standalone_semantic_integrity_failed",
            "quality_gate": {
                "semantic_completeness": {
                    "closure": closure_item,
                    "standalone_integrity": integrity_item,
                      "anchor_intent_completeness": anchor_intent_item,
                }
            },
            "strength": {},
        }

    guard = candidate_window_guard(phrase, source_type=source_type or "")
    if not isinstance(guard, dict) or not guard.get("keep"):
        return {
            "keep": False,
            "phrase": "",
            "quality_gate": guard.get("quality_gate") if isinstance(guard, dict) else {},
            "strength": {},
        }

    guarded_phrase = _light_normalize_phrase(str(guard.get("phrase") or phrase))

    scored = score_phrase_strength(
        phrase=guarded_phrase,
        source_type=source_type or "",
    )

    if not isinstance(scored, dict) or not scored.get("keep"):
        return {
            "keep": False,
            "phrase": "",
            "quality_gate": guard.get("quality_gate") if isinstance(guard, dict) else {},
            "strength": scored if isinstance(scored, dict) else {},
        }

    final_phrase = _light_normalize_phrase(str(scored.get("phrase") or guarded_phrase))

    return {
        "keep": True,
        "phrase": final_phrase,
        "quality_gate": guard.get("quality_gate") if isinstance(guard, dict) else {},
        "strength": scored,
    }


def _record_score(rec: Dict[str, Any]) -> float:
    for key in ("builder_score", "score", "quality_score", "strength_score"):
        val = _safe_float(rec.get(key), 0.0)
        if val:
            return val
    return 0.0


def _extract_extractor_score(rec: Dict[str, Any]) -> float:
    info = rec.get("extractor_intelligence")
    if not isinstance(info, dict):
        return 0.0
    return _safe_float(info.get("score"), 0.0)


def _extract_quality_gate_score(rec: Dict[str, Any]) -> float:
    qg = rec.get("quality_gate")
    if not isinstance(qg, dict):
        return 0.0
    return _safe_float(qg.get("quality_gate_score"), 0.0)


def _extract_strength_score(rec: Dict[str, Any]) -> float:
    strength = rec.get("strength")
    if isinstance(strength, dict):
        for key in ("score", "quality_score", "strength_score"):
            val = _safe_float(strength.get(key), 0.0)
            if val:
                return val

    for key in ("score", "quality_score", "strength_score"):
        val = _safe_float(rec.get(key), 0.0)
        if val:
            return val

    return 0.0


def _source_priority(source_type: str) -> float:
    source_type = str(source_type or "").strip().lower()

    if source_type == "title":
        return 1.00
    if source_type in {"heading_h1", "heading_h2"}:
        return 0.95
    if source_type in {"heading_h3", "heading_h4", "heading_h5", "heading_h6"}:
        return 0.88
    if source_type in {"intent", "entity"}:
        return 0.84
    if source_type in {"noun_phrase", "action_object", "condition_phrase"}:
        return 0.78
    if source_type == "list_item":
        return 0.74

    return 0.65


def _cross_document_strength(rec: Dict[str, Any]) -> float:
    docs = rec.get("docs") if isinstance(rec.get("docs"), dict) else {}
    doc_count = len(docs)

    if doc_count >= 5:
        return 1.0
    if doc_count == 4:
        return 0.9
    if doc_count == 3:
        return 0.8
    if doc_count == 2:
        return 0.65
    if doc_count == 1:
        return 0.45

    examples = rec.get("examples") if isinstance(rec.get("examples"), list) else []
    example_docs = {str(ex.get("doc_id") or "") for ex in examples if isinstance(ex, dict)}
    example_docs.discard("")

    if len(example_docs) >= 2:
        return 0.60
    if len(example_docs) == 1:
        return 0.40

    return 0.25


def _semantic_stability(rec: Dict[str, Any]) -> float:
    phrase = _canonical_phrase(str(rec.get("phrase") or ""))
    canonical = _canonical_phrase(str(rec.get("canonical") or phrase))
    aliases = rec.get("aliases") if isinstance(rec.get("aliases"), list) else []

    if not phrase:
        return 0.0

    score = 0.70

    if canonical == phrase:
        score += 0.10

    if len(phrase.split()) in {2, 3, 4}:
        score += 0.10

    clean_aliases = [
        _light_normalize_phrase(str(a or ""))
        for a in aliases
        if _light_normalize_phrase(str(a or ""))
    ]

    if len(clean_aliases) <= 2:
        score += 0.05
    elif len(clean_aliases) >= 5:
        score -= 0.10

    return max(0.0, min(1.0, round(score, 4)))


def _ranking_priority(builder_score: float) -> str:
    if builder_score >= 0.85:
        return "HIGH"
    if builder_score >= 0.65:
        return "MEDIUM"
    return "LOW"


def _build_builder_intelligence(rec: Dict[str, Any]) -> Dict[str, Any]:
    extractor_score = _extract_extractor_score(rec)
    quality_gate_score = _extract_quality_gate_score(rec)
    strength_score = _extract_strength_score(rec)
    source_score = _source_priority(str(rec.get("source_type") or ""))
    cross_doc_score = _cross_document_strength(rec)
    semantic_score = _semantic_stability(rec)

    builder_score = (
        (extractor_score * 0.20)
        + (quality_gate_score * 0.20)
        + (strength_score * 0.25)
        + (source_score * 0.15)
        + (cross_doc_score * 0.10)
        + (semantic_score * 0.10)
    )

    builder_score = round(max(0.0, min(1.0, builder_score)), 4)

    return {
        "builder_score": builder_score,
        "ranking_priority": _ranking_priority(builder_score),
        "signals": {
            "extractor_score": round(extractor_score, 4),
            "quality_gate_score": round(quality_gate_score, 4),
            "strength_score": round(strength_score, 4),
            "source_priority": round(source_score, 4),
            "cross_document_strength": round(cross_doc_score, 4),
            "semantic_stability": round(semantic_score, 4),
        },
        "layers": [
            "temporal_reasoning",
            "entity_map",
            "topic_coherence",
            "cross_document_reasoning",
            "long_context_compression",
            "cross_knowledge_fusion",
            "ontology_alignment",
            "intelligent_data_compression",
            "workspace_isolation",
            "explainability",
            "qa_regression_readiness",
        ],
    }


def _preserve_intelligence_metadata(clean_rec: Dict[str, Any], gate_result: Dict[str, Any]) -> None:
    extractor_intelligence = (
        clean_rec.get("extractor_intelligence")
        if isinstance(clean_rec.get("extractor_intelligence"), dict)
        else {}
    )

    quality_gate = (
        clean_rec.get("quality_gate")
        if isinstance(clean_rec.get("quality_gate"), dict)
        else {}
    )

    if not quality_gate and isinstance(gate_result.get("quality_gate"), dict):
        quality_gate = gate_result.get("quality_gate") or {}

    strength = clean_rec.get("strength") if isinstance(clean_rec.get("strength"), dict) else {}

    if isinstance(gate_result.get("strength"), dict):
        strength = gate_result.get("strength") or strength

    clean_rec["extractor_intelligence"] = extractor_intelligence
    clean_rec["quality_gate"] = quality_gate
    clean_rec["strength"] = strength


def _merge_phrase_records(target_key: str, records: List[Dict[str, Any]]) -> Dict[str, Any]:
    records = sorted(records, key=lambda r: -_record_score(r))
    first = dict(records[0])
    first["phrase"] = target_key
    first["canonical"] = target_key

    count_total = 0
    docs: Dict[str, int] = {}
    sections: List[str] = []
    examples: List[Dict[str, Any]] = []
    aliases: List[str] = []
    seen_aliases: Set[str] = set()
    source_type = first.get("source_type", "unknown")
    tier = first.get("tier", "C")
    first_seen_vals: List[str] = []
    last_seen_vals: List[str] = []
    best_score = _record_score(first)

    best_extractor_intelligence = (
        first.get("extractor_intelligence")
        if isinstance(first.get("extractor_intelligence"), dict)
        else {}
    )
    best_quality_gate = (
        first.get("quality_gate")
        if isinstance(first.get("quality_gate"), dict)
        else {}
    )
    best_strength = first.get("strength") if isinstance(first.get("strength"), dict) else {}
    best_builder_intelligence = (
        first.get("builder_intelligence")
        if isinstance(first.get("builder_intelligence"), dict)
        else {}
    )

    for rec in records:
        rec_score = _record_score(rec)
        count_total += int(rec.get("count_total") or 0)
        best_score = max(best_score, rec_score)

        if rec_score >= best_score:
            if isinstance(rec.get("extractor_intelligence"), dict):
                best_extractor_intelligence = rec.get("extractor_intelligence") or {}
            if isinstance(rec.get("quality_gate"), dict):
                best_quality_gate = rec.get("quality_gate") or {}
            if isinstance(rec.get("strength"), dict):
                best_strength = rec.get("strength") or {}
            if isinstance(rec.get("builder_intelligence"), dict):
                best_builder_intelligence = rec.get("builder_intelligence") or {}

        rec_docs = rec.get("docs") if isinstance(rec.get("docs"), dict) else {}
        for d, c in rec_docs.items():
            docs[str(d)] = int(docs.get(str(d)) or 0) + int(c or 0)

        rec_sections = rec.get("sections") if isinstance(rec.get("sections"), list) else []
        for s in rec_sections:
            x = _clean_text(s)
            if x and x not in sections:
                sections.append(x)

        rec_examples = rec.get("examples") if isinstance(rec.get("examples"), list) else []
        for ex in rec_examples:
            if len(examples) >= 5:
                break
            if not isinstance(ex, dict):
                continue

            cleaned_ex = {
                "doc_id": _clean_text(ex.get("doc_id") or ""),
                "section_id": _clean_text(ex.get("section_id") or ""),
                "snippet": _clean_text(ex.get("snippet") or ""),
            }

            if cleaned_ex["doc_id"] or cleaned_ex["section_id"] or cleaned_ex["snippet"]:
                examples.append(cleaned_ex)

        rec_source_type = str(rec.get("source_type") or "")

        old_phrase = _light_normalize_phrase(str(rec.get("phrase") or ""))
        old_canonical = _light_normalize_phrase(str(rec.get("canonical") or ""))

        candidate_aliases: List[str] = []

        if old_phrase and old_phrase != target_key:
            candidate_aliases.append(old_phrase)

        if old_canonical and old_canonical != target_key:
            candidate_aliases.append(old_canonical)

        rec_aliases = rec.get("aliases") if isinstance(rec.get("aliases"), list) else []
        for a in rec_aliases:
            aa = _light_normalize_phrase(str(a or ""))
            if aa and aa != target_key:
                candidate_aliases.append(aa)

        for a in candidate_aliases:
            if a and a != target_key and a not in seen_aliases:
                aliases.append(a)
                seen_aliases.add(a)

        if rec_source_type in {
            "title",
            "heading_h1",
            "heading_h2",
            "heading_h3",
            "list_item",
            "entity",
            "intent",
        }:
            source_type = rec_source_type

        rec_tier = str(rec.get("tier") or "")
        if rec_tier == "A":
            tier = "A"
        elif rec_tier == "B" and tier != "A":
            tier = "B"

        fs = str(rec.get("first_seen") or "")
        ls = str(rec.get("last_seen") or "")
        if fs:
            first_seen_vals.append(fs)
        if ls:
            last_seen_vals.append(ls)

    first["count_total"] = count_total
    first["docs"] = docs
    first["sections"] = sections
    first["examples"] = examples[:5]
    first["aliases"] = aliases[:5]
    first["source_type"] = source_type
    first["tier"] = tier
    first["score"] = best_score
    first["extractor_intelligence"] = best_extractor_intelligence
    first["quality_gate"] = best_quality_gate
    first["strength"] = best_strength
    first["first_seen"] = min(first_seen_vals) if first_seen_vals else first.get("first_seen", "")
    first["last_seen"] = max(last_seen_vals) if last_seen_vals else first.get("last_seen", "")

    first["builder_intelligence"] = _build_builder_intelligence(first)
    first["builder_score"] = first["builder_intelligence"]["builder_score"]
    first["ranking_priority"] = first["builder_intelligence"]["ranking_priority"]

    return first


def _canonical_merge_phrases(phrases: Dict[str, Any]) -> Dict[str, Any]:
    merged: Dict[str, Any] = {}

    for old_key, rec in phrases.items():
        if not isinstance(rec, dict):
            continue

        target_key = _canonical_phrase(str(old_key or ""))

        if not target_key:
            continue

        existing = merged.get(target_key)

        if existing and isinstance(existing, dict):
            merged[target_key] = _merge_phrase_records(target_key, [existing, rec])
        else:
            merged[target_key] = rec

    return merged


def _sort_phrase_dict(phrases: Dict[str, Any]) -> Dict[str, Any]:
    sorted_items = sorted(
        phrases.items(),
        key=lambda kv: (
            -float(kv[1].get("builder_score") or kv[1].get("score") or kv[1].get("quality_score") or 0.0)
            if isinstance(kv[1], dict)
            else 0.0,
            kv[0],
        ),
    )
    return {k: v for k, v in sorted_items}


def _extract_indexed_doc_ids(phrases: Dict[str, Any]) -> Set[str]:
    indexed_doc_ids: Set[str] = set()

    for rec in phrases.values():
        if not isinstance(rec, dict):
            continue

        docs = rec.get("docs") if isinstance(rec.get("docs"), dict) else {}
        indexed_doc_ids.update(str(k) for k in docs.keys() if str(k).strip())

    return indexed_doc_ids


def _filter_by_active_membership(
    phrases: Dict[str, Any],
    usable_active_ids: Set[str],
) -> Dict[str, Any]:

    import copy

    filtered: Dict[str, Any] = {}

    allowed = {
        value
        for value in usable_active_ids
        if isinstance(value, str) and value
    }

    if not allowed:
        return filtered

    for phrase, rec in phrases.items():

        if not isinstance(rec, dict):
            continue

        docs = rec.get("docs")

        if not isinstance(docs, dict):
            continue

        selected_docs = {}

        for doc_id, count in docs.items():

            if not isinstance(doc_id, str):
                continue

            if doc_id not in allowed:
                continue

            if type(count) is not int or count <= 0:

                raise RuntimeError(
                    "Invalid document occurrence count."
                )

            selected_docs[doc_id] = count

        if not selected_docs:
            continue

        gated_phrase = _light_normalize_phrase(phrase)

        if not gated_phrase:
            continue

        projected = copy.deepcopy(rec)

        projected["docs"] = selected_docs

        projected["count_total"] = sum(
            selected_docs.values()
        )

        selected_examples = []

        examples = rec.get("examples")

        if isinstance(examples, list):

            for example in examples:

                if not isinstance(example, dict):
                    continue

                doc_id = example.get("doc_id")

                if (
                    isinstance(doc_id, str)
                    and doc_id in selected_docs
                ):

                    selected_examples.append(
                        copy.deepcopy(example)
                    )

        projected["examples"] = selected_examples

        section_ids = []

        for example in selected_examples:

            section = example.get("section_id")

            if (
                isinstance(section, str)
                and section.strip()
                and section not in section_ids
            ):

                section_ids.append(section)

        projected["sections"] = section_ids

        if gated_phrase in filtered:

            projected = _merge_phrase_records(
                gated_phrase,
                [
                    filtered[gated_phrase],
                    projected,
                ]
            )

        filtered[gated_phrase] = projected

    return filtered


def _copy_all_phrases(phrases: Dict[str, Any]) -> Dict[str, Any]:
    filtered: Dict[str, Any] = {}

    for phrase, rec in phrases.items():
        if not isinstance(rec, dict):
            continue

        gated_phrase = _light_normalize_phrase(phrase)
        if gated_phrase:
            filtered[gated_phrase] = rec

    return filtered

def _matches_builder_noise_pattern(phrase: str) -> bool:
    text = _light_normalize_phrase(str(phrase or ""))
    if not text:
        return True

    patterns = [
        # conversational/video/article residue
        r"\b(thanks\s+for\s+watching|thanks\s+for\s+reading|quick\s+reminder)\b",
        # weak verb + vague duration fragment
        r"^(go|goes|went|going|come|comes|came|coming)\s+\w+\s+(days|weeks|months|years)$",
        # search-intent leakage from narration
        r"\b(search|searched|searching|looked|looking)\s+for\s+(how|what|when|why|where)\b",

        # broken emotional/narrative action fragments
        r"\b(derail|ruin|wreck|confuse|frustrate)\s+(many|some|your|the)?\s*\w+\b",

        # vague friend/best-friend metaphor fragments
        r"\b(best\s+friend|friend)\s+for\s+\w+\b",

        # broken action phrase with weak verb after subject
        r"^\w+\s+\w+\s+(shoot|shoots|go|goes|went|come|comes|came)$",

        # broken 'number + concept' residue
        r"^number\s+\w+(\s+\w+)?$",

        # vague method/evaluation fragments
        r"^(accurate|safe|easy|simple|better|best)\s+each\s+\w+$",

        # violent/deadline metaphor residue, not a useful anchor
        r"\b(drop\s+dead|dead\s+day)\b",
    ]

    return any(re.search(pattern, text) for pattern in patterns)





def _generation_read_json_v1(path):

    def unique_keys(pairs):

        result = {}

        for key, value in pairs:

            if key in result:
                raise ValueError("Duplicate JSON key.")

            result[key] = value

        return result

    def invalid_constant(value):
        raise ValueError("Invalid JSON numeric constant.")

    if path.is_symlink():
        raise RuntimeError("Generation symbolic link prohibited.")

    try:

        raw = path.read_bytes()

        obj = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=unique_keys,
            parse_constant=invalid_constant,
        )

    except (ValueError, OSError, UnicodeError) as exc:

        raise RuntimeError(
            "Generation file unavailable or invalid."
        ) from exc

    if not isinstance(obj, dict):
        raise RuntimeError("Invalid generation object.")

    return raw, obj


def _generation_fingerprint_v1(payload):

    import hashlib

    try:

        raw = json.dumps(
            payload,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")

    except (ValueError, TypeError, UnicodeError) as exc:

        raise RuntimeError(
            "Invalid fingerprint payload."
        ) from exc

    return hashlib.sha256(raw).hexdigest()


def _generation_paths_v1(workspace_id):

    import re

    ws = _ws_safe(workspace_id)

    if not isinstance(ws, str) or not re.fullmatch(
        r"[A-Za-z0-9_-]+", ws
    ):
        raise RuntimeError("Invalid workspace identity.")

    pool = Path(_upload_phrase_pool_path(ws))

    if pool.is_symlink():
        raise RuntimeError("Invalid workspace pool path.")

    pool = pool.resolve()

    manifest = pool.parent / (
        f"upload_generation_{ws}.json"
    )

    return ws, pool, manifest


def load_committed_upload_phrase_pool_v1(
    workspace_id,
    document_id=None,
):

    raise RuntimeError('RETIRED_COMPONENT: upload_phrase_pool_builder.py::load_committed_upload_phrase_pool_v1')
    import re

    ws, workspace_path, manifest_path = (
        _generation_paths_v1(workspace_id)
    )

    folder = workspace_path.parent

    initial, manifest = (
        _generation_read_json_v1(manifest_path)
    )

    if manifest.get("schema_version") != (
        "upload_phrase_generation_v1"
    ):
        raise RuntimeError("Invalid generation schema.")

    if manifest.get("workspace_id") != ws:
        raise RuntimeError("Manifest workspace mismatch.")

    generation_id = manifest.get("generation_id")

    if (
        not isinstance(generation_id, str)
        or not re.fullmatch(
            r"[0-9a-f]{32}", generation_id
        )
    ):
        raise RuntimeError("Invalid generation identity.")

    if manifest.get("status") != "COMMITTED":
        raise RuntimeError("Generation is not committed.")

    if (
        not isinstance(manifest.get("committed_at"), str)
        or not manifest["committed_at"]
    ):
        raise RuntimeError("Completion evidence missing.")

    entries = manifest.get("files")

    if not isinstance(entries, list) or not entries:
        raise RuntimeError("Generation inventory missing.")

    if (
        type(manifest.get("output_count")) is not int
        or manifest["output_count"] != len(entries)
    ):
        raise RuntimeError("Output count mismatch.")

    if (
        type(manifest.get("document_count")) is not int
        or manifest["document_count"] != len(entries) - 1
    ):
        raise RuntimeError("Document count mismatch.")

    seen_paths = set()
    seen_documents = set()
    workspace_count = 0
    requested = None

    for entry in entries:

        if not isinstance(entry, dict):
            raise RuntimeError("Invalid manifest entry.")

        filename = entry.get("filename")
        doc = entry.get("document_id")
        expected_hash = entry.get("sha256")

        if (
            not isinstance(filename, str)
            or not filename
            or "/" in filename
            or "\\" in filename
            or ":" in filename
            or filename in {".", ".."}
        ):
            raise RuntimeError("Invalid output filename.")

        if (
            not isinstance(expected_hash, str)
            or not re.fullmatch(
                r"[0-9a-f]{64}", expected_hash
            )
        ):
            raise RuntimeError("Invalid output fingerprint.")

        path = folder / filename

        if path.is_symlink():
            raise RuntimeError("Output symbolic link prohibited.")

        path = path.resolve()

        if path.parent != folder or path in seen_paths:
            raise RuntimeError("Invalid or duplicate output path.")

        seen_paths.add(path)

        if doc is None:

            workspace_count += 1
            expected = workspace_path

        else:

            if (
                not isinstance(doc, str)
                or not doc.strip()
                or doc in seen_documents
            ):
                raise RuntimeError("Invalid document identity.")

            seen_documents.add(doc)

            expected = Path(
                _upload_phrase_pool_doc_path(ws, doc)
            ).resolve()

        if path != expected:
            raise RuntimeError("Output identity mismatch.")

        _, payload = _generation_read_json_v1(path)

        if payload.get("workspace_id") != ws:
            raise RuntimeError("Pool workspace mismatch.")

        if payload.get("document_id") != doc:
            raise RuntimeError("Pool document mismatch.")

        phrases = payload.get("phrases")

        if not isinstance(phrases, dict):
            raise RuntimeError("Invalid phrase mapping.")

        if any(
            not isinstance(value, dict)
            for value in phrases.values()
        ):
            raise RuntimeError("Invalid phrase record.")

        if (
            type(payload.get("phrase_count")) is not int
            or payload["phrase_count"] != len(phrases)
        ):
            raise RuntimeError("Phrase count mismatch.")

        if (
            _generation_fingerprint_v1(payload)
            != expected_hash
        ):
            raise RuntimeError("Output fingerprint mismatch.")

        if doc == document_id:
            requested = payload

    if workspace_count != 1:
        raise RuntimeError("Workspace population mismatch.")

    if len(seen_documents) != manifest["document_count"]:
        raise RuntimeError("Document population mismatch.")

    final, _ = _generation_read_json_v1(manifest_path)

    if final != initial:
        raise RuntimeError("Generation changed during reading.")

    if requested is None:
        raise RuntimeError("Requested pool is not committed.")

    return requested


def inspect_upload_phrase_generation_v1(workspace_id):

    return {'workspace_id': _ws_safe(workspace_id), 'status': 'RETIRED', 'verified': False, 'generation_id': None, 'operationally_eligible': False, 'historical_evidence_retained': True}
    result = {
        "workspace_id": _ws_safe(workspace_id),
        "status": "INVALID",
        "verified": False,
        "generation_id": None,
    }

    try:

        ws, pool, manifest_path = (
            _generation_paths_v1(workspace_id)
        )

        if manifest_path.is_symlink():
            return result

        try:
            manifest_path.stat()

        except FileNotFoundError:

            result["status"] = (
                "UNVERIFIED_LEGACY"
                if pool.exists()
                else "ABSENT"
            )

            return result

        initial, manifest = (
            _generation_read_json_v1(manifest_path)
        )

        if (
            manifest.get("workspace_id") != ws
            or manifest.get("schema_version")
                != "upload_phrase_generation_v1"
        ):
            return result

        result["generation_id"] = (
            manifest.get("generation_id")
        )

        status = manifest.get("status")

        if not isinstance(status, str):
            return result

        if status in {
            "PUBLISHING", "FAILED", "INVALIDATED"
        }:

            result["status"] = status
            return result

        if status != "COMMITTED":
            return result

        load_committed_upload_phrase_pool_v1(ws)

        final, _ = _generation_read_json_v1(manifest_path)

        if final != initial:

            result["status"] = "CHANGED"
            return result

        result["status"] = "COMMITTED"
        result["verified"] = True

    except (RuntimeError, ValueError, OSError):

        result["status"] = "INVALID"

    return result


import threading as _upload_generation_threading

_UPLOAD_GENERATION_MUTEXES = {}
_UPLOAD_GENERATION_MUTEX_GUARD = (
    _upload_generation_threading.Lock()
)
_UPLOAD_GENERATION_LOCAL = (
    _upload_generation_threading.local()
)


def upload_phrase_generation_transaction_v1(workspace_id):

    import os
    import time

    from contextlib import contextmanager

    ws, pool, manifest = (
        _generation_paths_v1(workspace_id)
    )

    lock_path = pool.parent / (
        f"upload_generation_{ws}.lock"
    )

    key = os.path.normcase(str(lock_path))

    @contextmanager
    def transaction():

        active = getattr(
            _UPLOAD_GENERATION_LOCAL,
            "active",
            None
        )

        if active is None:

            active = set()
            _UPLOAD_GENERATION_LOCAL.active = active

        if key in active:
            yield
            return

        with _UPLOAD_GENERATION_MUTEX_GUARD:

            mutex = _UPLOAD_GENERATION_MUTEXES.setdefault(
                key,
                _upload_generation_threading.RLock()
            )

        if not mutex.acquire(timeout=30):

            raise TimeoutError(
                "Generation thread lock timeout."
            )

        try:

            lock_path.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            if lock_path.is_symlink():
                raise RuntimeError("Invalid lock path.")

            with lock_path.open("a+b") as handle:

                acquired = False
                deadline = time.monotonic() + 30

                try:

                    if os.name == "nt":

                        import msvcrt

                        while not acquired:

                            try:

                                handle.seek(0)

                                msvcrt.locking(
                                    handle.fileno(),
                                    msvcrt.LK_NBLCK,
                                    1
                                )

                                acquired = True

                            except OSError:

                                if time.monotonic() >= deadline:
                                    raise TimeoutError(
                                        "Generation process lock timeout."
                                    )

                                time.sleep(0.05)

                    else:

                        import fcntl

                        while not acquired:

                            try:

                                fcntl.flock(
                                    handle.fileno(),
                                    fcntl.LOCK_EX |
                                    fcntl.LOCK_NB
                                )

                                acquired = True

                            except BlockingIOError:

                                if time.monotonic() >= deadline:
                                    raise TimeoutError(
                                        "Generation process lock timeout."
                                    )

                                time.sleep(0.05)

                    handle.seek(0, os.SEEK_END)

                    if handle.tell() == 0:

                        handle.write(b"\0")
                        handle.flush()

                    active.add(key)

                    try:
                        yield

                    finally:
                        active.discard(key)

                finally:

                    if acquired:

                        if os.name == "nt":

                            handle.seek(0)

                            msvcrt.locking(
                                handle.fileno(),
                                msvcrt.LK_UNLCK,
                                1
                            )

                        else:

                            fcntl.flock(
                                handle.fileno(),
                                fcntl.LOCK_UN
                            )

        finally:

            mutex.release()

    return transaction()


def invalidate_upload_phrase_generation_v1(
    workspace_id,
    *,
    reason,
    expected_pool_path=None,
):

    raise RuntimeError('RETIRED_COMPONENT: upload_phrase_pool_builder.py::invalidate_upload_phrase_generation_v1')
    import uuid

    from datetime import datetime, timezone

    ws, pool, manifest = (
        _generation_paths_v1(workspace_id)
    )

    if expected_pool_path is not None:

        if pool != Path(expected_pool_path).resolve():
            raise RuntimeError("Session pool path mismatch.")

    with upload_phrase_generation_transaction_v1(ws):

        marker = {
            "schema_version": "upload_phrase_generation_v1",
            "workspace_id": ws,
            "generation_id": uuid.uuid4().hex,
            "status": "INVALIDATED",
            "reason": str(reason),
            "invalidated_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "output_count": 0,
            "document_count": 0,
            "files": [],
        }

        _write_json(manifest, marker)

        return marker

def _publish_upload_phrase_generation_v1(workspace_id, outputs):
    """Publish prepared pools with explicit generation evidence.

    Existing pool paths and payload schemas are retained.
    The manifest contains metadata and fingerprints only.

    Consumers must independently enforce manifest status
    and fingerprints before treating a generation as valid.
    """
    import hashlib
    import os
    import time
    import uuid
    from datetime import datetime, timezone
    ws = _ws_safe(workspace_id)
    if not isinstance(outputs, list) or not outputs:
        raise ValueError('No prepared phrase pool outputs.')
    workspace_path = Path(_upload_phrase_pool_path(ws)).resolve()
    folder = workspace_path.parent
    manifest_path = folder / f'upload_generation_{ws}.json'
    lock_path = folder / f'upload_generation_{ws}.lock'

    def timestamp():
        return datetime.now(timezone.utc).isoformat()

    def fingerprint(payload):
        encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')
        return hashlib.sha256(encoded).hexdigest()
    prepared = []
    seen_paths = set()
    seen_documents = set()
    workspace_outputs = 0
    for path, payload in outputs:
        path = Path(path)
        if path.is_symlink():
            raise RuntimeError('Phrase pool symbolic links are prohibited.')
        path = path.resolve()
        if path.parent != folder:
            raise ValueError('Phrase pool output escaped its storage directory.')
        if path in seen_paths:
            raise ValueError('Duplicate phrase pool output path.')
        if not isinstance(payload, dict):
            raise ValueError('Invalid phrase pool output.')
        if payload.get('workspace_id') != ws:
            raise ValueError('Phrase pool workspace identity mismatch.')
        phrases = payload.get('phrases')
        if not isinstance(phrases, dict):
            raise ValueError('Invalid phrase pool phrase mapping.')
        if payload.get('phrase_count') != len(phrases):
            raise ValueError('Phrase pool count mismatch.')
        document_id = payload.get('document_id')
        if path == workspace_path:
            if document_id:
                raise ValueError('Workspace pool contains document identity.')
            workspace_outputs += 1
        else:
            if not isinstance(document_id, str) or not document_id.strip():
                raise ValueError('Document pool identity missing.')
            expected_path = Path(_upload_phrase_pool_doc_path(ws, document_id)).resolve()
            if path != expected_path:
                raise ValueError('Document pool path identity mismatch.')
            if document_id in seen_documents:
                raise ValueError('Duplicate document pool identity.')
            seen_documents.add(document_id)
        encoded = json.dumps(payload, ensure_ascii=False, allow_nan=False)
        detached = json.loads(encoded)
        if detached != payload:
            raise ValueError('Phrase pool serialization changed content.')
        prepared.append({'path': path, 'payload': detached, 'document_id': document_id, 'sha256': fingerprint(detached)})
        seen_paths.add(path)
    if workspace_outputs != 1:
        raise ValueError('Exactly one workspace pool is required.')
    prepared.sort(key=lambda item: (item['path'] != workspace_path, item['path'].name))
    folder.mkdir(parents=True, exist_ok=True)
    if manifest_path.is_symlink() or lock_path.is_symlink():
        raise RuntimeError('Generation metadata symbolic links are prohibited.')
    with upload_phrase_generation_transaction_v1(ws):
        generation_id = uuid.uuid4().hex
        manifest = {'schema_version': 'upload_phrase_generation_v1', 'workspace_id': ws, 'generation_id': generation_id, 'status': 'PUBLISHING', 'started_at': timestamp(), 'output_count': len(prepared), 'document_count': len(seen_documents), 'files': [{'filename': item['path'].name, 'document_id': item['document_id'], 'sha256': item['sha256']} for item in prepared]}
        _write_json(manifest_path, manifest)
        try:
            for item in prepared:
                _write_json(item['path'], item['payload'])
            for item in prepared:
                actual = json.loads(item['path'].read_text(encoding='utf-8'))
                if fingerprint(actual) != item['sha256']:
                    raise RuntimeError('Published phrase pool fingerprint mismatch.')
            manifest['status'] = 'COMMITTED'
            manifest['committed_at'] = timestamp()
            _write_json(manifest_path, manifest)
        except Exception:
            manifest['status'] = 'FAILED'
            manifest.pop('committed_at', None)
            manifest['failed_at'] = timestamp()
            try:
                _write_json(manifest_path, manifest)
            except Exception:
                pass
            raise
        return manifest

def _validate_upload_source_workspace_v1(
    workspace_id,
    source,
):

    ws = _ws_safe(workspace_id)

    if source is None:

        return {"phrases": {}}

    source = _validate_upload_phrase_source(source)

    identity = source.get("workspace_id")

    if "workspace_id" in source:

        if (
            not isinstance(identity, str)
            or identity != ws
        ):

            raise RuntimeError(
                "Upload phrase source workspace mismatch."
            )

    elif source["phrases"]:

        raise RuntimeError(
            "Nonempty upload phrase source lacks workspace identity."
        )

    return source


def build_upload_phrase_pool(ws: str) -> Dict[str, Any]:
    raise RuntimeError('RETIRED_COMPONENT: upload_phrase_pool_builder.py::build_upload_phrase_pool')
    with upload_phrase_generation_transaction_v1(ws):
        _generation_outputs = []
        ws = _ws_safe(ws)
        src_path = _upload_phrase_index_path(ws)
        pool_path = _upload_phrase_pool_path(ws)
        src = _validate_upload_source_workspace_v1(ws, _safe_read_json(src_path))
        raw_phrases = src.get('phrases') if isinstance(src.get('phrases'), dict) else {}
        phrases: Dict[str, Any] = {}
        for k, v in raw_phrases.items():
            nk = _clean_text(k)
            if not nk or not isinstance(v, dict):
                continue
            clean_rec = dict(v)
            source_type = _clean_text(clean_rec.get('source_type') or '')
            phrase_text = _light_normalize_phrase(_clean_text(clean_rec.get('phrase') or nk))
            if not phrase_text:
                continue
            gate_result = _quality_gate_phrase_with_metadata(phrase_text, source_type=source_type or '', snippet=_extract_record_snippet(clean_rec))
            gate_reason = str(gate_result.get('reason') or '')
            hard_pool_reject = gate_reason in {'malformed_wrapper', 'malformed_wrapper_validation_failed', 'orphan_tail', 'orphan_tail_start', 'boundary_spillover', 'prefix_suffix_spillover', 'sentence_fragment', 'sentence_fragment_phrase', 'semantic_anchor_validation_failed', 'semantic_closure_incomplete', 'standalone_semantic_integrity_failed'}
            if not gate_result.get('keep') and hard_pool_reject:
                continue
            phrase_text = _light_normalize_phrase(str(gate_result.get('phrase') or phrase_text))
            if not phrase_text:
                continue
            if _matches_builder_noise_pattern(phrase_text):
                continue
            canonical_text = _light_normalize_phrase(_clean_text(clean_rec.get('canonical') or phrase_text))
            if not canonical_text:
                canonical_text = phrase_text
            _preserve_intelligence_metadata(clean_rec, gate_result)
            clean_rec['phrase'] = phrase_text
            clean_rec['canonical'] = canonical_text
            strength_score = _extract_strength_score(clean_rec)
            if 'score' not in clean_rec or not _safe_float(clean_rec.get('score'), 0.0):
                clean_rec['score'] = strength_score
            if isinstance(clean_rec.get('aliases'), list):
                clean_aliases: List[str] = []
                seen_aliases: Set[str] = set()
                for x in clean_rec['aliases']:
                    ax = _light_normalize_phrase(str(x or ''))
                    if not ax or ax == phrase_text or ax in seen_aliases:
                        continue
                    clean_aliases.append(ax)
                    seen_aliases.add(ax)
                clean_rec['aliases'] = clean_aliases[:5]
            else:
                clean_rec['aliases'] = []
            if isinstance(clean_rec.get('sections'), list):
                clean_rec['sections'] = [_clean_text(x) for x in clean_rec['sections'] if _clean_text(x)]
            else:
                clean_rec['sections'] = []
            if isinstance(clean_rec.get('examples'), list):
                clean_rec['examples'] = _clean_examples(clean_rec['examples'])
            else:
                clean_rec['examples'] = []
            clean_rec['builder_intelligence'] = _build_builder_intelligence(clean_rec)
            clean_rec['builder_score'] = clean_rec['builder_intelligence']['builder_score']
            clean_rec['ranking_priority'] = clean_rec['builder_intelligence']['ranking_priority']
            existing = phrases.get(phrase_text)
            if existing and isinstance(existing, dict):
                existing_score = _safe_float(existing.get('builder_score'), 0.0)
                new_score = _safe_float(clean_rec.get('builder_score'), 0.0)
                if new_score > existing_score:
                    phrases[phrase_text] = clean_rec
            else:
                phrases[phrase_text] = clean_rec
        active = load_active_phrase_set(ws)
        active_doc_ids = active.get('active_upload_ids') if isinstance(active.get('active_upload_ids'), list) else []
        if not active_doc_ids:
            active_doc_ids = active.get('active_document_ids') if isinstance(active.get('active_document_ids'), list) else []
        active_doc_ids = [str(x).strip() for x in active_doc_ids if str(x).strip()]
        active_doc_set = set(active_doc_ids)
        indexed_doc_ids = _extract_indexed_doc_ids(phrases)
        usable_active_ids = active_doc_set.intersection(indexed_doc_ids)
        active_phrase_set_used = False
        active_filter_reason = 'no_active_document_ids'
        filtered = _copy_all_phrases(phrases)
        active_phrase_set_used = False
        if active_doc_set and usable_active_ids:
            active_filter_reason = 'workspace_pool_all_indexed_phrases_active_docs_ignored'
        elif active_doc_set and (not usable_active_ids):
            active_filter_reason = 'workspace_pool_all_indexed_phrases_stale_active_membership_ignored'
        else:
            active_filter_reason = 'workspace_pool_all_indexed_phrases_no_active_membership'
        filtered = _canonical_merge_phrases(filtered)
        filtered = _sort_phrase_dict(filtered)
        priority_counts = {'HIGH': 0, 'MEDIUM': 0, 'LOW': 0}
        for rec in filtered.values():
            if not isinstance(rec, dict):
                continue
            priority = str(rec.get('ranking_priority') or 'LOW')
            if priority not in priority_counts:
                priority = 'LOW'
            priority_counts[priority] += 1
        obj = {'workspace_id': ws, 'updated_at': _now_iso(), 'source_phrase_count': len(raw_phrases), 'quality_filtered_source_count': len(phrases), 'phrase_count': len(filtered), 'active_phrase_set_used': active_phrase_set_used, 'active_filter_reason': active_filter_reason, 'active_document_ids_count': len(active_doc_set), 'usable_active_document_ids_count': len(usable_active_ids), 'indexed_document_ids_count': len(indexed_doc_ids), 'builder_intelligence_summary': {'enabled': True, 'mode': 'exact_anchor_preserving_membership_safe_universal_builder', 'ranking_priority_counts': priority_counts, 'layers': ['temporal_reasoning', 'entity_map', 'topic_coherence', 'cross_document_reasoning', 'long_context_compression', 'semantic_completeness_intelligence', 'cross_knowledge_fusion', 'ontology_alignment', 'intelligent_data_compression', 'workspace_isolation', 'stale_active_membership_recovery', 'explainability', 'qa_regression_readiness']}, 'phrases': filtered}
        _generation_outputs.append((pool_path, obj))
        for indexed_doc_id in sorted(indexed_doc_ids):
            doc_filtered = _filter_by_active_membership(phrases, {indexed_doc_id})
            doc_filtered = _canonical_merge_phrases(doc_filtered)
            doc_filtered = _sort_phrase_dict(doc_filtered)
            doc_priority_counts = {'HIGH': 0, 'MEDIUM': 0, 'LOW': 0}
            for rec in doc_filtered.values():
                if not isinstance(rec, dict):
                    continue
                priority = str(rec.get('ranking_priority') or 'LOW')
                if priority not in doc_priority_counts:
                    priority = 'LOW'
                doc_priority_counts[priority] += 1
            doc_obj = dict(obj)
            doc_obj['phrase_count'] = len(doc_filtered)
            doc_obj['active_phrase_set_used'] = False
            doc_obj['active_filter_reason'] = 'document_specific_pool_by_doc_id'
            doc_obj['active_document_ids_count'] = 1
            doc_obj['usable_active_document_ids_count'] = 1
            doc_obj['document_specific_pool'] = True
            doc_obj['document_id'] = indexed_doc_id
            doc_obj['builder_intelligence_summary'] = dict(obj.get('builder_intelligence_summary') or {})
            doc_obj['builder_intelligence_summary']['ranking_priority_counts'] = doc_priority_counts
            doc_obj['phrases'] = doc_filtered
            _generation_outputs.append((_upload_phrase_pool_doc_path(ws, indexed_doc_id), doc_obj))
        _publish_upload_phrase_generation_v1(ws, _generation_outputs)
        return obj






