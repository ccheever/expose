# 20260504T013219Z P-GREEN MTP-Only Passive USB Inventory

Lane: `P-GREEN`
Attention: unattended passive host inventory
Status: blocked on operator USB-debugging authorization or bootloader entry
Classification: passive USB inventory; no phone shell, reboot, or fastboot getvar

## Purpose

Clarify the post-restore blocker after the recapture helper reported Green
absent from ADB and fastboot.

This did not run `adb shell`, reboot the phone, query fastboot variables, flash,
or write to the phone. It only listed build-machine USB devices plus ADB and
fastboot transport tables.

## Commands

```sh
ssh build-machine 'lsusb; echo ---; lsusb -t'

ssh build-machine 'find /sys/bus/usb/devices -maxdepth 1 -type l -print | while read d; do
  v=$(cat "$d/idVendor" 2>/dev/null || true)
  p=$(cat "$d/idProduct" 2>/dev/null || true)
  s=$(cat "$d/serial" 2>/dev/null || true)
  m=$(cat "$d/manufacturer" 2>/dev/null || true)
  pr=$(cat "$d/product" 2>/dev/null || true)
  if [ -n "$v$p$s$m$pr" ]; then
    printf "%s vendor=%s product=%s serial=%s manufacturer=%s product_name=%s\n" \
      "${d##*/}" "$v" "$p" "$s" "$m" "$pr"
  fi
done | sort'

ssh build-machine 'ANDROID_SERIAL=63180DLCQ000AN adb devices -l; FASTBOOT_SERIAL=63180DLCQ000AN fastboot devices -l'
```

## Result

The USB inventory shows Green physically connected but exposing only MTP:

```text
4-1 vendor=18d1 product=4ee1 serial=63180DLCQ000AN manufacturer=Google product_name=Pixel 10 Pro XL
```

`lsusb` reports the same device as:

```text
Bus 004 Device 023: ID 18d1:4ee1 Google Inc. Nexus/Pixel Device (MTP)
```

The build-machine ADB table did not list Green. It listed only Silver and
Porcelain:

```text
00339362A000940        device usb:7-1 product:FroggerPro model:A069P device:FroggerPro
58160DLCQ001ZL         device usb:5-1 product:mustang model:Pixel_10_Pro_XL device:mustang
```

The build-machine fastboot table was empty for Green.

## Interpretation

Green is not unplugged. It is connected to build-machine as an MTP-only Android
device after the official restore, which is consistent with USB debugging being
disabled or not authorized after the userdata wipe.

The next operator action is now narrower:

1. Enable/authorize USB debugging on Green in Android setup, then run the
   post-restore recapture helper in auto mode; or
2. Manually place Green in the bootloader, then run the helper in bootloader
   mode.

Until one of those happens, P-GREEN cannot close the post-restore stock Android
and unlocked bootloader recaptures, and the qualification smoke remains blocked.
