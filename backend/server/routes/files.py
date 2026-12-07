# backend/server/routes/files.py
from __future__ import annotations

import io
import os
import threading
import json
import uuid
import re
import html
import traceback
from backend.server.stores.rebuild_governance import queue_rebuild_event
from backend.server.pipelines.connect_domain.linking_target_pipeline.active_target_set import (
    active_target_set_path as canonical_active_target_set_path,
    build_active_target_set as build_canonical_active_target_set,
    load_active_target_set as load_canonical_active_target_set,
    load_optional_source_payload,
    save_active_target_set as save_canonical_active_target_set,
)
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

from fastapi import APIRouter, UploadFile, File, HTTPException, Query, Body
from fastapi.responses import FileResponse

import mammoth

# Strict DOCX style-based H1 extraction (no fallbacks)
try:
    from docx import Document as DocxDocument  # python-docx
except Exception:
    DocxDocument = None


router = APIRouter(prefix="/api/files", tags=["files"])
legacy_router = APIRouter(prefix="/api", tags=["legacy"])

ALLOWED_EXT = {".docx", ".txt", ".md", ".markdown", ".html", ".htm"}

BASE_DIR = Path(__file__).resolve().parents[1]  # backend/server
DATA_DIR = BASE_DIR / "data"
DOCS_DIR = DATA_DIR / "docs"

TEXT_LIMIT = 200_000

# Workspace-level files that must never be deleted by clear_session's
# uploaded-file sweep. Uploaded documents are stored as "{doc_id}__{name}".
_WS_PROTECTED_FILES = {"index.json", "work_index.json"}


def _utc_now_iso() -> str:
    """Timezone-aware UTC timestamp, formatted with a trailing 'Z'.

    Replaces deprecated datetime.utcnow() (removed-path in Python 3.12+).
    """
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _utc_from_timestamp_iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat().replace("+00:00", "Z")


# -------------------------
# STRICT H1 extraction helpers (NO FALLBACKS)
# -------------------------
_H1_TAG_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.IGNORECASE | re.DOTALL)
_TAG_STRIP_RE = re.compile(r"<[^>]+>")
_WS_SAFE_RE = re.compile(r"[^a-z0-9_]+", re.IGNORECASE)


def _strip_tags_basic(s: str) -> str:
    s = _TAG_STRIP_RE.sub(" ", s or "")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _quality_gate_h1(h: str) -> Tuple[bool, str]:
    t = (h or "").strip()
    if len(t) < 4:
        return False, "too_short"
    if len(t) > 140:
        return False, "too_long"

    letters_digits = sum(ch.isalnum() for ch in t)
    if letters_digits < max(3, int(len(t) * 0.35)):
        return False, "too_symbolic"

    low = t.lower()
    generic = {
        "introduction",
        "overview",
        "table of contents",
        "contents",
        "home",
        "welcome",
        "summary",
        "conclusion",
    }
    if low in generic:
        return False, "generic_heading"

    return True, ""


def _strict_h1_from_docx_file(stored_path: str) -> Tuple[str, str, str]:
    """
    Read DOCX title/H1 information without ever modifying the source file.

    Priority:
    1. Genuine Title / Heading 1 paragraph.
    2. First suitable non-empty paragraph before the first lower-level
       heading (Heading 2-6), using the existing H1 quality gate.

    This function is intentionally read-only.
    """
    if not stored_path:
        return "", "", "docx_missing_path"

    if DocxDocument is None:
        return "", "", "docx_reader_unavailable"

    try:
        doc = DocxDocument(stored_path)
    except Exception as e:
        return "", "", f"docx_read_failed:{str(e)[:120]}"

    paras = getattr(doc, "paragraphs", []) or []

    # First preference: a genuine structural Title / Heading 1.
    for p in paras:
        txt = (getattr(p, "text", "") or "").strip()

        if not txt:
            continue

        try:
            style_name = (p.style.name or "").strip()
        except Exception:
            style_name = ""

        if style_name in ("Heading 1", "Title"):
            ok, reason = _quality_gate_h1(txt)

            if not ok:
                return "", "", f"failed_quality_gate:{reason}"

            return txt, f"docx:{style_name}", ""

    # Fallback: infer a title from the first suitable paragraph
    # before the first lower-level heading. This preserves the
    # useful behavior of the former in-place normalizer without
    # changing or saving the uploaded DOCX.
    first_lower_heading_idx = None

    for i, p in enumerate(paras):
        try:
            style_name = (p.style.name or "").strip()
        except Exception:
            style_name = ""

        if style_name in (
            "Heading 2",
            "Heading 3",
            "Heading 4",
            "Heading 5",
            "Heading 6",
        ):
            first_lower_heading_idx = i
            break

    search_upto = (
        first_lower_heading_idx
        if first_lower_heading_idx is not None
        else len(paras)
    )

    for i in range(search_upto):
        p = paras[i]
        txt = (getattr(p, "text", "") or "").strip()

        if not txt:
            continue

        ok, reason = _quality_gate_h1(txt)

        if not ok:
            return "", "", f"failed_quality_gate:{reason}"

        return txt, "docx:inferred_first_paragraph", ""

    return "", "", "no_strict_h1_found"


def _strict_h1_from_html(preview_html: str) -> Tuple[str, str, str]:
    html_in = preview_html or ""
    m = _H1_TAG_RE.search(html_in)
    if not m:
        return "", "", "no_strict_h1_found"

    cand = _strip_tags_basic(m.group(1) or "")
    ok, reason = _quality_gate_h1(cand)
    if not ok:
        return "", "", f"failed_quality_gate:{reason}"
    return cand, "html:h1", ""


def _strict_h1_from_md(preview_text: str) -> Tuple[str, str, str]:
    txt = preview_text or ""
    for line in txt.splitlines():
        line = (line or "").strip()
        if line.startswith("# "):
            cand = line[2:].strip()
            ok, reason = _quality_gate_h1(cand)
            if not ok:
                return "", "", f"failed_quality_gate:{reason}"
            return cand, "md:#", ""
    return "", "", "no_strict_h1_found"


def _derive_h1_for_index(
    *,
    ext: str,
    preview_html: str,
    preview_text: str,
    stored_path: str | None = None,
) -> Tuple[str, str, str]:
    e = (ext or "").lower().strip()

    if e == ".docx":
        return _strict_h1_from_docx_file(stored_path or "")

    if e in (".html", ".htm"):
        return _strict_h1_from_html(preview_html or "")

    if e in (".md", ".markdown"):
        # FIX: when markdown2 is installed, preview_text is tag-stripped HTML
        # (no "# " lines survive), so the raw-markdown scan never matched and
        # md H1s were silently lost. Try the raw-md scan first (covers the
        # markdown2-missing fallback path), then the rendered <h1>.
        h1, src, err = _strict_h1_from_md(preview_text or "")
        if h1:
            return h1, src, err
        h1, src, err = _strict_h1_from_html(preview_html or "")
        if h1:
            return h1, "md:rendered_h1", err
        return "", "", "no_strict_h1_found"

    if e == ".txt":
        return "", "", "txt_no_structural_h1"

    return "", "", "no_strict_h1_found"


