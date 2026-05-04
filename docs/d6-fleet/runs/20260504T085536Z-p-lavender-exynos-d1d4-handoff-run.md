# P-LAVENDER Exynos D1/D4 Handoff Run

Time: 2026-05-04T08:55:36Z
Lane: P-LAVENDER
Serial: `5B281JEA315841`
Host: `build-machine`
Result: partial diagnostic; stock `init_boot_b` restored; not D6

## Inputs

Reviewed run capsule:
`docs/d6-fleet/runs/20260504T084518Z-p-lavender-exynos-d1d4-artifact-review.md`

Run directory:
`/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T084959Z`

Probe `init_boot.img`:
`/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-001/init_boot.img`

Probe `init_boot.img` SHA-256:
`4604f3513d268c4e45872f0a096693975d872aa396b65aa32bdc2af82545343d`

Temporary `boot.img`:
`/home/ccheever/expose-build/firmware/pixel-10a/probe-images/p-lavender-common-gki-builtin-initramfs-poll-handoff-001/boot.img`

Temporary `boot.img` SHA-256:
`168b03e15c4dc1fdaa71c245a16a1345a38bd1a1dc219b24026f508edd3886d2`

Stock restore `init_boot.img` SHA-256:
`2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea`

Board claims used:
`build-machine-adb-server`, `build-machine-fastboot`,
`build-machine-usb-p-lavender`, and `pixel-destructive-write`.

No `metadata-destructive-write` claim was used. No metadata/userdata/rootfs
write was attempted.

## Run Summary

The runner flashed active-slot `init_boot_b`, temporarily booted the qualified
common/GKI boot image, and captured early ADB evidence. It then timed out
waiting for `sys.boot_completed=1` and exited with `runner_exit_code=1`.

The runner's automatic trap could not restore at the instant it exited because
the phone was between ADB and fastboot. The phone then appeared in fastboot and
stock `init_boot_b` was manually restored with serial-pinned fastboot.

Manual restore log:
`/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T084959Z/manual-stock-init-boot-restore.log`

Post-restore ADB log:
`/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T084959Z/post-manual-restore-adb.log`

Post-restore state:

```text
post_manual_restore_adb_state=device
post_manual_restore_boot_completed=1
post_manual_restore_product=stallion
post_manual_restore_fingerprint=google/stallion/stallion:16/CP1A.260405.005/15001963:user/release-keys
post_manual_restore_build_id=CP1A.260405.005
post_manual_restore_slot=_b
```

## Evidence

Early probe evidence:
`/home/ccheever/expose-build/firmware/pixel-10a/probe-evidence/20260504T085129Z`

Important positive facts:

- ADB reached `device` on the correct serial during the probe.
- `ro.bootimage.build.id=CP1A.260405.LAVD1D4H001`, proving the reviewed
  `init_boot` wrapper was active.
- `ro.bootimage.expose.stage0=1`, proving the stage0 marker write happened.
- `ro.bootimage.expose.mode=poll_handoff`.
- `ro.bootimage.expose.poll=12`.
- `ro.bootimage.expose.modreq=73`.
- `ro.bootimage.expose.modload=48`.
- `ro.bootimage.expose.modexist=265`.
- `ro.bootimage.expose.modfail=52`.
- `ro.bootimage.expose.dispdiag=1`.
- `ro.bootimage.expose.dispdrv=1`.
- `ro.bootimage.expose.prekbd=1`.
- `ro.bootimage.expose.prekbddrm=1`.
- Stock Android recovered after manual restore.

Important negative facts:

- `sys.boot_completed` stayed blank during the probe.
- `ro.bootimage.expose.dispcard0=0`.
- `ro.bootimage.expose.disppanel=0`.
- `ro.bootimage.expose.dispsub=0`.
- `ro.bootimage.expose.dispdefsample=11100000.phy_platform:_wait_for_supplier_max77759tcpc_25`.
- `ro.bootimage.expose.prekbdfb0s=0`.
- `ro.bootimage.expose.prekbdgfx=-1`.
- `ro.bootimage.expose.prekbdrole=-1`.
- `ro.bootimage.expose.prekbdudc=-1`.
- `ro.bootimage.expose.prekbdusbbound=-1`.
- Module failures included `gsa:2`, `exynos_tty:2`, `samsung_dma_heap:2`,
  `usb_psy:2`, `tcpci_max77759:2`, `bc_max77759:2`,
  `max777x9_contaminant:2`, and `max77759_contaminant:2`.

The display diagnostic points at a pre-display supplier/dependency problem
rather than a card0/display-node success. The most useful next host-side work
is to reduce the artifact from a broad 73-module dependency closure into a
safer dependency-ordered diagnostic that avoids the module-load failures and
specifically explains the `max77759tcpc` supplier wait.

## D6 Audit

Post-run audit remains incomplete:

```text
pass_count=6
gap_count=25
audit_result=FAIL_D6_INCOMPLETE
```

This run does not prove no-handoff display text, physical keyboard input, a
shell loop, metadata rootfs write/readback, reboot/power-cycle persistence, or
non-operator reproduction. It also does not approve any Pixel 10a storage write.
