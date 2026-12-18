$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$pseBundledPython = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
if (Test-Path -LiteralPath $pseBundledPython) {
    & $pseBundledPython -B (Join-Path $PSScriptRoot 'run.py') @args
} else {
    python -B (Join-Path $PSScriptRoot 'run.py') @args
}