# -------------------------
# Workspace helpers (WS-only)
# -------------------------
def _ws(workspace_id: str) -> str:
    raw = str(workspace_id or "").strip().lower()

    if not raw:
        raise ValueError("workspace_id is required.")

    # Collapse accidental duplicate canonical prefix first.
    while raw.startswith("ws_ws_"):
        raw = raw[3:]

    # Remove one canonical prefix before sanitizing the identifier body.
    if raw.startswith("ws_"):
        raw = raw[3:]

    s = raw.replace(".", "_").replace("-", "_").replace(" ", "_")
    s = _WS_SAFE_RE.sub("_", s)
    s = re.sub(r"_+", "_", s).strip("_")

    if not s:
        raise ValueError("workspace_id is invalid.")

    return f"ws_{s}"[:80]


def _ws_dir(workspace_id: str) -> Path:
    return DOCS_DIR / _ws(workspace_id)


def _index_path(workspace_id: str) -> Path:
    return _ws_dir(workspace_id) / "index.json"


_INDEX_LOCKS_GUARD = threading.Lock()
_INDEX_LOCKS: Dict[str, threading.RLock] = {}


def _index_lock(path: Path) -> threading.RLock:
    key = str(path.resolve())

    with _INDEX_LOCKS_GUARD:
        lock = _INDEX_LOCKS.get(key)

        if lock is None:
            lock = threading.RLock()
            _INDEX_LOCKS[key] = lock

        return lock


def _safe_read_index(path: Path) -> List[Dict[str, Any]]:
    """
    Tolerant reader for read-only compatibility surfaces.

    Mutation paths MUST use _strict_read_index_for_update() so a malformed
    existing registry can never be silently interpreted as an empty registry.
    """
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return [x for x in data if isinstance(x, dict)] if isinstance(data, list) else []
    except Exception:
        return []


def _require_safe_upload_storage_path_v1(
    path, *, directory=False, allow_missing=False
):
    import stat

    path = Path(path).absolute()

    if ".." in path.parts:
        raise RuntimeError("Upload storage traversal prohibited.")

    for component in (*reversed(path.parents), path):

        try:
            info = component.lstat()

        except FileNotFoundError:
            if allow_missing:
                continue
            raise RuntimeError("Required storage path missing.") from None

        except OSError as exc:
            raise RuntimeError("Storage path inaccessible.") from exc

        if (
            stat.S_ISLNK(info.st_mode)
            or getattr(info, "st_file_attributes", 0) & 0x400
        ):
            raise RuntimeError("Upload storage redirection prohibited.")

        if component != path or directory:
            if not stat.S_ISDIR(info.st_mode):
                raise RuntimeError("Invalid storage directory.")
        elif not stat.S_ISREG(info.st_mode):
            raise RuntimeError("Invalid storage file.")

    return path


def _validate_upload_index_records_v1(items):

    if not isinstance(items, list):
        raise RuntimeError("Invalid upload registry container.")

    ids = set()
    names = set()

    for record in items:

        if not isinstance(record, dict):
            raise RuntimeError("Invalid upload registry record.")

        doc = record.get("doc_id")
        name = record.get("stored_name")

        if (
            not isinstance(doc, str)
            or not doc
            or doc != doc.strip()
            or any(c in doc for c in '/\\:<>|"*?')
            or any(ord(c) < 32 for c in doc)
        ):
            raise RuntimeError("Invalid document identity.")

        if (
            not isinstance(name, str)
            or not name
            or name != name.strip()
            or name.endswith(".")
            or any(c in name for c in '/\\:<>|"*?')
            or any(ord(c) < 32 for c in name)
            or Path(name).name != name
            or not name.startswith(doc + "__")
            or len(name) <= len(doc) + 2
        ):
            raise RuntimeError("Invalid stored-file identity.")

        if doc.casefold() in ids:
            raise RuntimeError("Duplicate document identity.")

        if name.casefold() in names:
            raise RuntimeError("Shared stored-file identity.")

        ids.add(doc.casefold())
        names.add(name.casefold())

    return items


def _decode_upload_index_v1(raw):

    def pairs_hook(pairs):
        result = {}

        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key.")
            result[key] = value

        return result

    def reject_constant(value):
        raise ValueError("Invalid JSON constant.")

    try:
        items = json.loads(
            raw,
            object_pairs_hook=pairs_hook,
            parse_constant=reject_constant,
        )

        json.dumps(items, allow_nan=False)

    except (ValueError, TypeError) as exc:
        raise RuntimeError("Invalid upload registry JSON.") from exc

    return _validate_upload_index_records_v1(items)


def _strict_read_index_for_update(path: Path) -> List[Dict[str, Any]]:

    path = _require_safe_upload_storage_path_v1(
        path, allow_missing=True
    )

    try:
        raw = path.read_text(encoding="utf-8")

    except FileNotFoundError:
        if path.exists() or path.is_symlink():
            raise RuntimeError("Registry inaccessible.")
        return []

    except (OSError, UnicodeError) as exc:
        raise RuntimeError("Registry unreadable.") from exc

    return _decode_upload_index_v1(raw)


def _safe_write_index(path: Path, items: List[Dict[str, Any]]) -> None:
    import tempfile

    path = _require_safe_upload_storage_path_v1(
        path, allow_missing=True
    )

    _strict_read_index_for_update(path)
    _validate_upload_index_records_v1(items)

    try:
        encoded = json.dumps(
            items,
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        ).encode("utf-8")

    except (ValueError, TypeError) as exc:
        raise RuntimeError("Registry serialization failed.") from exc

    if _decode_upload_index_v1(encoded.decode("utf-8")) != items:
        raise RuntimeError("Registry serialization mismatch.")

    path.parent.mkdir(parents=True, exist_ok=True)

    _require_safe_upload_storage_path_v1(
        path.parent, directory=True
    )

    fd, name = tempfile.mkstemp(
        prefix=".upload_index_",
        suffix=".tmp",
        dir=path.parent,
    )

    temporary = Path(name)

    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())

        if temporary.read_bytes() != encoded:
            raise RuntimeError("Registry staging mismatch.")

        _require_safe_upload_storage_path_v1(
            path, allow_missing=True
        )

        os.replace(temporary, path)

        _require_safe_upload_storage_path_v1(path)

        if path.read_bytes() != encoded:
            raise RuntimeError("Registry readback mismatch.")

        if _strict_read_index_for_update(path) != items:
            raise RuntimeError("Registry commit unverified.")

    finally:
        temporary.unlink(missing_ok=True)


_WINDOWS_RESERVED_FILENAMES = {
    "con",
    "prn",
    "aux",
    "nul",
    *(f"com{i}" for i in range(1, 10)),
    *(f"lpt{i}" for i in range(1, 10)),
}


