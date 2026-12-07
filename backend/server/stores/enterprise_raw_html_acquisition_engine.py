from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urlparse

import requests
from backend.server.stores.raw_html_transaction_guard import commit_raw_html_records_v1
import re

from backend.server.stores.raw_website_html_store import (
    load_raw_website_html_store_v1,
    save_raw_website_html_store_v1,
)

DATA_ROOT = Path("backend/server/data")
def _utc_now_iso_v1() -> str:
    return datetime.now(timezone.utc).isoformat()


USER_AGENT = "Mozilla/5.0 (LinkCraftorBot/1.0; +https://linkcraftor.com)"
MAX_HTML_BYTES = 900_000


def _safe_workspace_id_v1(workspace_id: str) -> str:
    return str(workspace_id or "").strip().replace("/", "_").replace("\\", "_")




def _raw_html_store_dir_v1() -> Path:
    path = DATA_ROOT / "raw_website_html"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _raw_html_store_path_v1(workspace_id: str) -> Path:
    return _raw_html_store_dir_v1() / f"raw_website_html_{_safe_workspace_id_v1(workspace_id)}.json"


def _reports_dir_v1() -> Path:
    path = DATA_ROOT / "raw_html_acquisition_reports"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _report_path_v1(workspace_id: str) -> Path:
    return _reports_dir_v1() / f"raw_html_acquisition_report_{_safe_workspace_id_v1(workspace_id)}.json"


def _checkpoint_path_v1(workspace_id: str) -> Path:
    return _reports_dir_v1() / f"raw_html_acquisition_checkpoint_{_safe_workspace_id_v1(workspace_id)}.json"


def _raw_html_id_for_url_v1(url: str) -> str:
    digest = hashlib.sha256(str(url or "").strip().encode("utf-8")).hexdigest()[:16]
    return f"raw_html_{digest}"


def _load_json_v1(path: Path, default: Dict[str, Any]) -> Dict[str, Any]:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _write_json_v1(path: Path, data: Dict[str, Any]) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")




def _extract_url_v1(page: Dict[str, Any]) -> str:
    return str(
        page.get("url")
        or page.get("loc")
        or page.get("canonical_url")
        or page.get("source_url")
        or ""
    ).strip()


def _load_raw_html_store_v1(workspace_id: str) -> Dict[str, Any]:
    """Fail-closed canonical Raw HTML store loading."""
    if (
        not isinstance(workspace_id, str)
        or not re.fullmatch(r"[A-Za-z0-9_-]+", workspace_id)
    ):
        raise ValueError("Noncanonical workspace ID")

    store = load_raw_website_html_store_v1(workspace_id)

    if (
        store.get("version") != "raw_website_html_store_v1"
        or store.get("workspace_id") != workspace_id
        or not isinstance(store.get("pages"), dict)
    ):
        raise ValueError("Raw HTML store contract mismatch")

    return store




def _save_raw_html_store_v1(
    workspace_id: str,
    store: Dict[str, Any],
) -> None:
    """Merge Enterprise records through shared atomic transaction."""
    if (
        not isinstance(store, dict)
        or store.get("version")
        != "raw_website_html_store_v1"
        or store.get("workspace_id") != workspace_id
        or not isinstance(store.get("pages"), dict)
    ):
        raise ValueError("Invalid Enterprise Raw HTML store")

    commit_raw_html_records_v1(
        workspace_id,
        store["pages"],
    )




def _decode_html_bytes_v1(content: bytes, content_type: str = "") -> str:
    if not isinstance(content, (bytes, bytearray)):
        return ""

    if len(content) > MAX_HTML_BYTES:
        content = content[:MAX_HTML_BYTES]

    content_type_lower = (content_type or "").lower()
    encoding = None

    if "charset=" in content_type_lower:
        encoding = content_type_lower.split("charset=", 1)[-1].split(";", 1)[0].strip()

    for enc in [encoding, "utf-8", "windows-1252", "latin-1"]:
        if not enc:
            continue
        try:
            return content.decode(enc, errors="replace")
        except Exception:
            continue

    return content.decode("utf-8", errors="replace")


