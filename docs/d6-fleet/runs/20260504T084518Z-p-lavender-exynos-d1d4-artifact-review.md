# P-LAVENDER Exynos D1/D4 Artifact Review

Time: 2026-05-04T08:45:18Z
Lane: P-LAVENDER
Serial: `5B281JEA315841`
Host: `build-machine`
Result: reviewed host artifact; phone run not started by this review

## Artifact

Run-facing path:
`/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-001/init_boot.img`

SHA-256:
`4604f3513d268c4e45872f0a096693975d872aa396b65aa32bdc2af82545343d`

Stock restore image:
`/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1/unpacked/image/init_boot.img`

Stock restore SHA-256:
`2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea`

## Build Shape

- Wrapper mode: `expose-init-poll-handoff-with-build-prop`
- Stage0 dwell: 12 seconds
- Ramdisk marker: `ro.bootimage.build.id=CP1A.260405.LAVD1D4H001`
- Boot-prop status marker enabled under `ro.bootimage.expose.*`
- Stock `/init` is preserved as `/init.expose-stock`
- Storage and UFS driver diagnostics enabled
- Exynos display driver and supplier/bind diagnostics enabled
- Pre-keyboard status capture enabled
- USB role forcing, USB driver bind, USB gadget control, payload, durable
  evidence, and metadata/rootfs writes are disabled
- Module load list: 73 stock-order dependency-closure entries from the
  Pixel 10a `vendor_kernel_boot` / `vendor_boot_16k` dependency manifests
- Extra ramdisk module: `panel-boe-nt37290.ko`

Module plan:
`/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-001/module-plan`

Module plan hashes:

```text
6f30c1b931366f9641bb92a291c79115ea5aed73accd2ee3dcb9cf928287fa74  depclosure-modules.unsorted
dfb2ecc98a226a8a1519f52816d9cc3c0fda6d5ef1c97a701389f8ac82904a6b  expose-extra-modules.copy
c7590f0b5955b23c08bcd672a2615b9b7be507091827d55bde20880d054d496f  expose-stage0-modules.load
ee80a1443caabd8c197e54988a25c3a75b2522f7d740f7274430006155b36d55  seed-modules.txt
19cfe5f89991766139c98fcc7d721fb4ff86c258726f3f21b133c86c66e333d0  vendor_boot_16k-modules.dep
64c8bf13f1152b04d61083fe380f6c44321bfda2b88392e5f9485cb71cbeeeae  vendor_kernel_boot-modules.dep
69184935381409b80c764749e60b503901935a9929e50662603959867966bee5  vendor_kernel_boot-modules.load.stock
```

## Static Review

Review directory:
`/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-001/review`

Checks:

```text
stock_init_backup_matches=yes
embedded_module_list_matches_plan=yes
extra_panel_module_embedded=yes
ro.bootimage.build.id=CP1A.260405.LAVD1D4H001
ro.bootimage.build.uuid=KnPfoWZUFKQrHODmTNpPO2XMddtsNwd221xKJHg_clc
```

Key hashes:

```text
2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea  stock init_boot.img
4604f3513d268c4e45872f0a096693975d872aa396b65aa32bdc2af82545343d  reviewed probe init_boot.img
4eac6e1bab2b9eb1406df58ecefb6d8ae757756f3b395c2f138021a7225c286e  stock /init
6c0eb20ee99dc0e07e82aed1863da615157ec6ed0db3f6779ab626a4c331faa3  probe /init
4eac6e1bab2b9eb1406df58ecefb6d8ae757756f3b395c2f138021a7225c286e  probe /init.expose-stock
852bda99263b8e0b4e2f521537c881b2e0175cd3cfb292c83893e0a99c94b130  probe build.prop
c7590f0b5955b23c08bcd672a2615b9b7be507091827d55bde20880d054d496f  probe module list
a46abd872239adeaa71bed0f0b9863e75bfd99c24837f786d7d99770c593d777  embedded panel-boe-nt37290.ko
```

AVB review:

- Stock `init_boot.img`: `Algorithm: SHA256_RSA4096`, rollback index
  `1775347200`, partition name `init_boot`
- Probe `init_boot.img`: `Algorithm: NONE`, rollback index `1775347200`,
  partition name `init_boot`

The `Algorithm: NONE` probe shape matches the already-qualified unlocked-device
Lavender wrapper pattern. This artifact is not a D6 proof and does not approve
any Pixel 10a metadata/userdata write.

## Next Run Capsule

The next reversible run may use this artifact only after the board claims
`build-machine-adb-server`, `build-machine-fastboot`,
`build-machine-usb-p-lavender`, and `pixel-destructive-write`.

Run shape:

1. Confirm stock Android ADB on serial `5B281JEA315841`, product `stallion`,
   fingerprint `google/stallion/stallion:16/CP1A.260405.005/15001963:user/release-keys`.
2. Reboot to bootloader, capture the active slot, and flash only the active
   `init_boot` slot with the reviewed image above.
3. Temporarily boot the already-qualified P-LAVENDER source-built common/GKI
   `boot.img` SHA
   `168b03e15c4dc1fdaa71c245a16a1345a38bd1a1dc219b24026f508edd3886d2`.
4. Capture early and late Android evidence for `ro.bootimage.build.id`,
   `ro.bootimage.expose.*`, module counts, display status, USB/input state,
   and stock boot completion.
5. Restore stock `init_boot_b` SHA
   `2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea`
   before leaving the run.
6. Reboot to stock Android and verify `ro.bootimage.build.id` is back to
   `CP1A.260405.005`.

Stop conditions:

- wrong serial or product;
- board claim or filesystem-lock mismatch;
- artifact hash mismatch;
- active slot cannot be captured;
- fastboot flash failure;
- Android does not return after the temporary boot;
- stock `init_boot` restore cannot be verified.

Expected value:

- prove whether the Pixel 10a Exynos module/display status wrapper survives on
  the physical unit;
- capture retained Android-side boot-prop markers if stage0 writes them before
  handoff;
- decide whether Lavender can justify a later powered-hub or no-handoff D4/D6
  candidate.
