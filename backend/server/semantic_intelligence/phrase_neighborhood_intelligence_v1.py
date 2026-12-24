"""Canonical Phrase Neighborhood Intelligence v1.

Phase 4.6.3.

Consumes only the certified Phase 4.6.2 Entity & Concept Intelligence
result and builds article-local structural co-occurrence neighborhoods.

This component does not infer topic intent, perform reasoning, write
Semantic Memory, perform ontology alignment, score links, resolve
targets, or create highlights.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from itertools import combinations
from typing import Any, Mapping


PHRASE_NEIGHBORHOOD_INTELLIGENCE_VERSION = (
    "phrase_neighborhood_intelligence_v1"
)


class PhraseNeighborhoodIntelligenceError(RuntimeError):
    """Base fail-closed error for Phase 4.6.3."""



def _stable_neighborhood_id(article_id, left, right):
    # Preserve distinct article-local identities; no case folding of display labels.
    keys = sorted(json.dumps(x, ensure_ascii=False, separators=(",", ":"))
                  for x in (left["semantic_identity_key"], right["semantic_identity_key"]))
    payload = json.dumps([article_id, keys], ensure_ascii=False, separators=(",", ":"))
    return "phrase_neighborhood_" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _inventory(result):
    selected = result.get("semantic_objects")
    full = result.get("complete_semantic_objects")
    if (not isinstance(selected, list) or not selected or
        not isinstance(full, list) or not full or
        type(result.get("semantic_object_count")) is not int or
        type(result.get("eligible_object_count")) is not int or
        type(result.get("truncated_object_count")) is not int or
        len(selected) != result["semantic_object_count"] or
        len(full) != result["eligible_object_count"] or
        len(full)-len(selected) != result["truncated_object_count"] or
        full[:len(selected)] != selected):
        raise PhraseNeighborhoodIntelligenceError("Incomplete or inconsistent S01 inventory.")
    texts=set(); identities=set(); block_locations={}
    for item in full:
        if not isinstance(item, Mapping):
            raise PhraseNeighborhoodIntelligenceError("Malformed semantic object.")
        text=item.get("canonical_text"); kind=item.get("semantic_kind"); key=item.get("semantic_identity_key")
        if (not isinstance(text,str) or not text.strip() or kind not in {"entity","concept"} or
            not isinstance(key,list) or len(key)!=3 or key[0]!=kind or
            not isinstance(key[1],str) or not key[1].strip() or
            (key[2] is not None and not isinstance(key[2],str)) or
            text in texts or tuple(key) in identities):
            raise PhraseNeighborhoodIntelligenceError("Invalid or duplicate semantic identity.")
        texts.add(text); identities.add(tuple(key))
        evidence=item.get("evidence")
        if not isinstance(evidence,list) or not evidence or item.get("mention_count")!=len(evidence):
            raise PhraseNeighborhoodIntelligenceError("Missing or inconsistent mention evidence.")
        seen=set()
        for e in evidence:
            if not isinstance(e,Mapping):
                raise PhraseNeighborhoodIntelligenceError("Invalid mention evidence.")
            start=e.get("article_start_char"); end=e.get("article_end_char"); mention=e.get("mention_text")
            block=e.get("block_id"); para=e.get("paragraph_id"); section=e.get("section_id")
            if (type(start) is not int or type(end) is not int or start<0 or end<=start or
                not isinstance(mention,str) or end-start!=len(mention) or
                e.get("source_kind")!="CANONICAL_BODY" or
                not isinstance(block,str) or not block.strip() or
                not isinstance(section,str) or not section.strip() or
                (para is not None and (not isinstance(para,str) or not para.strip()))):
                raise PhraseNeighborhoodIntelligenceError("Invalid canonical mention coordinates.")
            occurrence=(block,start,end)
            if occurrence in seen:
                raise PhraseNeighborhoodIntelligenceError("Duplicate mention evidence.")
            seen.add(occurrence)
            location=(para,section)
            if block in block_locations and block_locations[block]!=location:
                raise PhraseNeighborhoodIntelligenceError("Contradictory block structure.")
            block_locations[block]=location
    return full


def _nearest(left,right):
    # Linear merge of sorted exact occurrences, within ONE shared paragraph.
    a=sorted(left,key=lambda e:(e["article_start_char"],e["article_end_char"],e["block_id"]))
    b=sorted(right,key=lambda e:(e["article_start_char"],e["article_end_char"],e["block_id"]))
    i=j=0; best=None
    while i<len(a) and j<len(b):
        x,y=a[i],b[j]
        item=(abs(x["article_start_char"]-y["article_start_char"]),x["article_start_char"],y["article_start_char"],i,j)
        if best is None or item<best: best=item
        if x["article_start_char"]<=y["article_start_char"]:i+=1
        else:j+=1
    return best[0],a[best[3]],b[best[4]]


def _span(e):
    return {k:e[k] for k in ("block_id","section_id","paragraph_id","article_start_char","article_end_char","mention_text")}


def build_phrase_neighborhoods_v1(
    entity_concept_result: Mapping[str, Any],
    *,
    max_neighborhoods: int | None = None,
) -> dict[str, Any]:
    """Build structural neighborhoods between certified semantic objects."""

    intake = validate_phrase_neighborhood_intake_v1(
        entity_concept_result
    )

    if (
        max_neighborhoods is not None and
        (type(max_neighborhoods) is not int or max_neighborhoods < 1)
    ):
        raise PhraseNeighborhoodIntelligenceError(
            "max_neighborhoods must be a positive integer."
        )

    semantic_objects = _inventory(entity_concept_result)

    article_id = str(
        entity_concept_result.get("article_id") or ""
    ).strip()

    if not article_id:
        raise PhraseNeighborhoodIntelligenceError(
            "Canonical article_id is missing."
        )

    neighborhoods: list[dict[str, Any]] = []

    ordered = sorted(semantic_objects, key=lambda x:x["canonical_text"])
    paragraphs = defaultdict(lambda: defaultdict(list))
    for index,obj in enumerate(ordered):
        for evidence in obj["evidence"]:
            paragraph=evidence["paragraph_id"]
            if paragraph is not None:
                paragraphs[paragraph][index].append(evidence)
    pair_paragraphs = defaultdict(list)
    # Generate pairs only within real paragraph neighborhoods.
    for paragraph,members in sorted(paragraphs.items()):
        for i,j in combinations(sorted(members),2):
            pair_paragraphs[i,j].append(paragraph)
    for (i,j), shared_paragraphs in sorted(pair_paragraphs.items()):
        left,right=ordered[i],ordered[j]
        left_text,right_text=left["canonical_text"],right["canonical_text"]
        blocks=set(); sections=set(); records=[]
        for paragraph in shared_paragraphs:
            le,re=paragraphs[paragraph][i],paragraphs[paragraph][j]
            common_blocks=sorted({e["block_id"] for e in le}&{e["block_id"] for e in re})
            common_sections=sorted({e["section_id"] for e in le}&{e["section_id"] for e in re})
            blocks.update(common_blocks);sections.update(common_sections)
            distance,x,y=_nearest(le,re)
            records.append({"paragraph_id":paragraph,"shared_block_ids":common_blocks,
                            "shared_section_ids":common_sections,"minimum_char_distance":distance,
                            "left_occurrence":_span(x),"right_occurrence":_span(y)})
        shared_blocks=sorted(blocks);shared_sections=sorted(sections)
        minimum_char_distance=min(r["minimum_char_distance"] for r in records)

        proximity_bonus = 0

        if isinstance(minimum_char_distance, int):
            if minimum_char_distance <= 100:
                proximity_bonus = 4
            elif minimum_char_distance <= 200:
                proximity_bonus = 3
            elif minimum_char_distance <= 350:
                proximity_bonus = 2
            else:
                proximity_bonus = 1

        strength_score = (
            len(shared_paragraphs) * 6
            + len(shared_blocks) * 4
            + len(shared_sections) * 2
            + proximity_bonus
        )

        evidence_dimensions = sum([
            bool(shared_paragraphs),
            bool(shared_blocks),
            bool(shared_sections),
            proximity_bonus > 0,
        ])

        confidence = 0.30
        confidence += min(
            len(shared_paragraphs),
            3,
        ) * 0.10
        confidence += min(
            len(shared_blocks),
            4,
        ) * 0.06
        confidence += min(
            len(shared_sections),
            4,
        ) * 0.025
        confidence += proximity_bonus * 0.035

        confidence = round(
            min(confidence, 0.99),
            3,
        )

        neighborhoods.append({
            "neighborhood_id":
                _stable_neighborhood_id(
                    article_id,
                    left,
                    right,
                ),
            "left_canonical_text":
                left_text,
            "left_semantic_identity_key": left["semantic_identity_key"],
            "right_semantic_identity_key": right["semantic_identity_key"],
            "paragraph_evidence": records,
            "right_canonical_text":
                right_text,
            "left_semantic_kind":
                left["semantic_kind"],
            "right_semantic_kind":
                right["semantic_kind"],
            "shared_section_ids":
                shared_sections,
            "shared_block_ids":
                shared_blocks,
            "shared_paragraph_ids":
                shared_paragraphs,
            "shared_section_count":
                len(shared_sections),
            "shared_block_count":
                len(shared_blocks),
            "shared_paragraph_count":
                len(shared_paragraphs),
            "minimum_char_distance":
                minimum_char_distance,
            "proximity_bonus":
                proximity_bonus,
            "neighborhood_strength":
                strength_score,
            "neighborhood_confidence":
                confidence,
            "evidence_dimensions":
                evidence_dimensions,
            "relationship_semantics_inferred":
                False,
        })

    neighborhoods.sort(
        key=lambda item: (
            -item["neighborhood_strength"],
            -item["neighborhood_confidence"],
            item["left_canonical_text"],
            item["right_canonical_text"],
        )
    )

    complete_neighborhoods = neighborhoods
    neighborhoods = complete_neighborhoods if max_neighborhoods is None else complete_neighborhoods[:max_neighborhoods]

    neighbor_map: dict[str, list[dict[str, Any]]] = {}

    for neighborhood in neighborhoods:
        left = neighborhood[
            "left_canonical_text"
        ]
        right = neighborhood[
            "right_canonical_text"
        ]

        neighbor_map.setdefault(
            left,
            [],
        ).append({
            "neighbor":
                right,
            "neighborhood_id":
                neighborhood["neighborhood_id"],
            "strength":
                neighborhood["neighborhood_strength"],
            "confidence":
                neighborhood["neighborhood_confidence"],
        })

        neighbor_map.setdefault(
            right,
            [],
        ).append({
            "neighbor":
                left,
            "neighborhood_id":
                neighborhood["neighborhood_id"],
            "strength":
                neighborhood["neighborhood_strength"],
            "confidence":
                neighborhood["neighborhood_confidence"],
        })

    object_neighborhoods = []

    for item in semantic_objects:
        canonical = item["canonical_text"]

        neighbors = sorted(
            neighbor_map.get(canonical, []),
            key=lambda value: (
                -value["strength"],
                -value["confidence"],
                value["neighbor"],
            ),
        )

        object_neighborhoods.append({
            "canonical_text":
                canonical,
            "semantic_kind":
                item["semantic_kind"],
            "neighbor_count":
                len(neighbors),
            "neighbors":
                neighbors,
        })

    object_neighborhoods.sort(
        key=lambda item: (
            -item["neighbor_count"],
            item["canonical_text"],
        )
    )

    return {
        "schema_version":
            "phrase_neighborhood_model_v1",
        "phase":
            "4.6.3",
        "status":
            "PHRASE_NEIGHBORHOODS_BUILT",
        "article_id":
            article_id,
        "semantic_object_count":
            len(semantic_objects),
        "neighborhood_count":
            len(neighborhoods),
        "neighborhoods":
            neighborhoods,
        "object_neighborhoods":
            object_neighborhoods,
        "complete_neighborhoods": complete_neighborhoods,
        "eligible_neighborhood_count": len(complete_neighborhoods),
        "truncated_neighborhood_count": len(complete_neighborhoods)-len(neighborhoods),
        "relationship_semantics_inferred":
            False,
        "topic_intent_inferred":
            False,
        "reasoning_performed":
            False,
        "semantic_memory_write_performed":
            False,
        "persistence_policy":
            "ARTICLE_LOCAL_TRANSIENT_INTELLIGENCE",
        "next_stage":
            "phrase_neighborhood_output_consolidation",
    }



def run_phrase_neighborhood_intelligence_v1(
    entity_concept_result: Mapping[str, Any],
    *,
    max_neighborhoods: int | None = None,
) -> dict[str, Any]:
    """Run canonical Phase 4.6.3 Phrase Neighborhood Intelligence."""

    intake = validate_phrase_neighborhood_intake_v1(
        entity_concept_result
    )

    model = build_phrase_neighborhoods_v1(
        entity_concept_result,
        max_neighborhoods=max_neighborhoods,
    )

    if (
        model.get("status")
        != "PHRASE_NEIGHBORHOODS_BUILT"
    ):
        raise PhraseNeighborhoodIntelligenceError(
            "Phrase neighborhoods were not successfully built."
        )

    neighborhoods = model.get("neighborhoods")

    if not isinstance(neighborhoods, list):
        raise PhraseNeighborhoodIntelligenceError(
            "Phrase neighborhood collection is invalid."
        )

    for item in neighborhoods:
        if not isinstance(item, Mapping):
            raise PhraseNeighborhoodIntelligenceError(
                "Invalid phrase neighborhood record."
            )

        left = item.get("left_canonical_text")
        right = item.get("right_canonical_text")
        confidence = item.get("neighborhood_confidence")
        strength = item.get("neighborhood_strength")
        shared_paragraph_count = item.get(
            "shared_paragraph_count"
        )

        if (
            not isinstance(left, str)
            or not left.strip()
            or not isinstance(right, str)
            or not right.strip()
        ):
            raise PhraseNeighborhoodIntelligenceError(
                "Neighborhood is missing canonical object text."
            )

        if left == right:
            raise PhraseNeighborhoodIntelligenceError(
                "Neighborhood cannot relate an object to itself."
            )

        if (
            not isinstance(shared_paragraph_count, int)
            or shared_paragraph_count < 1
        ):
            raise PhraseNeighborhoodIntelligenceError(
                "Neighborhood lacks canonical paragraph co-occurrence."
            )

        if (
            not isinstance(strength, int)
            or strength < 1
        ):
            raise PhraseNeighborhoodIntelligenceError(
                "Neighborhood has invalid strength."
            )

        if (
            not isinstance(confidence, (int, float))
            or confidence < 0.0
            or confidence > 1.0
        ):
            raise PhraseNeighborhoodIntelligenceError(
                "Neighborhood has invalid confidence."
            )

        if (
            item.get("relationship_semantics_inferred")
            is not False
        ):
            raise PhraseNeighborhoodIntelligenceError(
                "4.6.3 must not infer relationship semantics."
            )

    return {
        "schema_version":
            "phrase_neighborhood_intelligence_result_v1",
        "engine_version":
            PHRASE_NEIGHBORHOOD_INTELLIGENCE_VERSION,
        "phase":
            "4.6.3",
        "status":
            "PHRASE_NEIGHBORHOOD_INTELLIGENCE_COMPLETE",
        "workspace_id":
            intake.get("workspace_id"),
        "document_id":
            intake.get("document_id"),
        "source_type":
            intake.get("source_type"),
        "source_id":
            intake.get("source_id"),
        "content_hash":
            intake.get("content_hash"),
        "body_ref":
            intake.get("body_ref"),
        "article_id":
            intake.get("article_id"),
        "title":
            intake.get("title"),
        "final_primary_topic":
            intake.get("final_primary_topic"),
        "semantic_object_count":
            model["semantic_object_count"],
        "neighborhood_count":
            model["neighborhood_count"],
        "neighborhoods":
            neighborhoods,
        "object_neighborhoods":
            model["object_neighborhoods"],
        "complete_neighborhoods": model["complete_neighborhoods"],
        "eligible_neighborhood_count": model["eligible_neighborhood_count"],
        "truncated_neighborhood_count": model["truncated_neighborhood_count"],
        "canonical_neighborhood_rule":
            "SHARED_CANONICAL_PARAGRAPH_REQUIRED",
        "processing_boundaries": {
            "article_local_only":
                True,
            "relationship_semantics_inferred":
                False,
            "topic_intent_intelligence_performed":
                False,
            "section_evidence_intelligence_performed":
                False,
            "reasoning_performed":
                False,
            "ontology_alignment_performed":
                False,
            "semantic_memory_write_performed":
                False,
            "learning_performed":
                False,
            "link_scoring_performed":
                False,
            "target_resolution_performed":
                False,
            "highlighting_performed":
                False,
        },
        "persistence_policy":
            "ARTICLE_LOCAL_TRANSIENT_INTELLIGENCE",
        "next_stage":
            "topic_intent_intelligence",
    }


def validate_phrase_neighborhood_intake_v1(
    entity_concept_result: Mapping[str, Any],
) -> dict[str, Any]:
    """Validate the canonical 4.6.2 -> 4.6.3 handoff."""

    if not isinstance(entity_concept_result, Mapping):
        raise PhraseNeighborhoodIntelligenceError(
            "entity_concept_result must be a mapping."
        )

    if (
        entity_concept_result.get("schema_version")
        != "entity_concept_intelligence_result_v1"
    ):
        raise PhraseNeighborhoodIntelligenceError(
            "Unsupported Entity & Concept Intelligence result schema."
        )

    if (
        entity_concept_result.get("status")
        != "ENTITY_CONCEPT_INTELLIGENCE_COMPLETE"
    ):
        raise PhraseNeighborhoodIntelligenceError(
            "Entity & Concept Intelligence is not complete."
        )

    if (
        entity_concept_result.get("phase")
        != "4.6.2"
    ):
        raise PhraseNeighborhoodIntelligenceError(
            "Entity & Concept Intelligence phase is invalid."
        )

    if (
        entity_concept_result.get("next_stage")
        != "phrase_neighborhood_intelligence"
    ):
        raise PhraseNeighborhoodIntelligenceError(
            "Entity & Concept Intelligence is not authorized to hand off "
            "to Phrase Neighborhood Intelligence."
        )

    semantic_objects = entity_concept_result.get(
        "semantic_objects"
    )

    if (
        not isinstance(semantic_objects, list)
        or not semantic_objects
    ):
        raise PhraseNeighborhoodIntelligenceError(
            "No certified semantic objects are available."
        )

    boundaries = entity_concept_result.get(
        "processing_boundaries"
    )

    if not isinstance(boundaries, Mapping):
        raise PhraseNeighborhoodIntelligenceError(
            "Entity & Concept Intelligence boundary evidence is missing."
        )

    if boundaries.get("article_local_only") is not True:
        raise PhraseNeighborhoodIntelligenceError(
            "Entity & Concept Intelligence is not article-local."
        )

    if (
        boundaries.get(
            "phrase_neighborhood_intelligence_performed"
        )
        is not False
    ):
        raise PhraseNeighborhoodIntelligenceError(
            "Phrase Neighborhood Intelligence was already performed."
        )

    if (
        entity_concept_result.get("persistence_policy")
        != "ARTICLE_LOCAL_TRANSIENT_INTELLIGENCE"
    ):
        raise PhraseNeighborhoodIntelligenceError(
            "Unsupported semantic intelligence persistence policy."
        )

    semantic_objects = _inventory(entity_concept_result)
    for field in ("workspace_id","document_id","source_type","source_id","content_hash","body_ref","article_id"):
        if not isinstance(entity_concept_result.get(field),str) or not entity_concept_result[field].strip():
            raise PhraseNeighborhoodIntelligenceError("Missing canonical identity: "+field)

    return {
        "schema_version":
            "phrase_neighborhood_intake_v1",
        "phase":
            "4.6.3",
        "status":
            "PHRASE_NEIGHBORHOOD_INTAKE_ACCEPTED",
        "workspace_id":
            entity_concept_result.get("workspace_id"),
        "document_id":
            entity_concept_result.get("document_id"),
        "source_type":
            entity_concept_result.get("source_type"),
        "source_id":
            entity_concept_result.get("source_id"),
        "content_hash":
            entity_concept_result.get("content_hash"),
        "body_ref":
            entity_concept_result.get("body_ref"),
        "article_id":
            entity_concept_result.get("article_id"),
        "title":
            entity_concept_result.get("title"),
        "final_primary_topic":
            entity_concept_result.get("final_primary_topic"),
        "semantic_object_count":
            len(semantic_objects),
        "intake_authorized":
            True,
        "next_stage":
            "structural_cooccurrence_detection",
    }


__all__ = [
    "PHRASE_NEIGHBORHOOD_INTELLIGENCE_VERSION",
    "PhraseNeighborhoodIntelligenceError",
    "build_phrase_neighborhoods_v1",
    "run_phrase_neighborhood_intelligence_v1",
    "validate_phrase_neighborhood_intake_v1",
]

# Lossless storage/transport representation. The in-process v1 result and
# downstream contracts remain unchanged; only explicit codec users opt in.
PHRASE_NEIGHBORHOOD_COMPACT_SCHEMA = "phrase_neighborhood_compact_serialization_v1"


def _validate_compact_inventory(payload):
    if (
        not isinstance(payload, dict)
        or payload.get("schema_version") != "phrase_neighborhood_intelligence_result_v1"
        or payload.get("status") != "PHRASE_NEIGHBORHOOD_INTELLIGENCE_COMPLETE"
        or payload.get("phase") != "4.6.3"
        or payload.get("next_stage") != "topic_intent_intelligence"
    ):
        raise PhraseNeighborhoodIntelligenceError("Unsupported compact neighborhood payload.")
    full = payload.get("complete_neighborhoods")
    n = payload.get("neighborhood_count")
    total = payload.get("eligible_neighborhood_count")
    truncated = payload.get("truncated_neighborhood_count")
    if (not isinstance(full, list) or type(n) is not int or type(total) is not int
        or type(truncated) is not int or not 0 <= n <= total
        or total != len(full) or truncated != total - n):
        raise PhraseNeighborhoodIntelligenceError("Invalid compact neighborhood inventory counts.")
    return full, n


def encode_phrase_neighborhood_compact_v1(result: Mapping[str, Any]) -> bytes:
    """Encode a complete v1 result without serializing its selected prefix twice."""
    if not isinstance(result, Mapping):
        raise PhraseNeighborhoodIntelligenceError("Invalid neighborhood result.")
    payload = dict(result)
    full, n = _validate_compact_inventory(payload)
    selected = payload.pop("neighborhoods", None)
    if (not isinstance(selected, list) or len(selected) != n
        or (selected is not full and any(a != b for a, b in zip(selected, full)))):
        raise PhraseNeighborhoodIntelligenceError("Selected neighborhoods are not the complete inventory prefix.")
    try:
        return json.dumps({
            "schema_version": PHRASE_NEIGHBORHOOD_COMPACT_SCHEMA,
            "selected_neighborhoods_encoding": "COMPLETE_INVENTORY_PREFIX",
            "payload": payload,
        }, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise PhraseNeighborhoodIntelligenceError("Neighborhood result is not JSON serializable.") from exc


def decode_phrase_neighborhood_compact_v1(data: bytes) -> dict[str, Any]:
    """Restore the v1 result losslessly. External persistence owns integrity checks."""
    if not isinstance(data, bytes):
        raise PhraseNeighborhoodIntelligenceError("Compact neighborhood input must be bytes.")

    def unique(pairs):
        d = {}
        for k, v in pairs:
            if k in d:
                raise PhraseNeighborhoodIntelligenceError("Duplicate compact JSON key.")
            d[k] = v
        return d

    def invalid_constant(value):
        raise PhraseNeighborhoodIntelligenceError("Nonfinite compact JSON number.")

    try:
        envelope = json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                              parse_constant=invalid_constant)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise PhraseNeighborhoodIntelligenceError("Invalid compact neighborhood JSON.") from exc
    if (not isinstance(envelope, dict)
        or set(envelope) != {"schema_version", "selected_neighborhoods_encoding", "payload"}
        or envelope["schema_version"] != PHRASE_NEIGHBORHOOD_COMPACT_SCHEMA
        or envelope["selected_neighborhoods_encoding"] != "COMPLETE_INVENTORY_PREFIX"):
        raise PhraseNeighborhoodIntelligenceError("Unsupported compact neighborhood envelope.")
    payload = envelope["payload"]
    full, n = _validate_compact_inventory(payload)
    if "neighborhoods" in payload:
        raise PhraseNeighborhoodIntelligenceError("Compact payload contains a redundant selected inventory.")
    payload["neighborhoods"] = full if n == len(full) else full[:n]
    return payload


__all__ += ["PHRASE_NEIGHBORHOOD_COMPACT_SCHEMA",
            "encode_phrase_neighborhood_compact_v1",
            "decode_phrase_neighborhood_compact_v1"]
