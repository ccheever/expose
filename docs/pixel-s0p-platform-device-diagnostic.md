# Pixel S0.P Platform-Device Diagnostic

Read-only S0.P diagnostic for Pixel 10 Pro XL (`mustang`) on the Linux build machine. This records the LLP 0120 gate that checks whether Tensor UFS is present as a platform device, whether a UFS driver is registered/bound, and whether the early-kernel deferred-probe path names a concrete blocker.

## Run

- Host: `build-machine`
- Device: Pixel 10 Pro XL, serial `58160DLCQ001ZL`, product `mustang`
- Runner: `scripts/run-pixel-10-pro-xl-common-gki-init-boot-wrapper-probe.sh`
- Mode: `WRAPPER_MODE=expose-init-poll-handoff-with-build-prop`
- Stage0 window: 8 seconds, handoff to stock `/init` after diagnostic
- Probe boot image: `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-images/pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002/boot.img`
- Probe boot SHA-256: `38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3`
- Probe `init_boot` SHA-256: `6a45c2f390d962c18f6ce8b8399d715e23987ece0f03174f809aa12fde5a8b68`
- Stock `init_boot` SHA-256: `65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7`
- Summary: `/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T043516Z.summary.txt`
- Evidence: `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/20260429T043626Z` and `.../20260429T043635Z`

The runner flashed active-slot `init_boot_b`, transiently booted the source common/GKI `boot.img`, captured early/late Android evidence after handoff, restored stock `init_boot_b`, and verified `sys.boot_completed=1` with stock `ro.bootimage.build.id=CP1A.260405.005`.

## Result

The minimal UFS dependency list still loads cleanly:

```text
ro.bootimage.expose.modreq=10
ro.bootimage.expose.modload=9
ro.bootimage.expose.modexist=1
ro.bootimage.expose.modfail=0
ro.bootimage.expose.realblk=0
ro.bootimage.expose.virtblk=32
```

The platform-device/driver-bind diagnostic produced a named blocker:

```text
ro.bootimage.expose.ufsdiag=1
ro.bootimage.expose.ufsdev=1
ro.bootimage.expose.ufsreg=1
ro.bootimage.expose.ufsbound=0
ro.bootimage.expose.ufsdriver=-
ro.bootimage.expose.ufsdefdev=1
ro.bootimage.expose.ufsdefufs=1
ro.bootimage.expose.ufsdefsample=3c400000.ufs_platform:_wait_for_supplier__da9188mfd_da9188-regulator_regulators_da9189_buck_13s
```

Interpretation:

- `/sys/bus/platform/devices/3c400000.ufs` exists before stock first-stage init.
- At least one UFS platform driver is registered, but `3c400000.ufs` is not bound to a driver during the stage0 window.
- `devices_deferred` names the UFS device and points at the missing supplier `da9189_buck_13s` under `da9188mfd` / `da9188-regulator`.
- No real block parent appears before handoff: `realblk=0`, `byname=0`.

## Decision

Pixel is **not parked on S0.P yet**, because the diagnostic exposed a concrete next trigger. The only approved follow-up is bounded work on the DA9188/DA9189 regulator supplier path needed by `3c400000.ufs`.

Do not start Pixel writable-rootfs work. Do not broaden Pixel D6 work beyond this storage trigger unless the regulator-supplier probe makes real block storage appear, or Nothing hard-walls and LLP 0120 is deliberately revised.

## Follow-Up: UFS Supplier Closure

The bounded follow-up stayed on the named `3c400000.ufs` deferred-supplier
chain. Each run used the same transient Pixel lane: flash probe `init_boot_b`,
`fastboot boot` the source-built common/GKI `boot.img`, capture early/late
evidence after stock handoff, restore stock `init_boot_b`, and verify stock
Android boot.

Additional module-list files:

- `scripts/pixel-10-pro-xl-stage0-ufs-da9188-regulator.modules.load`
- `scripts/pixel-10-pro-xl-stage0-ufs-da9188-regulator-rst-cpm.modules.load`
- `scripts/pixel-10-pro-xl-stage0-ufs-da9188-regulator-rst-clk-cpm.modules.load`

Run sequence:

