<#
.SYNOPSIS
Ensures local PostgreSQL is running (without requiring Docker), runs migrations, and seeds data.
#>
param(
    [switch]$SkipMigrate,
    [switch]$SkipSeed
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$DbArgs = @((Join-Path $RepoRoot "scripts\db.mjs"), "up")
if ($SkipMigrate) { $DbArgs += "--skip-migrate" }
if ($SkipSeed) { $DbArgs += "--skip-seed" }
node @DbArgs
exit $LASTEXITCODE
