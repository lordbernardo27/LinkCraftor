"""Canonical contextual topic analysis.

    Consolidates qualified linguistic extraction, native
    structure adaptation, concept aggregation and contract
    projection.

    English transformer implementation. No runtime report
    dependency, model download, queue or worker activation.
    """

from collections import Counter, defaultdict
from functools import lru_cache
from threading import RLock
from copy import deepcopy
import math
import re

CONTEXTUAL_TOPIC_READER_VERSION = "contextual_topic_reader_v1"
MODEL_NAME = "en_core_web_trf"
MODEL_VERSION = "3.8.0"
SPACY_VERSION = "3.8.14"

_model_lock = RLock()



def normalize_text(text):
    return " ".join(text.casefold().split())


def is_acronym(token):

    letters = "".join(
        c for c in token.text if c.isalpha()
    )

    return (
        2 <= len(letters) <= 10
        and letters.isupper()
        and token.pos_ not in {
            "PRON", "DET", "AUX", "CCONJ",
            "SCONJ", "PART", "ADP"
        }
    )


def is_noun(token):

    return (
        token.pos_ in {"NOUN", "PROPN"}
        and not token.is_punct
        and not token.is_space
        and (
            not token.is_stop
            or is_acronym(token)
        )
    )


def is_participial_modifier(token):

    return (
        token.tag_ in {"VBN", "VBG"}
        and not token.is_stop
        and not token.is_punct
        and not token.is_space
    )


def is_modifier(token):

    if token.is_punct or token.is_space:
        return False

    if token.is_stop and not is_acronym(token):
        return False

    return (
        is_noun(token)
        or is_acronym(token)
        or token.pos_ in {"ADJ", "NUM"}
        or is_participial_modifier(token)
    )


