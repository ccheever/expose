# 20260504T093951Z N-SILVER Pre-Disable/Off-On Cross-Lane Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained Silver/Clear evidence
Classification: display blocker refinement; no phone run

## Purpose

Close duplicate Silver ideas around explicitly clearing connector/CRTC/plane
state before re-enabling the corrected RM69260 target. This branch was a
reasonable early hypothesis, but retained Silver and Clear evidence now shows
it is not the display-start latch.

No phone command was run.

## Inputs

- Nothing display path decision log:
  `docs/nothing-phone-4a-pro-display-path-decision.md`
- Silver RM69260 ACM run log:
  `docs/nothing-phone-4a-pro-silver-rm69260-acm-run-log.md`
- N-SILVER SDM display-state static closure:
  `docs/d6-fleet/runs/20260504T011600Z-n-silver-sdm-display-state-static.md`
- LLP 0120 D6 display plan notes:
  `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`

## Findings

Silver `054` reran the SGM-held RM69260 pre-disable branch after fixing the ACM
parser to accept only exact command tokens. The explicit atomic pre-disable
returned `ret=0 errno=0`, then the follow-up `TEST_ONLY` and real nonblocking
commit also returned `0` with framebuffer `71` latched on connector `62`, CRTC
`164`, and plane `86`. Silver returned to Android cleanly.

The negative was decisive: `num_bl_frames=0`, command-DMA frame fields stayed
`0000`, and RM `CTRL_ENGINE`/`VIDEO_ENGINE` were `OFF` at p0 despite clocks
being live. The clean off/on sequence did not unlock scanout and lost the RM
engine liveness that the standard accepted first-frame path can keep.

Clear `063` reproduced the same conclusion on the HID lane. The pre-disable
atomic request accepted, the follow-up `TEST_ONLY` and real nonblocking commit
accepted, DRM latched framebuffer `71` and the full-screen plane box, DSI-1
became enabled, brightness read back `16383`, SGM rails stayed helper-held, and
Cesta votes were present. After the pre-disable/re-enable sequence, however,
RM debugfs reported `CTRL_ENGINE=OFF`, `VIDEO_ENGINE=OFF`, and
`COMMAND_ENGINE=OFF`, while `num_bl_frames=0`.

Clear `064` repeated the branch with a longer control window. It completed
with `payload_done` `failures=0`, returned Android, and still had
`num_bl_frames=0`, RM engines `OFF`, command-DMA frame fields `0000`, Cesta
votes present, and no bounded `framedone` or timeout hits.

The static SDM display-state closure explains why this is not a good shortcut.
Stock display-state, power-reset, refresh-before-off, and frame-trigger paths
are state/fence/vsync/CompManager or off-transition bookkeeping unless source
names a concrete selected-RM payload. A stage0 approximation that only clears
and re-enables DRM state is already tested and regresses the RM engine state.

## Decision

Close N-SILVER phone runs whose only new variable is explicit pre-disable,
clean off/on, connector/CRTC/plane state clearing, or broad display-state
cycling before the accepted RM69260 target commit.

Reopen only if stock evidence names a concrete selected-RM display-state,
power, or off/on payload beyond clearing DRM state, and explains why it avoids
the RM-engine-off failure seen in Silver `054` and Clear `063`/`064`.

## Next

N-SILVER remains source-only. Use the standard first-frame 120 RM tuple as the
liveness anchor; do not spend Silver transport on another clean off/on or
pre-disable variant without a generated lower display-state payload.
