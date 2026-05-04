# P-MUSTANG 018 Google CPM Refresh Build

Time: 2026-05-04T19:53:54Z
Lane: P-MUSTANG / Porcelain
Attention: host-only build and dry-run
Classification: no phone command, no `adb`, no `fastboot`, no `say`

## Summary

P-GREEN source review added `google-cpm.ko` to
`scripts/pixel-10-pro-xl-stage0-google-charger-gcpm.modules.load`. The previous
Porcelain 018 `power-regulator-refresh` artifact embedded the old module-list
hash `e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66`, so it
would not test the corrected GCPM closure during the next attended Porcelain
window.

This host-only refresh rebuilds the existing P-MUSTANG 018 read-only payload
with the updated module list. The payload shape remains unchanged: it captures
module/bind, supplier/defer, Type-C, TCPM, power-supply, regulator, DWC3/xHCI,
HID/input, and kmsg evidence, and it does not write Type-C roles, USB roles,
charger state, userdata, D6 rootfs, or TCPC/MAX77759 registers.

## Artifact

Build-machine output:

```text
/home/ccheever/expose-build/images/p-mustang-module-bind-audit-018-power-regulator-cpm-refresh
```

Hashes:

```text
18e9fe9e00e07e6c7a1b9184b23b8f590159ae820cc69025ba48c4b9c28104be  init_boot.img
71bb1cf855c15feefb844517c9233ce3e58ae8f650e6d2a1e08109513b086fdb  build.log
c41a85990d06dce320c8a39af35b0cc3c41041007dd7c4ac71e487eea5828223  work/root/init
01ad8c850f97b12d44b9a47d5b570631398a130a5725b5f95e7c7e502d9716eb  work/root/init.expose-stock
ea945f4b290b747c7b6160ed6a4589ffb17ece44dccf8837a0125723d3597818  work/root/expose-tool
d6406905a6b5c5752c8a04e27620180a8b0a8ec14d04e88ed204d6101f923922  work/root/expose-rc
267e33cd3b332cd912b86c6993b30a17fe37f4895268b452e8449cd632e97cc9  work/root/expose-modules.load
6712abfa1d7040e9e0caad29e6702d6cdbd1cde83484ad82afa68a2bd2b5bf46  work/verify-info.txt
c837c6e07bc4c587f1f7e70ce8296623cfed2bdbed06f278d929910c372b6bf7  work/stock-init-boot-avb-info.txt
```

`SHA256SUMS` sha256:

```text
faf929a7080c0b7cda16633e7954972cd3beb36d7ae75dd1e131d9ee57b8d5bc
```

Verification:

```text
boot magic: ANDROID!
kernel_size: 0
ramdisk size: 4249810
os version: 16.0.0
os patch level: 2026-04
boot image header version: 4
```

## Runner

`scripts/run-p-mustang-module-bind-audit-018.sh` now pins this artifact by
default:

```text
probe_init_boot_path=/home/ccheever/expose-build/images/p-mustang-module-bind-audit-018-power-regulator-cpm-refresh/init_boot.img
probe_init_boot_expected_sha256=18e9fe9e00e07e6c7a1b9184b23b8f590159ae820cc69025ba48c4b9c28104be
artifact_sha256s_expected_sha256=faf929a7080c0b7cda16633e7954972cd3beb36d7ae75dd1e131d9ee57b8d5bc
```

Execution remains blocked until the operator is present and P-MUSTANG owns the
required board rows and build-machine lock files.
