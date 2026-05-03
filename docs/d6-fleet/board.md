# D6 Fleet Board

Updated: 2026-05-03T23:49:11Z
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
| N-CLEAR | Codex N-CLEAR | integration | active-static | `docs/d6-unattended-completion-audit-2026-05-03.md` note 16 / `docs/d6-fleet/lanes/n-clear.md` | source-backed RM69260/SDM side-effect analysis after BL-scale closure | display probe only after a named candidate + capsule; keyboard/rootfs only after visible text | Nothing display scanout still not visible; hub keyboard topology is attended; D6 metadata write lacks sign-off |
| N-SILVER | Codex N-SILVER lane | controlled-evidence | blocked/static-built | `docs/d6-fleet/lanes/n-silver.md` (`149`/`150` artifacts) | source review of RM69260 post-kickoff/frame-accounting gap before spending Silver transport | one-variable Silver display run only after board claim, capsule, and transport recovery/confirmation | Current plane-metadata and dim-layer-clear boot images are built but not run; RM69260 first-frame commits latch without sustained VSYNC/FPS/`num_bl_frames`; Silver may need physical recovery after packet-DCS instability |
| N-PINK | Codex N-PINK | sacrificial | queued-attended | `docs/d6-fleet/runs/20260503T234030Z-n-pink-sgm-force-060c-repeat-camera.md` | none for the queued `060c` repeat; Windows artifact exists and SHA is verified | run `n-pink-sgm-force-060c-repeat-camera` with operator/camera capture; later gates cover hub, service-tool/EDL, and first metadata write | Attended repeat is queued, but no same-boot control or D6 display/input/rootfs proof exists yet |
| P-MUSTANG | Codex P-MUSTANG | controlled-evidence | blocked/artifact-ready | `docs/pixel-d4-direct-role-vbus-rootdiag-017-attended-wait-capsule.yaml` / MAX77759 USB-switch note / `scripts/analyze-pixel-017-durable-evidence.sh` | monitor Pixel lanes; no further unattended phone work before 017 | run 017 with operator hub move and possible manual bootloader recovery | 014 reaches xHCI/root hubs but no downstream hub; classify retained 017 bundle before any successor; MAX77759 USB data-switch enablement only if 017 proves root hubs/non-none orientation with no downstream |
| P-GREEN | Codex P-GREEN | sacrificial-after-admission | admission-blocked-semi-attended | `docs/d6-fleet/runs/20260503T233756Z-p-green-vbus-rootdiag-handoff.md` | monitor P-MUSTANG 017 result for a source-backed Green follow-up; no phone work unattended | bootloader capture, unlock, restore proof, qualification smoke, then possible 017 handoff | bootloader-side baseline / restore proof |
| P-LAVENDER | Codex P-LAVENDER | hardware-diversity-after-admission | restore-source-found | `docs/d6-fleet/runs/20260503T234347Z-p-lavender-official-restore-source.md` | complete or resume checksum staging of an official `stallion` restore bundle; no phone work unattended | bootloader capture, unlock, and restore proof | complete checksum-verified restore image / bootloader-side baseline / restore proof |

## Proposed Phone Runs

| Priority | Lane | Attention | Label | Capsule | Resource needs | Proof | Disproof |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | P-MUSTANG | attended | `pixel-d4-direct-role-vbus-rootdiag-017-attended-wait` | `docs/pixel-d4-direct-role-vbus-rootdiag-017-attended-wait-capsule.yaml` | `operator`, `build-machine-adb-server`, `build-machine-fastboot`, `build-machine-usb-p-mustang`, `powered-hub-keyboard`; maybe `metadata-destructive-write` depending active policy | retained `expose-pixel-d4-017-*` bundle shows orientation/source/host, downstream `1-1` or `2-1`, and HID/input | split or negative evidence names whether Type-C orientation/VBUS, C410/MAX77759 role, root-hub port state, or downstream connect remains divergent |
| 2 | N-PINK | attended | `n-pink-sgm-force-060c-repeat-camera` | `docs/d6-fleet/runs/20260503T234030Z-n-pink-sgm-force-060c-repeat-camera.md` | `operator`, `windows-bench-usb`, `sacrificial-installed-boot` | staged `060c` image hash matches `51a2195a634871545c5926c1ebf50ced0da6fa4fa84187634667ed94fab74f83`; wrapper review passes with `probe_fastboot_ok=True` and `restore_boot_ok=True`; camera/operator evidence states whether Expose rainbow/text appeared and duration | no visible panel state, wrong serial, wrapper/review failure, stock restore failure, or any recovery action |
