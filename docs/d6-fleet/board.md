# D6 Fleet Board

Updated: 2026-05-03T23:35:06Z
Operator status: away

## Resource Claims

| Resource | Holder | Lane | Since | Expires | Operation | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| operator | none | - | - | - | - | - |
| this-mac-usb | none | - | - | - | - | - |
| build-machine-adb-server | Codex P-LAVENDER | P-LAVENDER | 2026-05-03T23:32:38Z | 2026-05-03T23:47:38Z | `p-lavender-stock-admission-001` read-only stock admission | `docs/d6-fleet/runs/20260503T232951Z-p-lavender-stock-admission.md` |
| build-machine-fastboot | Codex P-LAVENDER | P-LAVENDER | 2026-05-03T23:32:38Z | 2026-05-03T23:47:38Z | `p-lavender-stock-admission-001` transport inventory only | `docs/d6-fleet/runs/20260503T232951Z-p-lavender-stock-admission.md` |
| build-machine-usb-silver | none | - | - | - | - | - |
| build-machine-usb-p-mustang | none | - | - | - | - | - |
| build-machine-usb-p-green | none | - | - | - | - | - |
| build-machine-usb-p-lavender | Codex P-LAVENDER | P-LAVENDER | 2026-05-03T23:32:38Z | 2026-05-03T23:47:38Z | `p-lavender-stock-admission-001` read-only stock admission | `docs/d6-fleet/runs/20260503T232951Z-p-lavender-stock-admission.md` |
| windows-bench-usb | Codex N-PINK | N-PINK | 2026-05-03T23:29:00Z | 2026-05-03T23:59:00Z | `n-pink-stock-usb-oracle-001` no-flash stock USB oracle | `docs/d6-fleet/runs/20260503T232953Z-n-pink-stock-usb-oracle-001.md` |
| powered-hub-keyboard | none | - | - | - | - | - |
| sacrificial-installed-boot | none | - | - | - | - | - |
| metadata-destructive-write | none | - | - | - | - | - |
| nothing-destructive-write | none | - | - | - | - | - |
| pixel-destructive-write | none | - | - | - | - | - |

## Lane Status

| Lane | Agent | Risk role | State | Last evidence | Next unattended | Next attended | Blocker |
| --- | --- | --- | --- | --- | --- | --- | --- |
| N-CLEAR | Codex N-CLEAR | integration | active-static | `docs/d6-unattended-completion-audit-2026-05-03.md` note 16 / `docs/d6-fleet/lanes/n-clear.md` | source-backed RM69260/SDM side-effect analysis after BL-scale closure | display probe only after a named candidate + capsule; keyboard/rootfs only after visible text | Nothing display scanout still not visible; hub keyboard topology is attended; D6 metadata write lacks sign-off |
| N-SILVER | Codex N-SILVER lane | controlled-evidence | blocked/static | `docs/nothing-phone-4a-pro-silver-rm69260-acm-run-log.md` | source review of RM69260 post-kickoff/frame-accounting gap and latest plane-meta target | one-variable Silver display run only after board claim, capsule, and transport recovery/confirmation | RM69260 first-frame commits latch but no sustained VSYNC/FPS/`num_bl_frames`; Silver may need physical recovery after packet-DCS instability |
| N-PINK | Codex N-PINK | sacrificial | active-oracle | `docs/d6-fleet/runs/20260503T232652Z-n-pink-windows-ready-001.md` | no-flash stock Android USB oracle `docs/d6-fleet/runs/20260503T232953Z-n-pink-stock-usb-oracle-001.md` | installed `boot_a`, hub-from-start, service-tool, EDL, and first metadata writes need operator presence or explicit semi-attended approval | Pink is recovery-ready on stock Android/ADB; no same-boot control or D6 display/input/rootfs proof |
| P-MUSTANG | unassigned | controlled-evidence | blocked | `docs/d6-fleet/runs/20260503T223738Z-p-mustang-stockrole-durable-016.md` | static/source analysis for a different host-role trigger or hardware switch route | source-backed successor only | Powered-hub attach reaches PD, but stock Type-C source/host trigger still leaves USB in device mode |
| P-GREEN | Codex P-GREEN | sacrificial-after-admission | admission-blocked-semi-attended | `docs/d6-fleet/runs/20260503T233414Z-p-green-qualification-smoke.md` | review other Pixel lane results for a post-admission sacrificial delta | bootloader capture, unlock, restore proof, then qualification smoke | bootloader-side baseline / restore proof |
| P-LAVENDER | Codex P-LAVENDER | hardware-diversity-after-admission | admission-capturing | `docs/d6-fleet/runs/20260503T232951Z-p-lavender-stock-admission.md` | read-only stock admission in progress | USB debugging / bootloader confirmation if not visible | serial/product / restore proof |

## Proposed Phone Runs

| Priority | Lane | Attention | Label | Capsule | Resource needs | Proof | Disproof |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | N-PINK | unattended | `n-pink-stock-usb-oracle-001` | `docs/d6-fleet/runs/20260503T232953Z-n-pink-stock-usb-oracle-001.md` | `windows-bench-usb` | copied stock Android USB/Type-C oracle bundle reports `status=passed` for serial `003163628001520` with no hub move and no flash | ADB unavailable, wrong serial, stock capture fails, or any physical/operator action required |
| 2 | P-LAVENDER | unattended if already ADB-visible; semi-attended if prompts are needed | `p-lavender-stock-admission-001` | `docs/d6-fleet/runs/20260503T232951Z-p-lavender-stock-admission.md` | `build-machine-adb-server`, `build-machine-usb-p-lavender`; `build-machine-fastboot` only if already-visible fastboot reads are needed | actual Pixel 10a serial/product, stock fingerprint/build, slot suffix, boot properties, display size/density, and evidence path | absent/unauthorized/offline transport, indistinguishable unknown Pixel target, product mismatch, or any screen/operator prompt |
