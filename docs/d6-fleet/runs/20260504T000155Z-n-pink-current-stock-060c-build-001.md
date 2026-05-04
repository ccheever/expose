# 20260504T000155Z N-PINK Current-Stock 060c Build 001

Lane: `N-PINK`
Attention: unattended
Status: passed

## Capsule

- `lane_id`: `N-PINK`
- `attention_class`: unattended
- `device`: no phone access; build/staging only
- `host`: Builder 2 `expose-builder-pixel` via `expose-builder-nothing-primary`, staged to Windows bench
- `artifact`: current-Pink-stock rebuild of the SGM-force `060c` installed-mode shape
- `label`: `bootimg-d6-pink-current-rm69260-sgm-force-hid-060c`
- `builder_output_dir`: `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-pink-current-rm69260-sgm-force-hid-060c`
- `windows_artifact_path`: `C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-sgm-force-hid-060c\boot.img`
- `writes`: builder filesystem and Windows probe inbox only; no phone command, no ADB/fastboot, no reboot, no flash
- `board_claims`: none
- `restore`: none

## Result

Passed. The image was built from a separate clean checkout on Builder 2 and staged into the Windows probe inbox.

Key artifact facts:

```text
repo_commit=12e24089b6e1804e3fe998edcd6e61613da4f43a
repo_dirty=no
stock_input_sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87
output_boot_image_sha256=bd334a2490a62f076d9f745bc4b39faff9a7544de5b739ab59ccff338cb9102e
manifest_sha256=c3b51e2d5444538b44bfd8e95d0140e00d2594d529c809a560ca1a0a6b290f43
builtin_initramfs_manifest_sha256=7187c232e21149769ada42e37051fcb26a89303d807051cc52da747277804746
stage0_payload_manifest_sha256=7bd7cccba169219c5ac43a2d032ed02d05069e892538fe10d2c48306215b33be
replacement_kernel_sha256=8e338e50623e1e53b8762befca2863469fcbf4e8fc5bc980d8b2d721b8dd3a11
replacement_kernel_marker=KBUILD_BUILD_HOST=expose-d6-pink-sgm060c
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=d6-pink-current-rm69260-sgm-force-hid-060c panic=30
```

The rebuilt image preserves the same installed-mode shape as the historical `060c` run: no-handoff stage0, bootloader exit, durable/pmsg evidence, HID control bind, USB role force/driver diagnostics, pre-keyboard status, the SGM-force RM69260 payload, and the same `expose_sgm_force_regulators.ko` load entry.

Windows staging check, re-verified from the Windows bench filesystem at 2026-05-04T00:05:42Z:

```text
exists=True
sha256=bd334a2490a62f076d9f745bc4b39faff9a7544de5b739ab59ccff338cb9102e
path=C:\Users\cchee\projects\expose\roms-etc\nothing-probe-inbox\bootimg-d6-pink-current-rm69260-sgm-force-hid-060c\boot.img
```

Builder artifact check:

```text
boot.img sha256=bd334a2490a62f076d9f745bc4b39faff9a7544de5b739ab59ccff338cb9102e
manifest.txt sha256=c3b51e2d5444538b44bfd8e95d0140e00d2594d529c809a560ca1a0a6b290f43
```

## Interpretation

This does not replace the queued historical `060c` repeat, because the historical image is the one tied to the prior transient Pink-visible rainbow observation. It does remove the stock-input mismatch for an alternate attended run: the rebuilt image uses Pink's current restored `boot_a` readback hash `ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87` and has clean repo provenance.

Recommended attended order:

1. Run `n-pink-sgm-force-060c-repeat-camera` with the historical `060c` image first if the goal is to reproduce the prior physical rainbow clue exactly.
2. If the historical repeat is negative or ambiguous but recovery is clean, schedule a separate attended current-stock repeat using this rebuilt image and the same operator/camera proof requirements.
