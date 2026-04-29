# Expose OS - Pink Nothing Phone Windows bench session wrapper
# @ref LLP 0120#pinkwindows-recovery-and-installed-mode-bench - bench sessions are capture/export/review first, with installed boot_a validation explicit.

param(
    [string]$Adb = "$env:USERPROFILE\Android\platform-tools\adb.exe",
    [string]$Fastboot = "$env:USERPROFILE\Android\platform-tools\fastboot.exe",
    [string]$Serial = "003163628001520",
    [string]$Label = "pink-windows-bench-session",
    [switch]$RunInstalledBootDrill,
    [string]$ProbeImage = "",
    [string]$ExpectedProbeSha256 = "",
    [Int64]$ExpectedProbeLength = 100663296,
    [ValidateSet("Android", "Fastboot")]
    [string]$ExpectedProbeResult = "Android",
    [string]$ExpectedProbeKernelMarker = "expose-persist-stage0-001",
    [string]$TargetMarkerPath = "",
    [string]$RamdiskMarkerPath = "",
    [int]$FastbootWaitSeconds = 90,
    [int]$AdbWaitSeconds = 240,
    [string]$StockBootImage = "",
    [string]$ExpectedStockSha256 = "ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87",
    [switch]$CaptureLogcat,
    [switch]$FailOnReadinessGap,
    [switch]$SkipExport,
    [switch]$IncludeServiceLogs,
    [switch]$IncludeReadbacks
)

$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
$OutputRoot = Join-Path $RepoRoot "roms-etc\nothing-pink-windows-bench-sessions"
$Out = Join-Path $OutputRoot "$Stamp-$Label"
$Summary = Join-Path $Out "summary.txt"

New-Item -ItemType Directory -Force -Path $Out | Out-Null

function Add-Summary {
    param([string]$Line)
    Write-Host $Line
    $Line | Out-File -Encoding utf8 -Append -FilePath $Summary
}

function Run-ChildScript {
    param(
        [string]$Name,
        [string]$ScriptPath,
        [string[]]$ScriptArgs
    )

    $LogPath = Join-Path $Out "$Name.txt"
    "COMMAND: powershell -ExecutionPolicy Bypass -File `"$ScriptPath`" $($ScriptArgs -join ' ')" | Out-File -Encoding utf8 -FilePath $LogPath
    $PreviousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $Output = & powershell -ExecutionPolicy Bypass -File $ScriptPath @ScriptArgs 2>&1
        $Code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $PreviousErrorActionPreference
    }

    $Lines = foreach ($Item in $Output) {
        if ($Item -is [System.Management.Automation.ErrorRecord]) {
            $Item.ToString()
        } else {
            [string]$Item
        }
    }
    $Lines | Out-File -Encoding utf8 -Append -FilePath $LogPath
    if ($null -eq $Code) {
        $Code = 0
    }
    "EXITCODE: $Code" | Out-File -Encoding utf8 -Append -FilePath $LogPath
    if ($Code -ne 0) {
        throw "$Name failed with exit code $Code"
    }
    return $Lines
}

function Output-Value {
    param(
        [string[]]$Lines,
        [string]$Key
    )

    foreach ($Line in $Lines) {
        if ($Line -like "$Key=*") {
            return $Line.Substring($Key.Length + 1)
        }
    }
    return ""
}

function Capture-BenchState {
    param([string]$CaptureLabel)

    $Args = @(
        "-Adb", $Adb,
        "-Fastboot", $Fastboot,
        "-Serial", $Serial,
        "-Label", $CaptureLabel
    )
    if ($CaptureLogcat) {
        $Args += "-CaptureLogcat"
    }
    if ($FailOnReadinessGap) {
        $Args += "-FailOnReadinessGap"
    }

    $Lines = Run-ChildScript `
        -Name "capture-$CaptureLabel" `
        -ScriptPath (Join-Path $PSScriptRoot "capture-nothing-phone-pink-windows-bench-state.ps1") `
        -ScriptArgs $Args
    return Output-Value -Lines $Lines -Key "output_dir"
}

Add-Summary "timestamp_utc=$Stamp"
Add-Summary "label=$Label"
Add-Summary "output_dir=$Out"
Add-Summary "serial=$Serial"
Add-Summary "bench_role=pink-windows-session-wrapper"
Add-Summary "same_boot_control_attempted=False"
Add-Summary "run_installed_boot_drill=$($RunInstalledBootDrill.IsPresent)"
Add-Summary "skip_export=$($SkipExport.IsPresent)"

