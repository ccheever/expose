# Expose OS - Nothing Phone (4a) Pro persistent boot_a stage0 handoff drill
# @ref LLP 0114#successor-sketches - persistent source-kernel boot_a requires a staged stock restore path
# @ref LLP 0120#n0-nothing-source-kernel-stage0-baseline-complete - Pink/Windows validates installed boot_a and recovery, not same-boot control.

param(
    [string]$Adb = "$env:USERPROFILE\Android\platform-tools\adb.exe",
    [string]$Fastboot = "$env:USERPROFILE\Android\platform-tools\fastboot.exe",
    [string]$Serial = "",
    [string]$Label = "bootimg-persistent-boot-a-stage0-handoff-001-pink",
    [string]$ProbeImage = "",
    [string]$StockBootImage = "",
    [string]$ExpectedProbeSha256 = "cefeb5f4ba27a62326bdff6c3ff50e903146117463ce5a799050d438ab93a821",
    [string]$ExpectedStockSha256 = "ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87",
    [Int64]$ExpectedProbeLength = 100663296,
    [Int64]$ExpectedStockLength = 100663296,
    [ValidateSet("Android", "Fastboot")]
    [string]$ExpectedProbeResult = "Android",
    [string]$ExpectedProbeKernelMarker = "expose-persist-stage0-001",
    [string]$TargetMarkerPath = "",
    [string]$RamdiskMarkerPath = "",
    [int]$FastbootWaitSeconds = 90,
    [int]$AdbWaitSeconds = 240,
    [switch]$SkipRestore
)

$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
if (-not $ProbeImage) {
    $ProbeImage = Join-Path $RepoRoot "roms-etc\nothing-probe-inbox\$Label\boot.img"
}
if (-not $StockBootImage) {
    $StockBootImage = Join-Path $RepoRoot "roms-etc\NothingPhoneUnbrickFiles\ReadBackFiles-pink-20260428-0024-fresh-bootchain-readback\ReadBack_COM3_0x43cb8c00_boot_a_boot.img"
}

$EffectiveExpectedProbeKernelMarker = $ExpectedProbeKernelMarker
if ($ExpectedProbeResult -eq "Fastboot" -and -not $PSBoundParameters.ContainsKey("ExpectedProbeKernelMarker")) {
    $EffectiveExpectedProbeKernelMarker = ""
}

$Stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
$OutputRoot = Join-Path $RepoRoot "roms-etc\nothing-persistent-boot-drills"
$Out = Join-Path $OutputRoot "$Stamp-$Label-windows"
$Summary = Join-Path $Out "summary.txt"

New-Item -ItemType Directory -Force -Path $Out | Out-Null

function Add-Summary {
    param([string]$Line)
    Write-Host $Line
    $Line | Out-File -Encoding utf8 -FilePath $Summary -Append
}

function Add-Serial {
    param([string[]]$CommandArgs)
    if ($Serial) {
        return @("-s", $Serial) + $CommandArgs
    }
    return $CommandArgs
}

function Run-Logged {
    param(
        [string]$Name,
        [string]$Exe,
        [string[]]$CommandArgs
    )

    $Path = Join-Path $Out "$Name.txt"
    "COMMAND: `"$Exe`" $($CommandArgs -join ' ')" | Out-File -Encoding utf8 -FilePath $Path
    $PreviousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $CommandOutput = & $Exe @CommandArgs 2>&1
        $Code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $PreviousErrorActionPreference
    }
    $LogLines = foreach ($Item in $CommandOutput) {
        if ($Item -is [System.Management.Automation.ErrorRecord]) {
            $Item.ToString()
        } else {
            [string]$Item
        }
    }
    $LogLines | Out-File -Encoding utf8 -Append -FilePath $Path
    if ($null -eq $Code) {
        $Code = 0
    }
    "EXITCODE: $Code" | Out-File -Encoding utf8 -Append -FilePath $Path
    return ($Code -eq 0)
}

function Adb-OneLine {
    param([string[]]$CommandArgs)
    $AdbArgs = Add-Serial -CommandArgs $CommandArgs
    $PreviousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $Output = & $Adb @AdbArgs 2>$null
        $Code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $PreviousErrorActionPreference
    }
    if ($Code -ne 0 -or $null -eq $Output) {
        return ""
    }
    return (($Output | Select-Object -First 1) -replace "`r", "").Trim()
}

