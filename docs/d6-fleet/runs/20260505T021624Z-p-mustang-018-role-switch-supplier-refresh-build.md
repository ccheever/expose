# P-MUSTANG 018 Role-Switch Supplier Refresh Build

Time: 2026-05-05T02:16:24Z
Lane: P-MUSTANG / Porcelain
Attention: host-only build and dry-run
Classification: no phone command, no `adb`, no `fastboot`, no `say`

## Summary

Porcelain is still blocked from phone work while the operator is asleep and the
P-MUSTANG board rows/locks are unavailable. Green's reviewed 018 result made
one useful host-only improvement clear: the existing Porcelain 018 payload
captured platform-device `waiting_for_supplier` files, but not the
class-level `/sys/class/usb_role/*/waiting_for_supplier` values called out by
the `pixel-role-switch-supplier-bind` static finding.

This refresh keeps the 018 run read-only and adds:

- t+8 and t+28 `waiting_for_supplier` captures for all five stock USB role
  switches;
- t+8 and t+28 role-switch `device` symlink captures for all five stock USB
  role switches;
- reviewer required-file gates for the new Porcelain retained files;
- reviewer summary fields for role-switch supplier values, active supplier
  waits, and role-switch device links.

The payload still does not write Type-C roles, USB roles, charger state,
userdata, D6 rootfs, or TCPC/MAX77759 registers.

## Artifact

Build-machine output:

```text
/home/ccheever/expose-build/images/p-mustang-module-bind-audit-018-role-switch-supplier-refresh
```

Hashes:

```text
412fc34686edb7d43d0f5794e100ea464a5d63d3aa3c3e6bc83e8d68f627a0b7  init_boot.img
5d774ef14a8aa3668a47344dee0e49332491ddad2ff7164894b2a7a2fe373030  build.log
76b9a64cacbb0b4d45a0f460ec043037d064e64b6a8606ee4195b86352a8c388  work/root/init
01ad8c850f97b12d44b9a47d5b570631398a130a5725b5f95e7c7e502d9716eb  work/root/init.expose-stock
209343ca2667da17c4e82831792ec6333b33a98d0485098d7441d6a3dd7f77bf  work/root/expose-tool
5431f0b487a773333aa02f741b1349353f6f1865b5043b351e58f9c66dc347b7  work/root/expose-rc
267e33cd3b332cd912b86c6993b30a17fe37f4895268b452e8449cd632e97cc9  work/root/expose-modules.load
dd73c0a7626d0069646c3785b4fb7a7850413fc38f51ba34c93749ee92999569  work/verify-info.txt
c837c6e07bc4c587f1f7e70ce8296623cfed2bdbed06f278d929910c372b6bf7  work/stock-init-boot-avb-info.txt
```

`SHA256SUMS` sha256:

```text
7d1b7ed2e10a012db0d89a806835a0de131e0c821b90ebf95c199dbd1cfdcc7c
```

Verification:

```text
boot magic: ANDROID!
kernel_size: 0
ramdisk size: 4252381
os version: 16.0.0
os patch level: 2026-04
boot image header version: 4
```

The embedded `expose-rc` contains the new role-switch supplier and device-link
captures at both t+8 and t+28.

## Runner Gate

The P-MUSTANG runner and reviewer now pin this artifact by default:

```text
probe_init_boot_path=/home/ccheever/expose-build/images/p-mustang-module-bind-audit-018-role-switch-supplier-refresh/init_boot.img
probe_init_boot_expected_sha256=412fc34686edb7d43d0f5794e100ea464a5d63d3aa3c3e6bc83e8d68f627a0b7
artifact_sha256s_expected_sha256=7d1b7ed2e10a012db0d89a806835a0de131e0c821b90ebf95c199dbd1cfdcc7c
```

Build-machine dry-run against the new artifact and neutral common/GKI boot:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260505T021635Z/summary.txt
probe_init_boot_status=pass
probe_boot_status=pass
stock_init_boot_status=pass
artifact_sha256s_status=pass
probe_boot_policy_status=pass
gate_gap_count=0
result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
```

Execution remains blocked until the operator is present and P-MUSTANG owns the
required board rows and build-machine lock files.
