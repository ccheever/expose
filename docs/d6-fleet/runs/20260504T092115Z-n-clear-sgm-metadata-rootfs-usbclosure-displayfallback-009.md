# 20260504T092115Z N-CLEAR SGM Metadata Rootfs USB Closure Display Fallback 009

Lane: `N-CLEAR`
Attention: attended / destructive
Status: staged / blocked by active N-PINK operator and powered-hub claim

## Capsule

- `lane_id`: `N-CLEAR`
- `attention_class`: attended, destructive metadata write
- `host`: this Mac for USB orchestration; Builder 2 `expose-builder-pixel` for the boot image build
- `device`: Clear Nothing Phone (4a) Pro, serial `00339362A001843`
- `artifact_label`: `bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-009`
- `probe_label`: `d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-009`
- `payload_rc`: `src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-d6-clear-sgm-metadata-rootfs-target.rc`
- `rootfs_bundle`: `/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001`
- `local_rootfs_bundle`: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T043059Z-n-clear-d6-metadata-rootfs-approved-001`
- `phone_persistent_write`: mounts `/dev/block/by-name/metadata` read-write and refreshes `/expose-metadata/d6`
- `operator_keyboard_commands`: `STATUS`, `MARK CLEARD6`, `READMARK`, `DONE`

## Delta From 008

Run `007` reached the line editor but had two failures: the foreground display
failed at full connector atomic test with `errno=13`, and the Mac-to-powered-hub
handoff never produced downstream USB/HID/key events. Artifact `008` addressed
only the display side with active-CRTC plane-only atomic and legacy `SETPLANE`
fallbacks.

Artifact `009` keeps those display fallbacks and adds the D4 `195` USB closure
that previously captured real keyboard events on Clear. The build enables stage0
USB control, stage0 USB bind, gadget HID setup, a 13 second payload dispatch
delay, and four module-load passes. The expanded vendor module list is 186
entries and includes the modules missing from `008`:

```text
smp2p.ko
smp2p_sleepstate.ko
qti_battery_debug.ko
qti_battery_charger.ko
charger-ulog-glink.ko
qti-glink-adc.ko
pmic-glink-debug.ko
eud.ko
repeater.ko
phy-msm-m31-eusb2.ko
phy-msm-snps-eusb2.ko
phy-msm-ssusb-qmp.ko
repeater-qti-pmic-eusb2.ko
xhci-sideband.ko
usb_f_gsi.ko
usb_f_cdev.ko
usb_f_qdss.ko
expose_sgm_force_regulators.ko
msm_drm.ko
```

## Build Result

Passed on Builder 2 from isolated checkout
`/home/ccheever/projects/expose-clean-nclear-d6-sgm-metadata-d1ede7a` with the
local display fallback plus D4 USB closure settings applied.

```text
repo_commit=d1ede7a1538c7ea7f1fdba43b2cc345e0878b609
repo_dirty=yes
build_timestamp_utc=20260504T092115Z
builder_output_dir=/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-009
local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-009
boot_img_sha256=4efe4472d90016d3431eaba80de2b5d2a819c2f3a57fd899bf4789711e9f3c08
builtin_initramfs_manifest_sha256=f76724058d0b460d964bdf467ae4398ccd3045b0c6137626424e3f692fe43442
replacement_kernel_sha256=302bc52fa91fce33bf4981ed02aefb6eac1bd31e2516df5d6a285d6d8649f1a1
payload_tool_sha256=16ad02d0b54f09bffb1deae7e2028eb2d23bc34cb3a74c8f652bc1541187b2ca
payload_rc_sha256=d31ecb413d2467dc53314fcd5dfb52668711fc36573f734ddd0c67f7ffa37feb
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-usbclosure-displayfallback-009 panic=30
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d6-kbd-usbdf009
native_init_stage0_usb_control=1
native_init_stage0_usb_control_bind=1
native_init_stage0_usb_gadget_hid=1
stage0_payload_dispatch_delay_seconds=13
stage0_module_load_passes=4
vendor_module_load_entries=186
```

Static AArch64 compile and the full image build passed. The warnings are the
pre-existing marker-value truncation warning and the longer stage0 status-line
truncation warning when USB HID control is enabled.

Use the existing hosttrace readback artifact after any phone run:

```text
readback_artifact_label=bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002
readback_local_output_dir=/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002
readback_boot_img_sha256=fa2fbb71aeab9d0dd7c589dbf036c7ecd821763b2884820484246a7955f3c8bd
```

## Expected Flow

1. Do not run while another lane holds `operator`, `this-mac-usb`,
   `powered-hub-keyboard`, `metadata-destructive-write`, or
   `nothing-destructive-write`.
2. Claim those resources and create matching filesystem locks under
   `~/.expose/d6-fleet/locks/`.
3. Use serial-pinned `fastboot boot` only; do not flash `boot_a`,
   `init_boot`, `vendor_boot`, `metadata`, or `userdata`.
4. Stage0 loads the RM69260, SGM, USB, PMIC, Type-C, PHY, repeater, xHCI, and
   gadget modules; refreshes `/metadata/d6`; runs the SGM/RM69260 primer; then
   starts the foreground DRM keyboard shell.
5. The operator watches from boot, moves Clear from this Mac to the powered
   keyboard hub when prompted, then types `STATUS`, `MARK CLEARD6`, `READMARK`,
   and `DONE` with Enter after each command, even if the screen is black.
6. Run durable readback with
   `bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-002`
   and collect post-stock Android evidence.

## Proof Target

Positive D6 evidence requires visible `EXPOSE D6 SHELL`, echoed physical
keyboard commands, durable transcript/result files for the typed commands,
marker update to `CLEARD6`, rootfs persistence under `/metadata/d6`, and stock
Android or fastboot recovery.

Useful partial evidence is:

- `shell-display.txt` reports `display_open_plane_only` or
  `display_open_setplane`;
- `shell-host-trace.txt` shows downstream USB, HID, input, or key-event movement
  after the powered-hub switch;
- `shell-summary.txt` has nonzero `key_events`, `hidraw_entries`, or command
  counts;
- readback preserves the shell transcript and marker state.

## Current Blocker

At staging time, `N-PINK` holds `operator`, `windows-bench-usb`,
`sacrificial-installed-boot`, and `powered-hub-keyboard` for an active attended
run until `2026-05-04T09:45:00Z`. This Clear run must wait for those claims to
release, then re-read the board and claim resources before any phone command.
