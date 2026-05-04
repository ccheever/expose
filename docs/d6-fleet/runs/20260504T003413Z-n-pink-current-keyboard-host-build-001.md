# 20260504T003413Z N-PINK Current Keyboard Host Build 001

Lane: `N-PINK`
Attention: unattended
Status: passed

## Capsule

- `lane_id`: `N-PINK`
- `attention_class`: unattended
- `device`: no phone access; build/staging only
- `host`: Builder 2 `expose-builder-pixel` via `expose-builder-nothing-primary`, staged to Windows bench
- `artifact`: current-Pink-stock rebuild of the RM69260 foreground keyboard-host installed-mode shape
- `label`: `bootimg-d6-pink-current-rm69260-keyboard-host-001`
- `builder_output_dir`: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-host-001`
- `windows_artifact_path`: `C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-host-001\boot.img`
- `writes`: builder filesystem and Windows probe inbox only; no phone command, no ADB/fastboot, no reboot, no flash
- `board_claims`: none
- `restore`: none
- `cross_lane_dependency`: follows the photo-positive `060c` display shape on Pink, but this build is a new input that still needs its own attended phone run

## Build

The Builder 2 clean checkout was synced from local `main` before the build:

```text
repo_commit=cfc350722c80324c2e7e45b897766c0508f388df
repo_dirty=no
```

The image was built from the current Pink stock `boot_a` readback:

```text
stock_input_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
stock_input_image_path=/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_boot_a_boot.img
```

Key build settings:

```text
stage0_payload_rc=src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-host-target.rc
native_init_stage0_poll_no_handoff=1
native_init_stage0_exit_bootloader=1
native_init_stage0_durable_evidence=1
native_init_stage0_pmsg_evidence=1
native_init_stage0_explicit_dev=1
native_init_stage0_load_vendor_modules=1
native_init_stage0_storage_probe=1
native_init_stage0_control_plane=1
native_init_stage0_pre_keyboard_status=1
native_init_stage0_payload=1
native_init_stage0_usb_control=0
native_init_stage0_usb_control_bind=0
native_init_stage0_usb_gadget_hid=0
native_init_stage0_usb_role_force=0
stage0_module_load_passes=1
stage0_control_seconds=240
stage0_dwell_seconds=180
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d4-kbd-host-pink-current
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-pink-current-rm69260-keyboard-host-001 panic=30
```

The payload commits the RM69260 foreground DRM target, then writes the observed USB role switches to `host` and samples USB, HID, input, Type-C, DWC3, xHCI, and DRM state. It deliberately leaves expose-init USB gadget/control/role-force disabled so the payload role writes are not overwritten by a periodic device-mode control loop.

## Artifact

```text
output_boot_image_sha256=2ac80bfce668446df8e3c60dd466a43bd833772ce7dcf7b77de1527a4877ba26
output_boot_image_size_bytes=100663296
manifest_sha256=ce96593a715e51ad89aacac55edfc036f961448498d154a315fde2c6acb8faf1
builtin_initramfs_manifest_sha256=2e263580d84ac0f81dbaebb7dfee1ae0b340b4d4952c95b65ce1ad616446d3d0
stage0_payload_manifest_sha256=547815d702ae799e3f14b8f6511897644d7f763345b8bf176ce5870f886cca93
replacement_kernel_sha256=ff39229f36cc35d460d12c0f30841d582615932968b222811906e323f6328a8c
```

Windows staging check:

```text
exists=True
sha256=2ac80bfce668446df8e3c60dd466a43bd833772ce7dcf7b77de1527a4877ba26
bytes=100663296
path=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-host-001\boot.img
```

## Next Phone Run

This candidate is ready for an attended installed `boot_a` drill only after a fresh board read and claims for `operator`, `windows-bench-usb`, `sacrificial-installed-boot`, and, if using a hub-from-start topology, `powered-hub-keyboard`.

Suggested Windows drill parameters:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\run-nothing-phone-persistent-boot-a-handoff-drill.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-current-keyboard-host-001 `
  -ProbeImage C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-host-001\boot.img `
  -ExpectedProbeSha256 2ac80bfce668446df8e3c60dd466a43bd833772ce7dcf7b77de1527a4877ba26 `
  -ExpectedProbeResult Fastboot `
  -FastbootWaitSeconds 240 `
  -AdbWaitSeconds 240
```

The attended proof target is keyboard/display convergence, not D6: camera evidence should record whether the built-in Expose display remains visible after the USB role change, whether keyboard LEDs or input-device evidence appears, and whether the phone exits to fastboot and restores stock `boot_a` cleanly. This image has no interactive shell loop and no persistent rootfs write/readback, so it cannot complete D6 by itself.
