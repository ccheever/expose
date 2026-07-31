# Scope a device-sourced route to the exact `2601281407` stock inputs

**Opened:** 2026-07-31
**Lane:** N-CLEAR (`00339362A001843`)
**Status:** open — scoping only, no phone action authorized

## Why

Nothing has told the owner it does not provide the exact `2601281407`
service/full package to anyone
(`docs/d6-fleet/runs/20260731T090211Z-n-clear-2601281407-exact-package-unavailable-owner-report.md`).
That closes the vendor route and leaves the two documented fallbacks: a
persistent `2603231635` A/B rebaseline, or the host/native path.

Both fallbacks assume the artifacts must come from outside the device. N-CLEAR
is already running `2601281407`. No document in the repository evaluates
reading the exact boot chain and module-bearing roots off N-CLEAR itself, and
that gap is worth closing before the owner is asked to choose, because a
device-sourced route would preserve the `2601281407` baseline that the entire
accumulated display-experiment corpus was run against.

## What is already known

Closed routes:

- `fastboot fetch init_boot_a` → "Device does not support fetch command".
- stock `adb shell dd if=/dev/block/by-name/init_boot_a` → permission denied.
  Both recorded at `llp/0114…:604` (2026-04-28).

Proven in-house capability:

- Qualcomm Firehose readback through the Windows `NothingFlashTool` /
  `25111Pro` service path produced real `boot_a`, `init_boot_a`,
  `vendor_boot_a`, `dtbo_a`, and `vbmeta_a` images from N-PINK
  (`llp/0113…:128-134`).
- The module-bearing roots (`vendor_dlkm`, `system_dlkm`) live inside `super`
  on this device (`llp/0113…:194`), so they need a `super` readback plus
  `lpunpack`, not a direct partition read.

Relevant standing allowance:

- LLP 0137:551-557 rules out the current UFS-backed storage path as a
  pre-insertion evidence sink *because* Nothing storage appears only after
  `qcom_ice.ko` / `ufshcd-crypto-qti.ko` / `ufs-qcom.ko` load, and those are
  not built into the base kernel — but it explicitly names "storage is built
  into the trusted base and requalified" as a qualifying alternative.

## Two candidate routes to evaluate

**A. Temporary boot with storage in the trusted base (preferred if viable).**
Build the source kernel with UFS support compiled in, `fastboot boot` it on
N-CLEAR, and read the boot chain and `super` over a well-exercised temporary
boot. No flash, no EDL, no rebaseline. If it works it plausibly resolves three
of the six bench NO-GO reasons at once: exact inputs become available, the
necessity audit becomes compilable, and storage becomes a genuine
pre-transaction second sink under LLP 0137:555 — which also removes the
reserved-memory physical-range selection problem, itself currently blocked on
having exact DT.

**B. Firehose service-tool readback (fallback).** Move N-CLEAR to the Windows
bench and repeat the N-PINK readback procedure. Precedented, but requires EDL
entry, and recovery from a failed EDL attempt on N-PINK required a service-package
flash — which on N-CLEAR would force the very rebaseline route A exists to
avoid. Note the downside therefore equals the fallback already under
consideration, rather than being strictly worse than it.

## Open questions (host/static work only)

1. Does GKI/Android-common `ufs-qcom` actually drive this SoC without vendor
   patches? This is the load-bearing unknown for route A.
2. Does building storage in perturb the stock KMI? Config changes have broken
   stock-module symbol compatibility here before — the fbcon/VT case,
   `llp/0137…:146`.
3. Are `boot`/`vendor_boot`/`init_boot`/`dtbo`/`super` readable as raw block
   devices without ICE, given they are not FBE-encrypted?
4. What does LLP 0137's "and requalified" require of a trusted base that
   includes storage?
5. Does a device-sourced acquisition change the Gate A-0 lawful-source
   determination? Reading firmware from a device the owner owns is a different
   question from obtaining a vendor service package, and the answer is the
   owner's to give either way.

## Constraints

- Gate A-0 is still required before extracting or analyzing any scoped
  proprietary artifact, whatever its source (LLP 0137:508-521). This ticket
  covers scoping only.
- No `adb`, `fastboot`, temporary boot, flash, partition write, EDL entry, or
  module insertion is authorized by this ticket.
- Kernel source lives on `expose-builder-nothing`, not locally, so questions 1
  and 2 need to be answered there.
