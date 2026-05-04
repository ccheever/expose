# 20260504T033716Z N-CLEAR Dimming Enable Artifact And Run Capsule

Lane: `N-CLEAR`
Attention: unattended if Clear is already attached to this Mac
Status: artifact staged; phone run pending
Classification: one-variable source-backed display probe; no boot/rootfs partition write

## Purpose

Build a Clear-specific run-157 image for the stock
`DisplayBase::SetDimmingEnable(1)` side effect. Static decode maps that stock
API to DRM op `0x49`, PP feature `0x15`, and connector property
`dimming_dyn_ctrl=1`.

Static basis:

- `DisplayBase::SetDimmingEnable(int)` builds a 40-byte PP feature payload with
  feature id `0x15`, range type `1`, value `enable > 0 ? 1 : 0`, connector
  marker `0xC0C0C0C0`, then calls `SetPPConfig`.
- `HWDeviceDRM::SetPPConfig` routes the connector marker through
  `DRMAtomicReq::Perform` op `0x49`.
- `DRMPPManager::Init` maps property enum `0x9a` to PP feature slot `0x200`,
  feature id `21`, which is connector property `dimming_dyn_ctrl`.
- Clear run `154` reported connector `62` with live `dimming_dyn_ctrl` property
  id `65`, current value `0`, and range `0..18446744073709551615`.

This capsule intentionally does not set the sibling `dimming_min_bl` property.
That is a separate stock API (`SetDimmingMinBl`) and would make this first run a
two-variable result.

## Artifact

```text
label=bootimg-d6-clear-drm-rm69260-mode120-dimming-enable-acm-157
local_image=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-mode120-dimming-enable-acm-157/boot.img
builder_image=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-mode120-dimming-enable-acm-157/boot.img
boot_img_sha256=6eb8b95e14d68e4756758a736495c8d6950a65922cd407f321f5432116d4c87b
replacement_kernel_sha256=9fb5a432c5776a18a44fdc58f89216792b9af1304d720713adc1d27a0f171582
builtin_initramfs_manifest_sha256=1099317e7a08686c3bb0edb3dba005c7046e5f48baef2f73e16ab0598d160929
source_commit=1bdc702eabfb685d6f07c15fb6621c4f3361494e
source_dirty=no
build_host=expose-builder-pixel
payload_tool_sha256=aa0ca863af3d3bb0f927f7f4d409128bea5630e0c8eb2d77f6ada697686b79d5
initramfs_payload_tool_sha256=aa0ca863af3d3bb0f927f7f4d409128bea5630e0c8eb2d77f6ada697686b79d5
payload_rc=src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-mode120-dimming-enable-clear-target.rc
payload_rc_sha256=d130177f2f3c0889ed4c558958a9212734ba558927e2da4a320cf38bede412ac
```

The artifact was built from a clean Git bundle checkout on Builder 2 at
`/home/ccheever/projects/expose-clean-dimming-157` and copied back to this Mac.
The embedded payload writes retained diagnostics under:

```text
/metadata/aconfig/expose-clear-d3-dimming-enable-*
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
property=dimming_dyn_ctrl
value=1
target_option=stock-mode120-firstframe-dimming-enable-real-compact
```

## Preconditions

1. Re-read the fleet board and confirm `this-mac-usb` is free.
2. Claim `this-mac-usb` in the board and create the local lock.
3. Confirm the only target is Clear serial `00339362A001843` before any `adb`
   or `fastboot` command.
4. Verify local `boot.img` SHA-256 equals
   `6eb8b95e14d68e4756758a736495c8d6950a65922cd407f321f5432116d4c87b`.
5. Stop if Clear is absent from both serial-pinned ADB and fastboot.

## Command

```sh
BOOT_IMAGE=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-drm-rm69260-mode120-dimming-enable-acm-157/boot.img
test "$(sha256sum "$BOOT_IMAGE" | awk '{print $1}')" = "6eb8b95e14d68e4756758a736495c8d6950a65922cd407f321f5432116d4c87b"

CHANNEL=acm \
BOOT_IMAGE="$BOOT_IMAGE" \
PROBE_LABEL=d6-clear-drm-rm69260-mode120-dimming-enable-acm-157-nowrap \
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
METADATA_ACONFIG_PATTERNS='expose-clear-d3-dimming-enable-*' \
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
  `event=payload_drm_atomic_dimming_dyn_ctrl_prop id=<nonzero> value=1`.
- The target summary reports `dimming_dyn_ctrl_set=1` and
  `dimming_dyn_ctrl=1`.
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

- `dimming_dyn_ctrl` property is missing, property id is zero, or the atomic
  write fails.
- Any extra display variable is applied beyond `dimming_dyn_ctrl=1`.
- RM/Cesta/DSI/KMS regress before or during target hold.
- No improvement over the run-155 baseline: no sustained `num_bl_frames`, no
  useful VSYNC/FPS/frame-count movement, command-DMA frame fields remain
  `0000`, brightness stays absent/zero, and no visible text can be claimed.
- Wrong serial, hash mismatch, unqualified phone command, or recovery needs
  anything beyond serial-pinned fastboot reboot.
