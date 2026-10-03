#!/home/ccheever/bench/android/tools/venv/bin/python
"""Summarize a series as the Android list benchmark's report does: for each
app, the median over runs of the measured segments' means (fling: ±1k..±24k;
ladder: per speed, both directions averaged), and cold starts' medians.

  summarize.py <tag> [<tag> ...]     (tags under ~/bench/android/results)
"""
import glob, json, os, statistics, sys
ROOT = os.path.expanduser("~/bench/android/results")

def runs(tags, scenario):
    out = {}
    for tag in tags:
        for d in glob.glob(f"{ROOT}/{tag}/r*/*-{scenario}-1") + glob.glob(f"{ROOT}/{tag}/*-{scenario}-[0-9]*"):
            f = os.path.join(d, "summary.json")
            if not os.path.exists(f):
                continue
            s = json.load(open(f))
            segs = [g for g in s["segments"] if not g["seg"].startswith("warm")]
            if not segs:
                continue
            out.setdefault(s["app"], []).append(segs)
    return out

def pss(tags, scenario):
    """Each run's proportional set size at its end (dumpsys meminfo: Java,
    native, code and graphics alike), by app."""
    out = {}
    for tag in tags:
        for d in glob.glob(f"{ROOT}/{tag}/r*/*-{scenario}-1") + glob.glob(f"{ROOT}/{tag}/*-{scenario}-[0-9]*"):
            f = os.path.join(d, "summary.json")
            if os.path.exists(f):
                s = json.load(open(f))
                if s.get("pss_end_mb"):
                    out.setdefault(s["app"], []).append(s["pss_end_mb"])
    return out

def med(xs):
    return statistics.median(xs) if xs else float("nan")

def report(tags):
  fl = runs(tags, "fling")
  ps = pss(tags, "fling")
  print("## fling 1k-24k dp/s (median over runs of the 10 segments' mean)")
  print(f"{'app':18} {'runs':>4} {'fps':>6} {'late/s':>7} {'p99 ms':>7} {'cpu ms/s':>9} {'main':>6} {'rss MB':>7} {'pss MB':>7}")
  for app, rs in sorted(fl.items()):
      m = lambda k: med([statistics.mean(g[k] or 0 for g in segs) for segs in rs])
      rss = med([max(g["rss_peak_mb"] for g in segs) for segs in rs])
      print(f"{app:18} {len(rs):>4} {m('fps'):6.1f} {m('late')/2:7.1f} {m('gap_p99'):7.1f} {m('cpu_ms_s'):9.0f} {m('main_ms_s'):6.0f} {rss:7.0f} {med(ps.get(app, [])):7.0f}")
  print()
  print("## fling by speed: fps / cpu (median over runs, both directions averaged)")
  speeds = ["1000", "3000", "6000", "12000", "24000"]
  print(f"{'app':18} " + " ".join(f"{s:>12}" for s in speeds))
  for app, rs in sorted(fl.items()):
      cells = []
      for sp in speeds:
          f = med([statistics.mean(g["fps"] for g in segs if g["seg"].lstrip("+-") == sp) for segs in rs])
          c = med([statistics.mean(g["cpu_ms_s"] for g in segs if g["seg"].lstrip("+-") == sp) for segs in rs])
          cells.append(f"{f:5.1f}/{c:5.0f}")
      print(f"{app:18} " + " ".join(f"{x:>12}" for x in cells))
  ld = runs(tags, "ladder")
  if ld:
      print()
      print("## ladder: fps / cpu by speed")
      speeds = ["3000", "6000", "12000", "24000", "48000", "96000"]
      print(f"{'app':18} " + " ".join(f"{s:>12}" for s in speeds))
      for app, rs in sorted(ld.items()):
          cells = []
          for sp in speeds:
              f = med([statistics.mean(g["fps"] for g in segs if g["seg"].lstrip("+-") == sp) for segs in rs])
              c = med([statistics.mean(g["cpu_ms_s"] for g in segs if g["seg"].lstrip("+-") == sp) for segs in rs])
              cells.append(f"{f:5.1f}/{c:5.0f}")
          print(f"{app:18} {len(rs):>0} " + " ".join(f"{x:>12}" for x in cells))
  cold = {}
  for tag in tags:
      for f in glob.glob(f"{ROOT}/{tag}/cold-*.json"):
          for app, vs in json.load(open(f)).items():
              cold.setdefault(app, []).extend(vs)
  if cold:
      print()
      print("## cold start (median ms): first rows on screen / am TotalTime")
      for app, vs in sorted(cold.items()):
          c = [v["content"] for v in vs if v.get("content")]
          t = [v["total"] for v in vs if v.get("total")]
          print(f"{app:18} n={len(vs):3} first rows {med(c):6.0f}   am total {med(t):6.0f}")


def as_json(tags):
    """The same summaries as data: {fling: {app: {...}}, speeds, ladder, cold, live, rest}."""
    out = {"fling": {}, "fling_speeds": {}, "ladder": {}, "cold": {}, "live": {}, "rest": {}}
    fl = runs(tags, "fling")
    ps = pss(tags, "fling")
    for app, rs in fl.items():
        m = lambda k: med([statistics.mean(g[k] or 0 for g in segs) for segs in rs])
        out["fling"][app] = {
            "runs": len(rs), "fps": m("fps"), "late": m("late") / 2, "p99": m("gap_p99"),
            "cpu": m("cpu_ms_s"), "main": m("main_ms_s"),
            "rss": med([max(g["rss_peak_mb"] for g in segs) for segs in rs]),
            "pss": med(ps.get(app, [])),
        }
        out["fling_speeds"][app] = {
            sp: [med([statistics.mean(g["fps"] for g in segs if g["seg"].lstrip("+-") == sp) for segs in rs]),
                 med([statistics.mean(g["cpu_ms_s"] for g in segs if g["seg"].lstrip("+-") == sp) for segs in rs])]
            for sp in ["1000", "3000", "6000", "12000", "24000"]
        }
    for app, rs in runs(tags, "ladder").items():
        out["ladder"][app] = {
            sp: [med([statistics.mean(g["fps"] for g in segs if g["seg"].lstrip("+-") == sp) for segs in rs]),
                 med([statistics.mean(g["cpu_ms_s"] for g in segs if g["seg"].lstrip("+-") == sp) for segs in rs])]
            for sp in ["3000", "6000", "12000", "24000", "48000", "96000"]
        }
    for app, rs in runs(tags, "fling-live").items():
        m = lambda k: med([statistics.mean(g[k] or 0 for g in segs) for segs in rs])
        out["live"][app] = {"runs": len(rs), "fps": m("fps"), "p99": m("gap_p99"), "cpu": m("cpu_ms_s")}
    for app, rs in runs(tags, "rest-live").items():
        m = lambda k: med([statistics.mean(g[k] or 0 for g in segs) for segs in rs])
        out["rest"][app] = {"runs": len(rs), "cpu": m("cpu_ms_s"), "main": m("main_ms_s")}
    for tag in tags:
        for f in glob.glob(f"{ROOT}/{tag}/cold-*.json"):
            for app, vs in json.load(open(f)).items():
                out["cold"].setdefault(app, []).extend(vs)
    out["cold"] = {app: {"n": len(vs), "content": med([v["content"] for v in vs if v.get("content")]),
                         "total": med([v["total"] for v in vs if v.get("total")])} for app, vs in out["cold"].items()}
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--json":
        print(json.dumps(as_json(args[1:]), indent=1))
    else:
        report(args)
