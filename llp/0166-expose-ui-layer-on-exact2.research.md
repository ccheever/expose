# LLP 0166: Expose's UI Layer on exact2, Measured Against Android

**Type:** Research
**Status:** Draft
**Systems:** Graphics, Product, Exact Native, Android, Evidence
**Author:** Charlie Cheever / Claude
**Date:** 2026-10-03
**Related:** LLP 0141, LLP 0143, LLP 0144, LLP 0157, LLP 0163, exact2 LLP 1076 (Android rendering choices), `exact2/README.md`

## Summary

Expose's UI layer now runs on exact2 (the successor to the Exact the earlier
LLPs name). exact2 is the producer — its runner and kernel own the app,
layout, text shaping, list virtualization and the paint walk — and Expose
owns presentation: the walk is recorded into Expose display lists, every list
row is kept as a retained layer, and Expose's GPU compositor draws each frame
on its own thread. It is the Core Animation / RenderNode model, the one
exact2's Apple host already uses, with Expose as the layer tree. LLP 0143's
reuse boundary holds: Expose presents and routes input; exact2 produces, lays
out and decides.

To measure it against Android, the two list benchmarks the exact2 program
runs on Android (`~/bench/android` on the Linux builder: the "easy" Expo PR
49975 list and the "heavy" rich-text feed) were built on this stack and run on
the same two Nothing A069P phones, with the same harness, driver, traces and
metrics as Android Views, Jetpack Compose, Expo and exact2's earlier Android
hosts. Results are in [§5](#5-results).

On these phones the stack has no Expose boot path or display of its own yet
(LLP 0137's D3 blocker stands); an app is an Android activity whose window
surface Expose draws, with no Android view hierarchy and no HWUI renderer —
the same Rust, display lists and compositor a DRM backend would drive.

## 1. Architecture

```
exact2 app (app.contract + data source)
  └─ exact2 runner + kernel ─ layout, shaping, virtualization       (exact2)
      └─ exact2 Linux host: paint walk, row protocol                (exact2)
          └─ expose-exact2: walk → display lists, rows → layers      (Expose)
              └─ expose-gles: retained layers, one draw a row        (Expose)
                  └─ the activity's window surface (EGL)             (Android)
```

- **Display lists** (`exact2/display`): 120-byte instanced primitives — a
  rounded rect or ring, an alpha mask from the shared mask atlas (glyphs,
  rasterized paths) tinted by a colour, or a picture — each with its own
  rounded clip; batched by the picture they sample. A CPU compositor
  evaluates the shader's coverage per pixel for headless frames and tests.
- **Recorder** (`exact2/ui`): exact2's paint `Backend`. Glyphs are rasterized
  once by swash into the atlas at device size and one of four subpixel
  phases; COLRv1 colour glyphs (Android's Noto Color Emoji) are painted from
  skrifa's paint graph with tiny-skia; paths by tiny-skia, cached by outline.
  exact2's row protocol asks the backend to record a list row only when it
  changes; otherwise only where it is now.
- **Compositor** (`exact2/gles`): OpenGL ES 3, one shader. A layer's
  instances are uploaded once with a vertex array per batch and drawn every
  frame at a new offset (a uniform): scrolling unchanged rows uploads nothing
  and issues one instanced draw per row. Square clips are geometry, square
  rects get box antialiasing, a plain background is folded into the clear.
  It runs on a present thread (UI-thread / RenderThread split); its EGL
  context, shader and atlas are made while exact2 boots, and the GL driver
  starts loading when the library does.
- **Android shell** (`exact2/android`, `exact2/shell`): the activity takes its
  window's own surface (`Window.takeSurface`, as NativeActivity does), so
  Android starts no HWUI renderer and SurfaceFlinger composes one layer;
  exact2 reserves the status bar as `env(safe-area-inset-top)`. exact2 boots
  in `Application.onCreate`; the window is reported drawn when a frame
  reaches it. Both threads share one Android performance-hint session.

## 2. What exact2 needed

On branch `expose/x2-ui` of exact2 (exact2's `android/explore` plus these),
each measured on the phone:

| Change | Effect |
|---|---|
| A row holding a scroller (the easy list's swipe rows) is kept, with the scroller's offset recorded, instead of never | Every easy-list row was re-recorded every frame |
| Picture sync does nothing between commits when every picture is a symbol | The largest per-frame cost in the easy list |
| Intrinsic sizes in one batch and one layout; a new symbol takes its em square before its commit lays out | A mounted row was laid out once more per icon (mount spikes 2 ms → 0.4 ms on desktop) |
| A list's collection turn (mounts, the commit's layout) runs after the frame that shows the offset; the next vsync is asked for first | Mount spikes no longer delay the frame; 100–117 → 119–120 fps |
| Android loop: display priority at thread start, windowless boot, `Command::Repaint`, safe-area insets, picture polls only on the image fd, witness bounds only for clipping boxes | Cold start, steady CPU |
| An Android font fallback list for cosmic-text | The first missing glyph searched every installed font file |

## 3. Method

The harness is the Android program's own (`bench.py`, its Perfetto config,
the shared Kotlin `Driver`), with Expose's apps registered beside the others
(`exact2/apps/listbench/bench-expose.py`). The driver moves the list at a
constant speed through 2 s segments (±1k…±24k dp/s for `fling`, ±3k…±96k for
`ladder`) through each stack's own scroll call. Frames are SurfaceFlinger's
`latchBuffer` for the app's layers; CPU is scheduler time of every thread of
the app's processes; every app is a release build, AOT-compiled, run behind
a thermal gate, in rounds whose app order reverses. Two Nothing A069P
(Snapdragon SM7750, Adreno 722, Android 16), 120 Hz.

First content: Views reports when its UI thread has drawn the first rows
(before its RenderThread renders them); Expose reports when its first frame
has been swapped to the window — the stricter of the two.

## 4. Findings

- **Retention is the whole game.** Recording every visible row every frame
  (exact2's earlier Android hosts) costs the frame; recording a row once and
  moving it costs nothing. With retention the producer's frame is a few
  hundred microseconds on the phone, most of it exact2 bookkeeping.
- **Android's boost goes to two threads.** The framework boosts an app's UI
  thread and RenderThread; anything else sits on little cores at low clocks
  unless it reports work through the performance-hint API. Without the hint
  session the same build ran 88–115 fps; with it, 119. A report is a binder
  call, so the mean of four frames is reported every fourth.
- **GPU time is pipeline latency.** A frame's GPU work starts after its CPU
  work; the first compositor spent ~6 ms of GPU a frame on per-pixel rounded
  clips nobody needed, and every row mount then missed a vsync. Geometric
  square clips brought it to ~1.4 ms.
- **The cold start is driver loading.** An activity window drawn by HWUI
  loads the Vulkan driver while Expose loads GLES; both contend with the
  main thread. Owning the window surface removes HWUI; loading the GLES
  driver as the library loads takes it off the critical path.
- **What remains is exact2's.** On the heavy list the steady cost left is
  exact2's per-frame bookkeeping (the paint walk's replay of kept rows, the
  collection turn, picture sync) and its JPEG decoding (about twice Coil's
  CPU at 24k dp/s); the text cache trims its whole cache on every insert,
  which its tests pin. These are exact2's to change.

## 5. Results

_Filled in from the final series (`expose-final-*` under
`~/bench/android/results` on the builder)._
