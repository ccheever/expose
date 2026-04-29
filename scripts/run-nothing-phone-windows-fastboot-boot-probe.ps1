# Expose OS - Nothing Phone (4a) Pro Windows temporary boot probe runner
# @ref LLP 0114#m9-self-contained-temporary-os-session - M9 uses fastboot boot for reversible no-handoff stage0 sessions

param(
    [string]$Adb = "$env:USERPROFILE\Android\platform-tools\adb.exe",
    [string]$Fastboot = "$env:USERPROFILE\Android\platform-tools\fastboot.exe",
    [string]$Serial = "",
    [string]$Label = "bootimg-builtin-native-stage0-m9-pmsg-stock-layout-reboot-001-pink",
    [string]$BootImage = "",
    [string]$ExpectedBootSha256 = "0e2985a2348274dc1e58bafbce3b700648eedaf991afcba023ae23153ba5f087",
    [Int64]$ExpectedBootLength = 100663296,
    [ValidateSet("Android", "Fastboot")]
    [string]$ExpectedResult = "Android",
    [switch]$RebootFastbootToAndroid,
    [int]$FastbootWaitSeconds = 90,
    [int]$AdbWaitSeconds = 300
)

$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
if (-not $BootImage) {
    $BootImage = Join-Path $RepoRoot "roms-etc\nothing-probe-inbox\$Label\boot.img"
}

$Stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
$OutputRoot = Join-Path $RepoRoot "roms-etc\nothing-fastboot-boot-probes"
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

function Fastboot-Visible {
    $Output = & $Fastboot devices 2>$null
    if ($Serial) {
        return ($Output -match ("^" + [regex]::Escape($Serial) + "\s+fastboot"))
    }
    return ($Output -match "\S+\s+fastboot")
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
    if (-not (Test-Path -LiteralPath $BootImage)) {
        throw "boot image missing: $BootImage"
    }

    $Hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $BootImage).Hash.ToLowerInvariant()
    $Length = (Get-Item -LiteralPath $BootImage).Length
    Add-Summary "boot_image=$BootImage"
    Add-Summary "boot_image_sha256=$Hash"
    Add-Summary "boot_image_length=$Length"

    if ($ExpectedBootSha256 -and $Hash -ne $ExpectedBootSha256.ToLowerInvariant()) {
        throw "boot image SHA-256 mismatch: expected $ExpectedBootSha256, got $Hash"
    }
    if ($ExpectedBootLength -gt 0 -and $Length -ne $ExpectedBootLength) {
        throw "boot image length mismatch: expected $ExpectedBootLength, got $Length"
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
    Run-Logged -Name "$Prefix-cmdline" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "cat", "/proc/cmdline")) | Out-Null
    Run-Logged -Name "$Prefix-logcat-all" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("logcat", "-b", "all", "-d")) | Out-Null
    Run-Logged -Name "$Prefix-logcat-last-all" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("logcat", "-L", "-b", "all", "-d")) | Out-Null
    Filter-Markers -SourceName "$Prefix-logcat-all" -TargetName "$Prefix-expose-markers"
    Filter-Markers -SourceName "$Prefix-logcat-last-all" -TargetName "$Prefix-last-expose-markers"
}

function Capture-FastbootState {
    param([string]$Prefix)

    Run-Logged -Name "$Prefix-fastboot-devices" -Exe $Fastboot -CommandArgs @("devices") | Out-Null
    Run-Logged -Name "$Prefix-fastboot-current-slot" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("getvar", "current-slot")) | Out-Null
    Run-Logged -Name "$Prefix-fastboot-is-userspace" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("getvar", "is-userspace")) | Out-Null
    Run-Logged -Name "$Prefix-fastboot-unlocked" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("getvar", "unlocked")) | Out-Null
    Run-Logged -Name "$Prefix-fastboot-boot-a-size" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("getvar", "partition-size:boot_a")) | Out-Null
}

function Assert-FastbootPreconditions {
    Capture-FastbootState -Prefix "pre"

    $CurrentSlot = Get-Content -Raw -LiteralPath (Join-Path $Out "pre-fastboot-current-slot.txt")
    $IsUserspace = Get-Content -Raw -LiteralPath (Join-Path $Out "pre-fastboot-is-userspace.txt")
    $Unlocked = Get-Content -Raw -LiteralPath (Join-Path $Out "pre-fastboot-unlocked.txt")

    if ($CurrentSlot -notmatch "current-slot:\s*a") {
        throw "unexpected current-slot before fastboot boot"
    }
    if ($IsUserspace -notmatch "is-userspace:\s*no") {
        throw "fastboot is in userspace fastboot, not bootloader fastboot"
    }
    if ($Unlocked -notmatch "unlocked:\s*yes") {
        throw "bootloader is not unlocked"
    }
}