def candidate_terms(doc):

    unique = {}

    def add(start, end, kind, evidence):

        if start >= end:
            return

        span = doc[start:end]

        if not span:
            return

        if span[0].sent.start != span[-1].sent.start:
            return

        if any(
            token.is_space or token.is_punct
            for token in span
        ):
            return

        if not (
            is_noun(span[-1])
            or is_acronym(span[-1])
        ):
            return

        if len(span) > 1 and not all(
            is_modifier(token)
            for token in span[:-1]
        ):
            return

        if len(span) == 1 and not (
            is_noun(span[0])
            or is_acronym(span[0])
        ):
            return

        # Reject an incomplete numerical compound.
        if span[0].pos_ == "NUM":
            return

        text = span.text

        term = normalize_text(text)

        normalized = normalize_text(
            " ".join(
                token.text if is_acronym(token)
                else (token.lemma_ or token.text)
                for token in span
            )
        )

        item = {
            "term": term,
            "normalized_term": normalized,
            "surface_text": text,
            "kind": kind,
            "linguistic_evidence": evidence,
            "start_char": span.start_char,
            "end_char": span.end_char,
            "token_count": len(span),
            "contains_acronym": any(
                is_acronym(token)
                for token in span
            )
        }

        key = (
            term,
            span.start_char,
            span.end_char
        )

        existing = unique.get(key)

        priority = {
            "LEXICAL_RECOVERY": 1,
            "NESTED_SYNTAX_SUPPORTED": 2,
            "SYNTAX_SUPPORTED": 3,
            "NOUN_TOKEN_SUPPORTED": 3
        }

        if (
            existing is None
            or priority[evidence] >
            priority[
                existing["linguistic_evidence"]
            ]
        ):
            unique[key] = item

    # --------------------------------------------------------
    # A - Individual meaningful nouns and abbreviations
    # --------------------------------------------------------

    for token in doc:

        if is_noun(token) or is_acronym(token):

            add(
                token.i,
                token.i + 1,
                "noun",
                "NOUN_TOKEN_SUPPORTED"
            )

    # --------------------------------------------------------
    # B - Grammatically supported noun phrases
    # --------------------------------------------------------

    for chunk in doc.noun_chunks:

        start = chunk.start
        end = chunk.end

        while start < end and not is_modifier(doc[start]):
            start += 1

        if start >= end:
            continue

        # Retain compact phrases whose internal dependencies
        # do not obviously include a clause or coordination.

        span = doc[start:end]

        clause_dependencies = {
            "ROOT", "conj", "cc", "ccomp",
            "xcomp", "advcl", "relcl", "acl"
        }

        internally_supported = all(
            token.dep_ not in clause_dependencies
            for token in span[:-1]
        )

        if (
            2 <= len(span) <= 8
            and internally_supported
        ):

            add(
                start,
                end,
                "noun_phrase",
                "SYNTAX_SUPPORTED"
            )

        # Recover smaller nested expressions within the chunk.
        # Each occurrence must remain contiguous in the source.

        for right in range(start + 1, end):

            for left in range(
                max(start, right - 4),
                right
            ):

                nested = doc[left:right + 1]

                nested_supported = all(
                    token.dep_ in {
                        "compound", "amod", "nummod",
                        "flat", "fixed", "nmod"
                    }
                    and left <= token.head.i <= right
                    for token in nested[:-1]
                )

                if nested_supported:

                    add(
                        left,
                        right + 1,
                        "nested_noun_phrase",
                        "NESTED_SYNTAX_SUPPORTED"
                    )

    # --------------------------------------------------------
    # C - Dependency-supported compounds and bounded recovery
    # --------------------------------------------------------

    for sentence in doc.sents:

        for right in range(
            sentence.start,
            sentence.end
        ):

            terminal = doc[right]

            if not (
                is_noun(terminal)
                or is_acronym(terminal)
            ):
                continue

            # Inspect every plausible nested starting point,
            # rather than only the longest leftward span.

            for left in range(
                right - 1,
                max(sentence.start - 1, right - 5),
                -1
            ):

                first = doc[left]

                if not is_modifier(first):
                    break

                span = doc[left:right + 1]

                # Structural evidence for a unified phrase.

                supported = all(
                    token.dep_ in {
                        "compound", "amod", "nummod",
                        "flat", "fixed", "nmod"
                    }
                    and left <= token.head.i <= right
                    for token in span[:-1]
                )

                if supported:

                    add(
                        left,
                        right + 1,
                        "compound_phrase",
                        "NESTED_SYNTAX_SUPPORTED"
                    )

                # A weaker recovery hypothesis is useful when
                # participles or noun boundaries are mistagged.
                # Do not promote it to established topic evidence.
                # Limit this fallback to compact expressions.

                elif len(span) <= 3:

                    add(
                        left,
                        right + 1,
                        "recovered_phrase",
                        "LEXICAL_RECOVERY"
                    )

    return sorted(
        unique.values(),
        key=lambda item: (
            item["start_char"],
            item["end_char"],
            item["term"]
        )
    )


def collect_evidence(nlp, extractor, units):

    evidence = defaultdict(list)

    texts = [
        unit["text"] for unit in units
    ]

    for unit, doc in zip(
        units,
        nlp.pipe(
            texts,
            batch_size=8,
            n_process=1
        )
    ):

        for item in extractor(doc):

            # Do not promote unsupported lexical recovery.
            if (
                item["linguistic_evidence"]
                == "LEXICAL_RECOVERY"
            ):
                continue

            key = normalize(
                item["normalized_term"]
            )

            if not key:
                continue

            record = dict(item)

            record.update({
                "unit_id": unit["unit_id"],
                "section_id": unit["section_id"],
                "region": unit["region"]
            })

            evidence[key].append(record)

    return evidence