function Wait-Fastboot {
    $Deadline = (Get-Date).AddSeconds($FastbootWaitSeconds)
    while ((Get-Date) -lt $Deadline) {
        $Output = & $Fastboot devices 2>$null
        if ($Serial) {
            if ($Output -match ("^" + [regex]::Escape($Serial) + "\s+fastboot")) {
                return $true
            }
        } elseif ($Output -match "\S+\s+fastboot") {
            return $true
        }
        Start-Sleep -Seconds 1
    }
    return $false
}

function Wait-AdbBootCompleted {
    $Deadline = (Get-Date).AddSeconds($AdbWaitSeconds)
    while ((Get-Date) -lt $Deadline) {
        $State = Adb-OneLine -CommandArgs @("get-state")
        if ($State -eq "device") {
            $BootCompleted = Adb-OneLine -CommandArgs @("shell", "getprop", "sys.boot_completed")
            if ($BootCompleted -eq "1") {
                return $true
            }
        }
        Start-Sleep -Seconds 2
    }
    return $false
}

function Assert-Image {
    param(
        [string]$Name,
        [string]$Path,
        [string]$ExpectedSha256,
        [Int64]$ExpectedLength
    )

    if (-not (Test-Path -LiteralPath $Path)) {
        throw "$Name image missing: $Path"
    }

    $Hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash.ToLowerInvariant()
    $Length = (Get-Item -LiteralPath $Path).Length
    Add-Summary "$Name.path=$Path"
    Add-Summary "$Name.sha256=$Hash"
    Add-Summary "$Name.length=$Length"

    if ($ExpectedSha256 -and $Hash -ne $ExpectedSha256.ToLowerInvariant()) {
        throw "$Name SHA-256 mismatch: expected $ExpectedSha256, got $Hash"
    }
    if ($ExpectedLength -gt 0 -and $Length -ne $ExpectedLength) {
        throw "$Name length mismatch: expected $ExpectedLength, got $Length"
    }
}

function Filter-Markers {
    param(
        [string]$SourceName,
        [string]$TargetName
    )

    $Source = Join-Path $Out "$SourceName.txt"
    $Target = Join-Path $Out "$TargetName.txt"
    if (Test-Path -LiteralPath $Source) {
        Select-String -Path $Source -Pattern "EXPOSE|pstore|ramoops|panic|bootloader|vendor_boot|init_boot|bootargs|cmdline|rdinit=" |
            ForEach-Object { $_.Line } |
            Out-File -Encoding utf8 -FilePath $Target
    }
}

function Capture-AdbState {
    param([string]$Prefix)

    Run-Logged -Name "$Prefix-adb-devices" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("devices", "-l")) | Out-Null
    Run-Logged -Name "$Prefix-getprop" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "getprop")) | Out-Null
    Run-Logged -Name "$Prefix-uname" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "uname", "-a")) | Out-Null
    Run-Logged -Name "$Prefix-proc-version" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "cat", "/proc/version")) | Out-Null
    Run-Logged -Name "$Prefix-logcat-all" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("logcat", "-b", "all", "-d")) | Out-Null
    Run-Logged -Name "$Prefix-logcat-last-all" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("logcat", "-L", "-b", "all", "-d")) | Out-Null
    if ($TargetMarkerPath) {
        Run-Logged -Name "$Prefix-target-marker-ls" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "ls", "-l", $TargetMarkerPath)) | Out-Null
        Run-Logged -Name "$Prefix-target-marker" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "cat", $TargetMarkerPath)) | Out-Null
    }
    if ($RamdiskMarkerPath) {
        Run-Logged -Name "$Prefix-ramdisk-marker-ls" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "ls", "-l", $RamdiskMarkerPath)) | Out-Null
        Run-Logged -Name "$Prefix-ramdisk-marker" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "cat", $RamdiskMarkerPath)) | Out-Null
    }
    Filter-Markers -SourceName "$Prefix-logcat-all" -TargetName "$Prefix-expose-markers"
    Filter-Markers -SourceName "$Prefix-logcat-last-all" -TargetName "$Prefix-last-expose-markers"
}

