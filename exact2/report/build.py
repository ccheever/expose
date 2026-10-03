#!/usr/bin/env python3
"""Build the Expose List Bench report page from a series' summaries.

  build.py <out.html> --easy TAG[,TAG] --heavy TAG[,TAG]

Summaries come from the bench builder (apps/listbench/summarize.py --json);
the headline facts are computed from them here, never typed in.
"""
import argparse, json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDER = os.environ.get("EXPOSE_BUILDER", "fleet-expo-build-1000")


def summary(tags):
    if not tags:
        return {"fling": {}, "fling_speeds": {}, "ladder": {}, "cold": {}, "live": {}, "rest": {}}
    cmd = f"~/x2/expose/exact2/apps/listbench/summarize.py --json {' '.join(tags)}"
    return json.loads(subprocess.run(["ssh", "-o", "BatchMode=yes", BUILDER, cmd], capture_output=True, text=True, check=True).stdout)


def find(d, name):
    return next((k for k in d["fling"] if name in k), None)


def change(ours, theirs):
    """'9% less' / '6% more' for a lower-is-better measure."""
    d = round((1 - ours / theirs) * 100)
    return f"{d}% less" if d >= 0 else f"{-d}% more"


def facts(easy, heavy):
    out = []
    for label, d, speed in [("Easy list", easy, "48000"), ("Heavy list", heavy, "96000")]:
        u, v = find(d, "expose"), find(d, "views")
        if not (u and v):
            continue
        fu, fv = d["fling"][u], d["fling"][v]
        out.append({"k": f"{label} · fling, 1k–24k dp/s", "v": f"{fu['fps']:.1f} fps",
                    "d": f"at {fu['cpu']:,.0f} ms/s CPU: Views {fv['fps']:.1f} fps at {fv['cpu']:,.0f} ({change(fu['cpu'], fv['cpu'])} CPU)"})
        lu, lv = d["ladder"].get(u, {}).get(speed), d["ladder"].get(v, {}).get(speed)
        if lu and lv:
            out.append({"k": f"{label} · {int(speed) // 1000}k dp/s", "v": f"{lu[0]:.0f} fps",
                        "d": f"at {lu[1]:,.0f} ms/s: Views {lv[0]:.0f} fps at {lv[1]:,.0f} ({change(lu[1], lv[1])} CPU)"})
        if d["cold"].get(u) and d["cold"].get(v):
            cu, cv = d["cold"][u]["content"], d["cold"][v]["content"]
            out.append({"k": f"{label} · first rows", "v": f"{cu:.0f} ms",
                        "d": f"Views {cv:.0f} ms (median of {d['cold'][u]['n']} cold starts each)"})
    return out


