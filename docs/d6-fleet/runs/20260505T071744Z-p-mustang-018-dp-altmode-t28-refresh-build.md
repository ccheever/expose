# P-MUSTANG 018 DP-Altmode t+28 Refresh Build

Time: 2026-05-05T07:17:44Z
Lane: P-MUSTANG / Porcelain
Attention: host-only build and dry-run
Classification: no phone command, no `adb`, no `fastboot`, no `say`

## Summary

Porcelain remains blocked from phone work while the operator is unavailable and
the P-MUSTANG claim/lock window is not active. A source review found one useful
no-device fix before spending the next attended 018 window: the lane notes said
the read-only 018 payload retained DP-altmode leaves at both t+8 and t+28, but
`dp_enabled` was only captured at t+8.

This refresh keeps the existing read-only 018 shape and adds only:

- t+28 `/sys/module/dwc_dptx/parameters/dp_enabled` retention as
  `expose-pixel-d4-018-dp-enabled-t28.txt`;
- P-MUSTANG reviewer required-file coverage for that retained file;
- DP-altmode summary/detail coverage that considers both `dp-enabled-t8` and
  `dp-enabled-t28`.

The payload still does not write Type-C roles, USB roles, charger state,
userdata, D6 rootfs, or TCPC/MAX77759 registers.

## Artifact

Built on `build-machine` from a detached temporary worktree at source ref
`57d6c8609632b1604566a2f6b799dd194b635168` with the DP t+28 patch applied.

```text
worktree=/home/ccheever/expose-build/tmp/p-mustang-018-dp-altmode-t28-20260505T071744Z
output=/home/ccheever/expose-build/images/p-mustang-module-bind-audit-018-dp-altmode-t28-refresh
build_tag=pixel10xl_p_mustang_018_dp_altmode_t28_20260505T071744Z
```

Build shape:

```text
WRAPPER_MODE=expose-init-poll-no-handoff-with-build-prop
EXPOSE_INIT_STAGE0_SECONDS=180
EXPOSE_INIT_STAGE0_CONTROL_SECONDS=120
EXPOSE_INIT_ENABLE_LOAD_VENDOR_MODULES=1
EXPOSE_INIT_MODULE_LOAD_SOURCE=scripts/pixel-10-pro-xl-stage0-google-charger-gcpm.modules.load
EXPOSE_INIT_MODULE_LOAD_PASSES=4
EXPOSE_INIT_ENABLE_STORAGE_PROBE=1
EXPOSE_INIT_ENABLE_UFS_DRIVER_DIAG=1
EXPOSE_INIT_ENABLE_CONTROL_PLANE=1
EXPOSE_INIT_ENABLE_DURABLE_EVIDENCE=1
EXPOSE_INIT_ENABLE_EXIT_BOOTLOADER=1
EXPOSE_INIT_ENABLE_PAYLOAD=1
EXPOSE_INIT_PAYLOAD_RC_SOURCE=src/phase0/nothing-builtin-init/payload/expose-pixel-module-bind-audit-018-readonly.rc
```

Hashes:

```text
fe44a4200c7800d11670dfdbd9ed7b65ecdc6a21559362e701a9d4053e15482b  init_boot.img
74757614932f41260697bca96d90f36b2a6e9d2a0b60bfb3de0757243502fd96  build.log
0fb380d0445c6dd8c2ab38f302feff4e00ea140ef40359bd18943bc6ebd2f2ea  work/root/init
01ad8c850f97b12d44b9a47d5b570631398a130a5725b5f95e7c7e502d9716eb  work/root/init.expose-stock
209343ca2667da17c4e82831792ec6333b33a98d0485098d7441d6a3dd7f77bf  work/root/expose-tool
98e34cfa0f4750ef5fb10572731172afa062dce13db875df5524b8d225d396cb  work/root/expose-rc
267e33cd3b332cd912b86c6993b30a17fe37f4895268b452e8449cd632e97cc9  work/root/expose-modules.load
6b70bae708eef21aad646c7df50daa88e2f3f93aa3ebcac5b0fe9276cb58baf8  work/verify-info.txt
c837c6e07bc4c587f1f7e70ce8296623cfed2bdbed06f278d929910c372b6bf7  work/stock-init-boot-avb-info.txt
```

`SHA256SUMS` sha256:

```text
c32e6bf6e0d0cd6440e1903e2d572c071b36642a77ec2c0764bd116e0ad4a71b
```

Verification:

```text
boot magic: ANDROID!
kernel_size: 0
ramdisk size: 4252471
os version: 16.0.0
os patch level: 2026-04
boot image header version: 4
```

The embedded `expose-rc` contains both DP samples:

```text
dp_enabled_t8
dp_enabled_t28
```

## Runner Gate

The P-MUSTANG runner and reviewer now pin this artifact by default:

```text
probe_init_boot_path=/home/ccheever/expose-build/images/p-mustang-module-bind-audit-018-dp-altmode-t28-refresh/init_boot.img
probe_init_boot_expected_sha256=fe44a4200c7800d11670dfdbd9ed7b65ecdc6a21559362e701a9d4053e15482b
artifact_sha256s_expected_sha256=c32e6bf6e0d0cd6440e1903e2d572c071b36642a77ec2c0764bd116e0ad4a71b
```

Build-machine dry-run with explicit artifact overrides:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260505T071803Z/summary.txt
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