```text
20260429T045216Z da9188-regulator:
  summary=/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T045216Z.summary.txt
  probe_init_boot_sha256=6cfd94cf2f94b2bc211257df1978785ce16d4a140fe94ced9183a0176f16b76a
  result: da9189_buck_13s cleared; new blocker cpm_rst_hsios_resets; realblk=0; byname=0

20260429T045537Z rst-cpm:
  summary=/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T045537Z.summary.txt
  probe_init_boot_sha256=af618ef0c30166e3e4c5cb7ef0dfc4c655863882a1fddf3461858847f290e26c
  result: cpm_rst_hsios_resets cleared; new blocker cpm_clk_hsios_aux_clk; realblk=0; byname=0

20260429T045836Z clk-cpm:
  summary=/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T045836Z.summary.txt
  probe_init_boot_sha256=5e133832d5a7219768dc94782969d511eed1be3f10a80bdeff796c2e129c9d3b
  result: UFS bound; driver=google-ufshcd; realblk=93; byname=88
```

The final UFS closure marker was stable in both early and late evidence:

```text
ro.bootimage.expose.ufsdev=1
ro.bootimage.expose.ufsreg=1
ro.bootimage.expose.ufsbound=1
ro.bootimage.expose.ufsdriver=google-ufshcd
ro.bootimage.expose.ufsdefdev=0
ro.bootimage.expose.ufsdefufs=0
ro.bootimage.expose.realblk=93
ro.bootimage.expose.byname=88
ro.bootimage.expose.partname=88
```

The minimal proven S0.P module closure is:

```text
trusty-core.ko
trusty-ipc.ko
goog-mba-cpm-iface.ko
rst-cpm.ko
clk-cpm.ko
gsa.ko
gs_domain_idle.ko
systrace.ko
sbb-mux.ko
da9188-core.ko
da9188-regulator.ko
google_ip_idle_notifier.ko
ufs.ko
```

## Follow-Up: Read-Only Storage And Control Validation

After UFS bound, the next read-only validation enabled by-name inspection and
the storage probe with the proven module closure. No control plane or payload
ran in the storage-only pass:

```text
summary=/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T050437Z.summary.txt
probe_init_boot_sha256=3965a1ad77759cde28dabc7cc25b9a79566765f2083991ca778dba932c9ebbef
ro.bootimage.build.uuid=expose-v5-by88-vb32-rb93-ml12-mf0-ufsd1-ufsb1-ufsr1-st1-sm1
ro.bootimage.expose.storage=1
ro.bootimage.expose.storageboot=1
ro.bootimage.expose.storageinitboot=1
ro.bootimage.expose.storagevendorboot=2
ro.bootimage.expose.storagesuper=1634485351
ro.bootimage.expose.storagemetadata=1
ro.bootimage.expose.storagedsp=0
```

Storage marker values:

- `storageboot=1` and `storageinitboot=1`: Android boot headers were read from the active slot partitions.
- `storagevendorboot=2`: a VNDRBOOT header was read from the active slot `vendor_boot`.
- `storagesuper=1634485351` (`0x616c4467`): the logical-partition metadata geometry magic was read at the expected `super` offset.
- `storagemetadata=1`: `/dev/block/by-name/metadata` mounted read-only and was unmounted before handoff.
- `storagedsp=0`: `/dev/block/by-name/dsp` did not mount as ext4 read-only in this generic probe; this is not an S0.P blocker.

A final no-payload control-plane validation then enabled the bounded control
loop for 4 seconds with metadata still mounted read-only:

```text
summary=/home/ccheever/expose-build/images/pixel-common-gki-init-boot-wrapper-probe-20260429T050729Z.summary.txt
probe_init_boot_sha256=10b9e1c5b0b3c8455c775600a4e5e195b6582925fe1b30b202f2d029c3b66c01
ro.bootimage.expose.storage=1
ro.bootimage.expose.control=1
ro.bootimage.expose.metadata=1
ro.bootimage.expose.storagemetadata=1
ro.bootimage.expose.ufsbound=1
ro.bootimage.expose.ufsdriver=google-ufshcd
```

Both read-only validation runs restored stock `init_boot_b`; after restore the
phone reported `sys.boot_completed=1` and `ro.bootimage.build.id=CP1A.260405.005`.

## Updated Decision

Pixel S0.P is **cleared for early storage visibility** in the proven `init_boot`
wrapper lane. The required Tensor module closure is Pixel-specific and includes
DA9188 regulator plus CPM reset/clock providers before `ufs.ko`.

This does **not** approve Pixel writable-rootfs work. It only moves Pixel from
"storage blocked" to "storage visible and read-only storage/control probes work."
Any persistent Pixel rootfs step still needs a separate target/recovery decision.
