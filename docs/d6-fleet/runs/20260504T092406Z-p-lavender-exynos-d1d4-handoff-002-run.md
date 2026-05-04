# P-LAVENDER Exynos D1/D4 Handoff 002 Run

Time: 2026-05-04T09:24:06Z
Lane: P-LAVENDER
Serial: `5B281JEA315841`
Host: `build-machine`
Result: failed before USB/ADB evidence; stock restored

## Inputs

- Reviewed artifact:
  `docs/d6-fleet/runs/20260504T091055Z-p-lavender-exynos-d1d4-refined-artifact-review.md`
- Probe `init_boot.img`:
  `/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-002/init_boot.img`
- Probe `init_boot.img` SHA-256:
  `0a5e0dad1f04b48b518282feb852c5770cde059f97170b900faa2d0e089d7506`
- Temporary common/GKI `boot.img` SHA-256:
  `168b03e15c4dc1fdaa71c245a16a1345a38bd1a1dc219b24026f508edd3886d2`
- Stock restore `init_boot.img` SHA-256:
  `2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea`
- Run directory:
  `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T091550Z`

## Outcome

The runner confirmed stock Android ADB, product `stallion`, active slot `b`,
flashed `init_boot_b`, and temporarily booted the common/GKI `boot.img`.
After the temporary boot, Lavender disappeared from ADB, fastboot, and USB
sysfs enumeration. No early probe evidence directory was captured, so no
`ro.bootimage.expose.*` markers exist for this run.

The hung runner was stopped manually, then the operator put Lavender back into
bootloader. Serial-pinned fastboot reported product `stallion`, current slot
`b`, flashed stock `init_boot_b`, and rebooted. Stock Android returned.

Post-restore evidence:

```text
post_manual_restore_adb_state=device
post_manual_restore_boot_completed=1
post_manual_restore_product=stallion
post_manual_restore_fingerprint=google/stallion/stallion:16/CP1A.260405.005/15001963:user/release-keys
post_manual_restore_build_id=CP1A.260405.005
post_manual_restore_slot=_b
stock_init_boot_sha256=2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea
```

The manual restore transcript has a harmless shell quoting error on its printed
`stock_init_boot_sha256` line, but the later post-restore log records the
correct hash and stock Android state.

## Review Summary

Run summary:
`/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T091550Z/review-summary-002.txt`

```text
result=FAIL_NO_USB_ENUM_AFTER_TEMPBOOT_STOCK_RESTORED
runner_exit_code=143
runner_stopped_manually=yes
probe_evidence=none
probe_build_id=not_captured
probe_stage0=not_captured
probe_boot_completed=not_captured
preflight_adb_state=device
active_slot=b
init_boot_partition=init_boot_b
probe_init_boot_sha256=0a5e0dad1f04b48b518282feb852c5770cde059f97170b900faa2d0e089d7506
stock_restore=manual_fastboot
post_restore_adb_state=device
post_restore_boot_completed=1
post_restore_build_id=CP1A.260405.005
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_gap_count=25
```

## Interpretation

`handoff-002` did not improve on `handoff-001`. It is worse diagnostically:
the phone disappeared before ADB evidence, so the narrowed 27-entry module plan
cannot be compared through runtime markers. The useful fact is negative and
recovery-related: the refined artifact is still reversible, but it can strand
the phone off USB until a physical bootloader recovery.

Do not repeat this artifact unchanged. The next P-LAVENDER work should be
host-side artifact analysis only: explain why the first refined retry lost USB
before evidence, then choose either a safer no-module/marker-only discriminator
or a boot image/init_boot pair that can retain evidence without requiring
manual bootloader recovery.

## D6 Audit

The D6 completion audit with the reviewed P-LAVENDER rootfs bundle still fails:

```text
pass_count=6
gap_count=25
audit_result=FAIL_D6_INCOMPLETE
```

No D6 display, keyboard, shell, metadata-rootfs write/readback, persistence, or
non-operator reproduction gate closed.
