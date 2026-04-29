# Expose OS - pink Nothing Phone Windows bench readiness capture
# @ref LLP 0120#n0-nothing-source-kernel-stage0-baseline-complete - Pink/Windows is the recovery-heavy installed-mode validation bench.
# @ref LLP 0113#usb-modes-to-recognize - Windows USB mode is the fastest recovery-state discriminator.

param(
    [string]$Adb = "$env:USERPROFILE\Android\platform-tools\adb.exe",
    [string]$Fastboot = "$env:USERPROFILE\Android\platform-tools\fastboot.exe",
    [string]$Serial = "003163628001520",
    [string]$Label = "pink-windows-bench-state",
    [string]$ServiceToolDir = "",
    [string]$StockBootImage = "",
    [string]$StockInitBootImage = "",
    [string]$ExpectedStockBootSha256 = "ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87",
    [string]$ExpectedStockInitBootSha256 = "2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0",
    [switch]$CaptureLogcat,
    [switch]$FailOnReadinessGap
)

$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
if (-not $ServiceToolDir) {
    $ServiceToolDir = Join-Path $RepoRoot "roms-etc\NothingPhoneUnbrickFiles"
}
if (-not $StockBootImage) {
    $StockBootImage = Join-Path $ServiceToolDir "ReadBackFiles-pink-20260428-0024-fresh-bootchain-readback\ReadBack_COM3_0x43cb8c00_boot_a_boot.img"
}
if (-not $StockInitBootImage) {
    $StockInitBootImage = Join-Path $ServiceToolDir "ReadBackFiles-pink-20260428-0024-fresh-bootchain-readback\ReadBack_COM3_0x43cb8c00_init_boot_a_init_boot.img"
}

$Stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
$OutputRoot = Join-Path $RepoRoot "roms-etc\nothing-pink-windows-bench-state"
$Out = Join-Path $OutputRoot "$Stamp-$Label"
$Summary = Join-Path $Out "summary.txt"
$ReadinessGaps = New-Object System.Collections.Generic.List[string]

New-Item -ItemType Directory -Force -Path $Out | Out-Null

function Add-Summary {
    param([string]$Line)
    Write-Host $Line
    $Line | Out-File -Encoding utf8 -FilePath $Summary -Append
}

function Add-Gap {
    param([string]$Line)
    $ReadinessGaps.Add($Line) | Out-Null
    Add-Summary "gap=$Line"
}

function Add-Serial {
    param([string[]]$CommandArgs)
    if ($Serial) {
        return @("-s", $Serial) + $CommandArgs
    }
    return $CommandArgs
}

function Command-Available {
    param([string]$Exe)
    if (Test-Path -LiteralPath $Exe) {
        return $true
    }
    return [bool](Get-Command $Exe -ErrorAction SilentlyContinue)
}

function Run-Logged {
    param(
        [string]$Name,
        [string]$Exe,
        [string[]]$CommandArgs
    )

    $Path = Join-Path $Out "$Name.txt"
    "COMMAND: `"$Exe`" $($CommandArgs -join ' ')" | Out-File -Encoding utf8 -FilePath $Path
    if (-not (Command-Available -Exe $Exe)) {
        "ERROR: executable missing" | Out-File -Encoding utf8 -Append -FilePath $Path
        "EXITCODE: 127" | Out-File -Encoding utf8 -Append -FilePath $Path
        return $false
    }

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

function Tool-OneLine {
    param(
        [string]$Exe,
        [string[]]$CommandArgs
    )

    if (-not (Command-Available -Exe $Exe)) {
        return ""
    }

    $PreviousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $Output = & $Exe @CommandArgs 2>$null
        $Code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $PreviousErrorActionPreference
    }
    if ($Code -ne 0 -or $null -eq $Output) {
        return ""
    }
    return (($Output | Select-Object -First 1) -replace "`r", "").Trim()
}