function Assert-FastbootPreconditions {
    Run-Logged -Name "fastboot-devices" -Exe $Fastboot -CommandArgs @("devices") | Out-Null
    Run-Logged -Name "fastboot-getvar-current-slot" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("getvar", "current-slot")) | Out-Null
    Run-Logged -Name "fastboot-getvar-is-userspace" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("getvar", "is-userspace")) | Out-Null
    Run-Logged -Name "fastboot-getvar-unlocked" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("getvar", "unlocked")) | Out-Null
    Run-Logged -Name "fastboot-getvar-boot-a-size" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("getvar", "partition-size:boot_a")) | Out-Null

    $CurrentSlot = Get-Content -Raw -LiteralPath (Join-Path $Out "fastboot-getvar-current-slot.txt")
    $IsUserspace = Get-Content -Raw -LiteralPath (Join-Path $Out "fastboot-getvar-is-userspace.txt")
    $Unlocked = Get-Content -Raw -LiteralPath (Join-Path $Out "fastboot-getvar-unlocked.txt")
    $BootSize = Get-Content -Raw -LiteralPath (Join-Path $Out "fastboot-getvar-boot-a-size.txt")

    if ($CurrentSlot -notmatch "current-slot:\s*a") {
        throw "unexpected current-slot before flash"
    }
    if ($IsUserspace -notmatch "is-userspace:\s*no") {
        throw "fastboot is in userspace fastboot, not bootloader fastboot"
    }
    if ($Unlocked -notmatch "unlocked:\s*yes") {
        throw "bootloader is not unlocked"
    }
    if ($BootSize -notmatch "partition-size:boot_a:\s*0x6000000") {
        throw "unexpected boot_a partition size"
    }
}

function Capture-FastbootState {
    param([string]$Prefix)

    Run-Logged -Name "$Prefix-fastboot-devices" -Exe $Fastboot -CommandArgs @("devices") | Out-Null
    Run-Logged -Name "$Prefix-fastboot-current-slot" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("getvar", "current-slot")) | Out-Null
    Run-Logged -Name "$Prefix-fastboot-is-userspace" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("getvar", "is-userspace")) | Out-Null
    Run-Logged -Name "$Prefix-fastboot-unlocked" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("getvar", "unlocked")) | Out-Null
    Run-Logged -Name "$Prefix-fastboot-boot-a-size" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("getvar", "partition-size:boot_a")) | Out-Null
}

function Flash-BootA {
    param(
        [string]$Name,
        [string]$Image
    )

    $Ok = Run-Logged -Name $Name -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("flash", "boot_a", $Image))
    if (-not $Ok) {
        throw "$Name failed"
    }
}

Add-Summary "timestamp_utc=$Stamp"
Add-Summary "label=$Label"
Add-Summary "output_dir=$Out"
Add-Summary "serial=$Serial"
Add-Summary "bench_role=pink-windows-installed-mode-validation"
Add-Summary "same_boot_control_attempted=False"
Add-Summary "recovery_reference=LLP 0113 and docs/nothing-phone-4a-pro-pink-windows-bench.md"
Add-Summary "skip_restore=$($SkipRestore.IsPresent)"
Add-Summary "expected_probe_result=$ExpectedProbeResult"
Add-Summary "expected_probe_kernel_marker=$EffectiveExpectedProbeKernelMarker"
Add-Summary "target_marker_path=$TargetMarkerPath"
Add-Summary "ramdisk_marker_path=$RamdiskMarkerPath"
Add-Summary "adb=$Adb"
Add-Summary "fastboot=$Fastboot"

