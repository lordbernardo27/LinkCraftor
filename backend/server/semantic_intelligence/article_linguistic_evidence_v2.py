
"""Native article linguistic evidence preparation.

Reader responsibility only.
No article-level semantic interpretation or topic ranking.
"""

import re
import copy
import json
import hashlib

from collections import defaultdict

from backend.server.semantic_intelligence import (
    contextual_topic_reader_v1 as native
)

HYPHENS = {"-", "\u2010", "\u2011"}

SUBJECT_ROLES = {
    "nsubj", "nsubjpass",
    "csubj", "csubjpass", "expl"
}

OBJECT_ROLES = {
    "dobj", "obj", "attr", "oprd"
}


def normalize_local(text):
    return " ".join(text.casefold().split())

def expanded_compound_evidence(doc, extractor):

    original = list(extractor(doc))

    for row in original:
        yield row

    seen = {
        (row["start_char"], row["end_char"])
        for row in original
    }

    for row in original:

        span = doc.char_span(
            row["start_char"],
            row["end_char"],
            alignment_mode="strict"
        )

        if span is None or not len(span):
            continue

        if span.root.pos_ not in {"NOUN", "PROPN"}:
            continue

        left = span.start

        # Only cross an attached lexical hyphen.
        # Never cross spaces around a dash.

        while left >= 2:

            dash = doc[left - 1]
            modifier = doc[left - 2]
            following = doc[left]

            if dash.text not in HYPHENS:
                break

            if not (
                modifier.idx + len(modifier.text)
                == dash.idx

                and dash.idx + len(dash.text)
                == following.idx
            ):
                break

            if modifier.pos_ not in {
                "ADJ", "NOUN", "PROPN", "ADV"
            }:
                break

            if modifier.sent.start != span.sent.start:
                break

            left -= 2

        if left == span.start:
            continue

        expanded = doc[left:span.end]

        if len(expanded) > 12:
            continue

        location = (
            expanded.start_char,
            expanded.end_char
        )

        if location in seen:
            continue

        if any(
            token.is_punct
            and token.text not in HYPHENS
            for token in expanded
        ):
            continue

        surface = expanded.text

        normalized = re.sub(
            r"[\u2010\u2011]",
            "-",
            normalize_local(surface)
        )

        if not normalized:
            continue

        result = copy.deepcopy(row)

        result.update({
            "term": normalize_local(surface),
            "normalized_term": normalized,
            "surface_text": surface,
            "start_char": expanded.start_char,
            "end_char": expanded.end_char,
            "token_count": sum(
                not token.is_punct
                for token in expanded
            ),
            "kind": "hyphenated_compound",
            "linguistic_evidence":
                "ATTACHED_HYPHEN_COMPOUND_EXPANSION"
        })

        seen.add(location)

        yield result

def imperative_sentence_evidence(parsed, repeated):

    observations = []

    for unit, doc in parsed:

        if unit["region"] != "BODY":
            continue

        if normalize_local(unit["text"]) in repeated:
            continue

        for sentence in doc.sents:

            tokens = [
                token for token in sentence
                if not token.is_space
                and not token.is_punct
            ]

            if len(tokens) < 4:
                continue

            verb = sentence.root

            if verb.pos_ != "VERB":
                continue

            if verb.tag_ != "VB":
                continue

            if any(
                token.dep_.casefold()
                in SUBJECT_ROLES
                for token in tokens
            ):
                continue

            objects = [
                token
                for token in verb.children

                if token.dep_.casefold()
                in OBJECT_ROLES

                and token.pos_ in {"NOUN", "PROPN"}
            ]

            if not objects:
                continue

            meaningful = [
                token for token in tokens

                if token.pos_ in {
                    "VERB", "NOUN",
                    "PROPN", "ADJ", "NUM"
                }

                and not token.is_stop
            ]

            if len(meaningful) < 3:
                continue

            observations.append({
                "unit_id": unit["unit_id"],
                "surface_text": sentence.text,
                "start_char": sentence.start_char,
                "end_char": sentence.end_char,
                "sentence_type":
                    "SUBSTANTIVE_IMPERATIVE",
                "action": verb.lemma_.casefold(),
                "objects": [
                    {
                        "surface_text": token.text,
                        "normalized_term":
                            token.lemma_.casefold(),
                        "start_char": token.idx,
                        "end_char":
                            token.idx + len(token.text)
                    }
                    for token in objects
                ]
            })

    return observations

def normalize(text):
    return " ".join(text.casefold().split())

def region_signals(unit, doc):
    text = normalize(unit["text"])

    signals = []

    if unit["region"] == "BODY":

        if re.search(
            r"\b(?:read more|related articles|"
            r"active discussions|community group|"
            r"subscribe|sign up|click here)\b",
            text
        ):
            signals.append("POSSIBLE_NAVIGATION")

        if re.search(
            r"^\s*(?:references|sources|"
            r"medical review|reviewed by|written by)\b",
            text
        ):
            signals.append("POSSIBLE_ATTRIBUTION")

    if unit["region"] == "HEADING":

        if re.search(
            r"^\s*(?:number\s+)?\d+\s*[:.)-]",
            text
        ):
            signals.append("NUMBERED_SECTION")

    return signals

def dependency_path(left, right):

    def ancestry(token):
        result = [token]

        for _ in range(64):

            if token.head.i == token.i:
                break

            token = token.head

            if token.i in {item.i for item in result}:
                break

            result.append(token)

        return result

    a = ancestry(left)
    b = ancestry(right)

    b_index = {
        token.i: i
        for i, token in enumerate(b)
    }

    for i, token in enumerate(a):

        if token.i not in b_index:
            continue

        j = b_index[token.i]

        return a[:i + 1] + list(reversed(b[:j]))

    return []