def rank_topics(evidence):

    ranked = []

    for key, occurrences in evidence.items():

        title = sum(
            item["region"] == "TITLE"
            for item in occurrences
        )

        headings = {
            item["section_id"]
            for item in occurrences
            if item["region"] == "HEADING"
        }

        body = [
            item for item in occurrences
            if item["region"] == "BODY"
        ]

        body_sections = {
            item["section_id"]
            for item in body
        }

        surfaces = Counter(
            item["term"]
            for item in occurrences
        )

        title_surfaces = Counter(
            item["term"]
            for item in occurrences
            if item["region"] == "TITLE"
        )

        display = (
            title_surfaces.most_common(1)[0][0]
            if title_surfaces
            else surfaces.most_common(1)[0][0]
        )

        token_count = max(
            item["token_count"]
            for item in occurrences
        )

        # Frequency is deliberately compressed so that
        # repeated individual words cannot dominate solely
        # because of raw occurrence counts.

        title_score = (
            8.0 if title else 0.0
        )

        heading_score = (
            3.0 * math.log2(1 + len(headings))
        )

        body_frequency_score = (
            2.0 * math.log2(1 + len(body))
        )

        coverage_score = (
            2.0 * math.log2(
                1 + len(body_sections)
            )
        )

        # Specificity is bounded, not an unlimited reward
        # for longer phrases.

        specificity_score = (
            min(3, max(0, token_count - 1))
            * 1.5
        )

        if title or headings or len(body) >= 2:

            score = (
                title_score
                + heading_score
                + body_frequency_score
                + coverage_score
                + specificity_score
            )

        else:

            score = (
                body_frequency_score
                + coverage_score
            )

        ranked.append({
            "term": display,
            "normalized_term": key,
            "score": round(score, 6),
            "title_occurrences": title,
            "heading_coverage": len(headings),
            "body_occurrences": len(body),
            "body_section_coverage":
                len(body_sections),
            "token_count": token_count,
            "score_breakdown": {
                "title": title_score,
                "heading": heading_score,
                "frequency": body_frequency_score,
                "coverage": coverage_score,
                "specificity": specificity_score
            },
            "surface_forms": dict(surfaces),
            "evidence": occurrences
        })

    ranked.sort(
        key=lambda item: (
            -item["score"],
            -item["title_occurrences"],
            -item["body_section_coverage"],
            -item["token_count"],
            item["normalized_term"]
        )
    )

    return ranked


from collections import defaultdict, Counter
import math
import re


def normalize(text):
    return " ".join(text.casefold().split())


def reconcile_evidence(collections):

    records = [
        dict(item)
        for collection in collections
        for occurrences in collection.values()
        for item in occurrences
    ]

    # Exact surface identity connects inconsistent lemmas.
    # Acronym case is retained to avoid merging US with us.

    surface_aliases = defaultdict(set)

    def surface_key(item):
        if item.get("contains_acronym"):
            return "ACRONYM:" + item["surface_text"]

        return "TEXT:" + normalize(item["surface_text"])

    def lemma_key(item):
        prefix = (
            "ACRONYM:"
            if item.get("contains_acronym")
            else "TEXT:"
        )
        return prefix + normalize(item["normalized_term"])

    parent = {}

    def find(key):
        parent.setdefault(key, key)
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    def union(a, b):
        a, b = find(a), find(b)
        if a != b:
            parent[max(a,b)] = min(a,b)

    for item in records:
        surface_aliases[surface_key(item)].add(
            lemma_key(item)
        )

    for surface, aliases in surface_aliases.items():

        aliases = sorted(aliases)

        for alias in aliases:
            find(alias)

        for alias in aliases[1:]:
            union(aliases[0], alias)

    merged = defaultdict(list)
    seen = set()

    for item in records:

        key = find(lemma_key(item))

        occurrence = (
            key,
            item["unit_id"],
            item["start_char"],
            item["end_char"]
        )

        if occurrence in seen:
            continue

        seen.add(occurrence)
        merged[key].append(item)

    output = {}

    for key, occurrences in merged.items():

        canonical = key.split(":",1)[1]

        output[key] = [
            {
                **item,
                "original_normalized_term":
                    item["normalized_term"],
                "normalized_term": canonical,
                "concept_identity": key
            }
            for item in occurrences
        ]

    return output



def token_sequence(text):

    # Internal identity namespaces are not article words.
    text = re.sub(
        r"^(?:TEXT|ACRONYM):",
        "",
        text
    )

    return tuple(
        re.findall(
            r"[^\W_]+",
            normalize(text),
            flags=re.UNICODE
        )
    )


def is_subsequence(short, long):

    a = token_sequence(short)
    b = token_sequence(long)

    if not a or len(a) >= len(b):
        return False

    return any(
        b[i:i+len(a)] == a
        for i in range(len(b)-len(a)+1)
    )


def region_units(topic, region):

    return {
        item["unit_id"]
        for item in topic["evidence"]
        if item["region"] == region
    }


