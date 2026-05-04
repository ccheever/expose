# 20260504T092830Z N-SILVER 60 Hz Mode Cross-Lane Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained Silver/Clear evidence
Classification: display blocker refinement; no phone run

## Purpose

Close duplicate Silver ideas around forcing the stock Android-active
`1260x2800x60vid` RM69260 mode, first-frame 60 Hz mode selection, or another
plain selected-RM low-refresh probe. Both Silver and Clear already tested this
branch, and neither result moved the lower frame-accounting signals.

No phone command was run.

## Inputs

- D6 coordination plan:
  `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`
- Nothing display path decision log:
  `docs/nothing-phone-4a-pro-display-path-decision.md`
- Silver `059` retained evidence:
  `/home/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T231252Z-bootimg-d1b-stockkmi-drm-rm69260-sgm-mode60-fixedinit-acm-059-silver/`
- Clear `068` retained evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T232438Z-d6-clear-drm-rm69260-sgm-mode60-hid-068-orchestrator`
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T232441Z-d6-clear-drm-rm69260-sgm-mode60-hid-068`
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260429T232823Z-d6-clear-drm-rm69260-sgm-mode60-hid-068`
- N-SILVER QSync/DFPS static closure:
  `docs/d6-fleet/runs/20260504T005054Z-n-silver-qsync-dfps-static.md`
- N-SILVER mode-transition cross-lane closure:
  `docs/d6-fleet/runs/20260504T091334Z-n-silver-mode-transition-crosslane-closure.md`

## Findings

Silver `059` forced the RM69260 `1260x2800x60vid` mode with helper-held SGM
rails. The payload completed with `/expose-rc` `failures=0`, ACM status
returned, and Android returned with `sys.boot_completed=1`. The 60 Hz
`TEST_ONLY` request and the real nonblocking atomic commit both returned `0`.
The post samples latched connector `62`, CRTC `164`, plane `86`, framebuffer
`71`, `ACTIVE=1`, `MODE_ID=63`, full-screen geometry, DSI-1 enabled,
brightness `16383`, and Cesta/core/bandwidth votes.

The useful negative did not move: `num_bl_frames=0` before the commit and at
p0/p6/p30, command-DMA frame fields stayed `0000`, and bounded kmsg found no
`framedone` or timeout hits. Silver therefore already ruled out the
Android-active 60 Hz mode as the missing display-start latch.

Clear `068` reproduced the same branch on the HID lane. It selected connector
`62` mode index `3`, `1260x2800x60vid`, and both the 60 Hz `TEST_ONLY` and real
atomic commits returned `0`. DRM latched connector `62`, CRTC `164`, plane
`86`, framebuffer `71`, `MODE_ID=63`, full-screen geometry, and brightness
`16383`; Cesta votes stayed present. The retained logcat/HID evidence also
shows the target mode selection and latched post-state across p0/p6/p30.

Clear's useful negative was exact: `num_bl_frames=0` at pre/p0/p6/p30, RM
debugfs reported all engines `OFF` in the post samples, command-DMA frame
fields stayed `0000`, Cesta SCC `frame_region`/`scc_hshake` stayed `0`, and
bounded kmsg found no `kickoff`, `framedone`, or timeout hits.

The existing static DFPS closure explains why this is not a fresh branch. The
selected RM node advertises DFPS modes `120/144/90/60/30` and stock switch
commands, but it lacks QSync enable/command/min-fps/AVR-list and tearcheck
properties. The later mode-transition closure keeps first-frame 120 as the
useful anchor and separately closes 144-to-120 and first-frame 144. The
remaining missing side effect is below accepted RM mode selection.

## Decision

Close N-SILVER phone runs whose only new variable is Android-active 60 Hz,
first-frame 60 Hz, 120-to-60/60-to-120 mode selection, or another plain
selected-RM low-refresh mode probe.

Reopen only if source or live evidence names a different selected-RM
refresh/mode side effect below the accepted KMS/DSI/vblank path, or if the
first-frame 120 anchor starts showing a DFPS/timing failure that the retained
60 Hz runs did not exercise.

## Next

N-SILVER remains source-only. Continue treating first-frame 120 as the display
liveness anchor. Do not spend Silver transport on another 60 Hz mode-selection
variant without a new stock-generated payload or lower frame-accounting failure
signature.
