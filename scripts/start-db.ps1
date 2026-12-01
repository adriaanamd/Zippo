<#
.SYNOPSIS
Ensures local PostgreSQL is running (without requiring Docker) and runs migrations.
#>
param(
    [switch]$SkipMigrate
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$DbArgs = @((Join-Path $RepoRoot "scripts\db.mjs"), "up")
if ($SkipMigrate) { $DbArgs += "--skip-migrate" }
node @DbArgs
exit $LASTEXITCODE