def token_record(token):
    return {
        "text": token.text,
        "lemma": token.lemma_,
        "pos": token.pos_,
        "tag": token.tag_,
        "dependency": token.dep_,
        "token_index": token.i,
        "head_index": token.head.i,
        "start_char": token.idx,
        "end_char": token.idx + len(token.text)
    }


def recover_cross_context_anchors_v1(
    reconciled,
    units,
    *,
    minimum_body_units=2
):
    """
    Recover exact title or heading occurrences of
    independently extracted multiword body concepts.

    Recovered anchors remain separate from original
    linguistic extraction evidence.
    """

    unit_index = {
        unit["unit_id"]: unit
        for unit in units
    }

    if len(unit_index) != len(units):
        raise ValueError("Duplicate native unit identity.")

    recovered = {}

    for identity, occurrences in reconciled.items():

        body_surfaces = {}
        existing_spans = set()

        for occurrence in occurrences:

            unit_id = occurrence["unit_id"]
            unit = unit_index.get(unit_id)

            if unit is None:
                raise ValueError("Unknown evidence unit.")

            start = occurrence["start_char"]
            end = occurrence["end_char"]
            surface = occurrence["surface_text"]

            if not (
                type(start) is int
                and type(end) is int
                and isinstance(surface, str)
                and 0 <= start < end <= len(unit["text"])
                and unit["text"][start:end] == surface
                and occurrence["region"] == unit["region"]
                and occurrence["section_id"] == unit["section_id"]
                and occurrence["concept_identity"] == identity
            ):
                raise ValueError("Invalid original evidence.")

            existing_spans.add(
                (unit_id, start, end)
            )

            if unit["region"] != "BODY":
                continue

            words = surface.split()

            if len(words) < 2:
                continue

            normalized = " ".join(
                surface.casefold().split()
            )

            body_surfaces.setdefault(
                normalized,
                {
                    "surface": surface,
                    "unit_ids": set()
                }
            )

            body_surfaces[normalized][
                "unit_ids"
            ].add(unit_id)

        new_anchors = []
        emitted = set()

        for entry in body_surfaces.values():

            if len(entry["unit_ids"]) < minimum_body_units:
                continue

            words = entry["surface"].split()

            expression = (
                r"(?<!\w)"
                + r"\s+".join(
                    re.escape(word)
                    for word in words
                )
                + r"(?!\w)"
            )

            pattern = re.compile(
                expression,
                0 if identity.startswith("ACRONYM:") else re.IGNORECASE
            )

            for unit in units:

                if unit["region"] not in {
                    "TITLE", "HEADING"
                }:
                    continue

                for match in pattern.finditer(
                    unit["text"]
                ):

                    location = (
                        unit["unit_id"],
                        match.start(),
                        match.end()
                    )

                    if (
                        location in existing_spans
                        or location in emitted
                    ):
                        continue

                    emitted.add(location)

                    new_anchors.append({

                        "concept_identity": identity,

                        "unit_id": unit["unit_id"],

                        "section_id": unit["section_id"],

                        "region": unit["region"],

                        "start_char": match.start(),

                        "end_char": match.end(),

                        "surface_text": match.group(0),

                        "evidence_method":
                            "EXACT_BODY_SUPPORTED_ANCHOR_RECOVERY",

                        "linguistic_extraction":
                            False,

                        "body_support_unit_ids":
                            sorted(entry["unit_ids"]),

                        "body_support_unit_count":
                            len(entry["unit_ids"]),

                        "subject_prominence":
                            None
                    })

        if new_anchors:

            recovered[identity] = new_anchors

    return recovered

def normalized_surface(text):
    return " ".join(text.casefold().split())

def named_subject_evidence(parsed_units):

    groups = {}

    for unit, doc in parsed_units:

        for entity in doc.ents:

            if entity.label_ not in {
                "PERSON", "ORG", "PRODUCT",
                "GPE", "LOC", "FAC",
                "WORK_OF_ART", "EVENT"
            }:
                continue

            text = entity.text.strip()

            if not text or len(entity) > 12:
                continue

            if text != entity.text:
                continue

            key = normalized_surface(text)

            if not key:
                continue

            groups.setdefault(key, []).append({
                "surface_text": entity.text,
                "entity_label": entity.label_,
                "unit_id": unit["unit_id"],
                "section_id": unit["section_id"],
                "region": unit["region"],
                "start_char": entity.start_char,
                "end_char": entity.end_char,
                "evidence_method": "TRANSFORMER_NAMED_ENTITY",
                "grammatical_role": entity.root.dep_
            })

    return groups

