# Expose's UI layer on exact2

exact2 is the producer: its runner and kernel own the app, layout, text
shaping, list virtualization and the paint walk. Expose owns presentation:
the walk is recorded into Expose display lists, each list row is kept as a
retained layer, and Expose's GPU compositor draws the frame on its own
thread. This is the Core Animation / RenderNode model, the one exact2's Apple
host already uses, with Expose as the layer tree. The reuse boundary is LLP
0143's: Expose presents and routes input; exact2 produces, lays out and
decides. The design, what exact2 needed and the measurements are in
[LLP 0166](../llp/0166-expose-ui-layer-on-exact2.research.md).

```
exact2 app (app.contract + data source)
  └─ exact2 runner + kernel ── layout, shaping, virtualization     (exact2)
      └─ exact2 Linux host paint walk, row protocol               (exact2)
          └─ expose-exact2: Backend → display lists, rows → layers (ui/)
              └─ expose-gles: retained layers, one draw a row      (gles/)
                  └─ a window: an Android activity's surface today; DRM next
```

| crate / dir | what |
|---|---|
| `display/` (`expose-display`) | Display lists: 120-byte instanced primitives (rounded rect or ring, atlas mask, picture), batches by picture, the mask atlas, the frame a producer hands the compositor (and how held frames merge), and a CPU compositor that evaluates the shader's coverage per pixel (headless frames, tests). |
| `gles/` (`expose-gles`) | The GPU compositor: OpenGL ES 3.0, one shader, a retained buffer per layer, a present thread that starts before its window exists, the GL driver preload, Android performance hints. Android only for now. |
| `ui/` (`expose-exact2`) | exact2's paint `Backend` recorded into display lists: glyphs by swash and COLRv1 emoji by skrifa + tiny-skia into the atlas once, paths by tiny-skia, pictures uploaded once; rows recorded once and redrawn at their new offsets. |
| `android/` (`expose-android`) | The native half of an exact2 app's Android activity: natives registered at `JNI_OnLoad`, the boot before the surface, the surface hand-off. |
| `desktop/` (`expose-desktop`) | Any app headless: frames through the CPU compositor as PNGs, the producer's cost a frame, `--boots N` for the cold path. |
| `shell/` | The Gradle project: `bench` (the Android list benchmark's shared driver, unchanged), `listbench`, `heavybench` — activities that hand their window's own surface to Expose. |
| `apps/listbench/`, `apps/heavybench/` | The two Android list benchmarks (`app.contract` + `data/` from exact2's ports): `android/` (the JNI library), `desktop/`, build and cycle scripts. |
| `report/` | The results page, built from a series' summaries (`build.py`). |

exact2 is consumed by path from a sibling checkout of exact2's main,
`../exact2-expose`. The host changes this work needed landed there on
2026-10-08 (LLP 0166 §2, "On exact2 main").

## Build and run

```sh
cargo run -p listbench-desktop --release -- --out shots --frames 240 --shots 0,239   # headless, any OS
./sync-builder.sh                          # mirror both trees to the Linux builder (~/x2)
apps/listbench/build-android.sh            # on the builder: the APK (heavybench alike)
apps/listbench/cycle.sh <tag> [serial]     # from a Mac: sync, build, install, one traced fling
```

`apps/listbench/bench-expose.py` is the benchmark harness
(`~/bench/android/bin/bench.py` on the builder) with the Expose apps
registered; `series-expose.py runs|cold` runs a comparison series on one
phone, and `summarize.py` reduces it the way the harness's report does.

## Phone knobs

- `adb shell setprop debug.expose.hint <µs>` — the performance-hint work
  target a frame (default 2000; 0 turns hints off).
- `EXACT_DEFER_COLLECTIONS=0`, `EXACT_ROWS=0` (environment of the exact2
  render thread) turn off deferred collection turns and kept rows.
