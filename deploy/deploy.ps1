# deploy.ps1 — Agent Drift CLI deployment
# Placeholder for Apache 2.0 CLI binary distribution.
# Full pipeline: build → sign (cosign keyless) → package (OCI/ORAS) → push → SLSA provenance

param(
    [string]$Version,
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

Write-Host "=== Agent Drift CLI Deploy ===" -ForegroundColor Cyan

if (-not $Version) {
    Write-Error "Usage: deploy.ps1 -Version <semver>"
    exit 1
}

$branch = git symbolic-ref --short HEAD
if ($branch -ne "main") {
    Write-Error "Deploy must run from the main branch. Current: $branch"
    exit 1
}

Write-Host "Version: $Version"
Write-Host "Branch:  $branch"
Write-Host "Commit:  $(git rev-parse --short HEAD)"

if ($DryRun) {
    Write-Host "[DRY RUN] Would build, sign, and publish v$Version" -ForegroundColor DarkYellow
    exit 0
}

Write-Host ""
Write-Host "Deploy pipeline not yet implemented — POC 1 builds the identifier, not the distribution." -ForegroundColor DarkYellow
Write-Host "See DELIVERY_PHASES.md Phase 3 for packaging milestones."
