# 20260504T111054Z P-MUSTANG 018 Supplier Refresh Build

Lane: `P-MUSTANG`
Attention: host-only build and dry-run
Classification: no phone command, no `adb`, no `fastboot`, no `say`

## Purpose

The prepared 018 module/bind audit already captures charger/PMIC/TCPCI, TCPM
debugfs, Type-C, DWC3/xHCI, HID/input, and kmsg state. P-GREEN's host-only
review called out one remaining read-only discriminator for the same Pixel
split: if the full bind chain is present but downstream devices still do not
enumerate, the next review needs explicit DWC3 device-link, supplier, deferred
probe, and DisplayPort-altmode evidence.

This refresh keeps the 018 run shape and adds only read-only retained evidence:

- `/sys/kernel/debug/devices_deferred`;
- exact `waiting_for_supplier` values for the c450/c400/xHCI path where present;
- bounded path searches for `waiting_for_supplier`, `supplier:`, `consumer:`,
  and Type-C mode paths;
- t+28 repeats for those signals;
- bounded kmsg filters for supplier/devlink/altmode/displayport terms.

It does not write Type-C roles, USB roles, charger state, userdata, D6 rootfs,
or any TCPC/MAX77759 register.

## Artifact

Build-machine output:

```text
/home/ccheever/expose-build/images/p-mustang-module-bind-audit-018-supplier-refresh
```

Hashes:

```text
308cfe6072debbbed585b8dede0e3b1dbd2a95f8ac270d9d17a12ed4b5d6e231  init_boot.img
778362cb151ed794c3352f084b1d293d4dfab3d5def7c2d4a41c9b6f8fdbe240  build.log
596b342012efdb387fbf6fdf10467a919b62f7d95708dd7ba1bf6c3461bd6fb0  work/root/init
01ad8c850f97b12d44b9a47d5b570631398a130a5725b5f95e7c7e502d9716eb  work/root/init.expose-stock
8996277f5ca3c09218b383de86e08e006901853ee85e142d32db7dd1044117cb  work/root/expose-tool
103be3206c70f9cfc0636e5907f4eb68d29f90069e4f2f59fe788f9d098c864a  work/root/expose-rc
e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66  work/root/expose-modules.load
d2a72be66f52c19d8a787d85ff15fe8468fbd32725dfa5c963b606acbd00155d  work/verify-info.txt
c837c6e07bc4c587f1f7e70ce8296623cfed2bdbed06f278d929910c372b6bf7  work/stock-init-boot-avb-info.txt
```

`SHA256SUMS` sha256:

```text
744c337b716583d66f4ed8bc67349e36bb51d7e292ad28832c4d2324bfe4bc01
```

Verification:

```text
boot magic: ANDROID!
kernel_size: 0
ramdisk size: 4243596
os version: 16.0.0
os patch level: 2026-04
boot image header version: 4
```

## Runner Gate

`scripts/run-p-mustang-module-bind-audit-018.sh` now pins this
P-MUSTANG-specific artifact by default, while leaving P-GREEN's pinned artifact
unchanged.

Build-machine dry-run with the new artifact:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T111054Z/summary.txt
probe_init_boot_status=pass
artifact_sha256s_status=pass
gate_gap_count=0
result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
```

After commit `9f38868` was pushed and the P-MUSTANG build-machine checkout was
fast-forwarded, the checked-in default runner was verified again:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T111349Z/summary.txt
probe_init_boot_path=/home/ccheever/expose-build/images/p-mustang-module-bind-audit-018-supplier-refresh/init_boot.img
probe_init_boot_status=pass
artifact_sha256s_path=/home/ccheever/expose-build/images/p-mustang-module-bind-audit-018-supplier-refresh/SHA256SUMS
artifact_sha256s_status=pass
gate_gap_count=0
result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
```

Execution remains blocked until the operator is present and P-MUSTANG owns the
required board rows and build-machine lock files.
