# 20260504T104950Z N-CLEAR SGM Metadata Rootfs Brightness Shell 014

Lane: `N-CLEAR`
Attention: build-only completed; future attended / destructive run required
Status: built / not run / waiting for operator

## Capsule

- `device`: Clear Nothing Phone (4a) Pro, serial `00339362A001843`
- `artifact_label`: `bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-brightness-shell-014`
- `probe_label`: `d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-brightness-shell-014`
- `artifact_path`: `/Users/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-brightness-shell-014`
- `orchestrator_path`: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260504T110340Z-d6-clear-rm69260-keyboard-shell-sgm-metadata-rootfs-brightness-shell-014-orchestrator`
- `readback_artifact`: `bootimg-d6-clear-metadata-rootfs-checkpoint-readback-durable-hosttrace-003`
- `operator_keyboard_commands`: `STATUS`, `MARK CLEARD6`, `READMARK`, `DONE`
- `operator_availability`: unavailable/asleep as of `2026-05-04T10:57:05Z`; no phone run may start until the operator returns and fresh board claims are held

## Build Result

Unattended build `20260504T110340Z` passed on `expose-builder-pixel` and was
copied back to this Mac. No phone command, temporary boot, fastboot action, or
metadata write was run for `014`.

- `boot_img_sha256`: `781c7054b2fc9bef6e79ee420827cc9814417f64fcb98492db579d3939ab49b8`
- `payload_tool_sha256`: `631b3fa4c7df32f2d66992480b2073a7229bc370345a198f17270d1b59b8bb60`
- `payload_rc_sha256`: `d31ecb413d2467dc53314fcd5dfb52668711fc36573f734ddd0c67f7ffa37feb`
- `source_tool_sha256`: `761ddce78d2aada1939e67e888f43ab40317e41cc6f75931bb540eba60439e40`
- `replacement_kernel_sha256`: `c9d82355583afc47a58ec457cc63763a3df7f144b695f1d67e121a484f5f9fff`
- `kernel_marker`: `KBUILD_BUILD_HOST=expose-d6-kbd-brshell014`
- `repo_commit`: `d1ede7a1538c7ea7f1fdba43b2cc345e0878b609`
- `repo_dirty`: `yes`

## Delta From 013

Run `013` proved the corrected D6 shell wrapper used XR24, but the shell still
failed at `setplane_commit errno=13`. Its primer evidence showed the preceding
visible-D3 candidate committed through the `target-atomic-child-nonblock` path
with `fb_format=XR24` and `brightness=16383`.

Run `014` keeps the working USB/HID shell path and changes only the D6 shell
display request: the shell wrapper now submits the full connector/CRTC/plane
atomic test and commit with the same RM connector brightness property as the
primer before falling back to the plane-only/legacy paths.

## Proof Target

Positive D6 evidence requires visible `EXPOSE D6 SHELL`, echoed physical
keyboard commands, durable transcript/result files for the typed commands,
marker update to `CLEARD6`, rootfs persistence under `/metadata/d6`, and stock
Android or fastboot recovery.

Disproof is useful if the shell display remains blocked with
`brightness_set=1 brightness=16383` in the atomic path, because that closes the
nearest difference between the successful primer and failed shell commit.
