# P-MUSTANG: Pixel 10 Pro XL Porcelain

Updated: 2026-05-03T22:50:00Z
Agent: unassigned

## Current State

- Device: Pixel 10 Pro XL Porcelain
- Serial: `58160DLCQ001ZL`
- Host: `build-machine`
- Active slot: `_b`
- Stock baseline: `google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`
- D-level reached: D3 visible display; D4 keyboard not proven
- Restore path: serial-pinned fastboot flash of stock `init_boot_b`, then reboot to CP1A Android
- Last known good state: stock Android booted with `sys.boot_completed=1` after the 016 run

## Current Blocker

Pixel has a physically observed D3 display path and can create root-hub-style xHCI evidence in some direct-role probes, but no no-handoff Expose run has shown downstream powered-hub keyboard input. The 015 durable GCPM run proved the powered hub can attach electrically and supply PD current, and the 016 stock-role trigger proved explicit `port0` source/host requests still leave Pixel in device/sink with no xHCI/HID. D6 remains blocked until a single run proves built-in display plus keyboard input, and then a Pixel rootfs decision can be written before persistence work.

## Next Work

- Next unattended: static/source analysis for a different host-role trigger while the powered hub is attached, or a hardware switching route.
- Next semi-attended: none queued.
- Next attended: source-backed successor only; no current phone run is queued.
- Work explicitly not worth repeating: direct-cable keyboard claims, the read-only `gcpm` artifact unchanged, the 016 stock Type-C role trigger unchanged, arbitrary new role-write ladders without a named TCPC/VBUS/xHCI delta, and Pixel destructive rootfs work before a rootfs target decision.

## Evidence

| Time | Label | Result | Evidence path | Notes |
| --- | --- | --- | --- | --- |
| 2026-05-03T21:00:27Z | preflight for `pixel-d4-card0-gcpm-durable-nohandoff-015` | ready | `docs/pixel-d4-card0-gcpm-durable-nohandoff-015-capsule.yaml` | Pixel visible on `build-machine`, stock booted, slot `_b`, artifact SHA matched |
| 2026-05-03T21:13:33Z | `pixel-d4-card0-gcpm-durable-nohandoff-015-run-20260503T210139Z` | negative, recovered | `docs/d6-fleet/runs/20260503T210139Z-p-mustang-gcpm-durable-015.md` | Durable metadata retained; hub reached PD sink/device state, but `gcpm`, xHCI, USB devices, and HID were absent |
| 2026-05-03T22:50:00Z | `pixel-d4-card0-stockrole-durable-nohandoff-016-run-20260503T223738Z` | negative, recovered | `docs/d6-fleet/runs/20260503T223738Z-p-mustang-stockrole-durable-016.md` | Durable metadata retained; hub reached PD, stock Type-C source/host trigger did not move c450/desired role out of device mode |

## Risks

- Serial/host: `build-machine` has multiple attached phones; every command must pin `58160DLCQ001ZL`.
- Recovery: run temporarily flashes `init_boot_b`; stock restore must happen before ending the session.
- Display: D3 visible display is attended evidence, not yet part of a completed D6 shell.
- Input: powered-hub downstream keyboard is the open question for this run.
- Storage: no destructive D6 rootfs work is authorized on Pixel.
