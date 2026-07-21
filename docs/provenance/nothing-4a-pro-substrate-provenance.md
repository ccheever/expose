# Nothing Phone (4a) Pro — Bootstrap Substrate Provenance

**Purpose:** Pins the load-bearing external evidence for LLP 0137's factual
spine (required by LLP 0137 SS"Dated closure and pivot gate").
**Date:** 2026-07-21
**Pinned display decision:** `docs/nothing-phone-4a-pro-display-path-decision.md`
at blob `5194f97e55648d3b8834926d006cfca44d8d1b1f`

## Stock build and kernel identities

- Device: Nothing Phone (4a) Pro (lanes N-CLEAR / N-SILVER / N-PINK per LLP
  0126; serial-pinning rules apply).
- Stock OS at capture: stock Android 16 fingerprint on slot `_a` (the
  post-run reversion target; see the pinned display decision, Clear runs).
- Source-built stock-KMI kernel marker: `kleaf@expose-d1b-stockkmi-display-001`
  (Path B); module closure 170 requested / 170 loaded / 0 failed, including
  `drm_display_helper.ko`, `msm_drm.ko`, `qti_amoled_ecm.ko`, `goodix_fp.ko`.
- Panel: RM69260 BOE 1260x2800 video mode (`connector 62`, `CRTC 164`,
  primary plane `86`); `msm_drm.ko` requires its `dsi_display0=...rm69260...`
  module parameter (Silver `024` closure).
- Builder artifact root:
  `/home/ccheever/expose-build/probes/nothing-4a-pro/bootimg-d1b-vendor-display-closure-stockkmi-handoff-001-silver/`;
  evidence
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T045224Z-d1b-vendor-display-closure-stockkmi-handoff-001-silver/`
  and `.../20260429T045313Z/`.

## Extraction procedure

`scripts/extract-nothing-phone-firmware.sh` (firmware and vendor-module
extraction from stock images); probe-image assembly via
`scripts/build-nothing-phone-boot-probe-image.sh` and the related
`@ref`-annotated builders.

## Relevant Kconfig lines

Unset: `CONFIG_PID_NS`, `CONFIG_CGROUP_PIDS`, `CONFIG_CFS_BANDWIDTH`
Set: `CONFIG_CGROUP_BPF`, `CONFIG_NET_NS`, `CONFIG_SECCOMP_FILTER`,
`CONFIG_MODULE_SIG_PROTECT`

Canonical line-set digest (sha256 over the seven `NAME state` lines, in the
order above, one per line, trailing newline): `3cd4c1da313f8ce398bac67dc9fb8ed2fc4a8e4ca8b04a3e6044654a3df8ab66`
Source: the stock-KMI kernel config of the
`kleaf@expose-d1b-stockkmi-display-001` build (pinned display decision
SS"Stock-KMI Kernel Config" and SS"fbcon/VT Kernel Config").

## Native-budget waiver run set (LLP 0137 Gate A(3) one-time waiver)

The prior native experiments constituting the satisfied budget are the
closed-branch families recorded in the pinned display decision (blob above):

- Silver `024`/`025`, Clear `035` — corrected RM69260 tuple latch
- Clear `049f`/`050`/`053`/`054` — plane-only / no-modeset / brightness
- Clear `058`/`060c`/`061`, Silver `049`/`050`/`052` — SGM rail families
- Silver `071`-`080` — fence / event / idle-PC / DEMURA branches
- Clear `098`-`107` — KMS lifetime and panel-feature inventory
- Clear `108`-`114` — ResetPanelFeatures families
- Clear `115b`-`118` — `vm_request_state` family
- Clear `119`-`121` — stock idle-PC enable
- Clear `122` — 144-to-120 mode transition
- Stock-oracle/CWB closure (2026-04-30)

The spike packet must restate this enumeration per LLP 0137 Gate A(3).
