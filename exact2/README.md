# Expose's UI layer on exact2

exact2 is the producer: its runner and kernel own the app, layout, text
shaping, list virtualization and the paint walk. Expose owns presentation:
the walk is recorded into Expose display lists, each list row is kept as a
retained layer, and Expose's GPU compositor draws the frame on its own
thread. This is the Core Animation / RenderNode model, the one exact2's Apple
host already uses, with Expose as the layer tree. The reuse boundary is LLP
0143's: Expose presents and routes input; exact2 produces, lays out and
decides.

```
exact2 app (app.contract + data source)
  └─ exact2 runner + kernel ── layout, shaping, virtualization     (exact2)
      └─ exact2 Linux host paint walk, row protocol               (exact2)
          └─ expose-exact2: Backend → display lists, rows → layers (here, ui/)
              └─ expose-gles: retained layers, one draw a row      (here, gles/)
                  └─ a window: an Android SurfaceView today; DRM next
```

| crate | what |
|---|---|
| `display/` (`expose-display`) | Display lists: 120-byte instanced primitives (rounded rect or ring, atlas mask, picture), batches by picture, the mask atlas, the frame a producer hands the compositor, and a CPU compositor that evaluates the shader's coverage per pixel (headless frames, tests). |
| `gles/` (`expose-gles`) | The GPU compositor: OpenGL ES 3.0, one shader, a retained buffer per layer, a present thread, Android performance hints. Android only for now. |
| `ui/` (`expose-exact2`) | exact2's paint `Backend` recorded into display lists: glyphs rasterized once by swash into the atlas, paths by tiny-skia, pictures uploaded once; rows recorded once and redrawn at their new offsets. |
| `apps/listbench/` | The Android list benchmark's easy list (Expo PR 49975's demo, `app.contract` + `data/` from exact2's port) on this stack: `desktop/` (headless frames and producer costs), `android/` (the JNI library), `shell/` (the activity and the benchmark's shared driver, unchanged). |

exact2 is consumed by path from a sibling checkout, `../exact2-expose`
(branch `expose/x2-ui`: exact2's `android/explore` plus the host changes this
work needed — rows that hold a swipe scroller, symbol sizes before layout,
image sync skipped between commits, collection turns after the frame).

## Build and run

```sh
cargo run -p listbench-desktop --release -- --out shots --frames 240 --shots 0,239   # headless, any OS
./sync-builder.sh                         # mirror both trees to the Linux builder
apps/listbench/build-android.sh           # on the builder: the APK
apps/listbench/cycle.sh <tag> [serial]    # from a Mac: sync, build, install, one traced fling
```

`apps/listbench/bench-expose.py` is the benchmark harness
(`~/bench/android/bin/bench.py` on the builder) with the Expose apps
registered; runs, traces and summaries are the harness's own.

## Phone knobs

- `adb shell setprop debug.expose.hint <µs>` — the performance-hint work
  target a frame (default 2000; 0 turns hints off).
- `EXACT_DEFER_COLLECTIONS=0`, `EXACT_ROWS=0` (environment of the exact2
  render thread) turn off deferred collection turns and kept rows.
