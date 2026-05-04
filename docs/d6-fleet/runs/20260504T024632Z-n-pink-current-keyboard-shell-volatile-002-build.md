# 20260504T024632Z N-PINK Current Keyboard Shell Volatile 002 Build

Lane: `N-PINK`
Attention: unattended
Status: passed

## Capsule

- `lane_id`: `N-PINK`
- `attention_class`: unattended
- `device`: no phone access; build/staging only
- `host`: Builder 2 `expose-builder-pixel` via `expose-builder-nothing-primary`, staged to Windows bench
- `artifact`: current-Pink-stock rebuild of the RM69260 foreground keyboard shell-session path with the current D6-labeled shell title
- `label`: `bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-002`
- `builder_output_dir`: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-002`
- `windows_artifact_path`: `C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-002\boot.img`
- `writes`: builder filesystem, local copy buffer, and Windows probe inbox only; no phone command, no ADB/fastboot, no reboot, no flash
- `phone_payload_writes`: volatile `/tmp/expose-control` files only; no `/metadata` mount and no persistent rootfs write
- `board_claims`: none
- `restore`: none
- `cross_lane_dependency`: follows the photo-positive Pink `060c` display path and supersedes the staged `-001` volatile shell for the next attended run because current source labels the visible shell as `EXPOSE D6 SHELL` / `EXPOSE D6 OK`

## Build

Builder 2 used an isolated clean checkout so its shared dirty checkout was not modified:

```text
repo_commit=0ab8ba32600bd05ff68fe13e4bdaabaeebb5f97f
repo_dirty=no
repo_path=/home/ccheever/projects/expose-clean-npink-volatile-0ab8ba3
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
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d6-kbdsh-v2-pink
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-pink-current-rm69260-keyboard-shell-volatile-002 panic=30
```

The only intended improvement over `-001` is operator-facing clarity: the current source draws `EXPOSE D6 SHELL` and `EXPOSE D6 OK` for labels containing `d6`. The payload command contract remains the same: the operator types `STATUS`, `MARK PINKD6`, `READMARK`, and `DONE`; the marker is intentionally volatile under `/tmp/expose-control`.

## Artifact

```text
output_boot_image_sha256=6fd0b26d103a532f19b0439a6b3420c055e4866bde4f1545d1a22b8cafccb18f
output_boot_image_size_bytes=100663296
manifest_sha256=80f18a8da1616e428b91b252cfa705b07f974c85b103bb50d2cc1999b5a11895
builtin_initramfs_manifest_sha256=fe56a8a8ad5fca18055adcc02dbaf3a130308274b5dc4deaf5a0b9357b4a8a37
stage0_payload_manifest_sha256=6f373d51dbf49c4d4a8b3431637515475ad914e22a557be5b9dabd1a871b1b70
payload_rc_sha256=0d85cadf742c7d31bc18c12b19e31adfe48dcf42b7abd5e47afabc3981cea123
payload_tool_sha256=b3310456e79bef0220446966cebc6badc0a7936bbfefa2c2e58bdf5c1ccdab49
replacement_kernel_sha256=483affcfee5846a9e990e51c19c217a7ad3c2e7d42b5577db14e55789a269168
```

Windows staging check:

```text
exists=True
sha256=6fd0b26d103a532f19b0439a6b3420c055e4866bde4f1545d1a22b8cafccb18f
bytes=100663296
path=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-002\boot.img
```

## Next Phone Run

This candidate is now the preferred N-PINK attended volatile shell run. Use the existing run capsule after updating its artifact fields to `-002`.

Suggested Windows drill parameters:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\run-nothing-phone-persistent-boot-a-handoff-drill.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-current-keyboard-shell-volatile-002 `
  -ProbeImage C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-002\boot.img `
  -ExpectedProbeSha256 6fd0b26d103a532f19b0439a6b3420c055e4866bde4f1545d1a22b8cafccb18f `
  -ExpectedProbeResult Fastboot `
  -FastbootWaitSeconds 300 `
  -AdbWaitSeconds 240
```

This still cannot complete D6 by itself. A positive run proves visible keyboard-shell input only; persistent rootfs readback, reboot/power-cycle persistence, and non-operator reproduction remain blocked.
