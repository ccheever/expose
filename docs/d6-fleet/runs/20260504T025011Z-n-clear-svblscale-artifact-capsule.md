# 20260504T025011Z N-CLEAR SV BL Scale Artifact And Run Capsule

Lane: `N-CLEAR`
Attention: unattended if Clear is already attached to this Mac
Status: run completed negative; stock recovered
Classification: one-variable source-backed display probe; no boot/rootfs partition write

## Purpose

Build a Clear-specific run-156 image for the corrected stock
`HWPeripheralDRM::SetBLScale()` side effect. The display variable is connector
`sv_bl_scale=65535`, which is distinct from the already-failed Clear run `147`
manual sibling `bl_scale=1024` write.

Static basis:

- `HWPeripheralDRM::SetBLScale(unsigned int)` calls DRM op `0x4b` with DPPS
  feature `0xb`.
- DPPS feature `0xb` maps to DRM property enum `0x72`.
- Property enum `0x72` maps to connector property `sv_bl_scale`; enum `0x73`
  maps to sibling `bl_scale`.
- Clear run `154` reported connector `62` with live `sv_bl_scale=65535`.
- Silver's run `151` capsule is the same source-backed candidate, but Clear has
  the current same-boot Mac ACM route and recovered cleanly after run `155`.

This capsule does not reopen AIQE, broad DSPP/LTM/color blobs, SDM refresh,
framebuffer lifetime, repaint, expected-present, early-wakeup, or sibling
`bl_scale` probes.

## Artifact

```text
label=bootimg-d6-clear-drm-rm69260-mode120-svblscale-acm-156
local_image=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-mode120-svblscale-acm-156/boot.img
builder_image=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-mode120-svblscale-acm-156/boot.img
boot_img_sha256=9d91f442d25e359719385ec1b01c7fe2f74db07cb560c19061cd262c12b3f97c
replacement_kernel_sha256=ba6e12796e436152cf74e7db2f07f7a69bc2ec18468f2e5a5f5717152e64f81c
builtin_initramfs_manifest_sha256=fa718718553dabdd7431973be53d90f81f3a106f55ab8a3726bd875cc01c316d
source_commit=fe9b4012b97fb1d1f52455b53ed1c2c858e726de
source_dirty=no
build_host=expose-builder-pixel
payload_tool_sha256=8da783416bd18423b12d1a044d39da13bd137c7c999665fd4b58eddad45302da
initramfs_payload_tool_sha256=b3310456e79bef0220446966cebc6badc0a7936bbfefa2c2e58bdf5c1ccdab49
payload_rc=src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-mode120-svblscale-clear-target.rc
payload_rc_sha256=525acb10ffe3341a10eab5682d9230000974340a44c13946c75e5d48018a568c
```

The artifact was built from a clean Git bundle checkout on the builder and then
copied back to the Mac. The embedded payload writes retained diagnostics under:

```text
/metadata/aconfig/expose-clear-d3-svblscale-*
```

## Run Envelope

- Host: this Mac
- Device serial: `00339362A001843`
- Boot mode: temporary `fastboot boot`
- Channel: CDC ACM
- Persistent writes: diagnostic text files under `/metadata/aconfig` only
- No boot, init_boot, userdata, metadata-rootfs, or stock partition write
- Required board resource before phone command: `this-mac-usb`
- Required local lock: `~/.expose/d6-fleet/locks/this-mac-usb.lock`

## Exact Variable

```text
connector=62
crtc=164
plane=86
mode=1260x2800
property=sv_bl_scale
value=65535
target_option=stock-mode120-firstframe-sv-bl-scale-real-compact
```

## Preconditions

1. Re-read the fleet board and confirm `this-mac-usb` is free.
2. Claim `this-mac-usb` in the board and create the local lock.
3. Confirm the only target is Clear serial `00339362A001843` before any
   `adb` or `fastboot` command.
4. Verify local `boot.img` SHA-256 equals
   `9d91f442d25e359719385ec1b01c7fe2f74db07cb560c19061cd262c12b3f97c`.
