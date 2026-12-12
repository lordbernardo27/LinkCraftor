$ErrorActionPreference = "Stop"
$ProjectRoot = (Get-Location).Path
$Target = Join-Path $ProjectRoot "backend\server\website_unified_content\certified_wuc_input.py"
$ExpectedOriginal = "c784b316c644e06636a7258322318603df3c2346554b73f603db56f5e6ff927f"
$ExpectedPatched = "df818a7a4c0e55f7da40ae83bf4b207f6a832b0e815a30fee6b189c441cdd94a"
$Source = Join-Path $PSScriptRoot "certified_wuc_input.py"
$Test = Join-Path $PSScriptRoot "test_native_v3_handoff.py"
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path (Join-Path $ProjectRoot "backend\server\main.py"))) { throw "STOP: Start from LinkCraftor project root." }
foreach ($file in @($Target, $Source, $Test, $Python)) { if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "STOP: Missing $file" } }
$Actual = (Get-FileHash -LiteralPath $Target -Algorithm SHA256).Hash.ToLowerInvariant()
if ($Actual -ne $ExpectedOriginal) { throw "STOP: Current file hash differs from inspected original. No changes applied. Current SHA256=$Actual" }
if ((Get-FileHash -LiteralPath $Source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedPatched) { throw "STOP: Patch package hash mismatch." }
$CheckSyntax = @'
import ast,sys
for name in sys.argv[1:]:
    with open(name,'r',encoding='utf-8-sig') as f: ast.parse(f.read(),filename=name)
print('PASS: Python source syntax verified')
'@
$CheckSyntax | & $Python -B - $Source $Test
if ($LASTEXITCODE -ne 0) { throw "STOP: Patch source has invalid Python syntax." }
$Stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$Backup = "$Target.E13E14_backup_$Stamp"
Copy-Item -LiteralPath $Target -Destination $Backup -ErrorAction Stop
Write-Host "[PASS] Original backed up: $Backup" -ForegroundColor Green
try {
    Copy-Item -LiteralPath $Source -Destination $Target -Force -ErrorAction Stop
    $PostHash = (Get-FileHash -LiteralPath $Target -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($PostHash -ne $ExpectedPatched) { throw "Patched source hash mismatch." }
    & $Python -B $Test
    if ($LASTEXITCODE -ne 0) { throw "Native V3 regression failed." }
    Write-Host "[PASS] Verified V3→WUC input reader patch installed." -ForegroundColor Green
    Write-Host "[PASS] Isolated regression tests complete." -ForegroundColor Green
    Write-Host "[REVIEW] Real V3 certification and persistence still require separately authorized integration testing." -ForegroundColor Yellow
    Write-Host "PRODUCTION ACTIVATION: NO-GO"
} catch {
    Copy-Item -LiteralPath $Backup -Destination $Target -Force
    Write-Host "[ROLLBACK] Original restored from $Backup" -ForegroundColor Yellow
    throw
}
