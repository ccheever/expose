# Expose OS - pink Nothing Phone stock Android USB state capture
# @ref LLP 0130#u3-stock-android-passive-captures - Passive read-only capture over existing ADB.
# @ref LLP 0130#u-pink-noflash-ready - Pink-side allowlist; this is a no-flash, no-EDL, no-cable-move capture.
#
# Captures the stock Android USB host evidence on pink that is reachable from
# an unrooted shell. Mirrors the Clear no-hub baseline shape so a clean reader
# can diff the two phones.

param(
    [string]$Adb = "$env:USERPROFILE\Android\platform-tools\adb.exe",
    [string]$Serial = "003163628001520",
    [string]$Label = "pink-stock-android-usb-state-nohub",
    [int]$LogcatTailLines = 5000
)

$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
$OutputRoot = Join-Path $RepoRoot "roms-etc\nothing-pink-stock-android-usb-state"
$Out = Join-Path $OutputRoot "$Stamp-$Label"
$Summary = Join-Path $Out "summary.txt"

New-Item -ItemType Directory -Force -Path $Out | Out-Null

function Add-Summary {
    param([string]$Line)
    Write-Host $Line
    $Line | Out-File -Encoding utf8 -FilePath $Summary -Append
}

# Run a single-string adb shell command (NO embedded $ or backslashes).
# All commands are passed verbatim to adb's shell; the shell on the phone
# evaluates them.  We deliberately avoid PowerShell expansion of `$` here.
function Adb-Shell {
    param(
        [string]$Name,
        [Parameter(ValueFromRemainingArguments=$true)]
        [string[]]$ShellArgs
    )
    $Path = Join-Path $Out "$Name.txt"
    $JoinedArgs = ($ShellArgs -join ' ')
    "COMMAND: adb -s $Serial shell $JoinedArgs" | Out-File -Encoding utf8 -FilePath $Path
    $PreviousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $Output = & $Adb -s $Serial shell @ShellArgs 2>&1
        $Code = $LASTEXITCODE
        if ($null -ne $Output) {
            $Lines = foreach ($Item in $Output) {
                if ($Item -is [System.Management.Automation.ErrorRecord]) {
                    $Item.ToString()
                } else {
                    [string]$Item
                }
            }
            $Lines | Out-File -Encoding utf8 -Append -FilePath $Path
        }
        "EXITCODE: $Code" | Out-File -Encoding utf8 -Append -FilePath $Path
    } finally {
        $ErrorActionPreference = $PreviousErrorActionPreference
    }
}

# Push a shell script to /data/local/tmp, run it, capture output, and pull the
# pieces back.  This avoids the PowerShell-vs-shell quoting trap.
function Adb-Run-Script {
    param(
        [string]$Name,
        [string]$ScriptBody
    )
    $LocalSh = Join-Path $Out "_$Name.sh"
    Set-Content -LiteralPath $LocalSh -Value $ScriptBody -Encoding utf8 -NoNewline
    $PreviousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $Adb -s $Serial push $LocalSh "/data/local/tmp/$Name.sh" 2>&1 | Out-Null
        & $Adb -s $Serial shell "chmod 0755 /data/local/tmp/$Name.sh" 2>&1 | Out-Null
        $OutPath = Join-Path $Out "$Name.txt"
        "COMMAND: adb -s $Serial shell sh /data/local/tmp/$Name.sh" | Out-File -Encoding utf8 -FilePath $OutPath
        $ShellOut = & $Adb -s $Serial shell "sh /data/local/tmp/$Name.sh" 2>&1
        $Code = $LASTEXITCODE
        if ($null -ne $ShellOut) {
            $Lines = foreach ($Item in $ShellOut) {
                if ($Item -is [System.Management.Automation.ErrorRecord]) {
                    $Item.ToString()
                } else {
                    [string]$Item
                }
            }
            $Lines | Out-File -Encoding utf8 -Append -FilePath $OutPath
        }
        "EXITCODE: $Code" | Out-File -Encoding utf8 -Append -FilePath $OutPath
        & $Adb -s $Serial shell "rm -f /data/local/tmp/$Name.sh" 2>&1 | Out-Null
    } finally {
        $ErrorActionPreference = $PreviousErrorActionPreference
    }
    Remove-Item -LiteralPath $LocalSh -ErrorAction SilentlyContinue
}

