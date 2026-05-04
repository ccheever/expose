# 20260504T091958Z N-SILVER VM-Request Cross-Lane Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained Silver/Clear evidence
Classification: display blocker refinement; no phone run

## Purpose

Close duplicate Silver ideas around CRTC `vm_request_state` ownership writes as
a stock `HWPeripheralDRM::PowerOn` shortcut. The branch is already classified:
some values can latch in null commits, but they either poison the framebuffer
validation or are rejected before any useful display-start path.

## Inputs

- `docs/nothing-phone-4a-pro-display-path-decision.md`
- `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`
- N-SILVER private-property static closure:
  `docs/d6-fleet/runs/20260504T083632Z-n-silver-private-props-static.md`
- Retained Clear VM-request evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T112808Z-d6-clear-drm-rm69260-vm-request-state-hid-115b-orchestrator`
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T114053Z-d6-clear-drm-rm69260-vm-request-nullonly-hid-116-orchestrator`
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T115019Z-d6-clear-drm-rm69260-vm-request-target-none-hid-117-orchestrator`
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T115811Z-d6-clear-drm-rm69260-vm-request-acquire-nullonly-hid-118-orchestrator`
- Retained Silver VM-request evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T120632Z`
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T121547Z`

No phone command was run.

## Findings

Static review initially found stock `HWPeripheralDRM::PowerOn` writing CRTC
`vm_request_state=1` before the base PowerOn/null-commit path. A later table
correction showed CRTC op `0x3b` maps to `idle_pc_state`, while
`vm_request_state` maps to op `0x3d`. The probes remain valid because the
harness set the named `vm_request_state` DRM property directly.

Clear `115` was a build-configuration miss because it omitted the display
module list and never exposed `/dev/dri/card0`. Clear `115b` rebuilt with the
display-capable module list: the stock-shaped null commit accepted
`vm_request_state=1` and latched current value `1`, but the following AB24
target `TEST_ONLY` failed with `EINVAL` when `vm_request_state=1` was repeated
on the framebuffer request.

Clear `116` kept `vm_request_state=1` only in the null commit and still failed
the target `TEST_ONLY` with `EINVAL`; Clear `117` explicitly set target
`vm_request_state=0` and still failed; Clear `118` tried null-only
`vm_request_state=2` / `vm_req_acquire` and failed the null `TEST_ONLY` itself.
All Clear runs returned safely to stock Android.

Silver repeated the same shape on the Linux lane. Silver `100` showed a null
commit can latch `vm_request_state=1`, but the next AB24 target `TEST_ONLY`
still fails with `EINVAL` because the duplicated CRTC state remains
`o_state:1, n_state:1, hw_owner:1`. Silver `101` tried null-only
`vm_request_state=2` and failed the null `TEST_ONLY` itself with
`o_state:0, n_state:2, hw_owner:1`.

## Decision

Close N-SILVER phone runs whose only new variable is `vm_request_state=1`,
`vm_request_state=2`, target clear-to-zero, or another generic VM ownership
state retry around the RM69260 first-frame path.

Reopen only if stock source or logs name a generated VM-request payload shape
different from the already-tested named-property writes, and explain how that
shape avoids the observed framebuffer validation poison/rejection while
advancing lower frame-accounting proof.

## Next

N-SILVER remains source-only. The display blocker is not VM ownership state;
the next useful branch must name a different stock SDM/MSM side effect below
the accepted RM first-frame KMS/DSI path.
