# Expose OS - export Pink Windows bench evidence for review
# @ref LLP 0120#pinkwindows-recovery-and-installed-mode-bench - Windows evidence should be copied back as a reviewable bundle.

param(
    [string]$Label = "pink-windows-bench-evidence",
    [string[]]$BenchDir = @(),
    [string]$DrillDir = "",
    [string]$ServiceToolDir = "",
    [string]$OutputRoot = "",
    [switch]$NoDrill,
    [switch]$IncludeServiceLogs,
    [switch]$IncludeReadbacks
)

$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
if (-not $ServiceToolDir) {
    $ServiceToolDir = Join-Path $RepoRoot "roms-etc\NothingPhoneUnbrickFiles"
}
if (-not $OutputRoot) {
    $OutputRoot = Join-Path $RepoRoot "roms-etc\nothing-windows-evidence-zips"
}

$Stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
$StageRoot = Join-Path $env:TEMP "expose-evidence-$Stamp"
$ZipPath = Join-Path $OutputRoot "$Stamp-$Label.zip"
$Manifest = Join-Path $StageRoot "manifest.txt"

if ($NoDrill -and $DrillDir) {
    throw "-NoDrill cannot be combined with -DrillDir"
}

function Latest-ChildDir {
    param(
        [string]$Root,
        [string]$Name
    )

    $Dir = Join-Path $Root $Name
    if (-not (Test-Path -LiteralPath $Dir)) {
        return ""
    }

    $Latest = Get-ChildItem -LiteralPath $Dir -Directory |
        Sort-Object Name |
        Select-Object -Last 1
    if ($null -eq $Latest) {
        return ""
    }
    return $Latest.FullName
}

function Add-Manifest {
    param([string]$Line)
    $Line | Out-File -Encoding utf8 -Append -FilePath $Manifest
}

function Copy-DirectoryIfPresent {
    param(
        [string]$Name,
        [string]$Path
    )

    Add-Manifest "$Name.path=$Path"
    if (-not $Path -or -not (Test-Path -LiteralPath $Path)) {
        Add-Manifest "$Name.present=False"
        return
    }

    Add-Manifest "$Name.present=True"
    $TargetRoot = Join-Path $StageRoot $Name
    New-Item -ItemType Directory -Force -Path $TargetRoot | Out-Null
    $Target = Join-Path $TargetRoot (Split-Path -Leaf $Path)
    New-Item -ItemType Directory -Force -Path $Target | Out-Null
    Get-ChildItem -LiteralPath $Path -Force |
        Copy-Item -Destination $Target -Recurse -Force
}

function Copy-LatestServiceDirs {
    param(
        [string]$Prefix,
        [string]$TargetRoot
    )

    if (-not (Test-Path -LiteralPath $ServiceToolDir)) {
        Add-Manifest "$Prefix.service_tool_dir_missing=True"
        return
    }

    $Dirs = Get-ChildItem -LiteralPath $ServiceToolDir -Directory -Filter "$Prefix*" |
        Sort-Object LastWriteTimeUtc -Descending |
        Select-Object -First 3
    foreach ($Dir in $Dirs) {
        Copy-Item -LiteralPath $Dir.FullName -Destination (Join-Path $TargetRoot $Dir.Name) -Recurse -Force
        Add-Manifest "$Prefix.included=$($Dir.FullName)"
    }
}

New-Item -ItemType Directory -Force -Path $StageRoot | Out-Null
New-Item -ItemType Directory -Force -Path $OutputRoot | Out-Null

Add-Manifest "timestamp_utc=$Stamp"
Add-Manifest "label=$Label"
Add-Manifest "repo_root=$RepoRoot"
Add-Manifest "service_tool_dir=$ServiceToolDir"
Add-Manifest "no_drill=$($NoDrill.IsPresent)"
if ($NoDrill) {
    Add-Manifest "review_mode=passive-no-drill"
} else {
    Add-Manifest "review_mode=installed-boot-a"
}
Add-Manifest "review_command_template=./scripts/review-nothing-phone-pink-windows-bench.sh --zip <copied-zip-path>"
Add-Manifest "include_service_logs=$($IncludeServiceLogs.IsPresent)"
Add-Manifest "include_readbacks=$($IncludeReadbacks.IsPresent)"

if ($BenchDir.Count -eq 1 -and $BenchDir[0] -like "*,*") {
    $BenchDir = @($BenchDir[0].Split(",") | Where-Object { $_ })
}

if ($BenchDir.Count -eq 0) {
    $LatestBenchDir = Latest-ChildDir -Root (Join-Path $RepoRoot "roms-etc") -Name "nothing-pink-windows-bench-state"
    if ($LatestBenchDir) {
        $BenchDir = @($LatestBenchDir)
    }
}
if (-not $NoDrill -and -not $DrillDir) {
    $DrillDir = Latest-ChildDir -Root (Join-Path $RepoRoot "roms-etc") -Name "nothing-persistent-boot-drills"
}

foreach ($Dir in $BenchDir) {
    Copy-DirectoryIfPresent -Name "nothing-pink-windows-bench-state" -Path $Dir
}
if ($NoDrill) {
    Add-Manifest "nothing-persistent-boot-drills.skipped=True"
    Copy-DirectoryIfPresent -Name "nothing-persistent-boot-drills" -Path ""
} else {
    Copy-DirectoryIfPresent -Name "nothing-persistent-boot-drills" -Path $DrillDir
}

if (Test-Path -LiteralPath $ServiceToolDir) {
    Get-ChildItem -LiteralPath $ServiceToolDir -Force |
        Sort-Object Name |
        Select-Object Mode, Length, LastWriteTimeUtc, Name |
        Format-Table -AutoSize |
        Out-File -Encoding utf8 -FilePath (Join-Path $StageRoot "service-tool-dir-listing.txt")
}

if ($IncludeServiceLogs) {
    $LogTarget = Join-Path $StageRoot "service-logs"
    New-Item -ItemType Directory -Force -Path $LogTarget | Out-Null
    Copy-LatestServiceDirs -Prefix "LogFiles" -TargetRoot $LogTarget
} else {
    Add-Manifest "service_logs_included=False"
}

if ($IncludeReadbacks) {
    $ReadbackTarget = Join-Path $StageRoot "service-readbacks"
    New-Item -ItemType Directory -Force -Path $ReadbackTarget | Out-Null
    Copy-LatestServiceDirs -Prefix "ReadBackFiles" -TargetRoot $ReadbackTarget
} else {
    Add-Manifest "readbacks_included=False"
}

if (Test-Path -LiteralPath $ZipPath) {
    Remove-Item -LiteralPath $ZipPath -Force
}
Compress-Archive -Path (Join-Path $StageRoot "*") -DestinationPath $ZipPath -Force
$ZipHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $ZipPath).Hash.ToLowerInvariant()

Write-Host "zip_path=$ZipPath"
Write-Host "zip_sha256=$ZipHash"
Write-Host "stage_root=$StageRoot"
