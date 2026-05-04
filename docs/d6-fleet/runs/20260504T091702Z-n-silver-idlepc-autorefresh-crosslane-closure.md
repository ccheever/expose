# 20260504T091702Z N-SILVER Idle-PC/Autorefresh Cross-Lane Closure

Lane: N-SILVER
Attention: unattended
Status: source/static plus retained Silver/Clear evidence
Classification: display blocker refinement; no phone run

## Purpose

Close duplicate Silver ideas around idle-PC enum variants, connector
`autorefresh`, and broad self-refresh/idle-power-collapse hooks. These paths
are already accepted or statically classified as idle maintenance rather than
missing RM69260 first-frame display-start side effects.

## Inputs

- `docs/nothing-phone-4a-pro-display-path-decision.md`
- `llp/0120-fastest-path-to-d6-on-device-shell.plan.md`
- N-SILVER SDM DPPS static closure:
  `docs/d6-fleet/runs/20260504T011032Z-n-silver-sdm-dpps-static.md`
- N-SILVER SDM display-state/mode closure:
  `docs/d6-fleet/runs/20260504T011600Z-n-silver-sdm-display-state-static.md`
- N-SILVER private-property static closure:
  `docs/d6-fleet/runs/20260504T083632Z-n-silver-private-props-static.md`
- Retained Clear idle-PC enable evidence:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/probe-evidence/20260430T131734Z-d6-clear-drm-rm69260-idlepc-enable-compact-postread-hid-121-orchestrator`

No phone command was run.

## Findings

The retained property evidence already covers the useful idle and self-refresh
surface. Clear `069` accepted connector `autorefresh=1` on connector `62` and
kept RM `CTRL_ENGINE=ON` / `VIDEO_ENGINE=ON`, but still had
`num_bl_frames=0`, command-DMA frame fields `0000`, Cesta frame-region and
handshake fields at zero, and no useful kickoff/framedone/timeout kmsg hits.
Clear `095` closed autorefresh/self-refresh as sufficient, and Clear `096`
plus Silver `076` closed CRTC `idle_pc_state=2` (`idle_pc_disable`) as
accepted-but-insufficient around the known liveness anchor.

The later stock decode found stock `HWPeripheralDRM::PowerOn` writes CRTC
`idle_pc_state=1` (`idle_pc_enable`) before the base PowerOn/null-commit path.
Clear `119` proved that value accepts and latches through the 15 second
foreground sample, but the short control window made it partial. Clear `120`
rebuilt with a longer control window and completed null `TEST_ONLY`, null real,
target AB24 `TEST_ONLY`, and target real nonblocking atomic commits with
connector `62`, CRTC `164`, plane `86`, `ACTIVE=1`, framebuffer `256`, and the
full `1260x2800` box latched. Clear `121` added post-hold readbacks and
completed with `payload_done failures=0`: the target commit succeeded with
`idle_pc_state=1`, but after the DRM fd closed connector/CRTC/plane state
released, `num_bl_frames=0`, RM engines were off, CRTC `VSYNC=0`, measured FPS
stayed `0.0` with frame count `0`, and only the known one-time retire timestamp
appeared.

The source/static review matches those negatives. `DppsProcessOps()` is a
dispatcher over DPPS feature pass-throughs, self-refresh, vsync-status,
partial-update/color-manager, QSync, and idle-power helpers. `HandleSelfRefresh`
and `PerformSelfRefresh` are gated idle maintenance paths that require active
self-refresh state and retained hardware-layer context before hardware commit;
`IdleTimeout`, `IdlePowerCollapse`, and `ControlIdlePowerCollapse` manage idle
and resource-collapse transitions, not first-frame bootstrap.

## Decision

Close N-SILVER phone runs whose only new variable is `autorefresh=1`,
`idle_pc_state` enum swapping, broad self-refresh, broad DPPS idle helpers, or
idle-power-collapse toggles.

Reopen only if source or stock evidence names a concrete selected-RM
self-refresh/idle payload, enabled state, or callback that runs below the
already-proven KMS/DSI/vblank/CRTC-frame-event path and is not covered by
Clear `069`/`095`/`096`/`119`/`120`/`121` or Silver `076`.

## Next

N-SILVER remains source-only. The missing side effect is still downstream
panel/video frame accounting, not another idle-PC/autorefresh/self-refresh
knob.
