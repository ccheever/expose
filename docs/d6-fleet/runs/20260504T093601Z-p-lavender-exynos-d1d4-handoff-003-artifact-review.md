# P-LAVENDER Exynos D1/D4 Handoff 003 Artifact Review

Time: 2026-05-04T09:36:01Z
Lane: P-LAVENDER
Serial: `5B281JEA315841`
Host: `build-machine`
Result: reviewed host artifact; phone run not started by this review

## Purpose

`handoff-002` reduced the module list to stock-selected Exynos display/USB
entries, but the phone disappeared from USB before ADB evidence. `handoff-003`
is the next safer discriminator: it restores the broader `handoff-001`
73-entry module closure that preserved ADB marker evidence, while keeping the
non-`stallion` display supplier-bind poke disabled.

This artifact is not a D6 proof and does not authorize metadata/userdata
writes.

## Artifact

- Probe `init_boot.img`:
  `/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-003/init_boot.img`
- Probe `init_boot.img` SHA-256:
  `9ab0b0d4dbf5940f665bc5eb15c036927c3ce912e6b6f55a758132959fe81a52`
- Stock restore `init_boot.img`:
  `/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1/unpacked/image/init_boot.img`
- Stock restore SHA-256:
  `2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea`
- Review directory:
  `/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-003/review`

## Build Shape

- Wrapper mode: `expose-init-poll-handoff-with-build-prop`
- Stage0 dwell: 10 seconds
- Ramdisk marker: `ro.bootimage.build.id=CP1A.260405.LAVD1D4H003`
- Boot-prop status marker enabled under `ro.bootimage.expose.*`
- Stock `/init` preserved as `/init.expose-stock`
- Storage and UFS driver diagnostics enabled
- Exynos display driver diagnostics enabled
- Display supplier-bind diagnostics disabled
- Pre-keyboard status capture enabled
- Module load list: 73-entry `handoff-001` dependency closure
- Extra ramdisk module: `panel-boe-nt37290.ko`
- USB role forcing, USB driver bind, USB gadget control, payload, durable
  evidence, and metadata/rootfs writes disabled

## Module Delta

`handoff-002` was a strict subset of `handoff-001`: it kept 27 modules and
removed 46. There are no modules in `handoff-002` that were absent from
`handoff-001`.

The removed set includes several likely early-platform support pieces, not just
display leaves: `gs_acpm.ko`, `cmupmucal.ko`, `exynos-pd*.ko`,
`pinctrl-exynos-gs.ko`, `pl330.ko`, `samsung-dma.ko`, `aoc_core.ko`,
`gsa.ko`, `gcma.ko`, `trusty-core.ko`, `trusty-ipc.ko`, `max77729-pmic.ko`,
`max1720x-battery.ko`, `gvotable.ko`, `exynos_tty.ko`, and
`google_modemctl.ko`. This makes the `handoff-003` proof/disproof sharper:
if ADB evidence returns, the no-USB failure in `handoff-002` most likely came
from trimming foundational dependencies rather than from supplier-bind
diagnostics. If USB disappears again, the broader closure is not sufficient.

Delta artifacts:

```text
b2cf23b793e641f28333728bbb612ca65bcd1da109661f408dc5d6806d223d36  handoff-001-minus-002.modules
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  handoff-002-minus-001.modules
```

## Static Review

Checks:

```text
stock_init_backup_matches=yes
embedded_module_list_matches_plan=yes
extra_panel_module_embedded=yes
display_supplier_bind_diag=disabled
ro.bootimage.build.id=CP1A.260405.LAVD1D4H003
```

Key hashes:

```text
2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea  stock init_boot.img
9ab0b0d4dbf5940f665bc5eb15c036927c3ce912e6b6f55a758132959fe81a52  reviewed probe init_boot.img
62b101749895ad49d625e3a5b33da1694431f07f0bc13fe69ab9e3354b2ee858  probe /init
4eac6e1bab2b9eb1406df58ecefb6d8ae757756f3b395c2f138021a7225c286e  probe /init.expose-stock
21532031cf09705078feb1b524bb3940b4692f6b1908464ad17f82c57fcc51a8  probe build.prop
c7590f0b5955b23c08bcd672a2615b9b7be507091827d55bde20880d054d496f  probe module list
a46abd872239adeaa71bed0f0b9863e75bfd99c24837f786d7d99770c593d777  embedded panel-boe-nt37290.ko
```

AVB review:

- Stock `init_boot.img`: `Algorithm: SHA256_RSA4096`, rollback index
  `1775347200`, partition `init_boot`
- Probe `init_boot.img`: `Algorithm: NONE`, rollback index `1775347200`,
  partition `init_boot`, image size `8388608` bytes

## Runner Guardrail

The shared Pixel wrapper runner was updated before this artifact was queued:
`wait_for_adb_shell()` now uses a bounded serial-pinned poll instead of an
unbounded `adb wait-for-device`. If a future no-USB Lavender run repeats the
`handoff-002` failure mode, the runner should time out and preserve a clearer
failure summary (`adb_wait_result`, `adb_wait_last_state`, and
`adb_wait_fastboot_visible`) instead of hanging indefinitely.

## Next Phone Run

Do not run while another lane owns the build-machine resources or the operator
is committed to an attended recovery-sensitive window. When the board has a
clean window, a reversible run may flash only active-slot `init_boot`,
temporarily boot the already-qualified common/GKI `boot.img` SHA
`168b03e15c4dc1fdaa71c245a16a1345a38bd1a1dc219b24026f508edd3886d2`,
capture early `ro.bootimage.expose.*`, then restore stock `init_boot_b` and
verify stock Android.

Positive signal: ADB evidence returns as in `handoff-001`, with supplier-bind
disabled, and shows whether the broad module closure preserves Android-side
capture.

Negative signal: USB disappears before evidence again, or the run simply
repeats the `handoff-001` boot-completion timeout with no new display marker.
