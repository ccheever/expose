# P-MUSTANG: Pixel 10 Pro XL Porcelain

Updated: 2026-05-04T01:41:13Z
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
- Last known good state: stock Android booted with `sys.boot_completed=1` after the 017 run

## Current Blocker

Pixel has a physically observed D3 display path and can create root-hub-style xHCI evidence in direct-role probes, but no no-handoff Expose run has shown downstream powered-hub keyboard input. The 015 durable GCPM run proved the powered hub can attach electrically and supply PD current, the 016 stock-role trigger proved explicit `port0` source/host requests still leave Pixel in device/sink with no xHCI/HID, and 014/017 proved the direct-role path can reach `xhci-hcd.3.auto`/root hubs after an attended hub move but still not enumerate `1-1`/HID. D6 remains blocked until a single run proves built-in display plus keyboard input, and then a Pixel rootfs decision can be written before persistence work.

## Next Work

- Next unattended: no more Porcelain phone payloads; monitor P-GREEN restore/qualification/MAX77759 progress and keep the 017 evidence/analysis available for the handoff.
- Next semi-attended: none on P-MUSTANG until a new source-backed variable is named that does not repeat the closed direct-role ladder.
- Next attended: none on P-MUSTANG; the next risky Pixel USB variable belongs on P-GREEN after unlock/restore proof and qualification.
- Conditional successor after 017: condition satisfied. 017 shows xHCI/root hubs plus non-none orientation but no downstream `1-1`/`2-1` and no positive `usb_comm capable true`; move the next variable to P-GREEN after its remaining restore/qualification gates: source-backed MAX77759 USB data-switch enablement through the TCPCI driver path, not another userspace role ladder.
- Post-run analyzer: `./scripts/analyze-pixel-017-durable-evidence.sh <bundle-or-aconfig-dir>` classifies the retained 017 bundle as `SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW`.
- Work explicitly not worth repeating: direct-cable keyboard claims, the read-only `gcpm` artifact unchanged, the 016 stock Type-C role trigger unchanged, arbitrary new role-write ladders without a named TCPC/VBUS/xHCI delta, raw TCPC/SPMI register pokes from P-MUSTANG, and Pixel destructive rootfs work before a rootfs target decision.

## Evidence

