"""Canonical Entity & Concept Intelligence v1.

Phase 4.6.2.

Consumes only the certified output contract of the Phase 4.6.1
Semantic Intelligence Runtime Reader.

This component owns entity and concept intelligence. It does not own
phrase-neighborhood intelligence, topic-intent intelligence, reasoning,
ontology alignment, learning, Semantic Memory, scoring, or linking.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
from collections import Counter
from typing import Any, Mapping


_DATA_ROOT = Path(__file__).resolve().parents[1] / "data"
SEMANTIC_VOCAB_ROOT = _DATA_ROOT / "semantic_vocab"

_WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9'-]*")

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "because", "been",
    "being", "but", "by", "can", "could", "did", "do", "does",
    "for", "from", "had", "has", "have", "how", "if", "in", "into",
    "is", "it", "its", "may", "more", "most", "of", "on", "or",
    "our", "over", "such", "than", "that", "the", "their", "them",
    "these", "they", "this", "to", "too", "use", "used", "using",
    "was", "were", "what", "when", "where", "which", "while",
    "with", "would",
}


_ENTITY_LABELS = {
    "PERSON",
    "ORG",
    "GPE",
    "LOC",
    "FAC",
    "PRODUCT",
    "EVENT",
    "WORK_OF_ART",
    "LAW",
    "LANGUAGE",
}


ENTITY_CONCEPT_INTELLIGENCE_VERSION = (
    "entity_concept_intelligence_v1"
)


class EntityConceptIntelligenceError(RuntimeError):
    """Base fail-closed error for Phase 4.6.2."""



def _normalize_text(value: str) -> str:
    return " ".join(
        token.casefold()
        for token in _WORD_RE.findall(value or "")
    )


def load_semantic_vocabularies_v1() -> dict[str, Any]:
    """Load optional semantic vocabulary packs for enrichment."""

    domains: dict[str, dict[str, Any]] = {}
    alias_to_canonical: dict[str, str] = {}
    canonical_terms: dict[str, dict[str, Any]] = {}

    if not SEMANTIC_VOCAB_ROOT.exists():
        return {
            "domains": {},
            "alias_to_canonical": {},
            "canonical_terms": {},
            "vocab_file_count": 0,
        }

    files = sorted(SEMANTIC_VOCAB_ROOT.glob("*.json"))

    for path in files:
        try:
            payload = json.loads(
                path.read_text(encoding="utf-8-sig")
            )
        except (OSError, json.JSONDecodeError) as exc:
            raise EntityConceptIntelligenceError(
                f"Invalid semantic vocabulary file: {path.name}"
            ) from exc

        if not isinstance(payload, dict):
            raise EntityConceptIntelligenceError(
                f"Semantic vocabulary must be an object: {path.name}"
            )

        domain = payload.get("domain")
        terms = payload.get("terms")

        if (
            not isinstance(domain, str)
            or not domain.strip()
            or not isinstance(terms, dict)
        ):
            raise EntityConceptIntelligenceError(
                f"Malformed semantic vocabulary: {path.name}"
            )

        normalized_domain = domain.strip().casefold()
        domains[normalized_domain] = terms

        for canonical, spec in terms.items():
            if not isinstance(canonical, str) or not canonical.strip():
                continue

            normalized_canonical = _normalize_text(canonical)

            if not normalized_canonical:
                continue

            spec = spec if isinstance(spec, dict) else {}

            canonical_terms[normalized_canonical] = {
                "canonical_text": canonical.strip(),
                "domain": normalized_domain,
                "category": spec.get("category"),
                "aliases": [
                    alias.strip()
                    for alias in spec.get("aliases", [])
                    if isinstance(alias, str) and alias.strip()
                ],
            }

            alias_to_canonical[normalized_canonical] = (
                normalized_canonical
            )

            for alias in canonical_terms[
                normalized_canonical
            ]["aliases"]:
                normalized_alias = _normalize_text(alias)

                if normalized_alias:
                    alias_to_canonical[
                        normalized_alias
                    ] = normalized_canonical

    return {
        "domains": domains,
        "alias_to_canonical": alias_to_canonical,
        "canonical_terms": canonical_terms,
        "vocab_file_count": len(files),
    }


def detect_entity_concept_mentions_v1(
    runtime_reader_result: Mapping[str, Any],
) -> dict[str, Any]:
    """Derive article-local objects from qualified reader spans, never reparse."""
    intake = validate_entity_concept_intake_v1(runtime_reader_result)
    model = runtime_reader_result["semantic_reading_model"]
    evidence = runtime_reader_result["article_linguistic_evidence"]
    if evidence["evidence_provenance"].get("absolute_canonical_offsets_certified") is not True:
        raise EntityConceptIntelligenceError("Current canonical reader offsets are required for intelligence execution.")
    from backend.server.semantic_intelligence.article_linguistic_evidence_v2 import (
        resolve_canonical_linguistic_span_v1,
    )
    vocabulary = load_semantic_vocabularies_v1()
    units = {u["unit_id"]: u for u in evidence["linguistic_units"]}
    blocks = {b["block_id"]: b for b in model["blocks"]}
    mentions = {}
    title_observations = {}
    named_ranges = {}

    def tokens(row):
        u = units[row["unit_id"]]
        return [t for t in u["tokens"]
                if t["start_char"] >= row["start_char"] and t["end_char"] <= row["end_char"]
                and t["pos"] not in {"SPACE", "PUNCT"}]

    def canonical(ts, entity=False):
        pieces = []
        for t in ts:
            if not entity and t["pos"] not in {"NOUN", "PROPN", "ADJ", "VERB", "NUM"}:
                continue
            # A participle modifying a noun expresses the observed modifier,
            # not its infinitive action (integrated circuit, retained earning).
            use_surface = entity or (t["tag"] in {"VBN", "VBG"} and t["dependency"] in {"amod", "compound"})
            value = (t["text"] if use_surface else t["lemma"] or t["text"]).casefold()
            if value.strip():
                pieces.append(value)
        return " ".join(pieces)

    def emit(row, ts, normalized, kind, label=None, method=None):
        if not normalized or normalized in _STOPWORDS:
            return
        uid, a, z = row["unit_id"], row["start_char"], row["end_char"]
        # All coordinates resolved against certified source occurrences;
        # metadata-only sources must never become fabricated body offsets.
        intervals = resolve_canonical_linguistic_span_v1(evidence, uid, a, z)
        exact_registry = vocabulary["canonical_terms"].get(normalized, {})
        proposed_alias = vocabulary["alias_to_canonical"].get(normalized)
        if proposed_alias == normalized:
            proposed_alias = None
        ident = (kind, normalized, label if kind == "named_entity" else None)
        for loc in intervals:
            if loc["source_kind"] == "CANONICAL_TITLE":
                title_observations.setdefault(ident, []).append({
                    "unit_id":uid,"source_kind":"CANONICAL_TITLE",
                    "start_char":loc["start_char"],"end_char":loc["end_char"],
                    "mention_text":row["surface_text"]})
                continue
            if loc["source_kind"] != "CANONICAL_BODY":
                continue
            bid = loc["block_id"]
            block = blocks[bid]
            key = (ident, bid, loc["start_char"], loc["end_char"])
            if key in mentions:
                if method not in mentions[key]["reader_evidence_methods"]:
                    mentions[key]["reader_evidence_methods"].append(method)
                continue
            m = {
                "mention_text":row["surface_text"],"normalized_text":normalized,
                "canonical_text":normalized,"candidate_kind":kind,
                "nlp_entity_label":label,"nlp_has_proper_noun":any(t["pos"]=="PROPN" for t in ts),
                "nlp_root_pos":next((t["pos"] for t in reversed(ts) if t["pos"] in {"NOUN","PROPN"}),None),
                "registry_backed":bool(exact_registry),"registry_domain":exact_registry.get("domain"),
                "registry_category":exact_registry.get("category"),
                "registry_alias_candidate":proposed_alias,
                "section_id":block["section_id"],"block_id":bid,"paragraph_id":block.get("paragraph_id"),
                "block_type":block["block_type"],"block_start_char":model["canonical_source_offsets"]["block_spans"][bid]["start_char"],
                "local_start_char":a,"local_end_char":z,"article_start_char":loc["start_char"],"article_end_char":loc["end_char"],
                "source_kind":"CANONICAL_BODY","reader_unit_id":uid,"reader_evidence_methods":[method],
                "identity_kind":kind,"identity_label":label if kind=="named_entity" else None,
                "identity_resolution":"ARTICLE_LOCAL_EVIDENCE_NOT_GLOBAL_IDENTITY",
            }
            mentions[key]=m

    for row in evidence["named_entity_observations"]:
        ts=tokens(row)
        label=row["observed_entity_label"]
        if label not in _ENTITY_LABELS or not any(t["pos"]=="PROPN" for t in ts):
            continue
        norm=canonical(ts,entity=True)
        if norm:
            named_ranges.setdefault(row["unit_id"],[]).append((row["start_char"],row["end_char"]))
            emit(row,ts,norm,"named_entity",label,"READER_NAMED_ENTITY_OBSERVATION")

    for rows in evidence["candidate_concept_evidence"].values():
        for row in rows:
            ts=tokens(row)
            if not ts or not any(t["pos"] in {"NOUN","PROPN"} for t in ts):
                continue
            a,z=row["start_char"],row["end_char"]
            if any(x<=a and z<=y for x,y in named_ranges.get(row["unit_id"],[])):
                continue
            norm=canonical(ts)
            if not norm or (len(ts)==1 and norm in _STOPWORDS):
                continue
            emit(row,ts,norm,"concept_phrase",method=row["linguistic_evidence"])

    # Same-span observations are one occurrence. Suppress isolated component
    # tokens wholly contained inside a longer supported phrase, unless that
    # token also has independent body evidence elsewhere.
    values=list(mentions.values())
    by_block={}
    for m in values:
        by_block.setdefault(m["block_id"],[]).append(m)
    independent=set()
    covered=set()
    for m in values:
        if m["candidate_kind"]!="concept_phrase" or len(m["normalized_text"].split())!=1:
            continue
        key=(m["block_id"],m["article_start_char"],m["article_end_char"],m["normalized_text"])
        if any(other is not m and other["article_start_char"]<=m["article_start_char"]
               and m["article_end_char"]<=other["article_end_char"]
               and (other["article_start_char"],other["article_end_char"])!=(m["article_start_char"],m["article_end_char"])
               for other in by_block[m["block_id"]]):
            covered.add(key)
        else:
            independent.add(m["normalized_text"])
    values=[m for m in values if (m["block_id"],m["article_start_char"],m["article_end_char"],m["normalized_text"]) not in covered
            or m["normalized_text"] in independent]
    for m in values:
        key=(m["candidate_kind"],m["normalized_text"],m["identity_label"])
        m["title_evidence"]=title_observations.get(key,[])
    values.sort(key=lambda m:(m["article_start_char"],m["article_end_char"],m["candidate_kind"],m["normalized_text"]))
    return {
        "schema_version":"entity_concept_mention_detection_v1",
        "phase":"4.6.2","status":"ENTITY_CONCEPT_MENTIONS_DETECTED",
        "intake":intake,"nlp_engine":{"library":"certified_reader","model":"en_core_web_trf",
            "role":"VALIDATED_READER_EVIDENCE_NOT_AUTHORITATIVE_WORLD_KNOWLEDGE"},
        "mention_count":len(values),"mentions":values,
        "vocabulary_enrichment":{"enabled":True,"required_for_detection":False,
            "vocab_file_count":vocabulary["vocab_file_count"],"alias_policy":"SUGGESTION_ONLY_NOT_IDENTITY_MERGE"},
        "persistence_policy":"ARTICLE_LOCAL_TRANSIENT_INTELLIGENCE",
        "global_vocabulary_write_performed":False,"semantic_memory_write_performed":False,
        "next_stage":"entity_concept_canonicalization_and_classification",
    }


def build_entity_concept_objects_v1(
    runtime_reader_result: Mapping[str, Any],
    *,
    min_mentions: int = 2,
    max_objects: int = 60,
) -> dict[str, Any]:
    """Aggregate raw mentions into article-local semantic objects."""

    if not isinstance(min_mentions, int) or min_mentions < 1:
        raise EntityConceptIntelligenceError(
            "min_mentions must be a positive integer."
        )

    if not isinstance(max_objects, int) or max_objects < 1:
        raise EntityConceptIntelligenceError(
            "max_objects must be a positive integer."
        )

    detection = detect_entity_concept_mentions_v1(
        runtime_reader_result
    )

    groups: dict[tuple, list[dict[str, Any]]] = {}

    for mention in detection["mentions"]:
        canonical = mention.get("canonical_text")

        if not isinstance(canonical, str) or not canonical.strip():
            continue

        groups.setdefault(
            (canonical.strip(), mention["identity_kind"], mention["identity_label"]),
            [],
        ).append(mention)

    objects: list[dict[str, Any]] = []

    label_counts = Counter(key[0] for key in groups)
    used_labels = set()
    for (canonical, identity_kind, identity_label), mentions in sorted(groups.items()):
        normalized_identity = canonical
        if label_counts[canonical] > 1 and identity_kind == "named_entity":
            surface = mentions[0]["mention_text"]
            canonical = surface if surface != normalized_identity else f"{surface} [entity:{identity_label}]"
        if canonical in used_labels:
            canonical = f"{canonical} [{identity_kind}:{identity_label or 'noun'}]"
        used_labels.add(canonical)
        mention_count = len(mentions)

        named_entity_mentions = [
            item
            for item in mentions
            if item.get("candidate_kind") == "named_entity"
        ]

        concept_mentions = [
            item
            for item in mentions
            if item.get("candidate_kind") == "concept_phrase"
        ]

        registry_backed = any(
            item.get("registry_backed") is True
            for item in mentions
        )

        heading_supported = any(
            item.get("block_type") == "heading" or item.get("title_evidence")
            for item in mentions
        )

        section_ids = {
            item.get("section_id")
            for item in mentions
            if item.get("section_id")
        }

        block_ids = {
            item.get("block_id")
            for item in mentions
            if item.get("block_id")
        }

        proper_noun_entity_evidence = any(
            item.get("nlp_has_proper_noun") is True
            for item in named_entity_mentions
        )

        # NER is supporting evidence, not authoritative classification.
        # A free article-local object becomes an entity only when NER is
        # reinforced by proper-noun evidence. Otherwise it remains a concept.
        semantic_kind = "entity" if identity_kind == "named_entity" else "concept"

        # Article-local extraction confidence only.
        # This is not a claim that the object is globally true.
        confidence = 0.40

        confidence += min(mention_count, 6) * 0.05
        confidence += min(len(section_ids), 4) * 0.04

        if registry_backed:
            confidence += 0.10

        if named_entity_mentions and concept_mentions:
            confidence += 0.08

        if heading_supported:
            confidence += 0.05

        confidence = round(
            min(confidence, 0.99),
            3,
        )

        # Free article-local objects need recurring evidence unless
        # supported by NER, registry evidence, or canonical heading use.
        # A supported multiword expression is useful even if mentioned once.
        # Independent noun mentions remain provisional, never world knowledge.
        if mention_count < min_mentions and not named_entity_mentions and not heading_supported:
            confidence = min(confidence, 0.60)

        entity_labels = sorted({
            item.get("nlp_entity_label")
            for item in named_entity_mentions
            if item.get("nlp_entity_label")
        })

        surface_forms = sorted({
            item.get("mention_text")
            for item in mentions
            if isinstance(item.get("mention_text"), str)
            and item.get("mention_text").strip()
        })

        objects.append({
            "canonical_text":
                canonical,
            "semantic_kind":
                semantic_kind,
            "normalized_identity": normalized_identity,
            "semantic_identity_key": [semantic_kind, normalized_identity, identity_label],
            "identity_resolution": "ARTICLE_LOCAL_PROVISIONAL",
            "evidence_support": "SINGLE_OCCURRENCE" if mention_count == 1 else "REPEATED_OCCURRENCE",
            "surface_forms":
                surface_forms,
            "mention_count":
                mention_count,
            "named_entity_mention_count":
                len(named_entity_mentions),
            "concept_mention_count":
                len(concept_mentions),
            "entity_labels":
                entity_labels,
            "proper_noun_entity_evidence":
                proper_noun_entity_evidence,
            "section_count":
                len(section_ids),
            "block_count":
                len(block_ids),
            "section_ids":
                sorted(section_ids),
            "block_ids":
                sorted(block_ids),
            "registry_backed":
                registry_backed,
            "registry_domain":
                next(
                    (
                        item.get("registry_domain")
                        for item in mentions
                        if item.get("registry_domain")
                    ),
                    None,
                ),
            "registry_category":
                next(
                    (
                        item.get("registry_category")
                        for item in mentions
                        if item.get("registry_category")
                    ),
                    None,
                ),
            "heading_supported":
                heading_supported,
            "extraction_confidence":
                confidence,
            "evidence":
                mentions,
        })

    objects.sort(
        key=lambda item: (
            -item["extraction_confidence"],
            -item["mention_count"],
            -item["section_count"],
            item["canonical_text"],
        )
    )

    eligible_object_count = len(objects)
    complete_objects = objects
    objects = objects[:max_objects]

    entity_count = sum(
        1
        for item in objects
        if item["semantic_kind"] == "entity"
    )

    concept_count = sum(
        1
        for item in objects
        if item["semantic_kind"] == "concept"
    )

    return {
        "schema_version":
            "entity_concept_semantic_objects_v1",
        "phase":
            "4.6.2",
        "status":
            "ENTITY_CONCEPT_OBJECTS_BUILT",
        "article_id":
            detection["intake"]["article_id"],
        "raw_mention_count":
            detection["mention_count"],
        "semantic_object_count":
            len(objects),
        "eligible_object_count": eligible_object_count,
        "truncated_object_count": eligible_object_count - len(objects),
        "complete_semantic_objects": complete_objects,
        "entity_count":
            entity_count,
        "concept_count":
            concept_count,
        "semantic_objects":
            objects,
        "canonicalization": {
            "article_local_deduplication":
                True,
            "surface_forms_collapsed":
                True,
            "registry_alias_resolution":
                False,
            "registry_alias_policy": "SUGGESTION_ONLY_NOT_IDENTITY_MERGE",
        },
        "persistence_policy":
            "ARTICLE_LOCAL_TRANSIENT_INTELLIGENCE",
        "global_vocabulary_write_performed":
            False,
        "semantic_memory_write_performed":
            False,
        "classification_rule": (
            "Named-entity evidence produces an entity classification; "
            "otherwise noun/concept evidence produces a concept classification. "
            "Extraction confidence measures article-local evidence strength only."
        ),
        "next_stage":
            "entity_concept_output_consolidation",
    }



def run_entity_concept_intelligence_v1(
    runtime_reader_result: Mapping[str, Any],
    *,
    min_mentions: int = 2,
    max_objects: int = 60,
) -> dict[str, Any]:
    """Run canonical Phase 4.6.2 Entity & Concept Intelligence."""

    intake = validate_entity_concept_intake_v1(
        runtime_reader_result
    )

    objects = build_entity_concept_objects_v1(
        runtime_reader_result,
        min_mentions=min_mentions,
        max_objects=max_objects,
    )

    if (
        objects.get("status")
        != "ENTITY_CONCEPT_OBJECTS_BUILT"
    ):
        raise EntityConceptIntelligenceError(
            "Entity/concept semantic objects were not successfully built."
        )

    semantic_objects = objects.get("semantic_objects")

    if not isinstance(semantic_objects, list):
        raise EntityConceptIntelligenceError(
            "Entity/concept semantic object collection is invalid."
        )


    for item in semantic_objects:
        if not isinstance(item, Mapping):
            raise EntityConceptIntelligenceError(
                "Invalid semantic object in Entity & Concept Intelligence output."
            )

        canonical_text = item.get("canonical_text")
        semantic_kind = item.get("semantic_kind")
        confidence = item.get("extraction_confidence")

        if (
            not isinstance(canonical_text, str)
            or not canonical_text.strip()
        ):
            raise EntityConceptIntelligenceError(
                "Semantic object is missing canonical_text."
            )

        if semantic_kind not in {"entity", "concept"}:
            raise EntityConceptIntelligenceError(
                "Semantic object has invalid semantic_kind."
            )

        if (
            not isinstance(confidence, (int, float))
            or confidence < 0.0
            or confidence > 1.0
        ):
            raise EntityConceptIntelligenceError(
                "Semantic object has invalid extraction_confidence."
            )

    return {
        "schema_version":
            "entity_concept_intelligence_result_v1",
        "engine_version":
            ENTITY_CONCEPT_INTELLIGENCE_VERSION,
        "phase":
            "4.6.2",
        "status":
            "ENTITY_CONCEPT_INTELLIGENCE_COMPLETE" if semantic_objects else "ENTITY_CONCEPT_INTELLIGENCE_INSUFFICIENT_EVIDENCE",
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
        "raw_mention_count":
            objects["raw_mention_count"],
        "semantic_object_count":
            objects["semantic_object_count"],
        "eligible_object_count": objects["eligible_object_count"],
        "truncated_object_count": objects["truncated_object_count"],
        "complete_semantic_objects": objects["complete_semantic_objects"],
        "entity_count":
            objects["entity_count"],
        "concept_count":
            objects["concept_count"],
        "semantic_objects":
            semantic_objects,
        "canonicalization":
            objects["canonicalization"],
        "processing_boundaries": {
            "article_local_only":
                True,
            "global_vocabulary_write_performed":
                False,
            "semantic_memory_write_performed":
                False,
            "phrase_neighborhood_intelligence_performed":
                False,
            "topic_intent_intelligence_performed":
                False,
            "reasoning_performed":
                False,
            "ontology_alignment_performed":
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
            "phrase_neighborhood_intelligence" if semantic_objects else None,
    }


def validate_entity_concept_intake_v1(
    runtime_reader_result: Mapping[str, Any],
) -> dict[str, Any]:
    """Validate the canonical 4.6.1 -> 4.6.2 handoff."""

    if not isinstance(runtime_reader_result, Mapping):
        raise EntityConceptIntelligenceError(
            "runtime_reader_result must be a mapping."
        )

    if (
        runtime_reader_result.get("schema_version")
        != "semantic_intelligence_runtime_reader_result_v1"
    ):
        raise EntityConceptIntelligenceError(
            "Unsupported Semantic Runtime Reader result schema."
        )

    if (
        runtime_reader_result.get("status")
        != "SEMANTIC_RUNTIME_READING_COMPLETE"
    ):
        raise EntityConceptIntelligenceError(
            "Semantic Runtime Reader is not complete."
        )

    if (
        runtime_reader_result.get("next_stage")
        != "entity_and_concept_intelligence"
    ):
        raise EntityConceptIntelligenceError(
            "Runtime Reader is not authorized to hand off to "
            "Entity & Concept Intelligence."
        )

    readiness = runtime_reader_result.get(
        "semantic_readiness"
    )

    if (
        not isinstance(readiness, Mapping)
        or readiness.get("eligible") is not True
        or readiness.get("readiness_status") != "READY"
    ):
        raise EntityConceptIntelligenceError(
            "Semantic Readiness evidence is not READY."
        )

    body_verification = runtime_reader_result.get(
        "body_verification"
    )

    if (
        not isinstance(body_verification, Mapping)
        or body_verification.get("verification_status") != "VERIFIED"
    ):
        raise EntityConceptIntelligenceError(
            "Canonical Body Store verification is not VERIFIED."
        )

    semantic_reading_model = runtime_reader_result.get(
        "semantic_reading_model"
    )

    if not isinstance(semantic_reading_model, Mapping):
        raise EntityConceptIntelligenceError(
            "Semantic Reading Model is missing."
        )

    structural_validation = semantic_reading_model.get(
        "validation"
    )

    if (
        not isinstance(structural_validation, Mapping)
        or structural_validation.get("valid") is not True
    ):
        raise EntityConceptIntelligenceError(
            "Semantic Reading Model failed structural validation."
        )

    if (
        semantic_reading_model.get("structure_source")
        != "canonical_uucd"
    ):
        raise EntityConceptIntelligenceError(
            "Entity & Concept Intelligence requires canonical UUCD "
            "structural evidence."
        )

    final_orientation = runtime_reader_result.get(
        "final_domain_topic_reconciliation"
    )

    if (
        not isinstance(final_orientation, Mapping)
        or final_orientation.get("status")
        != "FINAL_INTERPRETATION_DEFERRED"
        or final_orientation.get("topic_reconciled") is not False
        or final_orientation.get("primary_topic_confirmed") is not False
        or final_orientation.get("final_primary_topic") is not None
        or final_orientation.get("interpretation_status")
        != "DEFERRED_TO_INTELLIGENCE_LAYERS"
        or final_orientation.get("semantic_understanding_completed")
        is not False
        or runtime_reader_result.get("semantic_understanding_completed")
        is not False
    ):
        raise EntityConceptIntelligenceError(
            "Reader interpretation responsibility is invalid."
        )

    reading_evidence = runtime_reader_result.get(
        "article_linguistic_evidence"
    )

    if (
        not isinstance(reading_evidence, Mapping)
        or reading_evidence.get("schema_version")
        != "semantic_article_linguistic_evidence_v2"
        or reading_evidence.get("status")
        != "READING_EVIDENCE_PREPARED"
    ):
        raise EntityConceptIntelligenceError(
            "Qualified reader linguistic evidence is required."
        )

    for field in (
        "reading_units",
        "linguistic_units",
        "named_entity_observations",
        "qualified_expression_evidence",
        "grammatical_relationship_evidence",
    ):
        if not isinstance(reading_evidence.get(field), list):
            raise EntityConceptIntelligenceError(
                "Invalid reader evidence collection: " + field
            )

    if (
        not reading_evidence["reading_units"]
        or not reading_evidence["linguistic_units"]
        or not isinstance(
            reading_evidence.get("candidate_concept_evidence"),
            Mapping,
        )
    ):
        raise EntityConceptIntelligenceError(
            "Reader evidence collections are incomplete."
        )

    unit_ids = [
        item.get("unit_id")
        for item in reading_evidence["reading_units"]
        if isinstance(item, Mapping)
    ]

    parsed_ids = [
        item.get("unit_id")
        for item in reading_evidence["linguistic_units"]
        if isinstance(item, Mapping)
    ]

    if (
        len(unit_ids) != len(reading_evidence["reading_units"])
        or len(parsed_ids) != len(reading_evidence["linguistic_units"])
        or unit_ids != parsed_ids
        or len(set(unit_ids)) != len(unit_ids)
        or any(
            not isinstance(uid, str) or not uid.strip()
            for uid in unit_ids
        )
    ):
        raise EntityConceptIntelligenceError(
            "Reader linguistic unit coverage is invalid."
        )

    for source_unit, parsed_unit in zip(
        reading_evidence["reading_units"],
        reading_evidence["linguistic_units"],
    ):
        if any(
            source_unit.get(field) != parsed_unit.get(field)
            for field in ("text", "region", "section_id")
        ):
            raise EntityConceptIntelligenceError(
                "Reader linguistic source identity mismatch."
            )

    handoff = reading_evidence.get("intelligence_handoff")

    if (
        not isinstance(handoff, Mapping)
        or handoff.get("next_stage")
        != "entity_and_concept_intelligence"
        or handoff.get("semantic_understanding_completed")
        is not False
        or handoff.get("semantic_relationships_validated")
        is not False
        or handoff.get("semantic_memory_written") is not False
        or handoff.get("downstream_execution_started") is not False
    ):
        raise EntityConceptIntelligenceError(
            "Reader evidence handoff boundaries are invalid."
        )

    article = semantic_reading_model.get("article")

    if not isinstance(article, Mapping):
        raise EntityConceptIntelligenceError(
            "Semantic Reading Model article identity is missing."
        )

    # A physical body identity is independently present in the native handoff.
    if "canonical_source_offsets" in semantic_reading_model:
        if (
            semantic_reading_model["canonical_source_offsets"].get("body_sha256")
            != runtime_reader_result.get("content_hash")
        ):
            raise EntityConceptIntelligenceError("Canonical offset body identity mismatch.")

    # Shared, read-only provenance validation before intelligence execution.
    from backend.server.semantic_intelligence.article_linguistic_evidence_v2 import (
        validate_article_linguistic_evidence_v2,
    )
    try:
        validate_article_linguistic_evidence_v2(
            title=(article.get("title").strip()
                   if "canonical_source_offsets" in semantic_reading_model
                   else article.get("title")),
            semantic_reading_model=semantic_reading_model,
            evidence=reading_evidence,
        )
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise EntityConceptIntelligenceError(str(exc)) from exc

    article_id = article.get("article_id")

    if not isinstance(article_id, str) or not article_id.strip():
        raise EntityConceptIntelligenceError(
            "Canonical article_id is missing."
        )

    if runtime_reader_result.get("document_id") != article_id:
        raise EntityConceptIntelligenceError("Article and document identity mismatch.")

    blocks = semantic_reading_model.get("blocks")

    if not isinstance(blocks, list) or not blocks:
        raise EntityConceptIntelligenceError(
            "No canonical article blocks are available."
        )

    if (
        runtime_reader_result.get(
            "entity_concept_intelligence_performed"
        )
        is not False
    ):
        raise EntityConceptIntelligenceError(
            "Runtime Reader contract incorrectly indicates that "
            "Entity & Concept Intelligence was already performed."
        )

    return {
        "schema_version":
            "entity_concept_intelligence_intake_v1",
        "phase":
            "4.6.2",
        "status":
            "ENTITY_CONCEPT_INTAKE_ACCEPTED",
        "workspace_id":
            runtime_reader_result.get("workspace_id"),
        "document_id":
            runtime_reader_result.get("document_id"),
        "source_type":
            runtime_reader_result.get("source_type"),
        "source_id":
            runtime_reader_result.get("source_id"),
        "content_hash":
            runtime_reader_result.get("content_hash"),
        "body_ref":
            runtime_reader_result.get("body_ref"),
        "article_id":
            article_id,
        "title":
            article.get("title"),
        "final_primary_topic":
            final_orientation.get("final_primary_topic"),
        "canonical_block_count":
            len(blocks),
        "canonical_section_count":
            len(semantic_reading_model.get("sections") or []),
        "canonical_structure_verified":
            True,
        "semantic_readiness_verified":
            True,
        "body_store_verified":
            True,
        "intake_authorized":
            True,
        "next_stage":
            "entity_discovery",
    }


__all__ = [
    "ENTITY_CONCEPT_INTELLIGENCE_VERSION",
    "EntityConceptIntelligenceError",
    "load_semantic_vocabularies_v1",
    "detect_entity_concept_mentions_v1",
    "build_entity_concept_objects_v1",
    "run_entity_concept_intelligence_v1",
    "validate_entity_concept_intake_v1",
]

