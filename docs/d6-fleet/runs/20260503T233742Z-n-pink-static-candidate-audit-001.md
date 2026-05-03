# 20260503T233742Z N-PINK Static Candidate Audit 001

Lane: `N-PINK`
Attention: unattended
Status: passed

## Capsule

- `lane_id`: `N-PINK`
- `attention_class`: unattended
- `device`: no phone access; static filesystem audit only
- `host`: local Mac
- `topology`: none
- `artifact_root`: `/Users/ccheever/expose-build/probes/nothing-4a-pro`
- `writes`: documentation only
- `restore`: none
- `proof`: candidate inventory below names boot image hashes, provenance state, and gating status
- `disproof`: missing candidate directories, hash mismatch against manifests, or a documented ready-to-run D6 image already present
- `board_claims`: none
- `cross_lane_dependency`: uses N-PINK readiness and rootfs-target docs only; does not consume phone resources

## Inputs

- Latest N-PINK readiness review: `/Users/ccheever/expose-build/firmware/nothing-4a-pro/pink-windows-bench-review/20260503T232935Z`
- Current Pink stock restore image from that review: `stock_boot_a.sha256=ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87`; `stock_init_boot_a.sha256=2c062e4af85a0a755dc0d82b63644e5cc29fc119fb7d31220555f4147f3db1e0`
- Rootfs target decision: `docs/nothing-rootfs-target-decision.md`, still `Draft (awaiting Charlie sign-off before any S1b destructive write)`
- Pink stock USB oracle: `docs/d6-fleet/runs/20260503T232953Z-n-pink-stock-usb-oracle-001.md`

## Manifest-Backed Current-Stock Candidates

These boot images were built from the same Pink readback stock `boot_a` hash that the 2026-05-03 readiness review expects (`ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87`). They are suitable as provenance references, but none is a complete D6 attempt.

| Label | Boot SHA-256 | Repo state | Notes |
| --- | --- | --- | --- |
| `bootimg-builtin-native-stage0-m9-pmsg-stock-layout-reboot-001-pink` | `0e2985a2348274dc1e58bafbce3b700648eedaf991afcba023ae23153ba5f087` | `1d14836f01720ab5fa095bc060390e1ed96fed76`, clean | PMSG/stock-layout probe; no display/input/rootfs D6 proof. |
| `bootimg-builtin-native-stage0-m9-pmsg-stock-layout-bootloader-001-pink` | `0e19f1197728ae70907c28f02b1605a5eae1b0bba65afce0dd8951ca7273e5f6` | `b8493db4c48c9a017e9211581a034ff015a5e2e9`, clean | Bootloader-exit variant; useful recovery/provenance reference only. |
| `bootimg-builtin-native-stage0-m10-usb-eud-bind-007-pink` | `278dc206b851a6e1cd03b76752dd15e96b425f99a3356ae9650a571040aa6891` | `706ddef7c6ed7469537dfac768ca47cee7ef7db3`, clean | USB/EUD bind experiment; does not solve current no-hub `ufp`/device posture. |
| `bootimg-persistent-boot-a-v0-data-marker-300-001-pink` | `79b0b1147c1ff8ea735406316c841939a7b635c011512c59830abd00e639dcaf` | `10d1a51e05849e05c56681cb1dbca8f04b53b211`, clean | Already passed installed `boot_a` flash/restore on 2026-04-29; still not display/input/rootfs D6. |

## Provenance Gaps

| Label | Boot SHA-256 | Gap | Disposition |
| --- | --- | --- | --- |
| `bootimg-d6-pink-rm69260-keyboard-host-001` | `404e1903c5a796a2c20148d5b4fefe076bc07ff92edc3239c1b4248e6fbd8ab2` | Manifest exists, but `repo_commit=unknown`, `repo_dirty=unknown`, and `stock_input_sha256=119191c2641ab69d329200b5af3046a03e0d25e85d7b7947ec667fe6ee7377d4` from the `2603231635` OTA boot image, not the current Pink readback hash. | Do not use as the next Pink installed run without a rebuild or explicit acceptance of the stock-input mismatch. |
| `bootimg-persistent-boot-a-pink-drm-kms-props-001` | `ce5f72f69877eaed0a39cca88cfe5962416e4cf7fe9d0d2b3dc76c424d21dff8` | No full manifest, but `native-init-inputs.txt` records a DRM/KMS props probe with no USB control and no durable same-boot telemetry. It already passed installed-mode recovery on 2026-04-29. | Historical safety proof only; not worth rerunning for D6. |
| `bootimg-d6-pink-rm69260-keyboard-host-evidence-001` | `73072f71a6e3585c4d42d184d67f1c8db117beee23a71854f77481929517572b` | Bare `boot.img`; no manifest found. | Rebuild before use. |
| `bootimg-d6-pink-rm69260-keyboard-host-evidence-003` | `69a71870ffb0a22deafdc30da5926c9a69509c7bba3ef8a8453d36f706d41885` | Bare `boot.img`; no manifest found. | Rebuild before use. |

## Destructive-Write Candidates

The `bootimg-d6-pink-metadata-write-test-*` images are not acceptable first S1b inputs in their current form. They are bare `boot.img` files with no adjacent manifest, and the metadata target is still awaiting sign-off.

| Label | Boot SHA-256 | Disposition |
| --- | --- | --- |
| `bootimg-d6-pink-metadata-write-test-001` | `3c1a09369bf4e039a4782d6785bc998320531e918c488ee43b2141d5c7fd6d32` | Blocked: no manifest and destructive metadata write not approved. |
| `bootimg-d6-pink-metadata-write-test-002` | `12dc03c763b10fcdecf996a64761da5c06d92dc4a95b322e3f514ed17ae51169` | Blocked: no manifest and destructive metadata write not approved. |
| `bootimg-d6-pink-metadata-write-test-003` | `3fd3b2bf6b4ddac698294cdd665438a6ac636f3f07015916acbf8abed0f49585` | Blocked: no manifest and destructive metadata write not approved. |
| `bootimg-d6-pink-metadata-write-test-004` | `9874dda7df80ff71e8bbb6939158888dc9ab77192c4f6b3a399ea5d01dce37ce` | Blocked: no manifest and destructive metadata write not approved. |

## Recommendation

Do not schedule another N-PINK phone run from the bare candidate images. The next useful unattended task is to prepare a fresh current-stock Pink rebuild/capsule, or explicitly select an already documented Clear-built D6 display image for an attended repeat of the transient Pink-visible path.

For S1b/rootfs, wait for the metadata target sign-off and a board `metadata-destructive-write` claim. The first destructive capsule must name the exact rebuilt `boot.img` hash, the current Pink stock restore hash `ff00a9bb6341ecfc4705e8a942e2b57d0b8077400262c174e6c8eb2e8e1adf87`, the metadata pre/post evidence plan, and the rollback path (`fastboot erase metadata` plus stock `boot_a` restore).
