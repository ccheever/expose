# LLP 0166: Expose's UI Layer on exact2, Measured Against Android

**Type:** Research
**Status:** Draft
**Systems:** Graphics, Product, Exact Native, Android, Evidence
**Author:** Charlie Cheever / Claude
**Date:** 2026-10-03
**Revised:** 2026-10-03 (second round: the heavy list's CPU, decoding and 96k frame drops; results replaced; 2026-10-08: the exact2 changes on exact2 main, §2)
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
hosts. Results are in [§5](#5-results) (after a second round of work the
same day): on the easy list Expose matches Views frame for frame at 13% less
CPU (26% less at 24k dp/s, 40–42% at 48k–96k), in a third less memory, and
reaches first rows sooner; on the heavy list it presents the most frames
with the tightest frame gaps of any stack at 6% less CPU than Views (less at
every speed), holds 115 fps at 96k dp/s where Views falls to 34, starts
fastest and ends its runs with a quarter less memory (PSS). Behind: idle CPU
with live updates, and frame delivery while they arrive.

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

A second round (the same day, after the first final series) went after
what was left: the heavy list's CPU at speed, its photo decoding and its
frame drops at 96k dp/s. Each was found in a simpleperf profile of the
render thread on the phone or a `sample` of the desktop runner:

| Change | Effect |
|---|---|
| The text cache's trim walks each identity once, counts an identity's key bytes once, prunes shortcuts only when one can be stale, and runs once after a layout rather than before and after it; same evictions (its tests compare against the reference trim) | The trim and its pruning were 17% of the render thread at 96k |
| cosmic-text's shape-run cache, its key given the run's bidi direction | A word is shaped once; shaping 11.7% → 7.8% of the render thread |
| Measuring a run resolves the fourteen style rows text reads, not a clone of the node's whole style | `StyleProps::clone` (lists included) was 3.4% |
| The picture cache's cold limit counts before it sorts, and a wake makes no system call with no decoder waiting | Half of picture sync |
| A decode already running when its row scrolls away finishes into the cache instead of being cancelled | Android's decoder cannot stop: ~50 decodes a second finished for nothing and ran again a few rows later |
| Android JPEGs decode at libjpeg-turbo's power-of-two reduction, then a bilinear pass in Rust sizes them | The platform's scaler was half of each decode |
| A face's variable-weight axis is read once per font system | Matching each new weight opened every installed font file |

### On exact2 main (2026-10-08)

Once Android was admitted to exact2 (its DEFERRED waiver, 2026-10-07) and
`android/explore` merged, the branch was ported onto exact2's main
(83228a25f → 3cadcd399), which had moved ~2,800 commits. Most of the
work above was by then on main in its own form, from the Android Canvas
host's work: rows that keep a scroller's offset, the symbols-only picture
sync, batched intrinsic sizes, decodes that finish into the cache, the
cold limit's count before sorting, text measured without cloning a style,
the font-weight axes read once, and the text cache's walks (deferred
through a frame and gated on budget rather than made cheaper). Five
commits landed: the deferred collection turn and the Android loop
(display priority, windowless boot, `Command::Repaint`, trace sections);
safe-area insets and picture polls only on the image fd; the cold limit's
selection and the wake without a system call; the timer that runs after
a due frame; and two QUEUE entries. Left behind: everything for
cosmic-text (main's Linux host shapes with Parley, which has its own
Android fallback list and no word cache yet), the witness that kept
bounds only for clipping boxes, and the JPEG reduction plus resample here
(main chose the platform's scaler against a scalar resample, measuring
7% fewer instructions; not re-run against this SWAR one). The original
commits stay on exact2's `expose/x2-ui`.

The results in §5 were measured on the branch, before Parley. On main
both apps were checked on a Pixel 10a (they boot, render, scroll); they
have not been re-measured on the Nothing phones, which were offline.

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
- **Cancelling work a decoder cannot stop is waste twice.** The heavy list
  repeats 104 pictures; a decode cancelled half-way still ran to the end,
  and the photo was decoded again when the next row showed it. Letting it
  land in the cache cut decode CPU at 24k dp/s by a third.
- **Maintenance that walks everything, per insert, dominates a fast list.**
  The text cache, the picture cache and the font matcher each walked their
  whole table on every insert or request; none was wrong, and together they
  were a quarter of the render thread at 96k dp/s.
- **Peak RSS is not the app's memory.** Views' photos are hardware bitmaps,
  graphics memory that VmRSS leaves out; Expose's are exact2's decoded
  cache, native heap that it counts. `dumpsys meminfo`'s PSS counts both.
