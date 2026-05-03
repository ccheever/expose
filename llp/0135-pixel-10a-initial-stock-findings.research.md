# LLP 0135: Pixel 10a Initial Stock Findings

**Type:** Research
**Status:** Draft
**Systems:** Hardware, Pixel 10a, D6, Recovery, Device Support
**Author:** Codex
**Date:** 2026-05-03
**Related:** LLP 0108, LLP 0120, LLP 0126, LLP 0134, docs/d6-fleet/lanes/p-lavender.md

## Summary

This document is the admission notebook for the Pixel 10a Lavender lane
(`P-LAVENDER`) in LLP 0134. It is intentionally not yet an Active stock finding:
the attached physical unit has reported its stock Android identity, but it has
not yet passed bootloader-side capture, unlock transition, factory-image
staging, or restore proof.

The immediate job is to turn Pixel 10a from "stock Android ADB-visible on
`build-machine`" into a documented, recoverable D6 experiment lane. Until the
remaining bootloader and restore facts are real evidence, P-LAVENDER must not
run D6 probes, Pixel 10 Pro XL artifacts, flashing, or destructive storage work.

## Public Preflight

Official Google factory-image documentation says the factory-image packages are
for restoring Nexus or Pixel devices to their original firmware and that full
OTA sideloading is usually easier and safer for ordinary updates:

- <https://developers.google.com/android/images>
- <https://developers.google.com/android/ota>

The AOSP build-number/codename page retrieved during admission lists Pixel 10
series codenames for `frankel`, `blazer`, `mustang`, and `rango`, but the page
snapshot did not list Pixel 10a in its codename table:

- <https://source.android.com/docs/setup/reference/build-numbers>

Public reporting says Google released Pixel 10a factory images under codename
`stallion`, with two March 2026 Android 16 builds:

- `BD6A.251031.001.A4`
- `CP1A.260305.018`

That public report is now partially corroborated by the physical unit's stock
Android capture: this Lavender unit reports product `stallion` and build
`BD6A.251031.001.A4`. The report is still not a substitute for Google's direct
factory/OTA URL and full SHA-256 before restore work.

## Stock Android Capture

Read-only stock Android admission completed on 2026-05-03:

- Evidence path: `/home/ccheever/expose-build/firmware/pixel-10a/stock-state/20260503T233342Z-p-lavender-admission-final`
- Bundle index: `SHA256SUMS` sha256 `a6e08cec255415f2402048bcd524bec1a94ac35749034d018d17bb995747ee99`
- Lane run: `docs/d6-fleet/runs/20260503T232951Z-p-lavender-stock-admission.md`
- Capture script: `scripts/capture-pixel-10a-stock-admission.sh`

## Required Admission Facts

These are empty until captured from P-LAVENDER:

| Fact | Status | Evidence |
| --- | --- | --- |
| Transport serial | `5B281JEA315841` | stock admission capture |
| ADB product/codename | `stallion` | `getprop ro.product.device` |
| Fastboot product | unknown | pending already-visible fastboot or later bootloader capture |
| Retail model | Pixel 10a | `getprop ro.product.model` |
| Stock build ID | `BD6A.251031.001.A4` | `getprop ro.build.id` |
| Stock fingerprint | `google/stallion/stallion:16/BD6A.251031.001.A4/14430399:user/release-keys` | `getprop ro.build.fingerprint` |
| Active slot | `_a` from Android | `getprop ro.boot.slot_suffix`; fastboot current-slot pending |
| Bootloader state | locked from Android | `getprop ro.boot.vbmeta.device_state`; bootloader capture pending |
| Verified boot state | green from Android | `getprop ro.boot.verifiedbootstate`; bootloader capture pending |
| Flash lock state | `1` from Android | `getprop ro.boot.flash.locked`; bootloader capture pending |
| Baseband | `g5400i-250922-251029-B-14352203,g5400i-250922-251029-B-14352203` | Android stock capture; fastboot capture pending |
| Display size/density | `1080x2424`, density `420` | `wm size`, `wm density`, `dumpsys display` |
| Storage layout | Android by-name capture present | `/dev/block/by-name`; factory-image metadata pending |
| Restore image | not staged | pending official bundle discovery, checksum verification, and staging |
| Restore proof | not proven | blocked until a Pixel 10a restore path is selected and tested |

Additional stock properties:

- Hardware SKU: `GE1GQ`
- Platform: `zumapro`
- SoC: Google Tensor G4
- GPU properties: `ro.hardware.egl=mali`, `ro.hardware.vulkan=mali`
- Bootloader property: `stallion-16.4-14387552`
- First API level: `35`
- Built-in display: `1080x2424`, 60 Hz / 120 Hz stock modes, display product
  info `staea-00C-00`
- Android by-name storage includes slotted `boot`, `init_boot`,
  `vendor_boot`, `vendor_kernel_boot`, `dtbo`, `pvmfw`, `vbmeta`,
  `vbmeta_system`, and `vbmeta_vendor`, plus unslotted `metadata`, `misc`,
  `super`, and `userdata`

## Admission Run Plan

The first prepared run is:

- `docs/d6-fleet/runs/20260503T232951Z-p-lavender-stock-admission.md`

That run is deliberately limited to transport identity and stock Android
read-only capture. It may list visible transports to discover the pending
serial, but after discovery all target reads must use serial-pinned `adb -s`
or `fastboot -s` commands. It must stop if the Pixel 10a cannot be distinguished
from the other build-machine devices or if the phone requires screen input.

## Restore Notes

Pixel 10a should inherit the Tensor Pixel recovery posture from LLP 0108 and
the Pixel 10 Pro XL recovery ladder only as a starting point:

- fastboot-visible failures are usually recoverable;
- no Qualcomm EDL-style fallback should be assumed;
- Android Flash Tool is the safest first restore proof;
- a local factory-image restore is not the active path until the exact official
  Pixel 10a bundle is staged and checksum-verified.

No P-LAVENDER custom boot or persistent write is authorized until this document
records a physical-unit restore proof.

## Next Updates

1. Add the exact official factory or OTA bundle names, direct source URLs, and
   full SHA-256 values once the attached device reports its build.
2. Capture bootloader-side product, serial, slot, lock, bootloader, baseband,
   and partition facts.
3. Record the first restore proof or the exact attended blocker preventing it.
4. Promote this LLP to Active only after the stock capture and restore path are
   real evidence, not public-report hypotheses.
