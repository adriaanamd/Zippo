<#
.SYNOPSIS
Runs migrations + seed against the locally installed PostgreSQL service.
#>
param(
    [switch]$SkipMigrate,
    [switch]$SkipSeed
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $RepoRoot "zippo-backend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
$AlembicExe = Join-Path $BackendDir ".venv\Scripts\alembic.exe"

if (-not $env:ZIPPO_DATABASE_URL) {
    $env:ZIPPO_DATABASE_URL = "postgresql+psycopg://zippo:zippo@localhost:5432/zippo"
}

Write-Host "[zippo-db] Using local PostgreSQL at localhost:5432."

if (-not $SkipMigrate -and (Test-Path $AlembicExe)) {
    Write-Host "[zippo-db] Running Alembic migrations..."
    Push-Location $BackendDir
    try {
        & $AlembicExe upgrade head
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    } finally {
        Pop-Location
    }
}

if (-not $SkipSeed -and (Test-Path $VenvPython)) {
    Write-Host "[zippo-db] Seeding catalog directly into PostgreSQL (host-side)..."
    Push-Location $BackendDir
    try {
        & $VenvPython -m zippo.seed
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    } finally {
        Pop-Location
    }
}

Write-Host "[zippo-db] Database ready."
