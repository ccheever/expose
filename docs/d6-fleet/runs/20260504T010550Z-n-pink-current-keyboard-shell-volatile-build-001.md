# 20260504T010550Z N-PINK Current Keyboard Shell Volatile Build 001

Lane: `N-PINK`
Attention: unattended
Status: passed

## Capsule

- `lane_id`: `N-PINK`
- `attention_class`: unattended
- `device`: no phone access; build/staging only
- `host`: Builder 2 `expose-builder-pixel` via `expose-builder-nothing-primary`, staged to Windows bench
- `artifact`: current-Pink-stock rebuild of the RM69260 foreground keyboard shell-session path with volatile evidence files only
- `label`: `bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-001`
- `builder_output_dir`: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-001`
- `windows_artifact_path`: `C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-001\boot.img`
- `writes`: builder filesystem and Windows probe inbox only; no phone command, no ADB/fastboot, no reboot, no flash
- `phone_payload_writes`: volatile `/tmp/expose-control` files only; no `/metadata` mount and no persistent rootfs write
- `board_claims`: none
- `restore`: none
- `cross_lane_dependency`: follows the photo-positive Pink `060c` display path and the committed DRM+keyboard shell-session tool, but this image still needs its own attended phone run

## Build

The Builder 2 clean checkout was synced to:

```text
repo_commit=e3c976399dcedfbc0c1a045e483454f4c5fb7a30
repo_dirty=no
```

The image was built from the current Pink stock `boot_a` readback:

```text
stock_input_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
stock_input_image_path=/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_boot_a_boot.img
```

Key build settings:

```text
stage0_payload_rc=src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-session-volatile-target.rc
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
stage0_control_seconds=300
stage0_dwell_seconds=260
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d6-kbd-shell-vol-pink
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-pink-current-rm69260-keyboard-shell-volatile-001 panic=30
```

The payload opens the RM69260 DRM foreground screen, then runs the stage0 keyboard shell loop while repainting the visible screen. The operator should type `STATUS`, `MARK PINKD6`, `READMARK`, and `DONE`. The marker is intentionally written only under `/tmp/expose-control`; this candidate tests same-route visible display plus physical keyboard shell semantics without spending the first `metadata`/rootfs destructive-write gate.

## Artifact

```text
output_boot_image_sha256=f164df10c587d9b99fe024bd5ab138c58bac704dd3b40448ec9133368b2eeaf8
output_boot_image_size_bytes=100663296
manifest_sha256=d648223217a1a2f687ff29628b3d694efa6e8494ea0153d184a8234e09b6c450
builtin_initramfs_manifest_sha256=ef913fb7a9c9c1d9a73bad2f3ca153505f332c09a41fd8bc2a333df340f0cd3e
stage0_payload_manifest_sha256=60129124b7906b29e4ad8f934426e00d0d88fa28a1c9258052c36c065c21e307
payload_rc_sha256=0d85cadf742c7d31bc18c12b19e31adfe48dcf42b7abd5e47afabc3981cea123
payload_tool_sha256=937c0b79fdf496bc6eae5df003fbddefc5917779ab24182ebb230ccdc267ca40
replacement_kernel_sha256=c06bd0d3c647469077118d826f718ddc3cbb3757d8c8b28b79d9ec1a635429a1
```

Windows staging check:

```text
exists=True
sha256=f164df10c587d9b99fe024bd5ab138c58bac704dd3b40448ec9133368b2eeaf8
bytes=100663296
path=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-001\boot.img
```

## Next Phone Run

This candidate is ready for an attended installed `boot_a` drill only after a fresh board read and claims for `operator`, `windows-bench-usb`, `sacrificial-installed-boot`, and `powered-hub-keyboard`.

Suggested Windows drill parameters:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\run-nothing-phone-persistent-boot-a-handoff-drill.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-current-keyboard-shell-volatile-001 `
  -ProbeImage C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-001\boot.img `
  -ExpectedProbeSha256 f164df10c587d9b99fe024bd5ab138c58bac704dd3b40448ec9133368b2eeaf8 `
  -ExpectedProbeResult Fastboot `
  -FastbootWaitSeconds 300 `
  -AdbWaitSeconds 240
```

The proof target is D4/D6 convergence prep, not D6 completion. A positive run needs camera evidence that the built-in screen shows the shell session, typed commands appear on-screen, `MARK PINKD6` and `READMARK` succeed on-screen, `DONE` exits, the phone returns to fastboot, and stock `boot_a` restore returns Android. It still does not prove persistent rootfs readback or power-cycle persistence.
