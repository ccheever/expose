# 20260504T092253Z N-SILVER Connector Power Cross-Lane Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained Silver/Clear evidence
Classification: display blocker refinement; no phone run

## Purpose

Close duplicate Silver ideas around connector `power_mode`, `DPMS`, `LP`, and
broad SDM display-power connector-property mapping. These were early plausible
display-up latches, but retained evidence now shows they are absent, rejected,
or accepted-but-insufficient on the corrected RM69260 connector.

## Inputs

- `docs/nothing-phone-4a-pro-display-path-decision.md`
- `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`
- N-SILVER SDM display-state/mode closure:
  `docs/d6-fleet/runs/20260504T011600Z-n-silver-sdm-display-state-static.md`
- Retained Silver connector `power_mode` evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T225144Z-bootimg-d1b-stockkmi-drm-rm69260-sgm-power-mode-fixedinit-acm-056-silver-manual-adbbootloader/`
- Retained Clear connector evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T223632Z-d6-clear-drm-rm69260-power-mode-hid-065-orchestrator`
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T224735Z-d6-clear-drm-rm69260-dpms-hid-066-orchestrator`
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T230837Z-d6-clear-drm-rm69260-lp-hid-067-orchestrator`

No phone command was run.

## Findings

Clear `065` tested stock-SDM-style connector `power_mode=0` plus brightness
`16383` on corrected connector `62`. The foreground atomic failed before any
real commit because the connector has no `power_mode` property
(`payload_drm_atomic_power_mode_prop_failed conn=62 errno=2`). Silver `056`
repeated the same probe over ACM and confirmed the closure on the Silver lane:
connector `62` again had no `power_mode`, so the payload stopped before a real
commit and post samples stayed pre-commit.

Clear `066` tested connector `DPMS=0` plus brightness. `DPMS` was present
(`payload_drm_atomic_dpms_prop id=2 value=0`), but composing it with the known
RM modeset failed atomic `TEST_ONLY` with `EINVAL`; no real commit ran and the
state stayed pre-commit.

Clear `067` tested connector `LP=0` plus brightness. `LP` was present and
accepted, and both `TEST_ONLY` and real atomic commits returned `0`. DRM
latched connector `62`, CRTC `164`, plane `86`, framebuffer `71`, and
brightness `16383`; DSI-1 stayed enabled; RM `CTRL_ENGINE` and `VIDEO_ENGINE`
stayed on; and command-DMA success lines remained present. The useful negative
persisted: `num_bl_frames=0`, command-DMA frame fields stayed `0000`, and
bounded kmsg found no `framedone` or timeout hits.

The later static display-state review does not reopen these connector
properties. `SetDisplayState()` / `PostSetDisplayState()` decode to SDM
state-transition, pending-fence/vsync, demura/DPPS/QSync, and CompManager
glue; display-power reset is a process-global latch rather than a connector
display-start property.

## Decision

Close N-SILVER phone runs whose only new variable is connector `power_mode`,
`DPMS`, `LP`, display-power reset, or another broad display-power
connector-property mapping.

Reopen only if stock source or logs name a concrete selected-RM power payload
or ordering delta different from absent `power_mode`, rejected `DPMS=0`, and
accepted-but-insufficient `LP=0`.

## Next

N-SILVER remains source-only. The corrected RM69260 connector display-up latch
is not `power_mode`, `DPMS`, or `LP`; the blocker remains downstream
panel/video frame accounting after accepted KMS/DSI liveness.
