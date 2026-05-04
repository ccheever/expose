# 20260504T012325Z N-PINK D6 Metadata Rootfs Shell Build 001

Lane: `N-PINK`
Attention: unattended
Status: passed-build-only / blocked-for-phone

## Capsule

- `lane_id`: `N-PINK`
- `attention_class`: unattended
- `device`: no phone access; builder-only artifact preparation
- `host`: Builder 2 `expose-builder-pixel` via `expose-builder-nothing-primary`
- `artifact`: current-Pink-stock RM69260 foreground keyboard shell-session image that stages a D6 rootfs under `/expose-metadata/d6`
- `label`: `bootimg-d6-pink-current-rm69260-metadata-rootfs-shell-001`
- `builder_output_dir`: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-metadata-rootfs-shell-001`
- `windows_artifact_path`: not staged; keep the image builder-side until metadata target approval and a fresh destructive-write capsule
- `writes`: builder filesystem only; no phone command, no ADB/fastboot, no reboot, no flash
- `phone_payload_writes`: destructive if run; mounts `/dev/block/by-name/metadata` read-write and writes `/expose-metadata/d6`
- `board_claims`: none
- `restore`: none
- `cross_lane_dependency`: builds on the photo-positive Pink `060c` display path and the staged volatile keyboard shell, but this candidate must not jump ahead of the volatile keyboard proof or the fleet destructive-write gate

## Rootfs Bundle

The host-side D6 rootfs bundle was built on Builder 2 from a clean checkout:

```text
bundle_label=n-pink-d6-metadata-rootfs-001
created_utc=20260504T012320Z
repo_commit=f385e25a3989743ee1cdbf9de2a67512440d470f
repo_dirty=no
bundle_dir=/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T012450Z-n-pink-d6-metadata-rootfs-001
target_dir=/expose-metadata/d6
metadata_budget_bytes=16777216
payload_bytes=2369049
busybox_sha256=78d159f088f53d38f4c6bc0963b2b3afcb666a25dcb60b116414e537c6faa2c9
busybox_size=2368240
manifest_sha256=f2f6e9f42c4cdd1620b14a1c7b80a05cec3d94c462a882afffdab3484ad1d50b
sha256sums_sha256=3ea8b54e1ebdd364d0d861634190706becce4455ec524b3329378cd12e702fbf
tar_sha256=ce9d1cb9cd843421da98e883404cab7a3ff32711cf31e7fd56e653a8a9a142f3
```

The embedded rootfs payload contains:

```text
0755 2368240 bin/busybox
0755 252 init
0644 332 marker.txt
0644 225 evidence/README.txt
```

Only `bin/busybox` and `init` are embedded into this boot image at `/expose-d6-rootfs`; the phone-side payload copies them into `/expose-metadata/d6` before launching the visible keyboard shell.

## Build

The Builder 2 clean checkout was synced to:

```text
repo_commit=f385e25a3989743ee1cdbf9de2a67512440d470f
repo_dirty=no
```

The image was built from the current Pink stock `boot_a` readback:

```text
stock_input_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
stock_input_image_path=/home/ccheever/expose-build/firmware/nothing-4a-pro/windows-readbacks/20260428-0024-fresh-bootchain-readback/ReadBack_COM3_0x43cb8c00_boot_a_boot.img
stock_input_size_bytes=100663296
```

Key build settings:

```text
stage0_payload_rc=src/phase0/nothing-builtin-init/payload/expose-drm-rm69260-foreground-keyboard-shell-d6-metadata-rootfs-target.rc
extra_firmware_source=/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T012450Z-n-pink-d6-metadata-rootfs-001/extra-firmware-list.txt
extra_firmware_source_dir=/home/ccheever/expose-build/firmware/nothing-4a-pro/d6-rootfs-bundles/20260504T012450Z-n-pink-d6-metadata-rootfs-001/payload/d6
extra_firmware_base_dir=/expose-d6-rootfs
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
stage0_module_load_passes=1
stage0_control_seconds=420
stage0_dwell_seconds=380
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d6-metadata-rootfs-pink
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-pink-current-rm69260-metadata-rootfs-shell-001 panic=30
```

The payload mounts `metadata` as F2FS at `/expose-metadata`, copies the rootfs seed files into `/expose-metadata/d6`, starts the DRM-visible keyboard shell, writes the shell transcript and marker files under `/expose-metadata/d6`, then unmounts metadata.

## Artifact

```text
output_boot_image_sha256=49a95459759487d551f9a657d0edc8804ac323f436700f83862e1b92165a4c61
output_boot_image_size_bytes=100663296
manifest_sha256=f06439c471a34bcab302539c2071be08d8813b8d14fc1977788ecfd41770152b
builtin_initramfs_manifest_sha256=fb46275490efe37ac71732a5d1c40993be2ff1e577f2e10a71943e40304950b6
stage0_payload_manifest_sha256=911df551aa0357316bb91d15f8a13298a7a23bc8b6cdda8b3f6480cb887ce75b
payload_rc_sha256=b4f35d23c370eca01cba5fd8005471ca798d4a694c71a87aadfe8a47325fff45
payload_tool_sha256=ba41d300542e4a92d1b0871afc84df34be549d761ef7f1e7c8a4eb656ab3373e
replacement_kernel_sha256=66405ca55d316feff4ee5eb44a898b5f4be3732234e9cf916e3c50ef09ad65f7
```

The extra firmware manifest confirms the rootfs seeds embedded in the initramfs:

```text
initramfs_file 0644 78d159f088f53d38f4c6bc0963b2b3afcb666a25dcb60b116414e537c6faa2c9 /expose-d6-rootfs/bin/busybox
initramfs_file 0644 847aecff50fe9697e350c116352577d48dbd1a1814c4e8431cf90b589121ee9f /expose-d6-rootfs/init
```

## Phone Gate

This candidate is not approved for a phone run yet.

Required before staging or running it on Pink:

- `docs/nothing-rootfs-target-decision.md` has Charlie's sign-off recorded.
- The board claims `metadata-destructive-write`, `operator`, `windows-bench-usb`, `sacrificial-installed-boot`, and `powered-hub-keyboard`.
- A fresh run capsule records the stock baseline, metadata pre-write snapshot, exact target `/dev/block/by-name/metadata`, rollback path, expected failure modes, and post-write verification.
- The stale Windows Pink polling loop is stopped or proven absent before the run.
- The volatile shell candidate in `docs/d6-fleet/runs/20260504T010550Z-n-pink-current-keyboard-shell-volatile-build-001.md` remains the preferred next attended run until visible keyboard input is proven.

If those gates are cleared, the likely Windows drill parameters are:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\cchee\projects\expose\scripts\run-nothing-phone-persistent-boot-a-handoff-drill.ps1 `
  -Serial 003163628001520 `
  -Label n-pink-current-metadata-rootfs-shell-001 `
  -ProbeImage C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-metadata-rootfs-shell-001\boot.img `
  -ExpectedProbeSha256 49a95459759487d551f9a657d0edc8804ac323f436700f83862e1b92165a4c61 `
  -ExpectedProbeResult Fastboot `
  -FastbootWaitSeconds 420 `
  -AdbWaitSeconds 240
```

The operator proof target would be `EXPOSE D6 SHELL` on the built-in screen, typed `STATUS`, `MARK PINKD6`, `READMARK`, and `DONE` visible on-screen, successful stock `boot_a` restore, and later evidence that `/expose-metadata/d6` survives reboot and physical power cycle. Without those later readbacks, this artifact is only a destructive S1/rootfs candidate, not D6 completion.