def _fetch_html_v1(
    *,
    url: str,
    domain: str,
    timeout: tuple[int, int] = (8, 20),
    max_retries: int = 2,
) -> Dict[str, Any]:
    """Fetch through the existing Knowledge security boundary."""

    from backend.server.pipelines.connect_domain.website_knowledge_pipeline.secure_fetch_boundary import (
        secure_fetch_knowledge_html,
    )

    import http.client
    import ssl

    if (
        not isinstance(domain, str)
        or not domain
        or domain != domain.strip()
        or domain != domain.lower()
    ):
        raise ValueError("Canonical acquisition domain required")

    if (
        type(max_retries) is not int
        or not 0 <= max_retries <= 2
    ):
        raise ValueError("Invalid acquisition retry limit")

    if (
        not isinstance(timeout, tuple)
        or len(timeout) != 2
        or any(
            type(value) not in (int, float)
            or not 0 < value <= 30
            for value in timeout
        )
    ):
        raise ValueError("Invalid acquisition timeout")

    started = time.monotonic()

    attempts = 0
    last_status = 0
    last_error = ""

    retryable_statuses = {
        408, 429, 500, 502, 503, 504,
    }

    for attempt in range(1, max_retries + 2):

        attempts = attempt
        retryable = False
        last_status = 0

        try:

            fetched = secure_fetch_knowledge_html(
                url,
                domain,
                timeout=max(timeout),
            )

            if not isinstance(fetched, dict):
                raise ValueError("Invalid secure-fetch result")

            status = fetched.get("status_code")
            html = fetched.get("html")
            content_type = fetched.get("content_type")
            final_url = fetched.get("final_url")
            downloaded_bytes = fetched.get("byte_length")

            if (
                fetched.get("ok") is not True
                or type(status) is not int
                or not 200 <= status < 300
                or not isinstance(html, str)
                or not html.strip()
                or not isinstance(content_type, str)
                or content_type.split(";", 1)[0].strip().lower()
                not in ("text/html", "application/xhtml+xml")
                or type(downloaded_bytes) is not int
                or not 0 < downloaded_bytes <= 5 * 1024 * 1024
                or not isinstance(final_url, str)
            ):
                raise ValueError("Invalid secure HTML response")

            parsed = urlparse(final_url)

            if (
                parsed.scheme != "https"
                or parsed.hostname != domain
                or parsed.port not in (None, 443)
                or parsed.username is not None
                or parsed.password is not None
            ):
                raise ValueError("Final acquisition URL policy denied")

            stored_bytes = len(html.encode("utf-8"))

            if not 0 < stored_bytes <= 5 * 1024 * 1024:
                raise ValueError("Decoded HTML exceeds storage limit")

            return {
                "ok": True,
                "status_code": status,
                "final_url": final_url,
                "redirected": bool(
                    fetched.get("redirected")
                    or final_url != url
                ),
                "content_type": content_type,
                "html": html,
                "html_length": len(html),
                "byte_length": stored_bytes,
                "downloaded_byte_length": downloaded_bytes,
                "elapsed_seconds": round(
                    time.monotonic() - started, 3
                ),
                "attempts": attempts,
                "error": "",
            }

        except ssl.SSLError as exc:

            last_error = f"{type(exc).__name__}: {exc}"
            break

        except (PermissionError, ValueError) as exc:

            last_error = f"{type(exc).__name__}: {exc}"

            match = re.fullmatch(
                r"HTTP response not successful: ([0-9]{3})",
                str(exc),
            )

            if match:

                last_status = int(match.group(1))

                retryable = (
                    last_status in retryable_statuses
                )

        except (
            TimeoutError,
            ConnectionError,
            http.client.RemoteDisconnected,
        ) as exc:

            last_error = f"{type(exc).__name__}: {exc}"
            retryable = True

        except Exception as exc:

            last_error = f"{type(exc).__name__}: {exc}"
            break

        if not retryable or attempt > max_retries:
            break

        time.sleep(min(2.0, 0.5 * attempt))

    return {
        "ok": False,
        "status_code": last_status,
        "final_url": "",
        "redirected": False,
        "content_type": "",
        "html": "",
        "html_length": 0,
        "byte_length": 0,
        "downloaded_byte_length": 0,
        "elapsed_seconds": round(
            time.monotonic() - started, 3
        ),
        "attempts": attempts,
        "error": last_error or "fetch_failed",
    }




def _failure_registry_path_v1(workspace_id: str) -> Path:
    path = DATA_ROOT / "raw_html_failure_registry"
    path.mkdir(parents=True, exist_ok=True)
    return path / f"raw_html_failure_registry_{_safe_workspace_id_v1(workspace_id)}.json"


