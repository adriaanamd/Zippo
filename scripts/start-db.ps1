<#
.SYNOPSIS
Starts only the PostgreSQL (PostGIS + pgvector) database container separately and runs migrations + seed.
#>
param(
    [switch]$SkipMigrate,
    [switch]$SkipSeed
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$ComposeFile = Join-Path $RepoRoot "zippo-backend\docker-compose.yml"
$BackendDir = Join-Path $RepoRoot "zippo-backend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
$AlembicExe = Join-Path $BackendDir ".venv\Scripts\alembic.exe"

Write-Host "[zippo-db] Starting PostgreSQL (PostGIS + pgvector) container..."
docker compose -f $ComposeFile up -d --build postgres
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[zippo-db] Waiting for PostgreSQL healthcheck..."
for ($i = 0; $i -lt 30; $i++) {
    $cid = docker compose -f $ComposeFile ps -q postgres
    if ($cid) {
        $health = docker inspect --format "{{.State.Health.Status}}" $cid 2>$null
        if ($health -eq "healthy") {
            Write-Host "[zippo-db] PostgreSQL is healthy on localhost:5432."
            break
        }
    }
    Start-Sleep -Seconds 1
}

if (-not $env:ZIPPO_DATABASE_URL) {
    $env:ZIPPO_DATABASE_URL = "postgresql+psycopg://zippo:zippo@localhost:5432/zippo"
}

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
    Write-Host "[zippo-db] Seeding Olongapo City staging data (idempotent)..."
    Push-Location $BackendDir
    try {
        & $VenvPython -m zippo.seed
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    } finally {
        Pop-Location
    }
}

Write-Host "[zippo-db] Database ready."
