# integration-test.ps1 — GOV-04: Integration gate for Agent Drift factory
# Run from repo root on the staging branch before promoting to main.
# Creates a pass marker that the reference-transaction hook checks.

param(
    [switch]$SkipTests,
    [switch]$Verbose
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)

Push-Location $RepoRoot
try {
    # Verify we're on staging
    $branch = git symbolic-ref --short HEAD
    if ($branch -ne "staging") {
        Write-Error "Integration test must run on the staging branch. Current branch: $branch"
        exit 1
    }

    Write-Host "=== Agent Drift Integration Test ===" -ForegroundColor Cyan
    Write-Host "Branch: $branch"
    Write-Host "Commit: $(git rev-parse HEAD)"
    Write-Host ""

    $failed = $false

    # 1. Constitution and governance files exist
    Write-Host "[CHECK] Governance files..." -ForegroundColor Yellow
    $governanceFiles = @(
        "CONSTITUTION.md",
        "CLAUDE.md",
        "COMMS_PROTOCOL.md",
        "DELIVERY_PHASES.md",
        "ARCHITECTURE.md"
    )
    foreach ($f in $governanceFiles) {
        if (-not (Test-Path $f)) {
            Write-Host "  FAIL: $f missing" -ForegroundColor Red
            $failed = $true
        } else {
            if ($Verbose) { Write-Host "  OK: $f" -ForegroundColor Green }
        }
    }

    # 2. Package directories exist
    Write-Host "[CHECK] Package structure..." -ForegroundColor Yellow
    $packageDirs = @(
        "packages/cli",
        "packages/fixtures",
        "packages/harness"
    )
    foreach ($d in $packageDirs) {
        if (-not (Test-Path $d)) {
            Write-Host "  FAIL: $d missing" -ForegroundColor Red
            $failed = $true
        } else {
            if ($Verbose) { Write-Host "  OK: $d" -ForegroundColor Green }
        }
    }

    # 3. Run pytest if not skipped and tests exist
    if (-not $SkipTests) {
        Write-Host "[CHECK] Running tests..." -ForegroundColor Yellow
        $testFiles = Get-ChildItem -Path $RepoRoot -Recurse -Filter "test_*.py" -ErrorAction SilentlyContinue
        if ($testFiles.Count -gt 0) {
            try {
                python -m pytest --tb=short -q
                if ($LASTEXITCODE -ne 0) {
                    Write-Host "  FAIL: pytest returned exit code $LASTEXITCODE" -ForegroundColor Red
                    $failed = $true
                } else {
                    Write-Host "  OK: All tests passed" -ForegroundColor Green
                }
            } catch {
                Write-Host "  FAIL: pytest execution error: $_" -ForegroundColor Red
                $failed = $true
            }
        } else {
            Write-Host "  SKIP: No test files found" -ForegroundColor DarkYellow
        }
    } else {
        Write-Host "[SKIP] Tests skipped via -SkipTests" -ForegroundColor DarkYellow
    }

    # 4. Check for uncommitted changes
    Write-Host "[CHECK] Clean working tree..." -ForegroundColor Yellow
    $status = git status --porcelain
    if ($status) {
        Write-Host "  FAIL: Uncommitted changes detected" -ForegroundColor Red
        Write-Host $status
        $failed = $true
    } else {
        if ($Verbose) { Write-Host "  OK: Working tree clean" -ForegroundColor Green }
    }

    # Result
    Write-Host ""
    if ($failed) {
        Write-Host "INTEGRATION TEST FAILED" -ForegroundColor Red
        exit 1
    }

    # Create pass marker
    $commitHash = git rev-parse HEAD
    $gitDir = git rev-parse --git-common-dir
    $markerDir = Join-Path $gitDir "drift-gate"
    if (-not (Test-Path $markerDir)) {
        New-Item -ItemType Directory -Path $markerDir -Force | Out-Null
    }
    $markerFile = Join-Path $markerDir $commitHash
    Get-Date -Format "o" | Out-File -FilePath $markerFile -Encoding utf8

    Write-Host "INTEGRATION TEST PASSED" -ForegroundColor Green
    Write-Host "Pass marker: $markerFile"
    Write-Host "You may now fast-forward main to staging."
} finally {
    Pop-Location
}
