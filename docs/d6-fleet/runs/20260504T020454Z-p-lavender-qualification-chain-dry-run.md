# 20260504T020454Z P-LAVENDER Qualification Chain Dry Run

Lane: `P-LAVENDER`
Attention: unattended
Status: dry-run blocked; USB-only target
Classification: guarded runner / transport check

## Purpose

Stage the Lavender-specific recapture and qualification chain wrappers, then
run the chain without `--execute` from a clean `build-machine` worktree. The
dry run must verify artifact hashes and stop before any stock capture, reboot,
fastboot flash, or probe boot while Lavender remains post-restore MTP-only.

## Command

Clean worktree used on `build-machine`:
`/home/ccheever/expose-build/tmp/p-lavender-runner-20260504T0204Z`

```sh
./scripts/run-p-lavender-postrestore-qualification-chain.sh
```

## Result

Dry run passed the host-side artifact hash gates:

```text
probe_boot_image_result=pass
probe_boot_image_sha256=168b03e15c4dc1fdaa71c245a16a1345a38bd1a1dc219b24026f508edd3886d2
probe_init_boot_image_result=pass
probe_init_boot_image_sha256=71def6cff76f862913aa66ca51843c72b1344dacf8e5b2feff14b9f606ef3b07
stock_init_boot_image_result=pass
stock_init_boot_image_sha256=2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea
```

The recapture helper then stopped before any phone action:

```text
recapture_result=DRY_RUN_USB_ONLY
recapture_adb_state=absent
recapture_fastboot_present=no
recapture_usb_present=yes
recapture_usb_sysfs_first_line=path=4-2 vendor=18d1 product_id=4ee1 serial=5B281JEA315841 manufacturer=Google product_name=Pixel 10a
result=DRY_RUN_BLOCKED_USB_ONLY
```

Evidence:
`/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-qualification-chain-runs/20260504T020454Z`

Recapture snapshot:
`/home/ccheever/expose-build/firmware/pixel-10a/post-restore-recapture-runs/20260504T020455Z`

## Next

Enable and authorize USB debugging on Lavender, or place the phone in
bootloader with Power + Volume Down. Until one of those transports is available,
the execute chain must remain blocked.