def _safe_upload_filename(filename: str) -> str:
    raw = str(filename or "").strip()

    if not raw:
        raise ValueError("Uploaded file must have a filename.")

    # Browsers/clients may supply either POSIX or Windows-style paths.
    basename = raw.replace("\\", "/").rsplit("/", 1)[-1].strip()

    if not basename or basename in {".", ".."}:
        raise ValueError("Uploaded filename is invalid.")

    # Remove control characters and characters forbidden by Windows.
    basename = re.sub(r"[\x00-\x1f<>:\"/\\|?*]", "_", basename)

    # Windows does not permit trailing spaces or periods.
    basename = basename.rstrip(" .")

    basename = re.sub(r"_+", "_", basename)

    if not basename:
        raise ValueError("Uploaded filename is invalid.")

    stem = Path(basename).stem.casefold()

    if stem in _WINDOWS_RESERVED_FILENAMES:
        basename = f"_{basename}"

    # Keep room for the document-id prefix in the stored filename.
    if len(basename) > 180:
        suffix = Path(basename).suffix
        stem_text = Path(basename).stem

        suffix_limit = min(len(suffix), 20)
        suffix = suffix[:suffix_limit]

        remaining = max(1, 180 - len(suffix))
        basename = stem_text[:remaining] + suffix

    return basename


def _guess_ext(filename: str) -> str:
    safe_name = _safe_upload_filename(filename)
    return (Path(safe_name).suffix or "").lower()