Add-Summary "timestamp_utc=$Stamp"
Add-Summary "label=$Label"
Add-Summary "output_dir=$Out"
Add-Summary "serial=$Serial"
Add-Summary "bench_role=pink-stock-android-usb-passive-oracle"
Add-Summary "topology=pink-on-windows-bench-control-cable-no-hub"
Add-Summary "adb=$Adb"
Add-Summary "computer_name=$env:COMPUTERNAME"
Add-Summary "user_name=$env:USERNAME"
Add-Summary "powershell_version=$($PSVersionTable.PSVersion)"

# Quick gate: is pink reachable on ADB?
$DevicesPath = Join-Path $Out "adb-devices.txt"
& $Adb devices -l 2>&1 | Out-File -Encoding utf8 -FilePath $DevicesPath
$DevText = Get-Content -Raw -LiteralPath $DevicesPath
if (-not ($DevText -match ([regex]::Escape($Serial) + "\s+device"))) {
    Add-Summary "adb_visible=False"
    Add-Summary "status=skipped-no-adb"
    exit 1
}
Add-Summary "adb_visible=True"

# Identity / build (single-token commands, safe inline)
Adb-Shell -Name "getprop"           "getprop"
Adb-Shell -Name "uname"             "uname" "-a"
Adb-Shell -Name "id"                "id"

Adb-Run-Script -Name "getprop-usb" -ScriptBody @'
getprop | grep -iE "usb|adb\.|persist\.usb"
'@

Adb-Run-Script -Name "boot-state" -ScriptBody @'
echo "--slot--"; getprop ro.boot.slot_suffix
echo "--vbs--"; getprop ro.boot.verifiedbootstate
echo "--boot_completed--"; getprop sys.boot_completed
echo "--bootcomplete--"; getprop dev.bootcomplete
echo "--fingerprint--"; getprop ro.build.fingerprint
echo "--bootimage--"; getprop ro.bootimage.build.fingerprint
echo "--incremental--"; getprop ro.build.version.incremental
echo "--kernel--"; uname -a
'@

# USB framework state
Adb-Shell -Name "dumpsys-usb" "dumpsys" "usb"
Adb-Shell -Name "service-list" "service" "list"
Adb-Shell -Name "pm-list-features" "pm" "list" "features"

Adb-Run-Script -Name "settings-global-adb-usb" -ScriptBody @'
settings list global | grep -iE "adb|usb"
'@

# /sys class listings
Adb-Run-Script -Name "sys-class-typec" -ScriptBody @'
echo "--typec--"; ls -la /sys/class/typec/ 2>&1
echo "--port0--"; ls -la /sys/class/typec/port0/ 2>&1
echo "--port0-partner--"; ls -la /sys/class/typec/port0-partner/ 2>&1
echo "--bus typec devices--"; ls -la /sys/bus/typec/devices/ 2>&1
'@