5. Stop if Clear is absent from both serial-pinned ADB and fastboot.

## Command

```sh
BOOT_IMAGE=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-mode120-svblscale-acm-156/boot.img
test "$(sha256sum "$BOOT_IMAGE" | awk '{print $1}')" = "9d91f442d25e359719385ec1b01c7fe2f74db07cb560c19061cd262c12b3f97c"

CHANNEL=acm \
BOOT_IMAGE="$BOOT_IMAGE" \
PROBE_LABEL=d6-clear-drm-rm69260-mode120-svblscale-acm-156-nowrap \
FASTBOOT_SERIAL=00339362A001843 \
ANDROID_SERIAL=00339362A001843 \
HOST_WAIT_SECONDS=220 \
HOST_CAPTURE_SECONDS=220 \
HOST_MONITOR_SECONDS=360 \
FIRST_COMMAND=status \
FINAL_COMMAND= \
FINAL_DELAY_SECONDS=0 \
WAIT_FOR_HANDOFF_SECONDS=45 \
WAIT_FOR_RETURN_SECONDS=360 \
METADATA_ACONFIG_PATTERNS='expose-clear-d3-svblscale-*' \
scripts/run-nothing-phone-clear-pre-keyboard-status-probe.sh
```

If the runner leaves Clear in fastboot, capture serial-pinned fastboot state and
recover only with:

```sh
fastboot -s 00339362A001843 reboot
```

## Proof

Positive telemetry requires all of:

- Retained ACM, kmsg, or metadata evidence contains
  `event=payload_drm_atomic_sv_bl_scale_prop id=<nonzero> value=65535`.
- The target atomic path reports success for connector `62`, CRTC `164`, plane
  `86`, and mode `1260x2800`.
- RM engines and Cesta votes remain held through the foreground hold.
- At least one missing display-start signal improves over run `155`: sustained
  `num_bl_frames`, repeated userspace `VSYNC`/retire activity, nonzero measured
  FPS or frame count beyond the run-155 transient, command-DMA frame fields
  advancing, or nonzero actual/panel brightness.
- Clear returns to stock Android or serial-pinned fastboot recovery returns it
  to stock Android.

Visible built-in display text is not expected to be proven unattended. If
telemetry improves, the next capsule must be attended or camera-equipped.

## Disproof

Treat any of these as negative or blocked:

- `sv_bl_scale` property is missing, property id is zero, or the atomic write
  fails.
- Any extra display variable is applied beyond `sv_bl_scale=65535`.
- RM/Cesta/DSI/KMS regress before or during target hold.
- No improvement over the run-155 baseline: no sustained `num_bl_frames`, no
  useful VSYNC/FPS/frame-count movement, command-DMA frame fields remain `0000`,
  brightness stays absent/zero, and no visible text can be claimed.
- Wrong serial, hash mismatch, unqualified phone command, or recovery needs
  anything beyond serial-pinned fastboot reboot.

## Result

Run `156` completed at `2026-05-04T03:12:00Z` and did not advance D6. The
temporary boot returned to fastboot, ACM enumerated as `/dev/cu.usbmodem2101`,
but the serial monitor read `0` bytes and the first `status` write failed with
`Device not configured`. Post-run fastboot capture matched Clear serial
`00339362A001843`, product `FroggerPro`, slot `a`; serial-pinned
`fastboot -s 00339362A001843 reboot` returned Clear to stock Android with
`sys.boot_completed=1` and the baseline stock fingerprint.

Post-Android metadata pull
`/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T030819Z-d6-clear-drm-rm69260-mode120-svblscale-acm-156-post-android-metadata`
confirmed the intended atomic property path executed (`sv_bl_scale_set=1`,
`sv_bl_scale=65535`, kmsg property id `57`), but the display-start counters
remained negative: `fps: 0.0 frame_count:0`, `num_bl_frames=0`, and `VSYNC=0`.

Outcome details are in
`docs/d6-fleet/runs/20260504T030732Z-n-clear-svblscale-run-156-outcome.md`.