Assert-Image -Name "probe" -Path $ProbeImage -ExpectedSha256 $ExpectedProbeSha256 -ExpectedLength $ExpectedProbeLength
Assert-Image -Name "stock_boot_a" -Path $StockBootImage -ExpectedSha256 $ExpectedStockSha256 -ExpectedLength $ExpectedStockLength

Capture-AdbState -Prefix "pre"
$PreBootCompleted = Adb-OneLine -CommandArgs @("shell", "getprop", "sys.boot_completed")
$PreSlot = Adb-OneLine -CommandArgs @("shell", "getprop", "ro.boot.slot_suffix")
$PreSystemFingerprint = Adb-OneLine -CommandArgs @("shell", "getprop", "ro.build.fingerprint")
Add-Summary "pre_boot_completed=$PreBootCompleted"
Add-Summary "pre_slot=$PreSlot"
Add-Summary "pre_system_fingerprint=$PreSystemFingerprint"

if ($PreBootCompleted -ne "1") {
    throw "precondition failed: Android is not fully booted"
}
if ($PreSlot -ne "_a") {
    throw "precondition failed: expected active slot _a"
}

Run-Logged -Name "adb-reboot-bootloader-for-probe" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("reboot", "bootloader")) | Out-Null
if (-not (Wait-Fastboot)) {
    throw "fastboot did not appear for probe flash"
}

Assert-FastbootPreconditions
Flash-BootA -Name "fastboot-flash-probe-boot_a" -Image $ProbeImage
Run-Logged -Name "fastboot-reboot-after-probe" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("reboot")) | Out-Null

if ($ExpectedProbeResult -eq "Fastboot") {
    $ProbeFastbootOk = Wait-Fastboot
    Add-Summary "probe_fastboot_ok=$ProbeFastbootOk"

    if (-not $ProbeFastbootOk) {
        $UnexpectedProbeBootOk = Wait-AdbBootCompleted
        Add-Summary "unexpected_probe_boot_ok=$UnexpectedProbeBootOk"
        if ($UnexpectedProbeBootOk) {
            Capture-AdbState -Prefix "unexpected-post-probe"
            if (-not $SkipRestore) {
                Run-Logged -Name "adb-reboot-bootloader-for-unexpected-restore" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("reboot", "bootloader")) | Out-Null
                if (Wait-Fastboot) {
                    Flash-BootA -Name "fastboot-flash-stock-boot_a-after-unexpected-android" -Image $StockBootImage
                    Run-Logged -Name "fastboot-reboot-after-unexpected-restore" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("reboot")) | Out-Null
                    $UnexpectedRestoreBootOk = Wait-AdbBootCompleted
                    Add-Summary "unexpected_restore_boot_ok=$UnexpectedRestoreBootOk"
                    if ($UnexpectedRestoreBootOk) {
                        Capture-AdbState -Prefix "post-unexpected-restore"
                    }
                } else {
                    Add-Summary "unexpected_restore_fastboot_ok=False"
                }
            }
        } else {
            Run-Logged -Name "failure-fastboot-devices-after-probe" -Exe $Fastboot -CommandArgs @("devices") | Out-Null
        }
        Add-Summary "status=failed"
        Add-Summary "error=persistent boot_a probe did not reach expected bootloader fastboot"
        Add-Summary "manual_restore_command=`"$Fastboot`" flash boot_a `"$StockBootImage`""
        throw "persistent boot_a probe did not reach expected bootloader fastboot"
    }

    Capture-FastbootState -Prefix "post-probe"

    if ($SkipRestore) {
        Add-Summary "status=passed"
        Add-Summary "result=persistent boot_a no-handoff probe reached bootloader fastboot; stock restore skipped"
        Write-Host "Saved drill evidence to: $Out"
        exit 0
    }

    Flash-BootA -Name "fastboot-flash-stock-boot_a" -Image $StockBootImage
    Run-Logged -Name "fastboot-reboot-after-restore" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("reboot")) | Out-Null

    $RestoreBootOk = Wait-AdbBootCompleted
    Add-Summary "restore_boot_ok=$RestoreBootOk"
    if (-not $RestoreBootOk) {
        throw "Android did not boot after stock boot_a restore"
    }

    Capture-AdbState -Prefix "post-restore"
    $PostRestoreKernel = Adb-OneLine -CommandArgs @("shell", "cat", "/proc/version")
    Add-Summary "post_restore_kernel=$PostRestoreKernel"
    if ($PostRestoreKernel -notmatch "kleaf@build-host") {
        throw "stock kernel marker missing after restore"
    }

    Add-Summary "status=passed"
    Add-Summary "result=persistent boot_a no-handoff bootloader-exit drill completed"
    Write-Host "Saved drill evidence to: $Out"
    exit 0
}