def recover_named_title_subject(
    parsed_units,
    repeated_texts
):

    title = next(
        (
            unit
            for unit, doc in parsed_units
            if unit["region"] == "TITLE"
        ),
        None
    )

    if title is None:
        return []

    text = title["text"].strip()

    if not text or len(text.split()) > 12:
        return []

    # Named-entity recognition alone is not sufficient.
    # Require exact title-name support within the body.

    groups = named_subject_evidence(parsed_units)

    key = normalized_surface(text)

    recognized = groups.get(key, [])

    named_body = {
        item["unit_id"]
        for item in recognized
        if item["region"] == "BODY"
    }

    # Retain exact source occurrences, including cases
    # where the model misses the same name elsewhere.

    expression = (
        r"(?<!\w)"
        + r"\s+".join(
            re.escape(word)
            for word in text.split()
        )
        + r"(?!\w)"
    )

    pattern = re.compile(expression)

    support = []

    for unit, doc in parsed_units:

        if unit["region"] != "BODY":
            continue

        if normalized_surface(
            unit["text"]
        ) in repeated_texts:
            continue

        for match in pattern.finditer(unit["text"]):

            span = doc.char_span(
                match.start(),
                match.end(),
                alignment_mode="strict"
            )

            if span is None:
                continue

            support.append({
                "surface_text": match.group(0),
                "unit_id": unit["unit_id"],
                "section_id": unit["section_id"],
                "region": "BODY",
                "start_char": match.start(),
                "end_char": match.end(),
                "grammatical_role": span.root.dep_,
                "evidence_method":
                    "EXACT_TITLE_NAME_OCCURRENCE"
            })

    body_ids = {
        item["unit_id"]
        for item in support
    }

    subject_ids = {
        item["unit_id"]
        for item in support
        if item["grammatical_role"].casefold()
        in {"nsubj", "nsubjpass", "csubj"}
    }

    recognized_body = named_body & body_ids

    # The fallback requires a compact proper-name form
    # and recurring grammatical subject evidence.
    # Capitalization alone cannot establish a name.

    proper_name_form = (
        len(text.split()) >= 2
        and all(
            word[0].isupper()
            for word in text.split()
            if word
        )
    )

    qualified = (
        len(body_ids) >= 2
        and len(subject_ids) >= 1
        and (
            bool(recognized_body)
            or (
                proper_name_form
                and len(subject_ids) >= 2
            )
        )
    )

    if not qualified:
        return []

    return [{
        "term": text,
        "normalized_term": key,
        "subject_type":
            "NAMED_ENTITY_SUPPORTED"
            if recognized_body
            else "RECURRING_TITLE_SUBJECT",
        "entity_identity_certified": False,
        "supporting_body_units": sorted(body_ids),
        "grammatical_subject_units": sorted(subject_ids),
        "recognized_named_entity_units":
            sorted(recognized_body),
        "entity_evidence": recognized,
        "body_evidence": support,
        "title_evidence": {
            "unit_id": title["unit_id"],
            "section_id": title["section_id"],
            "region": "TITLE",
            "start_char": title["text"].index(text),
            "end_char":
                title["text"].index(text) + len(text),
            "surface_text": text
        }
    }]

def refined_content_sufficiency(
    parsed_units,
    repeated_texts
):

    body_units = []
    informative_sentences = []
    heading_count = 0

    for unit, doc in parsed_units:

        if unit["region"] == "HEADING":
            heading_count += 1

        if unit["region"] != "BODY":
            continue

        if normalized_surface(
            unit["text"]
        ) in repeated_texts:
            continue

        body_units.append(unit["unit_id"])

        for sentence in doc.sents:

            tokens = [
                token for token in sentence
                if not token.is_space
                and not token.is_punct
            ]

            has_subject = any(
                token.dep_.casefold() in {
                    "nsubj", "nsubjpass",
                    "csubj", "csubjpass", "expl"
                }
                for token in tokens
            )

            has_predicate = any(
                token.pos_ in {"VERB", "AUX"}
                for token in tokens
            )

            meaningful_tokens = [
                token for token in tokens
                if token.pos_ in {
                    "NOUN", "PROPN", "VERB",
                    "ADJ", "NUM"
                }
                and not token.is_stop
            ]

            if (
                len(tokens) >= 4
                and has_subject
                and has_predicate
                and len(meaningful_tokens) >= 2
            ):

                informative_sentences.append({
                    "unit_id": unit["unit_id"],
                    "surface_text": sentence.text,
                    "start_char": sentence.start_char,
                    "end_char": sentence.end_char
                })

    informative_units = {
        item["unit_id"]
        for item in informative_sentences
    }

    if (
        heading_count >= 4
        and len(body_units) <= 1
        and heading_count > 3 * len(body_units)
    ):

        status = "NAVIGATION_DOMINANT_REVIEW"

    elif len(informative_sentences) >= 2:

        status = "SUBSTANTIVE_CONTENT_AVAILABLE"

    elif informative_sentences:

        status = "LIMITED_CONTENT_REVIEW"

    else:

        status = "INSUFFICIENT_CONTENT_REVIEW"

    return {
        "status": status,
        "body_unit_count": len(body_units),
        "heading_count": heading_count,
        "informative_sentence_count":
            len(informative_sentences),
        "informative_body_unit_count":
            len(informative_units),
        "informative_sentences":
            informative_sentences,
        "automatic_article_rejection": False
    }

def refine_instructional_content(
    existing,
    parsed,
    repeated
):

    result = copy.deepcopy(existing)

    observations = imperative_sentence_evidence(
        parsed,
        repeated
    )

    unique = {}

    for item in observations:

        location = (
            item["unit_id"],
            item["start_char"],
            item["end_char"]
        )

        unique[location] = item

    observations = list(unique.values())

    result["imperative_evidence"] = observations

    informative = {
        (
            row["unit_id"],
            row["start_char"],
            row["end_char"]
        ): row

        for row in result["informative_sentences"]
    }

    for row in observations:

        location = (
            row["unit_id"],
            row["start_char"],
            row["end_char"]
        )

        informative.setdefault(location, row)

    result["informative_sentences"] = list(
        informative.values()
    )

    result["informative_sentence_count"] = len(
        informative
    )

    result["informative_body_unit_count"] = len({
        row["unit_id"]
        for row in informative.values()
    })

    if (
        result["status"]
        != "NAVIGATION_DOMINANT_REVIEW"

        and len(informative) >= 2

        and len({
            row["action"] for row in observations
        }) >= 2
    ):

        result["status"] = (
            "SUBSTANTIVE_CONTENT_AVAILABLE"
        )

    result["automatic_article_rejection"] = False

    return result



