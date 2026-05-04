# 20260504T040318Z N-PINK Current Keyboard Shell Volatile SGM 003 Build

Lane: `N-PINK`
Attention: unattended
Status: passed

## Capsule

- `lane_id`: `N-PINK`
- `attention_class`: unattended
- `device`: no phone access; build/staging only
- `host`: Builder 2 `expose-builder-pixel` via `expose-builder-nothing-primary`, staged to Windows bench
- `artifact`: current-Pink-stock RM69260 foreground keyboard shell-session path, SGM-primed with the photo-positive module/brightness shape
- `label`: `bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-003`
- `builder_output_dir`: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-003`
- `windows_artifact_path`: `C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-003\boot.img`
- `writes`: builder filesystem, local compressed transfer buffer, and Windows probe inbox only; no phone command, no ADB/fastboot, no reboot, no flash
- `phone_payload_writes`: volatile `/tmp/expose-control` files only; no `/metadata` mount and no persistent rootfs write

## Result

Passed. Builder 2 produced a clean source-kernel `boot.img` from the current Pink stock `boot_a` readback, and the image was staged to the Windows probe inbox. The transfer used a temporary compressed tarball to avoid sending the padded boot image raw; the expanded Windows `boot.img` hash matches the builder artifact.

Key artifact facts:

```text
repo_commit=0b5393d03512a9d9d50736ef49710622d6d93d04
repo_dirty=no
stock_input_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
output_boot_image_sha256=5ac7c539ab1c1bb5f147db00531d20a5a6430a1adf89f18d53e4f61ceccd1de8
manifest_sha256=3ea3aa152ddb97bc20a1d8267b5cf18c9a5966196115a9abb83bfd865fddee93
builtin_initramfs_manifest_sha256=2cf964ed2b929186e427805e21e978531dab49219f0f1997779571b8395930c9
stage0_payload_manifest_sha256=91caf90755d1ab3ab05c1b11b1a24bcb9d468deed87246b01e45a94ff75e6956
payload_rc_sha256=81bd6cc83f655864d206fc6403429165d005a1e1d96f3dbcf61cb1afae4e3aa8
payload_tool_sha256=aa0ca863af3d3bb0f927f7f4d409128bea5630e0c8eb2d77f6ada697686b79d5
vendor_module_load_expanded_sha256=b4dd8b86631d66d257e55393ef40c9098af64642219c3ed8c9410ec12a4fe82e
vendor_module_manifest_sha256=d3d5ca41bd2b67cd756251337989628365391c9ea3b8f464a2243b78fca2eeba
replacement_kernel_sha256=9c1410e3211fe4abfa51f46385189d53be8dbb8777b4856dc33ab74f9778fd57
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d6-kbdsgm-pink
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-pink-current-rm69260-keyboard-shell-volatile-sgm-003 panic=30
```

Windows staging check:

```text
tgz_bytes=19547258
tgz_sha256=bce3fc876f71ee2619979bfc692a768febc9c2d18db9e28a11006063c45af145
bytes=100663296
sha256=5ac7c539ab1c1bb5f147db00531d20a5a6430a1adf89f18d53e4f61ceccd1de8
path=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-003\boot.img
```

## Build Shape

The payload combines the D6 keyboard shell path with the SGM/display setup from the Pink photo-positive `060c` line:

```text
stage0_payload_rc=src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-session-volatile-sgm-target.rc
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
stage0_module_load_passes=1
stage0_control_seconds=300
stage0_dwell_seconds=260
```

The expanded module load list keeps the SGM helper immediately before the RM69260 `msm_drm` selector:

```text
sgm38120-regulator.ko
pinctrl-spmi-gpio.ko
expose_sgm_force_regulators.ko rails=SGM_L4M:SGM_L7M:SGM_L2M:SGM_L3M:SGM_L1M retry_count=50 retry_ms=200 set_voltage=0
...
msm_drm.ko dsi_display0=qcom,mdss_dsi_rm69260_120hz_fhd_plus_dsc_vid_boe:
```

## Next Phone Run

This supersedes `bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-002` as the preferred attended volatile shell run. The positive target is the later `EXPOSE D6 SHELL` screen with visible `STATUS`, `MARK PINKD6`, `READMARK`, and `DONE` input. If the primer or any other earlier screen shows only `EXPOSE D3 DRM`, treat that as display evidence and a wrong-banner result for the D6 keyboard-shell path.

Suggested Windows drill parameters:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\run-nothing-phone-persistent-boot-a-handoff-drill.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-current-keyboard-shell-volatile-sgm-003 `
  -ProbeImage C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-keyboard-shell-volatile-sgm-003\boot.img `
  -ExpectedProbeSha256 5ac7c539ab1c1bb5f147db00531d20a5a6430a1adf89f18d53e4f61ceccd1de8 `
  -ExpectedProbeResult Fastboot `
  -FastbootWaitSeconds 300 `
  -AdbWaitSeconds 240
```

This still cannot complete D6 by itself. A positive run proves visible keyboard-shell input only; persistent rootfs readback, reboot/power-cycle persistence, and non-operator reproduction remain blocked.
