# P-LAVENDER: Pixel 10a Lavender

Updated: 2026-05-04T00:19:00Z
Agent: Codex P-LAVENDER lane

## Current State

- Device: Pixel 10a Lavender
- Serial: `5B281JEA315841`
- Host: `build-machine`
- Active slot: `_a` from Android property; fastboot current-slot still pending
- Stock baseline: `google/stallion/stallion:16/BD6A.251031.001.A4/14430399:user/release-keys`
- D-level reached: stock Android admission identity captured; no D6 probes authorized
- Risk role: hardware-diversity-after-admission
- Restore path: official current-build factory/OTA images checksum-staged, factory bundle unpacked, and stock `init_boot` components analyzed; no physical restore proof
- Last known good state: stock Android ADB-visible on `build-machine`, locked/green verified boot, `flash_locked=1`

## Current Blocker

P-LAVENDER has passed stock Android identity capture and official Pixel 10a
factory/OTA checksum staging, but it still cannot run D6 probes, flashing, or
destructive storage work until bootloader-side state, unlock transition, and a
functional restore path are recorded. It also must not inherit `mustang`
assumptions from the Pixel 10 Pro XL lanes because Pixel 10a is `stallion` with
Tensor G4 / `zumapro` on current evidence.

## Next Work

- Next unattended: no phone work; keep restore capsule and staged `stallion` bundle ready for the next attended window.
- Next semi-attended: `docs/d6-fleet/runs/20260503T233656Z-p-lavender-bootloader-baseline.md` only when the operator accepts a controlled bootloader cycle before restore proof.
- Next attended: `docs/d6-fleet/runs/20260504T000857Z-p-lavender-unlock-restore-proof.md` for bootloader baseline, unlock, and first restore proof.
- Next post-restore qualification: `docs/d6-fleet/runs/20260504T001900Z-p-lavender-postrestore-qualification-smoke.md`, blocked until restore proof passes and a Pixel 10a-specific artifact is built/reviewed.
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
| 2026-05-04T00:19:00Z | `p-lavender-postrestore-qualification-smoke` capsule | blocked-prepared | `docs/d6-fleet/runs/20260504T001900Z-p-lavender-postrestore-qualification-smoke.md` | Defined the future Pixel 10a qualification smoke gate with serial pinning, stock `init_boot` restore hash `09bc564f9f01937a41debbfff0c960b6c899af2b547fce86d82b5e30934f2b26`, and a hard block on any command until bootloader baseline, unlock, restore proof, and Pixel 10a artifact review exist. |

## Risks

- Serial/host: `build-machine` has multiple attached phones; all target commands must pin `5B281JEA315841`.
- Recovery: official current-build factory/OTA images are checksum-staged and the factory bundle is unpacked on `build-machine`, but no physical restore proof exists yet.
- Display: product is `stallion`, platform `zumapro`, GPU properties `mali`; no `mustang` display path should be assumed.
- Input: USB role behavior may differ from `mustang`; no powered-hub or keyboard probe is authorized before restore proof.
- Storage: no storage layout or rootfs target decision exists for Pixel 10a.