function Tool-Lines {
    param(
        [string]$Exe,
        [string[]]$CommandArgs
    )

    if (-not (Command-Available -Exe $Exe)) {
        return @()
    }

    $PreviousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $Output = & $Exe @CommandArgs 2>$null
        $Code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $PreviousErrorActionPreference
    }
    if ($Code -ne 0 -or $null -eq $Output) {
        return @()
    }

    return @($Output | ForEach-Object { ([string]$_) -replace "`r", "" })
}

function Fastboot-Visible {
    $Lines = Tool-Lines -Exe $Fastboot -CommandArgs @("devices")
    foreach ($Line in $Lines) {
        if ($Serial) {
            if ($Line -match ("^" + [regex]::Escape($Serial) + "\s+fastboot")) {
                return $true
            }
        } elseif ($Line -match "\S+\s+fastboot") {
            return $true
        }
    }
    return $false
}

function Capture-FileHash {
    param(
        [string]$Name,
        [string]$Path,
        [string]$ExpectedSha256
    )

    Add-Summary "$Name.path=$Path"
    if (-not (Test-Path -LiteralPath $Path)) {
        Add-Summary "$Name.present=False"
        Add-Gap "$Name missing"
        return
    }

    $Item = Get-Item -LiteralPath $Path
    $Hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash.ToLowerInvariant()
    Add-Summary "$Name.present=True"
    Add-Summary "$Name.length=$($Item.Length)"
    Add-Summary "$Name.sha256=$Hash"

    if ($ExpectedSha256 -and $Hash -ne $ExpectedSha256.ToLowerInvariant()) {
        Add-Gap "$Name SHA-256 mismatch"
    }
}

function Capture-PnpState {
    $PnpPath = Join-Path $Out "windows-pnp-usb-state.txt"
    $Pattern = "VID_05C6&PID_9008|VID_18D1|VID_05C6|VID_2A70|Qualcomm|QDLoader|Android|ADB|Fastboot|Nothing|MTP|Bootloader"

    if (Get-Command Get-PnpDevice -ErrorAction SilentlyContinue) {
        Get-PnpDevice -PresentOnly |
            Where-Object {
                $_.InstanceId -match $Pattern -or
                $_.FriendlyName -match $Pattern
            } |
            Sort-Object FriendlyName, InstanceId |
            Format-Table -AutoSize Status, Class, FriendlyName, InstanceId |
            Out-File -Encoding utf8 -FilePath $PnpPath
        Add-Summary "windows_pnp_state=$PnpPath"
        Summarize-PnpState -Path $PnpPath
        return
    }

    if (Get-Command Get-CimInstance -ErrorAction SilentlyContinue) {
        Get-CimInstance Win32_PnPEntity |
            Where-Object {
                ($_.ConfigManagerErrorCode -eq 0 -or $_.Status -eq "OK") -and (
                    $_.DeviceID -match $Pattern -or
                    $_.Name -match $Pattern
                )
            } |
            Sort-Object Name, DeviceID |
            Format-Table -AutoSize Status, PNPClass, Name, DeviceID |
            Out-File -Encoding utf8 -FilePath $PnpPath
        Add-Summary "windows_pnp_state=$PnpPath"
        Summarize-PnpState -Path $PnpPath
        return
    }

    "No Get-PnpDevice or Get-CimInstance command is available." |
        Out-File -Encoding utf8 -FilePath $PnpPath
    Add-Gap "Windows PnP state unavailable"
}

