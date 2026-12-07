"""Bounded retry adapter for Website Knowledge HTML acquisition.

This adapter does not select URLs, authorize access, persist
HTML, submit runtime jobs, or bypass secure fetch validation.

The supplied fetch_html must be the approved secure acquisition
callback at the trusted server-side integration boundary.
"""

import re
import time

MAX_ATTEMPTS = 3
RETRYABLE_HTTP_STATUSES = frozenset(
    (408, 429, 500, 502, 503, 504)
)

_HTTP_FAILURE = re.compile(
    r"HTTP response not successful: ([0-9]{3})"
)


def is_retryable_knowledge_failure(exc):
    """Classify only explicitly recognized transient failures."""

    if isinstance(exc, (TimeoutError, ConnectionError)):
        return True

    if type(exc) is ValueError:
        match = _HTTP_FAILURE.fullmatch(str(exc))

        return (
            match is not None
            and int(match.group(1)) in RETRYABLE_HTTP_STATUSES
        )

    return False


def fetch_knowledge_html_with_bounded_retry(
    url,
    domain,
    *,
    fetch_html,
    max_attempts=MAX_ATTEMPTS,
    sleep_fn=None,
):
    """Retry recognized temporary failures, never security denials."""

    if not callable(fetch_html):
        raise ValueError("Explicit secure fetch callback required")

    if (
        type(max_attempts) is not int
        or not 1 <= max_attempts <= MAX_ATTEMPTS
    ):
        raise ValueError("Invalid bounded retry attempt limit")

    if sleep_fn is None:
        sleep_fn = time.sleep

    if not callable(sleep_fn):
        raise ValueError("Invalid retry sleep function")

    for attempt in range(1, max_attempts + 1):
        try:
            return fetch_html(url, domain)

        except Exception as exc:
            if (
                attempt >= max_attempts
                or not is_retryable_knowledge_failure(exc)
            ):
                raise

            # Fixed bounded exponential backoff:
            # 0.25 seconds, then 0.50 seconds.
            delay = 0.25 * (2 ** (attempt - 1))
            sleep_fn(delay)

    raise RuntimeError("Unreachable retry state")
