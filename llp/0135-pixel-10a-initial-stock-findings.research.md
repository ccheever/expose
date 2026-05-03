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
the attached physical unit has not reported its transport serial, product,
stock build, active slot, bootloader state, or restore path.

The immediate job is to turn Pixel 10a from "physically attached to
`build-machine`" into a documented, recoverable D6 experiment lane. Until the
facts below are filled from the real device and a restore path is proven,
P-LAVENDER must not run D6 probes, Pixel 10 Pro XL artifacts, flashing, or
destructive storage work.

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

That public report is useful for search and staging hypotheses only. It is not
proof for this physical unit. The attached device must confirm its own product
and build through ADB or fastboot before any restore or probe work depends on
those values.

## Required Admission Facts

These are empty until captured from P-LAVENDER:

| Fact | Status | Evidence |
| --- | --- | --- |
| Transport serial | unknown | pending `p-lavender-stock-admission-001` |
| ADB product/codename | unknown | pending `getprop ro.product.device` |
| Fastboot product | unknown | pending already-visible fastboot or later bootloader capture |
| Retail model | unknown | pending `getprop ro.product.model` |
| Stock build ID | unknown | pending `getprop ro.build.id` |
| Stock fingerprint | unknown | pending `getprop ro.build.fingerprint` |
| Active slot | unknown | pending Android slot suffix and later fastboot current-slot |
| Bootloader state | unknown | pending Android boot properties and later bootloader capture |
| Verified boot state | unknown | pending Android boot properties and later bootloader capture |
| Flash lock state | unknown | pending Android boot properties and later bootloader capture |
| Baseband | unknown | pending Android and later fastboot captures |
| Display size/density | unknown | pending stock Android display capture |
| Storage layout | unknown | pending `/dev/block/by-name` and later factory-image metadata |
| Restore image | not staged | pending official bundle discovery, checksum verification, and staging |
| Restore proof | not proven | blocked until a Pixel 10a restore path is selected and tested |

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

1. Fill the required admission table from `p-lavender-stock-admission-001`.
2. Add the exact official factory or OTA bundle names, direct source URLs, and
   full SHA-256 values once the attached device reports its build.
3. Record the first restore proof or the exact attended blocker preventing it.
4. Promote this LLP to Active only after the stock capture and restore path are
   real evidence, not public-report hypotheses.
