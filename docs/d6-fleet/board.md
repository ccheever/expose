# D6 Fleet Board

Updated: 2026-05-04T01:32:19Z
Operator status: away

## Resource Claims

| Resource | Holder | Lane | Since | Expires | Operation | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| operator | none | - | - | - | - | - |
| this-mac-usb | none | - | - | - | - | - |
| build-machine-adb-server | none | - | - | - | - | - |
| build-machine-fastboot | none | - | - | - | - | - |
| build-machine-usb-silver | none | - | - | - | - | - |
| build-machine-usb-p-mustang | none | - | - | - | - | - |
| build-machine-usb-p-green | none | - | - | - | - | - |
| build-machine-usb-p-lavender | none | - | - | - | - | - |
| windows-bench-usb | none | - | - | - | - | - |
| powered-hub-keyboard | none | - | - | - | - | - |
| sacrificial-installed-boot | none | - | - | - | - | - |
| metadata-destructive-write | none | - | - | - | - | - |
| nothing-destructive-write | none | - | - | - | - | - |
| pixel-destructive-write | none | - | - | - | - | - |

## Lane Status

| Lane | Agent | Risk role | State | Last evidence | Next unattended | Next attended | Blocker |
| --- | --- | --- | --- | --- | --- | --- | --- |
| N-CLEAR | Codex N-CLEAR | integration | active-static | `docs/d6-fleet/runs/20260503T235010Z-n-clear-dimlayer-clear-acm-148.md` | run or stage upgraded passive panel-feature inventory to prove whether the AIQE scaler property/blob is live before any write candidate | display probe only after a named candidate + capsule; keyboard/rootfs only after visible text | Nothing display scanout still not visible; hub keyboard topology is attended; D6 metadata write lacks sign-off |
| N-SILVER | Codex N-SILVER lane | controlled-evidence | blocked/static-built | `docs/d6-fleet/lanes/n-silver.md` (`149`/`150` artifacts) | source review of RM69260 post-kickoff/frame-accounting gap before spending Silver transport | one-variable Silver display run only after board claim, capsule, and transport recovery/confirmation | Current plane-metadata and dim-layer-clear boot images are built but not run; RM69260 first-frame commits latch without sustained VSYNC/FPS/`num_bl_frames`; Silver may need physical recovery after packet-DCS instability |
| N-PINK | Codex N-PINK | sacrificial | ready-attended | `docs/d6-fleet/runs/20260504T003413Z-n-pink-current-keyboard-host-build-001.md` | static review or shell-session build preparation only; no phone work unattended | run staged keyboard-host candidate `2ac80bfce668446df8e3c60dd466a43bd833772ce7dcf7b77de1527a4877ba26` to test whether visible display and USB keyboard/input-device evidence coexist in an installed `boot_a` hub/keyboard topology | Built-in display text is photo-proven and current-stock keyboard-host image is staged; D6 still lacks keyboard shell input, rootfs persistence/readback, power-cycle proof, and non-operator reproduction |
| P-MUSTANG | Codex P-MUSTANG | controlled-evidence | blocked/split-classified | `docs/d6-fleet/runs/20260504T004201Z-p-mustang-gate-refresh.md` / gate result `BLOCKED_MATCHES_P_MUSTANG_017` | keep Porcelain stock; monitor P-GREEN restore/qualification/MAX77759 result; use `scripts/check-p-mustang-replication-gate.sh` before any board review of Porcelain replication | none on Porcelain; next risky Pixel USB variable remains P-GREEN until a reviewed source-backed candidate passes the gate and board assigns P-MUSTANG replication | 017 reproduced c450/desired host plus xHCI/root hubs and normal orientation, but no downstream `1-1`/`2-1`, no HID/input, and no positive `usb_comm capable true`; Green still lacks restore proof and a phone-run MAX77759 result |
| P-GREEN | Codex P-GREEN | sacrificial-after-admission | restore-reviewed/mtp-only-recapture-pending | `docs/d6-fleet/runs/20260504T013219Z-p-green-mtp-only-passive-usb.md` | no phone work while Green is MTP-only; host-side MAX77759 and rootfs artifacts are staged/reviewed | enable/authorize USB debugging or manually enter bootloader, then capture post-restore stock Android and unlocked bootloader state before qualification smoke | Green is physically connected as MTP-only (`18d1:4ee1`, serial `63180DLCQ000AN`) but absent from ADB/fastboot; post-restore recaptures and qualification are missing |
| P-LAVENDER | Codex P-LAVENDER | hardware-diversity-after-admission | restore-proof-positive/adb-auth-blocked | `docs/d6-fleet/runs/20260504T004408Z-p-lavender-stock-restore-proof.md` | no phone work unattended while restored phone is MTP-only; wait for ADB authorization or physical bootloader entry | enable/authorize USB debugging or enter bootloader, then capture post-restore Android and bootloader state before Pixel 10a artifact review | post-restore ADB/bootloader recaptures missing / Pixel 10a artifact review missing |

## Proposed Phone Runs

| Priority | Lane | Attention | Label | Capsule | Resource needs | Proof | Disproof |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | N-PINK | attended | `n-pink-current-keyboard-host-001` | `docs/d6-fleet/runs/20260504T003413Z-n-pink-current-keyboard-host-build-001.md` | `operator`, `windows-bench-usb`, `sacrificial-installed-boot`, likely `powered-hub-keyboard` | image SHA `2ac80bfce668446df8e3c60dd466a43bd833772ce7dcf7b77de1527a4877ba26`, `ExpectedProbeResult=Fastboot`, stock restore hash, camera evidence of Expose text, and keyboard/HID/input-device evidence | no keyboard/HID/input-device evidence, display regression, wrong serial, restore failure, or recovery beyond stock `boot_a` restore |
