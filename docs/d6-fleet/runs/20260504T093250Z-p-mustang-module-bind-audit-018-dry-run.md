# 20260504T093250Z P-MUSTANG Module/Bind Audit 018 Dry Run

Lane: `P-MUSTANG`
Attention: build-machine dry-run only; no phone command
Status: artifact gate passed; execution still blocked on board/locks/attendance

## Result

Ran the P-MUSTANG 018 runner without `--execute` from the build-machine
P-MUSTANG checkout at commit `b3b03df`.

Summary:

- Evidence:
  `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20260504T093250Z/summary.txt`
- `result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE`
- `gate_gap_count=0`
- P-MUSTANG stock oracle: `pass`
- probe `init_boot.img` sha256:
  `2cbc3573bb05594d8c0fc1dd4b1ad52c10478d5271830d0c919f470800a010a4`
- paired common/GKI `boot.img` sha256:
  `2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749`
- stock restore `init_boot.img` sha256:
  `65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7`
- artifact `SHA256SUMS` sha256:
  `10c4c2ad4520f77a3fc2a0b417bb4dd89ce35b2ce9cb2b9d117d160323d04a09`

## Current Blocker

This is now useful, but not executable until the shared coordination gates are
clean. At dry-run time the local board had a current N-SILVER claim on
`build-machine-adb-server` until `2026-05-04T09:43:31Z`; P-MUSTANG must not run
ADB/fastboot while that claim is active.

Before execution, P-MUSTANG must hold:

- board rows for `operator`, `powered-hub-keyboard`,
  `build-machine-adb-server`, `build-machine-fastboot`,
  `build-machine-usb-p-mustang`, and `pixel-destructive-write`;
- build-machine lock owner files with `lane=P-MUSTANG` for
  `build-machine-adb-server`, `build-machine-fastboot`,
  `build-machine-usb-p-mustang`, and `pixel-destructive-write`; and
- operator attendance for a prompt powered-hub move after the fastboot boot
  command leaves bootloader.

## Next Action

When the ADB claim clears, claim the P-MUSTANG resources, create the matching
build-machine locks, run:

```sh
EXPOSE_BUILD_ROOT=/home/ccheever/expose-build \
  ./scripts/run-p-mustang-module-bind-audit-018.sh --execute --attended-hub-ack
```

Use a local `say` alert only for the actual physical move: move Porcelain from
the build-machine cable to the powered hub with keyboard immediately after the
fastboot boot command has completed and the phone leaves bootloader.