Add-Summary "timestamp_utc=$Stamp"
Add-Summary "label=$Label"
Add-Summary "output_dir=$Out"
Add-Summary "serial=$Serial"
Add-Summary "adb=$Adb"
Add-Summary "fastboot=$Fastboot"
Add-Summary "expected_result=$ExpectedResult"
Add-Summary "reboot_fastboot_to_android=$($RebootFastbootToAndroid.IsPresent)"

Assert-Image

Capture-AdbState -Prefix "pre"
$PreBootCompleted = Adb-OneLine -CommandArgs @("shell", "getprop", "sys.boot_completed")
$PreSlot = Adb-OneLine -CommandArgs @("shell", "getprop", "ro.boot.slot_suffix")
$PreProduct = Adb-OneLine -CommandArgs @("shell", "getprop", "ro.product.device")
$PreKernel = Adb-OneLine -CommandArgs @("shell", "cat", "/proc/version")
Add-Summary "pre_boot_completed=$PreBootCompleted"
Add-Summary "pre_slot=$PreSlot"
Add-Summary "pre_product=$PreProduct"
Add-Summary "pre_kernel=$PreKernel"

if ($PreBootCompleted -ne "1") {
    throw "precondition failed: Android is not fully booted"
}
if ($PreSlot -ne "_a") {
    throw "precondition failed: expected active slot _a"
}
if ($PreProduct -ne "FroggerPro") {
    throw "precondition failed: expected FroggerPro, got $PreProduct"
}

Run-Logged -Name "adb-reboot-bootloader" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("reboot", "bootloader")) | Out-Null
if (-not (Wait-Fastboot)) {
    throw "fastboot did not appear before temporary boot"
}

Assert-FastbootPreconditions

$BootOk = Run-Logged -Name "fastboot-boot-probe" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("boot", $BootImage))
Add-Summary "fastboot_boot_command_ok=$BootOk"
if (-not $BootOk) {
    throw "fastboot boot failed"
}

if ($ExpectedResult -eq "Fastboot") {
    $PostFastbootOk = Wait-Fastboot
    Add-Summary "post_fastboot_ok=$PostFastbootOk"

    if ($PostFastbootOk) {
        Capture-FastbootState -Prefix "post"
        Add-Summary "result=fastboot-returned"

        if ($RebootFastbootToAndroid) {
            Run-Logged -Name "post-fastboot-reboot-to-android" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("reboot")) | Out-Null
            $PostRebootAndroidOk = Wait-AdbBootCompleted
            Add-Summary "post_reboot_android_ok=$PostRebootAndroidOk"
            if ($PostRebootAndroidOk) {
                Capture-AdbState -Prefix "post-reboot"
                $PostRebootSlot = Adb-OneLine -CommandArgs @("shell", "getprop", "ro.boot.slot_suffix")
                $PostRebootBootCompleted = Adb-OneLine -CommandArgs @("shell", "getprop", "sys.boot_completed")
                $PostRebootKernel = Adb-OneLine -CommandArgs @("shell", "cat", "/proc/version")
                Add-Summary "post_reboot_slot=$PostRebootSlot"
                Add-Summary "post_reboot_boot_completed=$PostRebootBootCompleted"
                Add-Summary "post_reboot_kernel=$PostRebootKernel"
            }
        }

        Write-Host "Saved probe evidence to: $Out"
        exit 0
    }

    $UnexpectedAndroidOk = Wait-AdbBootCompleted
    Add-Summary "unexpected_android_ok=$UnexpectedAndroidOk"
    if ($UnexpectedAndroidOk) {
        Capture-AdbState -Prefix "unexpected-android"
        Add-Summary "result=android-returned-when-fastboot-expected"
        Write-Error "Probe returned to Android, but fastboot was expected."
        exit 4
    }

    Add-Summary "result=no-fastboot-no-adb-after-timeout"
    Write-Error "Probe did not reach expected fastboot and did not return to adb."
    exit 3
}

$PostBootOk = Wait-AdbBootCompleted
Add-Summary "post_boot_ok=$PostBootOk"

if ($PostBootOk) {
    Capture-AdbState -Prefix "post"
    $PostSlot = Adb-OneLine -CommandArgs @("shell", "getprop", "ro.boot.slot_suffix")
    $PostBootCompleted = Adb-OneLine -CommandArgs @("shell", "getprop", "sys.boot_completed")
    $PostKernel = Adb-OneLine -CommandArgs @("shell", "cat", "/proc/version")
    Add-Summary "post_slot=$PostSlot"
    Add-Summary "post_boot_completed=$PostBootCompleted"
    Add-Summary "post_kernel=$PostKernel"
    Add-Summary "result=android-returned"
    Write-Host "Saved probe evidence to: $Out"
    exit 0
}

if (Fastboot-Visible) {
    Add-Summary "result=fastboot-visible-after-timeout"
    Capture-FastbootState -Prefix "post-timeout"
    Write-Error "Probe did not return to adb; fastboot is visible. Device left in fastboot for review."
    exit 2
}

Add-Summary "result=no-adb-no-fastboot-after-timeout"
Write-Error "Probe outcome is ambiguous; device is not visible in adb or fastboot."
exit 3