Adb-Run-Script -Name "sys-class-usb-role" -ScriptBody @'
echo "--listing--"; ls -la /sys/class/usb_role/ 2>&1
for d in /sys/class/usb_role/*; do
  echo "===$d==="
  echo "--target--"; readlink -f "$d" 2>&1
  echo "--role--"; cat "$d/role" 2>&1
done
'@

Adb-Run-Script -Name "sys-class-power-supply" -ScriptBody @'
echo "--listing--"; ls -la /sys/class/power_supply/ 2>&1
for d in /sys/class/power_supply/*; do
  echo "===$d==="
  for f in type status online usb_type voltage_now current_now usb_communication_capable; do
    if [ -f "$d/$f" ]; then echo "$f=$(cat "$d/$f" 2>&1)"; fi
  done
done
'@

Adb-Run-Script -Name "sys-class-udc" -ScriptBody @'
echo "--listing--"; ls -la /sys/class/udc/ 2>&1
for d in /sys/class/udc/*; do
  echo "===$d==="
  for f in state current_speed maximum_speed function; do
    if [ -f "$d/$f" ]; then echo "$f=$(cat "$d/$f" 2>&1)"; fi
  done
done
'@

# Platform soc tree (DWC3/xHCI/SSUSB/PMIC)
Adb-Run-Script -Name "soc-paths" -ScriptBody @'
find /sys/devices/platform/soc -maxdepth 5 \( -name "*dwc3*" -o -name "*ssusb*" -o -name "xhci*" -o -name "*pmic_glink*" -o -name "*ucsi*" -o -name "a600000.*" \) 2>&1 | head -200
'@

Adb-Run-Script -Name "soc-ssusb-listing" -ScriptBody @'
echo "--ssusb top--"; ls -la /sys/devices/platform/soc/a600000.ssusb 2>&1
echo "--dwc3--"; ls -la /sys/devices/platform/soc/a600000.ssusb/a600000.dwc3 2>&1
echo "--ssusb_role--"; ls -la /sys/devices/platform/soc/a600000.ssusb/usb_role/ 2>&1
echo "--dwc3_role--"; ls -la /sys/devices/platform/soc/a600000.ssusb/a600000.dwc3/usb_role/ 2>&1
'@

Adb-Run-Script -Name "soc-pmic-glink-listing" -ScriptBody @'
echo "--top--"; ls -la /sys/devices/platform/soc/soc:qcom,pmic_glink/ 2>&1
echo "--ucsi child--"; ls -la /sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,ucsi 2>&1
echo "--altmode child--"; ls -la /sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,altmode 2>&1
echo "--battery_charger child--"; ls -la /sys/devices/platform/soc/soc:qcom,pmic_glink/soc:qcom,pmic_glink:qcom,battery_charger 2>&1
'@

Adb-Run-Script -Name "soc-rpmsg-tree" -ScriptBody @'
echo "--devices--"; ls -la /sys/bus/rpmsg/devices/ 2>&1
echo "--drivers--"; ls -la /sys/bus/rpmsg/drivers/ 2>&1
echo "--pmic_glink_rpmsg--"; ls -la /sys/bus/rpmsg/drivers/pmic_glink_rpmsg 2>&1
'@

Adb-Run-Script -Name "soc-remoteproc-tree" -ScriptBody @'
echo "--listing--"; ls -la /sys/class/remoteproc/ 2>&1
for d in /sys/class/remoteproc/*; do
  echo "===$d==="
  for f in state firmware name; do
    if [ -f "$d/$f" ]; then echo "$f=$(cat "$d/$f" 2>&1)"; fi
  done
done
'@

# /sys/bus/usb (USB device tree)
Adb-Run-Script -Name "sys-bus-usb-devices" -ScriptBody @'
ls -la /sys/bus/usb/devices/ 2>&1
'@

# /proc state
Adb-Shell -Name "proc-modules" "cat" "/proc/modules"
Adb-Shell -Name "proc-version" "cat" "/proc/version"
Adb-Shell -Name "proc-cmdline-attempt" "cat" "/proc/cmdline"

Adb-Run-Script -Name "proc-modules-usb-related" -ScriptBody @'
cat /proc/modules | grep -iE "usb|dwc3|xhci|typec|ucsi|hid|pmic|fsa4480|wcd_usb|repeater|redriver|phy_msm|smp2p|q6v5|remoteproc|rpmsg|altmode|battery_charger|charger"
'@

Adb-Run-Script -Name "proc-interrupts-usb" -ScriptBody @'
cat /proc/interrupts | grep -iE "usb|dwc3|xhci|typec|ucsi|hid|hsphy|ssphy|pmic|i2c"
'@

# Logcat - filtered for USB/Type-C/PMIC/HID/UCSI
Adb-Run-Script -Name "logcat-usb-role" -ScriptBody @'
logcat -d -b all | grep -iE "data_role|power_role|role_switch|role-switch|UCSI_SET_UOR|dr_swap|pr_swap|partner|typec|ucsi|pmic_glink|dwc3|xhci|hid|enumerated|enumeration" | tail -3000
'@

Adb-Run-Script -Name "logcat-vendor-usb-tags" -ScriptBody @'
logcat -d -b all -t 5000 -s "kernel:V" "vendor.usb:V" "vendor.usbgadget:V" "Usb:V" "UsbDeviceManager:V" "UsbHandlerHal:V" "vendor.usbhal:V"
'@

# input
Adb-Shell -Name "proc-bus-input-devices" "cat" "/proc/bus/input/devices"
Adb-Run-Script -Name "ls-dev-input" -ScriptBody @'
ls -la /dev/input/ 2>&1
'@

# Dumpsys broader
Adb-Shell -Name "dumpsys-input" "dumpsys" "input"
Adb-Shell -Name "dumpsys-power" "dumpsys" "power"

# SHA256 manifest
$ManifestPath = Join-Path $Out "manifest.sha256"
Get-ChildItem -LiteralPath $Out -Filter "*.txt" | Sort-Object Name | ForEach-Object {
    $Hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $_.FullName).Hash.ToLowerInvariant()
    "$Hash  $($_.Name)" | Out-File -Encoding utf8 -Append -FilePath $ManifestPath
}
Add-Summary "manifest=$ManifestPath"
Add-Summary "manifest_sha256=$((Get-FileHash -Algorithm SHA256 -LiteralPath $ManifestPath).Hash.ToLowerInvariant())"
Add-Summary "status=passed"