def _strip_tags(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = re.sub(r"\s+", " ", s).strip()
    return s


# -------------------------
# Work Folder index (backend ledger)
# -------------------------
def _work_index_path(workspace_id: str) -> Path:
    return _ws_dir(workspace_id) / "work_index.json"


def _safe_read_work_index(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return [x for x in data if isinstance(x, dict)] if isinstance(data, list) else []
    except Exception:
        return []


def _safe_write_work_index(path: Path, items: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def _work_append(workspace_id: str, entry: Dict[str, Any]) -> None:
    p = _work_index_path(workspace_id)
    items = _safe_read_work_index(p)
    items.append(entry)
    _safe_write_work_index(p, items)


# -------------------------
# Save snapshots
# -------------------------
def _snapshot_dir(workspace_id: str) -> Path:
    p = _ws_dir(workspace_id) / "snapshots"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _safe_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content or "", encoding="utf-8")
    os.replace(tmp, path)


# -------------------------
# Preview helpers
# -------------------------
def _html_escape(s: str) -> str:
    return html.escape(s or "", quote=False)


def _decode_text_bytes(raw: bytes) -> str:
    try:
        s = raw.decode("utf-8")
    except Exception:
        try:
            s = raw.decode("utf-8", errors="ignore")
        except Exception:
            s = raw.decode(errors="ignore")
    return (s or "").lstrip("\ufeff")


def _extract_preview_from_bytes(filename: str, ext: str, raw: bytes) -> Dict[str, Any]:
    ext = (ext or "").lower().strip()

    text: str = ""
    html_out: str = ""
    is_html: bool = False
    truncated: bool = False

    if ext == ".txt":
        text = _decode_text_bytes(raw)
        html_out = "<pre>" + _html_escape(text) + "</pre>"
        is_html = False

    elif ext in (".md", ".markdown"):
        md = _decode_text_bytes(raw)
        try:
            import markdown2
            html_out = markdown2.markdown(md)
            text = _strip_tags(html_out)
            is_html = True
        except Exception:
            text = md
            html_out = "<pre>" + _html_escape(md) + "</pre>"
            is_html = False

    elif ext in (".html", ".htm"):
        html_raw = _decode_text_bytes(raw)
        html_out = html_raw
        text = _strip_tags(html_raw)
        is_html = True

    elif ext == ".docx":
        html_out = ""
        text = ""
        is_html = False

        try:
            with io.BytesIO(raw) as buff:
                result = mammoth.convert_to_html(buff)
                html_out = result.value or ""
            text = _strip_tags(html_out)
            is_html = True
        except Exception:
            try:
                text = raw.decode("utf-8", errors="ignore").strip()
            except Exception:
                text = ""
            html_out = "<pre>" + _html_escape(text) + "</pre>" if text else ""
            is_html = False

    else:
        try:
            text = _decode_text_bytes(raw)
            html_out = "<pre>" + _html_escape(text) + "</pre>"
            is_html = False
        except Exception:
            text = ""
            html_out = ""
            is_html = False

    if len(text) > TEXT_LIMIT:
        text = text[:TEXT_LIMIT]
        truncated = True

    return {
        "filename": Path(filename).name,
        "ext": ext,
        "text": text,
        "html": html_out,
        "is_html": bool(is_html),
        "truncated": bool(truncated),
    }


def _require_upload_workspace_storage_v1(
    workspace_id, *, allow_missing=False
):
    root = Path(DOCS_DIR).absolute()
    workspace = Path(_ws_dir(workspace_id)).absolute()

    if workspace.parent != root:
        raise RuntimeError("Upload workspace boundary mismatch.")

    _require_safe_upload_storage_path_v1(
        root,
        directory=True,
        allow_missing=allow_missing,
    )

    return _require_safe_upload_storage_path_v1(
        workspace,
        directory=True,
        allow_missing=allow_missing,
    )


def _verify_persisted_upload_bytes_v1(path, raw):
    import hashlib

    path = _require_safe_upload_storage_path_v1(path)

    if path.stat().st_size != len(raw):
        raise RuntimeError("Persisted original byte count mismatch.")

    digest = hashlib.sha256()

    with path.open("rb") as handle:
        for chunk in iter(
            lambda: handle.read(1024 * 1024), b""
        ):
            digest.update(chunk)

    if digest.digest() != hashlib.sha256(raw).digest():
        raise RuntimeError("Persisted original content mismatch.")


def _store_and_index(
    workspace_id: str,
    file: UploadFile,
    raw: bytes,
    *,
    preview_html: str,
    preview_text: str,
    reserved_identity=None,
) -> Dict[str, Any]:

    from backend.server.pipelines.upload_document.uploaded_document_to_uduc_pipeline.upload_intake import (
        _record_committed_upload_receipt
    )

    safe_name = _safe_upload_filename(file.filename)
    ext = _guess_ext(safe_name)

    ws_dir = _require_upload_workspace_storage_v1(
        workspace_id, allow_missing=True
    )

    if reserved_identity is None:
        doc_id = uuid.uuid4().hex
        stored_name = f"{doc_id}__{safe_name}"

    else:
        from backend.server.pipelines.upload_document.preallocated_upload_identity import (
            PreallocatedUploadIdentity,
            validate_preallocated_upload_identity,
        )

        if not isinstance(
            reserved_identity, PreallocatedUploadIdentity
        ):
            raise ValueError("Reserved upload identity has an invalid type.")

        validated = validate_preallocated_upload_identity(
            document_id=reserved_identity.document_id,
            stored_name=reserved_identity.stored_name,
            safe_filename=safe_name,
        )

        doc_id = validated.document_id
        stored_name = validated.stored_name

    _validate_upload_index_records_v1([{
        "doc_id": doc_id,
        "stored_name": stored_name,
    }])

    ws_dir.mkdir(parents=True, exist_ok=True)
    _require_upload_workspace_storage_v1(workspace_id)

    stored_path = ws_dir / stored_name
    idx_path = _index_path(workspace_id)

    _require_safe_upload_storage_path_v1(
        idx_path, allow_missing=True
    )

    with _index_lock(idx_path):

        _require_upload_workspace_storage_v1(workspace_id)

        items = _strict_read_index_for_update(idx_path)
        baseline = list(items)

        _validate_upload_index_records_v1([
            *items,
            {
                "doc_id": doc_id,
                "stored_name": stored_name,
            },
        ])

        _require_safe_upload_storage_path_v1(
            stored_path, allow_missing=True
        )

        source_created = False

        try:

            with stored_path.open("xb") as handle:
                source_created = True
                handle.write(raw)
                handle.flush()
                os.fsync(handle.fileno())

            h1, h1_source, h1_error = _derive_h1_for_index(
                ext=ext,
                preview_html=preview_html or "",
                preview_text=preview_text or "",
                stored_path=str(stored_path),
            )

            _verify_persisted_upload_bytes_v1(stored_path, raw)

            meta = {
                "doc_id": doc_id,
                "filename": safe_name,
                "ext": ext,
                "bytes": len(raw),
                "original_bytes": len(raw),
                "content_type": file.content_type or "",
                "uploaded_at": _utc_now_iso(),
                "stored_name": stored_name,
                "h1": h1,
                "h1_source": h1_source,
                "h1_error": h1_error,
            }

            items.append(meta)

            _safe_write_index(idx_path, items)

            if _strict_read_index_for_update(idx_path) != items:
                raise RuntimeError("Upload index commit unverified.")

            _verify_persisted_upload_bytes_v1(stored_path, raw)

        except Exception:

            if source_created:

                try:
                    persisted = _strict_read_index_for_update(idx_path)

                except Exception as exc:
                    raise RuntimeError(
                        "Upload commit state uncertain; original retained."
                    ) from exc

                referenced = any(
                    item["doc_id"].casefold() == doc_id.casefold()
                    or item["stored_name"].casefold()
                    == stored_name.casefold()
                    for item in persisted
                )

                if referenced or persisted != baseline:
                    raise RuntimeError(
                        "Registry commit evidence exists or changed; "
                        "original retained for reconciliation."
                    )

                _require_upload_workspace_storage_v1(workspace_id)

                _require_safe_upload_storage_path_v1(
                    stored_path, allow_missing=True
                )

                stored_path.unlink(missing_ok=True)

            raise

        _record_committed_upload_receipt(
            workspace_id, doc_id, stored_name
        )

    return meta


def _update_index_h1(workspace_id: str, doc_id: str, *, ext: str, html_in: str, text_in: str) -> Dict[str, Any] | None:

    idxp = _index_path(workspace_id)

    with _index_lock(idxp):

        items = _strict_read_index_for_update(idxp)

        matches = [
            rec for rec in items
            if rec.get("doc_id") == doc_id
        ]

        if not matches:
            return None

        if len(matches) != 1:
            raise HTTPException(
                status_code=409,
                detail="ambiguous_original_identity",
            )

        rec = matches[0]

        stored_path = _resolve_indexed_original_file_v1(
            workspace_id=workspace_id,
            document_id=doc_id,
            record=rec,
            index_records=items,
        )

        h1, h1_source, h1_error = _derive_h1_for_index(
            ext=ext,
            preview_html=html_in or "",
            preview_text=text_in or "",
            stored_path=str(stored_path),
        )

        rec["h1"] = h1
        rec["h1_source"] = h1_source
        rec["h1_error"] = h1_error
        rec["h1_updated_at"] = _utc_now_iso()

        _safe_write_index(idxp, items)

        return rec

def _rollback_committed_upload(
    workspace_id: str,
    doc_id: str,
    *,
    expected_stored_name: str,
) -> None:

    from backend.server.pipelines.upload_document.uploaded_document_to_uduc_pipeline.upload_intake import (
        _require_upload_rollback_authorization_v1
    )

    _validate_upload_index_records_v1([{
        "doc_id": doc_id,
        "stored_name": expected_stored_name,
    }])

    _require_upload_rollback_authorization_v1(
        workspace_id, doc_id, expected_stored_name
    )

    ws_dir = _require_upload_workspace_storage_v1(
        workspace_id, allow_missing=True
    )

    idx_path = _index_path(workspace_id)
    stored_path = ws_dir / expected_stored_name

    _require_safe_upload_storage_path_v1(
        idx_path, allow_missing=True
    )

    with _index_lock(idx_path):

        _require_upload_workspace_storage_v1(
            workspace_id, allow_missing=True
        )

        items = _strict_read_index_for_update(idx_path)

        matches = [
            item for item in items
            if item["doc_id"] == doc_id
        ]

        _require_safe_upload_storage_path_v1(
            stored_path, allow_missing=True
        )

        if not matches:

            if stored_path.exists():
                raise RuntimeError(
                    "Unregistered original retained; "
                    "rollback identity cannot be verified."
                )

            return

        if len(matches) != 1:
            raise RuntimeError("Ambiguous rollback identity.")

        if matches[0]["stored_name"] != expected_stored_name:
            raise RuntimeError("Rollback filename mismatch.")

        remaining = [
            item for item in items
            if item["doc_id"] != doc_id
        ]

        try:
            _safe_write_index(idx_path, remaining)

            if _strict_read_index_for_update(idx_path) != remaining:
                raise RuntimeError("Rollback index commit unverified.")

        except Exception as commit_exc:

            try:
                persisted = _strict_read_index_for_update(idx_path)

                if persisted == remaining:

                    _safe_write_index(idx_path, items)

                    if _strict_read_index_for_update(idx_path) != items:
                        raise RuntimeError(
                            "Registry restoration unverified."
                        )

                elif persisted != items:
                    raise RuntimeError("Rollback registry state uncertain.")

            except Exception as recovery_exc:

                raise RuntimeError(
                    "Rollback index state uncertain; original retained."
                ) from recovery_exc

            raise RuntimeError(
                "Rollback index update failed; original retained."
            ) from commit_exc

        try:
            _require_upload_workspace_storage_v1(workspace_id)

            _require_safe_upload_storage_path_v1(
                stored_path, allow_missing=True
            )

            stored_path.unlink(missing_ok=True)

        except Exception as deletion_exc:

            try:
                _safe_write_index(idx_path, items)

                if _strict_read_index_for_update(idx_path) != items:
                    raise RuntimeError(
                        "Registry restoration unverified."
                    )

            except Exception as restore_exc:
                raise RuntimeError(
                    "Original deletion failed and registry "
                    "restoration could not be confirmed."
                ) from restore_exc

            raise RuntimeError(
                "Original deletion failed; registry restored."
            ) from deletion_exc


# NOTE: The former _docs_index_path/_append_to_docs_index helpers were removed.
# They pointed at the exact same index.json as _index_path/_store_and_index and
# would have produced duplicate entries if ever called.


# -------------------------
# Active target set helpers (merge-safe)
# -------------------------
def _active_target_set_path(workspace_id: str) -> Path:
    """Compatibility wrapper around the canonical repository path."""
    return canonical_active_target_set_path(
        _ws(workspace_id)
    )


def _default_active_target_set(workspace_id: str) -> Dict[str, Any]:
    """Return an unsaved canonical empty Active Target Set payload."""
    ws_norm = _ws(workspace_id)

    result = build_canonical_active_target_set(
        workspace_id=ws_norm,
    )

    return result.to_dict(
        generated_at=_utc_now_iso()
    )


def _load_active_target_set(workspace_id: str) -> Dict[str, Any]:
    """Load the complete canonical Active Target Set."""
    ws_norm = _ws(workspace_id)
    fp = canonical_active_target_set_path(
        ws_norm
    )

    if not fp.exists():
        return _default_active_target_set(
            ws_norm
        )

    return load_canonical_active_target_set(
        ws_norm
    )


def _write_active_target_set(
    workspace_id: str,
    obj: Dict[str, Any],
) -> Dict[str, Any]:
    """Block obsolete membership-only persistence."""
    raise RuntimeError(
        "Direct Active Target Set writes are forbidden. "
        "Build from source target pools and persist through "
        "save_canonical_active_target_set()."
    )


def _merge_active_target_set(
    workspace_id: str,
    *,
    add_document_ids: List[str] | None = None,
    add_draft_ids: List[str] | None = None,
    add_imported_urls: List[str] | None = None,
    add_live_domain_urls: List[str] | None = None,
    add_upload_ids: List[str] | None = None,
) -> Dict[str, Any]:
    """Block obsolete membership-array mutation."""
    raise RuntimeError(
        "Membership-array Active Target Set merging is forbidden. "
        "Rebuild the canonical set from source target pools."
    )


# -------------------------
# API
# -------------------------

@router.post("/upload")
async def upload_file(
    workspace_id: str = Query(..., min_length=1),
    file: UploadFile = File(...),
):
    """
    Canonical Upload Document API entry point.

    The HTTP route performs no Pipeline 2 implementation directly.
    It delegates the upload-intake workflow to the canonical
    Ingestion and Unified Content Pipeline.
    """

    from backend.server.pipelines.upload_document import (
        run_upload_document,
    )
    from backend.server.pipelines.upload_document.uploaded_document_to_uduc_pipeline import (
        UploadIntakeDependencies,
    )

    dependencies = UploadIntakeDependencies(
        guess_extension=_guess_ext,
        normalize_workspace_id=_ws,
        extract_preview=_extract_preview_from_bytes,
        store_and_index=_store_and_index,
        rollback_committed_upload=_rollback_committed_upload,
        workspace_directory=_ws_dir,
        allowed_extensions=ALLOWED_EXT,
    )

    try:
        # Protected admission remains disabled until integration
        # regression and an explicit production activation decision.
        import os

        protected_enabled = (
            os.environ.get("LINKCRAFTOR_PROTECTED_UPLOAD_V1")
            == "enabled-after-certification"
        )

        if protected_enabled:
            from pathlib import Path

            from backend.server.pipelines.upload_document.pre_storage_content_preparation import (
                MAX_PREPARATION_BYTES,
                prepare_upload_content_before_commit,
            )
            from backend.server.pipelines.upload_document.prepared_upload_reservation import (
                reserve_prepared_upload_transaction,
            )

            project_root = Path(__file__).resolve().parents[3]

            if not (
                project_root / "backend/server/main.py"
            ).is_file():
                raise RuntimeError(
                    "Protected upload project root is invalid."
                )

            # Bound the read to the verified preparation size.
            # The coordinator must receive the original file
            # starting at byte zero.
            raw = await file.read(MAX_PREPARATION_BYTES + 1)
            await file.seek(0)

            prepared = prepare_upload_content_before_commit(
                filename=file.filename,
                raw=raw,
            )

            normalized_workspace_id = _ws(workspace_id)

            with reserve_prepared_upload_transaction(
                project_root=project_root,
                workspace_id=normalized_workspace_id,
                normalized_text=prepared.normalized_text,
                safe_filename=file.filename,
            ) as protected_execution:
                internal_result = await run_upload_document(
                    workspace_id=normalized_workspace_id,
                    file=file,
                    dependencies=dependencies,
                    protected_execution=protected_execution,
                )
        else:
            # Preserve the current HTTP behavior until certification.
            internal_result = await run_upload_document(
                workspace_id=workspace_id,
                file=file,
                dependencies=dependencies,
            )

        if not isinstance(internal_result, dict):
            raise RuntimeError(
                "Upload Document coordinator returned an invalid response."
            )

    except HTTPException:
        # Preserve intentional client-facing FastAPI errors unchanged.
        raise

    except Exception:
        # Keep detailed diagnostics server-side only.
        print("[UPLOAD_DOCUMENT_INTERNAL_ERROR]")
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Upload processing failed.",
        ) from None

    # ------------------------------------------------------------
    # Canonical PUBLIC upload response boundary.
    #
    # The coordinator may retain rich internal pipeline diagnostics,
    # extraction records, filesystem source paths, UDUC details, etc.
    # None of those internal structures are returned directly to the
    # browser.
    # ------------------------------------------------------------

    raw_doc = internal_result.get("doc")

    if not isinstance(raw_doc, dict):
        raw_doc = {}

    public_doc_fields = (
        "doc_id",
        "filename",
        "ext",
        "bytes",
        "original_bytes",
        "content_type",
        "uploaded_at",
        "stored_name",
        "h1",
        "h1_source",
        "h1_error",
    )

    public_doc = {
        key: raw_doc.get(key)
        for key in public_doc_fields
        if key in raw_doc
    }

    document_id = str(
        internal_result.get("document_id")
        or public_doc.get("doc_id")
        or ""
    ).strip()

    public_response = {
        "ok": internal_result.get("ok") is True,
        "workspace_id": str(
            internal_result.get("workspace_id")
            or _ws(workspace_id)
        ),
        "doc": public_doc,
        "filename": str(
            internal_result.get("filename")
            or public_doc.get("filename")
            or ""
        ),
        "ext": str(
            internal_result.get("ext")
            or public_doc.get("ext")
            or ""
        ),
        "text": internal_result.get("text") or "",
        "html": internal_result.get("html") or "",
        "is_html": bool(
            internal_result.get("is_html", False)
        ),
        "truncated": bool(
            internal_result.get("truncated", False)
        ),
        "pipeline": "upload_document",
        "document_id": document_id,
        "status": str(
            internal_result.get("status") or ""
        ),
        "execution_started": bool(
            internal_result.get(
                "execution_started",
                True,
            )
        ),
        "execution_completed": bool(
            internal_result.get(
                "execution_completed",
                True,
            )
        ),
        "job_id": None,
        "processing_status": "not_applicable",
    }

    # Coordinator-level failure details may contain internal implementation
    # information. Expose only a stable, generic public failure message.
    if public_response["ok"] is not True:
        public_response["detail"] = (
            "Upload processing did not complete successfully."
        )

    return public_response


@router.post('/clear_session')
def clear_file_session(
    workspace_id: str = Query('ws_betterhealthcheck_com')
):
    import hashlib
    import uuid
    from datetime import datetime, timezone

    from backend.server.stores.rebuild_governance import (
        rebuild_queue_transaction_lock,
        load_session_clear_intent_v1,
        save_session_clear_intent_v1,
        submit_session_clear_rebuild_locked_v1,
    )

    from backend.server.stores.active_phrase_set_store import (
        active_phrase_membership_transaction_v1,
        load_active_phrase_set,
        save_active_phrase_set,
    )

    ws_norm = _ws(workspace_id)

    removed_files = []
    errors = []

    cleared = {
        'upload_struct': False,
        'upload_phrase_index': False,
        'upload_phrase_pool': False,
        'document_index': False,
        'active_document_ids': False,
        'canonical_active_target_set_rebuilt': False,
    }

    preserved = [
        'work_index',
        'snapshots',
        'draft_intelligence',
        'imported_urls',
        'live_domain_intelligence',
        'original_uploaded_files',
        'authoritative_document_index',
        'canonical_uploaded_documents',
        'source_lifecycle_governance',
        'historical_upload_phrase_index',
        'historical_upload_phrase_pool',
        'historical_upload_generation',
    ]

    artifact = (
        BASE_DIR / 'data' / f'upload_struct_{ws_norm}.json'
    )

    operation_id = None
    notification_confirmed = False
    notification_status = 'not_submitted'
    no_op = False
    new_session_conflict = False

    def now():
        return datetime.now(timezone.utc).isoformat()

    def artifact_fingerprint():

        if artifact.is_symlink():
            raise RuntimeError(
                'Session artifact symlink prohibited.'
            )

        try:
            return hashlib.sha256(
                artifact.read_bytes()
            ).hexdigest()

        except FileNotFoundError:

            if artifact.exists() or artifact.is_symlink():
                raise RuntimeError(
                    'Session artifact cannot be accessed safely.'
                )

            return None

    def response():

        success = (
            not errors
            and cleared['upload_struct']
            and cleared['active_document_ids']
            and (no_op or notification_confirmed)
        )

        return {
            'ok': bool(success),
            'workspace_id': ws_norm,
            'cleared': cleared,
            'rebuild_event_queued': (
                notification_status in {
                    'queued',
                    'retry_pending',
                    'awaiting_reload',
                }
            ),
            'rebuild_notification_confirmed':
                notification_confirmed,
            'rebuild_notification_status':
                notification_status,
            'cleanup_operation_id': operation_id,
            'no_op': no_op,
            'errors': errors,
            'removed_files': removed_files,
            'preserved': preserved,
            'retired_artifacts_preserved': True,
            'canonical_active_target_set_preserved': True,
        }

    try:

        # Lock order must match the rebuild processor:
        # rebuild first, membership second.

        with rebuild_queue_transaction_lock(ws_norm):

            intent = load_session_clear_intent_v1(ws_norm)

            with active_phrase_membership_transaction_v1(ws_norm):

                membership = load_active_phrase_set(ws_norm)

                current_ids = list(dict.fromkeys(
                    membership['active_document_ids']
                ))

                fingerprint = artifact_fingerprint()

                session_exists = bool(
                    current_ids or fingerprint is not None
                )

                # A completed prior cleanup cannot suppress
                # a genuinely new document session.

                if intent is None or intent['status'] == 'completed':

                    if not session_exists:

                        cleared['upload_struct'] = True
                        cleared['active_document_ids'] = True
                        no_op = True

                        if intent is not None:

                            operation_id = intent['operation_id']

                            event = (
                                submit_session_clear_rebuild_locked_v1(
                                    ws_norm, operation_id
                                )
                            )

                            notification_confirmed = True
                            notification_status = event['status']

                        return response()

                    operation_id = uuid.uuid4().hex

                    timestamp = now()

                    intent = {
                        'schema': 'session_clear_intent_v1',
                        'workspace_id': ws_norm,
                        'operation_id': operation_id,
                        'status': 'cleanup_pending',
                        'created_at': timestamp,
                        'updated_at': timestamp,
                        'original_document_ids': current_ids,
                        'session_artifact_sha256': fingerprint,
                    }

                    intent = save_session_clear_intent_v1(
                        ws_norm, intent
                    )

                else:
                    operation_id = intent['operation_id']

                if intent['status'] == 'cleanup_pending':

                    original_ids = intent[
                        'original_document_ids'
                    ]

                    original_fingerprint = intent[
                        'session_artifact_sha256'
                    ]

                    # Permit only the original session state
                    # or an already-completed cleanup component.

                    if current_ids not in (original_ids, []):

                        raise RuntimeError(
                            'SESSION_IDENTITY_CONFLICT'
                        )

                    if fingerprint not in (
                        original_fingerprint, None
                    ):

                        raise RuntimeError(
                            'SESSION_ARTIFACT_CONFLICT'
                        )

                    # Artifact removal is the first mutation.
                    # Intent has already been persisted.

                    if fingerprint is not None:

                        if artifact_fingerprint() != fingerprint:
                            raise RuntimeError(
                                'SESSION_ARTIFACT_CHANGED'
                            )

                        artifact.unlink()

                        removed_files.append(str(artifact))

                    if artifact.exists() or artifact.is_symlink():
                        raise RuntimeError(
                            'Session artifact remains after cleanup.'
                        )

                    cleared['upload_struct'] = True

                    unrelated = {
                        key: list(dict.fromkeys(membership[key]))
                        for key in (
                            'active_live_domain_urls',
                            'active_draft_ids',
                            'active_imported_urls',
                        )
                    }

                    # Do not rewrite already-empty membership.

                    if membership['active_document_ids']:

                        candidate = dict(membership)
                        candidate['active_document_ids'] = []

                        saved = save_active_phrase_set(
                            ws_norm, candidate
                        )

                    else:
                        saved = membership

                    if saved['active_document_ids'] != []:
                        raise RuntimeError(
                            'Document membership cleanup failed.'
                        )

                    for key, expected in unrelated.items():

                        if list(dict.fromkeys(saved[key])) != expected:
                            raise RuntimeError(
                                'Unrelated membership changed: ' + key
                            )

                    cleared['active_document_ids'] = True

                    intent = {
                        **intent,
                        'status': 'notification_pending',
                        'updated_at': now(),
                    }

                    intent = save_session_clear_intent_v1(
                        ws_norm, intent
                    )

                elif intent['status'] == 'notification_pending':

                    # Prior cleanup succeeded. Never destroy a
                    # subsequently created session during its retry.

                    if session_exists:

                        new_session_conflict = True

                    else:

                        cleared['upload_struct'] = True
                        cleared['active_document_ids'] = True

            # Membership lock released before notification.
            # Rebuild lock remains held.

            if intent['status'] != 'notification_pending':
                raise RuntimeError(
                    'Notification intent is not pending.'
                )

            event = submit_session_clear_rebuild_locked_v1(
                ws_norm, operation_id
            )

            notification_confirmed = True
            notification_status = event['status']

            save_session_clear_intent_v1(
                ws_norm,
                {
                    **intent,
                    'status': 'completed',
                    'updated_at': now(),
                    'rebuild_event_id': operation_id,
                }
            )

            if new_session_conflict:

                errors.append({
                    'operation': 'session_clear',
                    'code': 'NEW_SESSION_REQUIRES_SEPARATE_CLEAR',
                })

    except Exception as exc:

        print(
            '[SESSION_CLEAR_COORDINATION_ERROR]',
            repr(exc)
        )

        errors.append({
            'operation': 'session_clear',
            'code': 'SESSION_CLEAR_COORDINATION_FAILED',
        })

    return response()


@router.get("/list")
def list_files(workspace_id: str = Query("ws_betterhealthcheck_com")):
    ws_norm = _ws(workspace_id)
    items = _safe_read_index(_index_path(ws_norm))
    items.sort(key=lambda x: x.get("uploaded_at", ""), reverse=True)

    out = []
    for it in items:
        if not isinstance(it, dict):
            continue
        out.append(
            {
                "doc_id": it.get("doc_id"),
                "filename": it.get("filename"),
                "stored_name": it.get("stored_name"),
                "uploaded_at": it.get("uploaded_at"),
                "h1": it.get("h1") or "",
                "h1_source": it.get("h1_source") or "",
                "h1_error": it.get("h1_error") or "",
            }
        )

    return {"ok": True, "workspace_id": ws_norm, "items": out}


@router.get("/h1s")
def list_h1s(workspace_id: str = Query("ws_betterhealthcheck_com")):
    ws_norm = _ws(workspace_id)
    items = _safe_read_index(_index_path(ws_norm))

    h1s: List[str] = []
    seen: set[str] = set()

    for it in items:
        if not isinstance(it, dict):
            continue
        h = str(it.get("h1") or "").strip()
        if not h:
            continue
        if h in seen:
            continue
        seen.add(h)
        h1s.append(h)

    return {"ok": True, "workspace_id": ws_norm, "h1s": h1s}


# FIX: this route previously lived on `router` (prefix /api/files) with a full
# path of "/api/site/target_pools/active_target_set", producing the URL
# /api/files/api/site/target_pools/active_target_set. It now lives on
# legacy_router (prefix /api) so the effective URL is
# /api/site/target_pools/active_target_set as intended.
@legacy_router.get("/site/target_pools/active_target_set")
def get_active_target_set(
    workspace_id: str | None = Query(None),
    workspaceId: str | None = Query(None),
):
    try:
        ws = _ws(workspace_id or workspaceId or "default")
        data = _load_active_target_set(ws)

        return {
            "ok": True,
            "workspace_id": ws,
            "workspaceId": ws,
            "exists": canonical_active_target_set_path(ws).exists(),
            "active_target_set": data,
        }

    except Exception as e:
        return {
            "ok": False,
            "error": str(e),
        }


@router.post("/active_target_set/save")
async def save_active_target_set_api(
    payload: Dict[str, Any] = Body(...),
):
    workspace_id = _ws(
        str(
            payload.get("workspace_id")
            or "ws_betterhealthcheck_com"
        )
    )

    raise HTTPException(
        status_code=409,
        detail={
            "error": (
                "membership_only_active_target_set_write_forbidden"
            ),
            "workspace_id": workspace_id,
            "message": (
                "The canonical Active Target Set cannot be "
                "saved from membership arrays. Rebuild it "
                "from the source target pools."
            ),
        },
    )


@router.post("/reindex_h1s")
def reindex_h1s(workspace_id: str=Query("ws_betterhealthcheck_com")):

    ws_norm = _ws(workspace_id)
    idx_path = _index_path(ws_norm)

    errors = []
    updated = 0
    with_h1 = 0

    with _index_lock(idx_path):

        entries = _strict_read_index_for_update(idx_path)

        resolved = []

        # Validate existing document references before
        # performing heading extraction or index mutation.

        for entry in entries:

            doc_id = entry.get("doc_id")

            try:
                stored_path = _resolve_indexed_original_file_v1(
                    workspace_id=ws_norm,
                    document_id=doc_id,
                    record=entry,
                    index_records=entries,
                )

            except HTTPException as exc:

                if exc.status_code != 404:
                    raise

                errors.append({
                    "doc_id": doc_id,
                    "file": entry.get("stored_name"),
                    "error": "stored_file_missing",
                })

                continue

            resolved.append((entry, stored_path))

        for entry, stored_path in resolved:

            doc_id = entry["doc_id"]
            safe_name = entry.get("filename") or stored_path.name
            ext = _guess_ext(stored_path.name)

            if ext not in ALLOWED_EXT:

                errors.append({
                    "doc_id": doc_id,
                    "error": "unsupported_original_extension",
                })

                continue

            try:
                raw = stored_path.read_bytes()

                preview = _extract_preview_from_bytes(
                    safe_name,
                    ext,
                    raw,
                )

                h1, h1_source, h1_error = _derive_h1_for_index(
                    ext=ext,
                    preview_html=str(preview.get("html") or ""),
                    preview_text=str(preview.get("text") or ""),
                    stored_path=str(stored_path),
                )

            except Exception as exc:

                errors.append({
                    "doc_id": doc_id,
                    "error": "heading_extraction_failed",
                    "detail": str(exc)[:120],
                })

                continue

            entry["h1"] = h1
            entry["h1_source"] = h1_source
            entry["h1_error"] = h1_error
            entry["h1_updated_at"] = _utc_now_iso()

            updated += 1

            if h1:
                with_h1 += 1

        if updated:
            _safe_write_index(idx_path, entries)

    return {
        "ok": not errors,
        "workspace_id": ws_norm,
        "reindexed": updated,
        "with_h1": with_h1,
        "missing_h1": updated - with_h1,
        "errors": errors,
        "index_path": str(idx_path),
        "registered_documents": len(entries),
        "skipped": len(entries) - updated,
    }


def _resolve_indexed_original_file_v1(
    *,
    workspace_id: str,
    document_id: str,
    record: dict,
    index_records: list,
):
    """Resolve one indexed original without accepting unsafe aliases."""
    import stat
    from pathlib import Path

    if (
        not isinstance(document_id, str)
        or not document_id
        or document_id != document_id.strip()
        or not isinstance(record, dict)
        or record.get("doc_id") != document_id
        or not isinstance(index_records, list)
    ):
        raise HTTPException(
            status_code=409,
            detail="invalid_original_identity",
        )

    stored_name = record.get("stored_name")

    if (
        not isinstance(stored_name, str)
        or not stored_name
        or stored_name != stored_name.strip()
        or stored_name in (".", "..")
        or stored_name.endswith(".")
        or any(
            character in stored_name
            for character in '/\\:<>|"*?'
        )
        or any(ord(character) < 32 for character in stored_name)
        or Path(stored_name).is_absolute()
        or Path(stored_name).name != stored_name
        or not stored_name.startswith(document_id + "__")
        or len(stored_name) <= len(document_id) + 2
    ):
        raise HTTPException(
            status_code=409,
            detail="invalid_original_file_reference",
        )

    identity_matches = [
        item for item in index_records
        if isinstance(item, dict)
        and item.get("doc_id") == document_id
    ]

    if len(identity_matches) != 1:
        raise HTTPException(
            status_code=409,
            detail="ambiguous_original_identity",
        )

    for item in index_records:

        if not isinstance(item, dict):
            raise HTTPException(
                status_code=409,
                detail="invalid_original_index_record",
            )

        other_name = item.get("stored_name")

        if (
            item.get("doc_id") != document_id
            and isinstance(other_name, str)
            and other_name.casefold() == stored_name.casefold()
        ):
            raise HTTPException(
                status_code=409,
                detail="shared_original_file_reference",
            )

    workspace_root = Path(
        _ws_dir(workspace_id)
    ).absolute()

    candidate = workspace_root / stored_name

    reparse_flag = getattr(
        stat,
        "FILE_ATTRIBUTE_REPARSE_POINT",
        0x400,
    )

    def inspect_path(item):

        try:
            metadata = item.lstat()

        except FileNotFoundError:
            raise HTTPException(
                status_code=404,
                detail="stored_file_missing",
            ) from None

        except OSError:
            raise HTTPException(
                status_code=409,
                detail="original_file_path_unavailable",
            ) from None

        attributes = getattr(
            metadata,
            "st_file_attributes",
            0,
        )

        if (
            stat.S_ISLNK(metadata.st_mode)
            or bool(attributes & reparse_flag)
        ):
            raise HTTPException(
                status_code=403,
                detail="original_file_redirection_prohibited",
            )

        return metadata

    if ".." in workspace_root.parts:
        raise HTTPException(
            status_code=403,
            detail="invalid_original_workspace_path",
        )

    for directory in (
        *reversed(workspace_root.parents),
        workspace_root,
    ):
        metadata = inspect_path(directory)

        if not stat.S_ISDIR(metadata.st_mode):
            raise HTTPException(
                status_code=409,
                detail="invalid_original_workspace_directory",
            )

    metadata = inspect_path(candidate)

    if not stat.S_ISREG(metadata.st_mode):
        raise HTTPException(
            status_code=409,
            detail="original_reference_not_regular_file",
        )

    try:
        resolved_workspace = workspace_root.resolve(strict=True)
        resolved_candidate = candidate.resolve(strict=True)

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="stored_file_missing",
        ) from None

    except (OSError, RuntimeError):
        raise HTTPException(
            status_code=409,
            detail="original_file_resolution_failed",
        ) from None

    if resolved_candidate.parent != resolved_workspace:
        raise HTTPException(
            status_code=403,
            detail="original_file_workspace_boundary_violation",
        )

    return resolved_candidate


