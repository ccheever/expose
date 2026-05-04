# 20260504T023842Z N-CLEAR SDM Refresh/Framebuffer Static Closure

Lane: `N-CLEAR`
Attention: unattended
Status: source/static only
Classification: display blocker refinement / no phone run

## Purpose

Close the follow-up question from Clear run `155`: whether stock SDM refresh,
framebuffer-cache, or framebuffer-config functions name a different display
side effect, or explain the live-to-post-close frame-accounting drop well enough
to avoid another repaint/fd-lifetime phone run.

No phone command was run. Clear remains in the run-155 recovered stock Android
state unless a later lane note says otherwise.

## Inputs

- Clear run `155`:
  `docs/d6-fleet/runs/20260504T021343Z-n-clear-expected-early-repaint-run-155.md`
- Stock `libsdmcore.so`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/aiqe-vendorimg-extract-20260504T0030Z/lib64/libsdmcore.so`
  (`sha256=f912cf5f77e87f3907a57c940ec8e5b760eebbe188ceaf04468e74093e4a5c87`)
- Stock `libsdmdal.so`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/aiqe-vendorimg-extract-20260504T0030Z/lib64/libsdmdal.so`
  (`sha256=52c505ba12e380c9d66d949c0bd60a6f088b3cfff82b1a23b13da97095c7bdd3`)
- Stock `libsdedrm.so`:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/aiqe-vendorimg-extract-20260504T0030Z/lib64/libsdedrm.so`
  (`sha256=54497fac32cc7aea62a29a5c844d080c1fc5f4f90bbdf272f275c5947c447861`)
- AIQE AIDL interface library:
  `/Users/ccheever/expose-build/firmware/nothing-4a-pro/aiqe-vendorimg-extract-20260504T0030Z/lib64/vendor.qti.hardware.display.aiqe-V2-ndk.so`
  (`sha256=c604fa2c52b0d0cc7bcc23b66bc47275eb7b8585e2b002ad7f3759a784e57d92`)
- Harness cleanup path:
  `src/phase0/nothing-builtin-init/payload/expose-tool.c`

## Static Facts

Relevant `libsdmcore.so` symbols:

| Symbol | Address | Static role |
| --- | ---: | --- |
| `sdm::DisplayBase::ScreenRefresh()` | `0x5aa4c` | Drains pending commit-thread work, clears an internal refresh byte, then dispatches through the display event-handler virtual interface. |
| `sdm::DisplayBase::Refresh()` | `0x61308` | Thin event-handler dispatch wrapper. |
| `sdm::CompManager::TriggerRefresh(int)` | `0xa669c` | Looks up or inserts a display entry by id, then calls the display object's virtual refresh path. |
| `sdm::DisplayBase::SetFrameBufferConfig(...)` | `0x56fd4` | Rebuilds display context, calls the DPU/mixer configuration path, and then calls `CompManager::ReconfigureDisplay(...)`. |
| `sdm::DisplayBase::CacheFrameBuffer()` | `0x635e8` | Gated internal layer/framebuffer cache path that closes and duplicates buffer fds. |
| `sdm::DisplayBase::UpdateFrameBuffer()` | `0x65a84` | Gated internal layer/framebuffer cache update path that closes and reassigns fds matching the active display id. |

The retained `expose-tool.c` cleanup path calls `DRM_IOCTL_MODE_RMFB` and then
`DRM_IOCTL_MODE_DESTROY_DUMB` for the owned smoke buffers. Existing code already
carries an `@ref` noting the proven behavior: the foreground fd can hold the
DRM latch while post-close samples fall back to inactive state.

## Findings

`ScreenRefresh()`, `Refresh()`, and `CompManager::TriggerRefresh()` do not name
a lower RM69260 panel or DRM property side effect. They are SDM event/refresh
dispatch around the same commit machinery already crossed by Clear/Silver:
accepted KMS, DSI kickoff/wait, video-vblank callback, CRTC frame-event work,
fence signaling, expected-present, early-wakeup, and live FB_ID repaint.

`SetFrameBufferConfig()` is a display reconfiguration/mixer path. It copies the
current and requested display context, calls the DPU configuration hook, then
uses `CompManager::ReconfigureDisplay(...)`. Without a stock configuration that
differs from the already-tested 1260x2800 RM69260 mode, this is a broad
mode/reconfigure wrapper, not a named first-frame display-start candidate.

`CacheFrameBuffer()` and `UpdateFrameBuffer()` are not panel start hooks. The
disassembly shows internal layer/framebuffer cache walking and fd lifetime
management. They overlap the already-closed CWB/GPU-target/framebuffer-lifetime
area and do not map to a live connector/CRTC property or panel-feature payload.

The post-close release in run `155` is therefore explained well enough for
planning: once the foreground target exits, the harness removes its framebuffer
and dumb buffers, and the DRM/RM state returning to inactive is expected. The
important run-155 negative is earlier than cleanup: while the foreground fd was
alive for the repaint hold, `num_bl_frames` stayed `0`, userspace `VSYNC` stayed
`0`, command-DMA frame fields stayed `0000`, and no built-in text was proven.

The AIQE AIDL library exposes binder client methods such as `setSsrcMode`,
`setABCState`, `setABCReconfig`, `setABCMode`, and COPR access, but this does
not by itself name a stage0-safe DRM side effect. The current live Clear report
has no `AIQE` property, and the selected-DT/static AIQE branch is already closed
unless a boot-chain selector or live merged-DT capture changes that surface.

## Interpretation

Close SDM refresh, framebuffer-cache, framebuffer-config, and generic
fd-lifetime/post-close explanations as standalone Clear phone candidates. A
repeat of run `155` with another refresh/repaint/fd-hold variant would only
retest already-classified SDM wrappers or expected cleanup behavior.

The next valid N-CLEAR unattended step remains source/static: identify an exact
stock ColorManager/AIQE/ABC/DPPS/LTM/histogram payload or enabled state that
maps to a live DRM property with a safe value/blob and concrete proof signals,
or document why the selected boot-chain/catalog makes that surface absent.

## Result

No D6 gates advanced. Do not build or run a Clear probe whose only new variable
is `ScreenRefresh`, `Refresh`, `CompManager::TriggerRefresh`,
`SetFrameBufferConfig`, `CacheFrameBuffer`, `UpdateFrameBuffer`, or generic
foreground-fd/post-close lifetime.
