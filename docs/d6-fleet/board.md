# D6 Fleet Board

Updated: 2026-05-04T00:39:27Z
Operator status: operator-away/unattended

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
| N-PINK | Codex N-PINK | sacrificial | active-build | `docs/d6-fleet/runs/20260504T002214Z-n-pink-current-sgm-force-060c-repeat-camera.md` | rebuild/stage a current-stock keyboard-host or shell-session candidate from the photo-proven `060c` display shape; no phone work unattended | next Pink phone run should test whether visible display and USB keyboard input can coexist in an installed `boot_a` hub/keyboard topology | Built-in display text is now photo-proven attended; D6 still lacks keyboard shell input, rootfs persistence/readback, power-cycle proof, and non-operator reproduction |
| P-MUSTANG | Codex P-MUSTANG | controlled-evidence | blocked/split-classified | `docs/d6-fleet/runs/20260504T003309Z-p-mustang-replication-gate-checker.md` / 017 analyzer verdict `SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW` | keep Porcelain stock; monitor P-GREEN restore/qualification/MAX77759 result; use `scripts/check-p-mustang-replication-gate.sh` before any board review of Porcelain replication | none on Porcelain; next risky Pixel USB variable remains P-GREEN until a reviewed source-backed candidate passes the gate and board assigns P-MUSTANG replication | 017 reproduced c450/desired host plus xHCI/root hubs and normal orientation, but no downstream `1-1`/`2-1`, no HID/input, and no positive `usb_comm capable true`; Green still lacks restore proof and a phone-run MAX77759 result |
| P-GREEN | Codex P-GREEN | sacrificial-after-admission | admission-blocked-semi-attended | `docs/d6-fleet/runs/20260503T233756Z-p-green-vbus-rootdiag-handoff.md` | P-MUSTANG 017 now points to source-backed MAX77759 USB data-switch follow-up; no phone work unattended | bootloader capture, unlock, restore proof, qualification smoke, then possible MAX77759 USB-switch handoff | bootloader-side baseline / restore proof |
| P-LAVENDER | Codex P-LAVENDER | hardware-diversity-after-admission | restore-proof-blocked/static-ready | `docs/d6-fleet/runs/20260504T001900Z-p-lavender-postrestore-qualification-smoke.md` / `docs/d6-fleet/runs/20260504T001544Z-p-lavender-stock-initboot-component-analysis.md` | no phone work unattended; staged `stallion` restore bundle, stock `init_boot` analysis, and blocked post-restore smoke gate are ready | run attended bootloader baseline, unlock, and restore proof capsule before any Pixel 10a artifact build/run | bootloader-side baseline / unlock transition / physical restore proof / Pixel 10a artifact review |

## Proposed Phone Runs

| Priority | Lane | Attention | Label | Capsule | Resource needs | Proof | Disproof |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | N-PINK | attended | next Pink keyboard/display installed drill | TBD capsule | `operator`, `windows-bench-usb`, `sacrificial-installed-boot`, likely `powered-hub-keyboard` | exact current-stock boot image hash, `ExpectedProbeResult`, stock restore hash, camera evidence of Expose text, and keyboard/HID/input evidence or typed shell transcript | no keyboard/HID/input, display regression, wrong serial, restore failure, or recovery beyond stock `boot_a` restore |
