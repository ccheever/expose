# 20260504T094357Z N-SILVER NullCommit/PowerOn Cross-Lane Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained Silver/Clear evidence
Classification: display blocker refinement; no phone run

## Purpose

Close the remaining generic stock `HWDeviceDRM::NullCommit` / PowerOn mimic as
a Silver display-start candidate. The branch remains useful as a liveness anchor
inside better source-backed probes, but it is not itself the missing RM69260
panel-start side effect.

No phone command was run.

## Inputs

- Silver RM69260 ACM run log:
  `docs/nothing-phone-4a-pro-silver-rm69260-acm-run-log.md`
- Nothing display path decision log:
  `docs/nothing-phone-4a-pro-display-path-decision.md`
- N-SILVER KMS/mode closure:
  `docs/d6-fleet/runs/20260504T093630Z-n-silver-kms-mode-format-crosslane-closure.md`
- N-SILVER SyncPoints/fence closure:
  `docs/d6-fleet/runs/20260504T084440Z-n-silver-syncpoints-fence-static.md`
- N-SILVER panel-feature reset/null-commit closure:
  `docs/d6-fleet/runs/20260504T084145Z-n-silver-panel-feature-reset-static.md`

## Findings

Silver `072` is the decisive base case. It performed the stock-like
connector/CRTC pre-null modeset on connector `62`, CRTC `164`, plane `86`, and
mode `1260x2800`, then performed the target framebuffer commit. Both the
pre-null modeset and the target commit passed `TEST_ONLY` and real atomic
requests. DRM latched framebuffer `256`, `MODE_ID=258`, full-screen `XR24`
geometry, RM `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON`, Cesta `dsi0` vote, DSI
command wait/ISR activity, and increased accepted-commit trace activity.

The negative stayed in the same lower layer: `VSYNC=0`, measured FPS `0.0`,
frame count `0`, `num_bl_frames=0`, command-DMA frame fields `0000`, and no
exact framedone/retire/vsync trace hits. The simple stock NullCommit mimic was
therefore accepted and live enough to be a baseline, but not sufficient to
start scanout.

Silver `074` added the stock PowerOn fence shape around the same branch. The
connector `RETIRE_FENCE` and CRTC `OUT_FENCE_PTR` were present, the pre-null
and framebuffer commits returned signaled fence fds, and Silver returned to
Android. The same lower display proof remained absent: `num_bl_frames=0`,
`VSYNC=0`, measured FPS returned to zero, command-DMA frame fields stayed
`0000`, and trace greps still lacked the exact frame-done/retire/vsync terms.

Silver `084` closed the remaining obvious PowerOn op confusion. Static decode
had shown that op `0x64` was connector `brightness`, not a hidden
panel-feature. The run submitted connector `brightness=16383` during the
pre-null modeset itself; the null `TEST_ONLY`, null real commit, target
`TEST_ONLY`, and target real commit all accepted. DRM latched connector `62`,
CRTC `164`, plane `86`, framebuffer `256`, brightness `16383`, and DSI-1
enabled, with RM `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON`, vblank, encoder commit,
CRTC frame-event work, DSI command wait, and DSI ISR trace activity. The lower
negative still did not move: `num_bl_frames=0`, `VSYNC=0`, measured FPS and
frame count stayed zero, command-DMA frame fields stayed `0000`, and exact
frame-done/retire/vsync/error/underrun greps stayed zero.

The later branches close the usual ways of interpreting the NullCommit as a
missing generic state transition. Silver `075` found that cloning
`DEMURA_PANEL_ID` into the null modeset is invalid because the property is
immutable. Silver `076` / Clear `096` accepted CRTC `idle_pc_state=2` under the
same stock-shaped anchor and stayed dark. Silver `078` and Clear `097` proved
same-fd child/foreground sampling preserves the latched DRM state while frame
accounting remains dead. Clear `104`/`105` proved all-plane pre-null pruning and
foreground fd lifetime are also insufficient. Clear `113`/`114` proved the
stock-mapped panel-feature reset pair plus stock fences can accept/signaled but
still ends without scanout, with RM engines `OFF` in that reset branch.

## Decision

Close standalone Silver phone runs whose only new variable is a base
stock-like NullCommit, PowerOn pre-null modeset, stock fence wait, unused-plane
null pruning, foreground fd lifetime, same-fd child observation, or connector
brightness during the null-commit prelude.

Keep the known-good first-frame 120 RM tuple and, where needed, the accepted
pre-null path as a baseline only. Reopen NullCommit/PowerOn work only if stock
source or logs name a concrete selected-RM payload issued from that path, such
as a panel-feature, display-power, frame-event, or video-engine side effect not
covered by the already tested fence/reset/idle/plane/property variants.

## Next

N-SILVER remains source-only. Do not spend Silver transport on another
stock-shaped pre-null/PowerOn wrapper without a generated lower payload.