function Summarize-PnpState {
    param([string]$Path)

    if (-not (Test-Path -LiteralPath $Path)) {
        return
    }

    $Text = Get-Content -Raw -LiteralPath $Path
    $EdlVisible = ($Text -match "VID_05C6&PID_9008|QDLoader|Qualcomm HS-USB")
    $AdbVisible = ($Text -match "VID_18D1&PID_4E11|Android ADB Interface")
    $FastbootVisible = ($Text -match "VID_18D1&PID_D00D|Android Bootloader Interface|Fastboot")
    $NothingVisible = ($Text -match "Nothing|VID_2A70")

    Add-Summary "windows_pnp_edl_visible=$EdlVisible"
    Add-Summary "windows_pnp_adb_visible=$AdbVisible"
    Add-Summary "windows_pnp_fastboot_visible=$FastbootVisible"
    Add-Summary "windows_pnp_nothing_visible=$NothingVisible"
}

function Capture-ServiceToolState {
    Add-Summary "service_tool_dir=$ServiceToolDir"
    if (-not (Test-Path -LiteralPath $ServiceToolDir)) {
        Add-Gap "service tool directory missing"
        return
    }

    Get-ChildItem -LiteralPath $ServiceToolDir -Force |
        Sort-Object Name |
        Select-Object Mode, Length, LastWriteTimeUtc, Name |
        Format-Table -AutoSize |
        Out-File -Encoding utf8 -FilePath (Join-Path $Out "service-tool-dir-listing.txt")

    Capture-FileHash -Name "nothing_flash_tool_exe" -Path (Join-Path $ServiceToolDir "NothingFlashTool.exe") -ExpectedSha256 ""
    Capture-FileHash -Name "flash_dll" -Path (Join-Path $ServiceToolDir "flash.dll") -ExpectedSha256 ""
    Capture-FileHash -Name "image_checker_dll" -Path (Join-Path $ServiceToolDir "imageChecker.dll") -ExpectedSha256 ""
    Capture-FileHash -Name "ntpi_package" -Path (Join-Path $ServiceToolDir "25111Pro_release_user_20260204_221542.ntpi") -ExpectedSha256 ""

    Get-ChildItem -LiteralPath $ServiceToolDir -Directory -Filter "LogFiles*" -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTimeUtc -Descending |
        Select-Object -First 20 FullName, LastWriteTimeUtc |
        Format-Table -AutoSize |
        Out-File -Encoding utf8 -FilePath (Join-Path $Out "recent-logfile-dirs.txt")
    Get-ChildItem -LiteralPath $ServiceToolDir -Directory -Filter "ReadBackFiles*" -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTimeUtc -Descending |
        Select-Object -First 20 FullName, LastWriteTimeUtc |
        Format-Table -AutoSize |
        Out-File -Encoding utf8 -FilePath (Join-Path $Out "recent-readback-dirs.txt")
}

Add-Summary "timestamp_utc=$Stamp"
Add-Summary "label=$Label"
Add-Summary "output_dir=$Out"
Add-Summary "serial=$Serial"
Add-Summary "bench_role=pink-windows-recovery-and-installed-mode-validation"
Add-Summary "same_boot_control_attempted=False"
Add-Summary "adb=$Adb"
Add-Summary "fastboot=$Fastboot"
Add-Summary "capture_logcat=$($CaptureLogcat.IsPresent)"

try {
    Add-Summary "computer_name=$env:COMPUTERNAME"
    Add-Summary "user_name=$env:USERNAME"
    Add-Summary "powershell_version=$($PSVersionTable.PSVersion)"
    Add-Summary "os=$([System.Environment]::OSVersion.VersionString)"
} catch {
    Add-Summary "host_identity_error=$($_.Exception.Message)"
}

Capture-PnpState
Capture-ServiceToolState
Capture-FileHash -Name "stock_boot_a" -Path $StockBootImage -ExpectedSha256 $ExpectedStockBootSha256
Capture-FileHash -Name "stock_init_boot_a" -Path $StockInitBootImage -ExpectedSha256 $ExpectedStockInitBootSha256

