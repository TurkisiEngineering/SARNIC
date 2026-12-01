# Regenerate ENV-01 through ENV-07 (.prt + .stp) from spec/params.yaml using NX 2206.
param(
    [string]$Launcher = "C:\Users\marya\.claude\skills\nx-journal-core\scripts\run_journal.ps1",
    [int]$TimeoutSec = 900
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
$ScriptPath = Join-Path $PSScriptRoot "build_env_01_07.py"
$ParamsPath = Join-Path $RepoRoot "spec\params.yaml"
$OutDir = Join-Path $RepoRoot "ref\envelopes"
$WorkDir = Join-Path $RepoRoot "_work\env_01_07"

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
New-Item -ItemType Directory -Force -Path $WorkDir | Out-Null

$env:NXJ_MAX_PARALLEL = "3"
& $Launcher `
    -Script $ScriptPath `
    -WorkDir $WorkDir `
    -JArgs $ParamsPath, $OutDir, $WorkDir `
    -HintFiles (Join-Path $WorkDir "result.json") `
    -TimeoutSec $TimeoutSec

$ResultFile = Join-Path $WorkDir "result.json"
if (-not (Test-Path $ResultFile)) {
    throw "result.json not written at $ResultFile"
}
$res = Get-Content $ResultFile -Raw | ConvertFrom-Json
Write-Host "Journal verdict: $($res.result)"
if ($res.result -ne "PASS") {
    throw "ENV-01..ENV-07 build FAILED. See $ResultFile"
}
