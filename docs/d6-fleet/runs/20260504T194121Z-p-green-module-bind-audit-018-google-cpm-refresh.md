# P-GREEN Module/Bind Audit 018 Google CPM Refresh

Time: 2026-05-04T19:41:21Z
Lane: P-GREEN
Attention: host-only build
Classification: corrected read-only `init_boot` artifact, no phone command

## Summary

Source review found that the 018 module list was incomplete. Stock Android
evidence exposes `gcpm` under `devices/platform/google,cpm`, and the device
tree links the charger and MAX77759 TCPC power-supply names through
`google,cpm`. The original `pixel-10-pro-xl-stage0-google-charger-gcpm` list
loaded `google-charger.ko` but did not load `google-cpm.ko`, so the prior
`gcpm_present=no` result cannot close the GCPM path.

This refresh adds `google-cpm.ko`, rebuilds the existing 018 read-only
`init_boot` artifact in place, updates the guarded runner's expected artifact
hashes, and reruns a no-device dry-run gate. No P-GREEN `adb`, `fastboot`,
flash, boot, restore, hub, or phone command was run.

## Artifact

Module list:
`scripts/pixel-10-pro-xl-stage0-google-charger-gcpm.modules.load`

Module-list sha256:
`267e33cd3b332cd912b86c6993b30a17fe37f4895268b452e8449cd632e97cc9`

Build output:
`/home/ccheever/expose-build/images/p-green-module-bind-audit-018-readonly/init_boot.img`

Artifact hashes:

```text
45fb85ce18312f71698f6ed270f80d42f49da08575038f0cd05a530366ee10a4  init_boot.img
80446c4e4e3513c01b16c97e990f360740d0a2315c60bff6c938618b06792390  build.log
6e7f47467ad6ff04d491fbefbc19428def9275a6f6c88d8d462809b6343a9553  work/root/init
01ad8c850f97b12d44b9a47d5b570631398a130a5725b5f95e7c7e502d9716eb  work/root/init.expose-stock
cbf2d4cb0819eaae93f571d78179e31103635e37cca2e856e3ca50434c5d5fa3  work/root/expose-tool
adbf9aee168de9ab404e7f1375c597f2daf0cde62cffa3d77a362566f4584e11  work/root/expose-rc
267e33cd3b332cd912b86c6993b30a17fe37f4895268b452e8449cd632e97cc9  work/root/expose-modules.load
1113b0e3f8a65fc31065ceae0d9a716feb03d4e38456f6fd4dc7de0a0ce5e476  work/verify-info.txt
c837c6e07bc4c587f1f7e70ce8296623cfed2bdbed06f278d929910c372b6bf7  work/stock-init-boot-avb-info.txt
```

`SHA256SUMS` sha256:
`f26d2c6ad96bcc7ee7ec0c2195e2395ab17b7b2b7c69dc370ac0b29be02c2b42`

Build verification:

```text
boot magic: ANDROID!
ramdisk size: 4240524
os version: 16.0.0
os patch level: 2026-04
boot image header version: 4
```

## Dry Run

Dry-run summary:
`/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs/20260504T194229Z/summary.txt`

Gate result:

```text
qualification_result=PASS_QUALIFICATION_SMOKE
probe_init_boot_expected_sha256=45fb85ce18312f71698f6ed270f80d42f49da08575038f0cd05a530366ee10a4
probe_init_boot_actual_sha256=45fb85ce18312f71698f6ed270f80d42f49da08575038f0cd05a530366ee10a4
probe_init_boot_status=pass
artifact_sha256s_expected_sha256=f26d2c6ad96bcc7ee7ec0c2195e2395ab17b7b2b7c69dc370ac0b29be02c2b42
artifact_sha256s_actual_sha256=f26d2c6ad96bcc7ee7ec0c2195e2395ab17b7b2b7c69dc370ac0b29be02c2b42
artifact_sha256s_status=pass
gate_gap_count=0
result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
```

The dry-run read the build-machine board copy, which still had N-PINK's earlier
operator and powered-hub rows. That board state blocks execution until the live
fleet board is synchronized and fresh P-GREEN claims and filesystem locks are
present.

## Next

The useful next P-GREEN phone run is the corrected 018 audit, not a repeat of
the old image. It should run only after fresh claims for `operator`,
`powered-hub-keyboard`, `build-machine-adb-server`, `build-machine-fastboot`,
`build-machine-usb-p-green`, and `pixel-destructive-write`, plus matching
build-machine filesystem locks.

Proof signal: `google-cpm.ko` creates `gcpm` and makes the charger/TCPCI power
chain coherent enough to change the prior no-downstream/no-HID split.

Disproof signal: `google-cpm.ko` loads and `gcpm` appears, but downstream USB,
HID/input, and real runtime `usb_comm=true` are still absent.
