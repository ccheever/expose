# P-LAVENDER: Pixel 10a Lavender

Updated: 2026-05-04T02:34:18Z
Agent: Codex P-LAVENDER lane

## Current State

- Device: Pixel 10a Lavender
- Serial: `5B281JEA315841`
- Host: `build-machine`
- Active slot: `_a` from Android property; fastboot current-slot `b` in pre-unlock bootloader capture
- Stock baseline: `google/stallion/stallion:16/BD6A.251031.001.A4/14430399:user/release-keys`
- D-level reached: stock Android admission, official restore proof, host-only Pixel 10a smoke artifacts, guarded qualification wrappers, and a reviewed host-side D6 rootfs bundle staged; no D6 probes authorized
- Risk role: hardware-diversity-after-admission
- Restore path: official `CP1A.260405.005` factory image restore wrapper passed review; post-restore stock/bootloader captures still pending
- Last known state: restored stock `CP1A.260405.005` booted far enough to expose Pixel MTP; ADB is not enabled/authorized after wipe

## Current Blocker

P-LAVENDER has passed stock Android identity capture, bootloader-side locked
baseline, unlock confirmation, and matching official Pixel 10a factory-image
restore proof. Host-only build work has staged a Pixel 10a source-built
common/GKI `boot.img` candidate, a `stallion` `init_boot` wrapper candidate,
and a guarded post-restore qualification chain. Host-only work has also staged
and reviewed a P-LAVENDER D6 metadata-rootfs bundle. Those artifacts have not
run on hardware. The latest lane status check passed artifact hash checks and
stopped at `DRY_RUN_BLOCKED_USB_ONLY`: Lavender is visible as Pixel MTP but
absent from ADB and fastboot. P-LAVENDER still cannot run D6 probes or custom
images because post-restore stock Android and bootloader recaptures are
incomplete and ADB is not enabled/authorized after the wipe. It also must not
inherit `mustang` assumptions from the Pixel 10 Pro XL lanes because Pixel 10a
is `stallion` with Tensor G4 / `zumapro` on current evidence.

## Next Work

- Next unattended: no phone work while P-LAVENDER is MTP-only; use `scripts/watch-p-lavender-lane-status.sh` for read-only polling, optionally with `--status-change-command` on an audio-capable host, and keep the D6 manifest template/audit path current.
- Next semi-attended: enable/authorize USB debugging on the restored phone, or enter bootloader with Power + Volume Down, then use `ANDROID_SERIAL=5B281JEA315841 FASTBOOT_SERIAL=5B281JEA315841 ./scripts/recapture-p-lavender-post-restore-state.sh --execute`.
- Next attended: capture post-restore stock Android and post-restore bootloader state; only after those pass, consider the guarded `ANDROID_SERIAL=5B281JEA315841 FASTBOOT_SERIAL=5B281JEA315841 ./scripts/run-p-lavender-postrestore-qualification-chain.sh --execute` smoke chain.
- Next post-restore qualification: `docs/d6-fleet/runs/20260504T001900Z-p-lavender-postrestore-qualification-smoke.md`, blocked until post-restore Android/bootloader captures exist and the active slot is captured immediately before the run.
- Next aggressive/sacrificial: none until admission, restore proof, and qualification smoke pass.
- Work explicitly not worth repeating: Pixel 10 Pro XL `mustang` D4 probes, `mustang` restore assumptions, destructive writes, or any stage0 boot image before Pixel 10a stock and restore facts exist.

## Evidence

