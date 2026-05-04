# P-LAVENDER Exynos D1/D4 Refined Artifact Review

Time: 2026-05-04T09:10:55Z
Lane: P-LAVENDER
Serial: `5B281JEA315841`
Host: `build-machine`
Result: reviewed host artifact; phone run blocked on current board claims

## Artifact

Run-facing path:
`/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-002/init_boot.img`

SHA-256:
`0a5e0dad1f04b48b518282feb852c5770cde059f97170b900faa2d0e089d7506`

Stock restore image:
`/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1/unpacked/image/init_boot.img`

Stock restore SHA-256:
`2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea`

## Delta From `handoff-001`

`handoff-001` proved `stage0=1` but loaded a 73-entry dependency-closure list,
reported `modload=48` / `modfail=52`, timed out before Android
boot-completed, and left `card0`/panel absent with
`display_def_sample=11100000.phy_platform:_wait_for_supplier_max77759tcpc_25`.

This refined artifact narrows the first phone retry:

- Module load list reduced to the 26 stock-selected
  `vendor_kernel_boot-modules.load` display/USB entries plus
  `panel-boe-nt37290.ko`.
- Extra ramdisk module remains only `panel-boe-nt37290.ko`.
- Display driver diagnostics stay enabled.
- Display supplier/bind diagnostics are disabled because the previous helper
  still contains Pixel 10 Pro XL / `bmea` bind pokes, not a `stallion`-specific
  bind path.
- Stage0 dwell is 10 seconds.
- USB role forcing, USB driver bind, USB gadget control, payload, durable
  evidence, and metadata/rootfs writes remain disabled.

## Static Review

Review directory:
`/home/ccheever/expose-build/images/p-lavender-exynos-d1d4-handoff-002/review`

Checks:

```text
stock_init_backup_matches=yes
embedded_module_list_matches_plan=yes
extra_panel_module_embedded=yes
display_supplier_bind_diag=disabled
ro.bootimage.build.id=CP1A.260405.LAVD1D4H002
```

Key hashes:

```text
2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea  stock init_boot.img
0a5e0dad1f04b48b518282feb852c5770cde059f97170b900faa2d0e089d7506  reviewed probe init_boot.img
52f5a3b999c1650b248ea1d2b9476b5554fe0ba12fb62e8a76ccfaeb553ed8dd  probe /init
4eac6e1bab2b9eb1406df58ecefb6d8ae757756f3b395c2f138021a7225c286e  probe /init.expose-stock
1c9181727a755b50de0ee89f883a40769f187d583e0aaa1011e2bd176d601734  probe build.prop
e84d3e101425e5526d0070de85c59a89acf04fd6a84d6a2a191ed4e73216c06d  probe module list
a46abd872239adeaa71bed0f0b9863e75bfd99c24837f786d7d99770c593d777  embedded panel-boe-nt37290.ko
```

AVB review:

- Stock `init_boot.img`: signed stock footer, partition `init_boot`, rollback
  index `1775347200`.
- Probe `init_boot.img`: `Algorithm: NONE`, partition `init_boot`, rollback
  index `1775347200`, image size `8388608` bytes.

## Next Phone Run

Do not run while another lane owns `build-machine-adb-server` or the
P-LAVENDER USB/fastboot/write claims are absent. When claims are free, the
next reversible run should flash only active-slot `init_boot`, temporarily boot
the already-qualified common/GKI `boot.img` SHA
`168b03e15c4dc1fdaa71c245a16a1345a38bd1a1dc219b24026f508edd3886d2`,
capture `ro.bootimage.expose.*`, restore stock `init_boot_b`, and verify stock
Android boot completion.

Positive signal: reduced module failures, Android boot completion, or new
`card0`/panel/display-subsystem markers.

Negative signal: same boot-completion timeout, persistent
`max77759tcpc` supplier wait, or no display marker movement.
