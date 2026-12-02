from __future__ import annotations

import sys
import socket
import ssl
import http.client

from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.server.crawler import seed_eligibility as module

from backend.server.crawler.seed_eligibility import (
    SeedEligibilityReasonCode,
    probe_seed_target_reachability,
    validate_seed_target_reachability,
)

checks = {}


def check(name, condition):

    checks[name] = bool(condition)

    print(
        f"[{'PASS' if condition else 'FAIL'}] {name}"
    )


def rejected(function):

    try:
        function()

    except ValueError:
        return True

    return False


TARGET = "https://example.com/article?version=1"
PUBLIC_IP = "8.8.8.8"


print("=" * 75)
print("PHASE 2.6.5 - TRANSPORT-LEVEL VERIFICATION")
print("=" * 75)


# ---------------------------------------------------------
# A. Direct SSRF protection
# ---------------------------------------------------------

print("\nSECTION A - DIRECT SSRF PROTECTION")

unsafe_addresses = [
    "127.0.0.1",
    "10.0.0.1",
    "172.16.0.1",
    "192.168.1.1",
    "169.254.169.254",
    "0.0.0.0",
    "100.64.0.1",
    "224.0.0.1",
    "::1",
    "::",
    "fc00::1",
    "fe80::1",
    "::ffff:127.0.0.1",
    "not-an-ip-address",
]

with patch.object(
    module.socket,
    "create_connection",
) as connect:

    for address in unsafe_addresses:

        result = rejected(
            lambda: probe_seed_target_reachability(
                TARGET,
                address=address,
            )
        )

        check(
            f"direct rejection: {address}",
            result,
        )

    check(
        "unsafe addresses never open sockets",
        connect.call_count == 0,
    )


# ---------------------------------------------------------
# B. Complete address-set safety
# ---------------------------------------------------------

print("\nSECTION B - ADDRESS-SET SAFETY")

address_sets = [
    ["127.0.0.1"],
    [PUBLIC_IP, "127.0.0.1"],
    ["127.0.0.1", PUBLIC_IP],
    [PUBLIC_IP, "169.254.169.254"],
    [PUBLIC_IP, "::1"],
    [PUBLIC_IP, "not-an-ip-address"],
]

for index, addresses in enumerate(address_sets, 1):

    fake_probe = Mock()

    evidence = validate_seed_target_reachability(
        TARGET,
        addresses=addresses,
        probe=fake_probe,
    )

    check(
        f"address set {index}: rejected",
        evidence.passed is False,
    )

    check(
        f"address set {index}: unsafe reason preserved",
        evidence.reason_code
        == SeedEligibilityReasonCode.UNSAFE_NETWORK_TARGET,
    )

    check(
        f"address set {index}: no probe executed",
        fake_probe.call_count == 0,
    )


# ---------------------------------------------------------
# C. Invalid timeout protection
# ---------------------------------------------------------

print("\nSECTION C - TIMEOUT VALIDATION")

invalid_timeouts = [
    0,
    -1,
    float("inf"),
    float("-inf"),
    float("nan"),
    True,
    False,
    "8",
    None,
]

with patch.object(
    module.socket,
    "create_connection",
) as connect:

    for timeout in invalid_timeouts:

        check(
            f"invalid timeout rejected: {timeout!r}",
            rejected(
                lambda: probe_seed_target_reachability(
                    TARGET,
                    address=PUBLIC_IP,
                    timeout_seconds=timeout,
                )
            ),
        )

    check(
        "invalid timeouts never open sockets",
        connect.call_count == 0,
    )


# ---------------------------------------------------------
# Controlled transport fixture
# ---------------------------------------------------------

def response(status, headers=None):

    result = Mock()

    result.status = status
    result.reason = "Controlled response"

    result.getheaders.return_value = (
        headers or []
    )

    return result


# ---------------------------------------------------------
# D. IP pinning and HTTPS transport
# ---------------------------------------------------------

print("\nSECTION D - IP PINNING AND HTTPS")

raw_socket = Mock()
tls_socket = Mock()
context = Mock()
connection = Mock()

http_response = response(200)

context.wrap_socket.return_value = tls_socket

connection.getresponse.return_value = http_response

