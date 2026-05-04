# 20260504T031929Z N-SILVER SV BL Scale Cross-Lane Closure

Lane: `N-SILVER`
Attention: unattended
Status: complete
Classification: cross-lane display probe closure; no phone command

## Purpose

Retire the staged Silver `151` `sv_bl_scale=65535` run capsule after the
N-CLEAR lane ran the same corrected stock `HWPeripheralDRM::SetBLScale()`
side effect as run `156`.

No Silver phone command was run for this closure.

## Inputs

- Silver capsule:
  `docs/d6-fleet/runs/20260504T021702Z-n-silver-svblscale-run-capsule.md`
- Silver static mapping:
  `docs/d6-fleet/runs/20260504T020724Z-n-silver-svblscale-static.md`
- Clear capsule:
  `docs/d6-fleet/runs/20260504T025011Z-n-clear-svblscale-artifact-capsule.md`
- Clear outcome:
  `docs/d6-fleet/runs/20260504T030732Z-n-clear-svblscale-run-156-outcome.md`

## Equivalence

Both Silver `151` and Clear `156` target the known Nothing RM69260 first-frame
120 Hz tuple:

```text
connector=62
crtc=164
plane=86
mode=1260x2800x120vid
property=sv_bl_scale
value=65535
```

The stock source mapping is the same:

- `HWPeripheralDRM::SetBLScale(unsigned int)` calls DRM op `0x4b`.
- That op dispatches to DPPS feature `0xb`.
- DPPS feature `0xb` maps to connector property enum `0x72`.
- Property enum `0x72` maps to connector `sv_bl_scale`.

Clear `156` was the Clear-specific build of this same one-property side effect.
It had better immediate transport than Silver, whose lane remains blocked after
packet-DCS instability.

## Clear 156 Result

Clear `156` booted the corrected stock `SetBLScale()` / DPPS feature `0xb`
artifact and retained stock-Android metadata proving the intended atomic path
executed:

```text
payload_drm_atomic_sv_bl_scale_prop id=57 value=65535
sv_bl_scale_set=1
sv_bl_scale=65535
result=ok
method=target-atomic-foreground-nonblock
connector=62
crtc=164
plane=86
mode=1260x2800x120vid
```

The proof signals stayed negative:

```text
fps: 0.0 duration:1000000 frame_count:0
num_bl_frames=0
VSYNC=0
hold_rm_state=CTRL_ENGINE = ON, VIDEO_ENGINE = ON, COMMAND_ENGINE = OFF
post_rm_state=CTRL_ENGINE = OFF, VIDEO_ENGINE = OFF, COMMAND_ENGINE = OFF
```

The run returned Clear to stock Android on slot `_a`.

## Interpretation

Clear `156` closes the `sv_bl_scale=65535` stock `SetBLScale()` idea strongly
enough that Silver should not spend recovered transport or operator time
duplicating it. Silver `151` remains useful as a historical artifact proving the
candidate was built cleanly, but it is no longer the next attended N-SILVER run.

Reopen `151` only if a future board update records a Silver-specific reason why
Clear `156` is not equivalent, such as different live property shape, a
different active RM69260 selector, or fresh evidence that Silver requires a
device-local repeat despite the cross-lane negative.

## Next Action

Keep Silver unattended work source/static only. If Silver transport is later
recovered, perform only a serial-pinned passive transport inventory unless the
board has named a different source-backed display variable.
