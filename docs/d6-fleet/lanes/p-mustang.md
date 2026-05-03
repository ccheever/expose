# P-MUSTANG: Pixel 10 Pro XL Porcelain

Updated: 2026-05-03T23:49:11Z
Agent: Codex P-MUSTANG

## Current State

- Device: Pixel 10 Pro XL Porcelain
- Serial: `58160DLCQ001ZL`
- Host: `build-machine`
- Active slot: `_b`
- Stock baseline: `google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`
- Risk role: controlled-evidence
- D-level reached: D3 visible display; D4 keyboard not proven
- Restore path: serial-pinned fastboot flash of stock `init_boot_b`, then reboot to CP1A Android
- Last known good state: stock Android booted with `sys.boot_completed=1` after the 016 run

## Current Blocker

Pixel has a physically observed D3 display path and can create root-hub-style xHCI evidence in direct-role probes, but no no-handoff Expose run has shown downstream powered-hub keyboard input. The 015 durable GCPM run proved the powered hub can attach electrically and supply PD current, the 016 stock-role trigger proved explicit `port0` source/host requests still leave Pixel in device/sink with no xHCI/HID, and 014 proved the direct-role path can reach `xhci-hcd.3.auto`/root hubs after an attended hub move but still not enumerate `1-1`/HID. D6 remains blocked until a single run proves built-in display plus keyboard input, and then a Pixel rootfs decision can be written before persistence work.

## Next Work

- Next unattended: source review has one conditional post-017 successor documented in `docs/pixel-usb-host-static-findings.md`; monitor other Pixel lanes and do not run phone-side payloads unattended.
- Next semi-attended: `pixel-d4-direct-role-vbus-rootdiag-017-attended-wait` only after board claims, operator hub move, and recovery plan are explicit.
- Next attended: run 017 with P-MUSTANG moved from build-machine USB to the powered hub/keyboard during the 60-second switch window, then move it back or use manual bootloader recovery if needed.
- Conditional successor after 017: if 017 shows xHCI/root hubs plus non-none orientation but no downstream `1-1`/`2-1`, move the next variable to P-GREEN after admission: source-backed MAX77759 USB data-switch enablement through the TCPCI driver path, not another userspace role ladder.
- Post-run analyzer: run `./scripts/analyze-pixel-017-durable-evidence.sh <bundle-or-aconfig-dir>` against the retained 017 bundle before choosing the next variable; it maps proof, downstream-without-HID, root-hub splits, and negative role-switch evidence to the documented next action.
- Work explicitly not worth repeating: direct-cable keyboard claims, the read-only `gcpm` artifact unchanged, the 016 stock Type-C role trigger unchanged, arbitrary new role-write ladders without a named TCPC/VBUS/xHCI delta, raw TCPC/SPMI register pokes from P-MUSTANG before 017, and Pixel destructive rootfs work before a rootfs target decision.

## Evidence

| Time | Label | Result | Evidence path | Notes |
| --- | --- | --- | --- | --- |
| 2026-05-03T21:00:27Z | preflight for `pixel-d4-card0-gcpm-durable-nohandoff-015` | ready | `docs/pixel-d4-card0-gcpm-durable-nohandoff-015-capsule.yaml` | Pixel visible on `build-machine`, stock booted, slot `_b`, artifact SHA matched |
| 2026-05-03T21:13:33Z | `pixel-d4-card0-gcpm-durable-nohandoff-015-run-20260503T210139Z` | negative, recovered | `docs/d6-fleet/runs/20260503T210139Z-p-mustang-gcpm-durable-015.md` | Durable metadata retained; hub reached PD sink/device state, but `gcpm`, xHCI, USB devices, and HID were absent |
| 2026-05-03T22:50:00Z | `pixel-d4-card0-stockrole-durable-nohandoff-016-run-20260503T223738Z` | negative, recovered | `docs/d6-fleet/runs/20260503T223738Z-p-mustang-stockrole-durable-016.md` | Durable metadata retained; hub reached PD, stock Type-C source/host trigger did not move c450/desired role out of device mode |
| 2026-05-03T23:36:25Z | `pixel-d4-direct-role-vbus-rootdiag-017-attended-wait` | build-only artifact ready; not run | `docs/pixel-d4-direct-role-vbus-rootdiag-017-attended-wait-capsule.yaml` | Source-backed successor keeps 014 writes but adds durable Type-C orientation/VBUS/root-port/HID/kmsg captures; image sha256 `33196a28b57941c008741551d1f77c8f82923988cba9f2d5a7d82f275b8e3558` |
| 2026-05-03T23:44:24Z | post-017 MAX77759 USB-switch source review | conditional only | `docs/pixel-usb-host-static-findings.md` | Source shows TCPM enables MAX77759 vendor USB data switch register `0x93=0x9` only through partner USB-communication-capable negotiation; use only if 017 proves root hubs/non-none orientation but no downstream devices |
| 2026-05-03T23:49:11Z | 017 durable evidence analyzer | ready | `scripts/analyze-pixel-017-durable-evidence.sh` | Read-only local classifier for retained `expose-pixel-d4-017-*` bundles; tested against synthetic proof, MAX77759-candidate split, and incomplete cases |

## Risks

- Serial/host: `build-machine` has multiple attached phones; every command must pin `58160DLCQ001ZL`.
- Recovery: run temporarily flashes `init_boot_b`; stock restore must happen before ending the session.
- Display: D3 visible display is attended evidence, not yet part of a completed D6 shell.
- Input: powered-hub downstream keyboard is the open question for this run.
- Storage: no destructive D6 rootfs work is authorized on Pixel.
- Recovery: 014 timed out without ADB/fastboot and required manual Power+Volume Down before stock `init_boot_b` restore; assume 017 may need the same operator action.

## Operator Actions Needed

- Move P-MUSTANG from the build-machine cable to the powered hub/keyboard during the 017 60-second switch window.
- Observe whether the display remains useful and whether keyboard LEDs or typed input react.
- Be ready to press Power+Volume Down for bootloader recovery if the runner cannot reacquire ADB or fastboot.