def supplemental_linguistic_observations(
    units,
    docs,
    groups
):

    parsed = list(zip(units, docs))

    unit_index = {
        unit["unit_id"]: unit
        for unit in units
    }

    # Exact repeated occurrences are observations,
    # not semantic identity or topic decisions.

    anchors = recover_cross_context_anchors_v1(
        groups,
        units
    )

    named_groups = named_subject_evidence(parsed)

    # No authorized corpus-level boilerplate inventory
    # is supplied to this reader contract.
    # Do not suppress source units by assumption.

    repeated = set()

    title_occurrences = []

    for item in recover_named_title_subject(
        parsed,
        repeated
    ):

        title_occurrences.append({

            "title_evidence":
                copy.deepcopy(item["title_evidence"]),

            "body_evidence":
                copy.deepcopy(item["body_evidence"]),

            "entity_evidence":
                copy.deepcopy(item["entity_evidence"]),

            "supporting_body_units":
                list(item["supporting_body_units"]),

            "grammatical_subject_units":
                list(item["grammatical_subject_units"]),

            "recognized_named_entity_units":
                list(item["recognized_named_entity_units"]),

            "entity_identity_certified": False,

            "semantic_subject_certified": False
        })

    # Retain sentence-level linguistic observations.
    # Historical content status is not exported.

    declarative = refined_content_sufficiency(
        parsed,
        repeated
    )

    combined = refine_instructional_content(
        declarative,
        parsed,
        repeated
    )

    sentences = []

    for item in combined["informative_sentences"]:

        row = copy.deepcopy(item)

        unit = unit_index[row["unit_id"]]

        row["section_id"] = unit["section_id"]
        row["region"] = unit["region"]

        row.setdefault(
            "sentence_type",
            "GRAMMATICAL_SUBJECT_PREDICATE"
        )

        row["semantic_understanding_completed"] = False

        sentences.append(row)

    return {

        "cross_context_anchor_observations":
            anchors,

        "named_entity_grammatical_observations":
            named_groups,

        "named_title_occurrence_observations":
            title_occurrences,

        "informative_sentence_observations":
            sentences,

        "informative_sentence_count":
            len(sentences),

        "informative_body_unit_count":
            len({
                row["unit_id"]
                for row in sentences
            })
    }




def reconcile_recovered_anchor_expressions(
    expressions,
    anchors,
    units
):

    unit_index = {
        unit["unit_id"]: unit
        for unit in units
    }

    if len(unit_index) != len(units):

        raise ValueError("Duplicate reading unit identity")

    method = "EXACT_BODY_SUPPORTED_ANCHOR_RECOVERY"

    for identity, rows in anchors.items():

        for row in rows:

            uid = row["unit_id"]

            unit = unit_index[uid]

            start = row["start_char"]
            end = row["end_char"]

            if not (

                row["concept_identity"] == identity

                and row["evidence_method"] == method

                and row["linguistic_extraction"] is False

                and row["region"] in {"TITLE", "HEADING"}

                and row["region"] == unit["region"]

                and row["section_id"] == unit["section_id"]

                and type(start) is int

                and type(end) is int

                and 0 <= start < end <= len(unit["text"])

                and unit["text"][start:end]
                    == row["surface_text"]
            ):

                raise ValueError(
                    "Invalid recovered expression evidence"
                )

            key = (uid, start, end)

            if key not in expressions:

                expressions[key] = {

                    "unit_id": uid,

                    "section_id": unit["section_id"],

                    "region": unit["region"],

                    "start_char": start,

                    "end_char": end,

                    "surface_text": row["surface_text"],

                    "extraction_methods": [method],

                    "semantic_interpretation_completed": False
                }

            else:

                expression = expressions[key]

                if not (

                    expression["unit_id"] == uid

                    and expression["start_char"] == start

                    and expression["end_char"] == end

                    and expression["surface_text"]
                        == row["surface_text"]

                    and expression["section_id"]
                        == unit["section_id"]

                    and expression["region"]
                        == unit["region"]

                    and expression[
                        "semantic_interpretation_completed"
                    ] is False
                ):

                    raise ValueError(
                        "Conflicting expression source identity"
                    )

                methods = expression["extraction_methods"]

                if method not in methods:

                    methods.append(method)


def canonical_offset_projection_v1(title, model, units, heading_mappings):
    """Composable exact source coordinates; local spans remain backward compatible."""
    source = model["canonical_source_offsets"]
    def need(ok, reason):
        if not ok:
            raise ValueError("Canonical offset contract: " + reason)
    need(source["schema_version"] == "canonical_source_offsets_v1"
         and source["coordinate_system"] == "UNICODE_CODEPOINT_ZERO_BASED_END_EXCLUSIVE",
         "coordinate system")
    length = source["body_length"]
    digest = source["body_sha256"]
    need(type(length) is int and length >= 0 and isinstance(digest, str)
         and len(digest) == 64 and all(c in "0123456789abcdef" for c in digest),
         "body identity")
    blocks = {b["block_id"]: b for b in model["blocks"]}
    sections = {s["section_id"]: s for s in model["sections"]}
    spans = source["block_spans"]
    need(set(spans) == set(blocks), "block inventory")
    for bid, b in blocks.items():
        span = spans[bid]
        a, z = span["start_char"], span["end_char"]
        need(type(a) is int and type(z) is int
             and 0 <= b["start_char"] <= a < z <= b["end_char"] <= length
             and z-a == len(b["text"])
             and span["source_line_index"] == b["source_line_index"], "block span")
    mappings = {}
    represented = set()
    title_source = model["article"]["title"]
    need(isinstance(title_source, str) and title_source.strip() == title, "title identity")
    for unit in units:
        uid, text = unit["unit_id"], unit["text"]
        locations = []
        bids = []
        if unit["region"] == "TITLE":
            start = len(title_source)-len(title_source.lstrip())
            locations.append({"source_kind":"CANONICAL_TITLE", "start_char":start,
                              "end_char":start+len(text)})
        elif "native_block_id" in unit:
            bids.append(unit["native_block_id"])
        else:
            sid = unit["section_id"]
            need(sections[sid]["section_title"] == text, "section metadata identity")
            locations.append({"source_kind":"STRUCTURAL_SECTION_TITLE",
                              "section_id":sid, "start_char":0, "end_char":len(text)})
        bids.extend(m["block_id"] for m in heading_mappings
                    if m["represented_by_unit_id"] == uid)
        for bid in dict.fromkeys(bids):
            need(bid not in represented and blocks[bid]["text"] == text, "exact block identity")
            represented.add(bid)
            span = spans[bid]
            locations.append({"source_kind":"CANONICAL_BODY", "block_id":bid,
                              "start_char":span["start_char"], "end_char":span["end_char"]})
        need(bool(locations), "unmapped unit")
        mappings[uid] = locations
    need(represented == {bid for bid,b in blocks.items() if b["text"].strip()},
         "complete body block coverage")
    return {"schema_version":"canonical_linguistic_offset_map_v1",
            "coordinate_system":source["coordinate_system"], "body_sha256":digest,
            "body_length":length, "unit_sources":mappings}


