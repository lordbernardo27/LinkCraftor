"""Website Knowledge HTTPS fetching boundary.

Security:
- Knowledge URL classification on every hop
- Existing crawler redirect and IP safety validation
- All DNS answers must be globally routable
- Connect to a validated IP, not a second hostname lookup
- Verified TLS SNI and certificate hostname
- No automatic redirects or proxy inheritance
- Bounded redirect chain and response size

Not wired into production acquisition.
"""

from __future__ import annotations

import http.client
import ipaddress
import socket
import ssl
from urllib.parse import urljoin, urlsplit

from backend.server.crawler.seed_eligibility import (
    resolve_seed_hostname,
    validate_seed_public_network_safety,
    validate_seed_redirect_target,
)
from backend.server.pipelines.connect_domain.website_knowledge_pipeline.url_cleaner import (
    classify_knowledge_url,
)

MAX_REDIRECTS = 5
MAX_BYTES = 5 * 1024 * 1024


def prepare_secure_hop(url, domain, *, resolver=socket.getaddrinfo):
    """Validate one HTTPS hop and its entire DNS answer set."""
    evidence = validate_seed_redirect_target(url)
    if evidence.passed is not True:
        raise ValueError("Unsafe redirect URL")

    normalized = evidence.details.get("normalized_target")
    if not isinstance(normalized, str):
        raise ValueError("Missing normalized redirect target")

    parsed = urlsplit(normalized)

    if (
        parsed.scheme != "https"
        or parsed.port not in (None, 443)
        or parsed.username is not None
        or parsed.password is not None
        or parsed.hostname != domain
    ):
        raise ValueError("HTTPS connected-domain policy denied")

    verdict = classify_knowledge_url(normalized, domain)

    if (
        verdict.decision not in ("ACCEPT", "REVIEW")
        or verdict.url != normalized
    ):
        raise ValueError("Knowledge URL policy denied")

    addresses = resolve_seed_hostname(
        parsed.hostname,
        resolver=resolver,
    )

    safety = validate_seed_public_network_safety(addresses)

    if safety.passed is not True:
        raise ValueError("Unsafe DNS address set")

    if not addresses:
        raise ValueError("Empty DNS answer set")

    return {
        "url": normalized,
        "hostname": parsed.hostname,
        "ip": addresses[0],
        "addresses": tuple(addresses),
        "path": (
            (parsed.path or "/")
            + ("?" + parsed.query if parsed.query else "")
        ),
        "decision": verdict.decision,
    }


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    """TLS connection directly to a previously validated IP."""

    def __init__(self, *, hostname, ip, timeout):
        context = ssl.create_default_context()
        super().__init__(
            hostname,
            port=443,
            timeout=timeout,
            context=context,
        )
        self._validated_ip = ip

    def connect(self):
        address = ipaddress.ip_address(self._validated_ip)
        family = (
            socket.AF_INET6
            if address.version == 6
            else socket.AF_INET
        )

        raw = socket.socket(family, socket.SOCK_STREAM)
        raw.settimeout(self.timeout)

        try:
            destination = (
                (str(address), 443, 0, 0)
                if address.version == 6
                else (str(address), 443)
            )

            raw.connect(destination)

            peer = ipaddress.ip_address(
                raw.getpeername()[0]
            )

            if peer != address:
                raise ValueError("Connected IP differs from approved IP")

            self.sock = self._context.wrap_socket(
                raw,
                server_hostname=self.host,
            )
        except BaseException:
            raw.close()
            raise


