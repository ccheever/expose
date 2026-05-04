# N-CLEAR: Nothing Phone (4a) Pro Clear

Updated: 2026-05-04T00:38:24Z
Agent: Codex N-CLEAR lane

## Current State

- Device: Nothing Phone (4a) Pro Clear
- Serial: `00339362A001843`
- Host: this Mac when attached
- Active slot: `_a` in latest recorded stock returns
- Stock baseline: `Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys`
- D-level reached: attended D4 keyboard/shell semantics are proven in the manual hub topology; built-in-display text is not proven
- Risk role: integration
- Restore path: temporary `fastboot boot` lane normally returns to bootloader or stock Android; use serial-pinned `fastboot -s 00339362A001843 reboot` for normal return and `fastboot -s 00339362A001843 erase metadata` for the approved metadata-target recovery path if a future D6 metadata write is performed
- Last known good state: stock Android on slot `_a` after Clear ACM dim-layer-clear display probe `148`

## Current Blocker

N-CLEAR is the fastest Nothing integration lane because temporary boot, same-boot ACM/HID control, manual powered-hub keyboard input, metadata staging, and stock recovery are all strong on this unit. D6 is still blocked because the RM69260 display path has not produced visible on-device text, the successful keyboard path requires a manual cable move to the powered hub and physical typing, and the D6 metadata rootfs write remains gated on explicit approval.

## Next Work

- Next unattended: use the upgraded `drm-panel-feature-inventory` diagnostic to confirm whether `SDE_DSPP_AIQE_AI_SCALER_V1` is exposed on Clear and, if it carries a nonzero DRM blob, recover the full blob from retained kmsg/ACM/PMSG chunks. Only build an AI-scaler display-write candidate after that live property and stock-shaped 1968-byte payload are proven.
- Next semi-attended: a serial-pinned no-hub ACM display-classification run only after the candidate, capsule, board claim, and shared lock are written, with automatic stock/fastboot recovery and retained evidence.
- Next attended: once display text is repeatable, combine the visible text loop with staged keyboard shell-session artifact `199` in the manual hub topology; first D6 metadata write requires the rootfs sign-off checkbox.
- Next aggressive/sacrificial: none for Clear by default; move installed-boot/destructive experiments to `N-PINK` unless the board explicitly promotes Clear.
- Work explicitly not worth repeating: generic KMS tuple/mode/format sweeps; plane-only/no-modeset commits; fbcon/VT attempts; idle-PC, reset-panel-feature, `vm_request_state`, CWB teardown, 144-to-120 DFPS, first-frame 120 refresh, vid-on/brightness replay, SyncPoints fence offsets, HWEvents/SDM events, DisplayEarlyWakeUp, NotifyExpectedPresent, bridge/post-enable, `bpp_mode=1`, `bl_scale=1024`, or `dim_layer_v1=0` unchanged; keyboard enumeration proofs without added display/rootfs value.

## Evidence

| Time | Label | Result | Evidence path | Notes |
| --- | --- | --- | --- | --- |
| 2026-05-02T09:31:06Z | Clear D4 keyboard evdev `195` | positive, attended | `docs/nothing-d4-clear-keyboard-ssusb-evdev-195-capsule.yaml` | Manual switch to powered hub captured real key events. |
| 2026-05-02T10:25:25Z | Clear D4 display/keyboard command `197` | partial, attended | `docs/nothing-d4-clear-keyboard-ssusb-display-command-197-capsule.yaml` | Combined DRM pre-open with keyboard command path, but display text remained absent. |
| 2026-05-03T10:41:47Z | Clear D6 prewrite baseline | positive, unattended capture | `docs/nothing-rootfs-target-decision.md` | Metadata is 64 MiB; stock fingerprint and fastboot baseline captured. |
| 2026-05-03T11:16:36Z | Nothing D6 metadata rootfs bundle | positive, build-only | `docs/nothing-rootfs-target-decision.md` | 2,368,975-byte non-destructive bundle staged; write not approved. |
| 2026-05-03T22:24:56Z | Clear ACM BL-scale `147` | negative, recovered | `docs/d6-unattended-completion-audit-2026-05-03.md` | `bl_scale=1024` accepted and live RM/Cesta state held, but no visible scanout evidence. |
| 2026-05-03T23:51:36Z | Clear ACM dim-layer-clear `148` | negative, recovered | `docs/d6-fleet/runs/20260503T235010Z-n-clear-dimlayer-clear-acm-148.md` | `dim_layer_v1=0` accepted on CRTC `164` and live RM/Cesta state held, but `num_bl_frames`, VSYNC, FPS/frame count, command-DMA frame fields, and visible text stayed absent. |
| 2026-05-04T00:38:24Z | AIQE panel-feature inventory retention | positive, build-only | `src/phase0/nothing-builtin-init/payload/expose-tool.c` | `drm-panel-feature-inventory` now writes a self-contained DRM property report and emits full panel-feature blob chunks for retained AIQE/property evidence; AArch64 payload compiles with and without PMSG evidence. |

## Risks

- Serial/host: Clear must use serial `00339362A001843`; verify it is physically attached to this Mac before any `adb` or `fastboot`.
- Recovery: temporary boots are well exercised, but metadata writes change Android FBE state and require explicit rootfs sign-off plus a recovery bundle.
- Display: the active blocker is below accepted KMS, live video-engine enablement, expected-present, early-wakeup, bridge/post-enable, bpp, and BL-scale side effects.
- Input: proven keyboard path requires physical Mac-to-powered-hub movement; it is attended until a validated switch rig exists.
- Storage: metadata is the selected D6 target, but the first destructive S1b write is not authorized yet.