| Time | Label | Result | Evidence path | Notes |
| --- | --- | --- | --- | --- |
| 2026-05-03T23:27:19Z | initial lane inventory | admission-blocked | `docs/d6-fleet/lanes/p-lavender.md` | Inventory file created before any phone command; serial/product/restore remain unknown. |
| 2026-05-03T23:29:51Z | `p-lavender-stock-admission-001` capsule | queued | `docs/d6-fleet/runs/20260503T232951Z-p-lavender-stock-admission.md` / `scripts/capture-pixel-10a-stock-admission.sh` | Read-only transport identity capture is prepared; blocked on P-GREEN's active build-machine claim. |
| 2026-05-03T23:29:51Z | Pixel 10a stock-findings LLP | draft | `llp/0135-pixel-10a-initial-stock-findings.research.md` | Public codename/build reports recorded as hypotheses; device-specific facts remain pending. |
| 2026-05-03T23:33:42Z | `p-lavender-stock-admission-001` | positive | `/home/ccheever/expose-build/firmware/pixel-10a/stock-state/20260503T233342Z-p-lavender-admission-final` / `docs/d6-fleet/runs/20260503T232951Z-p-lavender-stock-admission.md` | Serial `5B281JEA315841`, product `stallion`, Tensor G4 / `zumapro`, stock `BD6A.251031.001.A4`, locked/green boot state captured. |
| 2026-05-03T23:36:56Z | `p-lavender-bootloader-baseline-001` capsule | queued-semi-attended | `docs/d6-fleet/runs/20260503T233656Z-p-lavender-bootloader-baseline.md` | Prepared but not run while operator is away; requires an intentional bootloader cycle before restore proof. |
| 2026-05-04T00:07:24Z | `p-lavender-official-restore-source-001` | positive source and checksum staging | `docs/d6-fleet/runs/20260503T234347Z-p-lavender-official-restore-source.md` / `/home/ccheever/expose-build/firmware/pixel-10a/restore-images/20260503T234154Z-official-stallion-bd6a.251031.001.a4` | Official Google factory/OTA URLs and SHA-256 values found for stock `BD6A.251031.001.A4`, day-one `CP1A.260305.018`, and latest listed `CP1A.260405.005`; current stock factory and full OTA images are fully downloaded and verified on `build-machine`. |
| 2026-05-04T00:08:57Z | `p-lavender-unlock-restore-proof` capsule | queued attended | `docs/d6-fleet/runs/20260504T000857Z-p-lavender-unlock-restore-proof.md` / `/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-bd6a.251031.001.a4-factory-7420a527` | Factory zip unpacked with full SHA verification; `android-info.txt` requires `stallion`, bootloader `stallion-16.4-14387552`, and baseband `g5400i-250922-251029-B-14352203`, matching stock Android properties. |
| 2026-05-04T00:15:44Z | `p-lavender-stock-initboot-component-analysis` | positive host-side stock analysis | `docs/d6-fleet/runs/20260504T001544Z-p-lavender-stock-initboot-component-analysis.md` / `/home/ccheever/expose-build/images/pixel-init-boot-stock-component-analysis-20260504T001544Z` | Stock `init_boot.img` ramdisk has `/init`, `snapuserd_ramdisk`, `toolbox_ramdisk`, `snapuserd.rc`, and `build.prop`; ramdisk `init` and `snapuserd_ramdisk` differ from system binaries. No phone command or D6 probe was run. |
| 2026-05-04T00:19:00Z | `p-lavender-postrestore-qualification-smoke` capsule | blocked-prepared | `docs/d6-fleet/runs/20260504T001900Z-p-lavender-postrestore-qualification-smoke.md` | Defined the future Pixel 10a qualification smoke gate with serial pinning and updated it after restore proof to require the `CP1A.260405.005` stock `init_boot` restore hash `2c1c639318b8c06436444f47fa01d2b51107ab2a7f230fc28963f628f3fcbcea`; no command is authorized until post-restore captures exist and the active slot is captured. |
| 2026-05-04T00:25:11Z | `p-lavender-unlock-restore-attempt` | partial; blocked on physical recovery | `docs/d6-fleet/runs/20260504T002511Z-p-lavender-unlock-restore-attempt.md` / `/home/ccheever/expose-build/firmware/pixel-10a/bootloader-state/20260504T002511Z-p-lavender-pre-unlock-locked` / `/home/ccheever/expose-build/firmware/pixel-10a/factory-images/stallion-cp1a.260405.005-factory-3ad1a9c1` | Pre-unlock bootloader review passed: `stallion`, serial `5B281JEA315841`, `unlocked=no`, slot `b`, bootloader `stallion-16.4-14791556`, baseband `g5400i-251201-260127-B-14784805`. `fastboot flashing unlock` returned OKAY, then the device disappeared from ADB/fastboot. Matching `CP1A.260405.005` factory bundle is verified and staged; restore was not run. |
| 2026-05-04T00:44:08Z | `p-lavender-stock-restore-proof` | positive restore proof; post-restore ADB blocked | `docs/d6-fleet/runs/20260504T004408Z-p-lavender-stock-restore-proof.md` / `/home/ccheever/expose-build/firmware/pixel-10a/restore-runs/20260504T004408Z` | After operator unlock confirmation, fastboot reported `unlocked=yes`; the guarded restore wrapper flashed official `CP1A.260405.005` and review passed with `pass_count=16`, `gap_count=0`. Phone rebooted and is visible as Pixel MTP, but USB debugging is not enabled/authorized, so post-restore stock and bootloader captures remain pending. |
| 2026-05-04T01:19:00Z | `p-lavender-host-artifact-review` | positive host-only build/static review; phone still blocked | `docs/d6-fleet/runs/20260504T011900Z-p-lavender-host-artifact-review.md` / `/home/ccheever/expose-build/firmware/pixel-10a/probe-images/p-lavender-common-gki-builtin-initramfs-poll-handoff-001` / `/home/ccheever/expose-build/images/p-lavender-init-boot-wrapper-handoff-storage-smoke-001` | Built and staged a Pixel 10a source-built common/GKI boot candidate (`boot.img` sha256 `168b03e15c4dc1fdaa71c245a16a1345a38bd1a1dc219b24026f508edd3886d2`) and a `stallion` init_boot wrapper (`init_boot.img` sha256 `71def6cff76f862913aa66ca51843c72b1344dacf8e5b2feff14b9f606ef3b07`). No phone command was run; P-LAVENDER remained MTP-only. |
| 2026-05-04T02:04:54Z | `p-lavender-qualification-chain-dry-run` | blocked-usb-only; hashes pass | `docs/d6-fleet/runs/20260504T020454Z-p-lavender-qualification-chain-dry-run.md` / `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-qualification-chain-runs/20260504T020454Z` | Dry run from a clean build-machine worktree verified `boot.img`, probe `init_boot.img`, and stock `init_boot.img` hashes, then stopped with `DRY_RUN_BLOCKED_USB_ONLY`; USB sysfs sees `path=4-2 vendor=18d1 product_id=4ee1 serial=5B281JEA315841 manufacturer=Google product_name=Pixel 10a`, while ADB and fastboot do not see Lavender. |
| 2026-05-04T02:05:40Z | guarded post-restore recapture/qualification helpers | positive guardrail update; no phone run | `scripts/recapture-p-lavender-post-restore-state.sh` / `scripts/run-p-lavender-postrestore-qualification-chain.sh` / `scripts/review-p-lavender-qualification-smoke.sh` | The recapture helper serial-pins `5B281JEA315841` and can capture authorized-ADB stock state plus unlocked bootloader state, or bootloader-only state if the operator enters fastboot. The chain helper remains dry-run by default and gates the staged smoke on passing post-restore recapture evidence. |
| 2026-05-04T02:10:32Z | `p-lavender-lane-status-checker` | blocked-usb-only; hashes pass | `docs/d6-fleet/runs/20260504T021032Z-p-lavender-lane-status-checker.md` / `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-status/p-lavender-status-20260504T021032Z.txt` | Added and ran a read-only lane status checker. It reported `lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER`, `next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader`, no ADB/fastboot target, USB sysfs MTP-only target on path `4-2`, and passing hashes for the staged source `boot.img`, probe `init_boot.img`, and stock restore `init_boot.img`. |
| 2026-05-04T02:12:28Z | `p-lavender-rootfs-bundle-audit` | host rootfs review pass; D6 audit fail | `docs/d6-fleet/runs/20260504T021228Z-p-lavender-rootfs-bundle-audit.md` / `/home/ccheever/expose-build/firmware/pixel-10a/d6-rootfs-bundles/20260504T021228Z-p-lavender-d6-metadata-rootfs-audit` | Built and reviewed a non-destructive P-LAVENDER metadata-rootfs bundle for `/expose-metadata/d6`: review `pass_count=38`, `gap_count=0`, `result=PASS`. The P-LAVENDER D6 audit with that bundle still fails as expected with `pass_count=2`, `gap_count=29`, `audit_result=FAIL_D6_INCOMPLETE`; no phone storage write is approved. |
| 2026-05-04T02:16:44Z | `p-lavender-storage-layout-static` | static facts recorded; no write approval | `docs/d6-fleet/runs/20260504T021644Z-p-lavender-storage-layout-static.md` | Retained admission and pre-unlock bootloader captures show `metadata -> /dev/block/sda10`, `userdata -> /dev/block/sda34`, `super -> /dev/block/sda33`, `partition-size:metadata=0x4000000`, and non-slotted `metadata`/`userdata`/`super`. The apparent `20260504T004635Z-p-lavender-post-restore-stock` directory is incomplete and does not close post-restore recapture. |
| 2026-05-04T02:28:03Z | `p-lavender-lane-status-watcher` | ready, baseline blocked | `docs/d6-fleet/runs/20260504T022803Z-p-lavender-lane-status-watcher.md` / `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-status-watch/20260504T022803Z` | Added `scripts/watch-p-lavender-lane-status.sh`, a read-only polling wrapper around the lane checker. Build-machine one-iteration verification exited `3` at the expected baseline with `lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER`, `recapture_result=DRY_RUN_USB_ONLY`, `qualification_result=DRY_RUN_BLOCKED_USB_ONLY`, and `next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader`; no phone commands beyond dry-run/status checks. |
| 2026-05-04T02:30:32Z | D6 manifest template | ready, expected audit failure | `docs/d6-fleet/runs/20260504T023032Z-p-lavender-d6-manifest-template.md` / `docs/d6-fleet/templates/p-lavender-d6-claimed-run.manifest.template` | Added a P-LAVENDER claimed-run manifest template. Build-machine audit with the reviewed rootfs bundle returns `FAIL_D6_INCOMPLETE`, `pass_count=6`, `gap_count=25`: lane/serial/product identity, USB comparator execution, and rootfs bundle review pass, but Lavender still lacks every on-phone D6 proof gate. |
| 2026-05-04T02:34:18Z | D6 audit in lane status | ready, current gate blocked | `docs/d6-fleet/runs/20260504T023418Z-p-lavender-d6-audit-status.md` / `/home/ccheever/expose-build/firmware/pixel-10a/p-lavender-status-watch/20260504T023418Z` | Extended `scripts/check-p-lavender-lane-status.sh` and `scripts/watch-p-lavender-lane-status.sh` so status output includes the D6 audit result. Build-machine verification still reports `lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER`, `qualification_result=DRY_RUN_BLOCKED_USB_ONLY`, `d6_audit_result=FAIL_D6_INCOMPLETE`, and `d6_audit_gap_count=25`. |

## Risks

- Serial/host: `build-machine` has multiple attached phones; all target commands must pin `5B281JEA315841`.
- Recovery: official `CP1A.260405.005` factory restore proof passed; post-restore capture proof still needs ADB authorization or bootloader entry.
- Transport: restored phone is MTP-only from the host perspective; USB debugging must be enabled/authorized before Android captures.
- Boot artifacts: staged Pixel 10a boot artifact is public common/GKI source only; no Pixel 10a Tensor G4 device-kernel source tree has been proven.
- Display: product is `stallion`, platform `zumapro`, GPU properties `mali`; no `mustang` display path should be assumed.
- Input: USB role behavior may differ from `mustang`; no powered-hub or keyboard probe is authorized before restore proof.
- Storage: retained pre-restore/pre-unlock facts show non-slotted `metadata` at `0x4000000` bytes and stock `/dev/block/by-name` mapping, and a host-side P-LAVENDER metadata-rootfs bundle is staged/reviewed. No Pixel 10a storage write target is approved and no metadata/userdata write is authorized.
