# P-LAVENDER Exynos D1/D4 Handoff 005 Run

Time: 2026-05-04T10:44:01Z
Lane: P-LAVENDER
Serial: `5B281JEA315841`
Host: `build-machine`
Result: `FAIL_NO_BOOT_COMPLETION_STALLION_DIAG_STOCK_RESTORED`

## Purpose

Run the reviewed H005 artifact through the reversible Lavender handoff path:
flash active-slot `init_boot`, temporarily boot the qualified common/GKI
`boot.img`, capture retained `ro.bootimage.expose.*` markers, then restore
stock `init_boot_b` and verify stock Android.

No USB role forcing, supplier bind, payload, metadata/rootfs write, powered hub
step, keyboard input, or display-only proof was attempted.

## Artifact

- Probe `init_boot.img`:
  `/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-005/init_boot.img`
- Probe `init_boot.img` SHA-256:
  `cd69ba88430a2d32cb2056b2143532d787217b8a1188e11569adb0cc3ef4b2e1`
- Probe `boot.img`:
  `/home/ccheever/expose-build/firmware/pixel-10a/probe-images/p-lavender-common-gki-builtin-initramfs-poll-handoff-001/boot.img`
- Probe `boot.img` SHA-256:
  `168b03e15c4dc1fdaa71c245a16a1345a38bd1a1dc219b24026f508edd3886d2`
- Stock restore `init_boot.img`:
  `/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1/unpacked/image/init_boot.img`
- Stock restore `init_boot.img` SHA-256:
  `2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea`
- Artifact review:
  `docs/d6-fleet/runs/20260504T103600Z-p-lavender-exynos-d1d4-handoff-005-artifact-review.md`

## Evidence

- Run directory:
  `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T104401Z`
- Runner summary:
  `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T104401Z/p-lavender-exynos-d1d4-handoff-005.summary.txt`
- Post-run ADB capture:
  `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T104401Z/post-run-adb-capture-20260504T104611Z`
- Manual stock restore log:
  `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T104401Z/manual-stock-restore-20260504T104655Z.txt`
- Post-restore stock verification:
  `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T104401Z/post-restore-stock-verify-20260504T104802Z.txt`
- Post-restore retained logcat attempt:
  `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-exynos-d1d4-handoff-runs/20260504T104401Z/post-restore-logcat-L-20260504T105342Z.txt`

Capture hashes:

```text
4024e1e7eaa5942df055601859fc3c86ed9c14987e330388708749b39626a050  basic.txt
f0435fbe115cfbb9f63482873d95a31fb3084857ff9248aa76d5127b64ca3384  display-nodes.txt
f36f5a897c7fe963e6fdb158bcd6fa3986681341cf2223bb62dc08c32396661d  getprop.txt
333678010c5dabd357c953b2e2e196488b911af518bbcc78e6857278c37eb63b  props.filtered.txt
aeae5e777c8d6cc441f9037353f3658ce0cdc62f689ad36232f61390e0cf2ebb  ps.txt
48304aa5fccc5dbc55dd7887af7cafbc3a5539c695a9cdf2e1a8ec2aceca343b  stallion-supplier-nodes.txt
```

The later `logcat -b all -d -L` attempt produced no retained `stage0`,
`stallion`, or `expose` lines; the filtered file is empty.

## Run Summary

The runner flashed active `init_boot_b` and temp-booted the common/GKI
`boot.img`. It exited after seeing the target visible in fastboot:

```text
adb_wait_result=fastboot
adb_wait_last_state=
adb_wait_fastboot_visible=yes
```

As in H003, ADB later returned and retained the H005 boot-prop marker channel:

```text
adb_state=device
sys.boot_completed=
ro.bootimage.build.id=CP1A.260405.LAVD1D4H005
ro.build.id=CP1A.260405.005
slot_suffix=_b
fingerprint=google/stallion/stallion:16/CP1A.260405.005/15001963:user/release-keys
```