with (
    patch.object(
        module.socket,
        "create_connection",
        return_value=raw_socket,
    ) as connect,

    patch.object(
        module.ssl,
        "create_default_context",
        return_value=context,
    ) as create_context,

    patch.object(
        module.http.client,
        "HTTPConnection",
        return_value=connection,
    ) as http_connection,
):

    result = probe_seed_target_reachability(
        TARGET,
        address=PUBLIC_IP,
        timeout_seconds=8.0,
    )

    check(
        "public HTTPS target reachable",
        result["reachable"] is True,
    )

    check(
        "HTTP status preserved",
        result["status"] == 200,
    )

    check(
        "validated numeric IP used for connection",
        connect.call_args.args[0]
        == (PUBLIC_IP, 443),
    )

    check(
        "only one network connection requested",
        connect.call_count == 1,
    )

    check(
        "connection timeout supplied",
        connect.call_args.kwargs["timeout"] == 8.0,
    )

    check(
        "socket timeout configured",
        raw_socket.settimeout.call_args.args
        == (8.0,),
    )

    check(
        "default TLS context requested",
        create_context.call_count == 1,
    )

    check(
        "TLS receives pinned raw socket",
        context.wrap_socket.call_args.args[0]
        is raw_socket,
    )

    check(
        "TLS original hostname preserved",
        context.wrap_socket.call_args.kwargs[
            "server_hostname"
        ] == "example.com",
    )

    check(
        "HTTP connection receives TLS socket",
        connection.sock is tls_socket,
    )

    request = connection.request.call_args

    check(
        "HEAD method used initially",
        request.args[0] == "HEAD",
    )

    check(
        "request path and query preserved",
        request.args[1]
        == "/article?version=1",
    )

    check(
        "original Host header preserved",
        request.kwargs["headers"]["Host"]
        == "example.com",
    )

    check(
        "connection close header present",
        request.kwargs["headers"]["Connection"]
        == "close",
    )

    check(
        "response closed",
        http_response.close.call_count == 1,
    )

    check(
        "HTTP connection closed",
        connection.close.call_count == 1,
    )


# Check actual default TLS context settings without
# opening a network connection.

actual_context = ssl.create_default_context()

check(
    "default TLS requires certificates",
    actual_context.verify_mode == ssl.CERT_REQUIRED,
)

check(
    "default TLS verifies hostnames",
    actual_context.check_hostname is True,
)


# ---------------------------------------------------------
# E. Redirect isolation
# ---------------------------------------------------------

print("\nSECTION E - REDIRECT ISOLATION")

redirect_locations = [
    "https://www.example.com/new",
    "/relative-location",
    "http://127.0.0.1/private",
]

for location in redirect_locations:

    connection = Mock()

    connection.getresponse.return_value = response(
        302,
        [("Location", location)],
    )

    with (
        patch.object(
            module.socket,
            "create_connection",
            return_value=Mock(),
        ) as connect,

        patch.object(
            module.http.client,
            "HTTPConnection",
            return_value=connection,
        ),
    ):

        result = probe_seed_target_reachability(
            "http://example.com/article",
            address=PUBLIC_IP,
        )

        check(
            f"redirect detected: {location}",
            result["redirect_detected"] is True,
        )

        check(
            f"redirect location preserved: {location}",
            result["location"] == location,
        )

        check(
            f"redirect not followed: {location}",
            connect.call_count == 1
            and connection.request.call_count == 1,
        )


# ---------------------------------------------------------
# F. HEAD-to-GET fallback
# ---------------------------------------------------------

print("\nSECTION F - HEAD-TO-GET FALLBACK")