if (-not (Command-Available -Exe $Adb)) {
    Add-Gap "adb missing"
} else {
    Run-Logged -Name "adb-devices" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("devices", "-l")) | Out-Null
    $AdbState = Tool-OneLine -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("get-state"))
    Add-Summary "adb_state=$AdbState"

    if ($AdbState -eq "device") {
        Run-Logged -Name "adb-getprop" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "getprop")) | Out-Null
        Run-Logged -Name "adb-uname" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "uname", "-a")) | Out-Null
        Run-Logged -Name "adb-proc-version" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "cat", "/proc/version")) | Out-Null
        if ($CaptureLogcat) {
            Run-Logged -Name "adb-logcat-all" -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("logcat", "-b", "all", "-d")) | Out-Null
        }

        Add-Summary "android_product=$(Tool-OneLine -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "getprop", "ro.product.device")))"
        Add-Summary "android_model=$(Tool-OneLine -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "getprop", "ro.product.model")))"
        Add-Summary "android_serialno=$(Tool-OneLine -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "getprop", "ro.serialno")))"
        Add-Summary "android_boot_completed=$(Tool-OneLine -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "getprop", "sys.boot_completed")))"
        Add-Summary "android_slot_suffix=$(Tool-OneLine -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "getprop", "ro.boot.slot_suffix")))"
        Add-Summary "android_system_fingerprint=$(Tool-OneLine -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "getprop", "ro.build.fingerprint")))"
        Add-Summary "android_bootimage_fingerprint=$(Tool-OneLine -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "getprop", "ro.bootimage.build.fingerprint")))"
        Add-Summary "android_verifiedbootstate=$(Tool-OneLine -Exe $Adb -CommandArgs @(Add-Serial -CommandArgs @("shell", "getprop", "ro.boot.verifiedbootstate")))"
    }
}

if (-not (Command-Available -Exe $Fastboot)) {
    Add-Gap "fastboot missing"
} else {
    Run-Logged -Name "fastboot-devices" -Exe $Fastboot -CommandArgs @("devices") | Out-Null
    $FastbootVisible = Fastboot-Visible
    Add-Summary "fastboot_visible=$FastbootVisible"
    if ($FastbootVisible) {
        Add-Summary "fastboot_getvars_skipped=False"
        Run-Logged -Name "fastboot-current-slot" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("getvar", "current-slot")) | Out-Null
        Run-Logged -Name "fastboot-is-userspace" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("getvar", "is-userspace")) | Out-Null
        Run-Logged -Name "fastboot-unlocked" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("getvar", "unlocked")) | Out-Null
        Run-Logged -Name "fastboot-boot-a-size" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("getvar", "partition-size:boot_a")) | Out-Null
        Run-Logged -Name "fastboot-init-boot-a-size" -Exe $Fastboot -CommandArgs @(Add-Serial -CommandArgs @("getvar", "partition-size:init_boot_a")) | Out-Null
    } else {
        Add-Summary "fastboot_getvars_skipped=True"
    }
}

$SummarySoFar = Get-Content -Raw -LiteralPath $Summary
$ObservedDeviceMode = "unknown"
if ($SummarySoFar -match "(?m)^adb_state=device\r?$") {
    $ObservedDeviceMode = "android"
} elseif ($SummarySoFar -match "(?m)^fastboot_visible=True\r?$") {
    $ObservedDeviceMode = "fastboot"
} elseif ($SummarySoFar -match "(?m)^windows_pnp_edl_visible=True\r?$") {
    $ObservedDeviceMode = "edl"
}
Add-Summary "observed_device_mode=$ObservedDeviceMode"
if ($ObservedDeviceMode -eq "unknown") {
    Add-Gap "pink device is not visible through Android ADB, bootloader fastboot, or Windows 9008 PnP"
}

Add-Summary "readiness_gap_count=$($ReadinessGaps.Count)"
if ($ReadinessGaps.Count -eq 0) {
    Add-Summary "status=passed"
} else {
    Add-Summary "status=needs-attention"
}

if ($FailOnReadinessGap -and $ReadinessGaps.Count -gt 0) {
    exit 1
}