def _load_failure_registry_v1(workspace_id: str) -> Dict[str, Any]:
    path = _failure_registry_path_v1(workspace_id)
    if not path.exists():
        return {"workspace_id": workspace_id, "version": "raw_html_failure_registry_v1", "failures": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        data = {}
    data.setdefault("workspace_id", workspace_id)
    data.setdefault("version", "raw_html_failure_registry_v1")
    data.setdefault("failures", {})
    return data


def _save_failure_registry_v1(workspace_id: str, registry: Dict[str, Any]) -> None:
    registry["workspace_id"] = workspace_id
    registry["version"] = "raw_html_failure_registry_v1"
    registry["updated_at_utc"] = _utc_now_iso_v1()
    _failure_registry_path_v1(workspace_id).write_text(
        json.dumps(registry, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def _classify_failure_v1(status_code: int, error: str = "") -> str:
    status_code = int(status_code or 0)
    if status_code in {404, 410}:
        return "permanent"
    if status_code in {408, 429, 500, 502, 503, 504}:
        return "temporary"

    error_lower = str(error or "").lower()
    if "invalid url" in error_lower or "malformed" in error_lower or "missing url" in error_lower:
        return "permanent"
    return "temporary"


def _record_failure_v1(
    *,
    registry: Dict[str, Any],
    url: str,
    html_id: str,
    status_code: int,
    error: str,
    final_url: str = "",
    content_type: str = "",
    permanent_failure_threshold: int = 3,
) -> Dict[str, Any]:
    failures = registry.setdefault("failures", {})
    now = _utc_now_iso_v1()
    existing = failures.get(html_id, {}) if isinstance(failures.get(html_id, {}), dict) else {}

    failure_type = _classify_failure_v1(status_code, error)
    attempt_count = int(existing.get("attempt_count", 0) or 0) + 1

    temporary_failure_count = int(existing.get("temporary_failure_count", 0) or 0)
    permanent_failure_count = int(existing.get("permanent_failure_count", 0) or 0)

    if failure_type == "permanent":
        permanent_failure_count += 1
    else:
        temporary_failure_count += 1

    excluded = bool(existing.get("excluded", False))

    if permanent_failure_count >= int(permanent_failure_threshold):
        excluded = True

    history = existing.get("history", [])
    if not isinstance(history, list):
        history = []

    history.append({
        "attempt": attempt_count,
        "utc": now,
        "status_code": int(status_code or 0),
        "failure_type": failure_type,
        "error": str(error or ""),
        "final_url": str(final_url or ""),
        "content_type": str(content_type or ""),
    })

    record = {
        "url": url,
        "html_id": html_id,
        "status_code": int(status_code or 0),
        "failure_type": failure_type,
        "first_failed_utc": existing.get("first_failed_utc") or now,
        "last_failed_utc": now,
        "attempt_count": attempt_count,
        "temporary_failure_count": temporary_failure_count,
        "permanent_failure_count": permanent_failure_count,
        "excluded": excluded,
        "resolved": False,
        "reason": str(error or f"HTTP {status_code}"),
        "final_url": str(final_url or ""),
        "content_type": str(content_type or ""),
        "history": history[-20:],
    }

    failures[html_id] = record
    return record


def _clear_failure_if_success_v1(*, registry: Dict[str, Any], html_id: str) -> None:
    failures = registry.setdefault("failures", {})
    if html_id in failures:
        failures[html_id]["resolved"] = True
        failures[html_id]["resolved_at_utc"] = _utc_now_iso_v1()
        failures[html_id]["excluded"] = False


def _select_assigned_acquisition_pages_v1(
    *,
    pages,
    workspace_id,
    expected_domain,
    assigned_urls,
):
    """Select only explicitly assigned, eligible inventory URLs.

    This is a workload boundary, not an authorization issuer.
    Production callers must independently establish permission.
    """

    if (
        not isinstance(workspace_id, str)
        or not workspace_id
        or workspace_id != workspace_id.strip()
    ):
        raise ValueError("INVALID_ASSIGNMENT_WORKSPACE")

    if (
        not isinstance(expected_domain, str)
        or not expected_domain
        or expected_domain != expected_domain.strip()
        or expected_domain != expected_domain.lower()
    ):
        raise ValueError("INVALID_ASSIGNMENT_DOMAIN")

    if type(assigned_urls) not in (list, tuple):
        raise ValueError("ASSIGNED_URLS_MUST_BE_LIST_OR_TUPLE")

    if not assigned_urls:
        raise ValueError("ASSIGNED_URLS_MUST_NOT_BE_EMPTY")

    requested = tuple(assigned_urls)

    if any(
        not isinstance(url, str)
        or not url
        or url != url.strip()
        for url in requested
    ):
        raise ValueError("INVALID_ASSIGNED_URL")

    if len(set(requested)) != len(requested):
        raise ValueError("DUPLICATE_ASSIGNED_URL")

    if not isinstance(pages, list):
        raise ValueError("INVALID_ACQUISITION_INVENTORY")

    inventory_by_url = {}
    inventory_ids = set()

    for page in pages:

        if not isinstance(page, dict):
            raise ValueError("INVALID_INVENTORY_PAGE")

        url = page.get("url")
        html_id = page.get("html_id")

        if (
            not isinstance(url, str)
            or not url
            or page.get("workspace_id") != workspace_id
            or page.get("domain") != expected_domain
            or page.get("source")
                != "website_knowledge_url_inventory_v2"
            or page.get("decision") not in ("ACCEPT", "REVIEW")
            or html_id != _raw_html_id_for_url_v1(url)
        ):
            raise ValueError("INVALID_ASSIGNMENT_INVENTORY_IDENTITY")

        if url in inventory_by_url or html_id in inventory_ids:
            raise ValueError("DUPLICATE_ASSIGNMENT_INVENTORY_IDENTITY")

        inventory_by_url[url] = page
        inventory_ids.add(html_id)

    missing = [
        url for url in requested
        if url not in inventory_by_url
    ]

    if missing:
        raise PermissionError(
            "ASSIGNED_URL_NOT_IN_ELIGIBLE_INVENTORY"
        )

    return [
        inventory_by_url[url]
        for url in requested
    ]


def acquire_raw_html_for_workspace_v1(*, workspace_id: str, dry_run: bool=False, resume: bool=True, force: bool=False, batch_size: int | None=None, limit: int | None=None, checkpoint_every: int=25, sleep_seconds: float=0.0, assigned_urls: list[str] | tuple[str, ...] | None=None, expected_domain: str | None=None) -> Dict[str, Any]:
    """
    Enterprise Raw HTML Acquisition Engine.

    Converts:
    Site Pages → Raw HTML Store

    Supports:
    - dry run
    - resume
    - force refresh
    - batch processing
    - checkpointing
    - fetch diagnostics
    - acquisition report
    """
    started_at = datetime.now(timezone.utc).isoformat()
    wall_start = time.time()
    from backend.server.pipelines.connect_domain.website_knowledge_pipeline.acquisition_input import load_knowledge_acquisition_pages_v1
    assigned_mode = assigned_urls is not None

    if assigned_mode:

        if (
            batch_size is not None
            or limit is not None
            or resume is not True
            or force is not False
        ):
            raise ValueError(
                "ASSIGNED_BATCH_SELECTION_OPTIONS_CONFLICT"
            )

    elif expected_domain is not None:
        raise ValueError(
            "EXPECTED_DOMAIN_REQUIRES_ASSIGNED_URLS"
        )

    pages = load_knowledge_acquisition_pages_v1(workspace_id)

    site_pages_count = len(pages)
    assigned_page_ids = set()
    assigned_pages_by_id = {}

    if assigned_mode:

        pages = _select_assigned_acquisition_pages_v1(
            pages=pages,
            workspace_id=workspace_id,
            expected_domain=expected_domain,
            assigned_urls=assigned_urls,
        )

        assigned_pages_by_id = {
            page["html_id"]: page for page in pages
        }

        assigned_page_ids = set(assigned_pages_by_id)

    store = _load_raw_html_store_v1(workspace_id)
    store.setdefault('pages', {})
    failure_registry = _load_failure_registry_v1(workspace_id)
    failure_records = failure_registry.get('failures', {}) or {}
    excluded_failure_ids = {html_id for html_id, record in failure_records.items() if isinstance(record, dict) and record.get('excluded') is True and (record.get('resolved') is not True)}
    existing_ids = set(store.get('pages', {}).keys())
    original_pages = list(pages)
    for page in original_pages:
        url = _extract_url_v1(page)
        if not url:
            continue
        html_id = _raw_html_id_for_url_v1(url)
        existing_record = store['pages'].get(html_id)
        if existing_record is None:
            continue
        existing_metadata = existing_record.get('metadata') if isinstance(existing_record, dict) else None
        expected_fields = {'input_source': page['source'], 'decision': page['decision'], 'category': page['category'], 'reason': page['reason'], 'review_pending': page['review_pending']}
        if not isinstance(existing_record, dict) or existing_record.get('workspace_id') != workspace_id or existing_record.get('html_id') != html_id or (existing_record.get('url') != url) or (not isinstance(existing_metadata, dict)) or any((existing_metadata.get(field) != expected for field, expected in expected_fields.items())) or (existing_metadata.get('domain') != page['domain']) or (not isinstance(existing_metadata.get('site_pages_record'), dict)) or any((existing_metadata['site_pages_record'].get(field) != expected for field, expected in {'workspace_id': workspace_id, 'html_id': html_id, 'url': url, 'domain': page['domain'], 'source': page['source'], 'decision': page['decision'], 'category': page['category'], 'reason': page['reason'], 'review_pending': page['review_pending']}.items())):
            raise ValueError('Existing Raw HTML provenance conflict: ' + html_id)
    if resume and (not force):
        missing_pages = []
        existing_pages = []
        excluded_pages = []
        for page in original_pages:
            url = _extract_url_v1(page)
            html_id = _raw_html_id_for_url_v1(url) if url else ''
            if html_id and html_id in existing_ids:
                existing_pages.append(page)
            elif html_id and html_id in excluded_failure_ids:
                excluded_pages.append(page)
            else:
                missing_pages.append(page)
        pages = missing_pages
    else:
        excluded_pages = []
    if limit is not None:
        pages = pages[:int(limit)]
    if batch_size is not None:
        pages = pages[:int(batch_size)]
    selected_pages_count = len(pages)
    missing_pages_count = len(pages)
    existing_pages_count = len(existing_ids)
    if dry_run:
        report = {'ok': True, 'engine': 'enterprise_raw_html_acquisition_engine_v1_1_failure_registry', 'workspace_id': workspace_id, 'dry_run': True, 'resume': resume, 'force': force, 'started_at_utc': started_at, 'finished_at_utc': datetime.now(timezone.utc).isoformat(), 'input': {'site_pages_count': site_pages_count, 'selected_pages_count': selected_pages_count, 'existing_raw_html_count': len(existing_ids), 'missing_pages_selected': missing_pages_count, 'batch_size': batch_size, 'limit': limit}, 'processing': {'attempted': 0, 'succeeded': 0, 'failed': 0, 'skipped_existing': 0, 'skipped_no_url': 0}, 'certification': {'ready_to_acquire': site_pages_count > 0, 'raw_html_complete': len(existing_ids) >= site_pages_count, 'reason': 'dry_run_only'}}
        if assigned_mode:

            report["input"].update({
                "execution_scope": "assigned_urls",
                "expected_domain": expected_domain,
                "assigned_url_count": len(assigned_page_ids),
                "assigned_urls": list(assigned_urls),
            })

            report["certification"].update({
                "assigned_batch_complete": False,
                "raw_html_complete": False,
                "ready_for_ucd_rebuild": False,
                "reason": "assigned_batch_dry_run_only",
            })

        report_path = _report_path_v1(workspace_id)
        _write_json_v1(report_path, report)
        report['report_path'] = str(report_path)
        return report
    attempted = 0
    succeeded = 0
    failed = 0
    skipped_existing = 0
    skipped_no_url = 0
    http_status_distribution: Dict[str, int] = {}
    content_type_distribution: Dict[str, int] = {}
    redirect_count = 0
    retry_attempt_total = 0
    total_fetch_seconds = 0.0
    consecutive_failures = 0
    max_consecutive_failures = 0
    temporary_failures = 0
    permanent_failures = 0
    newly_excluded = 0
    already_excluded = len(excluded_pages) if 'excluded_pages' in locals() else 0
    registry_updated = False
    ledger: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []
    successes: List[Dict[str, Any]] = []
    lifecycle_index = _build_acquisition_lifecycle_index_v1(workspace_id)
    permission_denials = []
    for selected_page in pages:
        selected_url = _extract_url_v1(selected_page)
        if not selected_url:
            continue
        selected_id = _raw_html_id_for_url_v1(selected_url)
        if resume and (not force) and (selected_id in existing_ids):
            continue
        try:
            _require_acquisition_source_permission_v1(workspace_id=workspace_id, url=selected_url, html_id=selected_id, lifecycle_index=lifecycle_index, existing_raw_html=selected_id in existing_ids)
        except (PermissionError, ValueError, RuntimeError) as exc:
            permission_denials.append({'url': selected_url, 'html_id': selected_id, 'reason': str(exc)})
    if permission_denials:
        return {'ok': False, 'workspace_id': workspace_id, 'engine': 'enterprise_raw_html_acquisition_engine_v1_1_failure_registry', 'status': 'ACQUISITION_PERMISSION_BLOCKED', 'dry_run': False, 'processing': {'attempted': 0, 'succeeded': 0, 'failed': 0, 'permission_denied': len(permission_denials)}, 'permission_denials': permission_denials, 'certification': {'ready_for_ucd_rebuild': False, 'selected_pages_processed_or_skipped': False}}
    for index, page in enumerate(pages, start=1):
        url = _extract_url_v1(page)
        if not url:
            skipped_no_url += 1
            row = {'index': index, 'status': 'skipped', 'reason': 'missing_url', 'url': ''}
            ledger.append(row)
            errors.append(row)
            continue
        html_id = _raw_html_id_for_url_v1(url)
        if resume and (not force) and (html_id in existing_ids):
            skipped_existing += 1
            ledger.append({'index': index, 'url': url, 'html_id': html_id, 'status': 'skipped_existing'})
            continue
        _require_acquisition_source_permission_v1(workspace_id=workspace_id, url=url, html_id=html_id, lifecycle_index=lifecycle_index, existing_raw_html=html_id in existing_ids)
        attempted += 1
        fetch = _fetch_html_v1(url=url, domain=page['domain'])
        status_key = str(fetch.get('status_code', 0))
        http_status_distribution[status_key] = http_status_distribution.get(status_key, 0) + 1
        content_type_key = str(fetch.get('content_type') or 'unknown').split(';')[0].strip().lower() or 'unknown'
        content_type_distribution[content_type_key] = content_type_distribution.get(content_type_key, 0) + 1
        retry_attempt_total += int(fetch.get('attempts', 0) or 0)
        total_fetch_seconds += float(fetch.get('elapsed_seconds', 0.0) or 0.0)
        if fetch.get('redirected'):
            redirect_count += 1
        if fetch.get('ok'):
            record = {'html_id': html_id, 'workspace_id': workspace_id, 'url': url, 'final_url': fetch.get('final_url'), 'title': page.get('title', ''), 'source_type': 'website_crawl', 'status_code': fetch.get('status_code'), 'content_type': fetch.get('content_type'), 'html': fetch.get('html'), 'html_length': fetch.get('html_length'), 'byte_length': fetch.get('byte_length'), 'captured_at_utc': datetime.now(timezone.utc).isoformat(), 'metadata': {'site_pages_record': page, 'input_source': page['source'], 'decision': page['decision'], 'category': page['category'], 'reason': page['reason'], 'review_pending': page['review_pending'], 'acquisition_engine': 'enterprise_raw_html_acquisition_engine_v1', 'elapsed_seconds': fetch.get('elapsed_seconds'), 'downloaded_byte_length': fetch.get('downloaded_byte_length'), 'domain': page['domain']}}
            store['pages'][html_id] = record
            existing_ids.add(html_id)
            succeeded += 1
            consecutive_failures = 0
            _clear_failure_if_success_v1(registry=failure_registry, html_id=html_id)
            registry_updated = True
            row = {'index': index, 'url': url, 'html_id': html_id, 'status': 'succeeded', 'status_code': fetch.get('status_code'), 'html_length': fetch.get('html_length'), 'elapsed_seconds': fetch.get('elapsed_seconds'), 'attempts': fetch.get('attempts'), 'redirected': fetch.get('redirected'), 'final_url': fetch.get('final_url'), 'content_type': fetch.get('content_type')}
            successes.append(row)
            ledger.append(row)
        else:
            failed += 1
            consecutive_failures += 1
            max_consecutive_failures = max(max_consecutive_failures, consecutive_failures)
            failure_record = _record_failure_v1(registry=failure_registry, url=url, html_id=html_id, status_code=int(fetch.get('status_code', 0) or 0), error=str(fetch.get('error', '')), final_url=str(fetch.get('final_url', '')), content_type=str(fetch.get('content_type', '')))
            registry_updated = True
            if failure_record.get('failure_type') == 'permanent':
                permanent_failures += 1
            else:
                temporary_failures += 1
            if failure_record.get('excluded') is True:
                newly_excluded += 1
            row = {'index': index, 'url': url, 'html_id': html_id, 'status': 'failed', 'status_code': fetch.get('status_code'), 'error': fetch.get('error') or 'fetch_failed', 'elapsed_seconds': fetch.get('elapsed_seconds'), 'attempts': fetch.get('attempts'), 'redirected': fetch.get('redirected'), 'final_url': fetch.get('final_url'), 'content_type': fetch.get('content_type')}
            errors.append(row)
            ledger.append(row)
        processed = attempted + skipped_existing + skipped_no_url
        if checkpoint_every and processed % int(checkpoint_every) == 0:
            _save_raw_html_store_v1(workspace_id, store)
            elapsed = max(0.001, time.time() - wall_start)
            rate = processed / elapsed
            remaining = max(0, selected_pages_count - processed)
            eta_seconds = remaining / rate if rate > 0 else None
            checkpoint = {'engine': 'enterprise_raw_html_acquisition_engine_v1_1_failure_registry', 'workspace_id': workspace_id, 'started_at_utc': started_at, 'updated_at_utc': datetime.now(timezone.utc).isoformat(), 'processed_selected_pages': processed, 'selected_pages_count': selected_pages_count, 'attempted': attempted, 'succeeded': succeeded, 'failed': failed, 'skipped_existing': skipped_existing, 'skipped_no_url': skipped_no_url, 'raw_html_store_count': len(store.get('pages', {}) or {}), 'http_status_distribution': http_status_distribution, 'content_type_distribution': content_type_distribution, 'redirect_count': redirect_count, 'retry_attempt_total': retry_attempt_total, 'max_consecutive_failures': max_consecutive_failures, 'last_index': index, 'last_url': url, 'elapsed_seconds': round(elapsed, 3), 'pages_per_second': round(rate, 4), 'eta_seconds': round(eta_seconds, 3) if eta_seconds is not None else None, 'recent_ledger': ledger[-25:]}
            _write_json_v1(_checkpoint_path_v1(workspace_id), checkpoint)
        if sleep_seconds:
            time.sleep(float(sleep_seconds))
    _save_raw_html_store_v1(workspace_id, store)
    elapsed = max(0.001, time.time() - wall_start)
    if registry_updated:
        _save_failure_registry_v1(workspace_id, failure_registry)
    raw_html_count = len(store.get('pages', {}) or {})
    average_fetch_seconds = total_fetch_seconds / attempted if attempted > 0 else 0.0
    pages_per_minute = (attempted + skipped_existing + skipped_no_url) / elapsed * 60.0 if elapsed > 0 else 0.0
    certification = {'site_pages_count': site_pages_count, 'selected_pages_count': selected_pages_count, 'raw_html_store_count': raw_html_count, 'selected_pages_processed_or_skipped': attempted + skipped_existing + skipped_no_url == selected_pages_count, 'zero_runtime_failures': failed == 0, 'raw_html_complete_for_site_pages': raw_html_count >= site_pages_count, 'ready_for_ucd_rebuild': raw_html_count > 0, 'http_success_rate': round(succeeded / attempted * 100.0, 2) if attempted else 0.0, 'max_consecutive_failures': max_consecutive_failures, 'failure_registry_enabled': True, 'excluded_failures': already_excluded + newly_excluded, 'engine_runtime_failures': temporary_failures, 'expected_http_failures': permanent_failures}
    report = {'ok': True, 'engine': 'enterprise_raw_html_acquisition_engine_v1_1_failure_registry', 'workspace_id': workspace_id, 'dry_run': False, 'resume': resume, 'force': force, 'started_at_utc': started_at, 'finished_at_utc': datetime.now(timezone.utc).isoformat(), 'elapsed_seconds': round(elapsed, 3), 'input': {'site_pages_count': site_pages_count, 'selected_pages_count': selected_pages_count, 'existing_raw_html_count_before': len(existing_ids) - succeeded, 'missing_pages_selected': missing_pages_count, 'missing_only_queue_enabled': bool(resume and (not force)), 'batch_size': batch_size, 'limit': limit}, 'processing': {'attempted': attempted, 'succeeded': succeeded, 'failed': failed, 'skipped_existing': skipped_existing, 'skipped_no_url': skipped_no_url}, 'stores': {'raw_html_store_count': raw_html_count, 'raw_html_store_path': str(_raw_html_store_path_v1(workspace_id))}, 'diagnostics': {'http_status_distribution': http_status_distribution, 'content_type_distribution': content_type_distribution, 'redirect_count': redirect_count, 'retry_attempt_total': retry_attempt_total, 'average_fetch_seconds': round(average_fetch_seconds, 3), 'pages_per_minute': round(pages_per_minute, 3), 'max_consecutive_failures': max_consecutive_failures, 'temporary_failures': temporary_failures, 'permanent_failures': permanent_failures, 'newly_excluded': newly_excluded, 'already_excluded': already_excluded, 'failure_registry_count': len(failure_registry.get('failures', {}) or {}), 'failure_registry_path': str(_failure_registry_path_v1(workspace_id))}, 'certification': certification, 'samples': {'successes': successes[:20], 'errors': errors[:50]}, 'ledger_tail': ledger[-100:]}
    if assigned_mode:

        persisted_store = _load_raw_html_store_v1(workspace_id)
        persisted_pages = persisted_store.get("pages", {})

        from backend.server.stores.raw_html_transaction_guard import (
            _validate_record,
        )

        covered_ids = set()

        for assigned_id in assigned_page_ids:

            record = persisted_pages.get(assigned_id)

            if record is None:
                continue

            _validate_record(
                workspace_id,
                assigned_id,
                record,
            )

            expected_page = assigned_pages_by_id[assigned_id]
            metadata = record.get("metadata")

            if (
                record.get("url") != expected_page["url"]
                or not isinstance(metadata, dict)
                or metadata.get("domain") != expected_domain
                or metadata.get("input_source")
                    != expected_page["source"]
                or any(
                    metadata.get(field) != expected_page[field]
                    for field in (
                        "decision",
                        "category",
                        "reason",
                        "review_pending",
                    )
                )
            ):
                raise ValueError(
                    "ASSIGNED_PERSISTED_PROVENANCE_CONFLICT"
                )

            covered_ids.add(assigned_id)

        missing_assigned_ids = (
            assigned_page_ids - covered_ids
        )

        assigned_complete = (
            not missing_assigned_ids
            and failed == 0
            and skipped_no_url == 0
        )

        report["input"].update({
            "execution_scope": "assigned_urls",
            "expected_domain": expected_domain,
            "assigned_url_count": len(assigned_page_ids),
            "assigned_urls": list(assigned_urls),
        })

        report["certification"].update({
            "assigned_batch_complete": assigned_complete,
            "assigned_record_count": len(covered_ids),
            "assigned_missing_count": len(missing_assigned_ids),
            "assigned_missing_ids": sorted(missing_assigned_ids),

            "raw_html_complete_for_site_pages": (
                assigned_complete
                and len(assigned_page_ids) == site_pages_count
            ),

            "ready_for_ucd_rebuild": False,
        })

        report["ok"] = assigned_complete

        report["status"] = (
            "ASSIGNED_BATCH_COMPLETE"
            if assigned_complete
            else "ASSIGNED_BATCH_INCOMPLETE"
        )

    report_path = _report_path_v1(workspace_id)
    _write_json_v1(report_path, report)
    report['report_path'] = str(report_path)
    return report

def _website_source_url_identity_v1(url):

    from urllib.parse import urlsplit

    if not isinstance(url, str) or not url:
        raise ValueError("Invalid website source URL.")

    parsed = urlsplit(url)

    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Unsupported website source scheme.")

    if (
        not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port not in (None, 80, 443)
        or parsed.fragment
    ):
        raise ValueError("Invalid website source identity.")

    host = parsed.hostname.lower()

    if host.startswith("www."):
        host = host[4:]

    # Alias detection only.
    # This does not replace the canonical Raw HTML ID.

    return (
        host,
        parsed.path or "/",
        parsed.query,
    )


def _build_acquisition_lifecycle_index_v1(
    workspace_id
):

    from backend.server.stores.source_lifecycle_control import (
        load_lifecycle_control,
    )

    registry = load_lifecycle_control(workspace_id)

    if not isinstance(registry, dict):
        raise RuntimeError("Lifecycle registry invalid.")

    if registry.get("workspace_id") != workspace_id:
        raise RuntimeError("Lifecycle workspace mismatch.")

    sources = registry.get("sources")

    if not isinstance(sources, dict):
        raise RuntimeError("Lifecycle source inventory invalid.")

    aliases = {}

    for key, source in sources.items():

        if not isinstance(source, dict):
            raise RuntimeError("Malformed lifecycle source.")

        if not isinstance(key, str):
            raise RuntimeError("Invalid lifecycle source key.")

        if source.get("source_type") != "website":

            if key.startswith("website::"):
                raise RuntimeError(
                    "Website source type mismatch."
                )

            continue

        source_id = source.get("source_id")

        if (
            not isinstance(source_id, str)
            or not source_id
            or key != "website::" + source_id
            or source.get("source_key") != key
        ):
            raise RuntimeError(
                "Website lifecycle identity conflict."
            )

        url = source.get("source_name")

        alias = _website_source_url_identity_v1(url)

        aliases.setdefault(alias, set()).add(source_id)

    return {
        "workspace_id": workspace_id,
        "sources": sources,
        "aliases": aliases,
    }


def _require_acquisition_source_permission_v1(
    *,
    workspace_id,
    url,
    html_id,
    lifecycle_index,
    existing_raw_html=False,
):

    from backend.server.stores.source_lifecycle_control import (
        evaluate_source_synchronization_readiness_v1,
    )

    if lifecycle_index.get("workspace_id") != workspace_id:
        raise PermissionError(
            "ACQUISITION_WORKSPACE_MISMATCH"
        )

    if html_id != _raw_html_id_for_url_v1(url):
        raise PermissionError(
            "ACQUISITION_SOURCE_IDENTITY_MISMATCH"
        )

    alias = _website_source_url_identity_v1(url)

    matches = lifecycle_index["aliases"].get(
        alias, set()
    )

    key = "website::" + html_id

    source = lifecycle_index["sources"].get(key)

    if matches - {html_id}:
        raise PermissionError(
            "ACQUISITION_SOURCE_ALIAS_REQUIRES_RECONCILIATION"
        )

    if source is None:

        if matches or existing_raw_html:
            raise PermissionError(
                "EXISTING_SOURCE_GOVERNANCE_UNCONFIRMED"
            )

        return {
            "eligible": True,
            "mode": "initial_acquisition",
            "source_id": html_id,
        }

    if html_id not in matches:
        raise PermissionError(
            "ACQUISITION_SOURCE_URL_MISMATCH"
        )

    result = evaluate_source_synchronization_readiness_v1(
        workspace_id=workspace_id,
        source_type="website",
        source_id=html_id,
    )

    if (
        not isinstance(result, dict)
        or result.get("workspace_id") != workspace_id
        or result.get("source_key") != key
        or result.get("source_type") != "website"
        or result.get("source_id") != html_id
        or result.get("eligible") is not True
        or result.get("readiness_status") != "READY"
        or result.get("reasons") != []
    ):
        raise PermissionError(
            "SOURCE_SYNCHRONIZATION_DENIED"
        )

    return {
        "eligible": True,
        "mode": "existing_source_synchronization",
        "source_id": html_id,
    }
