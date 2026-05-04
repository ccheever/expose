# 20260504T025351Z N-SILVER Stock SF VSync Oracle Static Closure

Lane: N-SILVER
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Classify stock Android SurfaceFlinger scheduler/vsync state before treating it
as the next Silver low-level display target. The question is whether stock
SurfaceFlinger's app-vsync counters and mode residency identify a missing
kernel/display-start operation, or whether they are framework scheduler state
above the already-crossed KMS/DSI/vblank/CRTC-frame-event surface.

No phone command was run. Silver remains transport-unconfirmed after packet-DCS
run `123`; this pass used retained stock Android oracle dumps from Clear.

## Inputs

- Stock display oracle `086`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle/20260430T035420Z-clear-stock-display-oracle-086/dumpsys-surfaceflinger.txt`
- Stock display-on oracle `087`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle/20260430T035523Z-clear-stock-display-on-oracle-087/dumpsys-surfaceflinger.txt`
- Stock SF/SDM oracle:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle/20260430T123139Z-clear-stock-sf-sdm-oracle/surfaceflinger.txt`
- Stock CRTC sysfs attempt:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/stock-android-display-oracle/20260430T035523Z-clear-stock-display-on-oracle-087/sys-crtc-events.txt`

## Oracle Facts

The stock SurfaceFlinger dumps prove visible stock Android can have app-vsync
and 120 Hz scheduler residency without reporting an enabled hardware-vsync
sampling state in the dump:

| Oracle | Relevant SF facts |
| --- | --- |
| `086` | `Current color mode: ColorMode::SRGB (7)`; `PresentFences=true`; `KernelIdleTimer=false`; `120.00 Hz: 0d00:00:08.749`; `app: state=Idle VSyncState={..., count=414, synthetic}`; `hwVsyncState=Disallowed`; `No Last HW vsync`; `Total missed frame count: 3`; `HWC missed frame count: 3`. |
| `087` | `Current color mode: ColorMode::SRGB (7)`; `PresentFences=true`; `KernelIdleTimer=false`; `120.00 Hz: 0d00:00:12.814`; `app: state=VSync VSyncState={..., count=898}`; `hwVsyncState=Disabled`; `No Last HW vsync`; `Total missed frame count: 19`; `HWC missed frame count: 9`. |
| SF/SDM oracle | `Current color mode: ColorMode::SRGB (7)`; `PresentFences=true`; `KernelIdleTimer=false`; `ScreenOff: 0d00:00:00.010`; `120.00 Hz: 0d00:30:59.811`; `144.00 Hz: 0d00:00:00.213`; `app: state=Idle VSyncState={..., count=50116}`; `hwVsyncState=Disabled`; `No Last HW vsync`; `Total missed frame count: 1299`; `HWC missed frame count: 1299`. |

The retained stock CRTC sysfs attempt cannot establish the kernel-side sysfs
counter values under Android because shell was denied access to
`/sys/class/drm/card0-sde-crtc-*/vsync_event`,
`retire_frame_event`, and `measured_fps`.

## Findings

The SurfaceFlinger `VSyncState` counters are framework scheduler state. They can
be synthetic or continue while the dump reports hardware vsync disabled or
disallowed and no last hardware-vsync sample. That is compatible with stock
Android being visible and does not by itself name a kernel-side operation that
stage0 can reproduce.

`PresentFences=true` is also scheduler/composition policy, not a standalone DRM
property or missing display-start primitive. The stock-fence and expected-present
families have already been tested below this layer: corrected stock fence waits
signal cleanly, and Clear `155` reached live repaint flips plus one measured FPS
sample while still failing visible text, `num_bl_frames`, userspace `VSYNC`, and
command-DMA frame-field progress.

The stock dumps do preserve one useful interpretation change: missing
SurfaceFlinger-style app-vsync state is not a direct proof target for Silver.
The remaining proof still needs to come from lower evidence: durable physical
text, sustained kernel/display FPS/frame counters, `num_bl_frames` movement tied
to brightness/update, command-DMA frame-field progress, or another concrete
post-KMS/post-DSI frame-accounting signal.

## Interpretation

Do not build a Silver payload to mimic SurfaceFlinger scheduler state,
`hwVsyncState`, app `VSyncState`, or framework present-fence policy. These are
above the current first-frame blocker and can be synthetic/framework-managed
even on stock Android.

Keep using the known first-frame 120 DRM commit as the liveness anchor, but do
not treat SF scheduler counters as the next low-level variable. Future stock
oracle work is still useful if it names a kernel-facing SDM/DAL/MSM side effect
with payload bytes or a live property state; this pass only closes the framework
vsync/scheduler surface as a Silver build shortcut.