def resolve_canonical_linguistic_span_v1(evidence, unit_id, start_char, end_char):
    """Resolve a validated local span to all exact source occurrences."""
    locations = evidence["canonical_offset_evidence"]["unit_sources"][unit_id]
    if not (type(start_char) is int and type(end_char) is int
            and 0 <= start_char < end_char <= locations[0]["end_char"]-locations[0]["start_char"]):
        raise ValueError("Invalid local linguistic span")
    return [dict(loc, start_char=loc["start_char"]+start_char,
                 end_char=loc["start_char"]+end_char) for loc in locations]


def recover_contextual_dependency_docs_v1(nlp, units, docs):
    """Conservative observation from actual adjacent same-section prose.
    Do not join evidence units or alter the canonical text/coordinates.
    Only transfer complete, intra-unit dependency trees from a contextual parse.
    """
    from spacy.attrs import POS, TAG, LEMMA, MORPH, HEAD, DEP
    attrs = [POS, TAG, LEMMA, MORPH, HEAD, DEP]
    result = list(docs)
    audit = []
    def prose(u):
        return (u.get("region") == "BODY"
                and u.get("native_block_type") == "paragraph"
                and type(u.get("native_block_index")) is int
                and 0 < len(u["text"]) <= 1000
                and u["text"] == u["text"].strip()
                and u["text"].endswith("."))
    def surface(doc):
        return [(t.text, t.idx, t.idx + len(t.text)) for t in doc]
    for i in range(1, len(units)-1):
        left, center, right = units[i-1:i+2]
        if not all(prose(u) for u in (left,center,right)):
            continue
        if not left["section_id"] == center["section_id"] == right["section_id"]:
            continue
        if not left["native_block_index"]+1 == center["native_block_index"] == right["native_block_index"]-1:
            continue
        isolated = docs[i]
        lexical = [t for t in isolated if not t.is_punct and not t.is_space]
        if not 3 <= len(lexical) <= 10 or len(list(isolated.sents)) != 1:
            continue
        if any(t.pos_ not in {"NOUN","PROPN","ADJ","DET","NUM"} for t in lexical):
            continue
        if not any(t.dep_ == "ROOT" and t.pos_ in {"NOUN","PROPN"} for t in lexical):
            continue
        # Context is a temporary parser view; only separators between existing
        # blocks are represented as spaces. No words or punctuation are added.
        text = " ".join(u["text"] for u in (left,center,right))
        begin = len(left["text"])+1
        end = begin+len(center["text"])
        context = nlp(text)
        span = context.char_span(begin,end,alignment_mode="strict")
        if span is None or span.text != isolated.text:
            continue
        if [(t.text,t.idx-begin,t.idx-begin+len(t.text)) for t in span] != surface(isolated):
            continue
        if not any(s.start==span.start and s.end==span.end for s in context.sents):
            continue
        if any(not span.start <= t.head.i < span.end for t in span):
            continue
        roots = [t for t in span if t.dep_=="ROOT" and t.pos_=="VERB" and t.tag_ in {"VBP","VBZ","VBD"}]
        if len(roots)!=1:
            continue
        root=roots[0]
        if not any(t.dep_=="nsubj" and t.head.i==root.i for t in span):
            continue
        if not any(t.dep_ in {"dobj","obj"} and t.head.i==root.i for t in span):
            continue
        # HEAD values in the attribute array are relative token offsets.
        # The identical tokenization and wholly internal arcs make the
        # contextual attributes projectable onto the original Doc.
        projected=isolated.copy()
        projected.from_array(attrs, context.to_array(attrs)[span.start:span.end].copy())
        if projected.text!=isolated.text or surface(projected)!=surface(isolated):
            raise ValueError("Contextual dependency projection changed source")
        if len(list(projected.sents))!=1 or [(t.pos_,t.tag_,t.lemma_,t.dep_,t.head.i) for t in projected] != [(t.pos_,t.tag_,t.lemma_,t.dep_,t.head.i-span.start) for t in span]:
            raise ValueError("Contextual dependency projection changed model observation")
        result[i]=projected
        audit.append({"unit_id":center["unit_id"],"context_unit_ids":[u["unit_id"] for u in (left,center,right)],
                      "context_sha256":hashlib.sha256(text.encode("utf-8")).hexdigest(),
                      "target_start_in_context":begin,"target_end_in_context":end,
                      "method":"SAME_SECTION_ADJACENT_PARAGRAPH_MODEL_PROJECTION",
                      "isolated_tokens":[token_record(t) for t in isolated],
                      "projected_tokens":[token_record(t) for t in projected],
                      "semantic_relationship_validated":False})
    return result,audit


