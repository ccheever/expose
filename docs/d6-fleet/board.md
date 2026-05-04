# D6 Fleet Board

Updated: 2026-05-04T02:53:09Z
Operator status: away

## Resource Claims

| Resource | Holder | Lane | Since | Expires | Operation | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| operator | none | - | - | - | - | - |
| this-mac-usb | none | - | - | - | - | - |
| build-machine-adb-server | Codex P-GREEN | P-GREEN | 2026-05-04T02:44:09Z | 2026-05-04T06:44:09Z | unattended post-restore recapture/qualification supervisor, idle until Green transport appears | `docs/d6-fleet/runs/20260504T024409Z-p-green-unattended-transport-supervisor.md` |
| build-machine-fastboot | Codex P-GREEN | P-GREEN | 2026-05-04T02:44:09Z | 2026-05-04T06:44:09Z | unattended post-restore recapture/qualification supervisor, idle until Green transport appears | `docs/d6-fleet/runs/20260504T024409Z-p-green-unattended-transport-supervisor.md` |
| build-machine-usb-silver | none | - | - | - | - | - |
| build-machine-usb-p-mustang | none | - | - | - | - | - |
| build-machine-usb-p-green | Codex P-GREEN | P-GREEN | 2026-05-04T02:44:09Z | 2026-05-04T06:44:09Z | unattended post-restore recapture/qualification supervisor, idle while MTP-only | `docs/d6-fleet/runs/20260504T024409Z-p-green-unattended-transport-supervisor.md` |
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
| N-CLEAR | Codex N-CLEAR | integration | sdm-refresh-buffer-closed/stock-recovered | `docs/d6-fleet/runs/20260504T023842Z-n-clear-sdm-refresh-buffer-static.md` | source/static only: map an exact stock ColorManager/AIQE/ABC/DPPS/LTM/histogram payload or enabled state to a live property/blob, or prove the selected boot-chain/catalog keeps that surface absent; no Clear phone work on refresh/framebuffer/fd-lifetime/repaint without a new source-backed variable | display probe only after a named next candidate/capsule; keyboard/rootfs only after repeatable visible text | Run `155` briefly reached `frame_count=2` while the foreground fd was live, but no display text or sustained `num_bl_frames` was proven; static review closes SDM refresh/framebuffer/fd-lifetime and explains the post-close drop as expected cleanup |
| N-SILVER | Codex N-SILVER lane | controlled-evidence | blocked/transport-capsule-ready | `docs/d6-fleet/runs/20260504T024831Z-n-silver-qdcm-color-assets-static.md` | source review only; jitter/dynamic-clock, broad DSPP/LTM/color blobs, and direct QDCM hex/XML-as-DRM-blob writes are closed without live properties or generated stock PP payloads; `151` remains blocked pending transport recovery/confirmation | run the `151` capsule only after board claim, operator presence, and transport recovery/confirmation | Silver transport may need recovery after packet-DCS instability; RM69260 first-frame 120 path still lacks sustained VSYNC/FPS/`num_bl_frames`, command-DMA frame accounting, panel brightness, or visible text |
| N-PINK | Codex N-PINK | sacrificial | ready-attended/status-clean | `docs/d6-fleet/runs/20260504T020156Z-n-pink-lane-status-checker.md` | run/refine read-only lane status checks or continue metadata/rootfs target preparation only; no phone work unattended | run staged volatile keyboard shell candidate `f164df10c587d9b99fe024bd5ab138c58bac704dd3b40448ec9133368b2eeaf8` to test whether visible display and physical USB keyboard shell input coexist in an installed `boot_a` powered-hub topology | Built-in display text is photo-proven, volatile shell-session image hash matches on Windows and stale pollers are clear; D6 still lacks keyboard shell input, rootfs write/readback, reboot/power-cycle proof, and non-operator reproduction |
| P-MUSTANG | Codex P-MUSTANG | controlled-evidence | blocked/wait-green-usb-only | `docs/d6-fleet/runs/20260504T024421Z-p-mustang-build-machine-audio-watch.md` / `green_next_operator_action=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader` | keep Porcelain stock; use `scripts/watch-p-mustang-build-machine-status.sh --sync-remote` from an audio-capable Mac for build-machine polling plus local `say`, or use `scripts/watch-p-mustang-lane-status.sh --check-device` directly on build-machine; keep the D6 manifest template ready for a future board-approved replication | none on Porcelain; next risky Pixel USB variable remains P-GREEN until a reviewed source-backed candidate passes the gate and board assigns P-MUSTANG replication | 017 reproduced c450/desired host plus xHCI/root hubs and normal orientation, but no downstream `1-1`/`2-1`, no HID/input, and no positive `usb_comm capable true`; Green is currently USB-only/MTP and needs ADB authorization or manual bootloader entry before recapture/qualification/MAX77759 phone evidence |
| P-GREEN | Codex P-GREEN | sacrificial-after-admission | restore-reviewed/mtp-only-supervisor-running | `docs/d6-fleet/runs/20260504T024409Z-p-green-unattended-transport-supervisor.md` / `pid=1192482` / `lane_status=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER` | supervisor is running on build-machine and remains read-only while MTP-only, then starts the allowed recapture/qualification action when ADB or fastboot appears | enable/authorize USB debugging, or manually enter bootloader and leave Green connected | Green is physically connected as MTP-only (`18d1:4ee1`, serial `63180DLCQ000AN`) but absent from ADB/fastboot; post-restore recaptures and qualification are missing |
| P-LAVENDER | Codex P-LAVENDER | hardware-diversity-after-admission | blocked/usb-only-watcher-ready | `docs/d6-fleet/runs/20260504T025048Z-p-lavender-unattended-supervisor-ready.md` / `scripts/supervise-p-lavender-postrestore-unattended.sh` | keep read-only watcher running; the Lavender supervisor is ready but must not launch while P-GREEN owns shared build-machine ADB/fastboot claims unless the board records a handoff | enable/authorize USB debugging or enter bootloader, then capture post-restore Android and bootloader state before deciding whether to run the staged smoke | Pixel 10a smoke/rootfs artifacts review clean and `metadata` is now the draft storage-planning target, but post-unlock-button polling still saw Lavender as MTP-only (`18d1:4ee1`, serial `5B281JEA315841`) and absent from ADB/fastboot; post-restore Android/bootloader recaptures, immediate active-slot capture, and all real D6 gates are missing |

