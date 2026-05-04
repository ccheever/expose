# 20260504T011700Z P-GREEN Qualification Smoke Reviewer

Lane: `P-GREEN`
Attention: unattended
Status: ready
Classification: host-side reviewer added; no P-GREEN phone run

## Purpose

Add a reviewer for the prepared P-GREEN post-restore qualification smoke before
spending an attended recovery window on it. The smoke runner writes a long
summary file; this reviewer turns the required gates into pass/gap output.

## Script

Path:

```text
scripts/review-p-green-qualification-smoke.sh
```

Default P-GREEN expectations:

```text
EXPECTED_SERIAL=63180DLCQ000AN
EXPECTED_BUILD_FINGERPRINT=google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys
EXPECTED_PROBE_BOOT_IMAGE_SHA256=38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3
EXPECTED_STOCK_INIT_BOOT_SHA256=65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7
EXPECTED_WRAPPER_MODE=expose-init-poll-handoff-with-build-prop
EXPECTED_CONTROL_PROP_VALUE=CP1A.260405.117
EXPECTED_STOCK_CONTROL_PROP=CP1A.260405.005
```

The reviewer checks:

- preflight ADB state, product, stock fingerprint, and stock control prop
- probe and stock image hashes
- wrapper mode and active-slot `init_boot` target
- early and late evidence directories, summaries, serial, boot completion,
  fingerprint, orange verified boot, and expected probe boot image hash
- Expose boot prop marker lines during the probe
- stock `init_boot` restore evidence: ADB device, boot completed, stock control
  prop restored, and no retained `ro.bootimage.expose.stage0`
- absence of `ERROR:`, `FAILED`, `FAILURE`, or `fatal:` markers in the summary

## Verification

Syntax and help:

```sh
bash -n scripts/review-p-green-qualification-smoke.sh
scripts/review-p-green-qualification-smoke.sh --help
```

The script was also run from stdin on `build-machine` against the known-good
Porcelain common/GKI wrapper smoke summary, with Porcelain-specific expected
serial and the older control prop value:

```sh
EXPECTED_SERIAL=58160DLCQ001ZL \
EXPECTED_CONTROL_PROP_VALUE=CP1A.260405.116 \
scripts/review-p-green-qualification-smoke.sh \
  /home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T050729Z.summary.txt
```

Result:

```text
pass_count=48
gap_count=0
result=PASS
```

That old summary is not P-GREEN evidence. It only proves the reviewer accepts
the same runner/evidence shape when all expected fields are present.

## Use In P-GREEN Smoke

After the qualification smoke runner completes, review the generated summary:

```sh
SUMMARY_PATH=/home/ccheever/expose-build/images/p-green-common-gki-init-boot-wrapper-$(date -u +%Y%m%dT%H%M%SZ).summary.txt

# run smoke with SUMMARY_PATH set, then:
EXPECTED_SERIAL=63180DLCQ000AN \
EXPECTED_CONTROL_PROP_VALUE=CP1A.260405.117 \
./scripts/review-p-green-qualification-smoke.sh "$SUMMARY_PATH"
```

## Result

Ready. P-GREEN qualification smoke itself remains blocked until the
post-restore stock and unlocked bootloader recaptures pass.