@router.get("/docx_style_debug")
def docx_style_debug(
    workspace_id: str = Query("ws_betterhealthcheck_com"),
    doc_id: str = Query(...),
    limit: int = Query(40, ge=1, le=200),
):
    ws_norm = _ws(workspace_id)

    items = _safe_read_index(_index_path(ws_norm))
    hit = next((x for x in items if x.get("doc_id") == doc_id), None)
    if not hit:
        raise HTTPException(status_code=404, detail="doc_id not found")

    ext = str(hit.get("ext") or "").lower()
    if ext != ".docx":
        raise HTTPException(status_code=400, detail="docx_only")

    p = _resolve_indexed_original_file_v1(
        workspace_id=ws_norm,
        document_id=doc_id,
        record=hit,
        index_records=items,
    )

    if DocxDocument is None:
        raise HTTPException(status_code=500, detail="python_docx_not_available")

    try:
        doc = DocxDocument(str(p))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"docx_read_failed:{str(e)[:160]}")

    out = []
    paras = getattr(doc, "paragraphs", []) or []
    for i, para in enumerate(paras[:limit]):
        txt = (getattr(para, "text", "") or "").strip()
        if not txt:
            continue
        try:
            style_name = (para.style.name or "").strip()
        except Exception:
            style_name = ""
        out.append({"i": i, "style": style_name, "text": txt[:200]})

    return {
        "ok": True,
        "workspace_id": ws_norm,
        "doc_id": doc_id,
        "filename": hit.get("filename"),
        "items": out,
    }


