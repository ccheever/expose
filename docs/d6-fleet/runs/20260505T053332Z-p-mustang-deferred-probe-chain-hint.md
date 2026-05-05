# P-MUSTANG Deferred-Probe Chain Hint

Date: 2026-05-05T05:33:32Z

Lane: P-MUSTANG / Pixel 10 Pro XL Porcelain `mustang` / serial `58160DLCQ001ZL`

Attention class: source-only, no-device

## Context

Porcelain remains blocked on the attended 018 module/bind audit. The operator is
unavailable, so no P-MUSTANG phone commands, ADB/fastboot probes,
cable-dependent checks, lock creation, board mutation, or `say` alerts were run.

The previous source note named `pixel_deferred_probe_bind_followup` as useful
only if Porcelain 018 reproduces Green's deferred-probe pattern. This change
makes that handoff more mechanical after the future Porcelain 018 review.

## Change

`scripts/classify-p-mustang-018-review-next-action.sh` now emits:

- `deferred_probe_chain_hint`
- `deferred_probe_chain_hint_status`

When the retained 018 review detail contains the Green-shaped chain
`goog_usb_role_sw` / `eusb-role-sw`, `max77759tcpc-spmi` / downstream PHY mux,
and `dwc3-google` / `dwc3_drd_sw`, the classifier reports:

- `deferred_probe_chain_hint=pixel_eusb_role_sw_max77759_dwc3_drd_sw_deferred_probe`
- `deferred_probe_chain_hint_status=match`
- `next_candidate=pixel_deferred_probe_bind_followup`
- `next_action=board_review_then_prepare_eusb_role_sw_max77759_dwc3_drd_sw_one_delta_payload`

Generic deferred probes still classify as `pixel_deferred_probe_bind_followup`,
but keep the more general action string.

## Surfaces

The hint is carried through the post-018 review packet, attended launcher
summary, lane status, blocker summary, and wake-up packet. It is intentionally
review-only and keeps `phone_run_authorized=no`.

## Validation

No-device validation passed for:

- `bash -n` on the edited P-MUSTANG scripts and fixtures
- `scripts/test-p-mustang-018-next-action.sh`
- `scripts/test-p-mustang-018-review-packet.sh`
- `scripts/test-p-mustang-018-attended-preflight.sh`
- `scripts/test-p-mustang-018-blocker-summary.sh`
- `scripts/test-p-mustang-018-wakeup-packet.sh`
- `scripts/test-p-mustang-status-d6-manifest.sh`
- `scripts/test-p-mustang-018-wakeup-packet-current.sh`
- `scripts/test-p-mustang-018-build-machine-wakeup-packet.sh`
- `git diff --check`
