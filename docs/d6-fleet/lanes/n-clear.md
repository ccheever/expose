# N-CLEAR: Nothing Phone (4a) Pro Clear

Updated: 2026-05-04T01:13:32Z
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
- Last known good state: stock Android on slot `_a` after serial-pinned recovery from AIQE inventory run `151`

## Current Blocker

N-CLEAR is the fastest Nothing integration lane because temporary boot, same-boot ACM/HID control, manual powered-hub keyboard input, metadata staging, and stock recovery are all strong on this unit. D6 is still blocked because the RM69260 display path has not produced visible on-device text, the successful keyboard path requires a manual cable move to the powered hub and physical typing, and the D6 metadata rootfs write remains gated on explicit approval. Passive AIQE inventory run `151` recovered to stock Android, but it returned no ACM bytes and no shell-readable pstore; durable replacement artifact `152` is staged to persist the report under `/metadata/aconfig` on the next run.

## Next Work

- Next unattended: run staged durable passive AIQE inventory artifact `152` after a fresh board claim and lock, then recover `/metadata/aconfig/expose-clear-d3-aiqe-inventory-*` from stock Android.
- Next semi-attended: no-hub ACM display-classification run only after the live AIQE property/blob is proven and a named candidate plus capsule are written.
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
| 2026-05-04T00:47:34Z | AIQE panel-feature inventory artifact `151` | positive, build-only | `docs/d6-fleet/runs/20260504T004734Z-n-clear-aiqe-inventory-artifact.md` | Passive inventory artifact staged on builder and Mac from commit `848311d`; `boot.img` sha256 `27f7b09bee95c4d83fb0007a4f90a7832e4ba4edcf14094d31a2ae871bfda9df`. |
| 2026-05-04T00:55:35Z | AIQE panel-feature inventory run `151` | inconclusive, recovered | `docs/d6-fleet/runs/20260504T005535Z-n-clear-aiqe-inventory-run-151.md` | Runner saw fastboot handoff and host serial `/dev/cu.usbmodem2101`, but ACM read `0` bytes, `status`/`reboot` writes failed, and no AIQE property report was recovered; Clear reappeared in fastboot and returned to stock Android via serial-pinned reboot. |
| 2026-05-04T01:13:32Z | Durable AIQE inventory artifact `152` | positive, build-only | `docs/d6-fleet/runs/20260504T011332Z-n-clear-aiqe-inventory-durable-artifact-152.md` | Replacement artifact staged from commit `6eb1aba`; `boot.img` sha256 `e4a65f3b54a780d4df8e526cc00c09fb983990136faf76541ffa1da936284b90`; payload writes report copies to `/metadata/aconfig/expose-clear-d3-aiqe-inventory-*`. |

## Risks

- Serial/host: Clear must use serial `00339362A001843`; verify it is physically attached to this Mac before any `adb` or `fastboot`.
- Recovery: temporary boots are well exercised, but metadata writes change Android FBE state and require explicit rootfs sign-off plus a recovery bundle.
- Display: the active blocker is below accepted KMS, live video-engine enablement, expected-present, early-wakeup, bridge/post-enable, bpp, and BL-scale side effects.
- Input: proven keyboard path requires physical Mac-to-powered-hub movement; it is attended until a validated switch rig exists.
- Storage: metadata is the selected D6 target, but the first destructive S1b write is not authorized yet.
