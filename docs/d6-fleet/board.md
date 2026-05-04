# D6 Fleet Board

Updated: 2026-05-04T00:19:00Z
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
| N-CLEAR | Codex N-CLEAR | integration | active-static | `docs/d6-fleet/runs/20260503T235010Z-n-clear-dimlayer-clear-acm-148.md` | source/static review after closing `dim_layer_v1=0` as accepted-but-insufficient | display probe only after a named candidate + capsule; keyboard/rootfs only after visible text | Nothing display scanout still not visible; hub keyboard topology is attended; D6 metadata write lacks sign-off |
| N-SILVER | Codex N-SILVER lane | controlled-evidence | blocked/static-built | `docs/d6-fleet/lanes/n-silver.md` (`149`/`150` artifacts) | source review of RM69260 post-kickoff/frame-accounting gap before spending Silver transport | one-variable Silver display run only after board claim, capsule, and transport recovery/confirmation | Current plane-metadata and dim-layer-clear boot images are built but not run; RM69260 first-frame commits latch without sustained VSYNC/FPS/`num_bl_frames`; Silver may need physical recovery after packet-DCS instability |
| N-PINK | Codex N-PINK | sacrificial | queued-attended | `docs/d6-fleet/runs/20260503T234030Z-n-pink-sgm-force-060c-repeat-camera.md` | none for the queued `060c` repeat; Windows artifact exists and SHA is verified | run `n-pink-sgm-force-060c-repeat-camera` with operator/camera capture; later gates cover hub, service-tool/EDL, and first metadata write | Attended repeat is queued, but no same-boot control or D6 display/input/rootfs proof exists yet |
| P-MUSTANG | Codex P-MUSTANG | controlled-evidence | blocked/split-classified | `docs/d6-fleet/runs/20260503T235219Z-p-mustang-direct-role-vbus-rootdiag-017.md` / analyzer verdict `SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW` | monitor P-GREEN admission and keep Porcelain stock; no further P-MUSTANG phone work before a new source-backed variable | none on Porcelain; next risky Pixel USB variable belongs on P-GREEN after admission | 017 reproduced c450/desired host plus xHCI/root hubs and normal orientation, but no downstream `1-1`/`2-1`, no HID/input, and no positive `usb_comm capable true` |
| P-GREEN | Codex P-GREEN | sacrificial-after-admission | admission-blocked-semi-attended | `docs/d6-fleet/runs/20260503T233756Z-p-green-vbus-rootdiag-handoff.md` | P-MUSTANG 017 now points to source-backed MAX77759 USB data-switch follow-up; no phone work unattended | bootloader capture, unlock, restore proof, qualification smoke, then possible MAX77759 USB-switch handoff | bootloader-side baseline / restore proof |
| P-LAVENDER | Codex P-LAVENDER | hardware-diversity-after-admission | restore-proof-blocked/static-ready | `docs/d6-fleet/runs/20260504T001900Z-p-lavender-postrestore-qualification-smoke.md` / `docs/d6-fleet/runs/20260504T001544Z-p-lavender-stock-initboot-component-analysis.md` | no phone work unattended; staged `stallion` restore bundle, stock `init_boot` analysis, and blocked post-restore smoke gate are ready | run attended bootloader baseline, unlock, and restore proof capsule before any Pixel 10a artifact build/run | bootloader-side baseline / unlock transition / physical restore proof / Pixel 10a artifact review |

## Proposed Phone Runs

| Priority | Lane | Attention | Label | Capsule | Resource needs | Proof | Disproof |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | N-PINK | attended | `n-pink-sgm-force-060c-repeat-camera` | `docs/d6-fleet/runs/20260503T234030Z-n-pink-sgm-force-060c-repeat-camera.md` | `operator`, `windows-bench-usb`, `sacrificial-installed-boot` | staged `060c` image hash matches `51a2195a634871545c5926c1ebf50ced0da6fa4fa84187634667ed94fab74f83`; wrapper review passes with `probe_fastboot_ok=True` and `restore_boot_ok=True`; camera/operator evidence states whether Expose rainbow/text appeared and duration | no visible panel state, wrong serial, wrapper/review failure, stock restore failure, or any recovery action |