| Time | Label | Result | Evidence path | Notes |
| --- | --- | --- | --- | --- |
| 2026-05-03T21:00:27Z | preflight for `pixel-d4-card0-gcpm-durable-nohandoff-015` | ready | `docs/pixel-d4-card0-gcpm-durable-nohandoff-015-capsule.yaml` | Pixel visible on `build-machine`, stock booted, slot `_b`, artifact SHA matched |
| 2026-05-03T21:13:33Z | `pixel-d4-card0-gcpm-durable-nohandoff-015-run-20260503T210139Z` | negative, recovered | `docs/d6-fleet/runs/20260503T210139Z-p-mustang-gcpm-durable-015.md` | Durable metadata retained; hub reached PD sink/device state, but `gcpm`, xHCI, USB devices, and HID were absent |
| 2026-05-03T22:50:00Z | `pixel-d4-card0-stockrole-durable-nohandoff-016-run-20260503T223738Z` | negative, recovered | `docs/d6-fleet/runs/20260503T223738Z-p-mustang-stockrole-durable-016.md` | Durable metadata retained; hub reached PD, stock Type-C source/host trigger did not move c450/desired role out of device mode |
| 2026-05-03T23:36:25Z | `pixel-d4-direct-role-vbus-rootdiag-017-attended-wait` | build-only artifact ready; not run | `docs/pixel-d4-direct-role-vbus-rootdiag-017-attended-wait-capsule.yaml` | Source-backed successor keeps 014 writes but adds durable Type-C orientation/VBUS/root-port/HID/kmsg captures; image sha256 `33196a28b57941c008741551d1f77c8f82923988cba9f2d5a7d82f275b8e3558` |
| 2026-05-03T23:44:24Z | post-017 MAX77759 USB-switch source review | conditional only | `docs/pixel-usb-host-static-findings.md` | Source shows TCPM enables MAX77759 vendor USB data switch register `0x93=0x9` only through partner USB-communication-capable negotiation; use only if 017 proves root hubs/non-none orientation but no downstream devices |
| 2026-05-03T23:49:11Z | 017 durable evidence analyzer | ready | `scripts/analyze-pixel-017-durable-evidence.sh` | Read-only local classifier for retained `expose-pixel-d4-017-*` bundles; tested against synthetic proof, MAX77759-candidate split, and incomplete cases |
| 2026-05-04T00:05:14Z | `pixel-d4-direct-role-vbus-rootdiag-017-attended-wait-run-20260503T235219Z` | split, recovered | `docs/d6-fleet/runs/20260503T235219Z-p-mustang-direct-role-vbus-rootdiag-017.md` | Retained aconfig bundle classifies as `SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW`: c450/desired host, normal orientation, xHCI/root hubs authorized, but Type-C current stayed device/sink, no downstream `1-1`/`2-1`, no HID/input, and no positive `usb_comm capable true`; stock restore succeeded |
| 2026-05-04T00:19:49Z | D6 blocker audit | blocked, no phone run | `docs/d6-fleet/runs/20260504T001949Z-p-mustang-d6-blocker-audit.md` | Prompt-to-artifact audit confirms P-MUSTANG still lacks keyboard input, shell loop, persistence, D6 image/rootfs recipe, and non-operator reproduction; no further Porcelain phone work before a new source-backed variable is assigned |
| 2026-05-04T00:22:06Z | build-machine analyzer snapshot | ready, no phone run | `docs/d6-fleet/runs/20260504T002206Z-p-mustang-build-machine-analyzer-snapshot.md` | Created clean build-machine checkout `/home/ccheever/projects/expose-p-mustang-main-20260504T002206Z` and stable symlink `/home/ccheever/projects/expose-p-mustang-main`; analyzer reproduced 017 `SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW` verdict against retained evidence |
| 2026-05-04T00:24:11Z | controlled replication gate | blocked, no phone run | `docs/d6-fleet/runs/20260504T002411Z-p-mustang-controlled-replication-gate.md` | Prepared an attended-only, board-gated capsule for a future Porcelain replication after P-GREEN produces a source-backed MAX77759/non-role-ladder result; explicitly forbids another standalone Porcelain role ladder |
| 2026-05-04T00:27:14Z | USB evidence comparator | ready, no phone run | `docs/d6-fleet/runs/20260504T002714Z-p-mustang-usb-evidence-comparator.md` | Added `scripts/compare-pixel-usb-evidence-signals.sh` to compare future Pixel USB bundles against P-MUSTANG 017; verified with synthetic proof candidate and the real 017 retained bundle on `build-machine` |
| 2026-05-04T00:30:10Z | P-GREEN monitor update | still blocked | `docs/d6-fleet/runs/20260504T002540Z-p-green-max77759-common-gki-build.md` | Green now has a passing locked bootloader baseline and a build-only MAX77759 common/GKI artifact, but still lacks unlock/restore proof, qualification smoke, and a phone-run MAX77759 result; no P-MUSTANG reopen condition is met |
| 2026-05-04T00:30:11Z | post-017 stock read-only capture | stock baseline, no phone mutation | `docs/d6-fleet/runs/20260504T003011Z-p-mustang-post017-stock-readonly.md` | Serial-pinned read-only `adb shell` capture saved current Porcelain stock Android USB/Type-C/input state at `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-state/20260504T003011Z-p-mustang-post017-stock-readonly`; `SHA256SUMS` sha256 `f416b29ff918f88cf91b47a1221c3564edc91ead5176937061f6699ee566198d` |
| 2026-05-04T00:33:09Z | replication gate checker | ready, no phone run | `docs/d6-fleet/runs/20260504T003309Z-p-mustang-replication-gate-checker.md` | Added `scripts/check-p-mustang-replication-gate.sh`, a read-only wrapper over the USB evidence comparator that blocks candidate evidence matching the 017 split and returns ready-for-board-review only for actionable downstream/HID/input/`usb_comm_true` deltas |
| 2026-05-04T00:42:01Z | build-machine gate refresh | blocked, no phone run | `docs/d6-fleet/runs/20260504T004201Z-p-mustang-gate-refresh.md` | Refreshed `/home/ccheever/projects/expose-p-mustang-main` to source ref `848311dc41c12cd018a5ee67212e8bd2a9b83fea`; `bash -n` passed for the gate/comparator scripts; retained 017 evidence still returns `gate_result=BLOCKED_MATCHES_P_MUSTANG_017`, exit `3`, output sha256 `be270cf3f71bc918ab0e0d87ca4999cbd5b9c4a203d47d90a36a2836b6883b7f` |
| 2026-05-04T00:47:27Z | replication candidate scanner | ready, no phone run | `docs/d6-fleet/runs/20260504T004727Z-p-mustang-candidate-scanner.md` | Added `scripts/scan-p-mustang-replication-candidates.sh`, a read-only scanner that discovers Pixel marker-complete evidence and runs the existing gate; synthetic ready fixture returned exit `0`, synthetic blocked fixture returned exit `3`, and real build-machine retained evidence scan returned `NO_READY_CANDIDATES`, exit `3` |
| 2026-05-04T00:55:25Z | scanner reason column | ready, no phone run | `docs/d6-fleet/runs/20260504T005525Z-p-mustang-scanner-reason-column.md` | Updated the read-only scanner to print each candidate's `gate_reason`; synthetic ready/blocked exits remained `0`/`3`, and real build-machine retained evidence scan still returned `NO_READY_CANDIDATES`, exit `3`, with the blocked `014` reason shown inline |
| 2026-05-04T00:58:34Z | scanner reason parser fix | ready, no phone run | `docs/d6-fleet/runs/20260504T005834Z-p-mustang-scanner-reason-parser-fix.md` | Fixed scanner field parsing so `gate_reason` values containing `=` remain intact; post-fix build-machine scan preserved `usb_comm=true` and still returned `NO_READY_CANDIDATES`, exit `3` |
| 2026-05-04T01:02:21Z | D6 completion auditor | ready, no phone run | `docs/d6-fleet/runs/20260504T010221Z-p-mustang-d6-completion-auditor.md` | Added `scripts/audit-p-mustang-d6-completion.sh`, a read-only LLP 0120 completion audit for future Porcelain claims; current retained 017 evidence returns `FAIL_D6_INCOMPLETE`, with no downstream/HID/input and no P-MUSTANG rootfs/reproduction manifest |
| 2026-05-04T01:09:13Z | controlled replication audit path | ready, no phone run | `docs/d6-fleet/runs/20260504T010913Z-p-mustang-replication-audit-path.md` | Updated the blocked controlled-replication capsule to require the replication gate and D6 completion auditor before any future Porcelain D6 claim; `bash -n`/`diff --check` passed and current build-machine retained 017 audit still returns `FAIL_D6_INCOMPLETE`, exit `3` |
| 2026-05-04T01:11:13Z | Green MAX77759 wrapper monitor | still blocked | `docs/d6-fleet/runs/20260504T011113Z-p-mustang-green-wrapper-monitor.md` | Reviewed P-GREEN's build-only MAX77759 `init_boot` wrapper package from commit `2c6bdb2`; it adds a future attended Green artifact but is not phone-approved and provides no candidate evidence for Porcelain; current P-MUSTANG scanner still returns `NO_READY_CANDIDATES`, exit `3` |
| 2026-05-04T01:14:10Z | D6 evidence-path auditor | ready, no phone run | `docs/d6-fleet/runs/20260504T011410Z-p-mustang-d6-evidence-path-auditor.md` | Strengthened `scripts/audit-p-mustang-d6-completion.sh` so every manifest `yes` gate also needs an existing evidence path; synthetic keyboard-positive fixture still fails without a P-MUSTANG rootfs bundle, and current retained 017 returns `FAIL_D6_INCOMPLETE` with `gap_count=30` |
| 2026-05-04T01:16:33Z | P-MUSTANG rootfs bundle audit | host-side prep, D6 still blocked | `docs/d6-fleet/runs/20260504T011633Z-p-mustang-rootfs-bundle-audit.md` | Built and reviewed a Porcelain-targeted metadata-rootfs bundle; reviewer returned `PASS` with `pass_count=38`, but the D6 auditor over retained 017 still returned `FAIL_D6_INCOMPLETE` with `gap_count=29`; stock Android read-only check returned `adb_state=device`, `sys.boot_completed=1` |
| 2026-05-04T01:22:11Z | Green MAX77759 artifact intake | ready gate prep, still blocked | `docs/d6-fleet/runs/20260504T012211Z-p-mustang-green-max77759-artifact-intake.md` | Filled the blocked Porcelain replication capsule with exact P-GREEN host-only MAX77759 artifact paths/hashes and source refs; build-machine scanner still returned `NO_READY_CANDIDATES`, so P-MUSTANG remains parked until a reviewed Green phone result passes the gate and the board assigns replication |
| 2026-05-04T01:28:16Z | MAX77759 intake checker | ready, current gate blocked | `docs/d6-fleet/runs/20260504T012816Z-p-mustang-max77759-intake-checker.md` | Added `scripts/check-p-mustang-max77759-intake.sh`, a read-only build-machine checker that validates the Green MAX77759 artifact hashes, reviews the P-MUSTANG rootfs bundle, runs the replication scanner, and reports `BLOCKED_NO_READY_GREEN_CANDIDATE` until a real candidate appears; synthetic downstream+HID/input fixture returned `READY_FOR_BOARD_REVIEW_NOT_PHONE_APPROVAL` |
| 2026-05-04T01:33:54Z | Green MTP-only monitor | blocked, no phone run | `docs/d6-fleet/runs/20260504T013354Z-p-mustang-green-mtp-monitor.md` | Consumed P-GREEN's passive USB inventory showing Green is present as MTP-only but absent from ADB/fastboot; P-MUSTANG intake checker still returns `BLOCKED_NO_READY_GREEN_CANDIDATE`, so Porcelain remains parked |
| 2026-05-04T01:35:24Z | intake checker status file | ready, no phone run | `docs/d6-fleet/runs/20260504T013524Z-p-mustang-intake-status-file.md` | Extended `scripts/check-p-mustang-max77759-intake.sh` with `--status-file`; build-machine wrote `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/probe-evidence/p-mustang-max77759-intake-status.txt` with `intake_result=BLOCKED_NO_READY_GREEN_CANDIDATE` |
| 2026-05-04T01:41:13Z | Green qualification-chain monitor | blocked, no phone run | `docs/d6-fleet/runs/20260504T014113Z-p-mustang-green-qualification-chain-monitor.md` | Rechecked the build-machine cable state after Green was moved back to the Linux host: Green is still USB/sysfs-only as `18d1:4ee1`, absent from ADB/fastboot, the P-GREEN qualification chain dry-run returns `DRY_RUN_BLOCKED_USB_ONLY`, and the P-MUSTANG intake status remains `BLOCKED_NO_READY_GREEN_CANDIDATE` |

## Risks

- Serial/host: `build-machine` has multiple attached phones; every command must pin `58160DLCQ001ZL`.
- Recovery: 017 temporarily flashed `init_boot_b`; stock restore completed successfully.
- Display: D3 visible display is attended evidence, not yet part of a completed D6 shell.
- Input: powered-hub downstream keyboard is the open question for this run.
- Storage: no destructive D6 rootfs work is authorized on Pixel.
- Recovery: 014 and 017 required manual Power+Volume Down before stock `init_boot_b` restore; assume future P-MUSTANG no-handoff probes need the same operator action.

## Operator Actions Needed

- No pending P-MUSTANG operator action. Keep Porcelain on stock Android as the controlled Pixel evidence unit.