@router.post("/save")
async def save_doc(
    workspace_id: str = Query("ws_betterhealthcheck_com"),
    doc_id: str = Query(...),
    payload: Dict[str, Any] = Body(default_factory=dict),
):
    ws_norm = _ws(workspace_id)

    doc_id = (doc_id or "").strip()
    if not doc_id:
        raise HTTPException(status_code=400, detail="doc_id is required")

    items = _safe_read_index(_index_path(ws_norm))
    hit = next((x for x in items if x.get("doc_id") == doc_id), None)
    if not hit:
        raise HTTPException(status_code=404, detail="doc_id not found")

    html_in = str((payload or {}).get("html") or "").strip()
    text_in = str((payload or {}).get("text") or "")

    if not html_in:
        raise HTTPException(status_code=400, detail="html is required")

    ts_compact = _utc_now_iso().replace(":", "").replace("-", "")
    snap_name = f"{doc_id}__{ts_compact}.html"
    snap_path = _snapshot_dir(ws_norm) / snap_name
    _safe_write_text(snap_path, html_in)

    ext = str(hit.get("ext") or "").lower()
    updated_rec = _update_index_h1(ws_norm, doc_id, ext=ext, html_in=html_in, text_in=text_in)

    return {
        "ok": True,
        "workspace_id": ws_norm,
        "doc_id": doc_id,
        "snapshot": snap_name,
        "h1": (updated_rec.get("h1") if isinstance(updated_rec, dict) else ""),
        "h1_source": (updated_rec.get("h1_source") if isinstance(updated_rec, dict) else ""),
        "h1_error": (updated_rec.get("h1_error") if isinstance(updated_rec, dict) else ""),
    }