def region_sections(topic, region):

    return {
        item["section_id"]
        for item in topic["evidence"]
        if item["region"] == region
    }


def prioritize_topics(ranked, final=False):

    eligible = []

    for topic in ranked:

        item = dict(topic)

        if final:
            supported = (
                item["body_occurrences"] > 0
                and (
                    item["title_occurrences"] > 0
                    or item["heading_coverage"] > 0
                    or item["body_section_coverage"] >= 2
                )
            )
        else:
            supported = (
                item["title_occurrences"] > 0
                or item["heading_coverage"] >= 2
            )

        if supported:
            eligible.append(item)

    for topic in eligible:

        parent_concepts = []

        for other in eligible:

            if other is topic:
                continue

            if not (
                is_subsequence(topic["term"], other["term"])
                or is_subsequence(
                    topic["normalized_term"],
                    other["normalized_term"]
                )
            ):
                continue

            # A longer expression must itself be
            # supported, rather than merely longer.

            if not (
                other["title_occurrences"]
                or other["heading_coverage"]
            ):
                continue

            if final and not other["body_occurrences"]:
                continue

            parent_concepts.append({
                "term": other["term"],
                "normalized_term": other["normalized_term"],
                "score": other["score"]
            })

        topic["supported_parent_concepts"] = parent_concepts

        # Retain the original score as evidence.
        # Do not erase individual terms from the model.

        topic["selection_status"] = (
            "CONSTITUENT_OF_SUPPORTED_CONCEPT"
            if parent_concepts
            else "INDEPENDENT_TOPIC_CANDIDATE"
        )

    independent = [
        item for item in eligible
        if item["selection_status"]
        == "INDEPENDENT_TOPIC_CANDIDATE"
    ]

    return sorted(
        independent,
        key=lambda item: (
            -item["score"],
            -item["title_occurrences"],
            -item["token_count"],
            item["normalized_term"]
        )
    ), eligible


def describe_topic(ranked, title, final=False):

    independent, eligible = prioritize_topics(
        ranked, final=final
    )

    if not independent:

        return {
            "primary_topic": None,
            "primary_concepts": [],
            "decision": "INSUFFICIENT_EVIDENCE",
            "description_kind": None,
            "confidence_calibrated": False
        }

    leading = independent[0]

    selected = [leading]

    # Identify complementary title concepts.
    # They need compatible significance and shared evidence.

    for other in independent[1:]:

        if len(selected) >= 3:
            break

        if not (
            leading["title_occurrences"]
            and other["title_occurrences"]
        ):
            continue

        if other["score"] < leading["score"] * 0.65:
            continue

        # A generic single-word candidate must not
        # displace an established multiword subject.
        # Permit mixed-granularity grouping only when
        # recurrent heading evidence supports it.
        if (
            leading["token_count"] >= 2
            and other["token_count"] == 1
        ):

            shared_heading_sections = (
                region_sections(leading, "HEADING")
                & region_sections(other, "HEADING")
            )

            if len(shared_heading_sections) < 2:
                continue


        other_tokens = set(
            token_sequence(other["normalized_term"])
        )

        overlap = any(
            set(
                token_sequence(
                    selected_topic["normalized_term"]
                )
            ).intersection(other_tokens)
            for selected_topic in selected
        )

        if overlap:
            continue

        shared_headings = (
            region_sections(leading,"HEADING")
            & region_sections(other,"HEADING")
        )

        shared_body = (
            region_units(leading,"BODY")
            & region_units(other,"BODY")
        )

        if final:

            compatible = (
                bool(shared_body)
                or (
                    len(shared_headings) >= 2
                    and bool(
                        region_sections(leading,"BODY")
                        & region_sections(other,"BODY")
                    )
                )
            )

        else:

            compatible = (
                bool(shared_headings)
                or (
                    leading["token_count"] >= 2
                    and other["token_count"] >= 2
                )
            )

        if compatible:
            selected.append(other)

    concepts = [
        item["term"] for item in selected
    ]

    if len(selected) > 1:

        # Preserve a source-derived article title as
        # the broad description of connected subjects.
        # Do not invent an extracted phrase.

        label = title.strip()

        kind = "SOURCE_TITLE_CONTEXTUAL_DESCRIPTION"

        decision = "COMPLEMENTARY_TOPIC_EVIDENCE"

    else:

        label = leading["term"]

        kind = "EXTRACTED_TOPIC_PHRASE"

        decision = "PROVISIONAL_TOPIC"

    margin = (
        leading["score"] - independent[1]["score"]
        if len(independent) > 1
        else None
    )

    return {
        "primary_topic": label,
        "primary_concepts": concepts,
        "decision": decision,
        "description_kind": kind,
        "score_margin": margin,
        "confidence_calibrated": False,
        "candidate_prioritization": eligible
    }


