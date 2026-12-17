# start_server.ps1 â€” reliable starter for LinkCraftor (Windows/PowerShell)
$ErrorActionPreference = "Stop"

# 1) Go to project root
Set-Location "C:\Users\HP\Documents\LinkCraftor"

# 2) Make a virtual environment if missing
$Python = Join-Path (Get-Location).Path ".venv\Scripts\python.exe"
if (!(Test-Path -LiteralPath $Python -PathType Leaf)) {
  throw "Qualified application environment missing. Provision dependencies before server startup."
}

# 3) Activate venv
& ".\.venv\Scripts\Activate.ps1"

# 4) Ensure required packages
$DependencyPreflight = @'
import sys
import json
import re
import hashlib
import importlib.metadata as md

from pathlib import Path

root = Path(sys.argv[1]).resolve()
mode = sys.argv[2]

def normalize(name):
    return re.sub(r"[-_.]+", "-", name).lower()

def fail(message):
    print("[DEPENDENCY PREFLIGHT FAIL]", message)
    sys.exit(1)

try:

    if Path(sys.prefix).resolve() != (
        root / ".venv"
    ).resolve():

        fail("Unexpected application Python environment.")

    authority_path = (
        root
        / "qualification_evidence/semantic_reader"
        / "semantic_reader_qualification_authority_v1.json"
    )

    evidence = json.loads(
        authority_path.read_text(encoding="utf-8")
    )

    if evidence.get("application_integration_completed") is not True:

        fail("Reader dependency integration is incomplete.")

    if evidence.get("schema_version") != (
        "semantic_reader_qualification_authority_v1"
    ):

        fail("Unexpected qualification evidence schema.")

    expected = evidence[
        "qualified_local_application_packages"
    ]

    actual = {}

    for item in md.distributions():

        name = item.metadata.get("Name")

        if name:

            key = normalize(name)

            if key in actual:

                fail("Duplicate installed distribution: " + key)

            actual[key] = item.version

    if mode == "NEGATIVE_VERSION_CONTROL":

        expected = dict(expected)
        expected["click"] = "0.0.0"

    elif mode != "NORMAL":

        fail("Unsupported preflight mode.")

    mismatches = {
        name: {
            "expected": version,
            "actual": actual.get(name)
        }
        for name, version in expected.items()
        if actual.get(name) != version
    }

    unexpected = sorted(set(actual) - set(expected))

    if mismatches or unexpected:

        fail(json.dumps({
            "version_mismatches": mismatches,
            "unexpected_distributions": unexpected
        }, sort_keys=True))

    model = md.distribution("en-core-web-trf")

    provenance = json.loads(
        model.read_text("direct_url.json")
    )

    archive = provenance.get("archive_info", {})

    archive_hash = archive.get(
        "hashes", {}
    ).get("sha256")

    if archive_hash is None:

        legacy = archive.get("hash", "")

        if legacy.startswith("sha256="):

            archive_hash = legacy.split("=", 1)[1]

    if archive_hash != evidence["model_archive_sha256"]:

        fail("Transformer archive provenance mismatch.")

    for relative, expected_hash in evidence[
        "installed_dependency_fingerprints"
    ].items():

        path = (root / relative).resolve()

        if not path.is_relative_to(root):

            fail("Invalid dependency evidence path.")

        if not path.is_file():

            fail("Missing dependency configuration: " + relative)

        actual_hash = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()

        if actual_hash != expected_hash:

            fail("Dependency configuration changed: " + relative)

    print(
        "[DEPENDENCY PREFLIGHT PASS]",
        len(actual),
        "qualified distributions;",
        len(evidence["reader_dependency_closure"]),
        "reader dependencies."
    )

except Exception as exc:

    fail(type(exc).__name__ + ": " + str(exc))
'@
$DependencyPreflight | & $Python -B - (Get-Location).Path "NORMAL"
if ($LASTEXITCODE -ne 0) {
  throw "Qualified dependency preflight failed."
}
& $Python -m pip check
if ($LASTEXITCODE -ne 0) {
  throw "Application dependency compatibility failed."
}

# 5) Choose a free port (prefer 8001, else 8003)
$port = 8001
$inUse = (Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue)
if ($inUse) {
  Write-Host "Port $port busy. Switching to 8003."
  $port = 8003
}

# 6) Canonical FastAPI backend startup
# Port is passed directly to Uvicorn.

# 7) Start the server
Write-Host "Starting server on http://127.0.0.1:$port ..."
& $Python -m uvicorn backend.server.main:app --host 127.0.0.1 --port $port