Important retained markers:

```text
stage0=1
mode=poll_handoff
poll=10
modreq=73
modload=46
modfail=51
modexist=195
dispdiag=1
dispdrv=1
dispdrvsample=exynos-drm
dispsub=1
dispsubb=1
dispdsi=1
dispdsib=1
dispcdphyb=1
dispcard0=0
dispcard0dev=0
disppanel=0
disppanelb=0
dispdefdrm=1
dispdefsample=drmdecon_
staldiag=1
stalhsi2c=1
stali2c6=0
staltcpc=0
staltcpcb=0
stalrole=0
staltcpcdl=0
stalph=1
stalphb=0
stalphdl=0
staldwc3b=0
stalusbb=0
stalexdrmb=1
staldsimb=1
staldeconb=0
stalgscb=1
stalpanelb=0
stalcard0=0
stalcard0dev=0
stalusbsample=h=-_t=-_n=open_errno_2_r=0_td=0_p=-_pd=0_d=-_u=-
staldispsample=x=exynos-drm_s=exynos-dsim_d=0_g=gs-drm-connector_p=-_n=open_errno_2_c=0_v=0
ufsdiag=1
ufsbound=0
ufsdefsample=11100000.phy_platform:_wait_for_supplier_max77759tcpc_25
prekbd=1
prekbddrm=1
```

The post-run sysfs capture, taken after ADB returned but before stock restore,
showed the I2C and role-switch nodes had appeared by capture time even though
the early stage0 `stal*` markers did not see them bound:

```text
/sys/bus/platform/devices/108d0000.hsi2c
/sys/bus/i2c/devices/i2c-6
/sys/bus/i2c/devices/6-0025
/sys/class/usb_role/max77759tcpc@25-role-switch
/sys/class/devlink/i2c:6-0025--platform:11100000.phy
/sys/bus/platform/devices/11100000.phy
/sys/bus/platform/devices/11210000.dwc3
/sys/bus/platform/devices/11210000.usb
```

The display side was sharper than H003 but still below D3/D6:

- `/sys/class/drm` existed, but `/sys/class/drm/card0` did not.
- `/dev/dri` and `/dev/dri/card0` did not exist.
- `exynos-drm`, `19440000.drmdsim`, `19470000.drmdecon`,
  `19471000.drmdecon`, and `gs-drm-connector` platform nodes were present.
- The retained early markers reported `exynos-drm`, `exynos-dsim`, and
  `gs-drm-connector` bound, but no panel, no card0, and no decon-bound count.

## Restore

Stock restore was manual but serial-pinned and successful:

```text
fastboot -s 5B281JEA315841 flash init_boot_b .../init_boot.img
fastboot -s 5B281JEA315841 set_active b
fastboot -s 5B281JEA315841 reboot
```

Post-restore verification:

```text
adb_state=device
sys.boot_completed=1
ro.bootimage.build.id=CP1A.260405.005
ro.build.id=CP1A.260405.005
ro.build.fingerprint=google/stallion/stallion:16/CP1A.260405.005/15001963:user/release-keys
slot_suffix=_b
```

## Interpretation

H005 closes the "where is H003's supplier wait pointed?" question more tightly.
The `stallion` Exynos display core can register/bind enough for
`exynos-drm`/DSI/connector markers, but the panel/card0 path still does not
complete. The I2C/TCPC/role nodes exist by later ADB capture, while the early
stage0 diagnostic still misses TCPC, role, PHY, DWC3, and USB binding. The next
Lavender move should be host-only: inspect whether the missing panel/decon/PHY
binds require ordering, firmware, DT-supplier availability, or a smaller
read-only wait/reprobe diagnostic. Do not repeat H005 unchanged and do not
return to H004-style broad module expansion.

## D6 Status

This run closes no D6 gate. Lavender still lacks built-in display text,
physical keyboard input, an on-screen shell loop, rootfs write/readback,
reboot/power-cycle persistence, and non-operator reproduction.