$ProbeBootOk = Wait-AdbBootCompleted
Add-Summary "probe_boot_ok=$ProbeBootOk"

if ($ProbeBootOk) {
    Capture-AdbState -Prefix "post-probe"
    $PostProbeSlot = Adb-OneLine -CommandArgs @("shell", "getprop", "ro.boot.slot_suffix")
    $PostProbeKernel = Adb-OneLine -CommandArgs @("shell", "cat", "/proc/version")
    Add-Summary "post_probe_slot=$PostProbeSlot"
    Add-Summary "post_probe_kernel=$PostProbeKernel"
    if ($PostProbeSlot -ne "_a") {
        throw "post-probe slot changed unexpectedly"
    }
    if ($EffectiveExpectedProbeKernelMarker -and $PostProbeKernel -notmatch [regex]::Escape($EffectiveExpectedProbeKernelMarker)) {
        throw "post-probe kernel marker missing from /proc/version"
    }
} else {
    Run-Logged -Name "failure-fastboot-devices-after-probe" -Exe $Fastboot -CommandArgs @("devices") | Out-Null
    Add-Summary "status=failed"
    Add-Summary "error=Android did not boot after persistent boot_a probe"
    Add-Summary "manual_restore_command=`"$Fastboot`" flash boot_a `"$StockBootImage`""
    throw "Android did not boot after probe; enter bootloader fastboot and run the manual restore command in summary.txt"
}

if (-not $SkipRestore) {
    Run-Logged -Name "adb-reboot-bootloader-for-restore" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("reboot", "bootloader")) | Out-Null
    if (-not (Wait-Fastboot)) {
        throw "fastboot did not appear for stock boot_a restore"
    }
    Assert-FastbootPreconditions
    Flash-BootA -Name "fastboot-flash-stock-boot_a" -Image $StockBootImage
    Run-Logged -Name "fastboot-reboot-after-restore" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("reboot")) | Out-Null

    $RestoreBootOk = Wait-AdbBootCompleted
    Add-Summary "restore_boot_ok=$RestoreBootOk"
    if (-not $RestoreBootOk) {
        throw "Android did not boot after stock boot_a restore"
    }

    Capture-AdbState -Prefix "post-restore"
    $PostRestoreKernel = Adb-OneLine -CommandArgs @("shell", "cat", "/proc/version")
    Add-Summary "post_restore_kernel=$PostRestoreKernel"
    if ($PostRestoreKernel -notmatch "kleaf@build-host") {
        throw "stock kernel marker missing after restore"
    }
}

Add-Summary "status=passed"
Add-Summary "result=persistent boot_a source-kernel stage0 handoff drill completed"
Write-Host "Saved drill evidence to: $Out"