if ($RunInstalledBootDrill) {
    if (-not $ProbeImage) {
        throw "-RunInstalledBootDrill requires -ProbeImage"
    }
    if (-not $ExpectedProbeSha256) {
        throw "-RunInstalledBootDrill requires -ExpectedProbeSha256"
    }
}

$EffectiveExpectedProbeKernelMarker = $ExpectedProbeKernelMarker
if ($ExpectedProbeResult -eq "Fastboot" -and -not $PSBoundParameters.ContainsKey("ExpectedProbeKernelMarker")) {
    $EffectiveExpectedProbeKernelMarker = ""
}

$PreCaptureDir = Capture-BenchState -CaptureLabel "$Label-pre"
Add-Summary "pre_capture_dir=$PreCaptureDir"

$DrillDir = ""
if ($RunInstalledBootDrill) {
    $DrillArgs = @(
        "-Adb", $Adb,
        "-Fastboot", $Fastboot,
        "-Serial", $Serial,
        "-Label", $Label,
        "-ProbeImage", $ProbeImage,
        "-ExpectedProbeSha256", $ExpectedProbeSha256,
        "-ExpectedProbeLength", "$ExpectedProbeLength",
        "-ExpectedProbeResult", $ExpectedProbeResult,
        "-ExpectedStockSha256", $ExpectedStockSha256,
        "-FastbootWaitSeconds", "$FastbootWaitSeconds",
        "-AdbWaitSeconds", "$AdbWaitSeconds"
    )
    if ($StockBootImage) {
        $DrillArgs += @("-StockBootImage", $StockBootImage)
    }
    if ($TargetMarkerPath) {
        $DrillArgs += @("-TargetMarkerPath", $TargetMarkerPath)
    }
    if ($RamdiskMarkerPath) {
        $DrillArgs += @("-RamdiskMarkerPath", $RamdiskMarkerPath)
    }
    if ($EffectiveExpectedProbeKernelMarker) {
        $DrillArgs += @("-ExpectedProbeKernelMarker", $EffectiveExpectedProbeKernelMarker)
    }

    $DrillLines = Run-ChildScript `
        -Name "installed-boot-a-drill" `
        -ScriptPath (Join-Path $PSScriptRoot "run-nothing-phone-persistent-boot-a-handoff-drill.ps1") `
        -ScriptArgs $DrillArgs
    $DrillDir = Output-Value -Lines $DrillLines -Key "output_dir"
    Add-Summary "drill_dir=$DrillDir"
}

$PostCaptureDir = Capture-BenchState -CaptureLabel "$Label-post"
Add-Summary "post_capture_dir=$PostCaptureDir"

if (-not $SkipExport) {
    $ExportNoDrill = [string]::IsNullOrWhiteSpace($DrillDir)
    $BenchDirArg = "$PreCaptureDir,$PostCaptureDir"
    $ExportArgs = @(
        "-Label", $Label,
        "-BenchDir", $BenchDirArg
    )
    if ($DrillDir) {
        $ExportArgs += @("-DrillDir", $DrillDir)
    } else {
        $ExportArgs += "-NoDrill"
    }
    if ($IncludeServiceLogs) {
        $ExportArgs += "-IncludeServiceLogs"
    }
    if ($IncludeReadbacks) {
        $ExportArgs += "-IncludeReadbacks"
    }

    $ExportLines = Run-ChildScript `
        -Name "export-evidence" `
        -ScriptPath (Join-Path $PSScriptRoot "export-nothing-phone-pink-windows-bench-evidence.ps1") `
        -ScriptArgs $ExportArgs
    $ExportZip = Output-Value -Lines $ExportLines -Key "zip_path"
    $ExportZipSha256 = Output-Value -Lines $ExportLines -Key "zip_sha256"
    Add-Summary "export_no_drill=$ExportNoDrill"
    Add-Summary "export_zip=$ExportZip"
    Add-Summary "export_zip_sha256=$ExportZipSha256"
    Add-Summary "copy_back_review_command=./scripts/review-nothing-phone-pink-windows-bench.sh --zip <copied-zip-path>"
    Add-Summary "copy_back_review_expected_no_drill=$ExportNoDrill"
}

Add-Summary "status=passed"
Write-Host "Saved Pink Windows bench session to: $Out"
