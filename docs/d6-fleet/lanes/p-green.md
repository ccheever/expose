# P-GREEN: Pixel 10 Pro XL Green

Updated: 2026-05-04T01:17:00Z
Agent: Codex P-GREEN

## Current State

- Device: Pixel 10 Pro XL Green
- Serial: `63180DLCQ000AN` (box SN confirmed as ADB transport serial)
- Host: `build-machine`
- Active slot: `_b` after locked bootloader baseline; fastboot slot `b`
- Stock baseline: `google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys`
- D-level reached: admission, locked bootloader baseline, and reviewed official restore transcript; host-only MAX77759 boot and `init_boot` artifacts packaged; no D6 probe authorized on this physical unit
- Risk role: sacrificial-after-admission
- Restore path: official CP1A.260405.005 restore transcript reviewed PASS on this physical unit; post-restore stock Android and unlocked bootloader recaptures still pending
- Last known transport state: after restore, Green briefly appeared in ADB as `device` but never accepted shell; build-machine helper dry-run at 2026-05-04T01:14:54Z still reported `DRY_RUN_TARGET_ABSENT`

## Current Blocker

P-GREEN is not yet an active D6 probe lane because the post-restore stock
capture, post-restore unlocked bootloader capture, and qualification smoke have
not been completed for this physical unit. The unlock transition and official
restore transcript are reviewed as passing, but the phone must be reconnected
or manually placed in bootloader before the restore capsule can be fully closed.

## Next Work

- Next unattended: no further phone work while operator is away; continue host-side Pixel rootfs planning, wrapper review, and Green MAX77759 run-capsule preparation without touching the phone.
- Next semi-attended: reconnect Green after setup/USB-debugging authorization, or place it in bootloader manually, then run `scripts/recapture-p-green-post-restore-state.sh --execute` to capture post-restore stock and unlocked bootloader state.
- Next attended: after post-restore recaptures pass, run the qualification smoke; be ready for Power+Volume Down only if automatic stock `init_boot` restore does not return Android.
- Next aggressive/sacrificial: after admission and qualification, persistent `init_boot`, direct role/VBUS/xHCI, and early Pixel storage/rootfs experiments that Porcelain should not take.
- Candidate sacrificial handoff from P-MUSTANG: 017 classified the exact root-hubs/non-none-orientation/no-downstream split, so P-GREEN owns the next risky Pixel USB variable after admission: source-backed MAX77759 USB data-switch enablement through the TCPCI driver path.
- Work explicitly not worth repeating: copying P-MUSTANG evidence as proof, running D4 role probes before Green admission, or performing Pixel destructive rootfs work before the Pixel rootfs target decision is signed off and Green restore proof exists.

## Evidence