def _decode_knowledge_html_body(body, content_type):
    """Decode bounded HTML using its declared character encoding.

    Preserve UTF-8 fallback behavior for missing or
    unsupported character encodings.
    """

    import codecs
    from email.message import Message

    if not isinstance(body, bytes):
        raise ValueError("HTML response body must be bytes")

    if not isinstance(content_type, str):
        raise ValueError("Invalid HTML content type")

    # UTF-32 must be checked before UTF-16 because
    # their little-endian byte-order markers overlap.

    if body.startswith(codecs.BOM_UTF32_LE) or body.startswith(
        codecs.BOM_UTF32_BE
    ):
        return body.decode("utf-32", errors="replace")

    if body.startswith(codecs.BOM_UTF8):
        return body.decode("utf-8-sig", errors="replace")

    if body.startswith(codecs.BOM_UTF16_LE) or body.startswith(
        codecs.BOM_UTF16_BE
    ):
        return body.decode("utf-16", errors="replace")

    message = Message()

    try:
        message["Content-Type"] = content_type
        charset = message.get_content_charset()
    except (TypeError, ValueError):
        charset = None

    if isinstance(charset, str):
        charset = charset.strip().lower()
    else:
        charset = ""

    if charset and len(charset) <= 80:

        try:

            codec = codecs.lookup(charset)

            return body.decode(
                codec.name,
                errors="replace",
            )

        except (
            LookupError,
            UnicodeError,
            TypeError,
            ValueError,
        ):
            pass

    return body.decode(
        "utf-8",
        errors="replace",
    )


def secure_fetch_knowledge_html(
    url,
    domain,
    *,
    resolver=socket.getaddrinfo,
    connection_factory=None,
    max_redirects=MAX_REDIRECTS,
    max_bytes=MAX_BYTES,
    timeout=15,
):
    """Fetch HTML through validated, pinned HTTPS hops.

    connection_factory is for isolated offline tests only.
    No runtime or job submission occurs here.
    """
    if (
        type(max_redirects) is not int
        or not 0 <= max_redirects <= MAX_REDIRECTS
        or type(max_bytes) is not int
        or not 0 < max_bytes <= MAX_BYTES
        or not 0 < timeout <= 30
    ):
        raise ValueError("Invalid security limits")

    current = url
    history = []
    seen = set()

    for hop_number in range(max_redirects + 1):
        hop = prepare_secure_hop(
            current,
            domain,
            resolver=resolver,
        )

        if hop["url"] in seen:
            raise ValueError("Redirect loop detected")

        seen.add(hop["url"])

        if connection_factory is None:
            connection = _PinnedHTTPSConnection(
                hostname=hop["hostname"],
                ip=hop["ip"],
                timeout=timeout,
            )
        else:
            connection = connection_factory(hop)

        try:
            connection.request(
                "GET",
                hop["path"],
                headers={
                    "Host": hop["hostname"],
                    "User-Agent": "LinkCraftor-Knowledge/1.0",
                    "Accept": "text/html,application/xhtml+xml",
                    "Accept-Encoding": "identity",
                    "Connection": "close",
                },
            )

            response = connection.getresponse()
            status = int(response.status)
            location = response.getheader("Location")
            content_type = (
                response.getheader("Content-Type") or ""
            ).lower()

            if status in (301, 302, 303, 307, 308):
                if not location:
                    raise ValueError(
                        "Redirect response missing Location"
                    )

                if hop_number >= max_redirects:
                    raise ValueError("Redirect limit exceeded")

                next_url = urljoin(hop["url"], location)

                # The next iteration validates the complete
                # redirect URL and its fresh DNS answer set.
                history.append(hop["url"])
                current = next_url
                continue

            if not 200 <= status < 300:
                raise ValueError(
                    f"HTTP response not successful: {status}"
                )

            if not (
                "text/html" in content_type
                or "application/xhtml+xml" in content_type
            ):
                raise ValueError("Response is not HTML")

            length_header = response.getheader("Content-Length")
            if length_header:
                try:
                    declared_size = int(length_header)
                except ValueError:
                    raise ValueError(
                        "Invalid Content-Length"
                    ) from None

                if declared_size < 0 or declared_size > max_bytes:
                    raise ValueError("HTML body exceeds byte limit")

            body = response.read(max_bytes + 1)

            if not body or len(body) > max_bytes:
                raise ValueError(
                    "HTML body empty or exceeds byte limit"
                )

            return {
                "ok": True,
                "status_code": status,
                "final_url": hop["url"],
                "redirected": bool(history),
                "redirect_history": history,
                "content_type": content_type,
                "html": _decode_knowledge_html_body(body, content_type),
                "byte_length": len(body),
                "validated_ip": hop["ip"],
                "decision": hop["decision"],
            }
        finally:
            connection.close()

    raise ValueError("Redirect chain not completed")