## Proposed Phone Runs

| Priority | Lane | Attention | Label | Capsule | Resource needs | Proof | Disproof |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | N-PINK | attended | `n-pink-current-keyboard-shell-volatile-001` | `docs/d6-fleet/runs/20260504T013951Z-n-pink-volatile-keyboard-shell-run-capsule.md` | `operator`, `windows-bench-usb`, `sacrificial-installed-boot`, `powered-hub-keyboard` | image SHA `f164df10c587d9b99fe024bd5ab138c58bac704dd3b40448ec9133368b2eeaf8`, `ExpectedProbeResult=Fastboot`, stock restore hash, camera evidence of Expose shell text, and on-screen `STATUS`/`MARK PINKD6`/`READMARK`/`DONE` keyboard input | no keyboard input on-screen, display regression, wrong serial, restore failure, or recovery beyond stock `boot_a` restore |
| 2 | N-SILVER | attended / blocked pending transport | `d6-silver-drm-rm69260-mode120-svblscale-acm-151` | `docs/d6-fleet/runs/20260504T021702Z-n-silver-svblscale-run-capsule.md` | `operator`, `build-machine-usb-silver`, `build-machine-fastboot`, `build-machine-adb-server` | boot SHA `9fa128c2dd3de3759761a49e232c4385b63e683101d7bd8e5f9fe2fee143d4e8`, `sv_bl_scale=65535` property id nonzero, target atomic success, RM/Cesta held, and at least one missing display-start signal improves | Silver absent/unrecovered, hash mismatch, unqualified phone command, `sv_bl_scale` missing/write fail, extra display variable, or no improvement over first-frame 120 baseline |