def corrected_orientation(
    nlp,
    extractor,
    units,
    collect_evidence,
    rank_topics
):

    title = next(
        item["text"] for item in units
        if item["region"] == "TITLE"
    )

    preliminary_units = [
        item for item in units
        if item["region"] != "BODY"
    ]

    body_units = [
        item for item in units
        if item["region"] == "BODY"
    ]

    preliminary_raw = collect_evidence(
        nlp, extractor, preliminary_units
    )

    body_raw = collect_evidence(
        nlp, extractor, body_units
    )

    preliminary_evidence = reconcile_evidence(
        [preliminary_raw]
    )

    final_evidence = reconcile_evidence(
        [preliminary_raw, body_raw]
    )


    preliminary = rank_topics(preliminary_evidence)
    final = rank_topics(final_evidence)

    for collection in (preliminary, final):

        for topic in collection:

            identity = topic["normalized_term"]

            topic["concept_identity"] = identity

            topic["normalized_term"] = (
                identity.split(":", 1)[1]
                if identity.startswith(
                    ("TEXT:", "ACRONYM:")
                )
                else identity
            )

    preliminary_decision = describe_topic(
        preliminary,
        title,
        final=False
    )

    final_decision = describe_topic(
        final,
        title,
        final=True
    )

    previous_topic = preliminary_decision["primary_topic"]
    final_topic = final_decision["primary_topic"]

    # Agreement is not calibrated semantic confidence.

    topic_agreement = (
        previous_topic is not None
        and final_topic is not None
        and normalize(previous_topic)
            == normalize(final_topic)
    )

    return {
        "preliminary_primary_topic": previous_topic,
        "final_primary_topic": final_topic,
        "preliminary_decision": preliminary_decision,
        "final_decision": final_decision,
        "topic_orientation_agreement": topic_agreement,
        "primary_topic_confirmed": False,
        "preliminary_ranked_topics": preliminary[:20],
        "final_ranked_topics": final[:20],
        "candidate_count": len(final),
        "normalized_concept_count": len(final_evidence),
        "raw_concept_count": len(
            set(preliminary_raw) | set(body_raw)
        ),
        "domain_hint": None,
        "domain_classification_status":
            "UNCLASSIFIED_NO_CANONICAL_DOMAIN_TAXONOMY"
    }



