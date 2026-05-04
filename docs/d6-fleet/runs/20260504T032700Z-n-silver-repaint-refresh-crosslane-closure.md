# 20260504T032700Z N-SILVER Repaint/Refresh Cross-Lane Closure

Lane: `N-SILVER`
Attention: unattended
Status: source/static cross-lane closure
Classification: no phone run

## Purpose

Record the N-SILVER consequence of Clear run `155` and the follow-up SDM
refresh/framebuffer static closure. Silver should not spend recovered transport
on duplicate expected-present, DisplayEarlyWakeUp, real atomic repaint,
foreground-fd lifetime, or broad SDM refresh/framebuffer variants unless the
board records a new Silver-specific variable.

No phone command was run for this note.

## Inputs

- Clear run `155`:
  `docs/d6-fleet/runs/20260504T021343Z-n-clear-expected-early-repaint-run-155.md`
- Clear SDM refresh/framebuffer static closure:
  `docs/d6-fleet/runs/20260504T023842Z-n-clear-sdm-refresh-buffer-static.md`
- Silver lane foreground-fd and repaint history:
  `docs/d6-fleet/lanes/n-silver.md`

## Cross-Lane Facts

Clear run `155` used the same RM69260 first-frame 120 Hz AB24 tuple that Silver
has been narrowing: connector `62`, CRTC `164`, plane `86`, mode
`1260x2800x120vid`, foreground DRM fd held alive, connector/sysfs brightness at
max, and real nonblocking FB_ID repaint flips. It also invoked the stock-shaped
`NotifyExpectedPresent` and `DisplayEarlyWakeUp` side effects before the
foreground atomic commit.

The positive signal was real but bounded. The target accepted the expected-present
and early-wakeup calls, the foreground atomic returned `result=ok`, and the
repaint loop reported `ok=160 failed=0`. Live samples reached `fps: 1.9
duration:1000000 frame_count:2` and `fps: 0.9 duration:1000000 frame_count:1`.

The disproof stayed below the D6 display bar. While the foreground fd was still
alive, retained evidence still had `hold-num-bl-frames: 0`, `hold-c0-vsync:
VSYNC=0 AVR_STATUS=-61`, command-DMA frame fields stuck at frame `0000`, and no
visual text proof. After target exit, the harness removed its framebuffer and
dumb buffers, so the post-close inactive DRM/RM state is expected cleanup rather
than a separate missing side effect.

The static refresh/framebuffer follow-up maps `DisplayBase::ScreenRefresh()`,
`DisplayBase::Refresh()`, and `CompManager::TriggerRefresh(int)` to SDM event
dispatch around already-crossed commit machinery. `SetFrameBufferConfig(...)`
is a reconfigure/mixer wrapper, while `CacheFrameBuffer()` and
`UpdateFrameBuffer()` are internal fd/cache management paths. None of these name
a lower RM69260 panel, DRM property, or stock payload side effect.

## Interpretation

For N-SILVER, the Clear evidence is equivalent enough to close a duplicate phone
run whose only variables are expected-present, DisplayEarlyWakeUp, real atomic
repaint, generic foreground-fd hold/post-close lifetime, `ScreenRefresh`,
`Refresh`, `CompManager::TriggerRefresh`, `SetFrameBufferConfig`,
`CacheFrameBuffer`, or `UpdateFrameBuffer`.

This does not close the broader display blocker. The remaining candidate must
still name a different stock SDM/DAL/MSM side effect below the already-crossed
KMS latch, DSI kickoff/wait, video-vblank/CRTC frame-event, brightness, and
live repaint surfaces, with proof signals tied to sustained frame/backlight
accounting or visible text.

## Result

No D6 gate advanced and no Silver phone run is queued from this branch. Keep
N-SILVER in source-only review unless the board records a new source-backed
display variable or the operator recovers Silver only for passive transport
inventory.