def behind(easy, heavy):
    """Where Expose is not ahead, with the measured numbers."""
    out = []
    u, v = find(heavy, "expose"), find(heavy, "views")
    if u and v:
        fu, fv = heavy["fling"][u], heavy["fling"][v]
        out.append(["Memory, heavy list", f"Peak RSS {fu['rss']:.0f} MB against Views' {fv['rss']:.0f}. exact2 keeps each decoded photo in its own cache and Expose keeps a GPU copy; a host that draws from GPU textures could release the CPU pixels."])
        su, sv = heavy["fling_speeds"][u]["24000"], heavy["fling_speeds"][v]["24000"]
        out.append(["CPU at 24k dp/s, heavy list", f"{su[1]:,.0f} ms/s against Views' {sv[1]:,.0f}. The difference is exact2's JPEG decoding: it decodes each photo to its box size exactly (a scaled decode plus a resample), about twice Coil's decode CPU, and cancels ~50 started decodes a second as rows fly past."])
        if heavy["rest"].get(u) and heavy["rest"].get(v):
            ru, rv = heavy["rest"][u], heavy["rest"][v]
            out.append(["At rest with live updates", f"{ru['cpu']:,.0f} ms/s against Views' {rv['cpu']:,.0f}. Each 250 ms tick, the data source rebuilds the whole 10,000-message feed and exact2 re-keys it; Views' adapter inserts one row. exact2's other hosts pay the same."])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--easy", default="")
    ap.add_argument("--heavy", default="")
    a = ap.parse_args()
    easy = summary([t for t in a.easy.split(",") if t])
    heavy = summary([t for t in a.heavy.split(",") if t])
    data = {
        "easy": easy,
        "heavy": heavy,
        "facts": facts(easy, heavy),
        "behind": behind(easy, heavy),
        "lede": (
            "Expose's UI layer now runs on exact2: exact2 lays out, shapes and walks each app, and Expose "
            "keeps every list row as a retained GPU layer and composites it. The Android list benchmarks, "
            "run on the same Nothing phones with the same harness as Android Views, Jetpack Compose and "
            "exact2's earlier Android hosts, measure it here."
        ),
        "steps": [
            ["Rows recorded once", "exact2's row protocol asks for a list row's drawing only when the row changed; Expose keeps it as a layer (instances in a GPU buffer) and redraws it with one instanced draw at its new offset. Scrolling unchanged rows records, rasterizes and uploads nothing."],
            ["One shader", "Every primitive is a rounded rect or ring, an atlas mask (glyphs, paths) tinted by a colour, or a picture, each with its own rounded clip. Square clips are geometry; only rounded ones cost per-pixel work."],
            ["Text and emoji", "Glyphs are rasterized once by swash at device size into a shared atlas; Android's COLRv1 emoji are painted from skrifa's paint graph with tiny-skia."],
            ["A present thread", "exact2 records frame N+1 while frame N draws and swaps, the UI-thread / RenderThread split; both threads share one Android performance-hint session, reported every fourth frame."],
            ["Mounts after the frame", "A scrolled list's collection turn (mounting the rows the overscan will need, laying them out) runs after the frame that shows the new offset, as RecyclerView prefetches."],
            ["The whole window", "The activity hands Expose its window's own surface: no view hierarchy, so Android starts no HWUI renderer and SurfaceFlinger composes one layer. exact2 boots with the process and the GL driver loads as the library does."],
        ],
        "changes": [
            ["Rows with scrollers", "A row holding a scroller (every easy-list row is a swipe row) is kept with the scroller's offset, instead of never being kept."],
            ["Symbol sync", "Picture sync does nothing between commits when every picture is a symbol; it had been the largest per-frame cost."],
            ["One layout per mount", "Intrinsic sizes arrive in one batch; a new symbol takes its em square before its commit lays out. Mount spikes fell from about 2 ms to 0.4 ms on a desktop."],
            ["Deferred collection turns", "Mounts run after the frame; the next vsync is asked for first. 100–117 fps became 119–120."],
            ["Android loop", "Display priority from the thread's start, a windowless boot with a later surface, safe-area insets, picture polls only when the image worker wakes it."],
            ["Android font fallback", "cosmic-text had no fallback list for Android, so a missing glyph searched every installed font file; most of a first layout was that."],
        ],
        "method": (
            "Everything uses the Android benchmark's own harness (bench.py, its Perfetto configuration and the shared Kotlin driver), with Expose's "
            "apps registered beside the others. Frames are SurfaceFlinger's latchBuffer for the app's layers; CPU is scheduler time of every thread "
            "of every process the app owns; fps and CPU are medians over runs of the mean across the ten measured segments (±1k to ±24k dp/s), "
            "the ladder's 48k and 96k from its own runs. Release builds, AOT-compiled, a thermal gate before each run, rounds whose app order reverses, "
            "on both phones. exact2 + Android Canvas is the row-retaining Canvas build of the earlier Android work; exact2 + Skia its Skia painter. "
            "Not shown, from that work's report: exact2 with vello (86 fps heavy), vello_hybrid (88), the WebView (108) and Expo (116 heavy, 97 easy)."
        ),
    }
    tpl = open(os.path.join(HERE, "template.html")).read()
    html = tpl.replace("/*DATA*/null/*END*/", json.dumps(data))
    open(a.out, "w").write(html)
    print(f"wrote {a.out}: {len(html):,} bytes; facts: {[f['v'] for f in data['facts']]}")


if __name__ == "__main__":
    main()