def build_native_units(title, model):

    def normalized(text):
        return " ".join(text.casefold().split())

    def heading_block(block):

        kind = str(
            block["block_type"]
        ).casefold()

        return (
            kind in {
                "heading", "title",
                "h1", "h2", "h3",
                "h4", "h5", "h6"
            }
            or kind.startswith("heading_")
        )

    if model["validation"]["valid"] is not True:
        raise ValueError("Invalid native reading model")

    sections = model["sections"]

    blocks = sorted(
        model["blocks"],
        key=lambda block: block["block_index"]
    )

    section_map = {
        item["section_id"]: item
        for item in sections
    }

    if len(section_map) != len(sections):
        raise ValueError("Duplicate native sections")

    if len({
        item["block_id"] for item in blocks
    }) != len(blocks):
        raise ValueError("Duplicate native blocks")

    units = [{
        "unit_id": "TITLE",
        "section_id": "TITLE",
        "region": "TITLE",
        "text": title
    }]

    heading_units = {}
    heading_mappings = []
    blank_blocks = []

    exact_source_mode = "canonical_source_offsets" in model
    heading_identity = (lambda text: text) if exact_source_mode else normalized
    canonical_title = heading_identity(title)

    # First inspect explicitly classified native heading
    # blocks. Their validity does not depend on whether
    # heading_level is represented as an integer.

    for block in blocks:

        section_id = block["section_id"]

        if section_id not in section_map:
            raise ValueError("Unknown native section")

        text = block["text"]

        if not isinstance(text, str):
            raise ValueError("Invalid native block text")

        if not text.strip():

            blank_blocks.append(block["block_id"])
            continue

        if not heading_block(block):
            continue

        section = section_map[section_id]

        section_title = section.get("section_title")

        if heading_identity(text) == canonical_title:

            unit_id = "TITLE"

            basis = "CANONICAL_TITLE"

        else:

            # Heading ownership is local to its section.
            # Identical heading labels in different
            # sections remain distinct.

            key = (
                section_id,
                heading_identity(text)
            )

            if key not in heading_units:

                unit = {
                    "unit_id":
                        "HEADING:" + block["block_id"],
                    "section_id": section_id,
                    "region": "HEADING",
                    "text": text,
                    "native_block_id":
                        block["block_id"],
                    "native_block_index":
                        block["block_index"],
                    "native_heading_level":
                        section.get("heading_level"),
                    "heading_evidence_basis":
                        "NATIVE_HEADING_BLOCK"
                }

                heading_units[key] = unit

                units.append(unit)

            unit_id = heading_units[key]["unit_id"]

            basis = "NATIVE_HEADING_BLOCK"

        heading_mappings.append({
            "block_id": block["block_id"],
            "section_id": section_id,
            "text": text,
            "represented_by_unit_id": unit_id,
            "representation_basis": basis
        })

    # Preserve declared section headings when no native
    # heading block already represents the same heading.
    # Synthetic roots without explicit evidence do not
    # automatically become topic-bearing headings.

    for section in sections:

        sid = section["section_id"]

        text = section.get("section_title")

        if not isinstance(text, str):
            continue

        if not text.strip():
            continue

        key = (sid, heading_identity(text))

        if heading_identity(text) == canonical_title:
            continue

        if key in heading_units:
            continue

        level = section.get("heading_level")

        if (
            isinstance(level, int)
            and not isinstance(level, bool)
            and level > 0
        ):

            unit = {
                "unit_id": "SECTION_HEADING:" + sid,
                "section_id": sid,
                "region": "HEADING",
                "text": text,
                "native_heading_level": level,
                "heading_evidence_basis":
                    "NATIVE_SECTION_METADATA"
            }

            heading_units[key] = unit

            units.append(unit)

    heading_ids = {
        item["block_id"]
        for item in heading_mappings
    }

    blank_ids = set(blank_blocks)

    # Every remaining native block is preserved in its
    # original section and block order.

    for block in blocks:

        block_id = block["block_id"]

        if block_id in heading_ids:
            continue

        if block_id in blank_ids:
            continue

        units.append({
            "unit_id": "BLOCK:" + block_id,
            "section_id": block["section_id"],
            "region": "BODY",
            "text": block["text"],
            "native_block_id": block_id,
            "native_block_type":
                str(block["block_type"]).casefold(),
            "native_block_index":
                block["block_index"]
        })

    return {
        "units": units,
        "heading_mappings": heading_mappings,
        "blank_blocks": blank_blocks
    }



import math
from copy import deepcopy


TOPIC_METHOD = "transformer_contextual_topic_v1"
WEIGHT_SCALE = 1000


def normalized(text):

    return " ".join(text.casefold().split())


def integer_weight(score):

    value = float(score)

    if not math.isfinite(value) or value < 0:
        raise ValueError("Invalid topic ranking score")

    return int(round(value * WEIGHT_SCALE))


def concept_identity(topic):

    return topic.get(
        "concept_identity",
        topic["normalized_term"]
    )


def selected_order(ranked, decision):

    concepts = [
        normalized(term)
        for term in decision["primary_concepts"]
    ]

    order = {
        term: index
        for index, term in enumerate(concepts)
    }

    return sorted(
        ranked,
        key=lambda topic: (
            0 if normalized(topic["term"]) in order else 1,
            order.get(normalized(topic["term"]), 999),
            -topic["score"],
            topic["normalized_term"]
        )
    )