def build_article_linguistic_evidence_v2(
    *,
    title,
    semantic_reading_model
):

    adapted = native.build_native_units(
        title,
        semantic_reading_model
    )

    units = adapted["units"]

    with native._model_lock:

        nlp = native._load_linguistic_model()

        docs = list(
            nlp.pipe(
                [unit["text"] for unit in units],
                batch_size=8,
                n_process=1
            )
        )

    if len(docs) != len(units):
        raise ValueError("Incomplete linguistic reading")

    contextual_recoveries = []
    if "canonical_source_offsets" in semantic_reading_model:
        with native._model_lock:
            docs, contextual_recoveries = recover_contextual_dependency_docs_v1(nlp, units, docs)

    unit_index = {
        unit["unit_id"]: unit
        for unit in units
    }

    if len(unit_index) != len(units):
        raise ValueError("Duplicate reading units")

    raw_candidates = defaultdict(list)
    expressions = {}
    parsed_units = []
    named_observations = []

    def add_expression(unit, span, method):

        if not len(span):
            return

        if len(span) > 28 or len(span.text) > 240:
            return

        if not any(
            token.pos_ in {
                "NOUN", "PROPN", "ADJ",
                "VERB", "NUM"
            }
            and not token.is_space
            and not token.is_punct
            for token in span
        ):
            return

        start = span.start_char
        end = span.end_char

        if unit["text"][start:end] != span.text:
            raise ValueError("Invalid expression source")

        key = (
            unit["unit_id"],
            start,
            end
        )

        if key not in expressions:

            expressions[key] = {
                "unit_id": unit["unit_id"],
                "section_id": unit["section_id"],
                "region": unit["region"],
                "start_char": start,
                "end_char": end,
                "surface_text": span.text,
                "extraction_methods": [],
                "semantic_interpretation_completed": False
            }

        methods = expressions[key]["extraction_methods"]

        if method not in methods:
            methods.append(method)

    for unit, doc in zip(units, docs):

        if doc.text != unit["text"]:
            raise ValueError("Linguistic source mismatch")

        uid = unit["unit_id"]

        tokens = [
            token_record(token)
            for token in doc
        ]

        sentences = [
            {
                "start_char": sentence.start_char,
                "end_char": sentence.end_char,
                "surface_text": sentence.text
            }
            for sentence in doc.sents
        ]

        parsed_units.append({
            "unit_id": uid,
            "section_id": unit["section_id"],
            "region": unit["region"],
            "text": doc.text,
            "tokens": tokens,
            "sentences": sentences,
            "region_signals": region_signals(unit, doc)
        })

        # Retain native linguistic candidate extraction
        # and the qualified attached-hyphen enhancement.

        for candidate in expanded_compound_evidence(
            doc,
            native.candidate_terms
        ):

            if candidate["linguistic_evidence"] == (
                "LEXICAL_RECOVERY"
            ):
                continue

            row = dict(candidate)

            row.update({
                "unit_id": uid,
                "section_id": unit["section_id"],
                "region": unit["region"]
            })

            start = row["start_char"]
            end = row["end_char"]

            if not (
                0 <= start < end <= len(doc.text)
                and doc.text[start:end]
                    == row["surface_text"]
            ):
                raise ValueError("Invalid concept evidence")

            span = doc.char_span(
                start,
                end,
                alignment_mode="strict"
            )

            if span is not None:

                row["syntactic_role"] = span.root.dep_

                add_expression(
                    unit,
                    span,
                    "LINGUISTIC_CANDIDATE"
                )

            raw_candidates[
                row["normalized_term"]
            ].append(row)

        # Preserve observed model entity spans.
        # Entity identity resolution belongs to Part G.

        for entity in doc.ents:

            named_observations.append({
                "unit_id": uid,
                "section_id": unit["section_id"],
                "region": unit["region"],
                "start_char": entity.start_char,
                "end_char": entity.end_char,
                "surface_text": entity.text,
                "observed_entity_label": entity.label_,
                "entity_identity_certified": False
            })

        if unit["region"] in {"TITLE", "HEADING"}:

            add_expression(
                unit,
                doc[:],
                "STRUCTURAL_EXPRESSION"
            )

        for chunk in doc.noun_chunks:

            add_expression(
                unit,
                chunk,
                "NOUN_PHRASE"
            )

            for child in chunk.root.children:

                if child.dep_ not in {
                    "prep", "relcl", "acl"
                }:
                    continue

                left = min(
                    chunk.start,
                    child.left_edge.i
                )

                right = max(
                    chunk.end,
                    child.right_edge.i + 1
                )

                if doc[left].sent.start != (
                    doc[right - 1].sent.start
                ):
                    continue

                add_expression(
                    unit,
                    doc[left:right],
                    "QUALIFIED_NOUN_EXPRESSION"
                )

        for sentence in doc.sents:

            if len(sentence) <= 24:

                add_expression(
                    unit,
                    sentence,
                    "SHORT_SOURCE_PROPOSITION"
                )

            for token in sentence:

                if token.pos_ != "VERB":
                    continue

                if token.dep_ not in {
                    "ROOT", "xcomp", "ccomp",
                    "relcl", "acl", "conj"
                }:
                    continue

                left = token.left_edge.i
                right = token.right_edge.i + 1

                if (
                    sentence.start <= left < right
                    <= sentence.end
                ):

                    add_expression(
                        unit,
                        doc[left:right],
                        "VERBAL_PROPOSITION"
                    )

    groups = native.reconcile_evidence(
        [raw_candidates]
    )

    # Complete token-level grammatical relationships.
    # Concept-to-concept paths can be derived from these
    # observations without another transformer execution.

    dependencies = []

    for unit in parsed_units:

        token_map = {
            row["token_index"]: row
            for row in unit["tokens"]
        }

        for token in unit["tokens"]:

            index = token["token_index"]
            head = token["head_index"]

            if head not in token_map:
                raise ValueError("Unknown grammatical head")

            if index == head:
                continue

            dependencies.append({
                "unit_id": unit["unit_id"],
                "dependent_token_index": index,
                "head_token_index": head,
                "observed_dependency": token["dependency"],
                "semantic_relationship_validated": False
            })

    imperative_observations = imperative_sentence_evidence(
        list(zip(units, docs)),
        set()
    )

    supplemental = supplemental_linguistic_observations(
        units,
        docs,
        groups
    )

    reconcile_recovered_anchor_expressions(
        expressions,
        supplemental["cross_context_anchor_observations"],
        units
    )

    candidate_count = sum(
        len(rows)
        for rows in groups.values()
    )

    result = {
        "schema_version":
            "semantic_article_linguistic_evidence_v2",

        "status":
            "READING_EVIDENCE_PREPARED",

        "reading_units":
            copy.deepcopy(units),

        "heading_mappings":
            copy.deepcopy(adapted["heading_mappings"]),

        "blank_blocks":
            copy.deepcopy(adapted["blank_blocks"]),

        "linguistic_units":
            parsed_units,

        "candidate_concept_evidence":
            groups,

        "named_entity_observations":
            named_observations,

        "cross_context_anchor_observations":
            supplemental["cross_context_anchor_observations"],

        "named_entity_grammatical_observations":
            supplemental["named_entity_grammatical_observations"],

        "named_title_occurrence_observations":
            supplemental["named_title_occurrence_observations"],

        "qualified_expression_evidence":
            list(expressions.values()),

        "grammatical_relationship_evidence":
            dependencies,

        "content_observations": {
            "imperative_sentences":
                imperative_observations,

            "informative_sentence_observations":
                supplemental["informative_sentence_observations"],

            "informative_sentence_count":
                supplemental["informative_sentence_count"],

            "informative_body_unit_count":
                supplemental["informative_body_unit_count"],

            "automatic_article_rejection":
                False
        },

        "evidence_provenance": {
            "offset_scope":
                "READING_UNIT_LOCAL",

            "absolute_canonical_offsets_certified":
                False,

            "token_count":
                sum(
                    len(row["tokens"])
                    for row in parsed_units
                ),

            "sentence_count":
                sum(
                    len(row["sentences"])
                    for row in parsed_units
                ),

            "candidate_concept_occurrences":
                candidate_count,

            "expression_occurrences":
                len(expressions),

            "named_entity_observations":
                len(named_observations),

            "grammatical_dependencies":
                len(dependencies)
        },

        "intelligence_handoff": {
            "next_stage":
                "entity_and_concept_intelligence",

            "semantic_understanding_completed":
                False,

            "semantic_relationships_validated":
                False,

            "semantic_memory_written":
                False,

            "downstream_execution_started":
                False
        }
    }
    if "canonical_source_offsets" in semantic_reading_model:
        result["canonical_offset_evidence"] = canonical_offset_projection_v1(
            title, semantic_reading_model, units, adapted["heading_mappings"])
        result["evidence_provenance"]["offset_scope"] = "READING_UNIT_LOCAL_AND_CANONICAL_SOURCE"
        result["evidence_provenance"]["absolute_canonical_offsets_certified"] = True
    if contextual_recoveries:
        result["contextual_dependency_recoveries"] = contextual_recoveries
    return validate_article_linguistic_evidence_v2(
        title=title, semantic_reading_model=semantic_reading_model,
        evidence=result
    )