- **At low speed, CPU time follows the clock.** Cutting per-frame work at
  1k dp/s (snapshots, picture maps, the frame-end trim) left the render
  thread's ms/s where it was: the performance hint reports short frames,
  the governor lowers the clock, and the same time is spent. Work shows in
  the busy segments (24k fling, the 48k/96k ladder) and in energy.
- **What remains is exact2's.** At speed the cost is a new row's real work:
  text measurement (shaping, three or four line layouts per paragraph) and
  layout, then the runner's and kernel's node creation. At rest with live
  updates it is the list index's O(rows) splice per data update.

## 5. Results

Second-round series, 2026-10-03 evening: both phones, Expose and Views in
the same rounds (three fling and two ladder rounds per phone, two each of
live fling and rest with live updates, 20 cold starts per app); Compose and
exact2's Canvas and Skia builds, not rebuilt, from the morning's final
series, in which Views measured within 1% of the evening's. fps and CPU are
medians over runs of the mean across the ten measured segments (±1k–±24k
dp/s). PSS is `dumpsys meminfo`'s at a fling's end (graphics included);
peak RSS is the harness's VmRSS. Raw results: `expose-v3-{easy,heavy}-{A,B}`
(and the morning's `expose-final-*`) under `~/bench/android/results` on the
builder; the results page is built by `exact2/report/build.py`.

### Easy list (Expo PR 49975's demo)

| Stack | fps | late/s | p99 gap ms | CPU ms/s | main ms/s | peak RSS MB | PSS MB | first rows ms |
|---|---|---|---|---|---|---|---|---|
| **Expose on exact2** | **119.3** | 0.3 | **9.2** | **750** | 69 | **176** | **71** | **100** |
| Android Views | 119.0 | 0.2 | 9.3 | 867 | 252 | 225 | 109 | 104 |
| Jetpack Compose (morning) | 109.6 | 9.8 | 14.2 | 1,006 | 417 | 202 | 83 | 129 |
| exact2 + Android Canvas (morning) | 111.3 | 7.5 | 13.5 | 1,191 | 623 | 177 | 78 | 134 |

By speed (fps / CPU ms/s): at 24k Expose 119.5 / 832, Views 118.8 / 1,121;
ladder at 48k 119.4 / 815 against 119.1 / 1,349 (40% less CPU); at 96k
119.7 / 933 against 119.1 / 1,615 (42% less).

### Heavy list (the rich-text feed)

| Stack | fps | late/s | p99 gap ms | CPU ms/s | main ms/s | peak RSS MB | PSS MB | live fps | live CPU | first rows ms |
|---|---|---|---|---|---|---|---|---|---|---|
| **Expose on exact2** | **119.3** | **0.5** | **9.4** | **815** | 73 | 423 | **325** | 118.4 | **829** | **180** |
| Android Views | 118.7 | 0.8 | 10.5 | 866 | 240 | 229 | 438 | 118.9 | 878 | 208 |
| Jetpack Compose (morning) | 112.4 | 6.8 | 17.3 | 857 | 268 | 242 | 272 | 113.0 | 860 | 270 |
| exact2 + Android Canvas (morning) | 115.3 | 4.1 | 13.4 | 1,070 | 364 | 559 | 361 | 113.4 | 1,093 | 208 |
| exact2 + Skia (morning) | 109.0 | 9.8 | 19.2 | 1,344 | 66 | 466 | 358 | 106.1 | 1,353 | 364 |

By speed: Expose's CPU is below Views' at every fling speed (1k 673 / 717
… 24k 1,055 / 1,112). Ladder: at 48k Expose 119.8 fps at 1,254 ms/s, Views
109.5 at 1,349; at 96k Expose 114.6 at 1,594, Views 34 at 4,182, Compose
(morning) 118 at 2,087. The first round's Expose: 862 ms/s on the fling,
1,210 at 24k, 105 fps at 96k.

### Where Expose is behind

- **At rest with live updates (heavy):** 184 ms/s against Views' 89. Each
  250 ms tick answers the whole 10,000-message feed, and exact2's list
  index splices it in O(rows) (it copies every row and rebuilds its size
  tree); Views' adapter inserts one row. About half of the rest is the
  benchmark driver on the main thread, which both pay. exact2 QUEUE: an
  order-statistics index.
- **Frame delivery with live updates (heavy):** 118.4 fps (p99 11.9 ms)
  against Views' 118.9 (10.0), at 6% less CPU: the same tick, now run after
  the frame that was due, still costs a frame now and then.
- **Peak RSS (heavy):** 423 MB against Views' 229, while PSS is 325 against
  438: Views' photos are hardware bitmaps (GPU memory, outside VmRSS), and
  Expose's are exact2's decoded-picture cache (eight screens, native heap).
  exact2 QUEUE: a painter that keeps a picture's texture releasing its CPU
  pixels.