def preliminary_projection(original, corrected):

    result = deepcopy(original)

    decision = corrected["preliminary_decision"]

    ranked = selected_order(
        corrected["preliminary_ranked_topics"],
        decision
    )

    result["primary_topic_hint"] = (
        decision["primary_topic"]
    )

    result["ranked_topic_terms"] = [
        {
            "term": topic["term"],
            "orientation_weight":
                integer_weight(topic["score"]),
            "contextual_score":
                topic["score"],
            "normalized_term":
                topic["normalized_term"],
            "concept_identity":
                concept_identity(topic)
        }
        for topic in ranked[:12]
    ]

    result["primary_concepts"] = list(
        decision["primary_concepts"]
    )

    result["topic_decision"] = decision["decision"]

    result["topic_description_kind"] = (
        decision["description_kind"]
    )

    result["topic_analysis_method"] = TOPIC_METHOD

    result["topic_weight_scale"] = WEIGHT_SCALE

    result["confidence_calibrated"] = False

    result["domain_hint"] = None

    result["topic_evidence"] = deepcopy(
        decision.get("candidate_prioritization", [])
    )

    return result


def final_projection(original, preliminary, corrected):

    result = deepcopy(original)

    decision = corrected["final_decision"]

    previous = preliminary["primary_topic_hint"]

    current = decision["primary_topic"]

    ranked = selected_order(
        corrected["final_ranked_topics"],
        decision
    )

    preliminary_weights = {
        concept_identity(topic):
            integer_weight(topic["score"])
        for topic in corrected[
            "preliminary_decision"
        ].get("candidate_prioritization", [])
    }

    result["preliminary_primary_topic"] = previous

    result["final_primary_topic"] = current

    # The old confirmation field records orientation
    # agreement. It is not a statistical accuracy claim.

    agreement = (
        isinstance(previous, str)
        and bool(previous.strip())
        and isinstance(current, str)
        and bool(current.strip())
        and normalized(previous) == normalized(current)
    )

    result["primary_topic_confirmed"] = agreement

    result["topic_reconciled"] = (
        isinstance(current, str)
        and bool(current.strip())
    )

    result["reconciled_topic_terms"] = [
        {
            "term": topic["term"],

            "preliminary_weight":
                preliminary_weights.get(
                    concept_identity(topic), 0
                ),

            "full_article_frequency":
                int(topic["body_occurrences"]),

            "reconciliation_score":
                integer_weight(topic["score"]),

            "contextual_score":
                topic["score"],

            "normalized_term":
                topic["normalized_term"],

            "concept_identity":
                concept_identity(topic)
        }
        for topic in ranked[:12]
    ]

    result["primary_concepts"] = list(
        decision["primary_concepts"]
    )

    result["topic_decision"] = decision["decision"]

    result["topic_description_kind"] = (
        decision["description_kind"]
    )

    result["topic_orientation_agreement"] = agreement

    result["semantic_accuracy_confirmed"] = False

    result["confidence_calibrated"] = False

    result["topic_analysis_method"] = TOPIC_METHOD

    result["topic_weight_scale"] = WEIGHT_SCALE

    result["domain_hint"] = None

    result["topic_evidence"] = deepcopy(
        decision.get("candidate_prioritization", [])
    )

    return result



class ContextualTopicReaderError(RuntimeError):
    """Raised when contextual topic analysis cannot complete."""


@lru_cache(maxsize=1)
def _load_linguistic_model():

    try:
        import spacy

        if spacy.__version__ != SPACY_VERSION:
            raise ContextualTopicReaderError(
                "Unqualified spaCy version."
            )

        spacy.require_cpu()

        model = spacy.load(MODEL_NAME)

        if (
            model.lang != "en"
            or model.meta.get("version") != MODEL_VERSION
        ):
            raise ContextualTopicReaderError(
                "Unqualified linguistic model identity."
            )

        return model

    except ContextualTopicReaderError:
        raise

    except Exception as exc:
        raise ContextualTopicReaderError(
            "Qualified English linguistic model unavailable."
        ) from exc


