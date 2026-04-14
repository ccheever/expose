# LLP 0112: Nothing Phone Probe Evidence Bundle

**Type:** Spec
**Status:** Draft
**Systems:** Boot, Recovery, Build, Diagnostics, Operations
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-14
**Related:** LLP 0099, LLP 0103, LLP 0110, LLP 0111, LLP 0114

## Summary

This spec defines the canonical evidence bundle for reversible Nothing Phone bring-up probes.

The rule is:

> Every probe worth repeating must leave behind one self-describing bundle that explains what was built, what was booted, what the host saw, and what the phone looked like after it returned.

This is not just a logging preference. It is part of Expose's supportability discipline from LLP 0103 and the observability-first milestone ladder from LLP 0110.

## Scope

This spec applies to:

- reversible temporary Nothing probe boots
- Nothing stock-kernel probe runs
- future early-userspace Nothing probes that are still meant to return the device to stock afterward

It does not yet define the final shape for:

- persistent flash incidents
- Windows `NothingFlashTool` rescue bundles
- OTA or recovery-mode support bundles

## Required properties

A valid Nothing probe evidence bundle must be:

- **timestamped**
- **self-contained enough to review later**
- **tied to explicit input artifacts**
- **clear about degraded captures**

It must answer these questions without guesswork:

1. Which device was used?
2. Which probe image was built or booted?
3. Which stock inputs did that probe depend on?
4. What did the host command path do?
5. Did the phone come back to normal Android?
6. What evidence exists that the probe actually ran?
7. Which captures failed or were unavailable?

## Canonical layout

Bundle root:

- `~/expose-build/firmware/nothing-4a-pro/probe-bundles/<timestamp>-<label>/`

Required files and directories:

```text
<bundle>/
  summary.txt
  inputs.txt
  build.log
  boot.log
  postboot/
    summary.txt
    getprop.txt
    logcat-all.txt
    logcat-filtered.txt
    proc-cmdline.txt
    proc-version.txt
    dmesg.txt
    pstore-ls.txt
    pstore-pull.txt
    capture-failures.txt         # optional
```

Optional additions:

```text
<bundle>/
  artifacts/
    boot-image.sha256
  host/
    adb-devices-before.txt
    fastboot-devices-before.txt
  postboot/
    probe-marker-hits.txt
```

The bundle root may include more files, but the required ones above define the reviewable minimum.

## File semantics

### `summary.txt`

Top-level run summary written by the orchestrating runner.

Required fields:

- `timestamp_utc`
- `label`
- `device_product`
- `device_model`
- `probe_marker`
- `probe_init_path`
- `build_fingerprint_pre`
- `slot_suffix_pre`
- `probe_image`
- `probe_image_sha256`
- `stock_kernel_image` or `stock_input_root`
- `build_log`
- `boot_log`
- `postboot_dir`

Recommended additional fields when a runner verifies a unique breadcrumb:

- `probe_marker_observed`

### `inputs.txt`

Human-readable record of the build inputs and assumptions.

Should include:

- relevant script paths
- relevant environment overrides
- stock artifact paths used
- whether the probe was stock-kernel or generic-kernel based

### `build.log`

Full stdout/stderr transcript from probe-image construction.

When a probe varies the init path or kernel cmdline, the build log should print the effective values so the bundle can prove what was actually built without re-unpacking the image later.

### `boot.log`

Full stdout/stderr transcript from the temporary boot invocation.

### `postboot/`

This directory captures the phone state after the probe returns to normal `adb`.

It is intentionally close to the Pixel probe evidence model already present in the repo.

## Required postboot captures

Inside `postboot/`, the following are required unless the device never returns to Android:

- `summary.txt`
- `getprop.txt`
- `logcat-all.txt`
- `logcat-filtered.txt`

The following are strongly preferred and should be attempted:

- `proc-cmdline.txt`
- `proc-version.txt`
- `dmesg.txt`
- `pstore-ls.txt`
- pulled `pstore/`
- `proc-last-kmsg.txt`
- `probe-marker-hits.txt` when the runner injects a unique `expose_probe=` marker

If any of these fail, the failure must be recorded in `capture-failures.txt` rather than silently ignored.

## Capture rules

### 1. Degraded capture is explicit

If a capture fails because:

- permissions block it
- the file does not exist
- the phone returned in a slightly different state

that is acceptable as long as the failure is recorded.

### 2. No hidden host state

The bundle should not depend on the reader knowing:

- which image the operator "probably used"
- which script version was run
- whether the run was before or after a stock artifact was moved

The bundle should say it directly.

### 3. One run, one bundle

Do not reuse old output directories for new probe attempts.

### 4. Bundle before interpretation

The bundle is the evidence. The interpretation belongs in LLPs, notes, or reviews afterward.

## First implementation target

The first script flow that should implement this spec is:

- a Nothing stock-kernel temporary probe runner

because it is the safest reversible probe shape currently allowed on the reserve device.

## Non-goals

This spec does not require:

- uploading large images into every bundle by default
- copying the entire built probe image into the bundle
- Windows rescue readbacks to be reformatted into this exact layout

Hashes and explicit source paths are sufficient for the first version.
