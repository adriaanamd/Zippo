<#
.SYNOPSIS
Starts the FastAPI backend and Next.js frontend together (DB started separately via start-db.ps1).
#>
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
node (Join-Path $RepoRoot "scripts\start-app.mjs")