@router.get("/get")
def get_file(workspace_id: str = Query("ws_betterhealthcheck_com"), doc_id: str = Query(...)):
    ws_norm = _ws(workspace_id)

    doc_id = (doc_id or "").strip()
    if not doc_id:
        raise HTTPException(status_code=400, detail="doc_id is required")

    items = _safe_read_index(_index_path(ws_norm))
    hit = next((x for x in items if x.get("doc_id") == doc_id), None)
    if not hit:
        raise HTTPException(status_code=404, detail="doc_id not found")

    path = _resolve_indexed_original_file_v1(
        workspace_id=ws_norm,
        document_id=doc_id,
        record=hit,
        index_records=items,
    )

    return FileResponse(
        str(path),
        filename=hit.get("filename") or "document",
        media_type=hit.get("content_type") or "application/octet-stream",
    )


@router.get("/preview")
def preview_file(workspace_id: str = Query("ws_betterhealthcheck_com"), doc_id: str = Query(...)):
    ws_norm = _ws(workspace_id)

    doc_id = (doc_id or "").strip()
    if not doc_id:
        raise HTTPException(status_code=400, detail="doc_id is required")

    items = _safe_read_index(_index_path(ws_norm))
    hit = next((x for x in items if x.get("doc_id") == doc_id), None)
    if not hit:
        raise HTTPException(status_code=404, detail="doc_id not found")

    path = _resolve_indexed_original_file_v1(
        workspace_id=ws_norm,
        document_id=doc_id,
        record=hit,
        index_records=items,
    )

    raw = path.read_bytes()
    ext = str(hit.get("ext") or _guess_ext(hit.get("filename") or "")).lower()
    preview = _extract_preview_from_bytes(hit.get("filename") or "document", ext, raw)

    return {
        "ok": True,
        "workspace_id": ws_norm,
        "doc_id": hit.get("doc_id"),
        "filename": preview.get("filename"),
        "ext": preview.get("ext"),
        "text": preview.get("text"),
        "html": preview.get("html"),
        "is_html": bool(preview.get("is_html")),
        "truncated": bool(preview.get("truncated")),
        "job_id": None,
        "processing_status": "not_applicable",
        "h1": hit.get("h1") or "",
        "h1_source": hit.get("h1_source") or "",
        "h1_error": hit.get("h1_error") or "",
    }


