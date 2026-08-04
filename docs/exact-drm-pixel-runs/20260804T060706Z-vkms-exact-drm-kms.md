# Exact through Linux DRM/KMS — first pixels

**Date:** 2026-08-04T06:07:06Z
**Host:** `expose-builder-nothing` (`expo-build-450a`), Ubuntu 24.04, x86_64
**Device:** `/dev/dri/card1`, `vkms` (Virtual Kernel Mode Setting)
**Related:** LLP 0141, LLP 0143, LLP 0147, LLP 0149, LLP 0151

## What happened

An Exact counter transaction ran from `Count: 0` through an Expose pointer
activation to an authenticated receipt and `Count: 1`, and **both frames were
presented through Linux DRM/KMS** and captured back through the vkms writeback
connector.

This is the first time Exact content has reached a screen through DRM/KMS.
Exact previously reached a display only through Metal on Apple platforms or a
CPU blit into an X11 window via `minifb`.

## Chain

```
Exact kernel/worker (pinned commit fc8775a9…)
  -> product/exact-adapter          (normalized projection)
  -> product/scene
  -> product/backend-headless       (integer software rasterizer, RGBA8)
  -> product/backend-drm            (RGBA8 -> XR24)
  -> product/backend-drm-linux      (DrmSession state machine)
  -> product/backend-drm-linux-sys  (LinuxKernelDrm, raw ioctls)
  -> vkms /dev/dri/card1
  -> writeback capture
```

The last two crates are new as of 2026-08-04 (`68ede26`, `e9caffc`). Before
them, `FakeKernel` in a `#[cfg(test)]` module was the only implementor of
`KernelDrm` and nothing in the Rust stack could reach a kernel.

## Evidence

| State | Headless RGBA8 SHA-256 | DRM XR24 SHA-256 | Comparison |
|---|---|---|---|
| `Count: 0` | `f6b65de1055146f42f4b847e86b3c04aaa85d4b37c87e3ee800ae6212cbc1020` | `2964546a8be941d216287b2815bd1f32cc141069d635d6c8b687f37f72ea4357` | equal |
| `Count: 1` | `a085c1325cbb4174d2a9eaac8f1522465a2c8ec64a12a5290af0b4b631766616` | `360458f4087aa80cd783c81f8560b8ba758f2c3576413ac6dad8a881cd64445c` | equal |

The two hash columns differ because the formats differ (RGBA8 versus XR24);
the comparison is of the converted pixels.

Captured framebuffers, retained on the builder:

| File | SHA-256 |
|---|---|
| `/root/drm-step2/captures/exact-count-0.ppm` | `3d549c11dd9f93498d515d743ad3ae25759046eb3cbff6e2ca9d873e596efb0c` |
| `/root/drm-step2/captures/exact-count-1.ppm` | `1cb84353649cfeba845cbe75c49a0a880d3d30ccb96adb50795b90c32436adcf` |

Both are 1024×768 Netpbm P6. Independently re-fetched and re-hashed on the
control-plane Mac; both matched. Visual inspection confirms `COUNT: 0` and
`COUNT: 1` above an `INCREMENT` button.

The Exact viewport is 320×240 at offset (352,264), centred in the 1024×768
scanout. **The 320×240 caller viewport is preserved deliberately** — LLP
0149#why-the-caller-viewport-is-exact pins it as part of the admitted
transaction identity, so Exact is not re-rendered at mode size. The
surrounding scanout is black padding.

## Claim boundary

This is a **`DeveloperPixelProof` on a virtual KMS device**. It is not:

- on-device credit of any kind — see LLP 0151#credited-pixel-boundary;
- a real-panel result. `vkms` is a kernel software model with no physical
  display. A separate same-day run on `amdgpu` 3.64.0 driving a physically
  connected 1920×1080 panel presented the **Expose** scenario (not Exact),
  owner-confirmed visually, with the CRTC vblank sequence advancing 3602 over
  a 60-second hold against a 60.00 Hz mode;
- LLP 0143 `PinnedRealProducerHostCredit`, which remains unsatisfied at its
  source/admission boundary.

## Notes

Seven compile-time schema/example inputs were initially absent from the
minimal Exact source tree synced to the builder and produced `ENOENT`; they
were synced from the same pinned Exact commit and the build then succeeded.

Exact emitted its existing non-fatal diagnostic that native text measurement
was unavailable and heuristic layout was used. The rendered glyphs come from
`product/backend-headless/src/font5x7.rs`.

`amdgpu` exposes no XR24 writeback format, so the byte-comparison evidence in
this record is available on `vkms` only. On real hardware the equivalent
evidence is the vblank sequence plus human observation.