def validate_article_linguistic_evidence_v2(
    *, title, semantic_reading_model, evidence
):
    """Validate observed source evidence without parsing or interpreting it.

    Local spans and exact canonical coordinate maps are validated separately.
    Historical local-only models remain readable without claiming absolute offsets.
    Returns the existing evidence object unchanged on success.
    """
    from collections.abc import Mapping

    def need(condition, reason):
        if not condition:
            raise ValueError("Reader evidence contract: " + reason)

    need(isinstance(evidence, Mapping), "invalid evidence mapping")
    need(evidence.get("schema_version") == "semantic_article_linguistic_evidence_v2"
         and evidence.get("status") == "READING_EVIDENCE_PREPARED", "schema/status")
    canonical = native.build_native_units(title, semantic_reading_model)
    for field, expected in (("reading_units", canonical["units"]),
                            ("heading_mappings", canonical["heading_mappings"]),
                            ("blank_blocks", canonical["blank_blocks"])):
        need(evidence.get(field) == expected, "canonical source " + field)

    units = {row["unit_id"]: row for row in canonical["units"]}
    parsed = evidence.get("linguistic_units")
    need(isinstance(parsed, list), "linguistic units")
    need([row.get("unit_id") for row in parsed] ==
         [row["unit_id"] for row in canonical["units"]], "unit coverage/order")

    def span(row, uid=None, text_field="surface_text"):
        need(isinstance(row, Mapping), "span mapping")
        if uid is None:
            uid = row.get("unit_id")
        need(uid in units, "unknown source unit")
        unit = units[uid]
        for field in ("region", "section_id"):
            if field in row:
                need(row[field] == unit[field], "span " + field)
        start, end = row.get("start_char"), row.get("end_char")
        text = unit["text"]
        need(type(start) is int and type(end) is int
             and 0 <= start < end <= len(text)
             and text[start:end] == row.get(text_field), "source span mismatch")
        return (uid, start, end)

    def ordered_spans(rows, uid, text_field):
        need(isinstance(rows, list), "span collection")
        cursor = 0
        text = units[uid]["text"]
        for row in rows:
            _, start, end = span(row, uid, text_field)
            need(start >= cursor and not text[cursor:start].strip(),
                 "overlapping or missing source coverage")
            cursor = end
        need(not text[cursor:].strip(), "incomplete source coverage")

    dependencies = []
    token_count = sentence_count = 0
    for row in parsed:
        uid = row["unit_id"]
        unit = units[uid]
        need(all(row.get(field) == unit[field]
                 for field in ("text", "region", "section_id")), "parsed source identity")
        tokens = row.get("tokens")
        sentences = row.get("sentences")
        ordered_spans(tokens, uid, "text")
        ordered_spans(sentences, uid, "surface_text")
        need([token.get("token_index") for token in tokens] ==
             list(range(len(tokens))), "token index coverage")
        for token in tokens:
            i, head = token["token_index"], token.get("head_index")
            need(type(head) is int and 0 <= head < len(tokens), "unknown dependency head")
            need(all(isinstance(token.get(k), str)
                     for k in ("lemma", "pos", "tag", "dependency")), "token annotation")
            if head != i:
                dependencies.append({"unit_id": uid, "dependent_token_index": i,
                                     "head_token_index": head,
                                     "observed_dependency": token["dependency"],
                                     "semantic_relationship_validated": False})
        token_count += len(tokens)
        sentence_count += len(sentences)
    need(evidence.get("grammatical_relationship_evidence") == dependencies,
         "dependency inventory mismatch")

    if "contextual_dependency_recoveries" in evidence:
        audits = evidence["contextual_dependency_recoveries"]
        need("canonical_source_offsets" in semantic_reading_model and isinstance(audits, list) and bool(audits), "contextual recovery authority")
        parsed_by_id = {row["unit_id"]: row for row in parsed}
        seen = set()
        for audit in audits:
            need(isinstance(audit, Mapping), "contextual recovery mapping")
            uid = audit.get("unit_id")
            ids = audit.get("context_unit_ids")
            need(isinstance(uid, str) and uid in units and uid not in seen and isinstance(ids,list) and len(ids)==3 and all(isinstance(k,str) and k in units for k in ids) and ids[1]==uid, "contextual recovery unit identity")
            seen.add(uid)
            left,center,right = [units[k] for k in ids]
            need(all(u.get("region")=="BODY" and u.get("native_block_type")=="paragraph" and type(u.get("native_block_index")) is int for u in (left,center,right)), "contextual recovery prose")
            need(left["section_id"]==center["section_id"]==right["section_id"] and left["native_block_index"]+1==center["native_block_index"]==right["native_block_index"]-1, "contextual recovery adjacency")
            context = " ".join(u["text"] for u in (left,center,right))
            begin = len(left["text"])+1
            end = begin+len(center["text"])
            need(audit.get("context_sha256")==hashlib.sha256(context.encode("utf-8")).hexdigest() and audit.get("target_start_in_context")==begin and audit.get("target_end_in_context")==end, "contextual recovery source projection")
            need(audit.get("method")=="SAME_SECTION_ADJACENT_PARAGRAPH_MODEL_PROJECTION" and audit.get("semantic_relationship_validated") is False, "contextual recovery boundary")
            projected = audit.get("projected_tokens")
            original = audit.get("isolated_tokens")
            need(projected==parsed_by_id[uid]["tokens"] and isinstance(original,list) and len(original)==len(projected), "contextual recovery token inventory")
            for old,new in zip(original,projected):
                need(isinstance(old,Mapping) and all(old.get(k)==new[k] for k in ("text","start_char","end_char","token_index")), "contextual recovery token identity")

    def collection(name):
        rows = evidence.get(name)
        need(isinstance(rows, list), "invalid collection " + name)
        for row in rows:
            span(row)
        return rows

    def grouped(name):
        groups = evidence.get(name)
        need(isinstance(groups, Mapping), "invalid groups " + name)
        count = 0
        for rows in groups.values():
            need(isinstance(rows, list), "invalid grouped collection " + name)
            for row in rows:
                span(row)
            count += len(rows)
        return count

    candidate_count = grouped("candidate_concept_evidence")
    grouped("cross_context_anchor_observations")
    grouped("named_entity_grammatical_observations")
    expressions = collection("qualified_expression_evidence")
    need(len({span(row) for row in expressions}) == len(expressions),
         "duplicate expression span")
    need(all(row.get("semantic_interpretation_completed") is False
             for row in expressions), "premature expression interpretation")
    named = collection("named_entity_observations")
    need(all(row.get("entity_identity_certified") is False for row in named),
         "premature entity certification")
    titles = evidence.get("named_title_occurrence_observations")
    need(isinstance(titles, list), "invalid title observations")
    for row in titles:
        span(row["title_evidence"])
        for field in ("body_evidence", "entity_evidence"):
            for item in row[field]:
                span(item)
        need(row.get("entity_identity_certified") is False
             and row.get("semantic_subject_certified") is False, "premature title certification")
    content = evidence.get("content_observations")
    need(isinstance(content, Mapping), "content observations")
    for field in ("imperative_sentences", "informative_sentence_observations"):
        need(isinstance(content.get(field), list), "invalid " + field)
        for row in content[field]:
            span(row)
            for item in row.get("objects", []):
                span(item, row["unit_id"])
    informative = content["informative_sentence_observations"]
    need(content.get("informative_sentence_count") == len(informative)
         and content.get("informative_body_unit_count") ==
         len({row["unit_id"] for row in informative})
         and content.get("automatic_article_rejection") is False, "content counters")
    provenance = evidence.get("evidence_provenance")
    need(isinstance(provenance, Mapping), "provenance")
    expected = {"token_count": token_count, "sentence_count": sentence_count,
                "candidate_concept_occurrences": candidate_count,
                "expression_occurrences": len(expressions),
                "named_entity_observations": len(named),
                "grammatical_dependencies": len(dependencies)}
    need(all(provenance.get(k) == v for k, v in expected.items()), "provenance counters")
    if "canonical_source_offsets" in semantic_reading_model:
        need(evidence.get("canonical_offset_evidence") ==
             canonical_offset_projection_v1(title, semantic_reading_model,
                                             canonical["units"], canonical["heading_mappings"]),
             "canonical offset map mismatch")
        need(provenance.get("offset_scope") == "READING_UNIT_LOCAL_AND_CANONICAL_SOURCE"
             and provenance.get("absolute_canonical_offsets_certified") is True,
             "missing canonical offset provenance")
    else:
        need("canonical_offset_evidence" not in evidence
             and provenance.get("offset_scope") == "READING_UNIT_LOCAL"
             and provenance.get("absolute_canonical_offsets_certified") is False,
             "unsupported offset certification")
    handoff = evidence.get("intelligence_handoff")
    need(isinstance(handoff, Mapping)
         and handoff.get("next_stage") == "entity_and_concept_intelligence"
         and all(handoff.get(k) is False for k in (
             "semantic_understanding_completed", "semantic_relationships_validated",
             "semantic_memory_written", "downstream_execution_started")), "handoff responsibility")
    return evidence
