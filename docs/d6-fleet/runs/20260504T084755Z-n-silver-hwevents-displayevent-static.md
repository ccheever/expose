# 20260504T084755Z N-SILVER HWEvents/DisplayEvent Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained Silver/Clear evidence
Classification: display blocker refinement; no phone run

## Purpose

Close duplicate Silver ideas around stock HWEvents, explicit wait-vblank, and
SDM DisplayEvent registration. These paths are tempting because they are the
stock event plumbing adjacent to the missing `frame_done`, retire, and
`num_bl_frames` progression.

## Inputs

- `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`
- `docs/nothing-phone-4a-pro-display-path-decision.md`
- N-SILVER frame-event decode:
  `docs/d6-fleet/runs/20260504T002128Z-n-silver-frame-event-static.md`
- Retained Clear HWEvents evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T152125Z-d6-clear-drm-rm69260-mode120-hwevents-longctl-acm-136-orchestrator`
- Retained Clear SDM DisplayEvent evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260503T165542Z-d6-clear-drm-rm69260-mode120-sdm-events-durable-acm-140-nowrap-orchestrator`

No phone command was run.

## Findings

Silver's older CRTC event work already moved the blocker past simple event-file
access. Silver `071` could read the CRTC sysfs files as root, observed a
one-time `RETIRE_FRAME_TIME`, and still had `VSYNC=0`, measured FPS `0.0`,
frame count `0`, `num_bl_frames=0`, and command-DMA frame fields `0000`.
The static frame-event decode then mapped the retained
`sde_crtc_frame_event_work` bits to a video-vblank-sourced CRTC frame event
with DONE plus release/retire-fence semantics.

Clear `136` completed the stock HWEvents/wait-vblank payload on the same
first-frame 120 RM69260 tuple. The base downstream event set registered `6/7`,
all five stock HWEvents candidates registered (`hw_recovery`, `mmrm`,
`vm_release`, `vm_reclaim`, and COPR/status event `0x80000013`), and the
foreground first-frame atomic returned `0` while RM `CTRL_ENGINE` /
`VIDEO_ENGINE` and Cesta `dsi0 en:1` stayed present through the hold.

That run proved generic CRTC vblank delivery, but not visible display. The
first wait-vblank ioctl failed before active scanout, later waits returned ok,
and generic `DRM_EVENT_VBLANK` records appeared. Userspace `VSYNC` moved to
`9052165360` at post15 and `21052206761` at posthold, while
`RETIRE_FRAME_TIME` became `6043821663`. The decisive negatives remained:
`AVR_STATUS=-61`, measured FPS `0.0`, frame count `0`, `num_bl_frames=0`, no
panel frame-done/retire accounting, and no physical text.

Clear `140` then registered the SDM DisplayEvent table with the source-kernel
MSM-DRM module closure restored. Base MSM events registered `6/7`; all six SDM
DisplayEvent candidates registered, including `frame_done` event `0x08000011`;
and explicit wait-vblank again delivered generic vblank records. Durable
evidence still showed `num_bl_frames=0`, FPS `0.0`, frame count `0`, no
`frame_done`/`retire`/`vsync` trace hits, and no on-device text proof.

## Decision

Close N-SILVER phone runs whose only new variable is HWEvents registration,
explicit wait-vblank, generic `DRM_EVENT_VBLANK` delivery, COPR/status event
registration, SDM DisplayEvent registration, or SDM `FrameDone` event
`0x08000011`.

Reopen only if source or retained stock logs name a concrete event callback,
payload, or post-event side effect that is different from the already-tested
registrations and plausibly arms vendor panel frame accounting.

## Next

N-SILVER remains source-only. Future work should target the lower
video/panel-frame-accounting path that increments `num_bl_frames` and produces
real frame-done/retire progression after generic CRTC vblank is already
delivered.