| Time | Label | Result | Evidence path | Notes |
| --- | --- | --- | --- | --- |
| 2026-05-03T23:27:11Z | initial lane inventory | blocked | `docs/d6-fleet/lanes/p-green.md` | Lane file created from LLP 0134; transport serial, stock baseline, and restore proof are still missing |
| 2026-05-03T23:29:23Z | stock admission capture | inventory | `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/stock-state/20260503T232923Z-p-green-admission-stock` | Confirmed serial `63180DLCQ000AN`, product `mustang`, Pixel 10 Pro XL, build `CP1A.260305.018`, slot property `_a`, locked/green boot state; `SHA256SUMS` sha256 `1e65df4c0547df50f88580d41ec1c827fdcf167475dd50db326bbee01ce5fd81` |
| 2026-05-03T23:31:00Z | staged factory compatibility check | inventory | `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273` | Staged bundle full-sha verified (`7d9d82730ac54306622ca666cd97cc13991a33c05983a9aa75b6b8d4d61f1ab1`); `android-info.txt` requires bootloader `deepspace-16.4-14791471` and baseband `g5400i-251201-260127-B-14784805`, matching Green stock Android properties |
| 2026-05-04T00:23:58Z | locked bootloader baseline | pass, semi-attended | `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/bootloader-state/20260504T002358Z-p-green-locked` | Reviewer returned `pass_count=35`, `gap_count=0`, `result=PASS`; fastboot product/serial `mustang` / `63180DLCQ000AN`, `unlocked=no`, `secure=yes`, slot `b`, expected bootloader/baseband, and partition sizes captured; returned to stock Android with `sys.boot_completed=1` at 2026-05-04T00:25:11Z |
| 2026-05-03T23:34:14Z | qualification smoke capsule | blocked | `docs/d6-fleet/runs/20260503T233414Z-p-green-qualification-smoke.md` | Prepared the first post-restore-proof smoke using the known Porcelain common/GKI + `init_boot` wrapper lane; blocked until bootloader baseline, unlock, and restore proof |
| 2026-05-03T23:37:56Z | P-MUSTANG 017 sacrificial handoff capsule | blocked | `docs/d6-fleet/runs/20260503T233756Z-p-green-vbus-rootdiag-handoff.md` | Prepared a P-GREEN-only future capsule for the Pixel 017 orientation/VBUS/root-port diagnostic if the board hands the risky follow-up from Porcelain to Green after admission and qualification |
| 2026-05-03T23:42:03Z | Pixel rootfs target decision draft | planning | `docs/pixel-rootfs-target-decision.md` | Draft names `metadata` as the leading D6 Pixel rootfs target but keeps destructive writes blocked until P-GREEN bootloader baseline, unlock, restore proof, pre-write fastboot partition-size capture, board claim, and sign-off |
| 2026-05-03T23:44:46Z | Pixel D6 metadata-rootfs host bundle | artifact | `/Users/ccheever/expose-build/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260503T234446Z-pixel-d6-metadata-rootfs` | Built by `scripts/build-pixel-d6-metadata-rootfs-bundle.sh`; payload 2,369,087 bytes, tar sha256 `a8fe13c87b339918abbac12a9572ad0938fa5d197cda479cb5bfac405fc33116`, `SHA256SUMS` sha256 `2a9f6592cb2c4cb7ee52fe40a9b7c890d564c0c86c864f18785d3201c3923ce5`; host-only artifact, no phone writes |
| 2026-05-03T23:48:13Z | unlock and restore-proof capsule | blocked | `docs/d6-fleet/runs/20260503T234813Z-p-green-unlock-restore-proof.md` | Prepared the attended sequence for locked baseline, `fastboot flashing unlock`, serial-pinned official CP1A.260405.005 restore, and post-restore stock/bootloader recapture; restore wrapper now pins `flash-all.sh` through a local fastboot wrapper |
| 2026-05-03T23:50:49Z | conditional MAX77759 USB-switch handoff | blocked | `docs/d6-fleet/runs/20260503T235049Z-p-green-max77759-usbsw-handoff.md` | Prepared a Green-only conditional capsule for the post-017 split where xHCI/root hubs and non-none orientation exist but no downstream hub/keyboard appears and kmsg lacks `usb_comm capable true`; blocked until P-MUSTANG 017 and all Green admission gates |
| 2026-05-03T23:54:09Z | restore-run reviewer | ready | `scripts/review-pixel-10-pro-xl-restore-run.sh` | Added a serial/product/checksum/transcript reviewer for the P-GREEN official restore proof; `bash -n` passed and a synthetic restore-run fixture returned `result=PASS` |
| 2026-05-03T23:57:19Z | Pixel D6 rootfs bundle reviewer | pass, host-side | `docs/d6-fleet/runs/20260503T235719Z-p-green-rootfs-bundle-review.md` | Added and ran `scripts/review-pixel-d6-metadata-rootfs-bundle.sh` against the staged bundle; reviewer returned `pass_count=38`, `gap_count=0`, `result=PASS`; no phone commands or destructive-write authorization |
| 2026-05-03T23:59:41Z | bootloader-state reviewer | ready | `docs/d6-fleet/runs/20260503T235941Z-p-green-bootloader-state-reviewer.md` | Added `scripts/review-pixel-10-pro-xl-bootloader-state.sh` for Green locked/unlocked bootloader bundles; `bash -n` passed and synthetic locked-baseline fixture returned `pass_count=35`, `gap_count=0`, `result=PASS`; unlock capsule now leaves pre-unlock capture in bootloader before `fastboot flashing unlock` |
| 2026-05-04T00:05:20Z | operator action queue | ready | `docs/d6-fleet/operator-action-log.md` | Split the Green operator queue into concrete baseline, unlock/restore, qualification-smoke, and powered-hub handoff actions with explicit preconditions and observation/button requirements |
| 2026-05-04T00:07:25Z | build-machine clean snapshot | staged | `/home/ccheever/projects/expose-p-green-main` | Staged committed `HEAD` on `build-machine` as `expose-p-green-main-20260504T000702Z` and updated the Green capsules to use the stable link; key reviewer/capture/restore scripts passed `bash -n`; no phone, ADB, or fastboot commands |
| 2026-05-04T00:09:41Z | P-MUSTANG 017 consumed | split classified | `docs/d6-fleet/runs/20260503T235049Z-p-green-max77759-usbsw-handoff.md` | P-MUSTANG 017 is `SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW`; Green MAX77759 handoff is no longer conditional on 017, but remains blocked on Green baseline/unlock/restore/qualification and a source-backed implementation |
| 2026-05-04T00:11:07Z | MAX77759 source plan | ready | `docs/d6-fleet/runs/20260504T001107Z-p-green-max77759-source-plan.md` | Primary Android source confirms TCPM calls the Maxim TCPCI callback that writes vendor USB-switch register `0x93=0x9`; first Green implementation must use the driver/regmap path, not raw userspace SPMI/register writes |
| 2026-05-04T00:14:17Z | MAX77759 diagnostic patch | applies | `scripts/kernel-patches/pixel-max77759-force-usb-comm-diagnostic.patch` | Added an unapplied source patch for the exact `android15-6.6-2025-10_r22` `tcpci_maxim_core.c`; `git apply --check` passed against the upstream file; no module, boot image, phone command, or approval to run yet |
| 2026-05-04T00:16:57Z | MAX77759 patched worktree | staged | `/home/ccheever/expose-build/kernel/worktrees/pixel-green-max77759-usbsw-20260504T001614Z` | Created a separate build-machine common-kernel worktree at `6eb5b2a8c46b`, applied the Green diagnostic patch, and saved applied diff sha256 `28ad864004a2fdcf331c7be4927bea6f20e8c4d57e32a1b2ad0828004305ab50`; no build or phone command |
| 2026-05-04T00:32:18Z | MAX77759 common/GKI build | build-only | `docs/d6-fleet/runs/20260504T002540Z-p-green-max77759-common-gki-build.md` | Thin disjoint Kleaf workspace built the patched common/GKI dist with `CONFIG_TYPEC_TCPCI_MAXIM=y` and `--extra_git_project common`; kernel release `6.6.102-android15-8-g6eb5b2a8c46b-dirty-ab14739656-4k`; `Image.lz4` sha256 `387519b273290945500068655a24ec4bacac4f5921d27d1f09abe07c15d6cd96`; string check found the diagnostic `force_usb_comm_capable` path; not phone-approved because Green still lacks unlock/restore proof and wrapper packaging |
| 2026-05-04T00:37:55Z | MAX77759 boot image packaging | build-only | `docs/d6-fleet/runs/20260504T003755Z-p-green-max77759-boot-image-packaging.md` | Combined the patched MAX77759 common/GKI config with the Pixel built-in-initramfs boot-image builder and `tcpci_maxim.force_usb_comm_capable=1`; `boot.img` sha256 `2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749`, `Image.lz4` sha256 `a00d95ea19f3392262ca561695cc74ef1f0e2bb31ae26f45798ae92964ca6d35`; config check found `CONFIG_INITRAMFS_SOURCE` and `CONFIG_TYPEC_TCPCI_MAXIM=y`; not phone-approved |
| 2026-05-04T00:45:35Z | unlock and official restore proof | restore-reviewed, recapture pending | `docs/d6-fleet/runs/20260504T004443Z-p-green-unlock-restore-proof-run.md` | Operator confirmed `fastboot flashing unlock`; fastboot then reported `unlocked=yes`; serial-pinned CP1A.260405.005 factory restore run `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/restore-runs/20260504T004535Z` reviewed `pass_count=16`, `gap_count=0`, `result=PASS`; Green was absent from ADB/fastboot by 2026-05-04T00:58:09Z, so post-restore stock and unlocked bootloader recaptures are still pending |
| 2026-05-04T01:01:26Z | MAX77759 init_boot wrapper packaging | build-only | `docs/d6-fleet/runs/20260504T010126Z-p-green-max77759-init-boot-wrapper-build.md` | Built future attended no-handoff wrapper `init_boot.img` sha256 `e49ff8b201c199c0a8c1d3ec95ad343380a083c2b4bd71d95a33bf769badf8d0`, paired with MAX77759 `boot.img` sha256 `2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749`; load list has 115 stock vendor_kernel_boot modules and the wrapper embeds 18 supplemental display/keyboard modules; not phone-approved until Green post-restore recaptures, qualification smoke, and attended hub claim pass |
| 2026-05-04T01:12:59Z | post-restore recapture helper | ready, dry-run absent | `docs/d6-fleet/runs/20260504T011259Z-p-green-postrestore-recapture-helper.md` | Added `scripts/recapture-p-green-post-restore-state.sh`; refreshed build-machine snapshot `/home/ccheever/projects/expose-p-green-main-20260504T011542Z` at commit `a190bc378be587e91a0d07f3db2ff5412847c650`; build-machine dry-run recorded `/home/ccheever/expose-build/firmware/pixel-10-pro-xl/post-restore-recapture-runs/20260504T011454Z` with `result=DRY_RUN_TARGET_ABSENT`; `--execute` will serial-pin Green and run the pending recaptures when the phone is reconnected/authorized or manually placed in bootloader |
| 2026-05-04T01:17:00Z | qualification smoke reviewer | ready | `docs/d6-fleet/runs/20260504T011700Z-p-green-qualification-smoke-reviewer.md` | Added `scripts/review-p-green-qualification-smoke.sh`; reviewer passed against a known-good Porcelain common/GKI smoke summary with Porcelain-specific expected serial/control prop (`pass_count=48`, `gap_count=0`, `result=PASS`); Green smoke remains blocked until post-restore recaptures pass |

## Risks

- Serial/host: `build-machine` hosts multiple phones; every command must pin `63180DLCQ000AN`.
- Recovery: official restore transcript passed, but post-restore stock/bootloader recaptures are still pending; custom probes and persistent writes are blocked until those recaptures and qualification smoke are complete.
- Display: P-GREEN inherits no D3 proof from Porcelain until reproduced on this unit.
- Input: P-GREEN should eventually take risky Pixel USB role/VBUS/xHCI work, but only after admission and qualification.
- Storage: Pixel rootfs target decision draft and host-side bundle exist; destructive metadata/userdata work remains blocked pending sign-off, P-GREEN restore proof, and pre-write fastboot partition-size capture.