def analyze_native_topics_v1(
    *,
    title,
    semantic_reading_model,
    preliminary_contract,
    final_contract
):
    """Analyze native structure and project compatible results."""

    try:

        adapted = build_native_units(
            title,
            semantic_reading_model
        )

        units = adapted["units"]

        with _model_lock:

            nlp = _load_linguistic_model()

            corrected = corrected_orientation(
                nlp,
                candidate_terms,
                units,
                collect_evidence,
                rank_topics
            )

        preliminary = preliminary_projection(
            preliminary_contract,
            corrected
        )

        final = final_projection(
            final_contract,
            preliminary,
            corrected
        )

        return preliminary, final

    except ContextualTopicReaderError:
        raise

    except Exception as exc:

        raise ContextualTopicReaderError(
            "Native contextual topic analysis failed."
        ) from exc



def initialize_topic_contracts_v1(
    *,
    title,
    semantic_reading_model
):
    """Initialize native contracts without legacy topic scoring."""

    from collections.abc import Mapping

    from backend.server.semantic_intelligence.preliminary_domain_topic_orientation_v1 import (
        PreliminaryDomainTopicOrientationError,
    )

    from backend.server.semantic_intelligence.final_domain_topic_reconciliation_v1 import (
        FinalDomainTopicReconciliationError,
    )

    if not isinstance(title, str) or not title.strip():

        raise PreliminaryDomainTopicOrientationError(
            "A non-empty canonical title is required."
        )

    if not isinstance(semantic_reading_model, Mapping):

        raise FinalDomainTopicReconciliationError(
            "A semantic reading model is required."
        )

    validation = semantic_reading_model.get("validation")

    if (
        not isinstance(validation, Mapping)
        or validation.get("valid") is not True
    ):

        raise FinalDomainTopicReconciliationError(
            "The semantic reading model must be valid."
        )

    sections = semantic_reading_model.get("sections")

    if not isinstance(sections, (list, tuple)):

        raise PreliminaryDomainTopicOrientationError(
            "Canonical sections are required."
        )

    headings = [
        section["section_title"].strip()

        for section in sections

        if isinstance(section, Mapping)
        and isinstance(section.get("section_title"), str)
        and section["section_title"].strip()
    ]

    if not headings:

        raise PreliminaryDomainTopicOrientationError(
            "Canonical headings are required."
        )

    blocks = semantic_reading_model.get("blocks")

    if (
        not isinstance(blocks, (list, tuple))
        or not any(
            isinstance(block, Mapping)
            and isinstance(block.get("text"), str)
            and block["text"].strip()

            for block in blocks
        )
    ):

        raise FinalDomainTopicReconciliationError(
            "Non-empty canonical article text is required."
        )

    flags = {
        "entity_concept_intelligence_performed": False,
        "topic_intent_intelligence_performed": False,
        "reasoning_performed": False,
        "ontology_alignment_performed": False,
        "learning_performed": False,
        "memory_written": False
    }

    preliminary = {
        "schema_version":
            "preliminary_domain_topic_orientation_result_v1",

        "orientation_version":
            "preliminary_domain_topic_orientation_v1",

        "status":
            "PRELIMINARY_ORIENTATION_COMPLETE",

        "orientation_scope":
            "title_and_canonical_headings_only",

        "title":
            title.strip(),

        "canonical_heading_count":
            len(headings),

        "canonical_headings":
            headings,

        "primary_topic_hint": None,

        "ranked_topic_terms": [],

        "domain_hint": None,

        "domain_classification_status":
            "DEFERRED_TO_DEEPER_SEMANTIC_INTELLIGENCE",

        **flags
    }

    final = {
        "schema_version":
            "final_domain_topic_reconciliation_result_v1",

        "reconciliation_version":
            "final_domain_topic_reconciliation_v1",

        "status":
            "FINAL_ORIENTATION_RECONCILED",

        "evidence_scope":
            "preliminary_orientation_plus_full_hierarchical_article",

        "preliminary_primary_topic": None,

        "final_primary_topic": None,

        "primary_topic_confirmed": False,

        "topic_reconciled": False,

        "reconciled_topic_terms": [],

        "domain_hint": None,

        "domain_reconciliation_status":
            "UNCLASSIFIED_NO_CANONICAL_DOMAIN_TAXONOMY",

        **flags
    }

    return preliminary, final

