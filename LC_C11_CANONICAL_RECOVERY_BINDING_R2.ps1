& {
    $ErrorActionPreference = 'Stop'
    Set-Location 'C:\Users\HP\Documents\LinkCraftor'
    $Root = (Get-Location).Path
    $Runtime = Join-Path $Root 'backend\server\runtime'
    $Reg = Join-Path $Runtime 'universal_runtime_worker_service_registration.py'
    $Worker = Join-Path $Runtime 'universal_runtime_worker_service.py'
    $Module = Join-Path $Runtime 'c11_canonical_failure_evidence_v1.py'
    $Policy = Join-Path $Runtime 'runtime_registration_execution_policy.py'
    $ExpectedReg = '9fb3aa4c9390e3c677a6d82186d0393e633937a3c025f0d0dd7b981508099323'
    $ExpectedWorker = '1b00067ae2801d9ce3afa8d8f55bcb272d2dd5384c1959ae0546e8571677135a'
    $ExpectedPolicy = 'e2ffe172b92f2976899d8ccc341e24b796dce073457894ade3601b8fb2c3f3ee'
    foreach ($item in @($Reg,$Worker,$Policy)) { if (-not (Test-Path -LiteralPath $item -PathType Leaf)) { throw "Missing source: $item" } }
    if ((Get-FileHash -LiteralPath $Reg -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedReg) { throw 'Registration differs from uploaded version. No changes made.' }
    if ((Get-FileHash -LiteralPath $Worker -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedWorker) { throw 'Worker differs from uploaded version. No changes made.' }
    if ((Get-FileHash -LiteralPath $Policy -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedPolicy) { throw 'C10 policy hash differs. No changes made.' }
    if (Test-Path -LiteralPath $Module) { throw 'C11 canonical evidence adapter already exists; no overwrite.' }
    $Python = (Resolve-Path -LiteralPath '.\.venv\Scripts\python.exe').Path
    $RegOriginal = [System.IO.File]::ReadAllBytes($Reg)
    $Text = [System.Text.Encoding]::UTF8.GetString($RegOriginal)
    $Newline = if ($Text.Contains("`r`n")) { "`r`n" } else { "`n" }
    $Normalized = $Text.Replace("`r`n", "`n")
    $Anchor1 = 'from backend.server.runtime.universal_runtime_worker_scope_contract import validate_trusted_worker_scope'
    $Add1 = @'
from backend.server.runtime.universal_runtime_worker_scope_contract import validate_trusted_worker_scope
from backend.server.runtime.c11_canonical_failure_evidence_v1 import (
    recovery_evidence_from_canonical_worker,
)
'@
    $Anchor2 = '    service.recovery_evidence_provider = recovery_evidence_provider'
    $Add2 = @'
    service.recovery_evidence_provider = (
        recovery_evidence_provider
        if recovery_evidence_provider is not None
        else recovery_evidence_from_canonical_worker
    )
'@
    foreach ($anchor in @($Anchor1,$Anchor2)) {
        if ($Normalized.IndexOf($anchor,[System.StringComparison]::Ordinal) -lt 0 -or $Normalized.IndexOf($anchor,[System.StringComparison]::Ordinal) -ne $Normalized.LastIndexOf($anchor,[System.StringComparison]::Ordinal)) { throw "Missing or nonunique source anchor: $anchor" }
    }
    $Patched = $Normalized.Replace($Anchor1,$Add1.TrimEnd()).Replace($Anchor2,$Add2.TrimEnd())
    $Patched = $Patched.Replace("`n",$Newline)
    $Adapter = @'
"""Read-only recovery routing from verified canonical worker terminal results.

This module does not authorize claims, retries, restarts or state mutation.
"""
from __future__ import annotations

from backend.server.orchestration.models import JOB_STATUS_FAILED
from backend.server.runtime.reliability.failure_classification_containment import (
    FailureRetryability,
    RuntimeFailureDomain,
    RuntimeFailureEvidence,
    RuntimeFailureIdentity,
    RuntimeFailureScope,
    RuntimeFailureSeverity,
    evaluate_failure_containment,
)
from backend.server.runtime.reliability.recovery_coordination import RecoveryCoordinationEvidence


def recovery_evidence_from_canonical_worker(*, result=None, error=None) -> RecoveryCoordinationEvidence:
    """Classify observed facts only; avoid inventing execution/fence identities."""
    if result is not None and error is not None:
        raise ValueError("Provide exactly one failure source")
    if result is not None:
        if not isinstance(result, dict) or not (
            result.get("schema_version") == "universal_runtime_worker_result_v1"
            and result.get("worker_status") == "FAILED"
            and result.get("job_claimed") is True
            and result.get("terminal_status") == JOB_STATUS_FAILED
            and result.get("canonical_job_id_preserved") is True
        ):
            raise ValueError("Verified canonical persisted FAILED result required")
        job_id = result.get("job_id")
        if type(job_id) is not str or not job_id.strip():
            raise ValueError("Canonical job identity is required")
        worker_id = result.get("worker_id")
        if worker_id != "universal_runtime_worker_v1":
            raise ValueError("Canonical worker identity mismatch")
        evidence = RuntimeFailureEvidence(
            failure_code="canonical_runtime_dispatch_failed",
            message="Canonical worker reported persisted FAILED terminal job state.",
            domain=RuntimeFailureDomain.HANDLER,
            severity=RuntimeFailureSeverity.ERROR,
            scope=RuntimeFailureScope.JOB,
            retryability=FailureRetryability.UNKNOWN,
            identity=RuntimeFailureIdentity(job_id=job_id, worker_id=worker_id),
            source_component="universal_runtime_worker_v1",
            source_reference=job_id,
        )
    elif isinstance(error, Exception):
        # The poll-loop exception does not prove a job was claimed, nor
        # whether execution, queue, authorization or persistence failed.
        evidence = RuntimeFailureEvidence(
            failure_code="worker_poll_loop_exception_unclassified",
            message="Worker polling loop exited on an unclassified exception.",
            domain=RuntimeFailureDomain.UNKNOWN,
            severity=RuntimeFailureSeverity.ERROR,
            scope=RuntimeFailureScope.WORKER,
            retryability=FailureRetryability.UNKNOWN,
            identity=RuntimeFailureIdentity(worker_id="universal_runtime_worker_v1"),
            source_component="universal_runtime_worker_service",
            source_reference="universal_runtime_worker_v1",
        )
    else:
        raise ValueError("Canonical worker failure evidence required")
    return RecoveryCoordinationEvidence(
        containment_decision=evaluate_failure_containment(evidence),
        source_reference=evidence.source_reference,
    )
'@
    $Stamp = Get-Date -Format 'yyyyMMdd_HHmmss_fff'
    $StagedReg = Join-Path $env:TEMP "LC_C11_REG_$Stamp.py"
    $StagedModule = Join-Path $env:TEMP "LC_C11_ADAPTER_$Stamp.py"
    $Backup = "$Reg.C11_before_$Stamp.bak"
    $Verifier = Join-Path $env:TEMP "LC_C11_VERIFY_$Stamp.py"
    $VerifierSource = @'
import ast
import sys
from pathlib import Path
for name in sys.argv[1:]:
    path = Path(name)
    ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
print("[PASS] Both Python sources parse")
'@
    try {
        [System.IO.File]::WriteAllText($Verifier,$VerifierSource,[System.Text.UTF8Encoding]::new($false))
        [System.IO.File]::WriteAllText($StagedReg,$Patched,[System.Text.UTF8Encoding]::new($false))
        [System.IO.File]::WriteAllText($StagedModule,$Adapter,[System.Text.UTF8Encoding]::new($false))
        & $Python -B $Verifier $StagedReg $StagedModule
        if ($LASTEXITCODE -ne 0) { throw 'Candidate syntax verification failed.' }
        [System.IO.File]::WriteAllBytes($Backup,$RegOriginal)
        if ((Get-FileHash -LiteralPath $Backup -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedReg) { throw 'Backup verification failed' }
        try {
            Copy-Item -LiteralPath $StagedModule -Destination $Module -ErrorAction Stop
            Copy-Item -LiteralPath $StagedReg -Destination $Reg -Force -ErrorAction Stop
            & $Python -B $Verifier $Reg $Module
            if ($LASTEXITCODE -ne 0) { throw 'Installed files failed syntax check.' }
            if ((Get-FileHash -LiteralPath $Worker -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedWorker) { throw 'Worker unexpectedly changed' }
            if ((Get-FileHash -LiteralPath $Policy -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedPolicy) { throw 'C10 policy unexpectedly changed' }
        } catch {
            [System.IO.File]::WriteAllBytes($Reg,$RegOriginal)
            Remove-Item -LiteralPath $Module -Force -ErrorAction SilentlyContinue
            throw
        }
        Write-Host '[PASS] C11 canonical persisted-failure evidence bound.' -ForegroundColor Green
        Write-Host '[PASS] C11 exceptional worker failure routed to conservative escalation.' -ForegroundColor Green
        Write-Host '[PASS] C10 and worker code unchanged; activation remains disabled.' -ForegroundColor Green
        Write-Host '[OPEN] C09 execution/orchestration metrics still require actual authoritative evidence and a configured metric sink.' -ForegroundColor Yellow
        Write-Host "Backup: $Backup"
    } finally {
        Remove-Item -LiteralPath $StagedReg,$StagedModule,$Verifier -Force -ErrorAction SilentlyContinue
    }
}