for status in (405, 501):

    first_connection = Mock()
    second_connection = Mock()

    first_response = response(status)
    second_response = response(206)

    first_connection.getresponse.return_value = (
        first_response
    )

    second_connection.getresponse.return_value = (
        second_response
    )

    with (
        patch.object(
            module.socket,
            "create_connection",
            side_effect=[Mock(), Mock()],
        ) as connect,

        patch.object(
            module.http.client,
            "HTTPConnection",
            side_effect=[
                first_connection,
                second_connection,
            ],
        ),
    ):

        result = probe_seed_target_reachability(
            "http://example.com/article",
            address=PUBLIC_IP,
        )

        check(
            f"{status}: fallback succeeds",
            result["reachable"] is True,
        )

        check(
            f"{status}: fallback recorded",
            result["head_fallback_used"] is True,
        )

        check(
            f"{status}: exactly two connections",
            connect.call_count == 2,
        )

        check(
            f"{status}: initial HEAD request",
            first_connection.request.call_args.args[0]
            == "HEAD",
        )

        check(
            f"{status}: fallback GET request",
            second_connection.request.call_args.args[0]
            == "GET",
        )

        check(
            f"{status}: range header enforced",
            second_connection.request.call_args.kwargs[
                "headers"
            ]["Range"] == "bytes=0-0",
        )

        check(
            f"{status}: both connections closed",
            first_connection.close.call_count == 1
            and second_connection.close.call_count == 1,
        )

        check(
            f"{status}: both responses closed",
            first_response.close.call_count == 1
            and second_response.close.call_count == 1,
        )


# ---------------------------------------------------------
# G. Failure and resource cleanup
# ---------------------------------------------------------

print("\nSECTION G - FAILURE AND RESOURCE CLEANUP")

for error in (
    TimeoutError("controlled timeout"),
    ConnectionRefusedError("controlled refusal"),
    OSError("controlled network failure"),
):

    with patch.object(
        module.socket,
        "create_connection",
        side_effect=error,
    ):

        result = probe_seed_target_reachability(
            TARGET,
            address=PUBLIC_IP,
        )

        check(
            f"{type(error).__name__}: unreachable",
            result["reachable"] is False,
        )

        check(
            f"{type(error).__name__}: error recorded",
            type(error).__name__ in result["error"],
        )


raw_socket = Mock()
context = Mock()

context.wrap_socket.side_effect = (
    ssl.SSLCertVerificationError(
        "controlled certificate failure"
    )
)

with (
    patch.object(
        module.socket,
        "create_connection",
        return_value=raw_socket,
    ),

    patch.object(
        module.ssl,
        "create_default_context",
        return_value=context,
    ),

    patch.object(
        module.http.client,
        "HTTPConnection",
    ) as http_connection,
):

    result = probe_seed_target_reachability(
        TARGET,
        address=PUBLIC_IP,
    )

    check(
        "TLS certificate failure rejected",
        result["reachable"] is False,
    )

    check(
        "TLS failure prevents HTTP request",
        http_connection.call_count == 0,
    )

    check(
        "TLS failure closes raw socket",
        raw_socket.close.call_count == 1,
    )


connection = Mock()

connection.getresponse.side_effect = (
    http.client.RemoteDisconnected(
        "controlled disconnect"
    )
)

with (
    patch.object(
        module.socket,
        "create_connection",
        return_value=Mock(),
    ),

    patch.object(
        module.http.client,
        "HTTPConnection",
        return_value=connection,
    ),
):

    result = probe_seed_target_reachability(
        "http://example.com/article",
        address=PUBLIC_IP,
    )

    check(
        "HTTP disconnect produces failure",
        result["reachable"] is False,
    )

    check(
        "HTTP disconnect closes connection",
        connection.close.call_count == 1,
    )


# ---------------------------------------------------------
# Final verification summary
# ---------------------------------------------------------

passed = sum(checks.values())
total = len(checks)

print("\n" + "=" * 75)
print("PHASE 2.6.5 - TRANSPORT VERIFICATION SUMMARY")
print("=" * 75)

print(f"CHECKS EXECUTED: {total}")
print(f"CHECKS PASSED:   {passed}")
print(f"CHECKS FAILED:   {total - passed}")

print("LIVE NETWORK REQUESTS: NO")
print("PRODUCTION PROBE EXECUTED: YES")
print("NETWORK OPERATIONS SIMULATED: YES")
print("PRODUCTION CODE MODIFIED: NO")

if passed != total:

    print("\nFAILED CHECKS:")

    for name, result in checks.items():

        if not result:
            print(f"FAIL | {name}")

    raise SystemExit(1)

print("\nPHASE 2.6.5 TRANSPORT VERIFICATION: PASS")
print("=" * 75)
