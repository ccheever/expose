# 20260504T185307Z P-MUSTANG 018 Power Regulator Refresh Build

Lane: `P-MUSTANG`
Attention: host-only build and dry-run
Classification: no phone command, no `adb`, no `fastboot`, no `say`

## Purpose

Porcelain remains blocked on the attended 018 module/bind audit, but source
review found one more no-risk discriminator to add before spending an operator
window. The static Pixel USB candidates name `/sys/class/power_supply/usb`,
TCPM power-supply state, `/sys/class/regulator`, `regulator.2`, and
`fixed_usb_vreg` as evidence for the PMIC/VBUS and `usb_psy` charger-name
branches. This refresh keeps the 018 run read-only and adds retained
power-supply `uevent`, voltage/current, regulator-class, `regulator.2`,
`fixed_usb_vreg`, `regulator`, and `vbus` evidence.

The payload still does not write Type-C roles, USB roles, charger state,
userdata, D6 rootfs, or TCPC/MAX77759 registers.

## Artifact

Built on `build-machine` from a clean detached worktree:

```text
worktree=/home/ccheever/expose-build/tmp/p-mustang-018-power-regulator-3f4fa48
source_ref=3f4fa48abbe95d9614a4a1630f4da88d73334d3d
output=/home/ccheever/expose-build/images/p-mustang-module-bind-audit-018-power-regulator-refresh
```

Hashes:

```text
1f610b03c1b065e43fc46590f04909b1d8ed995769704d791b5befaaf23f778b  init_boot.img
a09b29c7bf8ce848cb5ea64be1e667d8fb007dc0ef49de3cca967c6674abf985  build.log
ac8c988e2fd39e8163d1e755e29825b0448cf436d994f535c3e12e482ab7f848  work/root/init
01ad8c850f97b12d44b9a47d5b570631398a130a5725b5f95e7c7e502d9716eb  work/root/init.expose-stock
ea945f4b290b747c7b6160ed6a4589ffb17ece44dccf8837a0125723d3597818  work/root/expose-tool
d6406905a6b5c5752c8a04e27620180a8b0a8ec14d04e88ed204d6101f923922  work/root/expose-rc
e2acc7277dd61b165829165d91737dfbe9326881511c9b4917bf7a553d8fde66  work/root/expose-modules.load
ad3aa17200db1d978a876c406b2de215142603ac5848819fd857af0270ebcabc  work/verify-info.txt
c837c6e07bc4c587f1f7e70ce8296623cfed2bdbed06f278d929910c372b6bf7  work/stock-init-boot-avb-info.txt
```

`SHA256SUMS` sha256:

```text
cb78598e1c36cdb69f709cb12642cb566b7163539063d71f716d5c6bc35075e7
```

Verification still reports a valid Pixel init_boot wrapper:

```text
boot magic: ANDROID!
kernel_size: 0
ramdisk size: 4249788
os version: 16.0.0
os patch level: 2026-04
boot image header version: 4
```

## Dry-Run Gate

Build-machine dry-run with explicit artifact overrides:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T185432Z/summary.txt
source_ref=3f4fa48abbe95d9614a4a1630f4da88d73334d3d
probe_init_boot_path=/home/ccheever/expose-build/images/p-mustang-module-bind-audit-018-power-regulator-refresh/init_boot.img
probe_init_boot_status=pass
artifact_sha256s_path=/home/ccheever/expose-build/images/p-mustang-module-bind-audit-018-power-regulator-refresh/SHA256SUMS
artifact_sha256s_status=pass
probe_boot_policy=neutral_common_gki_no_force_usb_comm
probe_boot_policy_status=pass
gate_gap_count=0
result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
```

After commit `c4fee4f` was pushed and the clean P-MUSTANG build-machine checkout
was fast-forwarded, the checked-in defaults were verified:

```text
/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T185720Z/summary.txt
source_ref=c4fee4f00e5829593a0e734972c02ade0fd6e92b
probe_init_boot_path=/home/ccheever/expose-build/images/p-mustang-module-bind-audit-018-power-regulator-refresh/init_boot.img
probe_init_boot_status=pass
artifact_sha256s_path=/home/ccheever/expose-build/images/p-mustang-module-bind-audit-018-power-regulator-refresh/SHA256SUMS
artifact_sha256s_status=pass
probe_boot_policy=neutral_common_gki_no_force_usb_comm
probe_boot_policy_status=pass
gate_gap_count=0
result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
```

Execution remains blocked until the operator is present and P-MUSTANG owns the
required board rows and build-machine lock files.
